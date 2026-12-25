# D-001 Collection protocol

Collection starts only after the decision rule of H-006 is frozen (commit `815d9c9`, 2026-12-24); the pilot runs in `notes/` are not part of this dataset.

One run is one Slurm job on Explorer holding every setting of one model on one card (L40S or H200) under NVIDIA MPS. Each setting (processes x batch) finishes the same 256 samples, shared equally by its processes, all waiting at the start. Five runs per model and card, the setting order shuffled with the repeat number as seed. Settings, latency limit and analysis are in the rule [replica-gain](../../rules/replica-gain.yaml); models and requests are in [notes/study-design.md](../../notes/study-design.md).

Scripts: [tools/hpc/replicas/total.sbatch](../../tools/hpc/replicas/total.sbatch) is one run; [drive.sbatch](../../tools/hpc/replicas/drive.sbatch) submits the 30 runs within the limits of the `sharing` partition. Each run records its job, node, GPU, driver, package versions, setting order, commit and script hashes in `run.txt`, one line per setting in `results.txt`, every latency in the `r*.json` of its setting, and ends with a `done` file that names the settings that failed.

A run that ends without `done` is run again. A failed setting is read in `failed.txt`: a lack of resources counts against the setting (rule `replica-gain`), a failure of the cluster means the whole run is repeated. Either is recorded in `runs.csv`. Runs under `out/smoke` check the script and are never study data.

`raw/` holds the run folders as fetched from the cluster, and `raw/jobs.txt` the driver's submissions. Process logs, MPS logs and start markers are left out: the logs name the cluster account. The last run, `h200-asr-r5`, was submitted by hand so that it did not depend on the driver.

Analysis: [tools/analysis/replica_gain.py](../../tools/analysis/replica_gain.py) writes `derived/settings.csv` and the tables of P-001 and P-002 from `raw/`, only when all 30 runs are there. It was written after the rule was frozen and tested on made-up runs ([test_replica_gain.py](../../tools/analysis/test_replica_gain.py)), before any analysis of the collected values; a few throughput lines of single runs had been seen while the jobs were watched. The rule does not name a percentile method, and the script takes the nearest rank, as the collection script does.
