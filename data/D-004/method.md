# D-004 Collection protocol

The control of [D-002](../D-002/method.md) on an L40 of the `sharing` partition, added on 2026-12-28 at the study owner's request. Written after the A5000 results of [D-003](../D-003/method.md) had been seen and before any run of this dataset. Exploratory: the decision rule of H-006 stays frozen and its verdict is not judged again on these runs.

## Why this card

The card was to be an RTX PRO 6000 Blackwell. CUDA failed to initialise on two of its three nodes and the third was held by other work; the queued test job had not started after several hours. The study owner replaced it with the L40 before any run. The L40 has 48 GB and is of the same generation as the L40S; its hosts, d3230 and d3231, have 36 cores.

## Two arms on the same card

As in D-003: D-001 has no run on this card, so five runs keep the thread settings of D-001 (`default`) and five limit each process of an n-process setting to 16/n threads (`limited`), taking turns. Each run is one Slurm job holding all 14 settings. Model, `worker.py`, `summarize.py`, settings, sample count, MPS, resources of the job and seeds of the setting order are those of D-001.

Script: [tools/hpc/threads/pair.sbatch](../../tools/hpc/threads/pair.sbatch) with `CARD=l40`, submitted by [drive-pair.sbatch](../../tools/hpc/threads/drive-pair.sbatch). No separate test run: the same scripts ran on the A5000. `run.txt` records the arm, node, card and driver. A run without `done` is run again; failed settings and failures of the cluster are treated as in D-001.

## How it is read

[tools/analysis/thread_check.py](../../tools/analysis/thread_check.py) applies the computations of the rule [replica-gain](../../rules/replica-gain.yaml) to each arm, the limit coming from 1x1 of that arm. This card is not a case of H-006, and nothing here speaks to the H200 refuting case of D-001.

On the A5000 the outcome of one arm changed when a single run was left out, so one condition is added to the reading of D-003: an arm has an outcome only if the case computed with any one run left out (as in [tools/analysis/robustness.py](../../tools/analysis/robustness.py)) is the same as with all five. Fixed before the data:

- This card shows the pattern of D-001's refuting cases only if the `default` arm has it: the case idle and the whole 95% interval of G below 1.2. If it does not, this is reported and the `limited` arm is described on its own.
- If it does, and the `limited` arm is still idle with the whole interval of G at least 1.2, CPU threading accounts at least in part for the pattern on this card.
- If the `limited` arm is still idle with the whole interval below 1.2, limiting the threads does not remove it.
- Otherwise, including an arm without an outcome or a case that is no longer idle, the control does not decide, and the paper says so.
