"""Print one RESULT line for a condition directory: totals over replicas, latencies pooled."""
import glob, json, os, sys

d, label = sys.argv[1], sys.argv[2]
rs = [json.load(open(p)) for p in sorted(glob.glob(f"{d}/r*.json"))]

def q(values, p):
    s = sorted(values)
    return round(s[min(len(s) - 1, int(len(s) * p))], 3) if s else None

closed = [v for r in rs for v in r["closed_latencies_s"]]
opened = [v for r in rs for v in r.get("open_latencies_s", [])]
smi = [[float(v) for v in l.split(",")] for l in open(f"{d}/closed.smi") if l.count(",") == 3]
mean = lambda k: round(sum(s[k] for s in smi) / len(smi), 1) if smi else None
# fixed sample count: all samples over the time of the slowest replica; otherwise the sum of the replicas' rates
total = os.environ.get("TOTAL")
if total:
    items, seconds = sum(r["items"] for r in rs), max(r["wall_s"] for r in rs)
    head = {"samples": items, "total_s": round(seconds, 2), "items_per_s": round(items / seconds, 3),
            "load_s": float(open(f"{d}/load_s").read()) if os.path.exists(f"{d}/load_s") else None}
else:
    head = {"items_per_s": round(sum(r["items_per_s"] for r in rs), 3)}
print("RESULT", label, json.dumps(head | { "p50_s": q(closed, .5), "p95_s": q(closed, .95),
    "open_p95_s": q(opened, .95), "open_served": len(opened), "open_arrivals": sum(r.get("open_arrivals", 0) for r in rs),
    "gpu_util": mean(0), "mem_util": mean(1), "mem_used_mib": max((s[2] for s in smi), default=None), "power_w": mean(3),
    "host_cores": round(sum(r["host_cores_busy"] for r in rs), 2), "gpu_busy_share": rs[0].get("gpu_busy_share") if len(rs) == 1 else None}))
