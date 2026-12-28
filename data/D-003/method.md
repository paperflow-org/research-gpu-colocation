# D-003 Collection protocol

The H200 part of the control of [D-002](../D-002/method.md), moved to the `gpu-short` partition on 2026-12-27, before any H200 control run had started: the two runs submitted to `sharing` had been queued for more than 40 hours, every GPU of its one H200 node taken. Exploratory: the decision rule of H-006 stays frozen and its verdict is not judged again on these runs.

## Two arms on the same hardware

The H200 nodes of `gpu-short` hold another card and host than the H200 runs of [D-001](../D-001/method.md), so a thread-limited run there cannot be set beside D-001. Both arms are collected: five runs with the thread settings left as in D-001 (`default`) and five with each process of an n-process setting limited to 16/n threads (`limited`), taking turns in one queue. Each run is one Slurm job holding all 14 settings. Model, `worker.py`, `summarize.py`, settings, sample count, MPS, resources of the job and seeds of the setting order are those of D-001.

Script: [tools/hpc/threads/pair.sbatch](../../tools/hpc/threads/pair.sbatch), submitted by [drive-short.sbatch](../../tools/hpc/threads/drive-short.sbatch). `run.txt` records the arm, node, card and driver. A run without `done` is run again; failed settings and failures of the cluster are treated as in D-001.

## How it is read

[tools/analysis/thread_check.py](../../tools/analysis/thread_check.py) applies the computations of the rule [replica-gain](../../rules/replica-gain.yaml) to each arm, the limit coming from 1x1 of that arm. Fixed before the data:

- The pair speaks to the H200 refuting case of D-001 only if the `default` arm shows it here too: the case idle and the whole 95% interval of G below 1.2. If it does not, this is reported and the `limited` arm is described on its own.
- If it does, and the `limited` arm is still idle with the whole interval of G at least 1.2, CPU threading accounts at least in part for the refuting case.
- If the whole interval of the `limited` arm is below 1.2, limiting the threads does not remove the refuting case.
- Otherwise, including a case that is no longer idle, the control does not decide, and the paper says so.
