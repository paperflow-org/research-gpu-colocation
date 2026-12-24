# Study design notes

The study closed on 2026-12-24 (see [conclusion.md](conclusion.md)) and reopened the same day as a demonstration study. For H-006 the settings, the latency limit and the analysis are those of the rule [replica-gain](../rules/replica-gain.yaml), which takes precedence over what follows.

Working notes. The hypotheses are drafts in `hypotheses/` and their questions are in `questions/`; no decision rule is frozen, so anything here can still change.

## Goal

A GPU is paid for by time. One small model alone often leaves most of it idle. There are two ways to fill it with one model: batching in one process, which loads the weights once, or several processes (replicas), each loading them again. The main question is when replicas beat batching. Different models are not mixed on a card. The study should answer:

1. When do replicas serve more requests within the latency limit than one instance with batching?
2. Can that be told before deploying, from one measurement of one instance?
3. Which resource decides it (compute, memory bandwidth, video memory or host CPU), and what should be run on which GPU?

The measure of value is the number of GPU-hours needed to serve a given set of request streams within a latency limit.

## Candidate limits

For N replicas, from one instance measured alone:

| Resource | Demand of N replicas | Kind of limit |
| --- | --- | --- |
| Video memory | N times the peak memory of one process, its overhead included, over card capacity | hard: the replicas load or they do not |
| Compute | N times the GPU busy seconds per second of one stream | soft: latency rises before it reaches 100% |
| Memory bandwidth | not measurable without counters; each model's slowdown beside a calibrated bandwidth-heavy load stands in | soft |
| Host CPU | N times the CPU cores one replica keeps busy, over cores allocated | to be ruled out, so it is not mistaken for a GPU limit |

The working idea is that the largest of these ratios is the one that binds.

## Proposed decision procedure (to be tested, not a result)

1. Profile one instance at each batch size and keep the best one within the latency limit.
2. Read its GPU busy share from the PyTorch profiler.
3. A high share: batch, do not add processes. A low share: add processes under MPS, as many as fit in video memory (H-005 holds the proposed bounds).

## Metrics that mislead

- `nvidia-smi` GPU-Util is the share of time at least one kernel was running. 100% does not mean the card has no room.
- `nvidia-smi` memory utilization is the share of time memory was read or written, not the share of peak bandwidth.
- Some serving frameworks reserve video memory in advance, so the reported use is not what the model needs. Record and cap the setting.

SM activity and DRAM activity need profiling counters (DCGM). A job on Explorer cannot read them (`RmProfilingAdminOnly: 1`, see [hpc-probe.md](hpc-probe.md)). So each model is run beside calibrated compute-heavy and bandwidth-heavy loads and how much it slows is recorded.

## Setups to compare

- One instance per card, with batching as far as the latency limit allows. This is the baseline replicas have to beat: one instance loads the weights once, N replicas load them N times.
- Replicas taking turns (default time slicing).
- Replicas at once (NVIDIA MPS), with and without a per-client thread limit of 100/N.

## Factors

| Factor | Levels | Why |
| --- | --- | --- |
| GPU | L40S, H200 | the probe saw the thread limit act differently on the two |
| Sharing mode | time slicing, MPS, MPS with a thread limit of 100/N | the sharing mode changed the probe results most |
| Processes N and batch B | N x B = 4 and 8 split as (1,8), (2,4), (4,2), (8,1) and (1,4), (4,1) | the same total in flight, split two ways |
| Batch size of the single instance | 1, 2, 4, 8 | the best one within the limit is the baseline |
| Request rate | one rate for the whole card, split over the processes, random arrivals; a process takes what has arrived, up to its batch | below capacity, replicas need not wait for a batch |

Video memory is varied on its own, with idle resident models (H-001). H-003 sweeps the request rate further, from 10% to 80% of solo capacity (Q-005).

Kernel durations are read with the PyTorch profiler, which works in a job without administrator rights. Solo pilot numbers are in [solo-profile.md](solo-profile.md).

Throughput is measured on a fixed sample count, set by the study owner on 2026-12-24: every setting processes the same 256 samples, shared equally by its processes, and the figure is 256 over the time of the slowest process, with model loading timed beside it (`tools/hpc/replicas/total.sbatch`, one job per model so its settings share a node). The samples repeat one text prompt, four image prompts and eight audio clips.

Not a full cross. Stage 1 profiles one instance of each model at batch 1 to 8, stage 2 runs replicas at batch 1 in three sharing modes and the splits above under MPS, stage 3 varies the request rate where stage 2 changed most, stage 4 runs the held-out settings and the H200. The stage 2 pilot on L40S is in `tools/hpc/replicas/`.

The proposed latency limit matters here: at batch 8 the image model takes 2.95 s on L40S against 0.51 s at batch 1, so a limit of 1.5 times the solo p95 leaves it almost no room to batch.

## Models and requests

| Workload | Model (Hugging Face, revision) | License | Weights as loaded | One request |
| --- | --- | --- | --- | --- |
| Text | `Qwen/Qwen3-1.7B` `70d244cc86ccca08cf5af4e1e306ecf908b1ad5e` | Apache-2.0 | about 4.1 GB (BF16) | 512 tokens in, 128 out, greedy, end-of-sequence ignored |
| Image generation | `stable-diffusion-v1-5/stable-diffusion-v1-5` `451f4fe16113bff5a5d2269ed5ad43b0592e9a14` | CreativeML OpenRAIL-M | about 2.1 GB (fp16, no safety checker) | 512x512, 20 steps, fixed prompts and seeds |
| ASR | `openai/whisper-large-v3-turbo` `41f01f3fe87f28c78e2fbf8b568835947dd65ed9` | MIT | about 1.6 GB (fp16) | one 30 s English clip, greedy |

Weight sizes are from the model repositories, not measured video memory. The models run with `transformers` and `diffusers`, which do not reserve video memory in advance. The ASR clips are to come from the court recordings used in [research-asr-compressed-audio](https://github.com/paperflow-org/research-asr-compressed-audio).

## Open decisions

- The latency limit (proposed: p95 at most 1.5 times the solo p95).
- The margins in H-001 (5%) and H-003 (half the GPU-hours).
- Whether the image workload should be generation (chosen here) or image understanding (for example `HuggingFaceTB/SmolVLM2-2.2B-Instruct`).
- Whether PCIe transfer matters enough to be measured as its own limit.

## GPUs seen on Explorer

`sinfo` on 2026-12-23 listed these GPU types, among others: `l40s`, `rtx6000`, `l40`, `a30`, `a5000`, `a6000`, `a100`, `h100`, `h200`, `t4`. `l40s` and `rtx6000` are in the `sharing` partition, which has a 1 hour limit, so runs have to be split into short units.

The study runs on L40S and H200. RTX6000 was dropped on 2026-12-23 by the study owner; what the probe found about it stays in [hpc-probe.md](hpc-probe.md).
