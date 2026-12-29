#!/usr/bin/env python3
"""The speech recognition cases of H-006 with the CPU threads of each process limited, beside the runs as they were.

Exploratory: not part of the rule. Writes products/P-006/data.csv (one row per card and thread setting: the case as the
rule replica-gain computes it, and the setting with several processes nearest the limit) and products/P-007/data.csv
(one row per card and setting: throughput, p95 over the limit and CPU cores busy, both ways). Standard library only.

L40S is compared across D-001 and D-002, and again as l40s-paired within D-005, where the two settings took turns on one node. A5000 and A6000 are cards D-001 has no run on, with both thread settings from D-003 and D-004.

usage: thread_check.py [--root <study root>] [--cards <l40s|l40s-paired|a5000|a6000> ...]
"""
import argparse, json, statistics
from pathlib import Path

import replica_gain as rg

# case: the card in the run names, then the raw folder with default threads and the one with limited threads
SOURCES = {"l40s": ("l40s", "data/D-001/raw", "data/D-002/raw"),
           "a5000": ("a5000", "data/D-003/raw/default", "data/D-003/raw/limited"),
           "a6000": ("a6000", "data/D-004/raw/default", "data/D-004/raw/limited"),
           "l40s-paired": ("l40s", "data/D-005/raw/default", "data/D-005/raw/limited")}


def load(raw, card, p):
    """{repeat: (meta, settings)} of the speech recognition runs of one card, with the CPU cores busy per setting."""
    runs = {}
    for rep in range(1, int(p["repeats"]) + 1):
        found = [d for d in raw.glob(f"{card}-asr-r{rep}-*") if (d / "done").exists()]
        if len(found) != 1:
            raise SystemExit(f"no result: {raw} {card} repeat {rep} has {len(found)} complete runs")
        meta, settings = rg.read_run(found[0], "asr", p["settings"], p["samples_per_setting"])
        for setting, v in settings.items():
            if not v.get("failed"):
                n, b = setting.split("x")
                v["cores"] = sum(json.loads(f.read_text())["host_cores_busy"]
                                 for f in (found[0] / f"asr-n{n}-b{b}").glob("r*.json"))
        runs[rep] = (meta, settings)
    return runs


def per_setting(runs, limit, p):
    out = {}
    for setting in p["settings"]:
        done = [settings[setting] for _, settings in runs.values()]
        if not any(v.get("failed") for v in done):
            out[setting] = {"items_per_s": statistics.fmean(v["thr"] for v in done),
                            "p95_over_limit": rg.p95([x for v in done for x in v["latencies"]]) / limit,
                            "cores": statistics.fmean(v["cores"] for v in done)}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    ap.add_argument("--cards", nargs="+", choices=SOURCES, default=list(SOURCES),
                    help="only these cases, while the runs of the others are still missing")
    args = ap.parse_args(argv)
    p = rg.params(args.root)
    cases, table = [], []
    for case_name in args.cards:
        card, *raws = SOURCES[case_name]
        folders = {"default": args.root / raws[0], "limited": args.root / raws[1]}
        both = {}
        for threads, folder in folders.items():
            runs = load(folder, card, p)
            case = rg.judge(runs, p)
            settings = both[threads] = per_setting(runs, case["limit_s"], p)
            nearest = min((s for s in settings if not s.startswith("1x")), key=lambda s: settings[s]["p95_over_limit"])
            cases.append({"gpu": case_name, "threads": threads} | case
                         | {"nearest": nearest, "nearest_ratio": settings[nearest]["p95_over_limit"]})
        for setting in p["settings"]:
            if all(setting in s for s in both.values()):
                table.append({"gpu": case_name, "setting": setting} | {
                    f"{column}_{threads}": both[threads][setting][column]
                    for column in ("items_per_s", "p95_over_limit", "cores") for threads in folders})
    rg.write(args.root / "products/P-006/data.csv", cases)
    rg.write(args.root / "products/P-007/data.csv", table)
    print(f"wrote {len(cases)} cases and {len(table)} setting rows")


if __name__ == "__main__":
    main()
