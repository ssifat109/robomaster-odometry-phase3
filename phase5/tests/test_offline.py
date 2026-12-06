"""Offline checks for the numerical estimator and real-data file pipeline."""
import csv
import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from estimator import estimate, update_one


class OfflineTests(unittest.TestCase):
    def test_scalar_gate_does_not_change_state(self):
        x = np.array([2.4, 1.2, .6, -.45])
        P = np.diag([.12**2, .025**2, .3**2, .3**2])
        next_x, next_P, info = update_one(x, P, 2.0, 2, "start", .002)
        self.assertFalse(info["accepted"])
        np.testing.assert_array_equal(next_x, x)
        np.testing.assert_array_equal(next_P, P)

    def test_synthetic_pipeline_and_truth_separation(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            trials = base / "trials"
            trials.mkdir()
            bearings = lambda depth: {str(i): math.atan2(y, depth) for i, y in {1: 0, 2: .6, 3: -.45}.items()}
            trial = {"range_m": 2.4, "sensor_ahead_camera_m": 0, "travel_m": 1.2,
                     "start_frames": [bearings(2.4)] * 8,
                     "halfway_frames": [bearings(1.2)] * 8}
            (trials / "trial_1.json").write_text(json.dumps(trial), encoding="utf-8")
            noise = base / "noise.json"
            noise.write_text(json.dumps({"sigma_range_m": .12, "sigma_travel_m": .025,
                                         "sigma_relative_bearing_rad": .002}), encoding="utf-8")
            truth = base / "truth.csv"
            truth.write_text("trial,d12_m,d13_m,d23_m\ntrial_1,0.6,0.45,1.05\n", encoding="utf-8")
            out = base / "results"
            cmd = [sys.executable, str(ROOT / "analyze.py"), "--trials", str(trials),
                   "--noise", str(noise), "--truth", str(truth), "--output", str(out)]
            subprocess.run(cmd, check=True, cwd=ROOT, capture_output=True, text=True)
            result = json.loads((out / "trial_1_estimate.json").read_text(encoding="utf-8"))
            self.assertNotIn("tape", json.dumps(result))
            self.assertAlmostEqual(result["distances"]["23"]["estimate_m"], 1.05, places=6)
            with (out / "trial_summary.csv").open(newline="", encoding="utf-8") as stream:
                summary = list(csv.DictReader(stream))
            self.assertAlmostEqual(float(summary[0]["signed_error_d23_m"]), 0, places=6)
            subprocess.run([sys.executable, str(ROOT / "plot.py"), str(out / "trial_1_estimate.json")],
                           check=True, cwd=ROOT, capture_output=True, text=True)
            self.assertTrue((out / "trial_1_estimate.png").exists())
            subprocess.run([sys.executable, str(ROOT / "build_report.py"), "--summary", str(out / "trial_summary.csv"),
                            "--noise", str(noise), "--output", str(out / "draft.md")],
                           check=True, cwd=ROOT, capture_output=True, text=True)
            self.assertIn("Mean signed error", (out / "draft.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
