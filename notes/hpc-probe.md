# Explorer capability probe (2026-12-23)

A probe of what the cluster allows, not study data. It used synthetic loads, short runs (10 s per setup) and mostly one run each. It was seen before any decision rule was frozen; do not cite these numbers as results.

Scripts: `tools/hpc/probe/` (`probe.sbatch`, `bench.py`). Environment: Python 3.13.5, `torch 2.11.0+cu128`, driver 595.58.03, `sharing` partition.

## Hardware and permissions

| | L40S | H200 NVL | RTX6000 |
| --- | --- | --- | --- |
| Name from `nvidia-smi` | NVIDIA L40S | NVIDIA H200 NVL | RTX PRO 6000 Blackwell Server Edition |
| Video memory (MiB) | 46068 | 143771 | 97887 |
| NVIDIA MPS starts in a job | yes | yes | daemon starts, CUDA does not |
| `RmProfilingAdminOnly` | 1 | 1 | 1 |
| Copy bandwidth, solo (GB/s) | 648 | 4042 | not measured |
| FP16 matmul, solo (TFLOPS) | 166 to 170 | 591 | not measured |

- With `RmProfilingAdminOnly: 1` a user job cannot read profiling counters, so SM activity and DRAM activity are not available. `nvidia-smi dmon --gpm-metrics` printed `-` while idle and no rows under load.
- RTX6000: CUDA failed to initialise ("CUDA unknown error") on nodes `d4075` and `d4078`. The cause is not known. The third node, `d4074`, was not tried: the study owner dropped RTX6000 on 2026-12-23 and the queued job was cancelled.

## Two processes on one card

Speed of each process as a share of its own solo speed. `light` is 200 tiny kernels per request, `heavy` one large FP16 matmul, `bw` a 1 GiB copy.

| Pair | L40S time slicing | L40S MPS | L40S MPS 50% | H200 time slicing | H200 MPS | H200 MPS 50% |
| --- | --- | --- | --- | --- | --- | --- |
| light + light | 86 / 86 | 100 / 100 | 100 / 99 | 60 / 60 | 98 / 98 | 99 / 99 |
| light + heavy | 33 / 93 | 5 / 100 | 100 / 92 | 26 / 79 | 9 / 100 | 99 / 67 |
| light + bw | 37 / 77 | 1 / 100 | 31 / 101 | 52 / 44 | 3 / 100 | 97 / 85 |
| heavy + heavy | 49 / 49 | 50 / 50 | 52 / 52 | 48 / 48 | 48 / 48 | 48 / 48 |
| bw + bw | 46 / 46 | 50 / 50 | not run | 39 / 39 | 51 / 51 | not run |

"MPS 50%" sets `CUDA_MPS_ACTIVE_THREAD_PERCENTAGE=50` for each client. The L40S time-slicing and MPS columns were run twice with close results; the 50% column and H200 were run once.

## GPU-Util

Alone on an L40S, `light` showed 45 to 46% GPU-Util at about 95 W, `heavy` 100% at 350 W. Two `light` processes under MPS showed 65 to 69% while each ran at full solo speed.

## What this suggests for the design (proposals, not agreed)

- Under MPS without a limit, a process with many small kernels nearly stopped beside a neighbor with large ones. A sum of compute and bandwidth demand does not describe this. Candidate extra factors: the size of the neighbor's kernels and the MPS thread percentage.
- The effect of the thread limit differed between L40S and H200, so thresholds fitted on one card may not carry to another.
- Without counters, per-model sensitivity has to be measured by running it beside calibrated loads.
