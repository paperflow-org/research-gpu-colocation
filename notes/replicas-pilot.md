# Replicas against batching (pilot, 2026-12-24)

One L40S, node `d4050` for all four jobs, one run per setting, 40 s of closed-loop load. These are pilot numbers, not study data: no decision rule was frozen when they were taken.

Jobs: time slicing `12873942`, MPS `12873943`, MPS with a thread limit of 100/N `12873944`, batched instances and batched replicas under MPS `12877607`. All 48 settings finished. Scripts: `tools/hpc/replicas/`. Raw numbers per setting: [replicas-pilot/results.json](replicas-pilot/results.json).

## Throughput at full load (items per second) and p95 latency (s)

| Setting (processes x batch) | Text | Image | Speech recognition |
| --- | --- | --- | --- |
| 1 x 1 | 0.62, 1.61 | 2.14, 0.47 | 3.58, 0.34 |
| 2 x 1 (MPS, limit) | 1.21, 1.67 | 2.37, 0.86 | 4.21, 0.61 |
| 4 x 1 (MPS, limit) | 1.42, 2.88 | 2.35, 1.73 | 6.09, 0.80 |
| 8 x 1 (MPS, limit) | 1.55, 5.21 | 2.28, 3.56 | 6.57, 1.50 |
| 8 x 1 (time slicing) | 0.82, 9.74 | 2.02, 4.04 | 4.72, 2.20 |
| 1 x 4 | 2.31, 1.78 | 2.70, 1.50 | 10.50, 0.39 |
| 1 x 8 | 4.56, 1.77 | 2.73, 2.94 | 16.41, 0.49 |
| 2 x 4 | 4.10, 1.96 | 2.74, 2.95 | 13.51, 0.71 |
| 4 x 2 | 2.67, 3.04 | 2.57, 3.15 | 10.56, 0.92 |

## What it shows

- Replicas at batch 1 raise total throughput over one unbatched instance (MPS: text up to 2.5 times, speech recognition 1.8 times, image 1.15 times), and each request gets slower.
- With the same number of requests in flight (4 or 8), one batched instance served at least as much as any split into replicas, except image at 8, where 2 x 4 and 1 x 8 are equal (2.74 and 2.73).
- Two batched replicas beat one instance at the same batch size for text (2 x 4 against 1 x 4, 1.8 times) and speech recognition (1.3 times), but not the instance with twice the batch.
- Video memory: 8 replicas took 28 to 31 GiB for text, 15 to 18 for speech recognition and 26 to 30 for image; one instance at batch 8 took 4.5, 2.7 and 10.8 GiB.
- `nvidia-smi` GPU-Util was about 97% for text with 8 replicas, which served a third of what one instance at batch 8 served at 83%.

## For H-005

No setting showed replicas beating the best batched instance. The hypothesis is not tested either way: at batch 8 the single instance's busy share was 77% for text and 70% for speech recognition, inside the range where nothing is predicted, and batch 8 may not be the best batch. Image had a share of 94% at batch 1; its replicas gained 15% there, which a latency limit of 1.5 times the solo p95 excludes.

## Limits

- Batches above 8, and replicas at batch 8, were not run.
- The text model is bound by the host CPU: one unbatched instance served 0.62 requests per second here and 0.41 in the [solo profile](solo-profile.md) on another node.
- The open-loop p95 values are not compared: each setting drew its own arrival sequence (32 to 48 text requests, 138 to 183 image requests).
