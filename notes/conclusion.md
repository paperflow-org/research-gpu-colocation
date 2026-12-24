# Conclusion (study closed 2026-12-24)

Reopened the same day by the study owner as a demonstration study with its own data (H-006). This page records the state at the close, on pilot numbers.

The study owner closed the study. Its results are not put forward as new findings: batching against several processes on one GPU is already reported, and the pilot found no case that departs from it.

## Question

A GPU is paid for by time and one small model often leaves it idle. Should the model run as several processes on the card, or as one process with batching?

## Answer for one small model with requests waiting

- Batch in one process first. It was the fastest setting for text and speech recognition, and image generation stayed between 2.1 and 2.7 images per second in every MPS setting.
- Run more processes only where the serving software cannot batch. Use MPS: under default time slicing the gain was small or negative.
- A latency limit caps the batch. Within 1.5 times the solo p95, the fastest setting measured was batch 16 for text, batch 4 for speech recognition and batch 1 for image generation; no setting with several processes within that limit was faster.

Seconds to finish 256 samples on one L40S (full table in [total-256.md](total-256.md)):

| Setting | Text | Image | Speech recognition |
| --- | --- | --- | --- |
| 1 process, batch 1 | 411.9 | 120.3 | 67.6 |
| Fastest setting with several processes at batch 1 | 182.6 | 104.6 | 38.8 |
| 1 process, batch 32 | 20.7 | 98.2 | 9.7 |

## Prior work

- One batched copy of Whisper did more work than eight copies under MPS (S-017).
- Processes added after choosing a batch size raised LLM throughput where gaps were left (S-018).
- Batch size and process count are already chosen together from profiles (S-019) or from fitted models (S-020), and more processes are observed to stop helping once the GPU is full (S-019).
- Predicting whether different models can share a card without hardware counters is also reported, for vision models (S-002).

## Status of the hypotheses

No decision rule was frozen, so no hypothesis has a verdict.

- H-002 and H-004 were retired when the question changed. H-005 was retired at closing.
- H-001 (idle resident models) and H-003 (GPU-hours against load) stay drafts and were not run.

## Limits

- One run per setting, on one GPU type, with three models. The fixed-sample runs and the [replica pilot](replicas-pilot.md) are pilot numbers.
- All samples were waiting at the start, so every batch was full. Text samples had equal lengths, speech recognition repeated eight clips and image generation four prompts.
- The text model is bound by the host CPU, so its figures change with the node.
- Different models on one card were never measured: they cannot share a batch.
- Whether batching changes the output of a model, or its quality, was not measured.
