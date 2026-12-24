# Study design notes

Working notes. The hypotheses are drafts in `hypotheses/` and their questions are in `questions/`; no decision rule is frozen, so anything here can still change.

## Goal

A GPU is paid for by time. One small model alone often leaves most of it idle. The study should answer:

1. Which resource caps the number of models that can run at once: compute, memory bandwidth or video memory?
2. How can someone tell, before deploying, whether to run several models on one card?
3. What recommendation follows: colocate or not, which models, how many, on which GPU?

The measure of value is the number of GPU-hours needed to serve a given set of request streams within a latency limit.

## Candidate limits

For each model `i`, measured alone at its own request rate:

| Resource | Demand of a combination | Kind of limit |
| --- | --- | --- |
| Video memory | sum of peak memory, including the per-process overhead, over card capacity | hard: the models load or they do not |
| Compute | sum of GPU busy seconds per second of wall time | soft: latency rises before it reaches 100% |
| Memory bandwidth | sum of bytes per second over the card's measured peak | soft |
| Host CPU | sum of CPU cores busy (image decoding, audio features) over cores allocated | to be ruled out, so it is not mistaken for a GPU limit |

The working idea is that the largest of these ratios is the one that binds.

## Proposed decision procedure (to be tested, not a result)

1. Profile each model alone: peak video memory, GPU busy time per request, memory traffic, host CPU, p95 latency.
2. Reject the combination if the memory sum does not fit.
3. Compare the compute and bandwidth sums with thresholds fitted on a training set of combinations.
4. Accept, and name the resource with the least headroom; otherwise recommend fewer models or another card.

## Metrics that mislead

- `nvidia-smi` GPU-Util is the share of time at least one kernel was running. 100% does not mean the card has no room.
- `nvidia-smi` memory utilization is the share of time memory was read or written, not the share of peak bandwidth.
- Some serving frameworks reserve video memory in advance, so the reported use is not what the model needs. Record and cap the setting.

SM activity and DRAM activity need profiling counters (DCGM). A job on Explorer cannot read them (`RmProfilingAdminOnly: 1`, see [hpc-probe.md](hpc-probe.md)). So each model is run beside calibrated compute-heavy and bandwidth-heavy loads and how much it slows is recorded.

## Setups to compare

- One model per card, with batching as far as the latency limit allows.
- Several models taking turns (default time slicing).
- Several models at once (NVIDIA MPS). A job can start MPS on L40S and H200. The probe suggests comparing it with and without a per-client thread limit.

## Factors

| Factor | Levels | Why |
| --- | --- | --- |
| GPU | L40S, H200 | the probe saw the thread limit act differently on the two |
| Sharing mode | time slicing, MPS, MPS with a thread limit (50% for two clients, 33% for three) | the sharing mode changed the probe results most |
| Combination | each pair of the three models, including two copies of one; then triples | pairs fit the rules, triples test them |
| Neighbor task size | neighbor batch 1 and 8 | changes how long each neighbor kernel holds the GPU; the duration is what is recorded |
| Request rate | 20% and 50% of each model's solo capacity, random arrivals | the case of interest is a card one model leaves idle |

Video memory is varied on its own, with idle resident models (H-001). H-003 sweeps the request rate further, from 10% to 80% of solo capacity (Q-005).

Kernel durations are read with the PyTorch profiler, which works in a job without administrator rights. Solo pilot numbers are in [solo-profile.md](solo-profile.md).

Not a full cross. Stage 1 profiles each model alone, stage 2 runs the six pairs in three sharing modes on both cards at one request rate and batch 1, stage 3 varies rate and batch on the pairs that changed most, stage 4 runs the held-out triples.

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
