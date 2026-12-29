# AGENTS.md

A Paperflow study (`STUDY.yaml`, name `gpu-colocation`) of when several small models should share one GPU and which resource caps them. The repository root is the study root; `papers/gpu-colocation/` is the paper that draws on it. `notes/study-design.md` holds the working design notes, including the models and requests of D-001; where it differs from `rules/replica-gain.yaml`, the rule wins. `tools/analysis/` turns the runs in `data/` into the product tables and draws the figures.

## Rules

- Change the study with the `paperflow` CLI and the `paperflow-org:paperflow` Skill Kit declared in `.hagicode/project.yaml`. Do not copy those skills into this repository.
- Freeze a decision rule before its data is collected.
- Keep compute utilization and memory occupancy apart.
- Write everything in English. Commit subjects use conventional prefixes (`feat:`, `docs:`, `chore:`).
- Do not commit model weights, audio or image corpora, `.paperflow/`, secrets or account details.
- GPU runs go to the Explorer cluster (Slurm), through the scripts in `tools/hpc/` (`probe`, `replicas`, `solo`, `threads`). Do not start them unless asked.
- `Dockerfile` builds a static site from the working tree (see README). Build it from a committed state, and pass `--build-arg VIEWER_IMAGE=...` outside the deployment machine.
- `.gitea/workflows/sync-main.yml` fast-forwards GitHub's `main` to the NAS `main`. Push to `origin`; never force-push.

## Checks

```sh
paperflow validate
paperflow paper validate papers/gpu-colocation
```
