"""Auto-Switch-IP-FF's workflow (user, 2026-12-23: "add an Auto-switch-IP module between switch-IP and NLH. First it will scan PHE
from 0 to -360 to find out the angle which H || I. then at the H || I angle do the SSE scan. then H perpendicular to I angle do
SSE scan. get the real zero field point and delta-V at the real zero field point. Finally at the real zero field point use
switch-IP function to gradually increase the pulse current, let's say +500G, +-2mA, -500G, +-4mA,+500G, +-6mA"; "five figure
pls.").  The page, worker, stage and 6221 are the stand-ins of test_rte_angle_end_to_end and test_switch_page; no window."""
import csv
import json
import math
import random
import re
import types
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import test_rte_angle_end_to_end as ete
import test_switch_page as switch_page
from test_ppms_motor_debug import app

setUpModule, tearDownModule = ete.setUpModule, ete.tearDownModule

IP = app.RTE_ASW_FLOWS["Auto-Switch-IP-FF"]
CENTRE, OPEN, DV = -60.0, 30.0, 1e-6        # the model sample's loop: centre and half-width in G, ΔV in V


def branch_value(field, down, along=True):
    """V_2ω of the model sample: a loop (H ∥ I) or two dips (H ⊥ I) about CENTRE."""
    h = field - CENTRE + (OPEN if down else -OPEN)
    return DV / 2.0 * math.tanh(h / 6.0) + 3e-7 if along else 3e-7 - 2e-7 * math.exp(-(h / 15.0) ** 2)


def sweep(along=True, step=5.0):
    up = [-200.0 + step * n for n in range(int(400 / step) + 1)]
    return [(x, branch_value(x, False, along)) for x in up] + [(x, branch_value(x, True, along)) for x in up[-2::-1]]


def phe(parallel=-89.0, sign=-1.0, step=5.0):
    stages = [-step * n for n in range(int(360 / step) + 1)]
    return stages, [2.0 + sign * 0.49 * math.sin(2 * math.radians(-stage + parallel)) + 0.003 * math.cos(math.radians(stage)) for stage in stages]


class TheAngles(unittest.TestCase):
    def test_the_two_angles_come_from_the_sin_2_alpha(self):
        for parallel in (-89.0, -49.6, 0.0, 4.0, -174.0, -139.5):
            with self.subTest(parallel=parallel):
                found = app.rte_asw_angles(*phe(parallel))
                self.assertAlmostEqual(found["first_deg"], parallel, delta=0.11)
                self.assertAlmostEqual(found["second_deg"], parallel - 90.0, delta=0.11)
                self.assertAlmostEqual(found["amplitude_ohm"], 0.49, places=3)

    def test_the_angles_stay_on_the_scanned_side(self):
        for tenth in range(0, 1800, 7):
            found = app.rte_asw_angles(*phe(-tenth / 10.0, step=15.0))
            self.assertTrue(-175.0 <= found["first_deg"] <= 5.0, found["first_deg"])
            self.assertTrue(-265.0 <= found["second_deg"] <= -85.0)

    def test_the_other_handedness_exchanges_them(self):
        self.assertAlmostEqual(app.rte_asw_angles(*phe(-89.0, sign=1.0))["second_deg"] % 180.0, -89.0 % 180.0, delta=0.11)

    def test_no_sin_2_alpha_or_too_few_points_give_no_angle(self):
        stages = [-5.0 * n for n in range(73)]
        with self.assertRaisesRegex(ValueError, "no clear sin 2α"):
            app.rte_asw_angles(stages, [2.0 + 0.1 * (-1) ** n for n in range(73)])
        with self.assertRaisesRegex(ValueError, "points"):
            app.rte_asw_angles(stages[:8], [2.0] * 8)
        with self.assertRaisesRegex(ValueError, "points"):
            app.rte_asw_angles(stages[:40], [2.0] * 40)


class TheSweeps(unittest.TestCase):
    def test_the_real_zero_field_and_delta_v_of_a_loop(self):
        found = app.rte_asw_sweep(sweep(), True)
        self.assertAlmostEqual(found["zero_field_g"], CENTRE, delta=1.0)
        self.assertAlmostEqual(found["delta_v"], DV, delta=0.01 * DV)
        self.assertAlmostEqual(found["branch_fields_g"][0], CENTRE - OPEN, delta=1.0)

    def test_a_sweep_begun_at_the_positive_end_gives_the_same(self):
        points = sweep()
        turn = len(points) // 2
        found = app.rte_asw_sweep(points[turn:] + points[1:turn + 1], True)
        self.assertAlmostEqual(found["zero_field_g"], CENTRE, delta=1.0)
        self.assertAlmostEqual(found["delta_v"], DV, delta=0.01 * DV)

    def test_the_dips_of_h_perpendicular_i(self):
        found = app.rte_asw_sweep(sweep(False), False)
        self.assertAlmostEqual(found["zero_field_g"], CENTRE, delta=1.0)
        self.assertAlmostEqual(found["delta_v"], 0.0, delta=0.02 * DV)

    def test_the_sweeps_show_which_angle_is_h_parallel_i(self):
        """User, 2026-12-23: "some times you cannot distinguish the H || I and H |- I, so you can judge it after the two angle
        SSE results come out."""""
        for number, points in ((1, (sweep(True), sweep(False))), (2, (sweep(False), sweep(True)))):
            found = app.rte_asw_both_sweeps(*points)
            self.assertEqual(found["parallel_scan"], number)
            self.assertAlmostEqual(found["parallel"]["zero_field_g"], CENTRE, delta=1.0)
            self.assertAlmostEqual(found["parallel"]["delta_v"], DV, delta=0.01 * DV)

    def test_a_small_loop_among_large_dips_is_still_found(self):
        noise = [2e-8 * math.sin(7.0 * n) for n in range(161)]
        loop, dips = [(x, 0.4 * v + e) for (x, v), e in zip(sweep(True), noise)], [(x, 3.0 * v - e) for (x, v), e in zip(sweep(False), noise)]
        self.assertEqual(app.rte_asw_both_sweeps(dips, loop)["parallel_scan"], 2)

    def test_a_drift_between_the_branches_is_not_an_odd_loop(self):
        """Review, 2026-12-23: a jump at the turn of the H ⊥ I sweep."""
        dips = [(x, v + (4e-7 if n > 80 else 0.0)) for n, (x, v) in enumerate(sweep(False))]
        weak = [(x, 0.4 * v) for x, v in sweep(True)]
        self.assertEqual(app.rte_asw_both_sweeps(dips, weak)["parallel_scan"], 2)

    def test_two_alike_sweeps_decide_nothing(self):
        for along in (True, False):
            with self.subTest(along=along), self.assertRaisesRegex(ValueError, "do not show which angle is H ∥ I"):
                noise = [2e-8 * math.sin(7.0 * n) for n in range(161)]
                points = [(x, v + e) for (x, v), e in zip(sweep(along), noise)]
                app.rte_asw_both_sweeps(points, points)

    def test_a_sweep_that_cannot_be_read_is_an_error(self):
        flat = [(x, 1e-7) for x, _v in sweep()]
        for points, text in ((sweep()[:10], "only 10 points"), (sweep()[:81], "there and back"), ([(x + 300.0, v) for x, v in sweep()], "not believed"), (flat, "no crossing")):
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, text):
                app.rte_asw_sweep(points, True)

    def test_a_closed_loop_ends_it(self):
        up = [(x, 1e-6 * math.tanh((x - CENTRE) / 20.0)) for x, _v in sweep()[:81]]
        with self.assertRaisesRegex(ValueError, "not open at its centre"):
            app.rte_asw_both_sweeps(up + up[-2::-1], sweep(False))


class TheStates(unittest.TestCase):
    PLAN = dict(assist=(), preset_g=500.0, pulses=(2.0, 4.0, 6.0), pulse_us=50.0, loop_max=6.0, loop_step=2.0, loop_points=13, delay_s=10.0)

    def test_the_users_sequence(self):
        """"+500G, +-2mA, -500G, +-4mA,+500G, +-6mA", the pulses at the real zero field."""
        states = app.rte_asw_states(self.PLAN, -89.0, -61.5, -89.0)
        self.assertEqual([(s["field_g"], s["pulse_ma"]) for s in states],
                         [(500.0, 0.0), (-61.5, 2.0), (-61.5, -2.0), (-500.0, 0.0), (-61.5, 4.0), (-61.5, -4.0), (500.0, 0.0), (-61.5, 6.0), (-61.5, -6.0)])
        self.assertEqual([s["state"] for s in states], list(range(1, 10)))
        self.assertEqual({(s["angle_deg"], round(s["width_s"] * 1e6, 6)) for s in states}, {(-89.0, 50.0)})

    def test_the_switched_part(self):
        reads = [dict(state=n, pulse_ma=p, v=v) for n, (p, v) in enumerate(((0, 1.0), (2, 1.0), (-2, 0.8), (0, 0.0), (4, 0.7), (-4, 0.2), (0, 1.0), (6, 0.9)), 1)]
        ratios = app.rte_asw_ratios(reads, -1.0)
        self.assertEqual([(r["pulse_ma"], round(r["percent"], 6)) for r in ratios], [(2, 20.0), (4, 50.0)], "the third amplitude is not complete")
        self.assertEqual([(r["state"], r["pulse_ma"], round(r["percent"], 6)) for r in app.rte_asw_ratios([r for r in reads if r["state"] not in (1, 3)], -1.0)], [(4, 4, 50.0)], "a read left out shifts no other")
        self.assertAlmostEqual(app.rte_asw_loop_opening([(6, 1.0), (0, 0.9), (-6, 0.0), (0, 0.3), (6, 1.0)], 2.0), 30.0)
        self.assertIsNone(app.rte_asw_loop_opening([(5, 1.0), (1, 0.9), (-5, 0.0)], 2.0))

    def test_the_times_and_the_status(self):
        seconds = app.rte_asw_seconds(IP, self.PLAN)
        self.assertEqual(len(seconds), 5)
        self.assertAlmostEqual(seconds[0], 73 * 2.5 + 360.0 / app.NEWMARK_SPEED_DEG_S)
        self.assertAlmostEqual(seconds[1], 161 * (2.5 + app.STFMR_FIELD_SETTLE_REQUIRED_SAMPLES * app.RTE_FIELD_SETTLE_POLL_S) + 180.0 / app.NEWMARK_SPEED_DEG_S)
        self.assertAlmostEqual(seconds[4], 13 * 20.0)
        said = app.rte_asw_status(IP, 4, 0.5, dict(plan=self.PLAN, seconds=[1, 1, 1, 2, 5], zero_field_g=-61.5, angles=dict(first_deg=-89.0, second_deg=-179.0)))
        self.assertEqual(said["states"], ("done", "done", "done", "running", "waiting"))
        self.assertEqual(said["values"], ("done", "done", "done", "50 %", "waiting"))
        self.assertAlmostEqual(said["whole"], 0.4)
        self.assertEqual(said["details"][1:], ("stage -89°", "stage -179°", "±2, 4, 6 mA at -61.5 G", "±6 mA at -61.5 G"))
        judged = app.rte_asw_status(IP, 4, 0.5, dict(plan=self.PLAN, angles=dict(first_deg=-89.0, second_deg=-179.0, parallel_deg=-179.0, perpendicular_deg=-89.0)))
        self.assertEqual(judged["details"][1:3], ("stage -89° (H ⊥ I)", "stage -179° (H ∥ I)"))
        self.assertEqual(app.rte_asw_status(IP, 0, 0.0, {})["whole"], 0.0)
        self.assertEqual(app.rte_asw_status(IP, 6, 0.0, {})["whole"], 1.0)


class ThePlots(unittest.TestCase):
    @staticmethod
    def canvas(width=420, height=300):
        canvas = Mock()
        canvas.winfo_width.return_value, canvas.winfo_height.return_value = width, height
        return canvas

    def data(self):
        plan = TheStates.PLAN
        stages, r = phe()
        reads = [dict(state=n, pulse_ma=p, preset_g=f, field_g=CENTRE, v=v * 1e-6) for n, (f, p, v) in enumerate(((500.0, 0.0, 0.8), (-61.5, 2.0, 0.8), (-61.5, -2.0, 0.7), (-500.0, 0.0, -0.2), (-61.5, 4.0, 0.3)), 1)]
        return dict(plan=dict(plan, i_phe=0.5), phe=[(s, v * 0.5e-3) for s, v in zip(stages, r)], first=sweep(), second=sweep(False), reads=reads,
                    loop=[(p, v * 1e-6) for p, v in ((6, 0.8), (0, 0.8), (-6, -0.2), (0, -0.2), (6, 0.8))], angles=dict(app.rte_asw_angles(stages, r), parallel_deg=-89.0, perpendicular_deg=-179.0),
                    sweeps=app.rte_asw_both_sweeps(sweep(), sweep(False)), ratios=app.rte_asw_ratios(reads, DV), loop_opening=100.0)

    @staticmethod
    def texts(canvas):
        return [call.kwargs.get("text") for call in canvas.create_text.call_args_list]

    def test_the_pulse_plots_y_range_follows_the_points_not_the_dv_lines(self):
        """User, 2026-12-24: reads near 11 µV were flat because the ΔV levels (4.5 and -2.7 µV) set the range."""
        def dashed(canvas):
            return [call.args for call in canvas.create_line.call_args_list if call.kwargs.get("dash") == (6, 4)]
        for levels, shown in (((4.5e-6, -2.7e-6), 0), ((11.05e-6, -2.7e-6), 1), ((11.1e-6, 10.95e-6), 2)):
            for number in (4, 5):
                with self.subTest(plot=number, levels=levels):
                    data, canvas = self.data(), self.canvas()
                    data["sweeps"]["parallel"].update(levels_v=levels, delta_v=levels[0] - levels[1])
                    data["reads"] = [dict(state=n, pulse_ma=2.0 * (n % 3), preset_g=500.0, field_g=CENTRE, v=v * 1e-6) for n, v in enumerate((10.9, 11.0, 11.2), 1)]
                    data["loop"] = [(6, 11.2e-6), (0, 11.0e-6), (-6, 10.9e-6), (0, 11.0e-6), (6, 11.2e-6)]
                    app.rte_asw_draw(canvas, IP, number, data, Mock())
                    ticks = [float(call.kwargs["text"]) for call in canvas.create_text.call_args_list if call.kwargs.get("anchor") == "e"]
                    self.assertGreaterEqual(min(ticks), 10.5)
                    self.assertLessEqual(max(ticks), 11.5)
                    self.assertEqual(len(dashed(canvas)), shown)
                    said = [text for text in self.texts(canvas) if "ΔV of the H ∥ I loop" in text]
                    self.assertEqual(said, ["- - ΔV of the H ∥ I loop" if shown else "ΔV of the H ∥ I loop: 7.20 µV"])

    def test_each_plot_draws_its_points_and_says_its_result(self):
        data, wanted = self.data(), {1: ("H ∥ I at -89°", "H ⊥ I at -179°", "Stage angle (°)", "X (mV)"), 2: ("H ∥ I", "field down", "field up", "Field (G)", "Y (µV)"), 3: ("H ⊥ I", "Field (G)"),
                                     4: ("Read number", "△ +500 G  ▽ -500 G", "± 2"), 5: ("Pulse current (mA)", "open at 0 mA: 100 % of ΔV")}
        for number, words in wanted.items():
            with self.subTest(plot=number):
                canvas, grid = self.canvas(), Mock()
                app.rte_asw_draw(canvas, IP, number, data, grid)
                said = self.texts(canvas)
                for word in words:
                    if word != "± 2":
                        self.assertIn(word, said)
                self.assertEqual(grid.call_count, 1)
        canvas = self.canvas()
        app.rte_asw_draw(canvas, IP, 4, data, Mock())
        self.assertIn("±2 mA: 10 %", self.texts(canvas))
        self.assertEqual(canvas.create_polygon.call_count, 2, "the two presets as triangles")
        self.assertEqual([call.kwargs["fill"] for call in canvas.create_oval.call_args_list], [app.RTE_ASW_RED, app.RTE_ASW_BLUE, app.RTE_ASW_RED])

    def test_every_drawn_point_is_inside_the_frame(self):
        data = self.data()
        for number in range(1, 6):
            canvas = self.canvas()
            app.rte_asw_draw(canvas, IP, number, data, Mock())
            left, top, right, bottom = canvas.create_rectangle.call_args.args
            for call in canvas.create_oval.call_args_list:
                x0, y0, x1, y1 = call.args
                self.assertTrue(left - 0.01 <= (x0 + x1) / 2 <= right + 0.01 and top - 0.01 <= (y0 + y1) / 2 <= bottom + 0.01, (number, call.args))

    def test_the_results_and_the_empty_plots(self):
        lines = [text for text, _colour in app.rte_asw_result_lines(IP, self.data())]
        for text in ("H ∥ I: stage -89° (odd loop, SSE angle 1)", "H ⊥ I: stage -179°", "Switch loop open at 0 mA: 100 % of ΔV"):
            self.assertIn(text, lines)
        self.assertTrue(any(line.startswith("Real zero field (H ∥ I): -6") for line in lines))
        self.assertFalse(any("COMPLIANCE" in line for line in lines))
        self.assertIn(("6221 COMPLIANCE REACHED, pulses smaller than set: +6, -6 mA", "#c00000"), app.rte_asw_result_lines(IP, dict(self.data(), compliance=[6.0, -6.0])))
        for number in range(1, 7):
            for data in ({}, dict(plan=dict(TheStates.PLAN, i_phe=0.5), phe=[], first=[], second=[], reads=[], loop=[]), dict(self.data(), angles=app.rte_asw_angles(*phe()), sweeps=None, ratios=None, loop=[(6.0, 1e-6)], first=sweep()[:3])):
                app.rte_asw_draw(self.canvas(), IP, number, data, Mock())
            app.rte_asw_draw(self.canvas(1, 1), IP, number, self.data(), Mock())
            app.rte_asw_draw(object(), IP, number, self.data(), Mock())     # a stand-in without a canvas's calls: nothing


class TheWorkflow(ete.EndToEnd):
    """The five scans on the stand-ins: the magnet gives 100 G per A, the model sample answers the stage angle, the field and the
    6221's pulses."""

    def make_switch(self, parallel=-89.0, exchanged=False, model=None):
        h = switch_page.SwitchScan.make_switch(self)
        panel = h.panel
        for patcher in (patch.object(app, "RTE_FIELD_SETTLE_POLL_S", 1e-4), patch.dict(IP, angle_field_g="300", ranges=dict(phe=("0", "-360", "15"), first=("-2", "2", "0.1"), second=("-2", "2", "0.1")),
                                                                                       scans=tuple(dict(scan, settle_s="0") for scan in IP["scans"]))):       # no real waits
            patcher.start()
            self.addCleanup(patcher.stop)
        self.assertTrue(panel.rte_set_measurement("Auto-Switch-IP-FF"))
        panel._rte_asw().boxes["delay_s"].set("0.001")
        h.pulses, h.last, h.last_step, h.down, h.state, h.presets = 0, None, None, False, 1.0, []

        def sample(_lockins):
            auto, field = panel.__dict__.get("rte_auto") or {}, h.gauss.field_g()
            angle, step = h.stage.last_state["angle_deg"], auto.get("step")
            along = abs(math.cos(math.radians(angle - parallel))) > 0.7
            x = 0.5e-3 * (2.0 + (0.49 if exchanged else -0.49) * math.sin(2 * math.radians(-angle + parallel)))
            if step in (2, 3):
                if h.last is None or abs(field - h.last) > 1e-6:
                    h.down = h.last is not None and h.last_step == step and field < h.last
                h.last_step, h.last = step, field
                y = branch_value(field, h.down, along)
            else:
                if len(h.fake.trains) > h.pulses:       # sent since the last read: 6 mA switches all of it, less in part
                    h.pulses, h.state = len(h.fake.trains), 2e3 * h.fake.trains[-1]["SOUR:WAVE:OFFS"] / 6.0
                elif step == 4:                         # no pulse: the field preset before this read
                    h.state = 1.0 if h.presets[-1] > 0 else -1.0
                y = 3e-7 + DV / 2.0 * h.state
            values = {"sr830_8_x_v": x, "sr830_8_y_v": y, "sr830_8_r_v": abs(y), "sr830_8_theta_deg": 5.0, "sr830_8_reference_valid": True}
            return model(step, values) if model else values
        real_field = h.gauss.read_field

        def read_field():
            value = real_field()
            if abs(value["field"]) > 400.0:
                h.presets.append(value["field"])
            return value
        h.gauss.read_field = read_field
        panel._acquire_ppms_first_point = lambda frequency, lockins, duration: (sample(lockins), 2)
        panel._average_ppms_transport_sample = lambda frequency, lockins, duration: sample(lockins)
        h.askyesno.reset_mock()
        app.filedialog.askdirectory.reset_mock()
        app.simpledialog.askstring.reset_mock()
        h.said, h.asked, real_ask = [], [], app.ask_scan_start

        def ask(parent, title, question, expected, warning="", **options):
            h.asked.append((title, question, expected, warning))
            return real_ask(parent, title, question, expected, warning, **options)
        patcher = patch.object(app, "ask_scan_start", ask)
        patcher.start()
        self.addCleanup(patcher.stop)
        panel._rte_dialog = lambda title, text, show=None: h.said.append((title, text))
        return h

    def press(self, h):
        h.panel._rte_start_pressed()
        self.pump(h, until=lambda: h.panel.__dict__.get("rte_auto") is None and not h.panel.ppms_field_scan_running)
        self.pump(h)        # SR830-1's harmonic put back at the end

    @staticmethod
    def folder(h):
        made = list(Path(h.folder.name).iterdir())
        assert len(made) == 1 and re.fullmatch(r"AutoSwitchIP-FF_\d{8}_\d{6}(_\d+)?", made[0].name), made
        return made[0]

    @classmethod
    def runs(cls, h):
        found = []
        for folder in (path for path in cls.folder(h).iterdir() if path.is_dir()):
            with (folder / f"{folder.name}.log").open(encoding="utf-8") as handle:
                events = [json.loads(line) for line in handle]
            with (folder / f"{folder.name}.csv").open(encoding="utf-8-sig", newline="") as handle:
                found.append((folder, events, list(csv.DictReader(handle))))
        return sorted(found, key=lambda run: run[1][0]["auto_switch_ip_ff"]["step"])

    def test_start_runs_the_five_scans(self):
        h = self.make_switch()
        panel = h.panel
        before, mode = panel._rte_tab_snapshot(), panel.ppms_simple_mode.get()
        self.press(h)
        h.showerror.assert_not_called()
        self.assertEqual(h.said, [], h.logged[-6:])
        self.assertEqual((h.askyesno.call_count, len(h.asked), app.filedialog.askdirectory.call_count), (1, 1, 1))
        app.simpledialog.askstring.assert_not_called()
        runs = self.runs(h)
        self.assertEqual([re.sub(r"_\d{8}_\d{6}(_\d+)?$", "", folder.name) for folder, _e, _r in runs], ["PHE", "SSE_-89deg", "SSE_-179deg", "Switch-IP", "Switch-IP"])
        prepared = [events[0] for _f, events, _r in runs]
        self.assertEqual([p["mode"] for p in prepared], ["Angle+Field", "Field", "Field", "Switch", "Switch-loop"])
        self.assertEqual([events[-1]["outcome"] for _f, events, _r in runs], ["completed"] * 5)
        column = lambda run, name: [float(row[name]) for row in runs[run][2]]
        self.assertEqual({row["stage_angle_deg"] for row in runs[1][2]}, {"-89.0"})
        self.assertEqual({row["stage_angle_deg"] for row in runs[2][2]}, {"-179.0"})
        self.assertEqual({row["stage_angle_deg"] for run in runs[3:] for row in run[2]}, {"-89.0"}, "the pulses at H ∥ I")
        self.assertEqual([len(run[2]) for run in runs], [25, 81, 81, 9, 13])
        self.assertEqual({row["6221_current_rms_ma"] for row in runs[0][2]}, {"0.5"})
        self.assertEqual({row["6221_current_rms_ma"] for run in runs[1:] for row in run[2]}, {"1.5"})
        zero = prepared[3]["auto_switch_ip_ff"]["zero_field_g"]
        self.assertAlmostEqual(zero, CENTRE, delta=1.5)
        self.assertEqual(column(3, "pulse_current_ma"), [0, 2, -2, 0, 4, -4, 0, 6, -6])
        self.assertEqual(column(3, "write_target_field_g"), [600, zero, zero, -600, zero, zero, 600, zero, zero])
        for value in column(3, "measured_field_g") + column(4, "measured_field_g"):
            self.assertAlmostEqual(value, zero, delta=2.0, msg="every read at the real zero field")
        self.assertEqual(column(4, "pulse_current_ma"), [6, 4, 2, 0, -2, -4, -6, -4, -2, 0, 2, 4, 6])
        self.assertEqual([round(2e3 * train["SOUR:WAVE:OFFS"], 6) for train in h.fake.trains], [2, -2, 4, -4, 6, -6, 6, 4, 2, -2, -4, -6, -4, -2, 2, 4, 6], "no other pulse, none at 0 mA")
        # The results, on the page and in the summary.
        summary, = self.folder(h).glob("AutoSwitchIP-FF_summary_*.json")
        summary = json.loads(summary.read_text(encoding="utf-8"))
        self.assertEqual(summary["scans_done"], 5)
        self.assertEqual(summary["runs"], [str(folder) for folder, _e, _r in runs])
        self.assertEqual([summary["angles"][key] for key in ("first_deg", "second_deg", "parallel_deg", "perpendicular_deg")], [-89.0, -179.0, -89.0, -179.0])
        self.assertAlmostEqual(summary["delta_v_at_real_zero_field_v"], DV, delta=0.02 * DV)
        self.assertEqual([round(entry["percent"] / 5) * 5 for entry in summary["switch_ratios"]], [35, 65, 100])
        self.assertAlmostEqual(summary["loop_opening_percent"], 100.0 / 3.0, delta=2.0, msg="the ±2 mA pulses are the last ones before 0 mA")
        self.assertEqual(len(summary["switch_reads"]), 9)
        # Everything as before the start, the outputs off.
        self.assertEqual((panel._rte_tab_snapshot(), panel.ppms_simple_mode.get()), (before, mode))
        self.assertEqual([variable.get() for variable in panel._rte_asw().value_vars], ["done"] * 5)
        self.assertTrue(panel._rte_asw().now.get().startswith("Finished"))
        self.assertFalse(h.fake.output)
        self.assertEqual(h.gauss.field_g(), 0.0)
        self.assertEqual(h.harmonic["830_a"], 1, "SR830-1 back on its box's harmonic")
        self.assertFalse(panel.rte_measurement_busy())

    def again(self, h):
        h.panel._rte_asw_start(repeat='switch')
        self.pump(h, until=lambda: h.panel.__dict__.get("rte_auto") is None and not h.panel.ppms_field_scan_running)
        self.pump(h)

    def test_repeat_switch_runs_the_pulses_again_from_the_kept_results(self):
        """User, 2026-12-23: "when do step 1 and 2, the data can be saved, then I can repeat step 3 to find the best condition for
        switching."  """
        h = self.make_switch()
        panel, boxes = h.panel, h.panel._rte_asw().boxes
        state = lambda button: button.options["state"]
        panel._rte_auto_buttons(False)
        self.assertEqual((state(panel._rte_asw().repeat_button), state(panel._rte_asw().load_button)), ("disabled", "normal"), "nothing is kept yet")
        self.press(h)
        panel._rte_auto_buttons(False)
        self.assertEqual(state(panel._rte_asw().repeat_button), "normal")
        self.assertRegex(panel._rte_asw().kept_text.get(), r"^Kept: H ∥ I -89°, zero -\d+(\.\d)? G, ΔV \+\d\.\d{3} µV \(AutoSwitchIP-FF_\d{8}_\d{6}\)$")
        first, = self.folder(h).glob("*.json")
        first = json.loads(first.read_text(encoding="utf-8"))
        self.assertIsNone(first["repeat_of"])
        self.assertEqual([len(first[key]) for key in ("phe_points", "sse_angle_1_points", "sse_angle_2_points")], [25, 81, 81])
        phe, trains = list(panel._rte_asw().data["phe"]), len(h.fake.trains)
        for key, value in dict(max_ma="4", pulses="4", loop_max="4", loop_step="4", pulse_us="100", preset_g="450").items():
            boxes[key].set(value)
        panel.rte_stage_stop_event.set()        # a Stop stage pressed since then does not end it
        self.again(h)
        self.assertEqual((h.said, app.filedialog.askdirectory.call_count), ([], 1), "no folder asked again: into the first run's")
        title, question, expected, warning = h.asked[1]
        for text in ("runs Switch-4 and Switch-5 again", "H ∥ I at stage -89°", "for each pulse amplitude 4 mA", "±450 G", "from +4 mA to -4 mA and back in 4 mA steps", "stage zero are the same", "One pulse of 100 µs", "SAMPLE HOLDER with its wires attached"):
            self.assertIn(text, question)
        self.assertNotIn("PHE: 1ω", question)
        for text in ("PULSES up to ±4 mA, 100 µs, compliance 100 V", "no further question", "SAMPLE HOLDER with its wires attached to -89° of the stage zero", "stage zero the same"):
            self.assertIn(text, warning, "the window shows this text only")
        self.assertEqual([round(2e3 * train["SOUR:WAVE:OFFS"], 6) for train in h.fake.trains[trains:]], [4, -4, 4, -4, 4])
        runs = self.runs(h)
        self.assertEqual(sorted(events[0]["auto_switch_ip_ff"]["step"] for _f, events, _r in runs), [1, 2, 3, 4, 4, 5, 5])
        repeated = [run for run in runs if run[1][0]["auto_switch_ip_ff"].get("repeat_of")]
        self.assertEqual(len(repeated), 2)
        for _folder, events, rows in repeated:
            self.assertEqual({row["stage_angle_deg"] for row in rows}, {"-89.0"})
            self.assertEqual(events[0]["auto_switch_ip_ff"]["zero_field_g"], first["real_zero_field_g"])
        summary = [json.loads(path.read_text(encoding="utf-8")) for path in self.folder(h).glob("*.json")]     # in the same second here: _2
        self.assertEqual(len(summary), 2, "the first run's summary is not written over")
        self.assertIn(first, summary)
        second, = (one for one in summary if one["repeat_of"])
        self.assertEqual((second["repeat_of"], second["runs"][:3], len(second["runs"])), (self.folder(h).name, first["runs"][:3], 5))
        self.assertEqual((second["angles"], second["delta_v_at_real_zero_field_v"], second["phe_points"]), (first["angles"], first["delta_v_at_real_zero_field_v"], first["phe_points"]))
        self.assertEqual([entry["pulse_ma"] for entry in second["switch_ratios"]], [4])
        self.assertEqual(panel._rte_asw().data["phe"], phe, "the PHE and SSE plots stay")
        self.assertTrue(panel._rte_asw().now.get().startswith("Finished: 2 scans"))
        lines = [text for text, _colour in app.rte_asw_result_lines(IP, panel._rte_asw().data)]
        self.assertIn("Earlier, same PHE/SSE:", lines)
        self.assertRegex(lines[-1], r"±600 G, 30 µs, delay 0.001 s: 2 mA \d+ %, 4 mA \d+ %, 6 mA \d+ %; loop ±6 mA \d+ %")
        self.assertEqual(len(panel._rte_asw().kept["results"]), 2)

    def test_switch_4_and_switch_5_are_chosen_one_by_one(self):
        """User, 2026-12-23: "split switch to switch-4 and switch-5 two selections pls."  """
        h = self.make_switch()
        panel, ticks = h.panel, h.panel._rte_asw().switch_vars
        self.assertEqual({step: variable.get() for step, variable in ticks.items()}, {4: True, 5: True}, "both, as before")
        for variable in ticks.values():
            variable.set(False)
        self.press(h)       # neither: the PHE and the SSE sweeps, kept for later
        self.assertEqual((h.said, h.fake.trains), ([], []))
        self.assertEqual([events[0]["auto_switch_ip_ff"]["step"] for _f, events, _r in self.runs(h)], [1, 2, 3])
        warning = h.asked[-1][3]
        self.assertIn("runs 3 scans", warning)
        self.assertNotIn("PULSES", warning)
        self.assertIn("SAMPLE HOLDER", warning)
        self.assertIn("No pulse is sent", h.asked[-1][1])
        self.assertTrue(panel._rte_asw().now.get().startswith("Finished: 3 scans"))
        self.assertEqual([value.get() for value in panel._rte_asw().value_vars], ["done"] * 3 + ["not run"] * 2)
        self.assertIsNotNone(panel._rte_asw().kept)
        asked = len(h.asked)
        panel._rte_asw_start(repeat='switch')
        self.assertIn("tick Switch-4, Switch-5 or both", h.showerror.call_args.args[1])
        self.assertEqual(len(h.asked), asked)
        panel._rte_asw().boxes["loop_max"].set("4")
        sent = {4: [2, -2, 4, -4, 6, -6], 5: [4, 2, 0, -2, -4, -2, 0, 2, 4]}
        for chosen, other, kept_name, largest in ((5, 4, "loop_opening", 4), (4, 5, "ratios", 6)):
            with self.subTest(chosen=chosen):
                ticks[chosen].set(True)
                ticks[other].set(False)
                before, runs = len(h.fake.trains), len(self.runs(h))
                self.again(h)
                self.assertEqual(h.said, [])
                self.assertEqual([round(2e3 * train["SOUR:WAVE:OFFS"], 6) for train in h.fake.trains[before:]], [value for value in sent[chosen] if value])
                self.assertEqual(len(self.runs(h)), runs + 1)
                _title, question, _expected, warning = h.asked[-1]
                self.assertIn(f"runs Switch-{chosen} with no further question", warning)
                self.assertIn(f"PULSES up to ±{largest} mA", warning)
                self.assertNotIn(f"Switch-{other}", warning + question)
                self.assertNotIn(f"{other}. Switch", question)
                self.assertIsNotNone(panel._rte_asw().data.get(kept_name))
                self.assertEqual(panel._rte_asw().value_vars[other - 1].get(), "not run")
                self.assertTrue(panel._rte_asw().now.get().startswith("Finished: 1 scan and"))
                self.assertEqual({row["stage_angle_deg"] for _f, events, rows in self.runs(h) if events[0]["auto_switch_ip_ff"]["step"] == chosen for row in rows}, {"-89.0"})
        self.assertRegex(panel._rte_asw().kept["results"][0], r"^30 µs, delay 0.001 s: loop ±4 mA \d+ %$")
        self.assertRegex(panel._rte_asw().kept["results"][1], r"^±600 G, 30 µs, delay 0.001 s: 2 mA \d+ %, 4 mA \d+ %, 6 mA \d+ %$")
        summaries = [json.loads(path.read_text(encoding="utf-8")) for path in self.folder(h).glob("*.json")]
        self.assertEqual(sorted(one["switch_scans_chosen"] for one in summaries), [[], [4], [5]])

    def repeat_sse(self, h, *steps):
        own = h.panel._rte_asw()
        for step, variable in own.sse_vars.items():
            variable.set(step in steps)
        h.panel._rte_asw_start(repeat="sse")
        self.pump(h, until=lambda: h.panel.__dict__.get("rte_auto") is None and not h.panel.ppms_field_scan_running)
        self.pump(h)
        return own

    def test_repeat_sse_takes_the_ticked_sweeps_again(self):
        """User, 2026-12-24: "add a line on the top of repeat switch: repeat SSE, give SSE-2 and SSE-3 two selections pls."  """
        size = [1.0]
        h = self.make_switch(model=lambda step, values: dict(values, sr830_8_y_v=size[0] * values["sr830_8_y_v"]) if step in (2, 3) else values)
        panel, own = h.panel, h.panel._rte_asw()
        state = lambda: (own.sse_button.options["state"], own.repeat_button.options["state"])
        panel._rte_auto_buttons(False)
        self.assertEqual(({step: variable.get() for step, variable in own.sse_vars.items()}, state()), ({2: True, 3: True}, ("disabled", "disabled")))
        self.press(h)
        panel._rte_auto_buttons(False)
        self.assertEqual(state(), ("normal", "normal"))
        first, trains, before = dict(own.kept), len(h.fake.trains), {folder.name for folder, _e, _r in self.runs(h)}
        self.assertEqual(len(first["runs"]), 3)
        for steps, factor, angles in (((2, 3), 2.0, {2: "-89.0", 3: "-179.0"}), ((2,), 3.0, {2: "-89.0"}), ((3,), 3.0, {3: "-179.0"})):
            with self.subTest(steps=steps):
                size[0], old = factor, dict(own.kept)
                self.repeat_sse(h, *steps)
                self.assertEqual((h.said, len(h.fake.trains)), ([], trains), "no pulse")
                new = [run for run in self.runs(h) if run[0].name not in before]
                before |= {run[0].name for run in new}
                self.assertEqual({events[0]["auto_switch_ip_ff"]["step"]: {row["stage_angle_deg"] for row in rows} for _f, events, rows in new}, {step: {angle} for step, angle in angles.items()})
                self.assertEqual({row["6221_current_rms_ma"] for _f, _e, rows in new for row in rows}, {"1.5"})
                self.assertAlmostEqual(own.kept["delta_v"], (3.0 if steps == (3,) else factor) * first["delta_v"], delta=0.05 * abs(first["delta_v"]))
                self.assertEqual((own.kept["phe"], own.kept["angles"]["parallel_deg"], own.kept["results"]), (first["phe"], -89.0, []))
                for step, role in ((2, "first"), (3, "second")):
                    (self.assertNotEqual if step in steps else self.assertEqual)(own.kept["runs"][step - 1], old["runs"][step - 1])
                    if step not in steps:
                        self.assertEqual(own.kept[role], old[role])
                self.assertEqual([value.get() for value in own.value_vars], ["kept"] + ["done" if step in steps else "kept" for step in (2, 3)] + ["not run"] * 2)
                warning = h.asked[-1][3]
                self.assertIn("runs " + " and ".join(f"SSE-{step}" for step in steps) + " with no further question, KEPCO", warning)
                for text in ("no pulse is sent", "SAMPLE HOLDER with its wires attached to " + " and then ".join(f"{float(angle):g}°" for angle in angles.values()), "1.5 mA RMS"):
                    self.assertIn(text, warning)
        self.assertEqual(app.filedialog.askdirectory.call_count, 1, "all in the first run's folder")
        summaries = [json.loads(path.read_text(encoding="utf-8")) for path in self.folder(h).glob("*.json")]
        self.assertEqual(sorted(len(one["switch_scans_chosen"]) for one in summaries), [0, 0, 0, 2])
        last, = (one for one in summaries if one["delta_v_at_real_zero_field_v"] == own.kept["delta_v"] and one["runs"] == own.kept["runs"])
        self.assertEqual(app.rte_asw_kept_from("Auto-Switch-IP-FF", IP, last, self.folder(h))["zero_field_g"], own.kept["zero_field_g"], "Load PHE/SSE takes it")
        self.again(h)       # Repeat switch: with the new ΔV
        self.assertEqual((h.said, len(h.fake.trains)), ([], trains + 17))
        self.assertAlmostEqual(own.data["ratios"][2]["percent"], 100.0 / 3.0, delta=2.0)

    def test_repeat_sse_that_shows_nothing_or_is_stopped_changes_nothing(self):
        flat = [False]
        h = self.make_switch(model=lambda step, values: dict(values, sr830_8_y_v=3e-7) if flat[0] and step in (2, 3) else values)
        self.press(h)
        own, trains = h.panel._rte_asw(), len(h.fake.trains)
        kept, copy = own.kept, json.dumps(own.kept)
        flat[0] = True
        self.repeat_sse(h, 2, 3)
        self.assertIn("the results kept before are not changed", h.said[0][1])
        self.assertIs(own.kept, kept)
        flat[0] = False
        h.move_hooks[-179.0] = h.panel._rte_auto_button_pressed
        self.repeat_sse(h, 2, 3)
        self.assertIn("ended", own.now.get())
        self.assertIs(own.kept, kept)
        self.assertEqual((json.dumps(kept), len(h.fake.trains)), (copy, trains))
        self.assertEqual((h.fake.output, h.gauss.field_g()), (False, 0.0))

    def test_repeat_sse_after_a_start_that_ended_in_the_sweeps(self):
        flat = [True]
        h = self.make_switch(model=lambda step, values: dict(values, sr830_8_y_v=3e-7) if flat[0] and step == 2 else values)
        self.press(h)
        own = h.panel._rte_asw()
        self.assertEqual(len(h.said), 1)
        self.assertRegex(own.kept_text.get(), r"^Kept: PHE angles -89° and -179°, no ΔV yet \(AutoSwitchIP-FF_")
        h.panel._rte_auto_buttons(False)
        self.assertEqual((own.sse_button.options["state"], own.repeat_button.options["state"]), ("normal", "disabled"))
        h.panel._rte_asw_start(repeat="switch")
        self.assertIn("no PHE and SSE results are kept", h.showerror.call_args.args[1])
        self.assertEqual(h.fake.trains, [])
        flat[0] = False
        self.repeat_sse(h, 2)
        self.assertEqual(own.kept["angles"]["parallel_deg"], -89.0)
        self.assertAlmostEqual(own.kept["delta_v"], DV, delta=0.02 * DV)
        self.assertEqual(h.fake.trains, [])

    def test_a_sweep_stopped_half_way_is_not_kept(self):
        read = []
        h = self.make_switch(model=lambda step, values: (read.append(step), h.panel.ppms_field_scan_stop_event.set() if read.count(3) == 31 else None, values)[2])
        self.press(h)
        own = h.panel._rte_asw()
        self.assertTrue(30 <= len(own.data["second"]) < 81)
        self.assertEqual((len(own.kept["first"]), own.kept["second"]), (81, []))
        asked = len(h.asked)
        self.repeat_sse(h, 2)
        self.assertIn("tick SSE-3 too: it is not measured yet", h.showerror.call_args.args[1])
        self.assertEqual(len(h.asked), asked)

    def test_repeat_sse_refuses_what_does_not_fit(self):
        h = self.make_switch()
        self.repeat_sse(h, 2, 3)
        self.assertIn("no PHE is kept", h.showerror.call_args.args[1])
        self.press(h)
        asked, boxes = len(h.asked), h.panel._rte_asw().boxes
        self.repeat_sse(h)
        self.assertIn("tick SSE-2 or SSE-3, or both", h.showerror.call_args.args[1])
        boxes["i_2w"].set("2")
        self.repeat_sse(h, 3)
        self.assertIn("the kept SSE-2 was measured with 1.5 mA RMS", h.showerror.call_args.args[1])
        self.assertEqual(len(h.asked), asked)
        kept = h.panel._rte_asw().kept
        hertz, kept["frequency_hz"] = kept["frequency_hz"], None
        self.repeat_sse(h, 3)
        self.assertIn("tick SSE-2 too: the frequency", h.showerror.call_args.args[1])
        kept["frequency_hz"] = hertz
        self.assertEqual(len(h.asked), asked)
        boxes["i_phe"].set("0.7")
        own = self.repeat_sse(h, 2, 3)      # both anew: any current
        self.assertEqual((h.said, own.kept["i_2w"], own.kept["i_phe"]), ([], 2.0, 0.5))

    def test_the_delay_after_the_pulse(self):
        """User, 2026-12-24: "also add a delay time with default 10s, which is delay after pulse applied. After the delay time then to
        read the SSE voltage."  """
        for flow in (IP, OOP):
            self.assertEqual(flow["defaults"]["delay_s"], "10")
        h = self.make_switch()
        panel, waits = h.panel, []
        panel._rte_asw().boxes["delay_s"].set("0.05")
        real = panel._rte_settle_and_read_field
        panel._rte_settle_and_read_field = lambda seconds: (waits.append((panel.rte_auto["step"], seconds)), real(seconds))[1]
        self.press(h)
        self.assertEqual(h.said, [])
        self.assertEqual({seconds for step, seconds in waits if step > 3}, {0.05}, "the whole wait")
        self.assertEqual(sum(step > 3 for step, _seconds in waits), 9 + 13)
        self.assertTrue(all(seconds < 0.05 for step, seconds in waits if step < 4), "the PHE and SSE scans keep their own")
        self.assertIn("read 0.05 s after each (at least 5 lock-in time constants) with 1.5 mA RMS", h.asked[0][3])
        self.assertAlmostEqual(panel._rte_switch_read_wait(10.0, 1.0), 15.0, msg="the other tabs' Settle s: after 5 time constants, as before")
        panel.rte_auto = dict(kind="switch")
        self.assertEqual([panel._rte_switch_read_wait(10.0, value) for value in (1.0, 3.0)], [10.0, 15.0], "never under 5 time constants")
        panel.rte_auto = None
        panel._rte_asw().boxes["delay_s"].set("-1")
        self.press(h)
        self.assertIn("Delay (s) must be a number above 0", h.showerror.call_args.args[1])
        panel._rte_asw().boxes["delay_s"].set("100000")
        self.press(h)
        self.assertIn("Delay (s) must be at most 3600 s", h.showerror.call_args.args[1])
        self.assertEqual(len(h.asked), 1, "refused before anything moves")

    def test_the_first_run_with_the_loop_only(self):
        h = self.make_switch()
        h.panel._rte_asw().switch_vars[4].set(False)
        self.press(h)
        self.assertEqual(h.said, [])
        self.assertEqual([events[0]["auto_switch_ip_ff"]["step"] for _f, events, _r in self.runs(h)], [1, 2, 3, 5])
        self.assertIn("runs 4 scans", h.asked[-1][3])
        self.assertIn("Switch-5 sends 6221 PULSES up to ±6 mA", h.asked[-1][3])
        self.assertEqual({row["stage_angle_deg"] for row in self.runs(h)[-1][2]}, {"-89.0"}, "turned to H ∥ I for the loop itself")
        self.assertIsNotNone(h.panel._rte_asw().data["loop_opening"])

    def test_repeat_switch_refuses_what_the_kept_results_do_not_fit(self):
        h = self.make_switch()
        h.panel._rte_asw_start(repeat='switch')
        self.assertIn("no PHE and SSE results are kept", h.showerror.call_args.args[1])
        self.press(h)
        asked = len(h.asked)
        h.panel._rte_asw().boxes["i_2w"].set("2")
        h.panel._rte_asw_start(repeat='switch')
        self.assertIn("ΔV was measured with 1.5 mA RMS", h.showerror.call_args.args[1])
        self.assertEqual(len(h.asked), asked)
        h.panel._rte_asw().boxes["i_2w"].set("1.5")
        h.panel.ppms_transport_frequency_var.set("133")
        h.panel._rte_asw_start(repeat='switch')
        self.assertIn("ΔV was measured at 317.3 Hz", h.showerror.call_args.args[1])
        self.assertEqual(len(h.asked), asked)
        h.panel.ppms_transport_frequency_var.set("317.3")
        h.stage.move_to_deg = Mock(side_effect=RuntimeError("no motor"))
        trains = len(h.fake.trains)
        self.press(h)
        self.assertIsNone(h.panel._rte_asw().kept, "a new Start scan drops the old results")
        self.assertEqual(len(h.fake.trains), trains)

    def test_another_stage_zero_or_other_pads_drop_the_kept_results(self):
        """Review, 2026-12-23: the pulses would go to another angle or cross."""
        h = self.make_switch()
        self.press(h)
        kept = h.panel._rte_asw().kept
        h.stage.set_zero = Mock()
        h.panel._rte_stage_set_zero()
        self.pump(h)
        self.assertIsNone(h.panel._rte_asw().kept)
        self.assertTrue(any("the stage zero is set anew" in line for line in h.logged))
        h.panel._rte_asw_keep(h.panel._rte_asw(), kept)
        h.panel.rte_controllers["matrix"] = types.SimpleNamespace(connected=True, label="3706A", apply=Mock(), pads=lambda: ({name: [] for name, _row in app.K3706_LINES}, []))
        h.panel._rte_matrix_apply()
        self.pump(h)
        self.assertIsNone(h.panel._rte_asw().kept)
        self.assertTrue(any("the 3706A pads are changed" in line for line in h.logged))

    def test_a_damaged_summary_is_refused(self):
        h = self.make_switch()
        self.press(h)
        path, = self.folder(h).glob("*.json")
        good = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(app.rte_asw_kept_from("Auto-Switch-IP-FF", IP, good, path.parent)["frequency_hz"], 317.3)
        for change in (dict(angles=[1]), dict(sweeps=["parallel"]), dict(sweeps=dict(good["sweeps"], parallel={})), dict(sweeps=dict(good["sweeps"], parallel_scan=3)), dict(real_zero_field_g=400.0), dict(real_zero_field_g=True),
                       dict(delta_v_at_real_zero_field_v=0.0), dict(angles=dict(good["angles"], parallel_deg=300.0)), dict(settings={}), dict(settings=dict(good["settings"], i_2w="nan")), dict(phe_points=5), dict(phe_points=[1, 2]), dict(runs=5)):
            with self.subTest(change=change):
                bad = path.with_name("bad.json")
                bad.write_text(json.dumps(dict(good, **change)), encoding="utf-8")
                kept = h.panel._rte_asw().kept
                h.showerror.reset_mock()
                with patch.object(app.filedialog, "askopenfilename", Mock(return_value=str(bad))):
                    h.panel._rte_asw_load()
                self.assertIn("bad.json cannot be used", h.showerror.call_args.args[1])
                self.assertIs(h.panel._rte_asw().kept, kept)

    def test_load_takes_the_results_back_from_a_summary(self):
        h = self.make_switch()
        self.press(h)
        panel, kept = h.panel, dict(h.panel._rte_asw().kept)
        path, = self.folder(h).glob("*.json")
        for text, said in (("[]", "not a summary"), ('{"program": "Transport_RT_Switch_box, Auto-Switch-IP-FF", "angles": {"first_deg": -89}}', "were not finished"), ("{", "bad.json")):
            bad = Path(h.folder.name) / "bad.json"
            bad.write_text(text, encoding="utf-8")
            with patch.object(app.filedialog, "askopenfilename", Mock(return_value=str(bad))):
                panel._rte_asw_load()
            self.assertIn(said, h.showerror.call_args.args[1])
            bad.unlink()
        self.assertEqual(panel._rte_asw().kept, kept, "a file that cannot be used changes nothing")
        panel._rte_asw_keep(panel._rte_asw(), None)
        panel._rte_asw().data = {}
        with patch.object(app.filedialog, "askopenfilename", Mock(return_value=str(path))):
            panel._rte_asw_load()
        for key in ("zero_field_g", "delta_v", "i_phe", "i_2w", "folder", "name", "runs", "phe", "first", "second"):
            self.assertEqual(panel._rte_asw().kept[key], kept[key], key)
        self.assertEqual(panel._rte_asw().kept["angles"]["parallel_deg"], -89.0)
        self.assertEqual(len(panel._rte_asw().data["phe"]), 25)
        trains = len(h.fake.trains)
        self.again(h)
        self.assertEqual((h.said, len(h.fake.trains) - trains), ([], 17))
        self.assertEqual(len(list(self.folder(h).glob("*.json"))), 2)

    def test_the_question_says_what_will_be_done(self):
        h = self.make_switch()
        h.askyesno.return_value = False
        self.press(h)
        title, question, expected, warning = h.asked[0]
        self.assertEqual(title, "Auto-Switch-IP-FF")
        self.assertRegex(expected, r"^at least \d")
        for text in ("runs 5 scans", "PHE: 1ω at 300 G, 0.5 mA RMS", "for each pulse amplitude 2, 4, 6 mA", "±600 G", "from +6 mA to -6 mA and back in 2 mA steps", "30 µs", "SAMPLE HOLDER with its wires attached", "no pulse is sent then", "compliance 100 V", "each field within ±2 G", "The two sweeps show which angle is H ∥ I"):
            self.assertIn(text, question)
        for text in ("no further question", "PULSES up to ±6 mA, 30 µs, compliance 100 V", "at the H ∥ I angle and the real zero field (±2 G)", "SAMPLE HOLDER with its wires attached between +5° and -360°"):
            self.assertIn(text, warning)
        self.assertEqual(list(Path(h.folder.name).iterdir()), [], "No: nothing is made")
        self.assertIsNone(h.panel.__dict__.get("rte_auto"))

    def test_the_pulses_are_at_h_parallel_i_whichever_sweep_it_was(self):
        """User, 2026-12-23: "when do switch test, the stage angle should be at H || I pls."  With V+ and V- the other way round
        the PHE's first angle is H ⊥ I."""
        h = self.make_switch(exchanged=True)
        self.press(h)
        self.assertEqual(h.said, [])
        runs = self.runs(h)
        self.assertEqual([{row["stage_angle_deg"] for row in run[2]} for run in runs[1:]], [{"1.0"}, {"-89.0"}, {"-89.0"}, {"-89.0"}])
        summary, = self.folder(h).glob("*.json")
        summary = json.loads(summary.read_text(encoding="utf-8"))
        self.assertEqual((summary["sweeps"]["parallel_scan"], summary["angles"]["parallel_deg"], summary["angles"]["perpendicular_deg"]), (2, -89.0, 1.0))
        self.assertTrue(any("H ∥ I is stage -89° (SSE angle 2: the odd loop)" in line for line in h.logged))

    def ended(self, h, scans, text, pulses=0, dialog=False):
        self.assertIsNone(h.panel.__dict__.get("rte_auto"))
        self.assertEqual(len(self.runs(h)), scans)
        self.assertEqual(len(h.fake.trains), pulses)
        self.assertIn(text, h.panel._rte_asw().now.get())
        self.assertEqual(bool(h.said), dialog, h.said)
        self.assertFalse(h.fake.output)
        self.assertEqual(h.gauss.field_g(), 0.0)
        self.assertFalse(h.panel.rte_measurement_busy())
        self.assertEqual(h.panel.ppms_simple_mode.get(), "Angle+Field")

    def test_a_phe_without_an_angle_ends_it(self):
        noise = iter([1e-4 * (-1) ** (n // 2) for n in range(10000)])
        h = self.make_switch(model=lambda step, values: dict(values, sr830_8_x_v=next(noise)) if step == 1 else values)
        self.press(h)
        self.ended(h, 1, "no clear sin 2α", dialog=True)

    def test_a_sweep_without_a_loop_ends_it_before_any_pulse(self):
        h = self.make_switch(model=lambda step, values: dict(values, sr830_8_y_v=3e-7) if step in (2, 3) else values)
        self.press(h)
        self.ended(h, 3, "ended after scan 3 of 5", dialog=True)

    def test_two_alike_sweeps_end_it_before_any_pulse(self):
        h = self.make_switch(model=lambda step, values: dict(values, sr830_8_y_v=branch_value(h.gauss.field_g(), h.down)) if step in (2, 3) else values)
        self.press(h)
        self.ended(h, 3, "do not show which angle is H ∥ I", dialog=True)
        summary, = self.folder(h).glob("*.json")
        summary = json.loads(summary.read_text(encoding="utf-8"))
        self.assertEqual((summary["scans_done"], summary["angles"]["first_deg"], summary["real_zero_field_g"], summary["switch_reads"]), (3, -89.0, None, []))

    def test_stop_ends_it_where_it_is(self):
        """Stop in a scan, in the stage's move between two scans, and Stop stage there."""
        for name, target, scans, text in (("scan", -45.0, 1, "in scan 1 of 5"), ("move", -89.0, 1, "before scan 2 of 5"), ("stage", -179.0, 2, "before scan 3 of 5")):
            with self.subTest(stop=name):
                h = self.make_switch()
                h.move_hooks[target] = h.panel.rte_stage_stop_event.set if name == "stage" else h.panel._rte_auto_button_pressed
                self.press(h)
                self.ended(h, scans, text)

    def test_a_stop_pressed_while_a_scan_ends_starts_no_other(self):
        h = self.make_switch()
        real = h.kepco.force_output_off

        def off():
            h.panel.ppms_field_scan_stop_event.set()
            return real()
        h.kepco.force_output_off = off
        self.press(h)
        self.ended(h, 1, "in scan 1 of 5")

    def test_a_stage_that_does_not_arrive_ends_it(self):
        h = self.make_switch()
        real = h.stage.move_to_deg
        h.stage.move_to_deg = lambda target, stop, on_progress=None: real(target if target != -89.0 else -80.0, stop, on_progress)
        self.press(h)
        self.ended(h, 1, "did not reach -89°")

    def test_an_output_not_confirmed_at_zero_ends_it(self):
        h = self.make_switch()
        h.panel._rte_zero_outputs_after_scan = lambda **_: setattr(h.panel, "rte_scan_outputs", {"6221": "zeroed", "kepco": "zero FAILED: boom"})
        self.press(h)
        self.assertIsNone(h.panel.__dict__.get("rte_auto"))
        self.assertEqual((len(self.runs(h)), len(h.fake.trains)), (1, 0))
        self.assertIn("not confirmed at zero", h.panel._rte_asw().now.get())

    def test_wrong_boxes_are_refused_before_the_question(self):
        h = self.make_switch()
        for key, value, text in (("i_phe", "0", "above 0"), ("i_2w", "90", "6221 limit"), ("i_2w", "x", "must be a number"), ("pulses", "2, -4", "above 0 mA"), ("pulses", "", "type the"), ("pulses", "2, 200", "software limit"),
                                 ("pulses", ",".join(["1"] * 21), "at most 20"), ("loop_max", "200", "software limit"), ("loop_step", "7", "not be larger"), ("pulse_us", "0.1", "pulse width"), ("preset_g", "", "above 0"), ("preset_g", "8000", "within 7300 G")):
            with self.subTest(box=key, value=value):
                variable = h.panel._rte_asw().boxes[key]
                kept = variable.get()
                variable.set(value)
                h.showerror.reset_mock()
                h.panel._rte_start_pressed()
                self.assertEqual(h.showerror.call_count, 1)
                self.assertIn(text, h.showerror.call_args.args[1])
                self.assertIsNone(h.panel.__dict__.get("rte_auto"))
                variable.set(kept)
        self.assertEqual(h.asked, [])

    def test_max_pulse_fills_the_pulses_and_the_loop_and_is_a_limit(self):
        """User, 2026-12-23: "add a max pulse input in auto-switch-IP-FF"."""
        h = self.make_switch()
        boxes = h.panel._rte_asw().boxes
        self.assertEqual([boxes[key].get() for key in ("max_ma", "pulses", "loop_max", "loop_step")], ["6", "2, 4, 6", "6", "2"])
        for largest, step, pulses, loop in (("10", "2", "2, 4, 6, 8, 10", "10"), ("7", "2", "2, 4, 6, 7", "7"), ("1", "2", "1", "1"), ("0.3", "0.1", "0.1, 0.2, 0.3", "0.3")):
            boxes["loop_step"].set(step)
            boxes["max_ma"].set(largest)
            h.panel._rte_asw_max_typed(h.panel._rte_asw())
            self.assertEqual((boxes["pulses"].get(), boxes["loop_max"].get()), (pulses, loop))
        for half_typed in ("", "-", "0", "x", "nan", "inf"):
            boxes["max_ma"].set(half_typed)
            h.panel._rte_asw_max_typed(h.panel._rte_asw())
            self.assertEqual((boxes["pulses"].get(), boxes["loop_max"].get()), ("0.1, 0.2, 0.3", "0.3"))
        for changed, name in (({"pulses": "2, 8"}, "Pulses ± goes to 8 mA"), ({"loop_max": "8"}, "Loop ± goes to 8 mA")):
            for key, value in dict(dict(max_ma="6", pulses="2, 4, 6", loop_max="6", loop_step="2"), **changed).items():
                boxes[key].set(value)
            h.showerror.reset_mock()
            h.panel._rte_start_pressed()
            self.assertIn(name + ", above Max pulse (6 mA)", h.showerror.call_args.args[1])
        self.assertEqual((h.asked, h.fake.trains), ([], []))

    def test_another_lock_in_with_two_harmonics_is_refused(self):
        """Review, 2026-12-23: each harmonic is a pass over the whole scan, its pulses included."""
        h = self.make_switch()
        selected = h.panel._ppms_selected_lockins
        h.panel._ppms_selected_lockins = lambda: (dict.fromkeys((*selected()[0], "830_b")), *selected()[1:])
        h.panel.ppms_transport_harmonic_b_var.set("1+2")
        h.panel._rte_start_pressed()
        self.assertIn("one harmonic for the other SR830", h.showerror.call_args.args[1])
        self.assertEqual(h.asked, [])

    def test_a_pulse_at_compliance_is_said(self):
        h = self.make_switch()
        h.fake.compliance_after_train = True
        self.press(h)
        summary, = self.folder(h).glob("*.json")
        self.assertEqual(json.loads(summary.read_text(encoding="utf-8"))["pulses_in_compliance_ma"], [2, -2, 4, -4, 6, -6, 6, 4, 2, -2, -4, -6, -4, -2, 2, 4, 6])

    def test_the_page_is_busy_between_two_scans(self):
        h = self.make_switch()
        h.panel.rte_auto = dict(kind="switch", count=5, step=1)
        h.panel._update_ppms_control_ui()
        self.assertEqual({widget.options["state"] for widget, _state in h.panel.rte_edit_widgets}, {"disabled"})
        h.panel.rte_auto = None
        h.panel._update_ppms_control_ui()
        self.assertNotEqual({widget.options["state"] for widget, _state in h.panel.rte_edit_widgets}, {"disabled"})

    def test_an_error_while_drawing_the_results_still_ends_it(self):
        h = self.make_switch()
        real = app.rte_asw_draw

        def draw(canvas, flow, number, data, grid):
            if data.get("angles"):
                raise RuntimeError("boom")
            real(canvas, flow, number, data, grid)
        with patch.object(app, "rte_asw_draw", draw), self.assertRaisesRegex(RuntimeError, "boom"):
            self.press(h)
        self.assertIsNone(h.panel.__dict__.get("rte_auto"))
        self.assertEqual(len(h.fake.trains), 0)

    def test_stop_stage_stops_a_sweep_that_does_not_turn_the_stage(self):
        h = self.make_switch(model=lambda step, values: (h.panel._rte_stage_stop() if step == 2 and h.gauss.field_g() > 0 and not h.panel.rte_stage_stop_event.is_set() else None) or values)
        self.press(h)
        self.ended(h, 2, "in scan 2 of 5")
        self.assertLess(len(self.runs(h)[1][2]), 30, "in the first half of the 81 points")

    def test_an_instrument_not_connected_is_said(self):
        for name in ("kepco", "gauss", "newmark"):
            with self.subTest(instrument=name):
                h = self.make_switch()
                with patch.object(type(h.panel.rte_controllers[name]), "connected", False):
                    h.panel.rte_controllers[name].__dict__.pop("connected", None)
                    h.panel._rte_start_pressed()
                self.assertEqual(h.showerror.call_count, 1)
                self.assertIn("connect the", h.showerror.call_args.args[1])
                self.assertEqual(h.asked, [])

    def test_the_table_of_states_is_not_changed_and_is_used_by_the_other_tabs(self):
        h = self.make_switch()
        panel = h.panel
        table = [[variable.get() for variable in row] for row in panel.rte_state_vars]
        self.assertIsNone(panel._rte_asw_states())
        self.press(h)
        self.assertEqual([[variable.get() for variable in row] for row in panel.rte_state_vars], table)
        self.assertIsNone(panel._rte_asw_states())

    def test_the_tab_has_its_own_controls_and_plots(self):
        h = self.make_switch()
        panel = h.panel
        shown = lambda widget: not widget.grid_removed
        workflows = {"Auto-SHHV-1I": (panel.rte_auto_panel, panel.rte_auto_plot_frame), **{tab: (own.panel, own.plot_frame) for tab, own in panel.rte_asw_tabs.items()}}
        self.assertEqual(len(workflows), 4)
        for name in ("Auto-Switch-IP-FF", "Auto-Switch-OOP-FF", "Auto-SHHV-1I", "SSE", "Auto-Switch-OOP-FF", "Auto-Switch-IP-FF"):
            self.assertTrue(panel.rte_set_measurement(name))
            self.pump(h)
            self.assertEqual({tab: [shown(widget) for widget in widgets] for tab, widgets in workflows.items()}, {tab: [tab == name] * 2 for tab in workflows}, name)
            self.assertEqual(shown(panel.rte_controls), name not in workflows)


OOP = app.RTE_ASW_FLOWS["Auto-Switch-OOP-FF"]
ASSISTED = app.RTE_ASW_FLOWS["Auto-Switch-OOP"]
AHE_DV, WIDE = -200e-6, 280.0       # B24B's size (2026-11-28): V_ω down minus up, half the loop's width in G


def ahe_value(field, down, tail=0.0):
    return -50e-6 + AHE_DV / 2.0 * math.tanh((field - CENTRE + (WIDE if down else -WIDE)) / 15.0) + tail * field


def ahe_loop(tail=0.0, drift=0.0, value=ahe_value, reach=600):
    up = list(range(-reach, reach + 1, 20))
    points = [(x, value(x, False, tail)) for x in up] + [(x, value(x, True, tail)) for x in up[-2::-1]]
    return [(x, y + drift * n / len(points)) for n, (x, y) in enumerate(points)]


class TheAHELoop(unittest.TestCase):
    def test_the_real_zero_field_and_delta_v(self):
        for tail in (0.0, -5e-9):
            found = app.rte_asw_ahe(ahe_loop(tail))
            self.assertAlmostEqual(found["zero_field_g"], CENTRE, delta=1.0)
            self.assertAlmostEqual(found["delta_v"], AHE_DV, delta=0.01 * abs(AHE_DV))

    def test_one_bad_reading_does_not_move_the_zero_field(self):
        """Review, 2026-12-23: by up to 200 G, and the pulses would have followed there."""
        good, worst, refused = ahe_loop(), 0.0, 0
        for index in range(len(good)):
            for size in (abs(AHE_DV), -abs(AHE_DV), 0.5 * AHE_DV, 1e-2):
                points = list(good)
                points[index] = (points[index][0], points[index][1] + size)
                try:
                    worst = max(worst, abs(app.rte_asw_ahe(points)["zero_field_g"] - CENTRE))
                except ValueError:
                    refused += 1
        self.assertLess(worst, 12.0)
        self.assertLess(refused, 0.05 * 4 * len(good))

    def test_a_sweep_that_is_no_whole_loop_is_refused(self):
        line = lambda field, down, tail: 1e-8 * field
        clipped = [(max(-400.0, min(400.0, x)), y) for x, y in ahe_loop()]
        with self.assertRaisesRegex(ValueError, "several currents in a row"):
            app.rte_asw_ahe(clipped)
        noise = random.Random(5)
        passed = 0
        for _trial in range(300):
            try:
                app.rte_asw_ahe([(x, 1.7e-9 * x + noise.gauss(0.0, 3e-7)) for x, _y in ahe_loop()])
                passed += 1
            except ValueError:
                pass
        self.assertLessEqual(passed, 1, "noise on a closed line, 0.3 µV as in B24B's runs (was 8 %)")
        for name, points, said in (("no loop", ahe_loop(value=line), "not an open loop"), ("a line that drifts", ahe_loop(value=line, drift=2e-6), "ends|not an open loop"), ("a loop wider than the sweep", ahe_loop(reach=300), "."),
                                   ("a drift like the loop", ahe_loop(drift=60e-6), "not closed at its ends"), ("a dip, not a loop", ahe_loop(value=lambda f, d, t: branch_value(f, d, False)), "."), ("a few points", ahe_loop()[:10], "only 10 points")):
            with self.subTest(name), self.assertRaisesRegex(ValueError, said):
                app.rte_asw_ahe(points)


def turn(normal, size=593e-6, offset=277e-6, h_k=7300.0, coercive=100.0, step=5.0, noise=0.0, rng=random, field=1000.0, planar=5e-6):
    """V_ω of a model film over a whole turn at 1000 G (#93-OOP-PHE's sizes): M turns over when the field is ``coercive`` G against it."""
    up, points = None, []
    for n in range(int(360 / step) + 1):
        stage = -step * n
        along = field * math.cos(math.radians(stage - normal))
        up = along >= 0.0 if up is None else along > -coercive if up else along > coercive
        tilt = app.rte_asw_tilt(math.radians((stage - normal - (0 if up else 180) + 180.0) % 360.0 - 180.0), field / h_k)
        points.append((stage, offset + (1 if up else -1) * size * math.cos(tilt) + planar * math.sin(tilt) * math.cos(tilt) + 5e-7 * n * step / 360 + rng.gauss(0.0, noise)))
    return points


class TheFilmsNormal(unittest.TestCase):
    """User, 2026-12-28: "add the scan and find full OOP, IP direction step to auto-switch-OOP-FF"."""

    def test_a_film_like_the_users(self):
        """The run they made by hand (2026-12-28) has these sizes; there this gives +3.4° ± 0.3°, the RT analysis 3.8°."""
        found = app.rte_asw_normal(turn(3.76, noise=1.4e-7, rng=random.Random(2)), 1000.0)
        self.assertAlmostEqual(found["normal_deg"], 3.76, delta=2.0)
        self.assertLess(found["error_deg"], 1.5)
        self.assertAlmostEqual(found["anisotropy_field_g"], 7300.0, delta=1500.0)
        angles = app.rte_asw_normal_angles(dict(found, normal_deg=3.76), -360.0)
        self.assertEqual((angles["stage_deg"], angles["in_plane_deg"], angles["out_of_plane_deg"]), (-356.2, [-86.2, -266.2], [-176.2, -356.2]))

    def test_the_tilt_is_the_energys_minimum(self):
        for ratio in (0.02, 0.14, 0.7):
            for away in (-80.0, -30.0, 0.0, 10.0, 60.0, 85.0):
                found, energy = app.rte_asw_tilt(math.radians(away), ratio), lambda x: -ratio * math.cos(math.radians(away) - x) + 0.5 * math.sin(x) ** 2
                self.assertLessEqual(energy(found), min(energy(found - 1e-3), energy(found + 1e-3)), (ratio, away))

    def test_films_mounted_at_any_angle(self):
        """The jumps come late by asin(H_c / H); the normal found does not."""
        rng = random.Random(3)
        for normal, options in ((-170.0, {}), (-95.0, {}), (-88.0, {}), (-30.0, dict(coercive=500.0)), (12.0, dict(coercive=0.0)), (60.0, dict(h_k=2500.0)), (88.0, {}), (130.0, dict(step=10.0)), (179.0, dict(planar=0.0))):
            with self.subTest(normal=normal, **options):
                found = app.rte_asw_normal(turn(normal, noise=1e-7, rng=rng, **options), 1000.0)
                self.assertAlmostEqual((found["normal_deg"] - normal + 180.0) % 360.0 - 180.0, 0.0, delta=max(1.5, 3.0 * found["error_deg"]))
                self.assertLess(found["error_deg"], 2.0)
        found = app.rte_asw_normal(turn(20.0, size=-593e-6, noise=1e-7, rng=rng), 1000.0)
        self.assertAlmostEqual((found["normal_deg"] - 20.0 + 90.0) % 180.0 - 90.0, 0.0, delta=1.5)

    def test_many_pulses_shares_are_written_without_their_unit(self):
        """Eight of them overlapped above the plot (2026-12-28)."""
        for count, wanted in ((2, "±2 mA: 10 %"), (8, "±2: 10 %")):
            canvas = ThePlots.canvas(width=790)
            app.rte_asw_draw_plot(canvas, [dict(points=[(n, n * 1e-6) for n in range(1, 3 * count + 1)], color="#000000", marker="o")], "Read number", "X", Mock(), x_range=(0.5, 3 * count + 0.5), whole_numbers=True, notes=[(3 * n + 2, f"±{2 * n + 2} mA: 10 %") for n in range(count)])
            self.assertIn(wanted, ThePlots.texts(canvas))

    def test_a_drift_a_planar_hall_part_and_a_bad_reading_do_not_move_it(self):
        for name, change in (("curved drift", lambda n, s, v: v + 5e-6 * (n / 36.0 - 1.0) ** 2), ("planar Hall", lambda n, s, v: v + 1e-4 * (math.sin(math.radians(s - 25.0)) / 7.3) ** 2),
                             *((f"bad reading {k}, {size:g} V", lambda n, s, v, k=k, size=size: v + size * (n == k)) for k in (10, 40, 65) for size in (2e-5, -5e-4, 5e-3))):
            with self.subTest(name):
                points = [(s, change(n, s, v)) for n, (s, v) in enumerate(turn(25.0, noise=1e-7, rng=random.Random(6)))]
                self.assertAlmostEqual(app.rte_asw_normal(points, 1000.0)["normal_deg"], 25.0, delta=2.5)

    def test_a_scan_that_does_not_show_it_is_refused(self):
        rng = random.Random(4)
        curve = lambda f: [(-5.0 * n, f(-5.0 * n) + rng.gauss(0.0, 1e-7)) for n in range(73)]
        for name, points in (("in-plane film", curve(lambda s: 1e-4 * math.cos(math.radians(s - 20)))), ("PHE", curve(lambda s: 1e-4 * math.sin(2 * math.radians(s)))), ("noise", curve(lambda s: 0.0)), ("a line", curve(lambda s: 1e-7 * s)),
                             ("one step", curve(lambda s: 1e-5 * (s < -60))), ("all the same", [(-5.0 * n, 1e-5) for n in range(73)]), ("too small", turn(4.0, size=1e-6, planar=0.0, noise=1e-7, rng=rng)), ("half a turn", turn(4.0)[:37]), ("nothing", [])):
            with self.subTest(name), self.assertRaisesRegex(ValueError, "angle scan"):
                app.rte_asw_normal(points, 1000.0)

    def test_the_angle_taken_is_on_the_typed_side_and_within_the_cable(self):
        """The other side of the film would turn the AHE's sign."""
        for normal, typed, wanted in ((3.76, -360.0, -356.2), (3.76, 0.0, 3.8), (3.76, -180.0, -176.2), (-4.0, -360.0, -4.0), (-4.0, 0.0, -4.0), (176.0, -360.0, -4.0), (-90.0, -90.0, -90.0), (3.76, 360.0, 3.8)):
            self.assertEqual(app.rte_asw_normal_angles(dict(normal_deg=normal), typed)["stage_deg"], wanted, (normal, typed))
        for normal in range(-180, 181, 3):
            for typed in range(-360, 361, 15):
                angles = app.rte_asw_normal_angles(dict(normal_deg=normal + 0.04), typed)
                self.assertLessEqual(abs(angles["stage_deg"]), 360.0)
                self.assertLessEqual(abs((angles["stage_deg"] - typed + 180.0) % 360.0 - 180.0), 90.1)
                for angle in angles["in_plane_deg"]:
                    self.assertAlmostEqual((angle - angles["stage_deg"]) % 180.0, 90.0, delta=0.11)


class TheOOPWorkflow(ete.EndToEnd):
    """User, 2026-12-23: "also add a similar module named Auto-switch-OOP-FF, it use AHE to read out."  """
    press, again = TheWorkflow.press, TheWorkflow.again
    TAB = "Auto-Switch-OOP-FF"

    def make_switch(self, model=None, find=False):
        h = switch_page.SwitchScan.make_switch(self)
        panel = h.panel
        for patcher in (patch.object(app, "RTE_FIELD_SETTLE_POLL_S", 1e-4), patch.dict(app.RTE_ASW_FLOWS[self.TAB], angle_field_g="300", ranges=dict(normal=("0", "-360", "10"), ahe=("-6", "6", "0.4")), scans=tuple(dict(scan, settle_s="0") for scan in OOP["scans"]))):
            patcher.start()
            self.addCleanup(patcher.stop)
        self.assertTrue(panel.rte_set_measurement(self.TAB))
        for key, value in dict(stage="-90", max_ma="6", pulses="2, 4, 6", pulse_us="1000", loop_max="6", loop_step="2", delay_s="0.001").items():
            panel._rte_asw().boxes[key].set(value)
        h.pulses, h.last, h.down, h.state, h.presets, h.assist = 0, None, False, 1.0, [], 1.0
        h.film = dict(turn(-86.0 if find else -90.0, step=10.0, field=300.0, h_k=2000.0))

        def sample(_lockins):
            role, field = app.rte_asw_role(panel.rte_auto), h.gauss.field_g()
            if role == "normal":
                x = h.film[h.stage.last_state["angle_deg"]]
            elif role == "ahe":
                if h.last is None or abs(field - h.last) > 1e-6:
                    h.down = h.last is not None and field < h.last
                h.last = field
                x = ahe_value(field, h.down)
            else:
                if len(h.fake.trains) > h.pulses:
                    h.pulses, h.state = len(h.fake.trains), h.assist * 2e3 * h.fake.trains[-1]["SOUR:WAVE:OFFS"] / 6.0
                elif role == "states":
                    h.state = 1.0 if h.presets[-1] > 0 else -1.0
                x = -50e-6 + AHE_DV / 2.0 * h.state
            values = {"sr830_8_x_v": x, "sr830_8_y_v": 1e-3, "sr830_8_r_v": abs(x), "sr830_8_theta_deg": 5.0, "sr830_8_reference_valid": True}
            return model(role, values) if model else values
        real_field = h.gauss.read_field

        def read_field():
            value = real_field()
            if abs(value["field"]) > 500.0:
                h.presets.append(value["field"])
            if self.TAB == "Auto-Switch-OOP" and 80.0 < abs(value["field"] - CENTRE) < 120.0:
                h.assist = math.copysign(1.0, value["field"] - CENTRE)       # the current switches M the other way round in the opposite field
            return value
        h.gauss.read_field = read_field
        panel._acquire_ppms_first_point = lambda frequency, lockins, duration: (sample(lockins), 2)
        panel._average_ppms_transport_sample = lambda frequency, lockins, duration: sample(lockins)
        for mock in (h.askyesno, app.filedialog.askdirectory):
            mock.reset_mock()
        h.said, h.asked, real_ask = [], [], app.ask_scan_start

        def ask(parent, title, question, expected, warning="", **options):
            h.asked.append((title, question, expected, warning))
            return real_ask(parent, title, question, expected, warning, **options)
        patcher = patch.object(app, "ask_scan_start", ask)
        patcher.start()
        self.addCleanup(patcher.stop)
        panel._rte_dialog = lambda title, text, show=None: h.said.append((title, text))
        return h

    @staticmethod
    def runs(h):
        made, = Path(h.folder.name).iterdir()
        flow = h.panel._rte_asw().flow
        assert re.fullmatch(flow["folder"] + r"_\d{8}_\d{6}", made.name), made
        found = []
        for folder in (path for path in made.iterdir() if path.is_dir()):
            with (folder / f"{folder.name}.log").open(encoding="utf-8") as handle:
                events = [json.loads(line) for line in handle]
            with (folder / f"{folder.name}.csv").open(encoding="utf-8-sig", newline="") as handle:
                found.append((folder, events, list(csv.DictReader(handle))))
        return made, sorted(found, key=lambda run: run[1][0][flow["setting"]]["step"])

    def test_start_finds_the_angle_and_runs_the_ahe_and_the_two_pulse_scans(self):
        h = self.make_switch(find=True)
        panel, own = h.panel, h.panel._rte_asw()
        before, mode, other = panel._rte_tab_snapshot(), panel.ppms_simple_mode.get(), panel._rte_asw("Auto-Switch-IP-FF")
        self.press(h)
        h.showerror.assert_not_called()
        self.assertEqual((h.said, len(h.asked), app.filedialog.askdirectory.call_count), ([], 1, 1), h.logged[-6:])
        made, runs = self.runs(h)
        self.assertEqual([re.sub(r"_\d{8}_\d{6}(_\d+)?$", "", folder.name) for folder, _e, _r in runs], ["OOP-PHE", "AHE", "Switch-OOP", "Switch-OOP"])
        self.assertEqual([events[0]["mode"] for _f, events, _r in runs], ["Angle+Field", "Field", "Switch", "Switch-loop"])
        self.assertEqual([events[-1]["outcome"] for _f, events, _r in runs], ["completed"] * 4)
        self.assertEqual({row["stage_angle_deg"] for run in runs[1:] for row in run[2]}, {"-86.0"}, "the angle found, in every scan after it")
        self.assertEqual([float(row["stage_angle_deg"]) for row in runs[0][2]], [-10.0 * n for n in range(37)])
        self.assertEqual({row["outer_target_field_g"] for row in runs[0][2]}, {"300.0"})
        self.assertEqual(own.boxes["stage"].get(), "-86")
        for run in runs[1:]:
            self.assertEqual(run[1][0]["auto_switch_oop_ff"]["angles"]["in_plane_deg"], [4.0 - 180.0, 4.0 - 360.0])
        self.assertEqual({(row["6221_current_rms_ma"], row["sr830_8_harmonic"]) for run in runs for row in run[2]}, {("0.5", "1")})
        column = lambda run, name: [float(row[name]) for row in runs[run][2]]
        zero = runs[2][1][0]["auto_switch_oop_ff"]["zero_field_g"]
        self.assertAlmostEqual(zero, CENTRE, delta=5.0)
        self.assertEqual(len(runs[1][2]), 61)
        self.assertEqual(column(2, "pulse_current_ma"), [0, 2, -2, 0, 4, -4, 0, 6, -6])
        self.assertEqual(column(2, "write_target_field_g"), [600, zero, zero, -600, zero, zero, 600, zero, zero])
        self.assertEqual({round(value * 1e6) for run in (2, 3) for value, pulse in zip(column(run, "pulse_width_s"), column(run, "pulse_current_ma")) if pulse}, {1000})
        for value in column(2, "measured_field_g") + column(3, "measured_field_g"):
            self.assertAlmostEqual(value, zero, delta=2.0)
        self.assertEqual([round(2e3 * train["SOUR:WAVE:OFFS"], 6) for train in h.fake.trains], [2, -2, 4, -4, 6, -6, 6, 4, 2, -2, -4, -6, -4, -2, 2, 4, 6])
        summary, = made.glob("AutoSwitchOOP-FF_summary_*.json")
        summary = json.loads(summary.read_text(encoding="utf-8"))
        self.assertEqual((summary["program"], summary["scans_done"], summary["angles"]["stage_deg"], summary["angles"]["typed_deg"], summary["angles"]["out_of_plane_deg"], len(summary["oop_ip_points"]), len(summary["ahe_points"])), ("Transport_RT_Switch_box, Auto-Switch-OOP-FF", 4, -86.0, -90.0, [-86.0, -266.0], 37, 61))
        self.assertAlmostEqual(summary["delta_v_at_real_zero_field_v"], AHE_DV, delta=0.02 * abs(AHE_DV))
        self.assertEqual([round(entry["percent"]) for entry in summary["switch_ratios"]], [33, 67, 100])
        self.assertAlmostEqual(summary["loop_opening_percent"], 100.0 / 3.0, delta=1.0)
        self.assertEqual((panel._rte_tab_snapshot(), panel.ppms_simple_mode.get()), (before, mode))
        self.assertEqual([variable.get() for variable in own.value_vars], ["done"] * 4)
        self.assertRegex(own.kept_text.get(), r"^Kept: stage -86°, zero -\d+(\.\d)? G, ΔV -\d+\.\d+ µV \(AutoSwitchOOP-FF_")
        self.assertEqual((other.kept, other.data), (None, None), "the other tab's results are its own")
        self.assertFalse(h.fake.output)
        self.assertEqual(h.gauss.field_g(), 0.0)

    def test_repeat_ahe(self):
        """User, 2026-12-28: "change this to AHE-2 pls.", in place of the tick that left the angle scan out."""
        h = self.make_switch(find=True)
        panel, own = h.panel, h.panel._rte_asw()
        states = lambda: (panel._rte_auto_buttons(False), own.sse_button.options["state"], own.repeat_button.options["state"])[1:]
        self.assertEqual((list(own.sse_vars), own.sse_button.options["text"], states()), ([2], "Repeat AHE", ("disabled", "disabled")))
        panel._rte_asw_start(repeat="sse")
        self.assertIn("no angle is kept", h.showerror.call_args.args[1])
        self.press(h)
        self.assertEqual(states(), ("normal", "normal"))
        kept, trains, count = dict(own.kept), len(h.fake.trains), len(self.runs(h)[1])

        def repeat():
            panel._rte_asw_start(repeat="sse")
            self.pump(h, until=lambda: panel.__dict__.get("rte_auto") is None and not panel.ppms_field_scan_running)
            self.pump(h)
        for change, said in ((lambda: own.sse_vars[2].set(False), "tick AHE-2"), (lambda: own.boxes["stage"].set("-80"), "the kept angle is stage -86°, and the H ⊥ film box says -80°")):
            change()
            panel._rte_asw_start(repeat="sse")
            self.assertIn(said, h.showerror.call_args.args[1])
            own.sse_vars[2].set(True)
            own.boxes["stage"].set("-86")
        self.assertEqual(len(h.asked), 1)
        own.boxes["i_ahe"].set("1")       # measured anew: any read current
        repeat()
        self.assertEqual((h.said, len(h.asked), len(h.fake.trains)), ([], 2, trains), "no pulse")
        for text in ("Repeat AHE runs AHE-2 with no further question", "-6 A to 6 A and back, read with 1 mA RMS; no pulse is sent", "attached to -86° of the stage zero"):
            self.assertIn(text, h.asked[1][3])
        run = max(self.runs(h)[1], key=lambda run: Path(run[0]).stat().st_mtime_ns)
        self.assertEqual((len(self.runs(h)[1]), run[0].name.split("_")[0], {row["stage_angle_deg"] for row in run[2]}), (count + 1, "AHE", {"-86.0"}))
        self.assertEqual({float(row["6221_current_rms_ma"]) for row in run[2]}, {1.0})
        self.assertEqual((own.kept["i_ahe"], own.kept["angles"], own.kept["normal"], own.kept["runs"][0], own.kept["runs"][1]), (1.0, kept["angles"], kept["normal"], kept["runs"][0], str(run[0])))
        self.assertAlmostEqual(own.kept["zero_field_g"], CENTRE, delta=5.0)
        self.assertEqual([variable.get() for variable in own.value_vars], ["kept", "done", "not run", "not run"])
        self.again(h)       # the pulses, from the new AHE
        self.assertEqual((h.said, own.data["runs"][1]), ([], str(run[0])))
        self.assertGreater(len(h.fake.trains), trains)
        good = dict(own.kept)
        panel._acquire_ppms_first_point = lambda frequency, lockins, duration: ({"sr830_8_x_v": 1e-8 * h.gauss.field_g(), "sr830_8_y_v": 0.0, "sr830_8_r_v": 0.0, "sr830_8_theta_deg": 0.0, "sr830_8_reference_valid": True}, 2)
        panel._average_ppms_transport_sample = lambda frequency, lockins, duration: panel._acquire_ppms_first_point(frequency, lockins, duration)[0]
        repeat()
        self.assertIn("the results kept before are not changed", h.said[0][1])
        self.assertEqual({key: own.kept[key] for key in ("zero_field_g", "delta_v", "ahe")}, {key: good[key] for key in ("zero_field_g", "delta_v", "ahe")})

    def test_repeat_ahe_after_a_start_that_ended_in_the_ahe(self):
        h = self.make_switch(model=lambda role, values: dict(values, sr830_8_x_v=1e-8 * h.gauss.field_g()) if role == "ahe" and h.bad else values)
        panel, own, h.bad = h.panel, h.panel._rte_asw(), True
        self.press(h)
        self.assertIn("ended after scan 2 of 4: the AHE", h.said.pop()[1])
        self.assertRegex(own.kept_text.get(), r"^Kept: stage -90°, no ΔV yet \(AutoSwitchOOP")
        panel._rte_asw_start(repeat="switch")
        self.assertIn("no AHE results are kept", h.showerror.call_args.args[1])
        h.bad = False
        panel._rte_asw_start(repeat="sse")
        self.pump(h, until=lambda: panel.__dict__.get("rte_auto") is None and not panel.ppms_field_scan_running)
        self.assertEqual((h.said, h.fake.trains), ([], []))
        self.assertIn("ΔV -", own.kept_text.get())

    def test_every_auto_switch_tab_starts_with_the_users_pulses(self):
        """User, 2026-12-28, with a figure of the box: "default use this for all switch pls."  """
        for flow in app.RTE_ASW_FLOWS.values():
            for key, value in dict(preset_g="600", max_ma="6", pulses="2, 4, 6", pulse_us="30", loop_max="6", loop_step="2", delay_s="10").items():
                self.assertEqual(flow["defaults"][key], value, (flow["folder"], key))
        self.assertEqual([app.RTE_ASW_OOP["defaults"][key] for key in ("i_ahe", "stage", "assist")], ["0.5", "-360", "100, -100"])

    def test_no_ahe_and_no_pulse_at_an_angle_that_is_not_known(self):
        h = self.make_switch(find=True)
        h.film = {stage: 1e-4 * math.cos(math.radians(stage)) for stage in h.film}
        self.press(h)
        self.assertEqual((h.fake.trains, len(h.said), len(self.runs(h)[1])), ([], 1, 1))
        self.assertIn("ended after scan 1 of 4: the angle scan does not show two flat levels", h.said[0][1])
        self.assertEqual((h.panel._rte_asw().kept, h.panel._rte_asw().boxes["stage"].get()), (None, "-90"))
        self.assertFalse(h.fake.output)

    def test_repeat_switch_after_the_angle_scan_and_after_a_load(self):
        h = self.make_switch(find=True)
        panel, own = h.panel, h.panel._rte_asw()
        self.press(h)
        path, = self.runs(h)[0].glob("*.json")
        kept = dict(own.kept)
        panel._rte_asw_keep(own, None)
        own.boxes["stage"].set("-360")
        with patch.object(app.filedialog, "askopenfilename", Mock(return_value=str(path))):
            panel._rte_asw_load()
        self.assertEqual(own.boxes["stage"].get(), "-86")
        for key in ("zero_field_g", "delta_v", "angles", "runs", "ahe", "normal"):
            self.assertEqual(own.kept[key], kept[key], key)
        own.switch_vars[3].set(False)
        self.again(h)
        self.assertEqual(h.said, [])
        self.assertIn("Repeat switch runs Switch-4 with no further question", h.asked[-1][3])
        self.assertEqual({row["stage_angle_deg"] for row in self.runs(h)[1][-1][2]}, {"-86.0"})
        self.assertEqual([variable.get() for variable in own.value_vars], ["kept", "kept", "not run", "done"])

    def test_a_summary_from_before_the_angle_scan_is_taken(self):
        h = self.make_switch()
        self.press(h)
        made, _runs = self.runs(h)
        old = json.loads(next(made.glob("*.json")).read_text(encoding="utf-8"))
        del old["oop_ip_points"]
        old.update(runs=old["runs"][1:], angles={"stage_deg": -90.0})
        kept = app.rte_asw_kept_from("Auto-Switch-OOP-FF", OOP, old, made)
        self.assertEqual((kept["runs"], kept["normal"], kept["angles"]), (["", old["runs"][0]], [], {"stage_deg": -90.0}))
        self.assertIn("AHE_", kept["runs"][1])

    def test_the_question_says_what_will_be_done(self):
        h = self.make_switch()
        h.askyesno.return_value = False
        self.press(h)
        title, question, _expected, warning = h.asked[0]
        self.assertEqual((title, h.fake.trains, list(Path(h.folder.name).iterdir())), ("Auto-Switch-OOP-FF", [], []))
        for text in ("runs 4 scans", "from 0° to -360° and then to the H ⊥ film angle found (the one nearest to -90°", "Switch-3 and Switch-4 send 6221 PULSES up to ±6 mA, 1000 µs, compliance 100 V", "the real zero field (±2 G)", "17 pulses in all, with the field set to ±600 G between them; read 0.001 s after each (at least 5 lock-in time constants) with 0.5 mA RMS", "takes the KEPCO to ±6 A", "SAMPLE HOLDER with its wires attached"):
            self.assertIn(text, warning, "the window shows this text only")
        self.assertNotIn("SSE", question + warning)
        for text in ("3. Switch", "4. Switch loop", "±600 G", "AutoSwitchOOP-FF_<date>_<time>"):
            self.assertIn(text, question)
        for text in ("1. OOP/IP angle: 1ω at 300 G, 0.5 mA RMS, stage 0° to -360° in 10° steps", "2. AHE: the stage at the H ⊥ film angle found", "OOP-PHE_, AHE_, Switch-OOP_", "an angle scan that does not show the H ⊥ film angle"):
            self.assertIn(text, question)

    def test_repeat_switch_and_load_ahe(self):
        h = self.make_switch()
        panel, own = h.panel, h.panel._rte_asw()
        self.press(h)
        made, _runs = self.runs(h)
        path, = made.glob("*.json")
        kept = dict(own.kept)
        asked = len(h.asked)
        for key, value, said in (("stage", "-80", "the stage at -90°, and the box says -80°"), ("i_ahe", "1", "measured with 0.5 mA RMS, and I_AHE is 1 mA")):
            old = own.boxes[key].get()
            own.boxes[key].set(value)
            panel._rte_asw_start(repeat='switch')
            self.assertIn(said, h.showerror.call_args.args[1])
            own.boxes[key].set(old)
        self.assertEqual(len(h.asked), asked)
        with patch.object(app.filedialog, "askopenfilename", Mock(return_value=str(path))) as chosen:
            panel._rte_asw_keep(own, None)
            panel._rte_asw_load()
        self.assertEqual(chosen.call_args.kwargs["filetypes"][0], ("Auto-Switch-OOP-FF summary", "AutoSwitchOOP*_summary_*.json"))
        for key in ("zero_field_g", "delta_v", "i_ahe", "angles", "folder", "name", "runs", "ahe"):
            self.assertEqual(own.kept[key], kept[key], key)
        own.switch_vars[3].set(False)
        trains = len(h.fake.trains)
        self.again(h)
        self.assertEqual((h.said, len(h.fake.trains) - trains), ([], 11), "the loop only")
        self.assertIn("Repeat switch runs Switch-4 with no further question", h.asked[-1][3])
        self.assertIn("H ⊥ film at stage -90° and", h.asked[-1][3])
        self.assertEqual({row["stage_angle_deg"] for row in self.runs(h)[1][-1][2]}, {"-90.0"})
        with self.assertRaisesRegex(ValueError, "not a summary of Auto-Switch-IP-FF"):
            app.rte_asw_kept_from("Auto-Switch-IP-FF", IP, json.loads(path.read_text(encoding="utf-8")), made)
        good = json.loads(path.read_text(encoding="utf-8"))
        for damage in (dict(angles=None), dict(angles={"stage_deg": 400}), dict(sweeps={}), dict(real_zero_field_g=500), dict(delta_v_at_real_zero_field_v=0), dict(settings={})):
            with self.subTest(damage=damage), self.assertRaises(ValueError):
                app.rte_asw_kept_from("Auto-Switch-OOP-FF", OOP, dict(good, **damage), made)

    def test_no_pulse_without_an_ahe_loop(self):
        h = self.make_switch(model=lambda role, values: dict(values, sr830_8_x_v=1e-8 * h.gauss.field_g()) if role == "ahe" else values)
        self.press(h)
        self.assertEqual((h.fake.trains, len(h.said)), ([], 1))
        self.assertIn("ended after scan 2 of 4: the AHE", h.said[0][1])
        self.assertNotIn("zero_field_g", h.panel._rte_asw().kept, "the angle only, for Repeat AHE")
        self.assertEqual([run[0].name.split("_")[0] for run in self.runs(h)[1]], ["OOP-PHE", "AHE"])

    def test_a_stage_that_does_not_arrive_or_a_stop_ends_it_before_the_ahe(self):
        h = self.make_switch()
        real = h.panel._rte_stage_move
        h.panel._rte_stage_move = lambda target: real(target + 5.0)
        self.press(h)
        self.assertIn("the stage did not reach -90° for scan 2 of 4", h.panel._rte_asw().now.get())
        self.assertEqual(h.fake.trains, [])

    def test_wrong_boxes_are_refused(self):
        h = self.make_switch()
        boxes = h.panel._rte_asw().boxes
        for key, value, said in (("stage", "", "H ⊥ film (°) must be a stage angle within ±360°"), ("stage", "nan", "must be a stage angle"), ("stage", "-361", "must be a stage angle"), ("i_ahe", "0", "I_AHE (mA) must be a number above 0"), ("pulses", "8", "above Max pulse (6 mA)")):
            with self.subTest(key=key, value=value):
                old = boxes[key].get()
                boxes[key].set(value)
                h.panel._rte_start_pressed()
                self.assertIn(said, h.showerror.call_args.args[1])
                boxes[key].set(old)
        self.assertEqual(h.asked, [])

    def test_a_supply_that_cannot_give_the_ahe_field_is_refused_before_the_stage_turns(self):
        h = self.make_switch()
        with patch.dict(OOP, ranges=dict(OOP["ranges"], ahe=("-60", "60", "1"))):
            h.panel._rte_start_pressed()
        self.assertIn("the AHE scan goes to 60 A, more than", h.showerror.call_args.args[1])
        self.assertEqual(h.asked, [])

    def test_a_stage_angle_of_zero_is_taken(self):
        h = self.make_switch()
        h.panel._rte_asw().boxes["stage"].set("0")
        self.assertEqual(h.panel._rte_asw_plan(h.panel._rte_asw())["stage"], 0.0)

    def test_the_plots_and_the_results(self):
        plan = dict(TheStates.PLAN, i_ahe=0.5, stage=-360.0, preset_g=600.0)
        reads = [dict(state=n, pulse_ma=p, preset_g=f, field_g=CENTRE, v=v * 1e-6) for n, (f, p, v) in enumerate(((600.0, 0.0, -150), (-61.5, 2.0, -150), (-61.5, -2.0, -130)), 1)]
        points = turn(3.76)
        angles = app.rte_asw_normal_angles(app.rte_asw_normal(points, 1000.0), -360.0)
        data = dict(plan=plan, normal=points, ahe=ahe_loop(), reads=reads, loop=[(6, -1e-4), (0, -1e-4), (-6, 5e-5), (0, 5e-5), (6, -1e-4)], angles=angles, sweeps=dict(ahe=app.rte_asw_ahe(ahe_loop())), ratios=app.rte_asw_ratios(reads, AHE_DV), loop_opening=75.0)
        for number, words in {1: ("OOP (H ⊥ film) at -176.2°, -356.2°", "IP at -86.2°, -266.2°", "Stage angle (°)", "X (µV)"), 2: ("field down", "Field (G)", "X (µV)"), 3: ("Read number", "- - ΔV of the AHE loop", "±2 mA: 10 %", "X (µV)"), 4: ("Pulse current (mA)", "open at 0 mA: 75 % of ΔV", "X (µV)")}.items():
            canvas = ThePlots.canvas()
            app.rte_asw_draw(canvas, OOP, number, data, Mock())
            for word in words:
                self.assertIn(word, ThePlots.texts(canvas))
        lines = [text for text, _colour in app.rte_asw_result_lines(OOP, data)]
        self.assertEqual(lines[:2] + lines[3:4], ["Field out of the plane (OOP): stage -176.2° and -356.2°", "Field in the plane (IP): stage -86.2° and -266.2°", "AHE and pulses: stage -356.2°"])
        self.assertRegex(lines[4], r"^Real zero field: -(59|60|61)\.\d G$")
        self.assertFalse(any("H ∥ I" in line or "PHE" in line for line in lines))
        for number in range(1, 6):
            for part in ({}, dict(plan=plan), dict(plan=dict(plan, find_normal=False), angles=dict(stage_deg=-360.0)), data):
                app.rte_asw_draw(ThePlots.canvas(), OOP, number, part, Mock())
        said = app.rte_asw_status(OOP, 2, 0.5, dict(plan=plan, seconds=app.rte_asw_seconds(OOP, plan), angles=dict(stage_deg=-360.0)))
        self.assertEqual(said["details"], ("1000 G, 0° to -360°", "-3 A to 3 A, stage -360°", "±2, 4, 6 mA at the real zero", "±6 mA at the real zero"))

    def test_the_start_values_stay_under_the_switch_oop_tabs_pulses(self):
        """The user's states there: ±17 mA, 1000 µs, after ±600 G with the stage at -360°."""
        values, states = OOP["defaults"], app.RTE_MEASUREMENT_START["Switch-OOP"]["states"]
        self.assertEqual((values["stage"], values["preset_g"]), (states[0][0], states[0][1]))
        self.assertLessEqual(float(values["pulse_us"]), float(states[1][3]))
        self.assertLessEqual(max(map(float, values["pulses"].split(", "))), abs(float(states[1][2])))
        self.assertEqual([float(v) for v in values["pulses"].split(", ")], app.rte_asw_pulses_to(values["max_ma"], values["loop_step"]))



class TheAssistedWorkflow(ete.EndToEnd):
    """User, 2026-12-28: "add a new module named Auto-Switch-OOP which is the same as FF. but when do step3 & 4 switch it should be
    switched to the full in-plane angle and add a input asisted field sequence."  """
    press, again, make_switch, runs, TAB = TheWorkflow.press, TheWorkflow.again, TheOOPWorkflow.make_switch, staticmethod(TheOOPWorkflow.runs), "Auto-Switch-OOP"

    def test_the_pulses_are_sent_with_the_field_in_the_plane_in_each_assist_field(self):
        h = self.make_switch(find=True)
        panel, own = h.panel, h.panel._rte_asw()
        self.assertEqual(own.boxes["assist"].get(), "100, -100")
        self.press(h)
        self.assertEqual((h.said, h.showerror.call_count, len(h.asked)), ([], 0, 1), h.logged[-6:])
        made, runs = self.runs(h)
        self.assertEqual([events[0]["mode"] for _f, events, _r in runs], ["Angle+Field", "Field", "Switch", "Switch-loop"])
        self.assertEqual([events[-1]["outcome"] for _f, events, _r in runs], ["completed"] * 4)
        column = lambda run, name: [float(row[name]) for row in runs[run][2]]
        zero = json.loads(next(made.glob("*.json")).read_text(encoding="utf-8"))["real_zero_field_g"]
        self.assertAlmostEqual(zero, CENTRE, delta=5.0)
        up, down = round(100.0 + zero, 1), round(-100.0 + zero, 1)      # counted from the real zero field
        self.assertEqual(set(column(1, "stage_angle_deg")), {-86.0}, "the AHE out of the plane")
        self.assertEqual(column(2, "pulse_current_ma"), [0, 2, -2, 0, 4, -4, 0, 6, -6] * 2)
        self.assertEqual(column(2, "write_target_field_g"), [600, up, up, -600, up, up, 600, up, up, 600, down, down, -600, down, down, 600, down, down])
        self.assertEqual(column(2, "stage_angle_deg"), [-86, 4, 4] * 6, "the preset out of the plane, both pulses in the plane")
        for row in runs[2][2]:
            self.assertAlmostEqual(float(row["measured_field_g"]), zero, delta=2.0, msg="read with the assist field off")
            self.assertAlmostEqual(float(row["write_field_g"]), float(row["write_target_field_g"]), delta=2.0)
        self.assertEqual(set(column(3, "stage_angle_deg")), {4.0})
        self.assertEqual(column(3, "outer_target_field_g"), [up] * 13 + [down] * 13)
        for row in runs[3][2]:
            self.assertAlmostEqual(float(row["measured_field_g"]), float(row["outer_target_field_g"]), delta=2.0)
        self.assertEqual(len(h.fake.trains), 2 * 17)
        for run in runs[2:]:
            details = run[1][0]["auto_switch_oop"]
            self.assertEqual((details["switch_stage_deg"], details["assist_fields_g"], details["assist_targets_g"], details["angles"]["stage_deg"]), (4.0, [100.0, -100.0], [up, down], -86.0))
        summary = json.loads(next(made.glob("AutoSwitchOOP_summary_*.json")).read_text(encoding="utf-8"))
        self.assertEqual((summary["program"], summary["assist_fields_g"], summary["assist_targets_g"], summary["switch_stage_deg"], summary["settings"]["assist"]), ("Transport_RT_Switch_box, Auto-Switch-OOP", [100.0, -100.0], [up, down], 4.0, "100, -100"))
        found = [(entry["assist_field_g"], entry["pulse_ma"], round(entry["percent"])) for entry in summary["switch_ratios"]]
        sign = round(math.copysign(1.0, AHE_DV))
        self.assertEqual([(field, pulse, abs(percent)) for field, pulse, percent in found], [(field, pulse, round(pulse / 6 * 100)) for field in (100.0, -100.0) for pulse in (2.0, 4.0, 6.0)])
        self.assertEqual([math.copysign(1.0, percent) for _f, _p, percent in found], [sign] * 3 + [-sign] * 3, "the sign turns over with the field's")
        self.assertEqual([(entry["assist_field_g"], len(entry["points"]), round(entry["opening_percent"])) for entry in summary["loops"]], [(100.0, 13, 33 * sign), (-100.0, 13, -33 * sign)])
        self.assertNotIn("loop", summary)
        self.assertEqual([variable.get() for variable in own.value_vars], ["done"] * 4)
        self.assertEqual((h.fake.output, h.gauss.field_g(), panel._rte_asw("Auto-Switch-OOP-FF").kept), (False, 0.0, None))

    def test_the_question_says_where_the_pulses_are_sent(self):
        h = self.make_switch()
        h.askyesno.return_value = False
        self.press(h)
        _title, question, _expected, warning = h.asked[0]
        self.assertEqual(h.fake.trains, [])
        for text in ("with the field in the plane, the stage 90° from the AHE's angle, in the assist fields +100, -100 G from the real zero field (±2 G)", "34 pulses in all, with the field set to ±600 G out of the plane between them", ", and for the pulses to 90° from there (6 times there and back), of the stage zero"):
            self.assertIn(text, warning)
        for text in ("3. Switch in the assist fields +100, -100 G", "All reads are made at the real zero field, the assist field off", "4. Switch loop with the field in the plane"):
            self.assertIn(text, question)
        self.assertNotIn("into the sample at the AHE's stage angle", question + warning)

    def test_repeat_switch_takes_other_assist_fields_at_the_kept_angles(self):
        h = self.make_switch()
        panel, own = h.panel, h.panel._rte_asw()
        self.press(h)
        path, = self.runs(h)[0].glob("*.json")
        panel._rte_asw_keep(own, None)
        with patch.object(app.filedialog, "askopenfilename", Mock(return_value=str(path))) as chosen:
            panel._rte_asw_load()
        self.assertEqual(chosen.call_args.kwargs["filetypes"][0], ("Auto-Switch-OOP summary", "AutoSwitchOOP_summary_*.json"))
        own.boxes["assist"].set("90, 110, 90")
        self.again(h)
        self.assertEqual((h.said, h.showerror.call_count), ([], 0))
        self.assertIn("at stage 0°, the field in the plane, in the assist fields +90, +110, +90 G from the real zero field", h.asked[-1][3])
        self.assertIn("attached to 0° and -90° (9 times there and back) of the stage zero", h.asked[-1][3])
        self.assertEqual([(entry["assist_field_g"], len(entry["points"])) for entry in own.data["loops"]], [(90.0, 13), (110.0, 13), (90.0, 13)])
        self.assertEqual([field for field, entries in app.rte_asw_by_field(own.data["plan"], own.data["ratios"]) for _entry in entries], [90.0] * 3 + [110.0] * 3 + [90.0] * 3)
        self.assertRegex(own.kept["results"][-1], r"^1000 µs, delay 0.001 s: \+90 G -\d+ % at 6 mA, ")
        own.switch_vars[3].set(False)
        self.again(h)
        self.assertIn("attached to 0° of the stage zero", h.asked[-1][3])
        self.assertEqual({row["stage_angle_deg"] for row in self.runs(h)[1][-1][2]}, {"0.0"})

    def test_the_assist_fields_are_counted_from_the_real_zero_field(self):
        """User, 2026-12-28: "add the real zero field to the assist fields automatically pls"  """
        plan = dict(TheStates.PLAN, assist=(100.0, -100.0, 0.0))
        self.assertEqual(app.rte_asw_assist_targets(plan, -50.7), (49.3, -150.7, -50.7))
        fields = [state["field_g"] for state in app.rte_asw_states(plan, -360.0, -50.7, -270.0) if state["pulse_ma"]]
        self.assertEqual(fields, [49.3] * 6 + [-150.7] * 6 + [-50.7] * 6)

    def test_wrong_assist_fields_start_nothing(self):
        h = self.make_switch()
        for text, said in (("", "Assist field: type the fields"), ("100, x", '"x" is not a number'), ("7200", "within ±7150 G"), (", ".join(["10"] * 11), "at most 10 assist fields")):
            h.panel._rte_asw().boxes["assist"].set(text)
            h.panel._rte_asw_start()
            self.assertIn(said, h.showerror.call_args.args[1])
        self.assertEqual((h.asked, h.fake.trains), ([], []))

    def test_the_in_plane_angle_is_always_on_the_same_side(self):
        for angle in range(-360, 361, 5):
            found = app.rte_asw_switch_angle(ASSISTED, dict(stage_deg=float(angle)))
            self.assertLessEqual(abs(found), 360.0)
            self.assertEqual((found - angle) % 360.0, 90.0)
            self.assertEqual(app.rte_asw_switch_angle(OOP, dict(stage_deg=float(angle))), angle)
        self.assertEqual(app.rte_asw_switch_angle(ASSISTED, dict(stage_deg=-360.0)), -270.0, "as the Switch-OOP tab's states")

    def test_the_plots_the_results_and_the_time(self):
        plan = dict(TheStates.PLAN, i_ahe=0.5, stage=-360.0, preset_g=600.0, assist=(100.0, -100.0), loop_points=5)
        states = app.rte_asw_states(plan, -360.0, -61.5, -270.0)
        reads = [dict(state=state["state"], pulse_ma=state["pulse_ma"], preset_g=state["field_g"], v=(-50 + 15 * state["pulse_ma"] * (1 if state["field_g"] > 0 else -1)) * 1e-6) for state in states]
        sweeps = dict(ahe=app.rte_asw_ahe(ahe_loop()))
        loops = [dict(step=n, assist_field_g=field, opening_percent=percent, points=[(6, 1e-4), (0, 1e-4), (-6, -1e-4), (0, -1e-4), (6, 1e-4)]) for n, (field, percent) in enumerate(((100.0, 97.0), (-100.0, -95.0)))]
        data = dict(app.rte_asw_new_data(ASSISTED, plan), ahe=ahe_loop(), angles=dict(stage_deg=-360.0), sweeps=sweeps, reads=reads, loops=loops, ratios=app.rte_asw_ratios(reads, sweeps["ahe"]["delta_v"], plan))
        for width, wanted in ((900, "±2 mA: +"), (600, "±2: +"), (420, "+30 %")):
            canvas = ThePlots.canvas(width=width)
            app.rte_asw_draw(canvas, ASSISTED, 3, data, Mock())
            texts = ThePlots.texts(canvas)
            self.assertIn("+100 G", texts)
            self.assertIn("-100 G", texts)
            self.assertTrue(any(wanted in text for text in texts), texts)
        canvas = ThePlots.canvas()
        app.rte_asw_draw(canvas, ASSISTED, 4, data, Mock())
        self.assertIn("+100 G: +97 %", ThePlots.texts(canvas))
        self.assertIn("-100 G: -95 %", ThePlots.texts(canvas))
        lines = [text for text, _colour in app.rte_asw_result_lines(ASSISTED, data)]
        self.assertIn("AHE: stage -360°; pulses: stage -270°, field in the plane", lines)
        self.assertIn("Switch loop at 0 mA, part of |ΔV|: +100 G +97 %, -100 G -95 %", lines)
        self.assertEqual(len([line for line in lines if re.fullmatch(r"    ±[246] mA: \+\d+ %, -\d+ %", line)]), 3, lines)
        for number in range(1, 6):
            for part in ({}, dict(plan=plan), dict(data, reads=reads[:7], ratios=None, loops=loops[:1], sweeps=None)):
                app.rte_asw_draw(ThePlots.canvas(), ASSISTED, number, part, Mock())
        one, two = (app.rte_asw_seconds(ASSISTED, dict(plan, assist=fields)) for fields in ((100.0,), (100.0, -100.0)))
        self.assertEqual((2 * one[2], 2 * one[3]), (two[2], two[3]))
        self.assertGreater(one[2], 9 * (20.0 + 16.0) + 3 * 36.0 - 1.0, "each read, two field settings a state, a half turn an amplitude")
        self.assertEqual(app.rte_asw_status(ASSISTED, 3, 0.5, dict(plan=plan, angles=dict(stage_deg=-360.0)))["details"][2:], ("+100, -100 G, ±6 mA", "+100, -100 G, ±6 mA"))


if __name__ == "__main__":
    unittest.main()