# AGENTS.md

A Paperflow study (`STUDY.yaml`, name `gpu-colocation`) of how bandwidth and occupancy affect response latency when several small models share one GPU. The repository root is the study root; `papers/gpu-colocation/` is the paper that draws on it. `notes/study-design.md` holds the plan that is not yet a study record.

## Rules

- Change the study with the `paperflow` CLI and the `paperflow-org:paperflow` Skill Kit declared in `.hagicode/project.yaml`. Do not copy those skills into this repository.
- Freeze a decision rule before its data is collected.
- Keep compute utilization and memory occupancy apart.
- Write everything in English. Commit subjects use conventional prefixes (`feat:`, `docs:`, `chore:`).
- Do not commit model weights, audio or image corpora, `.paperflow/`, secrets or account details.
- GPU runs go to the Explorer cluster (Slurm). Do not start them unless asked.
- `.gitea/workflows/sync-main.yml` fast-forwards GitHub's `main` to the NAS `main`. Push to `origin`; never force-push.

## Checks

```sh
paperflow validate
paperflow paper validate papers/gpu-colocation
```
