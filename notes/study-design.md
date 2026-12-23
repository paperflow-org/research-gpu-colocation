# Study design notes

Working notes, not study records. Nothing here is a hypothesis, a decision rule or a result until it is written with `paperflow` and agreed by the study owner.

## Research question

When models are small enough that one GPU can hold several of them, how do bandwidth and occupancy affect response latency?

## Scope asked for

- Workloads: text, image, ASR.
- Hardware: several GPU types on the HPC cluster (Northeastern Explorer), including L40S and RTX6000.

## Terms to keep apart

- **Compute utilization**: how busy the GPU cores are.
- **Memory occupancy**: how much VRAM is in use. A card can be full and idle, so the two are recorded and reported separately.
- **Bandwidth**: assumed to mean GPU memory bandwidth. PCIe transfer (model loading, input upload) is recorded separately. To be confirmed.

## Candidate factors and measures

- Factors: number of co-located models, mix of workloads, concurrent requests, batch size, GPU type, whether NVIDIA MPS is used.
- Measures: end-to-end latency (p50, p95, p99), time to first token for text, real-time factor for ASR, throughput, compute utilization, memory-controller utilization, VRAM used, power.
- Baseline: each model alone on the same card with the same requests.

## Candidate hypotheses (to be decided)

1. With enough VRAM for all models, p95 latency still rises as more of them serve requests at once.
2. The rise depends more on memory bandwidth demand than on VRAM occupancy.
3. The GPU types rank differently for text, image and ASR workloads.

## GPUs seen on Explorer

`sinfo` on 2026-12-23 listed these GPU types, among others: `l40s`, `rtx6000`, `l40`, `a30`, `a5000`, `a6000`, `a100`, `h100`, `h200`, `t4`. `l40s` and `rtx6000` are in the `sharing` partition, which has a 1 hour limit, so runs have to be split into short units.

Which card `rtx6000` is (Quadro RTX 6000, or a newer RTX 6000) and its memory size are not verified. Read them with `nvidia-smi` on a node before writing them into the study.

## Open decisions

- Which models stand for each workload.
- How requests arrive (closed loop or an arrival rate).
- What bandwidth is varied by: GPU type only, or also a controlled background load.
