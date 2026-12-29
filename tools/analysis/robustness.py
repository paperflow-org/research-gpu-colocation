#!/usr/bin/env python3
"""How much the speech recognition cases depend on single runs. Exploratory: not part of the rule.

Writes products/P-008/data.csv, one row per case (card and thread setting) and run. "flip" is the setting with several
processes that is at least idle_gain_min times as fast as the best single instance and comes nearest the latency limit:
the setting that would turn the case if it were within the limit. The row gives its p95 over the limit in that run
alone, the case computed from that run alone (no interval) and the case with that run left out. Standard library only.

usage: robustness.py [--root <study root>]
"""
import argparse, statistics
from pathlib import Path

import replica_gain as rg
import thread_check as tc


def flip_setting(runs, case, p):
    mean = lambda s: statistics.fmean(settings[s]["thr"] for _, settings in runs.values())
    fast = [s for s in p["settings"] if not s.startswith("1x") and mean(s) >= p["idle_gain_min"] * mean(f"1x{case['batch']}")]
    p95 = lambda s: rg.p95([x for _, settings in runs.values() for x in settings[s]["latencies"]])
    return min(fast, key=p95, default=None)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    args = ap.parse_args(argv)
    p = rg.params(args.root)
    rows = []
    for case_name, card, threads, raw in (
            ("l40s", "l40s", "default", "data/D-001/raw"), ("h200", "h200", "default", "data/D-001/raw"),
            ("l40s", "l40s", "limited", "data/D-002/raw"), ("a5000", "a5000", "default", "data/D-003/raw/default"),
            ("a5000", "a5000", "limited", "data/D-003/raw/limited"),
            ("a6000", "a6000", "default", "data/D-004/raw/default"), ("a6000", "a6000", "limited", "data/D-004/raw/limited"),
            ("l40s-paired", "l40s", "default", "data/D-005/raw/default"),
            ("l40s-paired", "l40s", "limited", "data/D-005/raw/limited")):
        if not (args.root / raw).exists():
            continue
        runs = tc.load(args.root / raw, card, p)
        flip = flip_setting(runs, rg.judge(runs, p), p)
        for rep, (_, settings) in runs.items():
            # one run alone: the same computations on two copies of it, so that the spread is zero
            alone = rg.judge({0: runs[rep], 1: runs[rep]}, p)
            without = rg.judge({r: v for r, v in runs.items() if r != rep}, p)
            rows.append({"gpu": case_name, "threads": threads, "run": rep, "flip": flip or "none",
                         "flip_ratio": rg.p95(settings[flip]["latencies"]) / alone["limit_s"] if flip else "",
                         "single": f"1x{alone['batch']}", "multi": alone["multi"], "g": alone["g"],
                         "without_single": f"1x{without['batch']}", "without_multi": without["multi"],
                         "without_g": without["g"], "without_outcome": without["outcome"]})
    rg.write(args.root / "products/P-008/data.csv", rows)
    print(f"wrote {len(rows)} rows")


if __name__ == "__main__":
    main()
