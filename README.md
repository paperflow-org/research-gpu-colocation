# Research GPU colocation

A study, built with [Paperflow](https://github.com/paperflow-org/paperflow), of when several small models should share one GPU that is paid for by time: which resource caps them (compute, memory bandwidth or video memory), how to tell before deploying, and what to recommend.

## State

Four draft hypotheses in `hypotheses/`, split into six questions in `questions/`. No decision rule is frozen and no data or verdict is recorded yet. The planned workloads are text, image and ASR, on several HPC GPU types including L40S and H200; see [notes/study-design.md](notes/study-design.md).

```sh
paperflow validate
paperflow paper validate papers/gpu-colocation
```

## License

Copyright 2026 NEU DataSpark. This work is licensed under [Creative Commons Attribution 4.0 International (CC BY 4.0)](LICENSE). Third-party files under `sources/` keep their own licenses, listed in each `source.yaml`.
