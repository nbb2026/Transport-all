"""Auto-SHHV's workflow (user, 2026-12-19): "first scan 2w at 7000Oe from 0 to -360degree, then calculate the max 2w
corresponding angle. then scan a new angle to set the max at the middle of the scan. the angle range is from -360 to
360degree. scan a 2w field sequence at1.5mA then 1w at 1000Oe/0.5mA. ... only a start button and can show the process
of workflow pls."  The page, worker and stage controller are test_rte_angle_end_to_end's; no window opens."""
import csv
import inspect
import json
import math
from pathlib import Path
import unittest
from unittest.mock import patch

import test_rte_angle_end_to_end as ete
from test_rte_angle_end_to_end import app


class TheMaximum(unittest.TestCase):
    def test_the_fit_finds_the_maximum_of_a_noisy_cosine_with_an_offset_step(self):
        angles = [-5.0 * n for n in range(73)]
        for maximum in (-95.0, -300.0, -10.0, 170.0):
            values = [3e-7 + 2e-6 * math.cos(math.radians(a - maximum)) + 4e-7 * math.cos(math.radians(3 * (a - maximum))) + (1.5e-7 * a / -360.0) for a in angles]
            fit = app.rte_auto_maximum(angles, values)
            self.assertAlmostEqual((fit["angle_deg"] - maximum + 180.0) % 360.0 - 180.0, 0.0, delta=3.0, msg=maximum)
            self.assertAlmostEqual(fit["amplitude_v"], 2e-6, delta=2e-7)
            self.assertEqual(fit["points"], 73)

    def test_blank_angles_and_readings_are_left_out_and_too_few_or_flat_is_refused(self):
        angles = [-30.0 * n for n in range(13)]
        values = [1e-6 * math.cos(math.radians(a + 60.0)) for a in angles]
        self.assertAlmostEqual(app.rte_auto_maximum(angles + ["", None], values + [1.0, 2.0])["angle_deg"], -60.0, places=6)
        with self.assertRaisesRegex(ValueError, "at least 12 over 300"):
            app.rte_auto_maximum(angles[:8], values[:8])
        with self.assertRaisesRegex(ValueError, "not above"):
            app.rte_auto_maximum(angles, [1e-6 * (-1) ** n for n in range(13)])
        with self.assertRaisesRegex(ValueError, "not above"):
            app.rte_auto_maximum(angles, [2e-6] * 13)

    def test_the_range_puts_the_maximum_in_the_middle_inside_the_stages_limit(self):
        for maximum, step, expected in ((-95.0, 5.0, (-275.0, 85.0, -95.0)), (-93.0, 5.0, (-275.0, 85.0, -95.0)), (-300.0, 5.0, (-120.0, 240.0, 60.0)),
                                        (0.0, 5.0, (-180.0, 180.0, 0.0)), (-180.0, 5.0, (-360.0, 0.0, -180.0)), (179.0, 5.0, (-360.0, 0.0, -180.0)),
                                        (-359.0, 5.0, (-180.0, 180.0, 0.0)), (100.0, 30.0, (-90.0, 270.0, 90.0))):
            found = app.rte_auto_range(maximum, step)
            self.assertEqual(found, expected, maximum)
            self.assertTrue(all(abs(angle) <= app.NEWMARK_CABLE_LIMIT_DEG for angle in found[:2]))
            self.assertEqual(found[1] - found[0], 360.0)

    def test_the_line_says_where_the_workflow_is(self):
        """User, 2026-12-19: "Remember to add a status bar that displays the current step and updates the progress in real time."."""
        self.assertEqual(app.rte_auto_progress_text(1, None, 9, 0.5),
                         "Auto-SHHV: 1) 2ω pre-scan 7000 G: running 50 %  2) 2ω, 9 field(s): waiting  3) 1ω 1000 G, 0.5 mA: waiting  |  step 1 of 3, whole workflow 5 %")
        self.assertEqual(app.rte_auto_progress_text(2, (-275.0, 85.0, -95.0), 9, 1 / 3, "4"),
                         "Auto-SHHV: 1) 2ω pre-scan 7000 G: done  2) 2ω, 9 field(s), -275° to 85° (2ω maximum at -95°): running 33 %, field 4 of 9  3) 1ω 1000 G, 0.5 mA: waiting  |  step 2 of 3, whole workflow 36 %")
        self.assertEqual(app.rte_auto_progress_text(3, (-275.0, 85.0, -95.0), 9, 1.0),
                         "Auto-SHHV: 1) 2ω pre-scan 7000 G: done  2) 2ω, 9 field(s), -275° to 85° (2ω maximum at -95°): done  3) 1ω 1000 G, 0.5 mA: running 100 %  |  step 3 of 3, whole workflow 100 %")
        self.assertIn("1) 2ω pre-scan at 7000 G, 0° to -360°", app.RTE_AUTO_IDLE_TEXT)
        self.assertEqual((app.RTE_AUTO_TABS, app.RTE_AUTO_PRE_FIELD_G, app.RTE_AUTO_PRE_RANGE, app.RTE_AUTO_1W_FIELD_G, app.RTE_AUTO_1W_CURRENT_MA),
                         (("Auto-SHHV",), "7000", ("0", "-360"), "1000", "0.5"))


class TheWorkflow(ete.OuterScanTests):
    """The three scans on the harness's magnet (100 G per A, 10 A at most): the pre-scan at 100 G, the list
    "100, 20" G, the 1ω scan at 50 G.  SR830-1's X is a cosine of the stage angle with its maximum at ``maximum``."""

    def make_auto(self, maximum=-95.0, amplitude=1e-6, step="30"):
        h = self.make_field_list("100, 20", meter="sr830", span=("0", "-360", step))
        panel = h.panel
        self.assertEqual(panel.rte_measurement, "Auto-SHHV")
        for name, value in (("RTE_AUTO_PRE_FIELD_G", "100"), ("RTE_AUTO_1W_FIELD_G", "50")):
            patcher = patch.object(app, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        panel.ppms_transport_current_var.set("1.5")
        panel.ppms_transport_harmonic_a_var.set("1+2+3")

        def sample(lockins):
            angle = h.stage.last_state["angle_deg"]
            # The 2ω signal is in Y (B23B, 2026-12-18); X has its maximum elsewhere, so a fit of X would centre the scans wrongly.
            return {"sr830_8_y_v": 2e-7 + amplitude * math.cos(math.radians(angle - maximum)), "sr830_8_x_v": 1e-7 * math.cos(math.radians(angle - 20.0)), "sr830_8_r_v": 1e-6, "sr830_8_theta_deg": 5.0,
                    "sr830_8_reference_valid": True}
        panel._acquire_ppms_first_point = lambda frequency, lockins, duration: (sample(lockins), 2)
        panel._average_ppms_transport_sample = lambda frequency, lockins, duration: sample(lockins)
        h.askstring = app.simpledialog.askstring
        h.askstring.reset_mock()
        h.askyesno.reset_mock()
        app.filedialog.askdirectory.reset_mock()
        h.said, h.lines, h.asked = [], [], []
        real_ask = app.ask_scan_start

        def ask(parent, title, question, expected, warning="", **options):
            h.asked.append((title, question, expected, warning))
            return real_ask(parent, title, question, expected, warning, **options)
        patcher = patch.object(app, "ask_scan_start", ask)
        patcher.start()
        self.addCleanup(patcher.stop)
        real_set = panel.rte_auto_line.set

        def set_line(text):
            h.lines.append(text)
            real_set(text)
        panel.rte_auto_line.set = set_line
        panel._rte_dialog = lambda title, text, show=None: h.said.append((title, text))
        return h

    def press(self, h):
        h.panel._rte_start_pressed()
        self.pump(h, until=lambda: h.panel.__dict__.get("rte_auto") is None and not h.panel.ppms_field_scan_running)

    @staticmethod
    def runs(h):
        found = []
        for folder in sorted(Path(h.folder.name).iterdir(), key=lambda path: path.stat().st_mtime_ns):
            with (folder / f"{folder.name}.log").open(encoding="utf-8") as handle:
                events = [json.loads(line) for line in handle]
            with (folder / f"{folder.name}.csv").open(encoding="utf-8-sig", newline="") as handle:
                rows = list(csv.DictReader(handle))
            found.append((folder, events, rows))
        return sorted(found, key=lambda run: run[1][0]["auto_shhv"]["step"])

    def test_start_runs_the_three_scans_centred_on_the_2w_maximum(self):
        h = self.make_auto(maximum=-95.0)
        panel = h.panel
        before = [variable.get() for variable in panel._rte_auto_boxes()]
        self.assertEqual(before, ["0", "-360", "100, 20", "1.5", "1+2+3"])
        self.assertEqual(panel.rte_auto_line.get(), app.RTE_AUTO_IDLE_TEXT)
        self.press(h)
        h.showerror.assert_not_called()
        self.assertEqual(h.said, [])
        # One question, one folder, no file name.
        self.assertEqual(h.askyesno.call_count, 1)
        question = h.askyesno.call_args.args[1]
        for text in ("1. 2ω pre-scan at 100 G, stage 0° to -360° in 30° steps, 1.5 mA RMS.", "2. 2ω at the fields +100, +20 G, 1.5 mA RMS, over 360° with that maximum in the middle.",
                     "3. 1ω at 50 G, 0.5 mA RMS, over the same stage range.", "SAMPLE HOLDER with its wires attached", "between -360° and +360° of the stage zero", "(SR830-1 Y, fit"):
            self.assertIn(text, question)
        # The window shows only the expected time and the warning: the stage sentence is the warning.
        self.assertEqual(len(h.asked), 1)
        self.assertEqual(h.asked[0][0], "Auto-SHHV")
        self.assertRegex(h.asked[0][2], r"^at least \d")
        warning = h.asked[0][3]
        for text in ("three scans one after another with no further question", "SAMPLE HOLDER with its wires attached", "between -360° and +360° of the stage zero, the positive side included"):
            self.assertIn(text, warning)
        self.assertEqual(app.filedialog.askdirectory.call_count, 1)
        h.askstring.assert_not_called()
        runs = self.runs(h)
        self.assertEqual(len(runs), 3)
        for folder, _events, _rows in runs:
            self.assertRegex(folder.name, r"^SHHV_\d{8}_\d{6}(_\d+)?$")
        prepared = [events[0] for _folder, events, _rows in runs]
        self.assertEqual([p["auto_shhv"]["step"] for p in prepared], [1, 2, 3])
        self.assertEqual([p["auto_shhv"]["name"] for p in prepared], ["2ω pre-scan", "2ω field sequence", "1ω scan"])
        self.assertNotIn("centre_deg", prepared[0]["auto_shhv"])
        for p in prepared[1:]:
            self.assertEqual(p["auto_shhv"]["centre_deg"], -90.0, "-95° rounded to the 30° step")
            self.assertAlmostEqual(p["auto_shhv"]["maximum_fit_deg"], -95.0, places=3)
            self.assertEqual(p["auto_shhv"]["pre_scan_folder"], str(runs[0][0]))
        self.assertEqual([p["outer"]["values"] for p in prepared], [[100.0], [100.0, 20.0], [50.0]])
        self.assertEqual([p["mode"] for p in prepared], ["Angle+Field"] * 3)
        # The stage: 0 to -360, then twice -270 to 90 (the second field's sweep runs back).
        angles = [[round(float(r["stage_angle_deg"])) for r in rows] for _folder, _events, rows in runs]
        down = [-30 * n for n in range(13)]
        up = [-270 + 30 * n for n in range(13)]
        self.assertEqual(angles, [down, up + up[::-1], up], "from the low end; the second field's sweep runs back (the alternating sweeps)")
        self.assertTrue(all(abs(angle) <= 360 for scan in angles for angle in scan))
        # The read current and the harmonic of each scan.
        self.assertEqual([c["current_rms_ma"] for c in h.configured], [1.5, 1.5, 0.5])
        self.assertEqual([c["harmonic_a"] for c in h.configured], [2, 2, 1])
        for _folder, events, _rows in runs:
            self.assertEqual(events[-1]["outcome"], "completed")
            self.assertEqual(events[-1]["outputs"], {"6221": "zeroed", "kepco": "zeroed"})
        # The boxes are the user's again; the line says how it ended.
        self.assertEqual([variable.get() for variable in panel._rte_auto_boxes()], before)
        self.assertEqual(panel.rte_auto_line.get(), "Auto-SHHV: 1) 2ω pre-scan 100 G: done  2) 2ω, 2 field(s), -270° to 90° (2ω maximum at -90°): done  3) 1ω 50 G, 0.5 mA: done  |  whole workflow 100 % || completed")
        self.assertIn("3) 1ω 50 G, 0.5 mA: running 100 %  |  step 3 of 3, whole workflow 100 %", h.lines[-2])
        # The line moved with every point: step 2's second field, and the whole workflow's share.
        self.assertTrue(any("2) 2ω, 2 field(s), -270° to 90° (2ω maximum at -90°): running 50 %, field 1 of 2  3) 1ω 50 G, 0.5 mA: waiting  |  step 2 of 3, whole workflow 50 %" in line for line in h.lines), h.lines[14:20])
        self.assertEqual(sum("step 1 of 3" in line for line in h.lines), 15, "one for the start, one for each of the 13 points and one with the range found")
        self.assertEqual(h.harmonic["830_a"], 1, "SR830-1 back on what its box shows (1+2+3: the first)")
        self.assertIsNone(panel.rte_auto)
        self.assertTrue(any("2ω maximum at stage -95.00°" in line and "from -270° to 90°, centred on -90°" in line for line in h.logged))
        self.assertEqual({entry[-1] for entry in h.log if entry[0] in ("stage", "kepco")}, {h.worker}, "all on the worker")

    def test_stop_in_the_second_scan_ends_the_workflow(self):
        h = self.make_auto()
        panel = h.panel

        def stop():
            if panel.rte_auto and panel.rte_auto["step"] == 2:
                panel.stop_ppms_field_scan()        # the Stop button, while the worker is in a move
            else:
                h.move_hooks[-240.0] = stop
        h.move_hooks[-240.0] = stop
        self.press(h)
        runs = self.runs(h)
        self.assertEqual([events[-1]["outcome"] for _folder, events, _rows in runs], ["completed", "stopped"])
        self.assertIsNone(panel.rte_auto)
        self.assertTrue(panel.rte_auto_line.get().endswith("|| ended: Stop, an OFF button or Stop stage was pressed in scan 2 of 3"), panel.rte_auto_line.get())
        self.assertEqual([variable.get() for variable in panel._rte_auto_boxes()], ["0", "-360", "100, 20", "1.5", "1+2+3"])
        self.assertFalse(panel.ppms_field_scan_running)

    def test_a_stop_pressed_while_a_scan_ends_is_not_swallowed(self):
        """Review, 2026-12-19: a Stop (or an OFF button, or Stop stage) pressed after the scan's last point, while the
        outputs are zeroed, leaves the scan "completed"; the next scan must not start."""
        for press in ("ppms_field_scan_stop_event", "rte_stage_stop_event"):
            with self.subTest(press=press):
                h = self.make_auto()
                panel, real = h.panel, h.kepco.force_output_off

                def off():
                    getattr(panel, press).set()
                    return real()
                h.kepco.force_output_off = off
                self.press(h)
                runs = self.runs(h)
                self.assertEqual([events[-1]["outcome"] for _folder, events, _rows in runs], ["completed"])
                self.assertIsNone(panel.rte_auto)
                self.assertIn("|| ended: Stop, an OFF button or Stop stage was pressed in scan 1 of 3", panel.rte_auto_line.get())

    def test_an_output_not_confirmed_at_zero_ends_the_workflow(self):
        h = self.make_auto()
        panel = h.panel
        panel._rte_zero_outputs_after_scan = lambda: setattr(panel, "rte_scan_outputs", {"6221": "zeroed", "kepco": "zero FAILED: boom"})
        self.press(h)
        self.assertEqual(len(self.runs(h)), 1)
        self.assertIsNone(panel.rte_auto)
        self.assertTrue(panel.rte_auto_line.get().endswith("|| ended: scan 1 of 3 completed, an output was not confirmed at zero"))

    def test_the_page_counts_as_busy_between_the_scans(self):
        h = self.make_auto()
        panel = h.panel
        panel.rte_auto = dict(step=1, saved=["0", "-360", "100, 20", "1.5", "1+2+3"], fields_count=2, launching=False)
        self.assertTrue(panel.rte_measurement_busy())
        self.assertFalse(panel.rte_set_measurement("PHE"), "no tab change between two scans of the workflow")
        panel.rte_auto = None
        self.assertFalse(panel.rte_measurement_busy())

    def test_a_pre_scan_without_a_cosine_ends_the_workflow_and_says_so(self):
        h = self.make_auto(amplitude=0.0)
        self.press(h)
        self.assertEqual(len(self.runs(h)), 1)
        self.assertEqual(len(h.said), 1)
        self.assertEqual(h.said[0][0], "Auto-SHHV")
        self.assertIn("no 2ω maximum from the pre-scan", h.said[0][1])
        self.assertIsNone(h.panel.rte_auto)

    def test_no_at_the_question_or_no_folder_starts_nothing(self):
        h = self.make_auto()
        h.askyesno.return_value = False
        self.press(h)
        self.assertEqual(list(Path(h.folder.name).iterdir()), [])
        self.assertIsNone(h.panel.__dict__.get("rte_auto"))
        h.askyesno.return_value = True
        with patch.object(app.filedialog, "askdirectory", return_value=""):
            self.press(h)
        self.assertEqual(list(Path(h.folder.name).iterdir()), [])
        self.assertEqual([entry for entry in h.log if entry[0] in ("stage", "kepco")], [])

    def test_a_scan_that_cannot_start_ends_the_workflow(self):
        h = self.make_auto()
        h.panel.rte_controllers["gauss"].connected = False
        self.press(h)
        self.assertEqual(h.showerror.call_count, 1)
        self.assertIn("Connect LS475", h.showerror.call_args.args[1])
        self.assertIsNone(h.panel.rte_auto)
        self.assertTrue(h.panel.rte_auto_line.get().endswith("|| ended: scan 1 of 3 was not started"))

    def test_sr830_1_must_be_measured_and_the_step_small_enough(self):
        h = self.make_auto()
        h.panel.ppms_simple_range[2].set("45")
        self.press(h)
        self.assertIn("at most 30°", h.showerror.call_args.args[1])
        h.panel.ppms_simple_range[2].set("30")
        h.panel.ppms_lockin_selection["830_a"].set(False)
        h.panel.ppms_lockin_selection["zurich"].set(True)
        h.panel.zurich_controller.mfli_connected = True
        self.press(h)
        self.assertIn("SR830-1", h.showerror.call_args.args[1])
        h.askyesno.assert_not_called()

    def test_on_another_tab_start_is_the_single_scan(self):
        h = self.make_auto()
        panel = h.panel
        ready = panel._rte_tab_snapshot()
        self.assertTrue(panel.rte_set_measurement("SHHV"))
        panel._rte_tab_restore(ready)
        self.pump(h)                    # the tab's harmonics are applied on the worker
        panel.ppms_simple_range[1].set("-60")
        panel.ppms_transport_harmonic_a_var.set("2")
        panel._rte_start_pressed()
        self.pump(h)
        self.assertEqual(h.showerror.call_args_list, [])
        h.askstring.assert_called_once()
        runs = list(Path(h.folder.name).iterdir())
        self.assertEqual(len(runs), 1)
        with (runs[0] / f"{runs[0].name}.log").open(encoding="utf-8") as handle:
            self.assertNotIn("auto_shhv", json.loads(handle.readline()))

    def test_the_start_button_and_the_line_are_wired(self):
        source = inspect.getsource(app.RTEPanel).replace('"', "'")
        self.assertIn("text='Start scan', command=self._rte_start_pressed", source)
        self.assertIn("self._rte_auto_scan_ended(outcome, results)", source)
        self.assertIn("show_trimmed(self.rte_auto_label, self.rte_auto_line)", source)


# The harness's own tests are not run a second time from this module.
def load_tests(loader, _tests, _pattern):
    suite = unittest.TestSuite()
    suite.addTests(loader.loadTestsFromTestCase(TheMaximum))
    for name in loader.getTestCaseNames(TheWorkflow):
        if name in TheWorkflow.__dict__:
            suite.addTest(TheWorkflow(name))
    return suite


if __name__ == "__main__":
    unittest.main()
