"""Run one model alone and record memory, latency, GPU busy time, kernel durations and host CPU."""
import glob, json, os, subprocess, sys, time
import numpy as np
import torch

name, out, W = sys.argv[1], sys.argv[2], os.environ["W"]
GPU = os.environ["GPU_UUID"]
MODELS = {"text": ("Qwen/Qwen3-1.7B", "70d244cc86ccca08cf5af4e1e306ecf908b1ad5e"),
          "image": ("stable-diffusion-v1-5/stable-diffusion-v1-5", "451f4fe16113bff5a5d2269ed5ad43b0592e9a14"),
          "asr": ("openai/whisper-large-v3-turbo", "41f01f3fe87f28c78e2fbf8b568835947dd65ed9")}
repo, rev = MODELS[name]

def smi(q):
    return subprocess.check_output(["nvidia-smi", "-i", GPU, f"--query-gpu={q}", "--format=csv,noheader,nounits"], text=True).strip()

if name == "text":
    from transformers import AutoModelForCausalLM, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(repo, revision=rev)
    model = AutoModelForCausalLM.from_pretrained(repo, revision=rev, dtype=torch.bfloat16).to("cuda").eval()
    ids = tok("A graphics card is shared by several small models that answer requests. " * 80, return_tensors="pt").input_ids[:, :512]
    assert ids.shape[1] == 512
    def request(i, batch, new=128):
        x = ids.repeat(batch, 1).to("cuda")
        model.generate(x, attention_mask=torch.ones_like(x), do_sample=False, min_new_tokens=new, max_new_tokens=new, pad_token_id=tok.pad_token_id)
elif name == "image":
    from diffusers import StableDiffusionPipeline
    model = StableDiffusionPipeline.from_pretrained(repo, revision=rev, variant="fp16", torch_dtype=torch.float16,
                                                    safety_checker=None, requires_safety_checker=False).to("cuda")
    model.set_progress_bar_config(disable=True)
    prompts = ["a lighthouse on a rocky coast", "a bowl of fruit on a wooden table", "a city street after rain", "a mountain lake at dawn"]
    def request(i, batch, new=None):
        g = torch.Generator("cuda").manual_seed(i)
        model([prompts[(i + k) % 4] for k in range(batch)], num_inference_steps=20, height=512, width=512, generator=g)
else:
    from transformers import WhisperForConditionalGeneration, WhisperProcessor
    proc = WhisperProcessor.from_pretrained(repo, revision=rev)
    model = WhisperForConditionalGeneration.from_pretrained(repo, revision=rev, dtype=torch.float16).to("cuda").eval()
    clips = [np.fromfile(p, dtype=np.float32) for p in sorted(glob.glob(f"{W}/clips/c*.f32"))]
    assert len(clips) == 8
    def request(i, batch, new=None):
        f = proc([clips[(i + k) % 8] for k in range(batch)], sampling_rate=16000, return_tensors="pt").input_features.to("cuda", torch.float16)
        ids = model.generate(f, language="en", task="transcribe", num_beams=1, do_sample=False)
        proc.batch_decode(ids, skip_special_tokens=True)

torch.cuda.synchronize()
result = {"model": name, "repo": repo, "revision": rev, "gpu": smi("name"), "torch": torch.__version__,
          "allocated_after_load_mib": round(torch.cuda.memory_allocated() / 2**20)}

def timed(batch, n, new=128):
    lat = []
    for i in range(n):
        t = time.perf_counter()
        request(i, batch, new)
        torch.cuda.synchronize()
        lat.append(time.perf_counter() - t)
    lat.sort()
    return lat

def union(spans):
    total, end = 0.0, 0.0
    for a, b in sorted(spans):
        if b > end:
            total += b - max(a, end); end = b
    return total

for batch in (1, 8):
    timed(batch, 3)
    torch.cuda.reset_peak_memory_stats()
    n = 40 if batch == 1 else 20
    log = open(f"{out}.smi", "w")
    mon = subprocess.Popen(["nvidia-smi", "-i", GPU, "--query-gpu=utilization.gpu,utilization.memory,power.draw,memory.used",
                            "--format=csv,noheader,nounits", "-lms", "200"], stdout=log)
    c0, t0 = time.process_time(), time.perf_counter()
    lat = timed(batch, n)
    wall, cpu = time.perf_counter() - t0, time.process_time() - c0
    mon.terminate(); mon.wait(); log.close()
    s = np.array([[float(v) for v in l.split(",")] for l in open(f"{out}.smi") if l.count(",") == 3])
    r = {"requests": n, "p50_s": round(lat[n // 2], 4), "p95_s": round(lat[int(n * .95)], 4), "items_per_s": round(batch * n / wall, 3),
         "host_cores_busy": round(cpu / wall, 2), "peak_allocated_mib": round(torch.cuda.max_memory_allocated() / 2**20),
         "peak_reserved_mib": round(torch.cuda.max_memory_reserved() / 2**20), "smi_used_max_mib": int(s[:, 3].max()),
         "smi_util_gpu_mean": round(float(s[:, 0].mean()), 1), "smi_util_mem_mean": round(float(s[:, 1].mean()), 1),
         "power_w_mean": round(float(s[:, 2].mean()), 1)}
    if name == "text":
        first = timed(batch, 10, new=1)
        r["first_token_p50_s"] = round(first[5], 4)
    try:
        from torch.profiler import ProfilerActivity, profile
        with profile(activities=[ProfilerActivity.CUDA]) as prof:
            t = time.perf_counter(); request(0, batch); torch.cuda.synchronize(); el = time.perf_counter() - t
        prof.export_chrome_trace(f"{out}.trace.json")
        ev = json.load(open(f"{out}.trace.json"))["traceEvents"]
        os.remove(f"{out}.trace.json")
        kern = sorted(e["dur"] for e in ev if e.get("cat") == "kernel")
        if not kern:
            raise RuntimeError("the trace holds no kernel events")
        busy = union([(e["ts"], e["ts"] + e["dur"]) for e in ev if e.get("cat") in ("kernel", "gpu_memcpy", "gpu_memset")])
        r.update(kernels_per_request=len(kern), kernel_us_p50=round(kern[len(kern) // 2], 1), kernel_us_p95=round(kern[int(len(kern) * .95)], 1),
                 kernel_us_max=round(kern[-1], 1), gpu_busy_s=round(busy / 1e6, 4), traced_request_s=round(el, 4))
    except Exception as e:
        r["profiler_error"] = repr(e)
    result[f"batch{batch}"] = r
    print(name, "batch", batch, json.dumps(r), flush=True)

os.remove(f"{out}.smi")
json.dump(result, open(out, "w"), indent=1)
