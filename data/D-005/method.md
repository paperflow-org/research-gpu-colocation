# D-005 Collection protocol

The L40S part of the control of [D-002](../D-002/method.md), repeated with both thread settings taking turns on one node. Written on 2026-12-28, after the results of D-002, [D-003](../D-003/method.md) and [D-004](../D-004/method.md) had been seen and before any run of this dataset. Exploratory: the decision rule of H-006 stays frozen and its verdict is not judged again on these runs.

## Why

The default runs behind D-002's comparison are those of [D-001](../D-001/method.md), made earlier on two nodes with two driver versions, and the limited runs were made later on one node. A difference between the arms may come from the node, the driver or the day as well as from the threads.

## Two arms on one node

Five runs keep the thread settings of D-001 (`default`) and five limit each process of an n-process setting to 16/n threads (`limited`), taking turns. All ten are asked of d4050, which ran D-002 and part of D-001. Each run is one Slurm job holding all 14 settings. Model, `worker.py`, `summarize.py`, settings, sample count, MPS, resources of the job and seeds of the setting order are those of D-001.

Script: [tools/hpc/threads/pair.sbatch](../../tools/hpc/threads/pair.sbatch) with `CARD=l40s`, submitted by [drive-pair.sbatch](../../tools/hpc/threads/drive-pair.sbatch). `run.txt` records the arm, node, card and driver. A run without `done` is run again; failed settings and failures of the cluster are treated as in D-001.

## How it is read

As in D-004: [tools/analysis/thread_check.py](../../tools/analysis/thread_check.py) applies the computations of the rule [replica-gain](../../rules/replica-gain.yaml) to each arm, the limit coming from 1x1 of that arm. An arm has an outcome only if the case computed with any one run left out (as in [tools/analysis/robustness.py](../../tools/analysis/robustness.py), with the rule's t quantile of 2.776) is the same as with all five. Fixed before the data:

- L40S shows the pattern of D-001's refuting case here only if the `default` arm has it: the case idle and the whole 95% interval of G below 1.2. If it does not, this is reported and the `limited` arm is described on its own.
- If it does, and the `limited` arm is still idle with the whole interval of G at least 1.2, CPU threading accounts at least in part for the pattern.
- If the `limited` arm is still idle with the whole interval below 1.2, limiting the threads does not remove it.
- Otherwise, including an arm without an outcome or a case that is no longer idle, the control does not decide, and the paper says so.

D-002's result is reported beside this one, whichever way this one comes out.
