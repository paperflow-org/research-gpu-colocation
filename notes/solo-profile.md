# Solo profiles of the three models (pilot, 2026-12-23)

Each model alone on one card, closed loop (the next request starts when the last one ends). These are pilot numbers, not study data: no decision rule was frozen when they were taken. They say nothing about colocation, which every hypothesis test is about.

Scripts: `tools/hpc/solo/`. Raw results: `notes/solo-profile/<gpu>/<model>.json`. Jobs: L40S `12869949` (node `d4073`), H200 `12869950` (node `d4077`). Environment: `torch 2.11.0+cu128`, `transformers 5.20.2`, `diffusers 0.43.0`, driver 595.58.03. Requests are those of [study-design.md](study-design.md); 40 requests at batch 1 and 20 at batch 8, one run.

| GPU | Model | Batch | p50 (s) | p95 (s) | Memory used (GiB) | GPU busy | GPU-Util | Kernel time p50 / p95 / max (µs) | Host cores |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| L40S | Text | 1 | 2.42 | 2.42 | 3.9 | 40% | 46% | 1.8 / 37 / 863 | 0.99 |
| L40S | Text | 8 | 3.03 | 3.07 | 4.5 | 45% | 49% | 2.0 / 37 / 960 | 0.99 |
| L40S | Image | 1 | 0.50 | 0.51 | 3.7 | 85% | 87% | 5.4 / 84 / 1304 | 1.17 |
| L40S | Image | 8 | 2.92 | 2.95 | 10.8 | 98% | 98% | 30.3 / 547 / 10536 | 1.03 |
| L40S | ASR | 1 | 0.35 | 0.39 | 2.2 | 33% | 40% | 2.8 / 21 / 224 | 1.36 |
| L40S | ASR | 8 | 0.63 | 0.65 | 2.7 | 54% | 55% | 3.3 / 56 / 923 | 1.4 |
| H200 | Text | 1 | 1.71 | 1.79 | 4.1 | 35% | 53% | 1.8 / 11 / 156 | 0.99 |
| H200 | Text | 8 | 2.08 | 2.15 | 4.7 | 34% | 48% | 2.1 / 11 / 164 | 0.99 |
| H200 | Image | 1 | 0.40 | 0.42 | 3.9 | 76% | 82% | 5.6 / 38 / 1789 | 1.08 |
| H200 | Image | 8 | 1.29 | 1.29 | 11.0 | 96% | 97% | 21.6 / 177 / 5100 | 1.03 |
| H200 | ASR | 1 | 0.31 | 0.36 | 2.4 | 26% | 31% | 3.4 / 9 / 87 | 1.13 |
| H200 | ASR | 8 | 0.46 | 0.48 | 2.9 | 36% | 42% | 3.7 / 23 / 275 | 1.33 |

- "Memory used" is the highest `nvidia-smi` reading, which includes the CUDA context and what PyTorch keeps cached. For the image model at batch 8 PyTorch reserved 10.3 GiB while its tensors peaked at 6.0 GiB.
- "GPU busy" is the time kernels and memory copies ran in one profiled request, divided by the p50 latency without the profiler. It is an estimate.
- The PyTorch profiler reads kernel durations in a job without administrator rights.
- The text model launches about 1650 kernels per generated token from one Python thread, so much of its latency is host time. Another serving stack could behave very differently.
- At batch 1 the H200 is only 1.1 to 1.4 times as fast as the L40S.

## What this changes in the design

- The ASR model does not run long kernels, and the image model does so mainly at batch 8. The long-kernel neighbor is the image model at batch 8.
- Real kernels at batch 1 are far shorter than the 3 to 7 ms loads of the [probe](hpc-probe.md), so the near stop seen there may not appear with these models.
- Estimate, to be tested: on L40S at batch 1 the busy shares add to about 160% when each model runs flat out. At 50% of solo capacity they would add to about 80%, and at 20% to about 30%.
