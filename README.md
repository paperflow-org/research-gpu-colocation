# Research GPU colocation

A study, built with [Paperflow](https://github.com/paperflow-org/paperflow), of when several processes of one small model beat one process with batching on a GPU that is paid for by time: which resource decides it (compute, memory bandwidth or video memory), how to tell before deploying, and what to recommend.

**Status: closed on 2026-12-24.** The results are not put forward as new findings. See [notes/conclusion.md](notes/conclusion.md).

## State

No decision rule was frozen and no hypothesis has a verdict: H-002, H-004 and H-005 are retired, H-001 and H-003 stay drafts that were not run. The data are pilot runs on L40S (and one-model profiles on L40S and H200), recorded in [notes/](notes/).

```sh
paperflow validate
paperflow paper validate papers/gpu-colocation
```

## License

Copyright 2026 NEU DataSpark. This work is licensed under [Creative Commons Attribution 4.0 International (CC BY 4.0)](LICENSE). Third-party files under `sources/` keep their own licenses, listed in each `source.yaml`.
