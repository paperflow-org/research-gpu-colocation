"""One replica of a model: load, signal ready, then serve a closed-loop and an open-loop phase.

The run directory ends in -n<replicas>-b<batch>. All replicas of a run together offer the same open-loop load, and a
replica with batch > 1 takes whatever has arrived, up to its batch size, without waiting for a batch to fill.
With TOTAL set, the closed loop instead serves a fixed number of samples shared equally by the replicas, so every
setting processes the same samples and the time to finish them is the measure.

usage: worker.py <text|image|asr> <run dir> <replica index> <batch size>
"""
import glob, json, os, random, re, sys, time
import numpy as np
import torch

name, run, index, batch, W = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), os.environ["W"]
closed_s, gap_s, open_s = float(os.environ["CLOSED_S"]), 10.0, float(os.environ["OPEN_S"])
replicas = int(re.search(r"-n(\d+)-b\d+$", run).group(1))
# open-loop arrivals per second for the whole card, split evenly over the replicas: about 1.5 (image 1.2) times the
# closed-loop rate one instance reached alone at batch 1 on an L40S (notes/solo-profile.md)
RATE = {"text": 0.62, "image": 2.4, "asr": 4.5}

if name == "text":
    from transformers import AutoModelForCausalLM, AutoTokenizer
    repo, rev = "Qwen/Qwen3-1.7B", "70d244cc86ccca08cf5af4e1e306ecf908b1ad5e"
    tok = AutoTokenizer.from_pretrained(repo, revision=rev)
    model = AutoModelForCausalLM.from_pretrained(repo, revision=rev, dtype=torch.bfloat16).to("cuda").eval()
    ids = tok("A graphics card is shared by several small models that answer requests. " * 80, return_tensors="pt").input_ids[:, :512]
    def request(i, size):
        x = ids.repeat(size, 1).to("cuda")
        model.generate(x, attention_mask=torch.ones_like(x), do_sample=False, min_new_tokens=128, max_new_tokens=128, pad_token_id=tok.pad_token_id)
elif name == "image":
    from diffusers import StableDiffusionPipeline
    model = StableDiffusionPipeline.from_pretrained("stable-diffusion-v1-5/stable-diffusion-v1-5", revision="451f4fe16113bff5a5d2269ed5ad43b0592e9a14",
                                                    variant="fp16", torch_dtype=torch.float16, safety_checker=None, requires_safety_checker=False).to("cuda")
    model.set_progress_bar_config(disable=True)
    prompts = ["a lighthouse on a rocky coast", "a bowl of fruit on a wooden table", "a city street after rain", "a mountain lake at dawn"]
    def request(i, size):
        model([prompts[(i + k) % 4] for k in range(size)], num_inference_steps=20, height=512, width=512,
              generator=torch.Generator("cuda").manual_seed(i))
else:
    from transformers import WhisperForConditionalGeneration, WhisperProcessor
    repo, rev = "openai/whisper-large-v3-turbo", "41f01f3fe87f28c78e2fbf8b568835947dd65ed9"
    proc = WhisperProcessor.from_pretrained(repo, revision=rev)
    model = WhisperForConditionalGeneration.from_pretrained(repo, revision=rev, dtype=torch.float16).to("cuda").eval()
    clips = [np.fromfile(p, dtype=np.float32) for p in sorted(glob.glob(f"{W}/clips/c*.f32"))]
    def request(i, size):
        f = proc([clips[(i + k) % 8] for k in range(size)], sampling_rate=16000, return_tensors="pt").input_features.to("cuda", torch.float16)
        proc.batch_decode(model.generate(f, language="en", task="transcribe", num_beams=1, do_sample=False), skip_special_tokens=True)

def one(i, size=batch):
    request(i, size); torch.cuda.synchronize()

for i in range(3):
    one(i)
open(f"{run}/r{index}.ready", "w").close()
while not os.path.exists(f"{run}/go"):
    time.sleep(0.2)
start = float(open(f"{run}/go").read())

def wait_until(t):
    while (d := t - time.time()) > 0:
        time.sleep(min(d, 0.05))

# closed loop: the next request starts when the last one ends
wait_until(start)
closed, i, served, cpu = [], 0, 0, time.process_time()
total = int(os.environ.get("TOTAL", 0))
share = total // replicas
while served < share if total else time.time() < start + closed_s:
    size = min(batch, share - served) if total else batch
    t = time.time(); one(index * share + served if total else i, size); closed.append(time.time() - t)
    i, served = i + 1, served + size
wall, cpu = time.time() - start, time.process_time() - cpu
result = {"model": name, "replica": index, "batch": batch, "gpu": torch.cuda.get_device_name(), "closed_latencies_s": closed,
          "items_per_s": served / wall, "items": served, "wall_s": wall, "host_cores_busy": cpu / wall}

# open loop: seeded random arrivals, latency counts from the arrival; requests still queued at the cutoff are counted, not served
if open_s:
    begin = start + closed_s + gap_s
    rng, t, arrivals = random.Random(f"{name}-{index}"), 0.0, []
    while (t := t + rng.expovariate(RATE[name] / replicas)) < open_s:
        arrivals.append(begin + t)
    late, lat = time.time() > begin, []
    i, k = 0, 0
    while k < len(arrivals) and time.time() <= begin + open_s + 15:
        wait_until(arrivals[k])
        n = 1
        while n < batch and k + n < len(arrivals) and arrivals[k + n] <= time.time():
            n += 1
        one(i, n); done = time.time()
        lat += [done - a for a in arrivals[k:k + n]]
        i, k = i + 1, k + n
    result |= {"open_latencies_s": lat, "open_arrivals": len(arrivals), "late_start": late}
# GPU busy share of one instance, the predictor of hypothesis H-005: kernel and copy time of one request over its wall time
if replicas == 1:
    try:
        from torch.profiler import ProfilerActivity, profile
        with profile(activities=[ProfilerActivity.CUDA]) as prof:
            t = time.time(); one(0); el = time.time() - t
        prof.export_chrome_trace(f"{run}/trace.json")
        spans = sorted((e["ts"], e["ts"] + e["dur"]) for e in json.load(open(f"{run}/trace.json"))["traceEvents"]
                       if e.get("cat") in ("kernel", "gpu_memcpy", "gpu_memset"))
        os.remove(f"{run}/trace.json")
        busy, end = 0.0, 0.0
        for a, b in spans:
            if b > end:
                busy += b - max(a, end); end = b
        # wall time without the profiler, from the closed loop, so tracing overhead does not lower the share
        result["gpu_busy_share"] = busy / 1e6 / sorted(closed)[len(closed) // 2]
        result["traced_request_s"] = el
    except Exception as e:
        result["profiler_error"] = repr(e)
json.dump(result, open(f"{run}/r{index}.json", "w"))
