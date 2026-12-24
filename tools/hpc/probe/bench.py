"""Capability probe (not study data): run one kind of GPU load for a fixed time and report rate and latency."""
import json, sys, time
import torch

kind, start, seconds = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
d = "cuda"
if kind == "heavy":      # large FP16 matmul, fills the SMs
    a = torch.randn(8192, 8192, device=d, dtype=torch.float16); b = a.clone()
    def step(): torch.matmul(a, b)
    unit = ("TFLOPS", 2 * 8192**3 / 1e12)
elif kind == "bw":       # 1 GiB device-to-device copy, limited by memory bandwidth
    a = torch.ones(2**28, device=d); b = torch.empty_like(a)
    def step(): b.copy_(a)
    unit = ("GB/s", 2 * a.numel() * 4 / 1e9)
else:                    # light: many tiny kernels, uses little of the card
    a = torch.ones(1024, device=d)
    def step():
        for _ in range(200): a.add_(1.0)
    unit = ("requests/s", 1)
for _ in range(20): step()
torch.cuda.synchronize()
late = time.time() > start
while time.time() < start: time.sleep(0.01)
lat, t0 = [], time.perf_counter()
while time.perf_counter() - t0 < seconds:
    t = time.perf_counter(); step(); torch.cuda.synchronize(); lat.append(time.perf_counter() - t)
el = time.perf_counter() - t0
lat.sort()
print(json.dumps({"kind": kind, "rate": round(len(lat) * unit[1] / el, 1), "unit": unit[0],
                  "p50_ms": round(lat[len(lat)//2] * 1e3, 3), "p95_ms": round(lat[int(len(lat)*.95)] * 1e3, 3),
                  "late_start": late}))
