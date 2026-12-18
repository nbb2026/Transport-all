"""The FMR tab's "IF BW Hz" box (user, 2026-12-18: "add the IF bandwidth box to Transport_FMR").

It opens with 100 (user: "default 100Hz pls"); empty = the PNA keeps its own IF bandwidth and is sent nothing new.  What is sent is checked on the stand-in PNA session
of test_fmr_pna_cal; nothing has been tried on the PNA itself.  No Tk window opens."""
import inspect
import types
import unittest

from test_ppms_motor_debug import app
import test_fmr_pna_cal as cal


class Instrument(cal.Instrument):
    def __init__(self, band=10000.0, steps=None, band_off=False, **options):
        super().__init__(**options)
        self.band, self.steps, self.band_off = band, steps, band_off   # steps: the bandwidths this PNA has; band_off: setting it switches correction off

    def write(self, command):
        if command.startswith("SENS1:BAND "):
            self.commands.append(command)
            value = float(command.split()[1])
            self.band = min(self.steps, key=lambda step: abs(step - value)) if self.steps else value
            self.correction = self.correction and not self.band_off
            return
        super().write(command)
        if command.startswith("SENS1:CORR:CSET:ACT ") and command.endswith(",1"):
            self.band = 10000.0   # the set's own stimulus

    def query(self, command):
        if command == "SENS1:BAND?":
            self.commands.append(command)
            return f"{self.band:+.11E}"
        return super().query(command)


def controller(wanted, **options):
    lines = []
    pna = app.STFMRPNAFMRController(lines.append)
    pna.instrument = Instrument(**options)
    pna.if_bandwidth_hz = wanted
    return pna, pna.instrument, lines


class Var:
    def __init__(self, text):
        self.text = text

    def get(self):
        return self.text


def typed(text):
    a = object.__new__(app.CombinedControlApp)
    a.stfmr_controllers = {"vna": types.SimpleNamespace()}
    a.stfmr_fmr_if_bandwidth_var = Var(text)
    return a, a.stfmr_controllers["vna"]


class WhatThePnaIsSent(unittest.TestCase):
    def test_an_empty_box_sends_nothing(self):
        pna, fake, lines = controller(None)
        app.fmr_set_if_bandwidth(pna)
        app.fmr_set_if_bandwidth(pna, "TFMR_3GHz")
        self.assertEqual((fake.commands, lines), ([], []))

    def test_it_is_written_read_back_and_said_once(self):
        pna, fake, lines = controller(1000.0)
        app.fmr_set_if_bandwidth(pna)
        self.assertEqual(fake.commands, ["SENS1:BAND?", "SENS1:BAND 1000", "SENS1:BAND?", "SYST:ERR?"])
        self.assertEqual(lines, ["PNA: IF bandwidth 1000 Hz"])
        del fake.commands[:]
        app.fmr_set_if_bandwidth(pna)
        self.assertEqual((fake.commands, len(lines)), (["SENS1:BAND?"], 1), "already there: asked only, said once")

    def test_the_pnas_nearest_step_is_taken_and_logged(self):
        pna, fake, lines = controller(1234.0, steps=(100.0, 1000.0, 10000.0))
        app.fmr_set_if_bandwidth(pna)
        self.assertEqual(fake.band, 1000.0)
        self.assertEqual(lines, ["PNA: IF bandwidth 1000 Hz (the PNA's step for the 1234 Hz typed)"])
        del fake.commands[:]
        app.fmr_set_if_bandwidth(pna)
        self.assertEqual((fake.commands, len(lines)), (["SENS1:BAND?"], 1), "not written again at every frequency")

    def test_a_refused_bandwidth_stops_the_set_up(self):
        pna, fake, _lines = controller(1e9)
        fake.errors.append('-222,"Data out of range"')
        with self.assertRaisesRegex(RuntimeError, r"refused the IF bandwidth 1e\+09 Hz \(-222.*empty the box"):
            app.fmr_set_if_bandwidth(pna)

    def test_a_cal_set_chosen_with_its_stimulus_gets_the_bandwidth_again(self):
        pna, fake, _lines = controller(1000.0, sets={"TFMR_3GHz"}, on_at="stimulus")
        pna.measurements = {}
        app.fmr_set_if_bandwidth(pna)
        name = app.fmr_apply_cal_set(pna, 3e9, -5.0, (1,))
        self.assertEqual((name, fake.band), ("TFMR_3GHz", 10000.0), "the set brought its own back")
        app.fmr_set_if_bandwidth(pna, name)
        self.assertEqual((fake.band, fake.correction), (1000.0, True))
        self.assertEqual(fake.commands[-5:], ["SENS1:BAND?", "SENS1:BAND 1000", "SENS1:BAND?", "SYST:ERR?", "SENS1:CORR:STAT?"])

    def test_a_calibration_the_bandwidth_switches_off_stops_the_scan(self):
        pna, fake, _lines = controller(1000.0, sets={"TFMR_3GHz"}, on_at="stimulus", band_off=True)
        pna.measurements = {}
        name = app.fmr_apply_cal_set(pna, 3e9, -5.0, (1,))
        with self.assertRaisesRegex(RuntimeError, "switched the calibration TFMR_3GHz off when the IF bandwidth was set to 1000 Hz"):
            app.fmr_set_if_bandwidth(pna, name)

    def test_the_cw_set_up_sets_it_before_and_after_the_cal_set_and_before_rf_on(self):
        made = inspect.getsource(app.STFMRPNAFMRController.configure_cw).replace("'", '"')
        first, second, rf = made.index("fmr_set_if_bandwidth(self)"), made.index("fmr_set_if_bandwidth(self, fmr_apply_cal_set(self, frequency, power, source_ports))"), made.index('self._write("OUTP ON")')
        self.assertTrue(first < second < rf)


class TheBox(unittest.TestCase):
    def test_empty_keeps_the_pnas_own(self):
        a, vna = typed("  ")
        self.assertIsNone(a._fmr_if_bandwidth_input())
        self.assertIsNone(vna.if_bandwidth_hz)

    def test_a_number_goes_to_the_pna_controller(self):
        a, vna = typed("1e3")
        self.assertEqual(a._fmr_if_bandwidth_input(), 1000.0)
        self.assertEqual(vna.if_bandwidth_hz, 1000.0)
        a.stfmr_fmr_if_bandwidth_var = Var("")
        a._fmr_if_bandwidth_input()
        self.assertIsNone(vna.if_bandwidth_hz, "emptied again: the PNA's own again")

    def test_what_is_not_a_bandwidth_is_refused(self):
        for text, said in (("abc", 'IF BW Hz: "abc" is not a number'), ("0", "must be above 0"), ("-10", "must be above 0"), ("inf", "must be above 0"), ("nan", "must be above 0")):
            a, vna = typed(text)
            with self.assertRaisesRegex(ValueError, said):
                a._fmr_if_bandwidth_input()
            self.assertFalse(hasattr(vna, "if_bandwidth_hz"))

    def test_it_opens_with_100_hz_under_the_s_parameter_ticks(self):
        """User, 2026-12-18: "default 100Hz pls"."""
        made = inspect.getsource(app.CombinedControlApp).replace("'", '"')
        self.assertIn('self.stfmr_fmr_if_bandwidth_var = tk.StringVar(value="100")', made)
        # Under the S-parameter ticks, inside their columns: in their row it was too wide for the 1101 px window (bd66898).
        self.assertIn('ttk.Label(scan_controls, text="IF BW Hz:").grid(row=1, column=0', made)
        self.assertIn("ttk.Entry(scan_controls, textvariable=self.stfmr_fmr_if_bandwidth_var, width=7).grid(row=1, column=1, columnspan=2", made)
        self.assertIn('scan_controls.columnconfigure(8, weight=1)', made)

    def test_both_scans_and_the_calibration_read_it_and_the_settings_have_it(self):
        for method in (app.CombinedControlApp._stfmr_fmr_inputs, app.CombinedControlApp._stfmr_frequency_inputs, app.CombinedControlApp._fmr_cal_inputs):
            self.assertIn("self._fmr_if_bandwidth_input()", inspect.getsource(method), method.__name__)
        a, vna = typed("300")
        a._fmr_if_bandwidth_input()
        a.stfmr_resource_vars, a.stfmr_safety_var = {}, Var(True)
        a._stfmr_supply_label = lambda: "LS648"
        self.assertEqual(a._stfmr_fmr_settings("fmr", ("S21",), [3e9], -5.0, 5.0)["pna_if_bandwidth_hz"], 300.0)


if __name__ == "__main__":
    unittest.main()
