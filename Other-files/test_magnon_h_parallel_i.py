"""The rotator angle where H is parallel to I (user, 2026-12-21, relayed: "add a function to return the H || I
direction in the program."): the 1w planar Hall zeros, decided by the 2w fit, and the run log's h_parallel_i event."""
import csv
import math
import tempfile
import unittest
from pathlib import Path

import magnon_test_support as support
from magnon_test_support import app


def setUpModule():
    support.install_guards()


def tearDownModule():
    support.remove_guards()


def synthetic(axis, a=25e-6, with_2w=True, step=5.0, noise=0.0, b=3e-6):
    points = []
    for index in range(int(360 / step) + 1):
        theta = index * step
        p = math.radians(theta - axis)
        wobble = noise * math.sin(7.3 * index)
        r1 = 0.1 + 0.05 * math.sin(2 * p) + 1e-4 * index / 72 + wobble
        r2 = a * math.cos(p) + b * (2 * math.cos(p) ** 3 - math.cos(p)) + 2e-6 * math.cos(2 * p) - 1e-6 * math.sin(2 * p) + 5e-6 + wobble * 1e-3
        points.append((theta, r1, r2 if with_2w else None, 10.0 * index))
    return points


class Fit(unittest.TestCase):
    def test_the_axis_is_found_and_decided_by_2w(self):
        for axis in (95.4, 5.4, 30.0, 150.0):
            with self.subTest(axis=axis):
                result = app.shhv_h_parallel_i(synthetic(axis))
                self.assertTrue(result["decided"])
                self.assertAlmostEqual(result["h_parallel_i_deg"], axis % 180, places=6)
                self.assertAlmostEqual(result["h_perpendicular_i_deg"], (axis + 90) % 180, places=6)
                self.assertAlmostEqual(result["a_ohm"] * (1 if axis < 180 else -1), 25e-6, places=10)
                self.assertLess(result["rms_parallel_ohm"], 1e-9)
                self.assertLess(result["free_axis_off_deg"], 0.05)
                self.assertEqual(result["warnings"], [])

    def test_without_2w_only_the_two_candidates(self):
        result = app.shhv_h_parallel_i(synthetic(30.0, with_2w=False))
        self.assertFalse(result["decided"])
        self.assertEqual([round(c, 6) for c in result["candidates_deg"]], [30.0, 120.0])
        text = app.shhv_h_parallel_i_text("Oe 20000.0", result)
        self.assertEqual(text, "H || I at 20000.0 Oe: rotator 30.0\u00b0 or 120.0\u00b0 (each also +180\u00b0); no 2\u03c9 in the run, the 1\u03c9 data cannot decide")

    def test_a_weak_2w_is_warned(self):
        result = app.shhv_h_parallel_i(synthetic(30.0, a=0.0, b=0.0, noise=1e-3))
        self.assertTrue(result["decided"])
        self.assertIn("the two residuals are close", result["warnings"])
        self.assertIn("WARNING: the two residuals are close", app.shhv_h_parallel_i_text("", result))

    def test_too_few_angles_or_too_short_a_span_give_nothing(self):
        self.assertIsNone(app.shhv_h_parallel_i(synthetic(30.0, step=60.0)))
        self.assertIsNone(app.shhv_h_parallel_i([p for p in synthetic(30.0) if p[0] <= 120]))

    def test_the_text(self):
        result = app.shhv_h_parallel_i(synthetic(95.4))
        text = app.shhv_h_parallel_i_text("Oe 20000.0", result)
        self.assertTrue(text.startswith("H || I at 20000.0 Oe: rotator 95.4\u00b0 / 275.4\u00b0; A = +25.0 \u00b1 0.0 \u00b5\u03a9 at 95.4\u00b0; 2\u03c9 residual 0.0 \u00b5\u03a9 vs "), text)
        self.assertNotIn("WARNING", text)

    def test_a_run_csv_is_read_per_outer_field(self):
        """The columns of the live CSV: SR830 at GPIB 9 on 1w (X), at 10 on 2w (Y), R = V / I RMS."""
        fields = ["scan_mode", "elapsed_s", "stage_angle_deg", "6221_current_rms_ma", "sr830_9_x_v", "sr830_9_y_v", "sr830_10_x_v", "sr830_10_y_v",
                  "sr830_9_harmonic", "sr830_10_harmonic", "outer_target_field_g"]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "run.csv"
            with path.open("w", newline="", encoding="utf-8-sig") as handle:
                writer = csv.DictWriter(handle, fieldnames=fields)
                writer.writeheader()
                for field, axis in (("20000.0", 95.4), ("7000.0", 40.0)):
                    for theta, r1, r2, elapsed in synthetic(axis):
                        writer.writerow(dict(scan_mode="Angle+Field", elapsed_s=elapsed, stage_angle_deg=theta, **{"6221_current_rms_ma": "1.5"},
                                             sr830_9_x_v=r1 * 1.5e-3, sr830_9_y_v=9.9, sr830_10_x_v=9.9, sr830_10_y_v=r2 * 1.5e-3,
                                             sr830_9_harmonic="1", sr830_10_harmonic="2", outer_target_field_g=field))
            report = app.shhv_h_parallel_i_report(path)
        self.assertEqual([event["outer"] for _text, event in report], ["Oe 20000.0", "Oe 7000.0"])
        self.assertEqual([round(event["h_parallel_i_deg"], 6) for _text, event in report], [95.4, 40.0])
        self.assertTrue(report[1][0].startswith("H || I at 7000.0 Oe: rotator 40.0\u00b0 / 220.0\u00b0"))


class AtTheRunsClose(support.MagnonEndToEnd):
    def test_a_full_angle_scan_logs_h_parallel_i(self):
        h = self.make(mode="Angle+Field", outer="100", span=("0", "360", "30"))
        self.start(h)
        h.showerror.assert_not_called()
        events = [e for e in self.events(h) if e["event"] == "h_parallel_i"]
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["outer"], "Oe 100.0")
        self.assertIn("candidates_deg", events[0])
        kept = h.panel.__dict__.get("magnon_h_parallel_i")
        if events[0]["decided"]:
            self.assertAlmostEqual(kept["axis_deg"], events[0]["h_parallel_i_deg"] % 180)
            self.assertEqual(kept["run"], h.panel.rte_run_folder.name)
        else:
            self.assertIsNone(kept)
        self.assertEqual(self.events(h)[-1]["event"], "run_finished", "before the run closes")
        self.assertTrue(any("SHHV: H || I at 100.0 Oe" in line for line in h.logged), h.logged[-5:])

    def test_a_field_sweep_logs_none(self):
        h = self.make(measurement="SHHV-field", mode="Field", span=("-100", "100", "100"))
        self.start(h)
        self.assertEqual([e for e in self.events(h) if e["event"] == "h_parallel_i"], [])


if __name__ == "__main__":
    unittest.main()
