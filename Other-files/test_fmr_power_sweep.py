"""The FMR page's power sweep (user, 2026-12-10: "add P start end step in FMR
module like STFMR pls").

The scan box's one "PNA power dBm" is three boxes, P start dBm, P stop dBm
and P step dB, as on the STFMR page.  With P start = P stop the scan is the
one it was.  Otherwise the whole f x A sweep is made at each power, in the
order typed, in the stepped scan and in the continuous one, into the same run
files: every row has its power in pna_power_dbm, and no column is new.

Nothing new is sent to an instrument: the power is the argument configure_cw
gets before every frequency's field sweep anyway, and the magnet goes to 0 A
between two sweeps as between two frequencies.  The fixed-field frequency
sweep has it too (user, 2026-12-10: "the P start end step should also be added
into fixed-field sweep"): the field is set once, then the frequencies are
measured at each power in turn.

The real scan methods run here on the stand-ins of test_fmr_scan_run and
test_fmr_continuous_sweep; no Tk window opens."""
import inspect
import math
import unittest
from unittest import mock

import test_fmr_continuous_sweep as continuous
import test_fmr_scan_run as fmr_run
from test_fmr_continuous_sweep import setUpModule, tearDownModule     # noqa: F401 (the harness's module set-up)
from test_ppms_motor_debug import app

levels = app.fmr_power_levels


class TheList(unittest.TestCase):
    def test_one_power_when_start_and_stop_are_equal(self):
        self.assertEqual(levels("-10", "-10", "3"), (-10.0,))
        self.assertEqual(levels(-10.0, " -10 ", ""), (-10.0,), "P step is not read then")
        self.assertEqual(levels("-10", "-10", "x"), (-10.0,))
        self.assertEqual(levels("-12.345", "-12.345", "1"), (-12.345,), "sent as typed, as before")

    def test_from_start_to_stop_in_the_order_typed(self):
        self.assertEqual(levels("-20", "-5", "5"), (-20.0, -15.0, -10.0, -5.0))
        self.assertEqual(levels("-5", "-20", "5"), (-5.0, -10.0, -15.0, -20.0))
        self.assertEqual(levels("-20", "-5", "-5"), (-20.0, -15.0, -10.0, -5.0), "the step's sign does not matter")
        self.assertEqual(levels("-20", "0", "10"), (-20.0, -10.0, 0.0))

    def test_stop_is_always_the_last_power(self):
        self.assertEqual(levels("-20", "-8", "5"), (-20.0, -15.0, -10.0, -8.0), "the last step is shorter")
        self.assertEqual(levels("-10", "-9", "3"), (-10.0, -9.0))
        self.assertEqual(levels("-10", "-5", "1e308"), (-10.0, -5.0), "P start is never left out, however large the step (review, 2026-12-10)")

    def test_values_are_on_a_hundredth_of_a_dB_with_no_float_dust(self):
        values = levels("-10", "-9", "0.1")
        self.assertEqual(values, tuple(round(-10.0 + 0.1 * n, 2) for n in range(11)))
        self.assertEqual(levels("-1", "-0.99", "0.001"), (-1.0, -0.99), "repeated powers are merged")
        self.assertNotIn("-0", [f"{value:g}" for value in levels("-3", "0", "1.5")])

    def test_what_is_refused(self):
        for start, stop, step, text in (
                ("x", "-10", "1", "P start dBm and P stop dBm must be numbers"),
                ("-10", "", "1", "P start dBm and P stop dBm must be numbers"),
                ("-10", "nan", "1", "must be finite numbers"),
                ("-inf", "-10", "1", "must be finite numbers"),
                ("-10", "1", "1", "must not exceed 0 dBm (P start -10, P stop 1 dBm)"),
                ("0.01", "-10", "1", "must not exceed 0 dBm"),
                ("0.5", "0.5", "1", "must not exceed 0 dBm"),
                ("-20", "-10", "", "P step dB must be a number (P start and P stop differ)"),
                ("-20", "-10", "x", "P step dB must be a number"),
                ("-20", "-10", "0", "P step dB must be greater than 0 dB"),
                ("-20", "-10", "nan", "P step dB must be greater than 0 dB"),
                ("-60", "0", "0.01", f"more than {app.STFMR_FMR_MAX_POWERS} powers")):
            with self.subTest(start=start, stop=stop, step=step):
                with self.assertRaises(ValueError) as caught:
                    levels(start, stop, step)
                self.assertIn(text, str(caught.exception))
        self.assertEqual(len(levels("-9.99", "0", "0.01")), 1000, "the most a scan takes")

    def test_the_start_windows_line(self):
        text = app.fmr_power_text
        self.assertEqual(text((-10.0,)), "PNA stimulus power: -10 dBm", "one power: the line it always was")
        self.assertEqual(text((-20.0, -15.0, -10.0)),
                         "PNA stimulus power: -20, -15, -10 dBm (3 powers); the whole f × A sweep runs at each, in this order")
        long = text(levels("-20", "0", "1"))
        self.assertIn("-20, -19, -18, -17, -16, …, -1, 0 dBm (21 powers)", long)

    def test_the_passes(self):
        frequencies, powers = app.fmr_power_passes((-10.0, -20.0), [5e9, 6e9, 7e9])
        self.assertEqual(frequencies, [5e9, 6e9, 7e9, 5e9, 6e9, 7e9])
        self.assertEqual(powers, [-10.0, -10.0, -10.0, -20.0, -20.0, -20.0])
        self.assertEqual(app.fmr_power_passes((-10.0,), [5e9, 6e9]), ([5e9, 6e9], [-10.0, -10.0]))


class ThePage(unittest.TestCase):
    def test_three_boxes_in_a_row_of_their_own_where_pna_power_was(self):
        source = inspect.getsource(app.CombinedControlApp.build_stfmr_ui).replace("'", '"')
        self.assertNotIn("PNA power dBm", source)
        self.assertIn('power_fields = (("P start dBm:", self.stfmr_fmr_power_var), ("P stop dBm:", self.stfmr_fmr_power_stop_var), '
                      '("P step dB:", self.stfmr_fmr_power_step_var), ("Settle s:", self.stfmr_fmr_settle_var))', source)
        self.assertEqual(source.count('("Settle s:", self.stfmr_fmr_settle_var)'), 1, "Settle s in the power row since 2026-12-10")
        self.assertIn("for row, fields in enumerate((frequency_fields, power_fields, current_fields)):", source)
        # The builder makes no Tk variable (tests run it without Tk): the two new ones are made with the page's others.
        self.assertNotIn("stfmr_fmr_power_stop_var = tk.StringVar", source)
        made = inspect.getsource(app.CombinedControlApp.__init__).replace("'", '"')
        self.assertIn('self.stfmr_fmr_power_stop_var = tk.StringVar(value=f"{STFMR_FMR_DEFAULT_POWER_STOP_DBM:g}")', made)
        self.assertIn('self.stfmr_fmr_power_step_var = tk.StringVar(value=f"{STFMR_FMR_DEFAULT_POWER_STEP_DB:g}")', made)

    def test_the_page_opens_with_2_to_12_ghz_and_minus_10_to_0_dbm(self):
        """User, 2026-12-10: "default 2GHz to 12GHz, step 1GHz; -10 to 0 dBm, step 2 dBm"."""
        made = inspect.getsource(app.CombinedControlApp.__init__).replace("'", '"')
        for line in ('self.stfmr_fmr_frequency_var = tk.StringVar(value="2")', 'self.stfmr_fmr_frequency_stop_var = tk.StringVar(value="12")',
                     'self.stfmr_fmr_frequency_step_var = tk.StringVar(value="1")'):
            self.assertIn(line, made)
        # The powers: one, -5 dBm (user, later on 2026-12-10: "default -5dBm to -5dBm, step 2dBm").
        self.assertIn('self.stfmr_fmr_power_var = tk.StringVar(value=f"{STFMR_FMR_DEFAULT_POWER_START_DBM:g}")', made)
        self.assertEqual((app.STFMR_FMR_DEFAULT_POWER_START_DBM, app.STFMR_FMR_DEFAULT_POWER_STOP_DBM, app.STFMR_FMR_DEFAULT_POWER_STEP_DB), (-5.0, -5.0, 2.0))
        self.assertEqual(levels("-5", "-5", "2"), (-5.0,))

    def test_the_page_opens_with_minus_15_to_15_a_in_tenths(self):
        """User, 2026-12-10 night: "default -20A to 20A" (before "default -15A to 15A, step 0.1A")."""
        made = inspect.getsource(app.CombinedControlApp.__init__).replace("'", '"')
        for line in ('self.stfmr_fmr_start_current_var = tk.StringVar(value="-20")', 'self.stfmr_fmr_stop_current_var = tk.StringVar(value="20")',
                     'self.stfmr_fmr_step_current_var = tk.StringVar(value="0.1")', 'self.stfmr_magnet_choice = "LS648"'):
            self.assertIn(line, made)
        self.assertGreaterEqual(app.LAKESHORE_MAGNET_MODELS["648"]["max_current_a"], 20.0)

    def test_the_page_opens_on_port_1_with_s11_and_s21_ticked(self):
        """User, 2026-12-18: Port 1 by default ("change it pls"; 2026-12-10 night it was "default use port 2")."""
        made = inspect.getsource(app.CombinedControlApp.__init__).replace("'", '"')
        self.assertIn('self.stfmr_fmr_sparam_vars = {name: tk.BooleanVar(value=name in STFMR_FMR_PORT_PARAMETERS["Port 1"]) for name in STFMR_S_PARAMETERS}', made)
        self.assertIn('self.stfmr_fmr_port_var = tk.StringVar(value="Port 1")', made)
        self.assertEqual(set(app.STFMR_FMR_PORT_PARAMETERS["Port 1"]), {"S11", "S21"})

    def test_output_port_ticks_the_s_parameters_of_that_port(self):
        """User, 2026-12-10: "add a selection for port 1 output or port2. if port 1 output then measure the S11 and S21"."""
        self.assertEqual(app.STFMR_FMR_PORT_CHOICES, ("Port 1", "Port 2", "Port 1+2"), 'user, 2026-12-18: "add a Port1+2 mode" (the old "Port 1 + 2" was deleted 2026-12-10 night)')
        made = inspect.getsource(app.CombinedControlApp.__init__).replace("'", '"')
        a = fmr_run.bare_app()
        a.stfmr_fmr_port_var = fmr_run.Var("Port 1")
        a.stfmr_fmr_sparam_vars = {name: fmr_run.Var(True) for name in app.STFMR_S_PARAMETERS}
        for port, ticked, driven in (("Port 1", {"S11", "S21"}, (1,)), ("Port 2", {"S22", "S12"}, (2,)), ("Port 1+2", {"S11", "S21", "S22", "S12"}, (1, 2))):
            a.stfmr_fmr_port_var.set(port)
            a._stfmr_fmr_port_changed()
            chosen = {name for name, variable in a.stfmr_fmr_sparam_vars.items() if variable.get()}
            self.assertEqual(chosen, ticked, port)
            self.assertEqual(app.STFMRPNAFMRController.source_ports_for(chosen), driven, "the PNA drives that port alone")
        # "Port 1+2": the continuous scan measures what port 1 drives in a first sweep, what port 2 drives in a second.
        four = ("S11", "S12", "S21", "S22")
        self.assertEqual(app.fmr_port_passes(four, "Port 1+2"), [("S11", "S21"), ("S12", "S22")])
        self.assertEqual(app.fmr_port_passes(("S12", "S21"), "Port 1+2"), [("S21",), ("S12",)], "ticks changed by hand: still port 1 first")
        self.assertEqual(app.fmr_port_passes(("S11", "S21"), "Port 1+2"), [("S11", "S21")], "nothing of port 2 ticked: one sweep")
        self.assertEqual([app.fmr_port_passes(four, port) for port in ("Port 1", "Port 2", "")], [[four]] * 3, "any other choice: one sweep with everything ticked")
        page = inspect.getsource(app.CombinedControlApp.build_stfmr_ui).replace("'", '"')
        self.assertIn("self._stfmr_fmr_port_box(scan_controls, 5)", page)
        self.assertIn("self._stfmr_fmr_port_box(fixed_ticks, 5)", page)

    def test_the_fixed_field_sweep_has_its_own_tab(self):
        """User, 2026-12-10: "move fixed-field frequency sweep to another individual module"."""
        self.assertEqual(app.STFMR_FREQUENCY_TAB_TEXT, "FMR frequency")
        ui = inspect.getsource(app.CombinedControlApp.build_ui).replace("'", '"')
        self.assertLess(ui.index('self.notebook.add(self.stfmr_tab, text="FMR")'), ui.index("self.notebook.add(self.stfmr_frequency_tab, text=STFMR_FREQUENCY_TAB_TEXT)"))
        self.assertLess(ui.index("self.notebook.add(self.stfmr_frequency_tab"), ui.index('self.notebook.add(self.stfmr_lockin_tab, text="STFMR")'))
        page = inspect.getsource(app.CombinedControlApp.build_stfmr_ui).replace("'", '"')
        for line in ('frequency_page = ttk.Frame(self.stfmr_frequency_tab', 'frequency = ttk.LabelFrame(frequency_page, text="Fixed-field frequency sweep"',
                     'frequency_plot = ttk.LabelFrame(frequency_page,',
                     # what the sweep reads from the FMR tab is in its own box too, and it can be stopped there
                     'variable=self.stfmr_safety_var).grid(row=0, column=0, sticky="w", pady=(0, 6))', '("Comp. V:", self.stfmr_fmr_voltage_limit_var))',
                     'fixed_power_fields = (("P start dBm:", self.stfmr_fmr_power_var), ("P stop dBm:", self.stfmr_fmr_power_stop_var), ("P step dB:", self.stfmr_fmr_power_step_var))',
                     'ttk.Checkbutton(fixed_ticks, text=name, variable=self.stfmr_fmr_sparam_vars[name])',
                     'ttk.Button(frequency_buttons, text="Stop / zero", command=self.stop_stfmr_fmr_scan)'):
            self.assertIn(line, page)
        self.assertNotIn("_arrange_pair_by_width(scans", page)

    def test_the_boxes_are_read_from_p_start_as_the_scan_read_it(self):
        a = fmr_run.bare_app()
        self.assertEqual(a._stfmr_fmr_powers(-10.0), (-10.0,), "a page without the two boxes: P start alone")
        a.stfmr_fmr_power_stop_var, a.stfmr_fmr_power_step_var = fmr_run.Var("-20"), fmr_run.Var("5")
        self.assertEqual(a._stfmr_fmr_powers(-10.0), (-10.0, -15.0, -20.0))
        self.assertEqual(a._stfmr_fmr_power_settings((-10.0, -15.0, -20.0)),
                         {"pna_powers_dbm": [-10.0, -15.0, -20.0], "pna_power_stop_dbm": "-20", "pna_power_step_db": "5"})

    def test_a_scan_without_a_list_keeps_its_one_power(self):
        a = fmr_run.bare_app()
        a.stfmr_fmr_frequencies, a.stfmr_fmr_frequency_index, a.stfmr_fmr_power_dbm = [5e9, 6e9], 1, -7.0
        self.assertEqual(a._stfmr_fmr_pass_power(), -7.0)
        a.stfmr_fmr_powers = [-10.0]                      # a list of another scan
        self.assertEqual(a._stfmr_fmr_pass_power(), -7.0)
        a.stfmr_fmr_powers = [-10.0, -20.0]
        self.assertEqual(a._stfmr_fmr_pass_power(), -20.0)


class TwoPlots(unittest.TestCase):
    """User, 2026-12-10: "default two figure for S vs magnetic field: S11 and S21; S22 and S12"."""

    def draw(self, selected, port="Port 2"):
        a = fmr_run.bare_app()
        a.stfmr_fmr_port_var = fmr_run.Var(port)
        first, second = a.stfmr_fmr_canvas, a.stfmr_fmr_port2_canvas = mock.Mock(), mock.Mock()
        for canvas in (first, second):
            canvas.winfo_width.return_value, canvas.winfo_height.return_value = 600, 400
        a.stfmr_fmr_selected = selected
        a.stfmr_fmr_rows = [dict(pna_power_dbm=-5.0, pna_frequency_hz=3e9, measured_field_g=float(field), S11=-1.0, S12=-30.0 - field / 100.0, S21=-31.0, S22=-2.0)
                            for field in range(-100, 101, 50)]
        a._redraw_stfmr_fmr_plot()
        def legend(canvas):
            return sorted(str(call.kwargs["text"]).split()[0] for call in canvas.create_text.call_args_list if "GHz" in str(call.kwargs.get("text")))
        def texts(canvas):
            return [str(call.kwargs.get("text")) for call in canvas.create_text.call_args_list]
        return legend(first), legend(second), texts(first), texts(second)

    def test_one_s_parameter_a_plot_by_the_output_port(self):
        """User, 2026-12-10 night: "when I select output as port 2, left part show S12, right show S22. when I select
        output as port 1, left show S21, right show S11"."""
        self.assertEqual(app.FMR_S_PLOTS, {"Port 1": ("S21", "S11"), "Port 2": ("S12", "S22"), "Port 1+2": (("S21", "S12"), ("S11", "S22"))})
        both = self.draw(("S11", "S12", "S21", "S22"), "Port 1+2")
        self.assertEqual(both[:2], (["S12", "S21"], ["S11", "S22"]), "Port 1+2: transmission left, reflection right")
        self.assertEqual([app.fmr_s_plot_title(names) for names in app.FMR_S_PLOTS["Port 1+2"]],
                         ["S21, S12 (transmission) vs measured field (G)", "S11, S22 (reflection) vs measured field (G)"])
        self.assertEqual(self.draw(("S22", "S12"))[:2], (["S12"], ["S22"]))
        self.assertEqual(self.draw(("S11", "S21"), "Port 1")[:2], (["S21"], ["S11"]))
        a = fmr_run.bare_app()
        first, second = a.stfmr_fmr_canvas, a.stfmr_fmr_port2_canvas = mock.Mock(), mock.Mock()
        for canvas in (first, second):
            canvas.winfo_width.return_value, canvas.winfo_height.return_value = 600, 400
        a.stfmr_fmr_rows, a.stfmr_fmr_selected = [], ()
        a.stfmr_fmr_port_var = fmr_run.Var("Port 1")
        a.stfmr_fmr_sparam_vars = {name: fmr_run.Var(False) for name in app.STFMR_S_PARAMETERS}
        a._stfmr_fmr_port_changed()
        self.assertEqual([c.master.configure.call_args.kwargs["text"] for c in (first, second)],
                         ["S21 (port 1 drives) vs measured field (G)", "S11 (port 1 drives) vs measured field (G)"])

    def test_a_parameter_not_measured_says_so(self):
        left, right, _, waiting = self.draw(("S12",))
        self.assertEqual((left, right), (["S12"], []))
        self.assertIn("S22 not measured", waiting)

    def test_before_a_scan_both_wait(self):
        a = fmr_run.bare_app()
        first, second = a.stfmr_fmr_canvas, a.stfmr_fmr_port2_canvas = mock.Mock(), mock.Mock()
        for canvas in (first, second):
            canvas.winfo_width.return_value, canvas.winfo_height.return_value = 600, 400
        a.stfmr_fmr_rows, a.stfmr_fmr_selected = [], ("S11", "S21")
        a._redraw_stfmr_fmr_plot()
        for canvas in (first, second):
            self.assertIn("Shown once an FMR scan starts", [str(c.kwargs.get("text")) for c in canvas.create_text.call_args_list])

    def test_both_are_saved(self):
        source = inspect.getsource(app.CombinedControlApp._end_stfmr_fmr_run).replace('"', "'")
        self.assertIn("(('plot', self.__dict__.get(canvas)),) + ((('plot_right', self.__dict__.get('stfmr_fmr_port2_canvas')),) if kind == 'fmr' else ())", source)
        saved = inspect.getsource(app.CombinedControlApp.save_stfmr_fmr_results).replace('"', "'")
        self.assertIn("self.save_plot_canvas_snapshot(self.stfmr_fmr_port2_canvas, png_path.with_name(png_path.stem + '_plot_right.png'))", saved)


class ThePlot(unittest.TestCase):
    """One curve for each (power, frequency, S-parameter); the power is in the legend when there is more than one."""

    def draw(self, rows):
        a = fmr_run.bare_app()
        canvas = a.stfmr_fmr_canvas = mock.Mock()
        canvas.winfo_width.return_value, canvas.winfo_height.return_value = 900, 400
        a.stfmr_fmr_rows, a.stfmr_fmr_selected = rows, ("S21",)
        a.stfmr_fmr_port_var = fmr_run.Var("Port 1")  # S21 is the left plot of Port 1
        a._redraw_stfmr_fmr_plot()
        lines = [call.args for call in canvas.create_line.call_args_list if len(call.args) > 4]
        legend = [call.kwargs["text"] for call in canvas.create_text.call_args_list if "GHz" in str(call.kwargs.get("text"))]
        return lines, legend

    @staticmethod
    def row(power, frequency, field, value):
        return {"pna_power_dbm": power, "pna_frequency_hz": frequency, "measured_field_g": field, "S21": value}

    def test_two_powers_are_two_curves(self):
        rows = [self.row(power, frequency, field, power + field / 100.0)
                for power in (-10.0, -20.0) for frequency in (5e9, 6e9) for field in (0.0, 100.0, 200.0)]
        lines, legend = self.draw(rows)
        self.assertEqual(len(lines), 4)
        self.assertEqual([len(line) for line in lines], [6] * 4, "three points each: no curve joins two powers")
        self.assertEqual(legend, ["S21 5 GHz -10 dBm", "S21 6 GHz -10 dBm", "S21 5 GHz -20 dBm", "S21 6 GHz -20 dBm"])

    def test_one_power_is_drawn_as_before(self):
        rows = [self.row(-10.0, frequency, field, field / 100.0) for frequency in (5e9, 6e9) for field in (0.0, 100.0, 200.0)]
        lines, legend = self.draw(rows)
        self.assertEqual(len(lines), 2)
        self.assertEqual(legend, ["S21 5 GHz", "S21 6 GHz"])

    def test_rows_without_a_power_are_still_drawn(self):
        rows = [{"pna_frequency_hz": 5e9, "measured_field_g": field, "S21": field / 100.0} for field in (0.0, 100.0, 200.0)]
        lines, legend = self.draw(rows)
        self.assertEqual((len(lines), legend), (1, ["S21 5 GHz"]))


class TheFrequencyPlot(unittest.TestCase):
    def draw(self, rows):
        a = fmr_run.bare_app()
        canvas = a.stfmr_frequency_canvas = mock.Mock()
        canvas.winfo_width.return_value, canvas.winfo_height.return_value = 900, 400
        a.stfmr_frequency_rows, a.stfmr_frequency_selected = rows, ("S21",)
        a._redraw_stfmr_frequency_plot()
        lines = [call.args for call in canvas.create_line.call_args_list if len(call.args) > 4]
        legend = [call.kwargs["text"] for call in canvas.create_text.call_args_list if str(call.kwargs.get("text", "")).startswith("S21")]
        return lines, legend

    def test_one_curve_for_each_power(self):
        rows = [{"pna_power_dbm": power, "pna_frequency_hz": frequency, "S21": power + frequency / 1e10}
                for power in (-10.0, -5.0) for frequency in (5e9, 6e9, 7e9)]
        lines, legend = self.draw(rows)
        self.assertEqual([len(line) for line in lines], [6, 6])
        self.assertEqual(legend, ["S21 -10 dBm", "S21 -5 dBm"])
        lines, legend = self.draw(rows[:3])
        self.assertEqual(([len(line) for line in lines], legend), ([6], ["S21"]), "one power: as before")


class Pna(fmr_run.Pna):
    def configure_cw(self, frequency_hz, selected, power_dbm):
        self.log.append(("pna", "configure", frequency_hz, power_dbm))
        return {1: power_dbm}


class SteppedScan(fmr_run.FmrRun):
    def make_sweep(self, stop="-20", step="5"):
        a = self.make()
        a.stfmr_controllers["vna"] = Pna(a.log)
        a.stfmr_fmr_power_stop_var, a.stfmr_fmr_power_step_var = fmr_run.Var(stop), fmr_run.Var(step)
        return a

    def test_the_whole_sweep_runs_at_each_power(self):
        a = self.make_sweep()
        self.drive(a, a.start_stfmr_fmr_scan)
        self.error.assert_not_called()
        question = self.confirm.call_args.args[1]
        self.assertIn("PNA: 5 → 6 GHz, 2 frequencies\nPNA stimulus power: -10, -15, -20 dBm (3 powers); the whole f × A sweep runs at each, in this order\n", question)
        # The PNA is set before each field sweep, every frequency at the first power first.
        configured = [entry[2:] for entry in a.log if entry[:2] == ("pna", "configure")]
        self.assertEqual(configured, [(5e9, -10.0), (6e9, -10.0), (5e9, -15.0), (6e9, -15.0), (5e9, -20.0), (6e9, -20.0)])
        # The rows: 3 powers x 2 frequencies x 3 currents, each with its power; the columns are the ones they were.
        table = self.rows(self.folder)
        self.assertEqual(tuple(table[0]), a._stfmr_fmr_csv_fields())
        rows = [dict(zip(table[0], row)) for row in table[1:]]
        self.assertEqual([row["index"] for row in rows], [str(n) for n in range(1, 19)])
        self.assertEqual([(float(row["pna_frequency_hz"]), float(row["pna_power_dbm"])) for row in rows],
                         [pair for pair in configured for _current in range(3)])
        self.assertEqual([float(row["current_setpoint_a"]) for row in rows], [-0.5, 0.0, 0.5] * 6)
        self.assertEqual({row["pna_actual_power_dbm"] for row in rows if float(row["pna_power_dbm"]) == -15.0}, {"port1=-15"})
        # The log: the settings hold the list beside pna_power_dbm (P start); every sweep's entry has its power.
        events = self.events(self.folder)
        self.assertEqual([e["event"] for e in events],
                         ["run_prepared", "scan_started"] + (["pna_configured"] + ["point_saved"] * 3) * 6 + ["outputs_zeroed", "run_finished"])
        settings = events[0]["settings"]
        self.assertEqual((settings["pna_power_dbm"], settings["pna_powers_dbm"], settings["pna_power_stop_dbm"], settings["pna_power_step_db"]),
                         (-10.0, [-10.0, -15.0, -20.0], "-20", "5"))
        self.assertEqual((settings["pna_frequencies_hz"], settings["total_points"]), ([5e9, 6e9], 18))
        self.assertEqual([(e["power_dbm"], e["frequency_hz"]) for e in events if e["event"] == "pna_configured"], [tuple(reversed(pair)) for pair in configured])
        end = events[-1]
        self.assertEqual((end["outcome"], end["points_saved"]), ("completed", 18))
        self.assertEqual(end["status"], "Completed; 4886 and RF zeroed; 18 points saved")
        # The 4886 is zeroed and off after every field sweep, before the PNA is set for the next one.
        calls = fmr_run.sent(a)
        for index, entry in enumerate(calls):
            if entry[:2] == ("pna", "configure") and index:
                self.assertEqual(calls[index - 2:index], [("4886", "CURR 0.000000"), ("4886", "OUTP OFF")])
        self.assertEqual(calls[-1], ("pna", "rf_off"))

    def test_one_power_is_the_scan_it_was(self):
        a = self.make_sweep(stop="-10")
        self.drive(a, a.start_stfmr_fmr_scan)
        self.error.assert_not_called()
        self.assertIn("2 frequencies\nPNA stimulus power: -10 dBm\nCurrent:", self.confirm.call_args.args[1])
        self.assertEqual([entry[2:] for entry in a.log if entry[:2] == ("pna", "configure")], [(5e9, -10.0), (6e9, -10.0)])
        events = self.events(self.folder)
        self.assertEqual(events[0]["settings"]["pna_powers_dbm"], [-10.0])
        self.assertEqual(events[-1]["points_saved"], 6)

    def test_a_wrong_box_starts_nothing(self):
        for stop, step, text in (("1", "5", "must not exceed 0 dBm"), ("-20", "0", "P step dB must be greater than 0 dB"), ("", "5", "must be numbers")):
            with self.subTest(stop=stop, step=step):
                a = self.make_sweep(stop=stop, step=step)
                self.error.reset_mock()
                self.drive(a, a.start_stfmr_fmr_scan)
                self.assertIn(text, self.error.call_args.args[1])
                self.assertFalse(fmr_run.sent(a), "nothing was sent")
                self.assertFalse(a.stfmr_fmr_running)
        self.confirm.assert_not_called()

    def test_stop_ends_the_scan_in_the_first_power(self):
        a = self.make_sweep()
        a.stfmr_controllers["vna"].on_read[2] = a.stfmr_fmr_stop_event.set
        self.drive(a, a.start_stfmr_fmr_scan)
        self.assertEqual([entry[2:] for entry in a.log if entry[:2] == ("pna", "configure")], [(5e9, -10.0)], "no further power")
        end = self.events(self.folder)[-1]
        self.assertEqual(end["outcome"], "stopped")
        self.assertEqual(end["outputs"], {"4886": "zeroed", "PNA RF": "zeroed"})


class FixedFieldSweep(fmr_run.FmrRun):
    """User, 2026-12-10: "the P start end step should also be added into fixed-field sweep"."""

    def run_sweep(self, stop, step="5"):
        a = self.make()
        a.stfmr_controllers["vna"] = Pna(a.log)
        a.stfmr_fmr_power_stop_var, a.stfmr_fmr_power_step_var = fmr_run.Var(stop), fmr_run.Var(step)
        self.drive(a, a.start_stfmr_frequency_scan)
        return a

    def test_the_frequencies_are_measured_at_each_power_at_one_field(self):
        a = self.run_sweep("-20")
        self.error.assert_not_called()
        self.assertIn("3 points\nPNA stimulus power: -10, -15, -20 dBm (3 powers); the whole frequency sweep runs at each, in this order\n",
                      self.confirm.call_args.args[1])
        configured = [entry[2:] for entry in a.log if entry[:2] == ("pna", "configure")]
        self.assertEqual(configured, [(frequency, power) for power in (-10.0, -15.0, -20.0) for frequency in (5e9, 6e9, 7e9)])
        table = self.rows(self.folder)
        rows = [dict(zip(table[0], row)) for row in table[1:]]
        self.assertEqual([(float(row["pna_frequency_hz"]), float(row["pna_power_dbm"])) for row in rows], configured)
        self.assertEqual([row["index"] for row in rows], [str(n) for n in range(1, 10)])
        self.assertEqual(len({row["current_setpoint_a"] for row in rows}), 1, "the field is set once, for all powers")
        events = self.events(self.folder)
        settings = events[0]["settings"]
        self.assertEqual((settings["pna_power_dbm"], settings["pna_powers_dbm"], settings["pna_frequencies_hz"]), (-10.0, [-10.0, -15.0, -20.0], [5e9, 6e9, 7e9]))
        self.assertEqual(next(e for e in events if e["event"] == "scan_started")["total_points"], 9)
        self.assertEqual((events[-1]["outcome"], events[-1]["points_saved"]), ("completed", 9))
        self.assertEqual(fmr_run.sent(a)[-1], ("pna", "rf_off"))

    def test_one_power_is_the_sweep_it_was(self):
        a = self.run_sweep("-10")
        self.error.assert_not_called()
        self.assertIn("3 points\nPNA stimulus power: -10 dBm\nS-parameters:", self.confirm.call_args.args[1])
        self.assertEqual([entry[2:] for entry in a.log if entry[:2] == ("pna", "configure")], [(5e9, -10.0), (6e9, -10.0), (7e9, -10.0)])
        self.assertEqual(self.events(self.folder)[-1]["points_saved"], 3)

    def test_a_wrong_box_starts_nothing(self):
        a = self.run_sweep("1")
        self.assertIn("must not exceed 0 dBm", self.error.call_args.args[1])
        self.assertFalse(fmr_run.sent(a))
        self.confirm.assert_not_called()


class ContinuousScan(continuous.ContinuousSweep):
    def test_port_1_plus_2_sweeps_each_frequency_twice_port_1_first(self):
        """User, 2026-12-18: "add a Port1+2 mode which first use port 1 to output to get data and then port 2."."""
        a, _controller, fake = self.make_ls()
        configured = []

        def configure_cw(frequency_hz, selected, power_dbm):
            configured.append((frequency_hz, tuple(selected)))
            return {int(selected[0][2]): power_dbm}
        a.stfmr_controllers["vna"].configure_cw = configure_cw
        a.stfmr_fmr_port_var = fmr_run.Var("Port 1+2")
        a._stfmr_fmr_inputs = lambda: (("S11", "S12", "S21", "S22"), [5e9, 6e9], -10.0, [-0.5, 0.0, 0.5], 5.0, 0.2, 0.0)
        self.run_scan(a)
        self.error.assert_not_called()
        self.assertIn("Output port 1+2: each frequency is swept twice, first with port 1 driving (S11, S21), then with port 2 (S12, S22)\n", self.confirm.call_args.args[1])
        self.assertEqual(configured, [(5e9, ("S11", "S21")), (5e9, ("S12", "S22")), (6e9, ("S11", "S21")), (6e9, ("S12", "S22"))])
        self.assertEqual(fake.sent(), ["RATE 5.0000", "SETI -0.500", "RATE 0.2000", "SETI 0.500", "SETI -0.500", "SETI 0.500", "SETI -0.500", "RATE 5.0000", "SETI 0.000"])
        _header, rows = self.table()
        for frequency in (5e9, 6e9):
            sweep = [row for row in rows if float(row["pna_frequency_hz"]) == frequency]
            first = [row for row in sweep if not math.isnan(float(row["S21"]))]
            second = [row for row in sweep if not math.isnan(float(row["S12"]))]
            self.assertTrue(len(first) >= 5 and len(second) >= 5 and len(first) + len(second) == len(sweep))
            self.assertLess(max(int(row["index"]) for row in first), min(int(row["index"]) for row in second), "port 1's sweep first")
            self.assertTrue(all(math.isnan(float(row["S12"])) and math.isnan(float(row["S22"])) and not math.isnan(float(row["S11"])) for row in first))
            self.assertTrue(all(math.isnan(float(row["S21"])) and math.isnan(float(row["S11"])) and not math.isnan(float(row["S22"])) for row in second))
            self.assertEqual({row["pna_actual_power_dbm"] for row in first} | {row["pna_actual_power_dbm"] for row in second}, {"port1=-10", "port2=-10"})
        events = self.events(self.folder)
        self.assertEqual(events[0]["settings"]["sweep_s_parameters"], [["S11", "S21"], ["S12", "S22"]])
        self.assertEqual([e["s_parameters"] for e in events if e["event"] == "sweep_saved"], [["S11", "S21"], ["S12", "S22"]] * 2)

    def test_one_ramp_for_each_frequency_at_each_power(self):
        a, _controller, fake = self.make_ls()

        def configure_cw(frequency_hz, selected, power_dbm):      # the harness's PNA, with the power in its log entry
            a.log.append(("pna", "configure", frequency_hz, power_dbm))
            return {1: power_dbm}
        a.stfmr_controllers["vna"].configure_cw = configure_cw
        a.stfmr_fmr_power_stop_var, a.stfmr_fmr_power_step_var = fmr_run.Var("-20"), fmr_run.Var("10")
        self.run_scan(a)
        self.error.assert_not_called()
        question = self.confirm.call_args.args[1]
        self.assertIn("PNA stimulus power: -10, -20 dBm (2 powers); the whole f × A sweep runs at each, in this order\n", question)
        configured = [entry[2:] for entry in a.log if entry[:2] == ("pna", "configure")]
        self.assertEqual(configured, [(5e9, -10.0), (6e9, -10.0), (5e9, -20.0), (6e9, -20.0)])
        # The four sweeps alternate in direction (user, 2026-12-18); after an even number the supply is at Start A.
        self.assertEqual(fake.sent(), ["RATE 5.0000", "SETI -0.500", "RATE 0.2000", "SETI 0.500", "SETI -0.500", "SETI 0.500", "SETI -0.500", "RATE 5.0000", "SETI 0.000"])
        header, rows = self.table()
        self.assertEqual(header[:len(a._stfmr_fmr_csv_fields())], list(a._stfmr_fmr_csv_fields()))
        # Every reading has the power of its own sweep, and the four sweeps follow one another in the file.
        order = list(dict.fromkeys((float(row["pna_frequency_hz"]), float(row["pna_power_dbm"])) for row in rows))
        self.assertEqual(order, configured)
        for frequency, power in configured:
            sweep = [row for row in rows if (float(row["pna_frequency_hz"]), float(row["pna_power_dbm"])) == (frequency, power)]
            fields = [float(row["measured_field_g"]) for row in sweep]
            self.assertGreaterEqual(len(sweep), 5)
            self.assertIn(fields, (sorted(fields), sorted(fields, reverse=True)), "one ramp, one way")
            self.assertEqual(fields[0] < fields[-1], configured.index((frequency, power)) % 2 == 0, "every second sweep runs back")
            self.assertEqual({row["pna_actual_power_dbm"] for row in sweep}, {f"port1={power:g}"})
        events = self.events(self.folder)
        self.assertEqual([e["event"] for e in events], ["run_prepared", "scan_started"] + ["sweep_saved"] * 4 + ["outputs_zeroed", "run_finished"])
        self.assertEqual([(e["frequency_hz"], e["power_dbm"]) for e in events if e["event"] == "sweep_saved"], configured)
        settings = events[0]["settings"]
        self.assertEqual((settings["pna_power_dbm"], settings["pna_powers_dbm"]), (-10.0, [-10.0, -20.0]))
        self.assertEqual(settings["total_points"], 4 * round(5.0 / app.STFMR_FMR_CONTINUOUS_POINT_S))
        self.assertTrue(math.isclose(settings["estimated_s"], 4 * (5.0 + app.STFMR_FMR_CONTINUOUS_OVERHEAD_S) + (0.5 + 0.5) / 5.0), "no ramp back between two sweeps")


class TimeLeft(continuous.ContinuousSweep):
    """User, 2026-12-10: "add the remain time here and update it in situ pls" (the continuous sweep's status line,
    "4 GHz: -110 G; 4335 readings saved")."""

    def state(self, estimated):
        a = fmr_run.bare_app()
        a.stfmr_fmr_continuous = dict(rate_a_s=0.2, pending=app.queue.SimpleQueue(), error=None, after_id=None)
        if estimated is not None:
            a.stfmr_fmr_continuous["estimated_s"] = estimated
        a.stfmr_fmr_rows, a.stfmr_fmr_recorder, a.stfmr_fmr_progress = [], mock.Mock(), None
        a.stfmr_fmr_currents, a.stfmr_fmr_power_dbm, a.stfmr_fmr_planned_points = [-0.5, 0.5], -10.0, 100
        a.stfmr_fmr_status_var, a.stfmr_gauss_field_var, a.stfmr_scan_supply_name = fmr_run.Var(), fmr_run.Var(), "LS648"
        a._set_stfmr_progress = lambda *args: None
        a._redraw_stfmr_fmr_plot = lambda: None
        return a

    def reading(self, a, field):
        a.stfmr_fmr_continuous["pending"].put((0.0, 4e9, {1: -10.0}, 0.1, {"field": field, "unit": "G", "unit_code": 1}, {"S21": (-20.0, 0.1, 0.2)}))

    def test_the_status_line_counts_down(self):
        a = self.state(estimated=800.0)
        with mock.patch.object(app.time, "monotonic", return_value=1000.0):
            a.stfmr_fmr_started = 1000.0 - 49.5
            self.reading(a, -110.0)
            a._stfmr_fmr_continuous_drain()
            self.assertEqual(a.stfmr_fmr_status_var.get(), "4 GHz: -110 G; 1 readings; 12 min 31 s left")
            a.stfmr_fmr_started = 1000.0 - 795.0
            self.reading(a, -100.0)
            a._stfmr_fmr_continuous_drain()
            self.assertEqual(a.stfmr_fmr_status_var.get(), "4 GHz: -100 G; 2 readings; 5 s left")
            self.assertLessEqual(len("12 GHz: -12345.6 G; 99999 readings; 59 min 59 s left"), 52)
            a.stfmr_fmr_started = 1000.0 - 900.0          # later than expected: 0 s, never a negative time
            self.reading(a, -90.0)
            a._stfmr_fmr_continuous_drain()
            self.assertTrue(a.stfmr_fmr_status_var.get().endswith("3 readings; 0 s left"))

    def test_the_bar_follows_the_sweeps_and_the_supply_not_the_number_of_readings(self):
        """User, 2026-12-18, a screenshot of one 8 GHz sweep, -20 to 20 A at 0.05 A/s: "24 s left" with the bar at a third
        (7671 readings saved of the 20000 counted at 25 a second)."""
        a = self.state(estimated=800.0)
        a.stfmr_fmr_started, a.stfmr_fmr_planned_points = 0.0, 20000
        a.stfmr_fmr_frequencies, a.stfmr_fmr_frequency_index, a.stfmr_fmr_currents = [8e9, 9e9], 0, [-20.0, 20.0]
        bar = []
        a._set_stfmr_progress = lambda _progress, done, total: bar.append(done / total)

        def read(current):
            a.stfmr_fmr_continuous["pending"].put((0.0, 8e9, {1: -10.0}, current, {"field": 0.0, "unit": "G", "unit_code": 1}, {"S21": (-20.0, 0.1, 0.2)}))
            a._stfmr_fmr_continuous_drain()
            return bar[-1]
        a.stfmr_fmr_continuous["to_a"] = 20.0
        self.assertEqual([read(current) for current in (-20.0, 0.0, 19.0, 18.0, 20.0)], [0.0, 0.25, 0.488, 0.488, 0.5], "half a scan after the first of two sweeps; never back")
        a.stfmr_fmr_frequency_index, a.stfmr_fmr_continuous["to_a"] = 1, -20.0   # the second sweep runs back
        self.assertEqual([read(current) for current in (20.0, 10.0, math.nan, -20.0)], [0.5, 0.625, 0.625, 1.0], "a reading without the supply's current keeps the bar")

    def test_a_scan_state_without_an_estimate_shows_the_line_as_before(self):
        a = self.state(estimated=None)
        a.stfmr_fmr_started = 0.0
        self.reading(a, -110.0)
        a._stfmr_fmr_continuous_drain()
        self.assertEqual(a.stfmr_fmr_status_var.get(), "4 GHz: -110 G; 1 readings saved")

    def test_the_estimate_follows_the_time_the_sweeps_really_took(self):
        source = inspect.getsource(app.CombinedControlApp._stfmr_fmr_continuous_done)
        self.assertIn('state["estimated_s"] = (time.monotonic() - self.stfmr_fmr_started) * len(self.stfmr_fmr_frequencies) / self.stfmr_fmr_frequency_index', source)
        self.assertIn("estimated_s=estimated", inspect.getsource(app.CombinedControlApp._start_stfmr_fmr_continuous_scan))


if __name__ == "__main__":
    unittest.main()
