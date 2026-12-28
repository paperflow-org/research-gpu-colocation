# D-003 Collection protocol

The control of [D-002](../D-002/method.md) on a second card, an RTX A5000 of the `sharing` partition. Written on 2026-12-27, before any run of this dataset. Exploratory: the decision rule of H-006 stays frozen and its verdict is not judged again on these runs.

## Why this card

The second card was to be the H200. Its two runs in `sharing` queued for more than 40 hours, and eight runs then queued in `gpu-short` for about 5 hours; none started. The study owner chose another card of `sharing` instead. Of the cards with free GPUs, the V100 cannot run the torch build of the environment, the RTX PRO 6000 Blackwell failed to initialise CUDA on both nodes tried, and the A5000 ran a probe. It has 24 GB; the largest setting took about 18 GB on L40S.

## Two arms on the same card

D-001 has no run on this card, so both arms are collected on it: five runs with the thread settings left as in D-001 (`default`) and five with each process of an n-process setting limited to 16/n threads (`limited`), taking turns in one queue. Each run is one Slurm job holding all 14 settings. Model, `worker.py`, `summarize.py`, settings, sample count, MPS, resources of the job and seeds of the setting order are those of D-001.

Script: [tools/hpc/threads/pair.sbatch](../../tools/hpc/threads/pair.sbatch), submitted by [drive-pair.sbatch](../../tools/hpc/threads/drive-pair.sbatch). `run.txt` records the arm, node, card and driver. A run without `done` is run again; failed settings and failures of the cluster are treated as in D-001.

## How it is read

[tools/analysis/thread_check.py](../../tools/analysis/thread_check.py) applies the computations of the rule [replica-gain](../../rules/replica-gain.yaml) to each arm, the limit coming from 1x1 of that arm. The A5000 is not a case of H-006, and nothing here speaks to the H200 refuting case of D-001, which has not been rerun. Fixed before the data:

- This card shows the pattern of D-001's refuting cases only if the `default` arm does: the case idle and the whole 95% interval of G below 1.2. If it does not, this is reported and the `limited` arm is described on its own.
- If it does, and the `limited` arm is still idle with the whole interval of G at least 1.2, CPU threading accounts at least in part for the pattern on this card.
- If the whole interval of the `limited` arm is below 1.2, limiting the threads does not remove it.
- Otherwise, including a case that is no longer idle, the control does not decide, and the paper says so.
