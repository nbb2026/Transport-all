"""Auto-Switch-IP-FF's workflow (user, 2026-12-23: "add an Auto-switch-IP module between switch-IP and NLH. First it will scan PHE
from 0 to -360 to find out the angle which H || I. then at the H || I angle do the SSE scan. then H perpendicular to I angle do
SSE scan. get the real zero field point and delta-V at the real zero field point. Finally at the real zero field point use
switch-IP function to gradually increase the pulse current, let's say +500G, +-2mA, -500G, +-4mA,+500G, +-6mA"; "five figure
pls.").  The page, worker, stage and 6221 are the stand-ins of test_rte_angle_end_to_end and test_switch_page; no window."""
import csv
import json
import math
import re
import types
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import test_rte_angle_end_to_end as ete
import test_switch_page as switch_page
from test_ppms_motor_debug import app

setUpModule, tearDownModule = ete.setUpModule, ete.tearDownModule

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
    PLAN = dict(preset_g=500.0, pulses=(2.0, 4.0, 6.0), pulse_us=50.0, loop_max=6.0, loop_step=2.0, loop_points=13)

    def test_the_users_sequence(self):
        """"+500G, +-2mA, -500G, +-4mA,+500G, +-6mA", the pulses at the real zero field."""
        states = app.rte_asw_states(self.PLAN, -89.0, -61.5)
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
        seconds = app.rte_asw_seconds(self.PLAN)
        self.assertEqual(len(seconds), 5)
        self.assertAlmostEqual(seconds[0], 73 * 2.5 + 360.0 / app.NEWMARK_SPEED_DEG_S)
        self.assertAlmostEqual(seconds[1], 161 * (2.5 + app.STFMR_FIELD_SETTLE_REQUIRED_SAMPLES * app.RTE_FIELD_SETTLE_POLL_S) + 180.0 / app.NEWMARK_SPEED_DEG_S)
        self.assertAlmostEqual(seconds[4], 13 * 20.0)
        said = app.rte_asw_status(4, 0.5, dict(plan=self.PLAN, seconds=[1, 1, 1, 2, 5], zero_field_g=-61.5, angles=dict(first_deg=-89.0, second_deg=-179.0)))
        self.assertEqual(said["states"], ("done", "done", "done", "running", "waiting"))
        self.assertEqual(said["values"], ("done", "done", "done", "50 %", "waiting"))
        self.assertAlmostEqual(said["whole"], 0.4)
        self.assertEqual(said["details"][1:], ("stage -89°", "stage -179°", "±2, 4, 6 mA at -61.5 G", "±6 mA at -61.5 G"))
        judged = app.rte_asw_status(4, 0.5, dict(plan=self.PLAN, angles=dict(first_deg=-89.0, second_deg=-179.0, parallel_deg=-179.0, perpendicular_deg=-89.0)))
        self.assertEqual(judged["details"][1:3], ("stage -89° (H ⊥ I)", "stage -179° (H ∥ I)"))
        self.assertEqual(app.rte_asw_status(0, 0.0, {})["whole"], 0.0)
        self.assertEqual(app.rte_asw_status(6, 0.0, {})["whole"], 1.0)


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

    def test_each_plot_draws_its_points_and_says_its_result(self):
        data, wanted = self.data(), {1: ("H ∥ I at -89°", "H ⊥ I at -179°", "Stage angle (°)", "X (mV)"), 2: ("H ∥ I", "field down", "field up", "Field (G)", "Y (µV)"), 3: ("H ⊥ I", "Field (G)"),
                                     4: ("Read number", "△ +500 G  ▽ -500 G", "± 2"), 5: ("Pulse current (mA)", "open at 0 mA: 100 % of ΔV")}
        for number, words in wanted.items():
            with self.subTest(plot=number):
                canvas, grid = self.canvas(), Mock()
                app.rte_asw_draw(canvas, number, data, grid)
                said = self.texts(canvas)
                for word in words:
                    if word != "± 2":
                        self.assertIn(word, said)
                self.assertEqual(grid.call_count, 1)
        canvas = self.canvas()
        app.rte_asw_draw(canvas, 4, data, Mock())
        self.assertIn("±2 mA: 10 %", self.texts(canvas))
        self.assertEqual(canvas.create_polygon.call_count, 2, "the two presets as triangles")
        self.assertEqual([call.kwargs["fill"] for call in canvas.create_oval.call_args_list], [app.RTE_ASW_RED, app.RTE_ASW_BLUE, app.RTE_ASW_RED])

    def test_every_drawn_point_is_inside_the_frame(self):
        data = self.data()
        for number in range(1, 6):
            canvas = self.canvas()
            app.rte_asw_draw(canvas, number, data, Mock())
            left, top, right, bottom = canvas.create_rectangle.call_args.args
            for call in canvas.create_oval.call_args_list:
                x0, y0, x1, y1 = call.args
                self.assertTrue(left - 0.01 <= (x0 + x1) / 2 <= right + 0.01 and top - 0.01 <= (y0 + y1) / 2 <= bottom + 0.01, (number, call.args))

    def test_the_results_and_the_empty_plots(self):
        lines = [text for text, _colour in app.rte_asw_result_lines(self.data())]
        for text in ("H ∥ I: stage -89° (odd loop, SSE angle 1)", "H ⊥ I: stage -179°", "Switch loop open at 0 mA: 100 % of ΔV"):
            self.assertIn(text, lines)
        self.assertTrue(any(line.startswith("Real zero field (H ∥ I): -6") for line in lines))
        self.assertFalse(any("COMPLIANCE" in line for line in lines))
        self.assertIn(("6221 COMPLIANCE REACHED, pulses smaller than set: +6, -6 mA", "#c00000"), app.rte_asw_result_lines(dict(self.data(), compliance=[6.0, -6.0])))
        for number in range(1, 7):
            for data in ({}, dict(plan=dict(TheStates.PLAN, i_phe=0.5), phe=[], first=[], second=[], reads=[], loop=[]), dict(self.data(), angles=app.rte_asw_angles(*phe()), sweeps=None, ratios=None, loop=[(6.0, 1e-6)], first=sweep()[:3])):
                app.rte_asw_draw(self.canvas(), number, data, Mock())
            app.rte_asw_draw(self.canvas(1, 1), number, self.data(), Mock())
            app.rte_asw_draw(object(), number, self.data(), Mock())     # a stand-in without a canvas's calls: nothing


class TheWorkflow(ete.EndToEnd):
    """The five scans on the stand-ins: the magnet gives 100 G per A, the model sample answers the stage angle, the field and the
    6221's pulses."""

    def make_switch(self, parallel=-89.0, exchanged=False, model=None):
        h = switch_page.SwitchScan.make_switch(self)
        panel = h.panel
        for name, value in (("RTE_ASW_PHE_FIELD_G", "300"), ("RTE_ASW_PHE_RANGE", ("0", "-360", "15")), ("RTE_ASW_SSE_RANGE", ("-2", "2", "0.1")),
                            ("RTE_FIELD_SETTLE_POLL_S", 1e-4), ("RTE_ASW_SCANS", tuple(dict(scan, settle_s="0") for scan in app.RTE_ASW_SCANS))):        # no real waits
            patcher = patch.object(app, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.assertTrue(panel.rte_set_measurement("Auto-Switch-IP-FF"))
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
        self.assertEqual(column(3, "write_target_field_g"), [500, zero, zero, -500, zero, zero, 500, zero, zero])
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
        self.assertEqual([variable.get() for variable in panel.rte_asw_value_vars], ["done"] * 5)
        self.assertTrue(panel.rte_asw_now.get().startswith("Finished"))
        self.assertFalse(h.fake.output)
        self.assertEqual(h.gauss.field_g(), 0.0)
        self.assertEqual(h.harmonic["830_a"], 1, "SR830-1 back on its box's harmonic")
        self.assertFalse(panel.rte_measurement_busy())

    def again(self, h):
        h.panel._rte_asw_start(repeat=True)
        self.pump(h, until=lambda: h.panel.__dict__.get("rte_auto") is None and not h.panel.ppms_field_scan_running)
        self.pump(h)

    def test_repeat_switch_runs_the_pulses_again_from_the_kept_results(self):
        """User, 2026-12-23: "when do step 1 and 2, the data can be saved, then I can repeat step 3 to find the best condition for
        switching."  """
        h = self.make_switch()
        panel, boxes = h.panel, h.panel.rte_asw_boxes
        state = lambda button: button.options["state"]
        panel._rte_auto_buttons(False)
        self.assertEqual((state(panel.rte_asw_repeat_button), state(panel.rte_asw_load_button)), ("disabled", "normal"), "nothing is kept yet")
        self.press(h)
        panel._rte_auto_buttons(False)
        self.assertEqual(state(panel.rte_asw_repeat_button), "normal")
        self.assertRegex(panel.rte_asw_kept_text.get(), r"^Kept: H ∥ I -89°, zero -\d+(\.\d)? G, ΔV \+\d\.\d{3} µV \(AutoSwitchIP-FF_\d{8}_\d{6}\)$")
        first, = self.folder(h).glob("*.json")
        first = json.loads(first.read_text(encoding="utf-8"))
        self.assertIsNone(first["repeat_of"])
        self.assertEqual([len(first[key]) for key in ("phe_points", "sse_angle_1_points", "sse_angle_2_points")], [25, 81, 81])
        phe, trains = list(panel.rte_asw_data["phe"]), len(h.fake.trains)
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
        self.assertEqual(panel.rte_asw_data["phe"], phe, "the PHE and SSE plots stay")
        self.assertTrue(panel.rte_asw_now.get().startswith("Finished: 2 scans"))
        lines = [text for text, _colour in app.rte_asw_result_lines(panel.rte_asw_data)]
        self.assertIn("Earlier, same PHE/SSE:", lines)
        self.assertRegex(lines[-1], r"±500 G, 50 µs: 2 mA \d+ %, 4 mA \d+ %, 6 mA \d+ %; loop ±6 mA \d+ %")
        self.assertEqual(len(panel.rte_asw_kept["results"]), 2)

    def test_switch_4_and_switch_5_are_chosen_one_by_one(self):
        """User, 2026-12-23: "split switch to switch-4 and switch-5 two selections pls."  """
        h = self.make_switch()
        panel, ticks = h.panel, h.panel.rte_asw_switch_vars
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
        self.assertTrue(panel.rte_asw_now.get().startswith("Finished: 3 scans"))
        self.assertEqual([value.get() for value in panel.rte_asw_value_vars], ["done"] * 3 + ["not run"] * 2)
        self.assertIsNotNone(panel.rte_asw_kept)
        asked = len(h.asked)
        panel._rte_asw_start(repeat=True)
        self.assertIn("tick Switch-4, Switch-5 or both", h.showerror.call_args.args[1])
        self.assertEqual(len(h.asked), asked)
        panel.rte_asw_boxes["loop_max"].set("4")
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
                self.assertIsNotNone(panel.rte_asw_data.get(kept_name))
                self.assertEqual(panel.rte_asw_value_vars[other - 1].get(), "not run")
                self.assertTrue(panel.rte_asw_now.get().startswith("Finished: 1 scan and"))
                self.assertEqual({row["stage_angle_deg"] for _f, events, rows in self.runs(h) if events[0]["auto_switch_ip_ff"]["step"] == chosen for row in rows}, {"-89.0"})
        self.assertRegex(panel.rte_asw_kept["results"][0], r"^50 µs: loop ±4 mA \d+ %$")
        self.assertRegex(panel.rte_asw_kept["results"][1], r"^±500 G, 50 µs: 2 mA \d+ %, 4 mA \d+ %, 6 mA \d+ %$")
        summaries = [json.loads(path.read_text(encoding="utf-8")) for path in self.folder(h).glob("*.json")]
        self.assertEqual(sorted(one["switch_scans_chosen"] for one in summaries), [[], [4], [5]])

    def test_the_first_run_with_the_loop_only(self):
        h = self.make_switch()
        h.panel.rte_asw_switch_vars[4].set(False)
        self.press(h)
        self.assertEqual(h.said, [])
        self.assertEqual([events[0]["auto_switch_ip_ff"]["step"] for _f, events, _r in self.runs(h)], [1, 2, 3, 5])
        self.assertIn("runs 4 scans", h.asked[-1][3])
        self.assertIn("Switch-5 sends 6221 PULSES up to ±6 mA", h.asked[-1][3])
        self.assertEqual({row["stage_angle_deg"] for row in self.runs(h)[-1][2]}, {"-89.0"}, "turned to H ∥ I for the loop itself")
        self.assertIsNotNone(h.panel.rte_asw_data["loop_opening"])

    def test_repeat_switch_refuses_what_the_kept_results_do_not_fit(self):
        h = self.make_switch()
        h.panel._rte_asw_start(repeat=True)
        self.assertIn("no PHE and SSE results are kept", h.showerror.call_args.args[1])
        self.press(h)
        asked = len(h.asked)
        h.panel.rte_asw_boxes["i_2w"].set("2")
        h.panel._rte_asw_start(repeat=True)
        self.assertIn("ΔV was measured with 1.5 mA RMS", h.showerror.call_args.args[1])
        self.assertEqual(len(h.asked), asked)
        h.panel.rte_asw_boxes["i_2w"].set("1.5")
        h.panel.ppms_transport_frequency_var.set("133")
        h.panel._rte_asw_start(repeat=True)
        self.assertIn("ΔV was measured at 317.3 Hz", h.showerror.call_args.args[1])
        self.assertEqual(len(h.asked), asked)
        h.panel.ppms_transport_frequency_var.set("317.3")
        h.stage.move_to_deg = Mock(side_effect=RuntimeError("no motor"))
        trains = len(h.fake.trains)
        self.press(h)
        self.assertIsNone(h.panel.rte_asw_kept, "a new Start scan drops the old results")
        self.assertEqual(len(h.fake.trains), trains)

    def test_another_stage_zero_or_other_pads_drop_the_kept_results(self):
        """Review, 2026-12-23: the pulses would go to another angle or cross."""
        h = self.make_switch()
        self.press(h)
        kept = h.panel.rte_asw_kept
        h.stage.set_zero = Mock()
        h.panel._rte_stage_set_zero()
        self.pump(h)
        self.assertIsNone(h.panel.rte_asw_kept)
        self.assertTrue(any("the stage zero is set anew" in line for line in h.logged))
        h.panel._rte_asw_keep(kept)
        h.panel.rte_controllers["matrix"] = types.SimpleNamespace(connected=True, label="3706A", apply=Mock(), pads=lambda: ({name: [] for name, _row in app.K3706_LINES}, []))
        h.panel._rte_matrix_apply()
        self.pump(h)
        self.assertIsNone(h.panel.rte_asw_kept)
        self.assertTrue(any("the 3706A pads are changed" in line for line in h.logged))

    def test_a_damaged_summary_is_refused(self):
        h = self.make_switch()
        self.press(h)
        path, = self.folder(h).glob("*.json")
        good = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(app.rte_asw_kept_from(good, path.parent)["frequency_hz"], 317.3)
        for change in (dict(angles=[1]), dict(sweeps=["parallel"]), dict(sweeps=dict(good["sweeps"], parallel={})), dict(sweeps=dict(good["sweeps"], parallel_scan=3)), dict(real_zero_field_g=400.0), dict(real_zero_field_g=True),
                       dict(delta_v_at_real_zero_field_v=0.0), dict(angles=dict(good["angles"], parallel_deg=300.0)), dict(settings={}), dict(settings=dict(good["settings"], i_2w="nan")), dict(phe_points=5), dict(phe_points=[1, 2]), dict(runs=5)):
            with self.subTest(change=change):
                bad = path.with_name("bad.json")
                bad.write_text(json.dumps(dict(good, **change)), encoding="utf-8")
                kept = h.panel.rte_asw_kept
                h.showerror.reset_mock()
                with patch.object(app.filedialog, "askopenfilename", Mock(return_value=str(bad))):
                    h.panel._rte_asw_load()
                self.assertIn("bad.json cannot be used", h.showerror.call_args.args[1])
                self.assertIs(h.panel.rte_asw_kept, kept)

    def test_load_takes_the_results_back_from_a_summary(self):
        h = self.make_switch()
        self.press(h)
        panel, kept = h.panel, dict(h.panel.rte_asw_kept)
        path, = self.folder(h).glob("*.json")
        for text, said in (("[]", "not a summary"), ('{"program": "Transport_RT, Auto-Switch-IP-FF", "angles": {"first_deg": -89}}', "were not finished"), ("{", "bad.json")):
            bad = Path(h.folder.name) / "bad.json"
            bad.write_text(text, encoding="utf-8")
            with patch.object(app.filedialog, "askopenfilename", Mock(return_value=str(bad))):
                panel._rte_asw_load()
            self.assertIn(said, h.showerror.call_args.args[1])
            bad.unlink()
        self.assertEqual(panel.rte_asw_kept, kept, "a file that cannot be used changes nothing")
        panel._rte_asw_keep(None)
        panel.rte_asw_data = {}
        with patch.object(app.filedialog, "askopenfilename", Mock(return_value=str(path))):
            panel._rte_asw_load()
        for key in ("zero_field_g", "delta_v", "i_phe", "i_2w", "folder", "name", "runs", "phe", "first", "second"):
            self.assertEqual(panel.rte_asw_kept[key], kept[key], key)
        self.assertEqual(panel.rte_asw_kept["angles"]["parallel_deg"], -89.0)
        self.assertEqual(len(panel.rte_asw_data["phe"]), 25)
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
        for text in ("runs 5 scans", "PHE: 1ω at 300 G, 0.5 mA RMS", "for each pulse amplitude 2, 4, 6 mA", "±500 G", "from +6 mA to -6 mA and back in 2 mA steps", "50 µs", "SAMPLE HOLDER with its wires attached", "no pulse is sent then", "compliance 100 V", "each field within ±2 G", "The two sweeps show which angle is H ∥ I"):
            self.assertIn(text, question)
        for text in ("no further question", "PULSES up to ±6 mA, 50 µs, compliance 100 V", "at H ∥ I and the real zero field (±2 G)", "SAMPLE HOLDER with its wires attached between +5° and -360°"):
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
        self.assertIn(text, h.panel.rte_asw_now.get())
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
        self.assertIn("not confirmed at zero", h.panel.rte_asw_now.get())

    def test_wrong_boxes_are_refused_before_the_question(self):
        h = self.make_switch()
        for key, value, text in (("i_phe", "0", "above 0"), ("i_2w", "90", "6221 limit"), ("i_2w", "x", "must be a number"), ("pulses", "2, -4", "above 0 mA"), ("pulses", "", "type the"), ("pulses", "2, 200", "software limit"),
                                 ("pulses", ",".join(["1"] * 21), "at most 20"), ("loop_max", "200", "software limit"), ("loop_step", "7", "not be larger"), ("pulse_us", "0.1", "pulse width"), ("preset_g", "", "above 0"), ("preset_g", "8000", "within 7300 G")):
            with self.subTest(box=key, value=value):
                variable = h.panel.rte_asw_boxes[key]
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
        boxes = h.panel.rte_asw_boxes
        self.assertEqual([boxes[key].get() for key in ("max_ma", "pulses", "loop_max", "loop_step")], ["6", "2, 4, 6", "6", "2"])
        for largest, step, pulses, loop in (("10", "2", "2, 4, 6, 8, 10", "10"), ("7", "2", "2, 4, 6, 7", "7"), ("1", "2", "1", "1"), ("0.3", "0.1", "0.1, 0.2, 0.3", "0.3")):
            boxes["loop_step"].set(step)
            boxes["max_ma"].set(largest)
            h.panel._rte_asw_max_typed()
            self.assertEqual((boxes["pulses"].get(), boxes["loop_max"].get()), (pulses, loop))
        for half_typed in ("", "-", "0", "x", "nan", "inf"):
            boxes["max_ma"].set(half_typed)
            h.panel._rte_asw_max_typed()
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

        def draw(canvas, number, data, grid):
            if data.get("angles"):
                raise RuntimeError("boom")
            real(canvas, number, data, grid)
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
        for name, own, auto, page in (("Auto-Switch-IP-FF", True, False, False), ("Auto-SHHV", False, True, False), ("SSE", False, False, True), ("Auto-Switch-IP-FF", True, False, False)):
            self.assertTrue(panel.rte_set_measurement(name))
            self.pump(h)
            self.assertEqual(panel.rte_auto_controls_shown, (auto, own))
            shown = lambda widget: not widget.grid_removed
            self.assertEqual([shown(widget) for widget in (panel.rte_asw_panel, panel.rte_asw_plot_frame, panel.rte_auto_panel, panel.rte_auto_plot_frame, panel.rte_controls)], [own, own, auto, auto, page], name)


if __name__ == "__main__":
    unittest.main()
