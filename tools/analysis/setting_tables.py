#!/usr/bin/env python3
"""Every setting of H-006 side by side, and the cases with no latency limit. Exploratory: not part of the rule.

Writes products/P-004/data.csv (one row per model, card and setting: throughput, p95 and p95 over the frozen limit)
and products/P-005/data.csv (one row per case: the arithmetic mean throughput of the best single instance and the best setting with several
processes and G computed as in the rule replica-gain, all with no latency limit, and the range over runs of the busy share of the best single instance within the frozen limit). Standard library only.

usage: setting_tables.py [--root <study root>]
"""
import argparse, math, statistics
from pathlib import Path

import replica_gain as rg


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    args = ap.parse_args(argv)
    p = rg.params(args.root)
    by_setting, cases = [], []
    for (card, model), runs in rg.load(args.root, p).items():
        if len(runs) != p["repeats"]:
            raise SystemExit(f"no result: {card} {model} has {len(runs)} runs")
        frozen, free = rg.judge(runs, p), rg.judge(runs, p | {"latency_factor": math.inf})
        for setting in p["settings"]:
            done = [settings[setting] for _, settings in runs.values()]
            if any(v.get("failed") for v in done):
                continue
            p95 = rg.p95([x for v in done for x in v["latencies"]])
            by_setting.append({"model": model, "gpu": card, "setting": setting,
                               "kind": "one process" if setting.startswith("1x") else "several processes",
                               "items_per_s": statistics.fmean(v["thr"] for v in done), "p95_s": p95,
                               "p95_over_limit": p95 / frozen["limit_s"]})
        busy = [settings[f"1x{frozen['batch']}"]["busy"] for _, settings in runs.values()]
        def mean_thr(setting):
            return statistics.fmean(settings[setting]["thr"] for _, settings in runs.values())
        cases.append({"model": model, "gpu": card, "single": f"1x{free['batch']}", "multi": free["multi"],
                      "single_items_per_s": mean_thr(f"1x{free['batch']}"), "multi_items_per_s": mean_thr(free["multi"]),
                      "g": free["g"], "g_low": free["g_low"], "g_high": free["g_high"],
                      "s_min": min(busy), "s_max": max(busy)})
    rg.write(args.root / "products/P-004/data.csv", by_setting)
    rg.write(args.root / "products/P-005/data.csv", cases)
    print(f"wrote {len(by_setting)} setting rows and {len(cases)} cases")


if __name__ == "__main__":
    main()
