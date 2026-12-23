# Research GPU colocation

A study, built with [Paperflow](https://github.com/paperflow-org/paperflow), of how bandwidth and occupancy affect response latency when several small models share one GPU.

## State

Initialized. No hypothesis, data or verdict is recorded yet. The planned workloads are text, image and ASR, on several HPC GPU types including L40S and RTX6000; see [notes/study-design.md](notes/study-design.md).

```sh
paperflow validate
paperflow paper validate papers/gpu-colocation
```

## License

Copyright 2026 NEU DataSpark. This work is licensed under [Creative Commons Attribution 4.0 International (CC BY 4.0)](LICENSE). Third-party files under `sources/` keep their own licenses, listed in each `source.yaml`.
