# Research GPU colocation

A study, built with [Paperflow](https://github.com/paperflow-org/paperflow), of when several processes of one small model beat one process with batching on a GPU that is paid for by time: which resource decides it (compute, memory bandwidth or video memory), how to tell before deploying, and what to recommend.

**Status: reopened on 2026-12-24 as a demonstration study.** It collects its own data on a question that others have already studied, and its results are not put forward as new findings. The earlier close is recorded in [notes/conclusion.md](notes/conclusion.md).

## State

H-006 takes over the prediction of H-005 ([rule](rules/replica-gain.yaml)). Its decision rule was frozen on 2026-12-24, before its data was collected; all 30 runs are in [data/D-001](data/D-001/method.md) and the tables [P-001](products/P-001/data.csv) and [P-002](products/P-002/data.csv) are built from them. H-006 was judged **refuted** on 2026-12-25: speech recognition left the GPU idle, yet no setting with several processes stayed within the latency limit. A replica gain could be measured in three of the six cases and was below one in each; the other three are zeros set by the rule. Both idle cases are the speech model, and the reasons recorded in [H-006](hypotheses/H-006.yaml) state how the verdict depends on the latency limit. No other hypothesis has a verdict: H-002, H-004 and H-005 are retired, H-001 and H-003 stay drafts that were not run. A draft paper is in [papers/gpu-colocation](papers/gpu-colocation/text.md), with exploratory tables of the same cases at other latency limits ([P-003](products/P-003/data.csv)), of every setting ([P-004](products/P-004/data.csv)) and with no latency limit ([P-005](products/P-005/data.csv)). Its figures are drawn by `uv run --with matplotlib python tools/analysis/figures.py`. The earlier pilot runs on L40S and the one-model profiles on L40S and H200, recorded in [notes/](notes/), are not part of this data. A control limits the CPU threads of each process for the speech recognition case ([D-002](data/D-002/method.md), exploratory). On L40S it shows that the settings with several processes had missed the latency limit largely because of CPU thread contention: with threads limited, two processes meet the limit and about match one batched instance ([P-006](products/P-006/data.csv), [P-007](products/P-007/data.csv), run by run in [P-008](products/P-008/data.csv)). The H200 runs of the control never started. The control ran instead on an RTX A5000, a card outside the rule ([D-003](data/D-003/method.md)): with limited threads the case there changes sides, but only because one single-process setting falls just over the latency limit, so it does not show that the thread limit removes the case. On an RTX A6000 ([D-004](data/D-004/method.md)) the case stays refuted with and without the thread limit, though there too one single-process setting is close to the limit. The L40S control was repeated with both settings in turn on one node ([D-005](data/D-005/method.md)) and gave the same outcome; the thread-limited runs without the latency limit are in [P-009](products/P-009/data.csv).

```sh
paperflow validate
paperflow paper validate papers/gpu-colocation
```

## Site

`Dockerfile` builds a static site of the study with Paperflow Viewer, served by nginx: `docker build -t study-site . && docker run --rm -p 8080:80 study-site`. The default viewer image exists only on the deployment machine; elsewhere pass `--build-arg VIEWER_IMAGE=<a Paperflow Viewer image>`. The build copies the working tree (except what `.dockerignore` lists), so build from a committed state.

## License

Copyright 2026 NEU DataSpark. This work is licensed under [Creative Commons Attribution 4.0 International (CC BY 4.0)](LICENSE). Third-party files under `sources/` keep their own licenses, listed in each `source.yaml`.
