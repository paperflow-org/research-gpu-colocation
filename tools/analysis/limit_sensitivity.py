#!/usr/bin/env python3
"""The cases of H-006 recomputed at other latency limits. Exploratory: chosen after the data, not part of the rule.

Writes products/P-003/data.csv: every model on every card at each factor in FACTORS, with everything else as in the
rule replica-gain. multi_ratio is the smallest p95, over that of 1x1, of any setting with several processes.
Standard library only.

usage: limit_sensitivity.py [--root <study root>]
"""
import argparse
from pathlib import Path

import replica_gain as rg

FACTORS = ("1.5", "1.75", "2.0", "2.5", "3.0")


def multi_ratio(runs, p):
    """How close a setting with several processes comes to the limit, whatever the limit is."""
    def pooled(setting):
        return rg.p95([v for _, settings in runs.values() for v in settings[setting]["latencies"]])

    loaded = [s for s in p["settings"] if not any(settings[s].get("failed") for _, settings in runs.values())]
    return min(pooled(s) for s in loaded if s.split("x")[0] != "1") / pooled("1x1")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    args = ap.parse_args(argv)
    p = rg.params(args.root)
    rows = []
    for (card, model), runs in rg.load(args.root, p).items():
        if len(runs) != p["repeats"]:
            raise SystemExit(f"no result: {card} {model} has {len(runs)} runs")
        ratio = multi_ratio(runs, p)
        for factor in FACTORS:
            row = rg.judge(runs, p | {"latency_factor": float(factor)})
            rows.append({"model": model, "gpu": card, "factor": factor} | row | {"multi_ratio": ratio})
    rg.write(args.root / "products/P-003/data.csv", rows)
    print(f"wrote {len(rows)} rows")


if __name__ == "__main__":
    main()
