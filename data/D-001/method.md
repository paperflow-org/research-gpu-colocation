# D-001 Collection protocol

Not collected yet. Collection starts only after the decision rule of H-006 is frozen; the pilot runs in `notes/` are not part of this dataset.

One run is one Slurm job on Explorer holding every setting of one model on one card (L40S or H200) under NVIDIA MPS. Each setting (processes x batch) finishes the same 256 samples, shared equally by its processes, all waiting at the start. Five runs per model and card, the setting order shuffled with the repeat number as seed. Settings, latency limit and analysis are in the rule [replica-gain](../../rules/replica-gain.yaml); models and requests are in [notes/study-design.md](../../notes/study-design.md).

The collection script grows out of `tools/hpc/replicas/total.sbatch`, which does not yet repeat, shuffle, run settings `1x2` and `2x2`, or take the card as a parameter.
