#!/usr/bin/env python3
"""Turn the runs in data/D-001/raw into the tables of H-006, as the rule replica-gain defines them.

Writes data/D-001/derived/settings.csv, products/P-001/data.csv and products/P-002/data.csv, and only when every case
has all its repeats: there is no partial result. --check reads what is there and prints counts, no measured value.
Thresholds come from the params of rules/replica-gain.yaml. Standard library only.

usage: replica_gain.py [--check] [--root <study root>]
"""
import argparse, csv, json, math, re, statistics, sys
from pathlib import Path

# the rule's "for lack of resources"; any other failure needs a person's decision before the data is used
NO_RESOURCES = re.compile(r"out of ?memory|cannot allocate memory", re.I)


def params(root):
    text = (root / "rules" / "replica-gain.yaml").read_text()
    block = text.split("\nparams:\n", 1)[1].split("\ndefinitions:", 1)[0]
    out = {}
    for line in block.splitlines():
        key, value = line.split("#")[0].strip().split(":", 1)
        value = value.strip()
        out[key] = [v.strip().strip('"') for v in value[1:-1].split(",")] if value.startswith("[") else float(value)
    return out


def p95(values):
    """Nearest rank, as tools/hpc/replicas/summarize.py computes it."""
    s = sorted(values)
    return s[min(len(s) - 1, int(len(s) * 0.95))]


def read_run(path, model, settings, samples):
    """One run directory: {setting: {thr, latencies, busy} or {failed}} and its provenance."""
    lines = (path / "run.txt").read_text().splitlines()
    head = lines[0].split()
    gpu = next(l for l in lines if l.startswith("NVIDIA")).split(",")
    meta = {"job": head[1], "node": head[3], "driver": gpu[1].strip()}
    failed = {}
    if (path / "failed.txt").exists():
        for line in (path / "failed.txt").read_text().splitlines():
            if not line.startswith("FAILED ") or not NO_RESOURCES.search(line):
                sys.exit(f"{path.name}: a failure that is not a lack of resources, repeat the run or decide: {line}")
            failed[line.split()[2]] = True
    out = {}
    for setting in settings:
        n, b = map(int, setting.split("x"))
        if setting in failed:
            out[setting] = {"failed": True}
            continue
        d = path / f"{model}-n{n}-b{b}"
        rs = [json.loads((d / f"r{i}.json").read_text()) for i in range(n)]
        if sum(r["items"] for r in rs) != samples:
            sys.exit(f"{d}: {sum(r['items'] for r in rs)} samples, expected {int(samples)}")
        busy = rs[0].get("gpu_busy_share") if n == 1 else None
        if n == 1 and busy is None:
            sys.exit(f"{d}: no GPU busy share, run it again")
        out[setting] = {"thr": samples / max(r["wall_s"] for r in rs), "busy": busy,
                        "latencies": [v for r in rs for v in r["closed_latencies_s"]]}
    return meta, out


def load(root, p):
    """{(card, model): {repeat: (meta, settings)}} for every run that reached its end."""
    cases = {}
    for card in p["cards"]:
        for model in p["models"]:
            runs = cases[card, model] = {}
            for rep in range(1, int(p["repeats"]) + 1):
                found = [d for d in (root / "data/D-001/raw").glob(f"{card}-{model}-r{rep}-*") if (d / "done").exists()]
                if len(found) > 1:
                    sys.exit(f"{card} {model} repeat {rep}: {len(found)} complete runs, keep the one the protocol names")
                if found:
                    runs[rep] = read_run(found[0], model, p["settings"], p["samples_per_setting"])
    return cases


def judge(runs, p):
    """One case, a model on a card: the row of P-001 without its key."""
    reps = sorted(runs)
    pooled = {}
    for setting in p["settings"]:
        if not any(runs[r][1][setting].get("failed") for r in reps):
            pooled[setting] = p95([v for r in reps for v in runs[r][1][setting]["latencies"]])
    if "1x1" not in pooled:
        sys.exit("1x1 failed: the latency limit has no reference")
    limit = p["latency_factor"] * pooled["1x1"]

    def best(single):
        ok = [s for s in p["settings"] if s in pooled and pooled[s] <= limit and (s.split("x")[0] == "1") == single]
        return max(ok, key=lambda s: statistics.fmean(runs[r][1][s]["thr"] for r in reps), default=None)

    one, many = best(True), best(False)
    s = statistics.median(runs[r][1][one]["busy"] for r in reps)
    g = low = high = 0.0
    if many:
        logs = [math.log(runs[r][1][many]["thr"] / runs[r][1][one]["thr"]) for r in reps]
        mean, half = statistics.fmean(logs), p["t_quantile"] * statistics.stdev(logs) / math.sqrt(len(logs))
        g, low, high = math.exp(mean), math.exp(mean - half), math.exp(mean + half)
    kind = "idle" if s <= p["idle_share_max"] else "busy" if s >= p["busy_share_min"] else "not_predicted"
    if kind == "idle":
        outcome = "holds" if low >= p["idle_gain_min"] else "refutes" if high < p["idle_gain_min"] else "undecided"
    elif kind == "busy":
        outcome = "holds" if high <= p["busy_gain_max"] else "refutes" if low > p["busy_gain_max"] else "undecided"
    else:
        outcome = "not_predicted"
    return {"limit_s": limit, "batch": int(one.split("x")[1]), "s": s, "kind": kind, "multi": many or "none",
            "g": g, "g_low": low, "g_high": high, "outcome": outcome}


def write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows({k: f"{v:.6f}" if isinstance(v, float) else v for k, v in row.items()} for row in rows)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    args = ap.parse_args(argv)
    p = params(args.root)
    cases = load(args.root, p)
    missing = [f"{card} {model} r{r}" for (card, model), runs in cases.items()
               for r in range(1, int(p["repeats"]) + 1) if r not in runs]
    if args.check:
        rows = [s for runs in cases.values() for _, settings in runs.values() for s in settings.values()]
        print(f"runs {sum(map(len, cases.values()))}, setting rows {len(rows)}, "
              f"failed settings {sum(bool(s.get('failed')) for s in rows)}, missing: {', '.join(missing) or 'none'}")
        return
    if missing:
        sys.exit(f"no result: {len(missing)} run(s) missing: {', '.join(missing)}")

    table, derived = [], []
    for (card, model), runs in cases.items():
        table.append({"model": model, "gpu": card} | judge(runs, p))
        for rep, (meta, settings) in sorted(runs.items()):
            for setting, v in settings.items():
                n, b = setting.split("x")
                derived.append({"card": card, "model": model, "repeat": rep} | meta | {
                    "processes": int(n), "batch": int(b), "items_per_s": v.get("thr", ""),
                    "p95_s": p95(v["latencies"]) if "latencies" in v else "",
                    "gpu_busy_share": "" if v.get("busy") is None else v["busy"], "failed": bool(v.get("failed"))})
    count = lambda kind, outcome: sum(r["outcome"] == outcome and (kind is None or r["kind"] == kind) for r in table)
    write(args.root / "data/D-001/derived/settings.csv", derived)
    write(args.root / "products/P-001/data.csv", table)
    write(args.root / "products/P-002/data.csv", [{
        "scope": "all", "idle_cases_holding": count("idle", "holds"), "busy_cases_holding": count("busy", "holds"),
        "refuting_cases": count(None, "refutes"), "undecided_cases": count(None, "undecided")}])
    print(f"wrote {len(derived)} setting rows and {len(table)} cases")


if __name__ == "__main__":
    main()
