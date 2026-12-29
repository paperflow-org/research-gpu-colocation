#!/usr/bin/env python3
"""The thread-limited speech recognition runs without the latency limit: exploratory, made after a review.

Writes products/P-009/data.csv: per card, the best setting with several processes over the best single instance by
mean throughput, and each n=2 setting over the single instance with twice the batch. The ratio is a geometric mean
over runs with the rule's t interval. Standard library only.

usage: pairs.py [--root <study root>]
"""
import argparse, math, statistics
from pathlib import Path

import replica_gain as rg
import thread_check as tc


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    args = ap.parse_args(argv)
    p = rg.params(args.root)
    rows = []
    for case_name, (card, _, raw) in tc.SOURCES.items():
        runs = tc.load(args.root / raw, card, p)
        done = [s for s in p["settings"] if not any(st[s].get("failed") for _, st in runs.values())]
        mean = lambda s: statistics.fmean(st[s]["thr"] for _, st in runs.values())
        best = lambda single: max((s for s in done if s.startswith("1x") == single), key=mean)
        pairs = [("best", best(False), best(True))] + [(f"2x{b}", f"2x{b}", f"1x{2 * b}") for b in (1, 2, 4, 8, 16)]
        for comparison, many, one in pairs:
            logs = [math.log(st[many]["thr"] / st[one]["thr"]) for _, st in runs.values()]
            m, h = statistics.fmean(logs), p["t_quantile"] * statistics.stdev(logs) / math.sqrt(len(logs))
            rows.append({"gpu": case_name, "comparison": comparison, "multi": many, "single": one,
                         "g": math.exp(m), "g_low": math.exp(m - h), "g_high": math.exp(m + h)})
    rg.write(args.root / "products/P-009/data.csv", rows)
    print(f"wrote {len(rows)} rows")


if __name__ == "__main__":
    main()
