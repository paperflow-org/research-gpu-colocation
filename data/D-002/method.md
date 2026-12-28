# D-002 Collection protocol

A control for the speech recognition runs of [D-001](../D-001/method.md), written after D-001 was analysed and after the second AI review (comment V-014), and before any run of this dataset. It is exploratory: the decision rule of H-006 stays frozen and its verdict is not judged again on these runs.

## Why

In D-001 the job had 16 CPU cores and set no thread limit. One speech recognition process kept under 2 cores busy, two processes about 9 and four about 13 (`host_cores_busy` in the raw results), and the timed call includes audio feature extraction on the CPU. Several processes may therefore have missed the latency limit because they competed for the CPU, not for the GPU.

## What changes

One thing: each process of a setting with n processes gets 16/n threads (`OMP_NUM_THREADS`, `MKL_NUM_THREADS`, `OPENBLAS_NUM_THREADS`, `RAYON_NUM_THREADS`), so a single process gets 16. Model, `worker.py`, `summarize.py`, settings, sample count, MPS, resources of the job and seeds of the setting order are those of D-001. Five runs on L40S and five on H200, each one Slurm job holding all 14 settings, in the `sharing` partition. `run.txt` also records torch's default thread count, which is what the runs of D-001 had.

Script: [tools/hpc/threads/total.sbatch](../../tools/hpc/threads/total.sbatch), submitted by [drive.sbatch](../../tools/hpc/threads/drive.sbatch). Runs under `out/smoke` check the script and are never study data. A run without `done` is run again; failed settings and failures of the cluster are treated as in D-001.

## How it is read

[tools/analysis/thread_check.py](../../tools/analysis/thread_check.py) applies the computations of the rule [replica-gain](../../rules/replica-gain.yaml) to these runs, the limit coming from 1x1 of these runs, and sets them beside D-001. Fixed before the data, per card:

- If the case is still idle and the whole 95% interval of G is at least 1.2, CPU threading accounts at least in part for the refuting case of D-001.
- If the whole interval is below 1.2 (G is 0 when no setting with several processes is within the limit), limiting the threads does not remove the refuting case.
- Otherwise, including a case that is no longer idle, the control does not decide, and the paper says so.

Limiting threads is one remedy. Running all processes on the same 16 cores stays as it was, so a result like D-001's does not show that the CPU plays no part.

## Added on 2026-12-27: L40S first

The five L40S runs were complete on 2026-12-26. The five H200 runs were still waiting in the `sharing` queue a day after they were submitted, every GPU of its one H200 node taken. The L40S runs are therefore analysed and reported on their own (`thread_check.py --cards l40s`), with the computations and the reading fixed above; H200 is added when its runs are there. The robustness table ([tools/analysis/robustness.py](../../tools/analysis/robustness.py)) was written after the L40S values had been seen.

`raw/` holds the run folders as fetched, without process logs, MPS logs and start markers, and `raw/jobs.txt` the submissions of the driver.

## Added on 2026-12-27: H200 moved to gpu-short

No H200 run of this dataset started in `sharing`; the queued jobs were cancelled. This dataset holds the L40S runs only. No H200 control run has started in either partition; the control on a second card is [D-003](../D-003/method.md), on an RTX A5000.
