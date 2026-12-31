"""Auto-SHHV-4I (user, 2026-12-30): "add a Auto-SHHV-4I module between Auto-SHHV and Auto-Switch-IP-FF. which is performing 11I+ to
14I+ four direction autoSHHV. and add two additional summary plots show four direction's unconventional torque efficiency and
damping-like torque efficiency pls."  The page, worker and stage are test_rt_auto_shhv's, the 3706A test_rt_matrix's; no window,
and nothing here has been run on the real instruments."""
import json
import math
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

import test_rt_auto_shhv as auto
import test_rt_matrix as rtm
import test_rte_angle_end_to_end as ete
from test_rte_angle_end_to_end import app

setUpModule, tearDownModule = ete.setUpModule, ete.tearDownModule
FOUR = "Auto-SHHV-4I"
PADS = ("11", "12", "13", "14")
COLUMN_OF = {column: pad for pad, column in {"11": "11", "12": "01", "13": "13", "14": "16"}.items()}


DRAW_SERIES = app.CombinedControlApp._draw_nonlocal_series      # the tests' panels have a stand-in for it


class TheNumbers(unittest.TestCase):
    def test_xi_z_is_the_analysis_scripts(self):
        """shhv_hdlz_limit.py: C = R_PHE H_DLz / H + C0, a free offset, fields from 990 Oe, ξ per Oe as the damping-like one's."""
        hz, rphe, c0 = 0.02, 0.32, 4e-6
        fits = [dict(field_oe=field, A=0.0, B=0.0, A_se=0.0, B_se=0.0, C=rphe * hz / field + c0, C_se=1e-9) for field in (500.0, 1000.0, 2000.0, 3000.0, 5000.0, 7000.0)]
        fits[0]["C"] = 1.0       # below 990 Oe: not in the line
        found = app.rte_four_z(fits, rphe, 1.5, 1.0, 6.0)
        self.assertAlmostEqual(found["H_DLz_oe"], hz, places=9)
        self.assertAlmostEqual(found["xi_z"], hz * app.rte_auto_xi_per_oe(1.0, 6.0, 1.5), places=9)
        self.assertGreater(found["xi_z_se"], 0.0)
        self.assertEqual(set(app.rte_four_z(fits, None, 1.5, 1.0, 6.0).values()), {None}, "no R_PHE, no result")
        self.assertEqual(set(app.rte_four_z([], None, None).values()), {None})

    def test_the_remaining_time_is_the_sweeps_left_at_the_measured_pace(self):
        """User, 2026-12-31: "add a whole remaining time to here row pls." """
        clock = dict(start=100.0, left=None, done=0.0, sweep_s=360.0)
        self.assertEqual(app.rte_auto_left_s(clock, 34.0, 100.0), 34 * 360.0, "at the start: the start window's estimate")
        self.assertAlmostEqual(app.rte_auto_left_s(clock, 33.5, 100.0 + 220.0), 33.5 * (220.0 + 180.0), msg="half and half")
        self.assertAlmostEqual(app.rte_auto_left_s(clock, 30.0, 100.0 + 1760.0), 30 * 440.0, msg="four sweeps in 1760 s")
        self.assertAlmostEqual(app.rte_auto_left_s(clock, 31.0, 100.0 + 1760.0), 31 * 440.0, msg="a field again: one more, the pace stays")
        self.assertAlmostEqual(app.rte_auto_left_s(clock, 30.0, 100.0 + 2200.0), 30 * 440.0)
        self.assertEqual([app.rte_auto_left_text(value) for value in (0.0, 20.0, 3541.0, 18725.0)], ["0 min", "1 min", "1 h 00 min", "5 h 13 min"])

    def test_the_two_fields_farthest_from_the_damping_like_line(self):
        """User, 2026-12-31: "automatically identifies the two magnetic field values with the largest deviations from the linear fit"."""
        rahe, hk = 1.105, 7371.0
        off = {7000.0: 0.0, 5000.0: 5e-6, 4000.0: -1e-6, 3000.0: 0.0, 2000.0: -6e-6, 1000.0: 1e-6, 500.0: 9e-5}       # 500 Oe is not in the line
        fits = [dict(field_index=n, field_oe=field, A=rahe * (0.2 / 2 / (hk + field) - 6e-5 + d), A_se=1e-7, B=0.0, B_se=0.0) for n, (field, d) in enumerate(off.items(), 1)]
        lines = app.rte_auto_lines(fits, rahe, hk, None, 1.5, 1.0, 6.0)
        found = app.rte_auto_dl_worst(fits, lines)
        self.assertEqual([index for index, _off in found], [2, 5], "in the order measured")
        self.assertGreater(found[0][1], 0.0)
        self.assertLess(found[1][1], 0.0)
        self.assertEqual(app.rte_auto_dl_worst(fits[:2], app.rte_auto_lines(fits[:2], rahe, hk, None, 1.5)), [], "a line through two points")
        self.assertEqual(app.rte_auto_dl_worst(fits, app.rte_auto_lines(fits, None, hk, None, 1.5)), [], "no R_AHE, no line")

    def test_a_repeated_field_is_a_diamond_in_the_line_plots(self):
        canvas = Mock()
        canvas.winfo_width.return_value, canvas.winfo_height.return_value = 460, 300
        app.rte_auto_draw_line_plot(canvas, [(0.7, 1.0, True, "#111111", False), (0.8, 2.0, True, "#222222", True), (0.9, 2.0, True)], None, "x", "y", "", Mock())
        self.assertEqual((canvas.create_oval.call_count, canvas.create_polygon.call_count), (2, 1))

    def test_a_typed_alpha0_goes_round_with_the_wiring(self):
        """The pads' table (0C): 11 -> 13 0, 12 -> 10 90, 13 -> 11 180, 10 -> 12 -90; pad 14 is in 10's place now."""
        self.assertEqual([app.rte_four_alpha0(0.0, app.RTE_FOUR_TURN_DEG * n) for n in range(4)], [0.0, 90.0, 180.0, -90.0])
        self.assertEqual([app.rte_four_alpha0(45.0, app.RTE_FOUR_TURN_DEG * n) for n in range(4)], [45.0, 135.0, -135.0, -45.0])
        self.assertEqual((app.rte_four_alpha0(-270.0, None), app.rte_four_alpha0(-270.0, 0.0)), (-270.0, -270.0), "Auto-SHHV-1I: as typed")

    def test_directions_that_do_not_fit_together_are_said(self):
        values = [dict(I_plus=pad, alpha0_deg=angle, alpha0_warning=None) for pad, angle in zip(PADS, (0.0, 90.0, 180.0, -90.0))]
        self.assertEqual(app.rte_four_alpha0_warning(values), "")
        self.assertEqual(app.rte_four_alpha0_warning([]), "")
        self.assertEqual(app.rte_four_alpha0_warning([values[1], values[3]]), "", "only 12 and 14 measured: 180° apart")
        self.assertIn("not in 90° steps", app.rte_four_alpha0_warning([values[1], dict(values[3], alpha0_deg=180.0)]))
        self.assertIn("0°, 90°, 165°, -90°", app.rte_four_alpha0_warning([*values[:2], dict(values[2], alpha0_deg=165.0), values[3]]))
        self.assertEqual(app.rte_four_alpha0_warning([values[0], dict(values[1], alpha0_warning="CHECK")]), "CHECK Fit α0 of I+ 12")

    def test_the_summary_plot_has_a_place_for_every_direction(self):
        canvas = Mock()
        canvas.winfo_width.return_value, canvas.winfo_height.return_value = 460, 300
        app.rte_four_draw_plot(canvas, {0: (0.012, 0.003), 1: (None, None), 2: (-0.004, 0.002)}, "ξ_DL", 3, Mock(), "", 2)
        said = [call.kwargs.get("text") for call in canvas.create_text.call_args_list]
        for text in ("11 → 13", "12 → 14", "13 → 11", "14 → 12", "+0.012", "± 0.003", "-0.004", "no fit"):
            self.assertIn(text, said)
        self.assertEqual([call.kwargs["fill"] for call in canvas.create_oval.call_args_list if "fill" in call.kwargs], [app.RTE_FOUR_COLORS[0], app.RTE_FOUR_COLORS[2]])
        self.assertEqual(sum(call.kwargs.get("outline") == "#d32f2f" for call in canvas.create_oval.call_args_list), 1, "the direction the other plots show")
        app.rte_four_draw_plot(canvas, {}, "ξ_DL", 3, Mock())
        app.rte_four_draw_plot(object(), {}, "ξ_DL", 3, Mock())


class TheFourDirections(auto.TheWorkflow):
    """Each wiring has its own torques; the readings follow the pads the 3706A has closed, so a wrong wiring gives wrong numbers."""

    H_DL = {"11": -4.0, "12": -3.0, "13": -5.0, "14": -2.0}
    H_DLZ = {"11": 0.5, "12": -0.4, "13": 0.3, "14": 0.0}
    ALPHA0 = {"11": 0.0, "12": 90.0, "13": 180.0, "14": -90.0}

    def make_four(self, **options):
        h = self.make_auto(model=True, step="10", **options)
        panel = h.panel
        self.assertTrue(panel.rte_set_measurement(FOUR))
        for variable, value in zip(panel.ppms_simple_range, ("0", "-360", "10")):
            variable.set(value)
        panel.rte_outer_ranges["Angle+Field"][0].set("100, 50, 20")
        panel.ppms_transport_harmonic_a_var.set("1+2+3")
        panel.ppms_field_scan_stable_var.set("0")
        panel.ppms_acquisition_time_var.set("0.001")
        self.pump(h)        # the tab change sets SR830-1's harmonic
        h.mainframe = rtm.Mainframe()
        panel.rte_controllers["matrix"].instrument = h.mainframe
        h.output, h.switched, h.hook = 0, [], None
        real_query = panel._ppms_query_numbers
        panel._ppms_query_numbers = lambda key, command, count, *more, **named: [float(h.output)] if command == "OUTP?" else real_query(key, command, count, *more, **named)
        real_write = h.mainframe.write

        def write(message):
            if "exclusiveclose" in message:
                h.switched.append((message, panel.ppms_field_scan_running, len(h.configured)))
            real_write(message)
        h.mainframe.write = write

        def sample(lockins):
            stage, field = h.stage.last_state["angle_deg"], abs(h.gauss.field_g())
            pad = next((COLUMN_OF[channel[2:]] for channel in h.mainframe.closed if channel[1] == "1"), None)
            if h.hook:
                h.hook(pad)
            a, t = math.radians(-stage - self.ALPHA0[pad]), h.truth
            current = float(panel.ppms_transport_current_var.get()) * 1e-3
            second = (t["rahe"] * self.H_DL[pad] / 2.0 / (field + t["hk"]) * math.cos(a) + t["rphe"] * t["h_fl"] / field * math.cos(2 * a) * math.cos(a)
                      + (t["rphe"] * self.H_DLZ[pad] / field + 2e-6) * math.cos(2 * a) + 3e-4) * current
            return {"sr830_8_y_v": second, "sr830_8_x_v": current * (0.2 + t["rphe"] * math.sin(2 * a)), "sr830_8_r_v": 1e-6, "sr830_8_theta_deg": 5.0, "sr830_8_reference_valid": True}
        panel._acquire_ppms_first_point = lambda frequency, lockins, duration: (sample(lockins), 2)
        panel._average_ppms_transport_sample = lambda frequency, lockins, duration: sample(lockins)
        # The page's own numbers are the truth's, and every field of the small test magnet is in the lines.
        panel.rte_auto_rahe.set(str(h.truth["rahe"]))
        panel.rte_auto_hk.set(str(h.truth["hk"]))
        for name, value in (("RTE_AUTO_LINE_MIN_FIELD_OE", 5.0), ("RTE_AUTO_SPIKE_MIN_V", 1.0)):
            guard = patch.object(app, name, value)
            guard.start()
            self.addCleanup(guard.stop)
        return h

    # The inherited tests are Auto-SHHV-1I's and run in test_rt_auto_shhv.
    @staticmethod
    def summary(h):
        found = [path for path in (Path(h.folder.name) / "All-I").iterdir() if path.suffix == ".json"]
        assert len(found) == 1, found
        return json.loads(found[0].read_text(encoding="utf-8"))

    def test_the_four_directions_run_with_one_question_and_give_their_torques(self):
        h = self.make_four()
        panel = h.panel
        before = [variable.get() for variable in panel._rte_auto_boxes()]
        self.press(h)
        h.showerror.assert_not_called()
        self.assertEqual(h.said, [])
        self.assertEqual((h.askyesno.call_count, app.filedialog.askdirectory.call_count), (1, 1))
        self.assertEqual(h.asked[0][0], FOUR)
        self.assertIn("I+ on pad 11, 12, 13, 14", h.asked[0][3])
        self.assertIn("with the 6221 output read as off", h.asked[0][1])
        # The relays: four times, never during a scan, each before that direction's scans: four, then two (one pre-scan for all).
        self.assertEqual([(running, scans) for _message, running, scans in h.switched], [(False, 0), (False, 4), (False, 6), (False, 8)])
        self.assertEqual([message.split('"')[1] for message, *_ in h.switched],
                         [",".join(f"1{row}{ {'11': '11', '12': '01', '13': '13', '14': '16'}[pad]}" for row, pad in enumerate(pads, 1)) for pads in app.RTE_WIRING_CHOICES])
        # The user's folders: <cross>/All-I/11I+/AutoSHHV_<time>/..., the summary beside them.
        self.assertEqual([path.name for path in Path(h.folder.name).iterdir()], ["All-I"])
        root = Path(h.folder.name) / "All-I"
        self.assertEqual(sorted(path.name for path in root.iterdir() if path.is_dir()), [f"{pad}I+" for pad in PADS])
        for pad, pads in zip(PADS, app.RTE_WIRING_CHOICES):
            made = list((root / f"{pad}I+").iterdir())
            self.assertEqual(len(made), 1)
            self.assertRegex(made[0].name, r"^AutoSHHV_\d{8}_\d{6}")
            runs = [path for path in made[0].iterdir() if path.is_dir()]
            self.assertEqual(sorted(path.name[:4] for path in runs), ["PHE_", "SHHV", "SHHV", "SHHV"] if pad == "11" else ["PHE_", "SHHV"])
            self.assertEqual(sum(path.name.startswith("AutoSHHV_fit_") for path in made[0].iterdir()), 1)
            for run in runs:
                prepared = json.loads((run / f"{run.name}.log").read_text(encoding="utf-8").splitlines()[0])
                self.assertEqual(prepared["measurement"], FOUR)
                header, first = (run / f"{run.name}.csv").read_text(encoding="utf-8-sig").splitlines()[:2]
                row = dict(zip(header.split(","), first.split(",")))
                self.assertEqual(tuple(row[name] for name in app.K3706_PAD_COLUMNS), pads)
        # The torques put in come out, direction by direction, with α0 found from the scans.
        summary = self.summary(h)
        self.assertTrue(summary["complete"])
        per_oe = app.rte_auto_xi_per_oe(1.0, 6.0, 1.5)
        for found, pads in zip(summary["directions"], app.RTE_WIRING_CHOICES):
            pad = pads[0]
            self.assertEqual((found["I_plus"], found["I_minus"], found["V_plus"], found["V_minus"]), pads)
            self.assertEqual(found["alpha0_deg"], self.ALPHA0[pad], pad)
            self.assertAlmostEqual(found["H_DL_oe"], self.H_DL[pad], delta=0.02, msg=pad)
            self.assertAlmostEqual(found["xi_DL"], self.H_DL[pad] * per_oe, delta=0.01, msg=pad)
            self.assertAlmostEqual(found["H_DLz_oe"], self.H_DLZ[pad], delta=0.002, msg=pad)
            self.assertAlmostEqual(found["xi_z"], self.H_DLZ[pad] * per_oe, delta=0.001, msg=pad)
        # Afterwards: the boxes are the user's, the line says how it ended, the last wiring stays applied.
        self.assertEqual([variable.get() for variable in panel._rte_auto_boxes()], before)
        self.assertEqual(panel.rte_auto_now.get(), "Finished: I+ 11, 12, 13, 14 and the summary are saved")
        self.assertEqual(panel.rte_auto_whole.get(), "100 %")
        self.assertIsNone(panel.rte_four)
        self.assertEqual(panel.rte_wiring, {"I+": "14", "I-": "12", "V+": "13", "V-": "11"})
        self.assertTrue(any(line.startswith("I+ 12 (2 of 4): Step 2/3") for line in h.lines))
        self.on_their_threads(h)
        # A new α0 fits all four again; a click shows a direction in the other plots.
        panel.rte_auto_alpha0.set("45")
        panel._rte_auto_refit()
        self.assertEqual([value["alpha0_deg"] for value in panel._rte_four_values()], [45.0, 135.0, -135.0, -45.0])
        panel.rte_auto_alpha0.set("")
        panel._rte_auto_refit()
        for value, pad in zip(panel._rte_four_values(), PADS):
            self.assertAlmostEqual(value["H_DL_oe"], self.H_DL[pad], delta=0.02)
        with patch.object(panel.rte_four_canvases[0], "winfo_width", lambda: 492, create=True):
            panel._rte_four_pick(Mock(x=76 + 150))
        self.assertEqual(panel._rte_four_viewed()["pads"][0], "12")
        # Each tab shows its own run.
        self.pump(h)
        self.assertTrue(panel.rte_set_measurement("Auto-SHHV-1I"))
        self.pump(h)
        self.assertIsNone(panel.rte_auto_data)
        self.assertEqual(panel.rte_auto_now.get(), app.RTE_AUTO_START_TEXT)
        self.assertTrue(all(box.grid_removed for box in panel.rte_four_boxes if hasattr(box, "grid_removed")))
        self.assertTrue(panel.rte_set_measurement(FOUR))
        self.assertEqual(panel._rte_four_viewed()["pads"][0], "12")
        self.assertEqual(panel.rte_auto_now.get(), "Finished: I+ 11, 12, 13, 14 and the summary are saved")

    def test_one_pre_scan_gives_every_directions_stage_range(self):
        """User, 2026-12-31: "for Auto-SHHV-4I, only do once pre-scan, then you can get other three measure current scan angle range." """
        for ticked in (PADS, ("12", "14"), ("13", "14")):
            with self.subTest(ticked=ticked):
                h = self.make_four()
                panel = h.panel
                for pad, variable in zip(PADS, panel.rte_four_ticks):
                    variable.set(pad in ticked)
                self.press(h)
                h.showerror.assert_not_called()
                self.assertIn(f"the pre-scan for I+ {ticked[0]} only", h.asked[-1][3])
                kinds, ranges, first_fit = {}, {}, None
                for pad in ticked:
                    made = next((Path(h.folder.name) / "All-I" / f"{pad}I+").iterdir())
                    for run in sorted(path for path in made.iterdir() if path.is_dir()):
                        prepared = json.loads((run / f"{run.name}.log").read_text(encoding="utf-8").splitlines()[0])
                        setting = prepared["settings"]["auto_shhv"] if "auto_shhv" in prepared.get("settings", {}) else prepared["auto_shhv"]
                        kinds.setdefault(pad, []).append(setting["step"])
                        rows = [line.split(",") for line in (run / f"{run.name}.csv").read_text(encoding="utf-8-sig").splitlines()]
                        stages = [float(row[rows[0].index("stage_angle_deg")]) for row in rows[1:]]
                        if setting["step"] > 1:
                            ranges.setdefault(pad, set()).add((round(min(stages)), round(max(stages))))
                    saved = json.loads(next(made.glob("AutoSHHV_fit_*.json")).read_text(encoding="utf-8"))
                    first_fit = first_fit or saved
                    turn = -90.0 * (PADS.index(pad) - PADS.index(ticked[0]))
                    self.assertEqual((saved["pre_scan_of_I_plus"], saved["pre_scan_turned_deg"]), (None, None) if pad == ticked[0] else (ticked[0], turn))
                    self.assertAlmostEqual((saved["pre_scan_maximum_stage_deg"] - first_fit["pre_scan_maximum_stage_deg"] - turn + 180.0) % 360.0, 180.0, places=6)
                self.assertEqual({pad: sorted(steps) for pad, steps in kinds.items()}, {pad: [1, 1, 2, 3] if pad == ticked[0] else [2, 3] for pad in ticked})
                for pad in ticked:      # A < 0: the maximum is at stage -α0 - 180°, in the middle of the 360°
                    (low, high), = ranges[pad]
                    self.assertAlmostEqual(high - low, 360, delta=1)
                    self.assertLessEqual(max(abs(low), abs(high)), 360)
                    self.assertAlmostEqual(((low + high) / 2 + self.ALPHA0[pad] + 180.0 + 180.0) % 360.0, 180.0, delta=1.5, msg=pad)
                self.assertTrue(any(line.startswith(f"I+ {ticked[1]} (2 of {len(ticked)}): Step 2/3") for line in h.lines))
                self.assertFalse(any(line.startswith(f"I+ {ticked[1]} ") and "Step 1/3" in line for line in h.lines))
                self.assertEqual(panel.rte_auto_detail_vars[0].get(), f"from I+ {ticked[0]}, turned by {-90 * (PADS.index(ticked[-1]) - PADS.index(ticked[0]))}°")
                self.assertEqual(panel.rte_auto_whole.get(), "100 %")

    def test_the_whole_remaining_time_stands_in_the_row(self):
        h = self.make_four()
        panel, left, said = h.panel, [], []
        real = panel._rte_auto_show_left
        def show(ended):
            real(ended)
            if panel.rte_auto and not ended:
                left.append(panel.rte_auto_clock["left"])
                said.append(panel.rte_auto_left.get())
        panel._rte_auto_show_left = show
        self.assertEqual(panel.rte_auto_left.get(), "")
        self.press(h)
        h.showerror.assert_not_called()
        self.assertEqual(left[0], 4 * (3 + 1) + 2, "three fields and the 1ω scan each, two pre-scans once")
        self.assertTrue(all(later <= before + 1e-9 for before, later in zip(left, left[1:])), left)
        self.assertAlmostEqual(left[-1], 0.0)
        self.assertAlmostEqual(panel.rte_auto_clock["done"], 18.0)
        self.assertTrue(all(text.startswith("Whole remaining: ") for text in said))
        self.assertEqual(panel.rte_auto_left.get(), "", "nothing after the end")
        # Two of the fields scanned again: two sweeps, then the 1ω scan.
        panel.rte_four = None
        self.assertEqual(panel._rte_auto_sweeps_left(dict(step=2, fields_count=7, share=0.5, rescan=((1, 7000.0), (3, 5000.0)))), 2.0)

    def test_every_direction_has_its_own_1w_scan(self):
        """User, 2026-12-31: "add step 1w scan for all current direction." """
        h = self.make_four()
        panel, held, wholes = h.panel, [], []
        real_hold, real_show = panel._rte_auto_hold_field, panel._rte_auto_show
        def hold():
            found = real_hold()
            held.append((panel.rte_four["number"], panel.rte_auto["step"], found))
            return found
        def show(ended="", point=None):
            real_show(ended, point)
            wholes.append(panel.rte_auto_parts["whole"])
        panel._rte_auto_hold_field, panel._rte_auto_show = hold, show
        panel.rte_outer_ranges["Angle+Field"][0].set(f"100, 20, {app.RTE_AUTO_1W_FIELD_G}")      # ends at the 1ω scan's field
        self.press(h)
        h.showerror.assert_not_called()
        self.assertEqual({(number, value) for number, step, value in held if step == 2}, {(number, True) for number in range(4)}, "the field is held for each direction's 1ω scan")
        self.assertEqual({number for number, step, _value in held if step == 3}, {0, 1, 2, 3})
        self.assertTrue(all(later >= before - 1e-9 for before, later in zip(wholes, wholes[1:])), wholes)
        summary = self.summary(h)["directions"]
        self.assertEqual([value["R_PHE_of_I_plus"] for value in summary], list(PADS))
        for value in summary:
            self.assertAlmostEqual(value["R_PHE_ohm"], h.truth["rphe"], delta=1e-3)
        measured = [data["v1w"] for data in panel.rte_four_results]
        self.assertTrue(all(measured))
        self.assertEqual(len({id(points) for points in measured}), 4)

    def test_the_four_plots_show_every_direction_and_a_click_one(self):
        """User, 2026-12-31: "add a click next current direction function to this four UI like single-field fit pls."; "also this UI
        direct show all four current direction results." """
        h = self.make_four()
        panel = h.panel
        lines, sweeps, one_w, during = [], [], [], []
        real = panel._rte_auto_point
        def point(progress, row):
            real(progress, row)
            if panel.rte_four and panel.rte_four["number"] == 2 and panel.rte_auto["step"] == 2 and not during:     # clicks while I+ 13 is measured
                now = panel.rte_auto_data
                for _click in range(4):
                    panel._rte_four_next_view()
                    viewed = panel._rte_four_viewed()
                    during.append(None if viewed is None else round(viewed["turn_deg"]))
                    self.assertIs(panel.rte_auto_data, now, "what is measured is not changed by a click")
                panel._rte_four_next_view()     # I+ 11 stays shown to the end
        panel._rte_auto_point = point
        self.press(h)
        h.showerror.assert_not_called()
        self.assertEqual(during, [0, 90, 180, None])
        self.assertIs(panel._rte_four_viewed(), panel.rte_four_results[0])
        for value, pad in zip(self.summary(h)["directions"], PADS):
            self.assertAlmostEqual(value["H_DL_oe"], self.H_DL[pad], delta=0.02, msg="the clicks did not mix the directions")
        panel._draw_nonlocal_series = lambda canvas, series, *_args, **_options: one_w.append(list(series))
        with patch.object(app, "rte_four_draw_sweeps", lambda canvas, found, grid: sweeps.append(found)), \
                patch.object(app, "rte_auto_draw_line_plot", lambda canvas, points, line, *args, more_lines=(), **options: lines.append((canvas, len(points), line, list(more_lines)))):
            panel._rte_auto_redraw()
            self.assertEqual((sweeps, one_w[-1], len(lines), lines[0][3]), ([], ["1ω"], 2, []), "one direction: as on Auto-SHHV-1I")
            lines.clear()
            for _click in range(4):
                panel._rte_four_next_view()
            self.assertIsNone(panel._rte_four_viewed())
            self.assertEqual({place: len(curves) for place, (_axis, curves) in sweeps[-1].items()}, {place: 3 for place in range(4)})
            self.assertEqual(one_w[-1], [f"I+ {pad}" for pad in PADS])
            drawn = [entry for entry in lines[-4:] if entry[0] is not None]
            self.assertEqual([(count, line, [slope[2] for slope in more]) for _canvas, count, line, more in drawn], [(12, None, list(app.RTE_FOUR_COLORS))] * 2)
        # The single-field fit goes through the shown direction's fields.
        panel._rte_four_next_view()
        panel._rte_auto_next_fit()
        self.assertEqual(panel.rte_auto_fit_shown, panel.rte_four_results[0]["fits"][0]["field_index"])

    def test_a_direction_without_an_r_phe_is_not_in_the_field_like_plot(self):
        h = self.make_four()
        panel, real, lines = h.panel, h.panel._rte_auto_fit_rphe, []
        def fit():
            if panel.rte_auto_data["turn_deg"]:
                real()
        panel._rte_auto_fit_rphe = fit          # that of I+ 11 fails
        self.press(h)
        h.showerror.assert_not_called()
        self.assertEqual([value["R_PHE_ohm"] is None for value in self.summary(h)["directions"]], [True, False, False, False])
        with patch.object(app, "rte_auto_draw_line_plot", lambda canvas, points, line, *args, more_lines=(), **options: lines.append((canvas, len(points)))):
            panel._rte_auto_redraw()
        self.assertEqual([count for canvas, count in lines if canvas is not None], [12, 9])

    def test_the_small_sweep_plots_draw_what_they_are_given(self):
        canvas = Mock()
        canvas.winfo_width.return_value, canvas.winfo_height.return_value = 560, 333
        app.rte_four_draw_sweeps(canvas, {1: ((-90.0, 270.0), [("#111111", [(-90.0, 1e-6), (0.0, 2e-6), (270.0, 1.5e-6)])])}, Mock())
        frames = [call.args for call in canvas.create_rectangle.call_args_list]
        self.assertEqual(len(frames), 4)
        left, right, top, bottom = app.RTE_FOUR_MARGINS
        self.assertEqual((min(f[0] for f in frames), min(f[1] for f in frames), max(f[2] for f in frames), max(f[3] for f in frames)), (left, top, 560 - right, 333 - bottom), "as large as the other plots' axes")
        said = [call.kwargs.get("text") for call in canvas.create_text.call_args_list]
        self.assertEqual(said.count("not measured"), 3)
        self.assertIn("Y voltage (µV)", said)
        app.rte_four_draw_sweeps(object(), {}, Mock())

    def test_a_field_scanned_again_comes_before_the_end_of_a_direction(self):
        h = self.make_four()
        panel, real, asked = h.panel, h.panel._rte_auto_find_rescan, []
        def find(auto):
            real(auto)
            if panel.rte_four["number"] == 1 and not asked:
                asked.append(1)
                auto["rescan_next"] = ((2, 50.0),)
        panel._rte_auto_find_rescan = find
        self.press(h)
        h.showerror.assert_not_called()
        counts = [sum(path.is_dir() for path in next((Path(h.folder.name) / "All-I" / f"{pad}I+").iterdir()).iterdir()) for pad in PADS]
        self.assertEqual(counts, [4, 3, 2, 2])
        self.assertEqual(len(panel.rte_four_results[1]["v2w"]), 3)
        self.assertTrue(self.summary(h)["complete"])

    def disturbed(self, limit, pads=("12",)):
        """Two of four fields of the given directions measured with a wrong A the first time, and right when measured again."""
        h = self.make_four()
        panel, real = h.panel, h.panel._average_ppms_transport_sample
        panel.rte_outer_ranges["Angle+Field"][0].set("100, 80, 50, 20")
        panel.rte_auto_dl_limit = Mock(get=lambda: limit)
        h.off = {80.0: 1.5e-6, 50.0: -1.5e-6}

        def acquire(*args):
            values = real(*args)
            auto = panel.__dict__.get("rte_auto") or {}
            pad = app.RTE_WIRING_CHOICES[panel.rte_four["number"]][0]
            field = min((100.0, 80.0, 50.0, 20.0), key=lambda target: abs(target - abs(h.gauss.field_g())))
            if auto.get("step") == 2 and not auto.get("rescan") and pad in pads:
                values["sr830_8_y_v"] += h.off.get(field, 0.0) * math.cos(math.radians(-h.stage.last_state["angle_deg"] - self.ALPHA0[pad]))
            return values
        panel._average_ppms_transport_sample = acquire
        panel._acquire_ppms_first_point = lambda *args: (acquire(*args), 2)
        return h

    def test_a_large_damping_like_error_measures_the_two_worst_fields_again(self):
        """User, 2026-12-31: "Repeat the measurements at these two field values and update the linear fit and error bars using the
        additional data, while retaining the original measurement data." """
        quiet = self.disturbed("")
        self.press(quiet)
        errors = {value["I_plus"]: value["xi_DL_se"] for value in self.summary(quiet)["directions"]}
        limit = math.sqrt(errors["12"] * max(errors[pad] for pad in ("11", "13", "14")))
        self.assertGreater(errors["12"], 3 * max(errors[pad] for pad in ("11", "13", "14")))
        self.assertEqual([len(data["v2w"]) for data in quiet.panel.rte_four_results], [4] * 4, "an empty box: never")

        h = self.disturbed(repr(limit))
        panel = h.panel
        self.press(h)
        h.showerror.assert_not_called()
        self.assertIn("the 2 fields farthest from the damping-like line are measured once more", h.asked[0][1])
        self.assertEqual([len(data["v2w"]) for data in panel.rte_four_results], [4, 6, 4, 4], "only the direction with the large error")
        data = panel.rte_four_results[1]
        self.assertEqual({len(points) for points in data["v2w"].values()}, {37})
        first = quiet.panel.rte_four_results[1]["v2w"]
        for index in range(1, 5):
            for before, now in zip(first[index], data["v2w"][index]):
                self.assertAlmostEqual(before[1], now[1], places=9, msg="the first sweeps are kept")
        self.assertEqual([(fit["field_index"], fit.get("repeat_of_field_index"), round(fit["field_oe"], -1)) for fit in data["fits"]][4:], [(5, 2, data["fits"][1]["field_oe"].__round__(-1)), (6, 3, data["fits"][2]["field_oe"].__round__(-1))])
        found = self.summary(h)["directions"]
        self.assertEqual([value["dl_repeat"] is None for value in found], [True, False, True, True])
        said = found[1]["dl_repeat"]
        self.assertEqual([(field["field_index"], field["field_g"], field["new_field_index"]) for field in said["fields"]], [(2, 80.0, 5), (3, 50.0, 6)])
        self.assertAlmostEqual(said["before"]["xi_DL_se"], errors["12"], places=6)
        self.assertLess(found[1]["xi_DL_se"], said["before"]["xi_DL_se"])
        folder = next((Path(h.folder.name) / "All-I" / "12I+").iterdir())
        saved = json.loads(next(folder.glob("AutoSHHV_fit_*.json")).read_text(encoding="utf-8"))
        self.assertEqual((len(saved["fields"]), saved["dl_repeat"], saved["xi_DL_se"]), (6, said, found[1]["xi_DL_se"]))
        self.assertEqual(sum(path.is_dir() for path in folder.iterdir()), 3, "the field sequence, the two fields again and the 1ω scan, each a run of its own")
        self.assertTrue(any("field 2 of 4 again" in line for line in h.lines), h.lines[-5:])
        self.assertTrue(any("The fields farthest from the line, 80 G and 50 G, are measured once more" in line for line in h.logged))
        self.assertTrue(any("with the repeated fields ξ_DL = " in line for line in h.logged))
        # Another Fit α0 typed afterwards fits all six sweeps again.
        panel._rte_four_refit()
        self.assertEqual([len(result["fits"]) for result in panel.rte_four_results], [4, 6, 4, 4])

    def test_the_repeat_comes_once_and_after_the_bad_points(self):
        h = self.disturbed("0", pads=PADS)
        panel, real, asked = h.panel, h.panel._rte_auto_find_rescan, []
        def find(auto):
            real(auto)
            asked.append((panel.rte_four["number"], tuple(panel.rte_auto_data["v2w"])))
            if asked[-1] == (0, (1, 2, 3, 4)) and len(asked) == 1:
                auto["rescan_next"] = ((1, 100.0),)
            elif asked[-1] == (0, (1, 2, 3, 4, 5, 6)) and len(asked) == 3:
                auto["rescan_next"] = ((6, 50.0),)        # a bad point in the repeated sweep: that one is replaced
        panel._rte_auto_find_rescan = find
        self.press(h)
        h.showerror.assert_not_called()
        self.assertEqual([len(data["v2w"]) for data in panel.rte_four_results], [6] * 4)
        self.assertEqual([number for number, _keys in asked], [0] * 4 + [1, 1, 2, 2, 3, 3], "at most one repeat each, whatever the error is then")
        folder = next((Path(h.folder.name) / "All-I" / "11I+").iterdir())
        self.assertEqual(sum(path.is_dir() for path in folder.iterdir()), 7, "two pre-scans, the sequence, 100 G again, the repeat, 50 G of it again, the 1ω scan")
        self.assertTrue(self.summary(h)["complete"])

    def test_a_direction_with_its_maximum_elsewhere_is_noticed(self):
        """No pre-scan of its own, but its highest field's sweep covers 360°: α0 and the check are from that, as they were from its pre-scan."""
        h = self.make_four()
        with patch.dict(self.H_DL, {"13": 5.0}):       # the other sign: the maximum is 180° away
            self.press(h)
        found = self.summary(h)["directions"]
        self.assertEqual([value["alpha0_deg"] for value in found], [0.0, 90.0, 0.0, -90.0])
        self.assertIn("not in 90° steps", app.rte_four_alpha0_warning(found))
        saved = json.loads(next((Path(h.folder.name) / "All-I" / "13I+").glob("*/AutoSHHV_fit_*.json")).read_text(encoding="utf-8"))
        self.assertAlmostEqual(abs(saved["maximum_stage_deg"] - saved["pre_scan_maximum_stage_deg"]), 180.0, delta=1.0)

    def test_every_plots_axes_are_equally_large(self):
        """User, 2026-12-30: "same width and height for each part pls." """
        h = self.make_four()
        panel = h.panel
        class Paper:
            def __init__(self, width):
                self.width, self.frames = width, []
            def winfo_width(self): return self.width
            def winfo_height(self): return 295
            def create_rectangle(self, *at, **_options): self.frames.append(at)
            def __getattr__(self, name):
                if name.startswith(("create_", "delete", "bbox", "tag_", "move")):
                    return lambda *_args, **_options: (0, 0, 10, 10)
                raise AttributeError(name)
        for tab, margins in ((app.RTE_FOUR_TAB, app.RTE_FOUR_MARGINS), (app.RTE_AUTO_TABS[0], app.RTE_ONE_MARGINS)):
            four = tab == app.RTE_FOUR_TAB
            papers = [Paper(480) for _ in range(8 if four else 6)]
            for paper in papers:
                paper.ppms_compact_plot = True
            bar = Paper(62)
            with patch.multiple(panel, rte_measurement=tab, rte_auto_canvases=papers[:4], rte_auto_fit_canvases=papers[4:6], rte_four_canvases=papers[6:], rte_auto_colorbar=bar, _draw_nonlocal_series=DRAW_SERIES.__get__(panel), create=True):
                panel._rte_four_even()
                panel._rte_auto_redraw()
                app.rte_auto_draw_colorbar(bar, {1000.0: "#111111", 7000.0: "#222222"})
            left, right, top, bottom = margins
            for paper in papers[:5] + papers[6:]:
                frames = paper.frames[:4] if four and paper is papers[0] else paper.frames[:1]      # the four small V_2ω plots: together
                self.assertEqual((frames[0][0], frames[0][1], frames[-1][2], frames[-1][3]), (left, top, 480 - right, 295 - bottom), tab)
            self.assertEqual((bar.frames[-1][1], bar.frames[-1][3]), (top, 295 - bottom), "the colour bar is as high as the axes")

    def test_only_the_ticked_directions_are_run(self):
        """User, 2026-12-30: "add an additional selection in Auto-SHHV-4I to select measure which current direction. default is all from 11I+ to 14I+ pls." """
        h = self.make_four()
        panel = h.panel
        self.assertEqual([variable.get() for variable in panel.rte_four_ticks], [True] * 4)
        for variable in panel.rte_four_ticks:
            variable.set(False)
        panel._rte_start_pressed()
        self.assertIn("no current direction is chosen", str(h.showerror.call_args[0][1]))
        self.assertEqual((h.askyesno.call_count, h.switched), (0, []))
        h.showerror.reset_mock()
        for place in (1, 3):
            panel.rte_four_ticks[place].set(True)
        panel.rte_auto_alpha0.set("0")      # that of I+ 11, though 11 is not measured
        app.filedialog.askdirectory.return_value = str(Path(h.folder.name) / "All-I")      # All-I itself chosen: no second one in it
        self.press(h)
        h.showerror.assert_not_called()
        self.assertIn("I+ on pad 12, 14, the pre-scan for I+ 12 only;", h.asked[-1][3])
        self.assertEqual([message.split('"')[1] for message, *_ in h.switched], ["1101,1216,1311,1413", "1116,1201,1313,1411"])
        self.assertEqual(sorted(path.name for path in (Path(h.folder.name) / "All-I").iterdir() if path.is_dir()), ["12I+", "14I+"])
        summary = self.summary(h)
        self.assertEqual((summary["complete"], summary["directions_chosen"]), (True, ["12", "14"]))
        for found, pad in zip(summary["directions"], ("12", "14")):
            self.assertEqual((found["I_plus"], found["alpha0_deg"], found["alpha0_warning"]), (pad, self.ALPHA0[pad], None))
            self.assertAlmostEqual(found["H_DL_oe"], self.H_DL[pad], delta=0.02, msg=pad)
        self.assertTrue(any(line.startswith("I+ 14 (2 of 2): Step 2/3") for line in h.lines))
        self.assertEqual((panel.rte_auto_now.get(), panel.rte_auto_whole.get()), ("Finished: I+ 12, 14 and the summary are saved", "100 %"))
        with patch.object(panel.rte_four_canvases[0], "winfo_width", lambda: 492, create=True):
            panel._rte_four_pick(Mock(x=76 + 150))      # the place of 12
            self.assertEqual(panel._rte_four_viewed()["pads"][0], "12")
            panel._rte_four_pick(Mock(x=76 + 250))      # 13: not measured
            self.assertEqual(panel._rte_four_viewed()["pads"][0], "12")

    def test_stop_ends_the_whole_run_and_keeps_the_directions_done(self):
        h = self.make_four()

        def hook(pad):
            if pad == "12" and not h.panel.ppms_field_scan_stop_event.is_set():
                h.panel.ppms_field_scan_stop_event.set()
        h.hook = hook
        self.press(h)
        self.assertEqual(len(h.switched), 2)
        self.assertIsNone(h.panel.rte_four)
        self.assertIn("I+ 12 (2 of 4): Workflow ended: Stop", h.panel.rte_auto_now.get())
        self.assertRegex(h.panel.rte_auto_whole.get(), r"^3\d %, ended$")
        summary = self.summary(h)
        self.assertEqual((summary["complete"], [found["I_plus"] for found in summary["directions"]]), (False, ["11"]))
        # And it can be started again.
        h.hook = None
        self.press(h)
        self.assertEqual(h.panel.rte_auto_now.get(), "Finished: I+ 11, 12, 13, 14 and the summary are saved")

    def test_stop_before_the_first_scan_ends_it(self):
        h = self.make_four()
        real = h.panel._rte_matrix_apply

        def pressed(**options):
            real(**options)
            h.panel._rte_auto_button_pressed()
        h.panel._rte_matrix_apply = pressed
        self.press(h)
        self.assertEqual((len(h.switched), h.configured), (1, []))
        self.assertIn("pressed while the wiring was set", h.panel.rte_auto_now.get())

    def test_the_relays_do_not_switch_with_a_source_on_or_when_not_confirmed(self):
        for case in ("on", "stuck"):
            with self.subTest(case=case):
                h = self.make_four()
                if case == "on":
                    h.output = 1
                else:
                    h.mainframe.stuck = True
                self.press(h)
                self.assertEqual(len(h.switched), 0 if case == "on" else 1)
                self.assertEqual(h.configured, [], "no scan")
                self.assertIsNone(h.panel.__dict__.get("rte_auto"))
                self.assertIn("ended: the wiring was not set", h.panel.rte_auto_now.get())
                self.assertEqual(len(h.said), 1)

    def test_a_missing_3706a_or_6221_is_said_at_the_start(self):
        for key, words in (("matrix", "the 3706A is not connected"), ("6221", "the 6221 is not connected")):
            with self.subTest(key=key):
                h = self.make_four()
                if key == "matrix":
                    h.panel.rte_controllers["matrix"].instrument = None
                else:
                    h.panel.ppms_instrument_controllers["6221"].connected = False
                    with self.assertRaisesRegex(RuntimeError, words):       # the page's own check speaks first at the button
                        h.panel._rte_wiring_check()
                    continue
                h.panel._rte_start_pressed()
                self.assertIn(words, str(h.showerror.call_args[0][1]))
                self.assertEqual(h.askyesno.call_count, 0)


for name in [name for name in dir(auto.TheWorkflow) if name.startswith("test") and name not in vars(TheFourDirections)]:
    setattr(TheFourDirections, name, None)

if __name__ == "__main__":
    unittest.main()
