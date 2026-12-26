"""Checks replica_gain.py on made-up runs with known answers. Run: python3 tools/analysis/test_replica_gain.py"""
import contextlib, csv, io, json, shutil, tempfile, unittest
from pathlib import Path

import limit_sensitivity as ls
import replica_gain as rg
import setting_tables as st

STUDY = Path(__file__).resolve().parents[2]
P = rg.params(STUDY)
# case: (busy share of the single instance, throughput of 4x1 over 1x8 per repeat, latency of 4x1 over that of 1x1)
CASES = {
    ("l40s", "text"): (0.50, [1.5] * 5, 1.2),                        # idle, holds
    ("l40s", "image"): (0.95, [1.0] * 5, 1.2),                       # busy, holds
    ("l40s", "asr"): (0.50, [3.0] * 5, 1.6),                         # idle, nothing with several processes within: G = 0
    ("h200", "text"): (0.95, [1.2] * 5, 1.5),                        # busy, refutes; exactly on the limit is within
    ("h200", "image"): (0.75, [2.0] * 5, 1.2),                       # not predicted
    ("h200", "asr"): (0.60, [1.0, 1.1, 1.2, 1.3, 1.4], 1.2),         # idle, interval crosses 1.2: undecided
}


def make_run(root, card, model, rep, failure=""):
    busy, gains, slow = CASES[card, model]
    d = root / "data/D-001/raw" / f"{card}-{model}-r{rep}-{rep}00"
    d.mkdir(parents=True)
    (d / "run.txt").write_text(f"job {rep}00 node n card {card} model {model} repeat {rep}\nNVIDIA X, 1.0, 1 MiB\n")
    (d / "done").write_text("done")
    for setting in P["settings"]:
        n, b = map(int, setting.split("x"))
        # 1x8 is the best single instance and 4x1 the best of several; everything else is slow
        thr = 10.0 if setting == "1x8" else 10.0 * gains[rep - 1] if setting == "4x1" else 1.0
        # where 4x1 misses the limit on l40s asr, every setting with several processes does
        latency = 1.0 if setting == "1x1" else slow if setting == "4x1" or (n > 1 and slow > 1.5) else 1.2
        if setting == "8x1":
            thr = 100.0 if not failure or rep != 2 else 1.0
        s = d / f"{model}-n{n}-b{b}"
        s.mkdir()
        for i in range(n):
            r = {"items": 256 // n, "wall_s": 256 / thr, "closed_latencies_s": [latency if setting != "8x1" else 9.0] * 4}
            if n == 1:
                r["gpu_busy_share"] = busy
            (s / f"r{i}.json").write_text(json.dumps(r))
    if failure and rep == 2:
        (d / "failed.txt").write_text(f"FAILED {model} 2x2 while loading: {failure}\n")


class ReplicaGain(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        (self.root / "rules").mkdir()
        shutil.copy(STUDY / "rules/replica-gain.yaml", self.root / "rules")

    def make(self, skip=None, failure=""):
        for card, model in CASES:
            for rep in range(1, 6):
                if (card, model, rep) != skip:
                    make_run(self.root, card, model, rep, failure if (card, model) == ("l40s", "text") else "")

    def run_script(self, *args):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            rg.main(["--root", str(self.root), *args])
        return out.getvalue()

    def table(self, product):
        with (self.root / "products" / product / "data.csv").open() as f:
            return list(csv.DictReader(f))

    def test_outcomes(self):
        self.make()
        self.run_script()
        rows = {(r["gpu"], r["model"]): r for r in self.table("P-001")}
        self.assertEqual({k: r["outcome"] for k, r in rows.items()}, {
            ("l40s", "text"): "holds", ("l40s", "image"): "holds", ("l40s", "asr"): "refutes",
            ("h200", "text"): "refutes", ("h200", "image"): "not_predicted", ("h200", "asr"): "undecided"})
        self.assertEqual((rows["l40s", "asr"]["multi"], float(rows["l40s", "asr"]["g"])), ("none", 0.0))
        self.assertEqual(rows["h200", "text"]["multi"], "4x1")  # exactly on the limit is within it
        self.assertEqual(rows["l40s", "text"]["batch"], "8")
        self.assertEqual(self.table("P-002"), [{"scope": "all", "idle_cases_holding": "1", "busy_cases_holding": "1",
                                                "refuting_cases": "2", "undecided_cases": "1"}])

    def test_other_latency_limits(self):
        self.make()
        with contextlib.redirect_stdout(io.StringIO()):
            ls.main(["--root", str(self.root)])
        rows = {(r["gpu"], r["model"], r["factor"]): r for r in self.table("P-003")}
        self.assertEqual(len(rows), 30)
        # several processes take 1.6 times the latency of 1x1 here: out at 1.5, in at 1.75
        self.assertEqual([rows["l40s", "asr", f]["multi"] for f in ("1.5", "1.75")], ["none", "4x1"])
        self.assertAlmostEqual(float(rows["l40s", "asr", "1.75"]["g"]), 3.0)
        self.assertAlmostEqual(float(rows["l40s", "asr", "1.5"]["multi_ratio"]), 1.6)

    def test_setting_tables(self):
        self.make()
        with contextlib.redirect_stdout(io.StringIO()):
            st.main(["--root", str(self.root)])
        settings = {(r["gpu"], r["model"], r["setting"]): r for r in self.table("P-004")}
        self.assertEqual(len(settings), 6 * 14)
        # 1x1 sets the limit at 1.5 times its own latency
        self.assertAlmostEqual(float(settings["l40s", "asr", "1x1"]["p95_over_limit"]), 1 / 1.5, places=5)
        self.assertAlmostEqual(float(settings["l40s", "asr", "4x1"]["p95_over_limit"]), 1.6 / 1.5, places=5)
        cases = {(r["gpu"], r["model"]): r for r in self.table("P-005")}
        # with no limit 8x1, the fastest and slowest to answer, counts
        self.assertEqual((cases["l40s", "asr"]["multi"], float(cases["l40s", "asr"]["g"])), ("8x1", 10.0))

    def test_no_partial_result(self):
        self.make(skip=("h200", "asr", 5))
        with self.assertRaisesRegex(SystemExit, "h200 asr r5"):
            self.run_script()
        self.assertFalse((self.root / "products").exists())
        self.assertIn("runs 29, setting rows 406, failed settings 0, missing: h200 asr r5", self.run_script("--check"))

    def test_lack_of_resources_excludes_the_setting(self):
        self.make(failure="CUDA out of memory")
        self.assertIn("failed settings 1", self.run_script("--check"))

    def test_other_failure_stops(self):
        self.make(failure="Segmentation fault")
        with self.assertRaisesRegex(SystemExit, "not a lack of resources"):
            self.run_script()


if __name__ == "__main__":
    unittest.main()
