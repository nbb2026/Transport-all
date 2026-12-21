"""The scans of the Magnon tabs (Transport_PPMS_Magnon), end to end on a
simulated PPMS: the real MagnonPanel on stand-in widgets runs each scan
through its own Start, its worker thread and its finish (see
magnon_test_support).  What is checked for every scan: the PPMS field
commands in order (target, the Rate Oe/s box, Linear, Driven; then the same
field Persistent before the field's point is measured), the angles
the rotator is turned to, the CSV rows (the PPMS field readback in
measured_field_g, the rotator angle in the stage columns), the end of the
scan (6221 off; the field to 0 Oe Persistent only when the scan had set it),
the final status line, and that the PPMS tab was held busy from Start to the
finish.  Then Stop during a field ramp and during a rotator move, and what
Start refuses.  Offline: no window, no PPMS, nothing connected."""
import threading
import json
import unittest
from unittest.mock import patch

import magnon_test_support as support
from magnon_test_support import app, DRIVEN, LINEAR, PERSISTENT, ZERO_COMMAND, type_states

OFF = [("6221", "off"), ("6221", "OUTP?")]
ZERO = ("field", *ZERO_COMMAND)
MULTIPYVU = "MultiPyVu"


def setUpModule():
    support.install_guards()


def tearDownModule():
    support.remove_guards()


def field(target, rate=50.0):
    """A field the scan reached: Driven, then Persistent at the same field, with nothing in between."""
    return ("field", float(target), rate, LINEAR, DRIVEN, "then Persistent")


def fold_persistent(calls):
    """A Driven command followed at once by Persistent at the same field and rate, as one entry (see field)."""
    folded = []
    for call in calls:
        if (folded and call[0] == "field" and len(call) == 5 and call[4] == PERSISTENT
                and folded[-1][:4] == call[:4] and folded[-1][4:] == (DRIVEN,)):
            folded[-1] = (*folded[-1], "then Persistent")
        else:
            folded.append(call)
    return folded


def points(*targets, rate=50.0):
    """The PPMS commands of fields a scan reached: each Driven, then Persistent at the same field before the page
    measures (user, 2026-12-07: "when use the PPMS magnet, after it reach the setting field, pls change from driven
    to persistent")."""
    return [(float(target), rate, LINEAR, mode) for target in targets for mode in (DRIVEN, PERSISTENT)]


def driven(*targets, rate=50.0):
    """AHE's field commands: Driven only, measured in Driven (user, 2026-12-08: "in the AHE scan field ..., the field no
    need to change to persistent during the scan. after the scan finished change it into persistent is okay.")."""
    return [(float(target), rate, LINEAR, DRIVEN) for target in targets]


def ahe_field(target, rate=50.0):
    return ("field", float(target), rate, LINEAR, DRIVEN)


def persistent_at_end(target, rate=50.0):
    """The one command at the end of an AHE scan: Persistent where the field was last sent."""
    return (float(target), rate, LINEAR, PERSISTENT)


def sequence(h):
    """The scan's calls in order, without the rotator's single steps: a field command with its four arguments, the
    angle of a move and where it ended, the 6221's current when it is set, the kind of a lock-in read."""
    calls = []
    for entry in h.log:
        if entry[0] == "ppms":
            calls.append(("field", *entry[2:6]))
        elif entry[0] == "stage":
            calls.append(entry[:3])
        elif entry[0] == "6221" and entry[1] in ("on", "current"):
            calls.append(entry[:3])
        elif entry[0] != "rotator":
            calls.append(entry[:2])
    return fold_persistent(calls)


class Scans(support.MagnonEndToEnd):
    def assert_nothing_else_was_used(self, h):
        """One PPMS connection (the PPMS tab's), and no KEPCO."""
        self.assertEqual(h.kepco_calls, [])
        self.assertIs(h.panel.rte_controllers["kepco"].connected, False)
        self.assertIs(h.panel.ppms_environment_controller.connected, False, "the page's own PPMS object is never connected")
        self.assertIsNone(h.panel.ppms_environment_controller.active)

    def assert_field_left_persistent(self, h, status, ahe_end=None):
        # SHHV (user, 2026-12-07): "no need to do this!" (0 Oe at a completed scan's end); "just make it remains persistent
        # at current field": the 6221 off and read back, and no field command at the end.  AHE (ahe_end): its one field
        # command after the 6221 is off, Persistent where the field was last sent.
        self.assertEqual(sequence(h)[-3:] if ahe_end else sequence(h)[-2:], OFF + ([("field", *ahe_end)] if ahe_end else []))
        self.assertNotIn(ZERO_COMMAND, h.remote.commands)
        self.assertEqual(h.remote.status(), "Persistent", "the last field stays Persistent")
        self.assertEqual(h.panel.ppms_field_scan_status_var.get(), status)
        events = self.events(h)
        self.assertEqual(events[-1]["event"], "run_finished")
        self.assertEqual(events[-1]["outputs"], {"6221": "zeroed", "kepco": "left as it was"})
        self.assertFalse(h.panel.ppms_field_scan_running)
        self.assert_held_busy(h)
        self.assert_nothing_else_was_used(h)

    def assert_field_zeroed_at_the_end(self, h, status, ahe_end=None):
        # Since 2026-12-07 (user: "only the "PPMS to 0 Oe" button will takes field to 0 Oe pls!") a scan's end leaves the field.
        self.assert_field_left_persistent(h, status, ahe_end)

class AngleScans(Scans):
    def test_angle_field_three_fields_with_alternating_sweeps(self):
        h = self.make(mode="Angle+Field", outer="100, 20 100", span=("0", "10", "10"), rate="50")
        self.start(h)
        h.showerror.assert_not_called()
        h.showinfo.assert_not_called()
        self.assertEqual(h.askyesno.call_args.args[0], "SHHV Angle+Field scan")
        self.assertEqual(self.field_commands(h), points(100, 20, 100))
        self.assertEqual(self.moves(h), [0.0, 10.0, 10.0, 0.0, 0.0, 10.0], "the second field's sweep runs back")
        self.assertEqual(sequence(h), [
            ("6221", "on", 1.5), field(100),
            ("stage", "move", 0.0), ("stage", "at", 0.0), ("lockins", "first"), ("stage", "move", 10.0), ("stage", "at", 10.01), ("lockins", "read"),
            field(20),
            ("stage", "move", 10.0), ("stage", "at", 10.01), ("lockins", "read"), ("stage", "move", 0.0), ("stage", "at", 0.01), ("lockins", "read"),
            field(100),
            ("stage", "move", 0.0), ("stage", "at", 0.01), ("lockins", "read"), ("stage", "move", 10.0), ("stage", "at", 10.01), ("lockins", "read"),
            *OFF])
        # The rotator: steps of at most 0.9 degrees, each with the PPMS tab's decel code and the move's final angle.
        first_turn = [entry[2:5] for entry in h.log if entry[0] == "rotator"][:12]
        self.assertEqual(first_turn, [(angle, 0, 10.0) for angle in (0.9, 1.8, 2.7, 3.6, 4.5, 5.4, 6.3, 7.2, 8.1, 9.0, 9.9, 10.0)])
        rows = self.rows(h)
        self.assertEqual([(r["outer_target_field_g"], r["outer_field_index"], r["stage_target_deg"], r["stage_angle_deg"], r["measured_field_g"]) for r in rows],
                         [("100.0", "1", "0.0", "0.0", "100.5"), ("100.0", "1", "10.0", "10.01", "100.5"),
                          ("20.0", "2", "10.0", "10.01", "20.5"), ("20.0", "2", "0.0", "0.01", "20.5"),
                          ("100.0", "3", "0.0", "0.01", "100.5"), ("100.0", "3", "10.0", "10.01", "100.5")],
                         "the field the PPMS read back (0.5 Oe above the target here) and the angle the rotator read back")
        self.assertEqual({(r["module"], r["measurement"], r["scan_mode"], r["loop"]) for r in rows}, {("SHHV", "SHHV-angle", "Angle+Field", "1")})
        self.assertEqual([r["point"] for r in rows], ["1", "2", "1", "2", "1", "2"])
        self.assertEqual([r["field_before_g"] for r in rows], [r["measured_field_g"] for r in rows])
        self.assertEqual({r["magnet_supply"] for r in rows}, {"PPMS"})
        self.assertEqual([r["stage_position_steps"] for r in rows], [r["stage_angle_deg"] for r in rows])
        self.assertEqual(list(rows[0])[-5:], ["field_drift_g", "outer_target_field_g", "outer_field_index", "magnet_supply", "magnet_measured_current_a"])
        events = self.events(h)
        programmed = [e for e in events if e["event"] == "field_programmed"]
        self.assertEqual([(e["step_index"], e["steps"], e["target_field_g"], e["field_g"]) for e in programmed],
                         [(1, 3, 100.0, 100.5), (2, 3, 20.0, 20.5), (3, 3, 100.0, 100.5)])
        (order,) = [e for e in events if e["event"] == "angle_sweep_order"]
        self.assertEqual((order["stage_angle_deg"], order["first_sweep_from_deg"], order["first_sweep_to_deg"]), (0.0, 0.0, 10.0))
        self.assert_field_left_persistent(h, "Completed; 6221 zeroed; PPMS field left as it was; stage at +10.010°")

    def test_single_angle(self):
        h = self.make(mode="Single-Angle", outer="300", span=("0", "10", "5"), rate="20")
        self.start(h)
        h.showerror.assert_not_called()
        self.assertEqual(self.field_commands(h), points(300, rate=20.0))
        self.assertEqual(self.moves(h), [0.0, 5.0, 10.0])
        self.assertEqual(sequence(h), [
            ("6221", "on", 1.5), field(300, 20.0),
            ("stage", "move", 0.0), ("stage", "at", 0.0), ("lockins", "first"), ("stage", "move", 5.0), ("stage", "at", 5.01), ("lockins", "read"),
            ("stage", "move", 10.0), ("stage", "at", 10.01), ("lockins", "read"), *OFF])
        rows = self.rows(h)
        self.assertEqual([(r["scan_mode"], r["outer_target_field_g"], r["outer_field_index"], r["stage_target_deg"], r["stage_angle_deg"], r["measured_field_g"]) for r in rows],
                         [("Single-Angle", "300.0", "1", "0.0", "0.0", "300.5"), ("Single-Angle", "300.0", "1", "5.0", "5.01", "300.5"),
                          ("Single-Angle", "300.0", "1", "10.0", "10.01", "300.5")])
        self.assert_field_left_persistent(h, "Completed; 6221 zeroed; PPMS field left as it was; stage at +10.010°")

    def test_angle_current_holds_the_typed_field(self):
        h = self.make(mode="Angle+Current", outer=("0.5", "1", "0.5"), span=("0", "10", "10"), held_field="150", rate="75")
        self.start(h)
        h.showerror.assert_not_called()
        self.assertEqual(self.field_commands(h), points(150, rate=75.0), "the field is set once and held")
        # User, 2026-12-07: "also angle + current use this mode in PPMS and RT": each next current's sweep runs the other way.
        self.assertIn("each next current's sweep runs the other way, so the stage is not turned back between currents.", h.askyesno.call_args.args[1])
        self.assertEqual(self.moves(h), [0.0, 10.0, 10.0, 0.0])
        self.assertEqual(sequence(h), [
            ("6221", "on", 0.5), field(150, 75.0),
            ("stage", "move", 0.0), ("stage", "at", 0.0), ("lockins", "first"), ("stage", "move", 10.0), ("stage", "at", 10.01), ("lockins", "read"),
            ("6221", "current", 1.0),
            ("stage", "move", 10.0), ("stage", "at", 10.01), ("lockins", "first"), ("stage", "move", 0.0), ("stage", "at", 0.01), ("lockins", "read"),
            *OFF])
        rows = self.rows(h)
        self.assertEqual([(r["scan_mode"], r["outer_current_index"], r["6221_current_rms_ma"], r["stage_target_deg"], r["stage_angle_deg"], r["measured_field_g"]) for r in rows],
                         [("Angle+Current", "1", "0.5", "0.0", "0.0", "150.5"), ("Angle+Current", "1", "0.5", "10.0", "10.01", "150.5"),
                          ("Angle+Current", "2", "1.0", "10.0", "10.01", "150.5"), ("Angle+Current", "2", "1.0", "0.0", "0.01", "150.5")])
        self.assertNotIn("outer_target_field_g", rows[0])
        self.assertEqual(len([e for e in self.events(h) if e["event"] == "angle_sweep_order"]), 1)
        self.assert_field_left_persistent(h, "Completed; 6221 zeroed; PPMS field left as it was; stage at +0.010°")


class FieldScans(Scans):
    def test_field_sweep(self):
        h = self.make(measurement="SHHV-field", mode="Field", span=("-100", "100", "100"), round_trip=True, rate="50")
        h.rotator.angle = 37.5
        self.start(h)
        h.showerror.assert_not_called()
        self.assertEqual(self.field_commands(h), driven(-100, 0, 100, 0, -100) + [persistent_at_end(-100)],
                         "the range is in Oe: every point is one Driven field command; Persistent once, at the end")
        self.assertEqual(self.moves(h), [], "the rotator is not turned")
        self.assertEqual(h.rotator.moves, [])
        self.assertEqual(sequence(h), [("6221", "on", 1.5), ahe_field(-100), ("lockins", "first"), ahe_field(0), ("lockins", "read"), ahe_field(100), ("lockins", "read"),
                                       ahe_field(0), ("lockins", "read"), ahe_field(-100), ("lockins", "read"), *OFF, ("field", *persistent_at_end(-100))])
        rows = self.rows(h)
        self.assertEqual([(r["measurement"], r["scan_mode"], r["point"], r["measured_field_g"], r["kepco_programmed_current_a"]) for r in rows],
                         [("SHHV-field", "Field", str(point), f"{target + 0.5}", f"{target}") for point, target in enumerate((-100.0, 0.0, 100.0, 0.0, -100.0), 1)])
        self.assertEqual({(r["stage_angle_deg"], r["stage_position_steps"], r["stage_steps_per_degree"]) for r in rows}, {("37.5", "37", "1.0")},
                         "the rotator's angle as it stood, read once")
        for name in ("stage_target_deg", "outer_target_field_g", "outer_field_index", "outer_angle_index", "outer_current_index"):
            self.assertNotIn(name, rows[0])
        self.assert_field_zeroed_at_the_end(h, "Completed; 6221 zeroed; PPMS field left as it was", persistent_at_end(-100))

    def test_field_angle(self):
        h = self.make(measurement="AHE", mode="Field+Angle", span=("-100", "100", "100"), outer="0, 10", rate="50")
        self.start(h)
        h.showerror.assert_not_called()
        self.assertEqual(h.askyesno.call_args.args[0], "SHHV Field+Angle scan")
        sweep = driven(-100, 0, 100)
        self.assertEqual(self.field_commands(h), sweep + sweep + [persistent_at_end(100)], "Driven while it measures, Persistent at the end")
        self.assertEqual(self.moves(h), [0.0, 10.0])
        self.assertEqual(sequence(h), [
            ("6221", "on", 0.5), ("stage", "move", 0.0), ("stage", "at", 0.0),
            ahe_field(-100), ("lockins", "first"), ahe_field(0), ("lockins", "read"), ahe_field(100), ("lockins", "read"),
            ("stage", "move", 10.0), ("stage", "at", 10.01),
            ahe_field(-100), ("lockins", "read"), ahe_field(0), ("lockins", "read"), ahe_field(100), ("lockins", "read"), *OFF,
            ("field", *persistent_at_end(100))])
        rows = self.rows(h)
        self.assertEqual([(r["scan_mode"], r["outer_angle_index"], r["stage_target_deg"], r["stage_angle_deg"], r["measured_field_g"]) for r in rows],
                         [("Field+Angle", "1", "0.0", "0.0", "-99.5"), ("Field+Angle", "1", "0.0", "0.0", "0.5"), ("Field+Angle", "1", "0.0", "0.0", "100.5"),
                          ("Field+Angle", "2", "10.0", "10.01", "-99.5"), ("Field+Angle", "2", "10.0", "10.01", "0.5"), ("Field+Angle", "2", "10.0", "10.01", "100.5")])
        self.assertEqual({r["measurement"] for r in rows}, {"AHE"})
        self.assert_field_zeroed_at_the_end(h, "Completed; 6221 zeroed; PPMS field left as it was; stage at +10.010°", persistent_at_end(100))

    def test_field_current(self):
        h = self.make(measurement="AHE", mode="Field+Current", span=("-100", "100", "100"), outer="0.5, 2", rate="120")
        self.start(h)
        h.showerror.assert_not_called()
        self.assertEqual(h.askyesno.call_args.args[0], "SHHV Field+Current scan")
        sweep = driven(-100, 0, 100, rate=120.0)
        self.assertEqual(self.field_commands(h), sweep + sweep + [persistent_at_end(100, 120.0)])
        self.assertEqual(self.moves(h), [])
        self.assertEqual(sequence(h), [
            ("6221", "on", 0.5), ahe_field(-100, 120.0), ("lockins", "first"), ahe_field(0, 120.0), ("lockins", "read"), ahe_field(100, 120.0), ("lockins", "read"),
            ("6221", "current", 2.0), ahe_field(-100, 120.0), ("lockins", "first"), ahe_field(0, 120.0), ("lockins", "read"), ahe_field(100, 120.0), ("lockins", "read"),
            *OFF, ("field", *persistent_at_end(100, 120.0))])
        rows = self.rows(h)
        self.assertEqual([(r["scan_mode"], r["outer_current_index"], r["6221_current_rms_ma"], r["measured_field_g"]) for r in rows],
                         [("Field+Current", "1", "0.5", "-99.5"), ("Field+Current", "1", "0.5", "0.5"), ("Field+Current", "1", "0.5", "100.5"),
                          ("Field+Current", "2", "2.0", "-99.5"), ("Field+Current", "2", "2.0", "0.5"), ("Field+Current", "2", "2.0", "100.5")])
        self.assertEqual({r["stage_angle_deg"] for r in rows}, {"0.0"})
        self.assert_field_zeroed_at_the_end(h, "Completed; 6221 zeroed; PPMS field left as it was", persistent_at_end(100, 120.0))


class CurrentScans(Scans):
    def run_current(self, h):
        self.start(h)
        h.showerror.assert_not_called()
        self.assertEqual(self.field_commands(h), [], "a Current scan sends the PPMS no field command, not at its end either")
        self.assertEqual(h.rotator.moves, [])
        self.assertEqual(sequence(h), [("6221", "on", 0.5), ("lockins", "first"), ("6221", "current", 1.0), ("lockins", "read"),
                                       ("6221", "current", 1.5), ("lockins", "read"), *OFF])
        status = "Completed; 6221 zeroed; PPMS field left as it was"
        self.assertEqual(h.panel.ppms_field_scan_status_var.get(), status)
        events = self.events(h)
        self.assertEqual(events[-1]["outputs"], {"6221": "zeroed", "kepco": "left as it was"})
        self.assertEqual(events[-1]["status"], status)
        self.assertEqual(h.panel.ppms_current_live_var.get(), "OFF / 0 mA")
        self.assertNotEqual(h.panel.rte_drive_live.get(), "PPMS field: 0 Oe, Persistent", "the field was not zeroed and the line does not say so")
        self.assertIn("SHHV scan end: 6221 zeroed; PPMS field left as it was", h.logged)
        self.assert_held_busy(h)
        self.assert_nothing_else_was_used(h)
        return self.rows(h)

    def test_current_scan_leaves_the_field_as_it_was(self):
        h = self.make(measurement="NLH", mode="Current", span=("0.5", "1.5", "0.5"))
        rows = self.run_current(h)
        self.assertEqual([(r["measurement"], r["scan_mode"], r["point"], r["6221_current_rms_ma"], r["measured_field_g"]) for r in rows],
                         [("NLH", "Current", "1", "0.5", "0.0"), ("NLH", "Current", "2", "1.0", "0.0"), ("NLH", "Current", "3", "1.5", "0.0")])
        self.assertEqual(h.remote.status(), "Persistent")

    def test_current_scan_at_a_field_the_ppms_tab_holds_driven(self):
        # The user set 5000 Oe, Driven, in the PPMS tab, and runs a Current scan at that field with the tab's safety tick off.
        h = self.make(measurement="NLH", mode="Current", span=("0.5", "1.5", "0.5"))
        h.remote.set_field(5000.0, 100.0, LINEAR, DRIVEN)
        h.remote.pending = 0
        h.remote.commands.clear()
        h.log.clear()
        h.rotator.angle = -90.0
        h.tab.ppms_control_safety_var.set(False)
        rows = self.run_current(h)
        self.assertEqual({r["measured_field_g"] for r in rows}, {"5000.5"}, "the PPMS field readback at each point")
        self.assertEqual({r["stage_angle_deg"] for r in rows}, {"-90.0"})
        self.assertEqual((h.remote.target, h.remote.mode, h.remote.status()), (5000.0, DRIVEN, "Holding (driven)"), "left as it was")


class SwitchScans(Scans):
    def make_switch(self, mode, measurement="Switch-IP", **kwargs):
        guard = patch.object(app.time, "sleep", lambda _seconds: None)
        guard.start()
        self.addCleanup(guard.stop)
        h = self.make(measurement=measurement, mode=mode, **kwargs)
        h.panel.ppms_transport_current_var.set("0.5")
        h.panel.rte_pulse_count.set("1")
        panel = h.panel
        for name, entry in (("_rte_switch_pulse", lambda pulse_ma, pulse: ("pulse", pulse_ma, round(pulse["width_s"] * 1e6, 6))),
                            ("_rte_switch_read_on", lambda settings: ("read on",))):
            def traced(*args, real=getattr(panel, name), entry=entry):
                h.log.append((*entry(*args), h.state.environment_busy, threading.get_ident()))
                return real(*args)
            setattr(panel, name, traced)
        h.log.clear()
        return h

    @staticmethod
    def steps(h):
        calls = []
        for entry in h.log:
            if entry[0] == "ppms":
                calls.append(("field", *entry[2:6]))
            elif entry[:2] == ("stage", "move"):
                calls.append(entry[:3])
            elif entry[0] in ("pulse", "read on"):
                calls.append(entry[:-2])
            elif entry[0] == "lockins":
                calls.append(entry[:2])
        return fold_persistent(calls)

    def test_switch_states_with_angles(self):
        h = self.make_switch("Switch", rate="50")
        type_states(h.panel, [("0", "100", "-2", "30"), ("90", "-50", "2", "50"), ("90", "0", "0", "30")])
        h.panel.rte_states_read_field_g.set("0")
        h.panel.ppms_field_scan_loop_var.set("1")
        self.start(h)
        h.showerror.assert_not_called()
        self.assertEqual(h.askyesno.call_args.args[0], "SHHV scan")
        self.assertEqual(self.field_commands(h), points(0, 100, 0, -50, 0),
                         "the read field first, then each state's field and the read field again; a state written at the read field sends none")
        self.assertEqual(self.moves(h), [0.0, 90.0, 90.0])
        self.assertEqual(self.steps(h), [
            field(0),
            ("stage", "move", 0.0), field(100), ("pulse", -2.0, 30.0), field(0), ("read on",), ("lockins", "first"),
            ("stage", "move", 90.0), field(-50), ("pulse", 2.0, 50.0), field(0), ("read on",), ("lockins", "read"),
            ("stage", "move", 90.0), ("pulse", 0.0, 30.0), ("read on",), ("lockins", "read")])
        rotator_steps = [entry[2:5] for entry in h.log if entry[0] == "rotator"]
        self.assertEqual(len(rotator_steps), 101, "0 to 90 degrees in 100 steps, then one more to 90 from the 90.01 read back")
        self.assertEqual((rotator_steps[0], rotator_steps[99]), ((0.9, 0, 90.0), (90.0, 0, 90.0)))
        rows = self.rows(h)
        self.assertEqual([(r["scan_mode"], r["state"], r["write_target_field_g"], r["write_field_g"], r["stage_target_deg"], r["stage_angle_deg"], r["measured_field_g"])
                          for r in rows],
                         [("Switch", "1", "100.0", "100.5", "0.0", "0.0", "0.5"), ("Switch", "2", "-50.0", "-49.5", "90.0", "90.01", "0.5"),
                          ("Switch", "3", "0.0", "", "90.0", "90.01", "0.5")],
                         "read at the Zero G field as the PPMS reads it; written at the state's field as the PPMS read it")
        self.assertEqual({(r["measurement"], r["outer_target_field_g"], r["outer_field_index"]) for r in rows}, {("Switch-IP", "0.0", "1")})
        self.assertEqual([(float(r["pulse_current_ma"]), float(r["pulse_width_s"])) for r in rows], [(-2.0, 3e-5), (2.0, 5e-5), (0.0, 3e-5)])
        self.assertEqual(len(h.fake.trains), 2, "0 mA sends no pulse")
        self.assertEqual(sequence(h)[-2:], OFF)
        self.assert_field_zeroed_at_the_end(h, "Completed; 6221 zeroed; PPMS field left as it was; stage at +90.010°")

    def test_switch_states_read_at_a_typed_zero_field(self):
        h = self.make_switch("Switch", measurement="Switch-OOP", rate="50")
        type_states(h.panel, [("", "300", "5", "100"), ("", "-62", "-5", "100")])
        h.panel.rte_states_read_field_g.set("-62")
        h.panel.ppms_field_scan_loop_var.set("1")
        self.start(h)
        h.showerror.assert_not_called()
        self.assertEqual(self.field_commands(h), points(-62, 300, -62))
        self.assertEqual(h.rotator.moves, [], "no angle typed: the rotator is not turned")
        rows = self.rows(h)
        self.assertEqual([(r["state"], r["write_field_g"], r["measured_field_g"], r["outer_target_field_g"]) for r in rows],
                         [("1", "300.5", "-61.5", "-62.0"), ("2", "", "-61.5", "-62.0")])
        self.assert_field_zeroed_at_the_end(h, "Completed; 6221 zeroed; PPMS field left as it was")

    def test_switch_loop(self):
        h = self.make_switch("Switch-loop", span=("2", "-2", "2"), outer="300, -300", rate="50")
        h.rotator.angle = 45.0
        self.start(h)
        h.showerror.assert_not_called()
        self.assertEqual(self.field_commands(h), points(300, -300))
        self.assertEqual(h.rotator.moves, [])
        loop = [("pulse", 2.0, 50.0), ("read on",), ("lockins", "read"), ("pulse", 0.0, 50.0), ("read on",), ("lockins", "read"),
                ("pulse", -2.0, 50.0), ("read on",), ("lockins", "read")]
        first = [("lockins", "first") if index == 2 else step for index, step in enumerate(loop)]
        self.assertEqual(self.steps(h), [field(300)] + first + [field(-300)] + loop)
        rows = self.rows(h)
        self.assertEqual([(r["scan_mode"], r["outer_target_field_g"], r["outer_field_index"], float(r["pulse_current_ma"]), r["measured_field_g"]) for r in rows],
                         [("Switch-loop", "300.0", "1", 2.0, "300.5"), ("Switch-loop", "300.0", "1", 0.0, "300.5"), ("Switch-loop", "300.0", "1", -2.0, "300.5"),
                          ("Switch-loop", "-300.0", "2", 2.0, "-299.5"), ("Switch-loop", "-300.0", "2", 0.0, "-299.5"), ("Switch-loop", "-300.0", "2", -2.0, "-299.5")])
        self.assertEqual({(r["measurement"], r["stage_angle_deg"]) for r in rows}, {("Switch-IP", "45.0")})
        self.assertEqual(len(h.fake.trains), 4)
        # The read current is off whenever the field changes.
        on = False
        for entry in h.log:
            if entry[:2] == ("6221", "on") or entry[0] == "read on":
                on = True
            elif entry[:2] == ("6221", "off"):
                on = False
            elif entry[0] == "ppms" and entry[2:6] != ZERO_COMMAND:
                self.assertFalse(on, entry)
        self.assert_field_zeroed_at_the_end(h, "Completed; 6221 zeroed; PPMS field left as it was")


class StopTests(Scans):
    def assert_stopped(self, h, status, ahe_end=None):
        self.assert_stopped_field_left(h, status, ahe_end)

    def assert_stopped_zeroed(self, h, status):
        self.assertEqual(sequence(h)[-3:], OFF + [ZERO])
        self.assertEqual(h.panel.ppms_field_scan_status_var.get(), status)
        events = self.events(h)
        self.assertEqual((events[-1]["event"], events[-1]["outcome"], events[-1]["outputs"]), ("run_finished", "stopped", {"6221": "zeroed", "kepco": "zeroed"}))
        self.assertEqual(h.remote.status(), "Persistent")
        self.assertIs(h.panel.rte_controllers["lakeshore"].driven, False)
        h.showerror.assert_not_called()
        self.assert_held_busy(h)
        self.assert_nothing_else_was_used(h)

    def assert_stopped_field_left(self, h, status, ahe_end=None):
        # SHHV Stop (user 2026-12-07): "only turn off 6221. the angle and the field no need to change".
        self.assertEqual(sequence(h)[-3:] if ahe_end else sequence(h)[-2:], OFF + ([("field", *ahe_end)] if ahe_end else []))
        if ahe_end:
            self.assertEqual(h.remote.status(), "Persistent", "AHE: Persistent after the Stop, at the field it was sent to")
        self.assertNotIn(ZERO_COMMAND, self.field_commands(h))
        self.assertEqual(h.panel.ppms_field_scan_status_var.get(), status)
        events = self.events(h)
        self.assertEqual((events[-1]["event"], events[-1]["outcome"], events[-1]["outputs"]), ("run_finished", "stopped", {"6221": "zeroed", "kepco": "left as it was"}))
        h.showerror.assert_not_called()
        self.assert_held_busy(h)
        self.assert_nothing_else_was_used(h)

    def test_stop_during_a_field_ramp_of_an_angle_field_scan(self):
        h = self.make(mode="Angle+Field", outer="100, 2000, 300", span=("0", "10", "10"))
        panel = h.panel

        def pressed_on_the_way(sim):
            if sim.target == 2000.0 and sim.pending == 30:
                panel.stop_ppms_field_scan()
        h.remote.set_hooks[2000.0] = lambda: setattr(h.remote, "pending", 40)
        h.remote.read_hooks.append(pressed_on_the_way)
        self.start(h)
        self.assertEqual(self.field_commands(h), points(100) + [(2000.0, 50.0, LINEAR, DRIVEN)],
                         "the third field is never commanded; SHHV Stop leaves the field where it is")
        self.assertEqual(self.moves(h), [0.0, 10.0], "the rotator is not turned again")
        self.assertEqual(len(self.rows(h)), 2, "the first field's rows are kept")
        self.assertEqual([e["button"] for e in self.events(h) if e["event"] == "stop_requested"], ["Stop"])
        self.assertIn("SHHV stopped during a magnet ramp", self.events(h)[-1]["stop_reason"])
        self.assert_stopped_field_left(h, "Stopped; 6221 zeroed; PPMS field left as it was; stage at +10.010°")

    def test_stop_during_a_field_ramp_of_a_field_sweep(self):
        h = self.make(measurement="SHHV-field", mode="Field", span=("-1000", "1000", "1000"))
        panel = h.panel
        h.remote.set_hooks[0.0] = lambda: setattr(h.remote, "pending", 40)
        h.remote.read_hooks.append(lambda sim: panel.stop_ppms_field_scan() if sim.target == 0.0 and sim.mode == DRIVEN and sim.pending == 30 else None)
        self.start(h)
        self.assertEqual(self.field_commands(h), driven(-1000, 0) + [persistent_at_end(0)], "Persistent at the field it was sent to, not where it read")
        self.assertEqual([r["measured_field_g"] for r in self.rows(h)], ["-999.5"])
        self.assert_stopped(h, "Stopped; 6221 zeroed; PPMS field left as it was", persistent_at_end(0))

    def test_stop_while_a_field_goes_persistent(self):
        # Angle+Field still sets each field Persistent before it is measured.  Stop while the PPMS sets the second field
        # Persistent: that field is not measured, and the scan's own end follows (6221 off, the field left).
        h = self.make(mode="Angle+Field", outer="100, 2000", span=("0", "10", "10"))
        panel, pressed = h.panel, []

        def press(sim):
            if sim.commands and sim.commands[-1] == (2000.0, 50.0, LINEAR, PERSISTENT) and not pressed:
                pressed.append(sim.reads)
                sim.pending = 40
                panel.stop_ppms_field_scan()
        h.remote.read_hooks.append(press)
        self.start(h)
        self.assertEqual(self.field_commands(h), points(100) + [(2000.0, 50.0, LINEAR, DRIVEN), (2000.0, 50.0, LINEAR, PERSISTENT)])
        self.assertEqual(len(self.rows(h)), 2, "the field that was stopped is not measured")
        self.assertIn("SHHV stopped during a magnet ramp", self.events(h)[-1]["stop_reason"])
        self.assert_stopped(h, "Stopped; 6221 zeroed; PPMS field left as it was; stage at +10.010°")

    def test_ppms_to_0_oe_during_a_field_sweep_zeroes_instead_of_persistent(self):
        h = self.make(measurement="AHE", mode="Field", span=("-100", "100", "100"))
        panel = h.panel
        h.remote.set_hooks[0.0] = panel._rte_zero
        self.start(h)
        self.assertEqual(self.field_commands(h), driven(-100, 0) + [ZERO_COMMAND], "0 Oe, Persistent; no Persistent at the last field")
        self.assertEqual(h.remote.status(), "Persistent")

    def test_a_field_command_that_fails_sends_no_persistent_at_the_end(self):
        h = self.make(measurement="AHE", mode="Field", span=("-100", "100", "100"))
        def refuse():
            raise RuntimeError("MultiVu refused the field")
        h.remote.set_hooks[-100.0] = refuse
        self.start(h)
        self.assertNotIn(persistent_at_end(-100), self.field_commands(h), "a field never sent is not set Persistent")
        self.assertEqual([c for c in self.field_commands(h) if c[3] == PERSISTENT], [])

    def test_a_field_sweep_then_an_angle_field_scan_sets_each_field_persistent_again(self):
        h = self.make(measurement="AHE", mode="Field", span=("-100", "100", "200"))
        self.start(h)
        self.assertEqual(self.field_commands(h), driven(-100, 100) + [persistent_at_end(100)])
        h.remote.commands.clear()
        h.log.clear()
        self.choose_tab(h, "SHHV-angle") if hasattr(self, "choose_tab") else None
        h.panel.ppms_simple_mode.set("Angle+Field")
        h.panel._rte_mode_changed()
        h.panel.rte_outer_ranges["Angle+Field"][0].set("200")
        self.start(h)
        self.assertEqual(self.field_commands(h)[:2], points(200))

    def test_stop_during_a_rotator_move(self):
        h = self.make(mode="Angle+Field", outer="100, 200", span=("0", "10", "10"))
        panel = h.panel
        h.rotator.hooks[2.7] = panel.stop_ppms_field_scan
        self.start(h)
        self.assertEqual([entry[2] for entry in h.log if entry[0] == "rotator"], [0.9, 1.8, 2.7], "the step under way is the last")
        self.assertEqual(self.moves(h), [0.0, 10.0])
        self.assertEqual(self.field_commands(h), points(100), "the second field is never commanded; the field stays at 100 Oe")
        self.assertEqual([r["stage_angle_deg"] for r in self.rows(h)], ["0.0"], "the first angle's row kept")
        self.assert_stopped_field_left(h, "Stopped; 6221 zeroed; PPMS field left as it was; stage stopped at +2.710°")

    def test_shhv_stop_then_ppms_to_0_oe_still_zeroes(self):
        h = self.make(mode="Angle+Field", outer="100, 200", span=("0", "10", "10"))
        panel = h.panel

        def stop_then_zero():
            panel.stop_ppms_field_scan()
            panel._rte_zero()
        h.rotator.hooks[2.7] = stop_then_zero
        self.start(h)
        self.assertEqual(self.field_commands(h), points(100) + [ZERO_COMMAND], "PPMS to 0 Oe after Stop still takes the field to 0 Oe")
        self.assert_stopped_zeroed(h, "Stopped; PPMS and 6221 zeroed; stage stopped at +2.710°")

    def test_a_completed_scan_leaves_the_field_persistent_in_every_tab(self):
        # User, 2026-12-07: "only the "PPMS to 0 Oe" button will takes field to 0 Oe pls!".
        for measurement in ("SHHV-angle",):
            with self.subTest(measurement=measurement):
                h = self.make(measurement=measurement, mode="Angle+Field", outer="100", span=("0", "10", "10"))
                self.start(h)
                h.showerror.assert_not_called()
                self.assertEqual(self.field_commands(h), points(100))
                self.assert_field_left_persistent(h, "Completed; 6221 zeroed; PPMS field left as it was; stage at +10.010°")

    def test_a_fault_after_stop_also_leaves_the_field(self):
        # Stop, then the rotator step under way fails: a failed end leaves the field too (only PPMS to 0 Oe zeroes it).
        h = self.make(mode="Angle+Field", outer="100", span=("0", "10", "10"))
        h.rotator.hooks[1.8] = h.panel.stop_ppms_field_scan
        h.rotator.fail_at = 1.8
        self.start(h)
        self.assertEqual(self.field_commands(h), points(100))
        self.assertEqual(self.events(h)[-1]["outcome"], "error")
        self.assertEqual(self.events(h)[-1]["outputs"], {"6221": "zeroed", "kepco": "left as it was"})

    def test_ppms_to_0_oe_while_the_6221_goes_off_after_shhv_stop(self):
        h = self.make(mode="Angle+Field", outer="100, 200", span=("0", "10", "10"))
        panel, real = h.panel, h.panel._rte_zero_6221_after_scan
        h.rotator.hooks[2.7] = panel.stop_ppms_field_scan

        def off():
            panel._rte_zero()
            return real()
        panel._rte_zero_6221_after_scan = off
        self.start(h)
        self.assertEqual(self.field_commands(h), points(100) + [ZERO_COMMAND], "the press counts though the field step had not begun")
        self.assert_stopped_zeroed(h, "Stopped; PPMS and 6221 zeroed; stage stopped at +2.710°")

    def test_stop_stage_during_a_rotator_move_of_a_field_angle_scan(self):
        h = self.make(measurement="AHE", mode="Field+Angle", span=("-100", "100", "100"), outer="0, 10")
        h.rotator.hooks[1.8] = h.panel.rte_stage_stop_event.set
        self.start(h)
        self.assertEqual([entry[2] for entry in h.log if entry[0] == "rotator"], [0.9, 1.8])
        self.assertEqual(self.field_commands(h), driven(-100, 0, 100) + [persistent_at_end(100)], "no field of the second angle's sweep; Persistent at the end")
        self.assertEqual(len(self.rows(h)), 3)
        self.assert_stopped(h, "Stopped; 6221 zeroed; PPMS field left as it was; stage stopped at +1.810°", persistent_at_end(100))

    def test_stop_in_a_current_scan_leaves_the_field(self):
        h = self.make(measurement="NLH", mode="Current", span=("0.5", "1.5", "0.5"))
        panel, real = h.panel, h.panel._average_ppms_transport_sample

        def average(*args):
            panel.stop_ppms_field_scan()
            return real(*args)
        panel._average_ppms_transport_sample = average
        self.start(h)
        h.showerror.assert_not_called()
        self.assertEqual(self.field_commands(h), [], "no field command at a stopped Current scan's end either")
        self.assertEqual(sequence(h)[-2:], OFF)
        self.assertEqual(panel.ppms_field_scan_status_var.get(), "Stopped; 6221 zeroed; PPMS field left as it was")
        self.assertEqual(len(self.rows(h)), 1)
        self.assert_held_busy(h)

    def test_stop_before_the_first_field_command_leaves_the_field(self):
        # Stop while the 6221 is being set up: the scan has not set the field, so its end must not touch it.
        h = self.make(mode="Angle+Field", outer="100", span=("0", "10", "10"))
        panel, real = h.panel, h.panel._configure_ppms_transport_scan

        def configure(settings):
            real(settings)
            panel.stop_ppms_field_scan()
        panel._configure_ppms_transport_scan = configure
        self.start(h)
        h.showerror.assert_not_called()
        self.assertEqual(self.field_commands(h), [])
        self.assertEqual(h.rotator.moves, [])
        self.assertEqual(sequence(h), [("6221", "on", 1.5), *OFF])
        self.assertEqual(panel.ppms_field_scan_status_var.get(), "Stopped; 6221 zeroed; PPMS field left as it was; stage not moved")
        self.assert_held_busy(h)


class FailureTests(Scans):
    def test_a_field_fault_during_a_ramp_fails_the_scan_and_says_to_check(self):
        h = self.make(mode="Angle+Field", outer="100, 200", span=("0", "10", "10"))
        h.remote.set_hooks[200.0] = lambda: setattr(h.remote, "status_override", "Quench")
        self.start(h)
        self.assertEqual(self.field_commands(h), points(100) + [(200.0, 50.0, LINEAR, DRIVEN)],
                         "no 0 Oe at the end: only PPMS to 0 Oe zeroes the field")
        status = h.panel.ppms_field_scan_status_var.get()
        self.assertTrue(status.startswith("Failed: "), status)
        h.showerror.assert_called_once()
        message = h.showerror.call_args.args[1]
        self.assertIn("The PPMS reports the field status 'Quench' on the way to +200 Oe: check MultiVu", message)
        events = self.events(h)
        self.assertEqual(events[-1]["outcome"], "error")
        self.assertEqual(events[-1]["outputs"]["6221"], "zeroed")
        self.assertEqual(events[-1]["outputs"]["kepco"], "left as it was")
        self.assertIs(h.panel.rte_controllers["lakeshore"].driven, True, "still marked as set by these tabs")
        self.assertEqual(len(self.rows(h)), 2)
        self.assertIs(h.state.environment_busy, False, "the PPMS tab is free again, to deal with the magnet")
        self.assert_nothing_else_was_used(h)

    def test_a_failed_rotator_step_fails_the_scan_and_leaves_the_field(self):
        h = self.make(mode="Angle+Field", outer="100", span=("0", "10", "10"))
        h.rotator.fail_at = 1.8
        self.start(h)
        self.assertEqual([entry[2] for entry in h.log if entry[0] == "rotator"], [0.9, 1.8], "no further step")
        self.assertEqual(self.field_commands(h), points(100))
        h.showerror.assert_called_once()
        message = h.showerror.call_args.args[1]
        self.assertIn("The PPMS rotator move to +10° failed: Abnormal motor status", message)
        self.assertIn("At the end: 6221 zeroed; PPMS left as it was", message)
        self.assertTrue(h.panel.ppms_field_scan_status_var.get().startswith("Failed: "))
        self.assertEqual(self.events(h)[-1]["outputs"], {"6221": "zeroed", "kepco": "left as it was"})
        self.assertIs(h.state.environment_busy, False)

    def test_a_ppms_that_disconnects_during_a_scan(self):
        h = self.make(measurement="SHHV-field", mode="Field", span=("-100", "100", "100"))
        h.remote.set_hooks[0.0] = lambda: setattr(h.remote, "connected", False)
        self.start(h)
        self.assertEqual(self.field_commands(h), driven(-100, 0), "nothing is sent to a PPMS that is gone (no Persistent at the end either)")
        h.showerror.assert_called_once()
        self.assertTrue(h.panel.ppms_field_scan_status_var.get().startswith("Failed: "))
        self.assertEqual(sequence(h)[-2:], OFF, "the 6221 is still switched off")
        self.assertIs(h.state.environment_busy, False)


class LeftoverStateTests(Scans):
    def test_a_current_scan_after_an_unconfirmed_zero_still_leaves_the_field(self):
        h = self.make(measurement="NLH", mode="Current", span=("0.5", "1.5", "0.5"))
        panel, magnet = h.panel, h.panel.rte_controllers["lakeshore"]
        # An earlier scan of these tabs set the field, and its end could not confirm 0 Oe Persistent.
        magnet.ramp_to(100, 50, threading.Event())
        h.remote.status_override = "Quench"
        with self.assertRaises(RuntimeError):
            magnet.zero()
        self.assertIs(magnet.driven, True)
        # The user clears the fault and sets 5000 Oe, Driven, in the PPMS tab.
        h.remote.status_override = None
        h.remote.set_field(5000.0, 100.0, LINEAR, DRIVEN)
        h.remote.pending = 0
        h.remote.commands.clear()
        h.log.clear()
        self.start(h)
        h.showerror.assert_not_called()
        self.assertEqual({r["measured_field_g"] for r in self.rows(h)}, {"5000.5"})
        self.assertEqual(self.field_commands(h), [], "a Current scan sends no field command, at its end either")
        self.assertEqual(panel.ppms_field_scan_status_var.get(), "Completed; 6221 zeroed; PPMS field left as it was")

    def test_a_stop_during_the_persistent_wait_does_not_block_the_next_start(self):
        # User's figure, 2026-12-21 ("fix this pls."): after a stopped scan the PPMS read +20000.18 Oe StablePersistent and
        # Start was refused as "not at its setpoint": the magnet's own record still said Driven.
        h = self.make(mode="Angle+Field", outer="100", span=("0", "10", "10"))
        magnet = h.panel.rte_controllers["lakeshore"]
        h.remote.set_field(20000.0, 100.0, LINEAR, PERSISTENT)
        h.remote.pending = 0
        magnet.driven, magnet.held_persistent, magnet.setpoint_a = True, False, 20000.0
        self.assertIs(magnet._as_reading(h.remote.read_environment())["at_setpoint"], False, "the old check's view")
        h.state.last_readback = {"field_oe": 20000.18, "field_status": "StablePersistent"}
        h.remote.commands.clear()
        h.log.clear()
        self.start(h)
        h.showerror.assert_not_called()
        self.assertEqual(self.field_commands(h), points(100))

    def test_a_scan_starts_at_any_field_even_ramping(self):
        # User, 2026-12-21: "make it can scan at any field": the scan sets its own fields first.
        for status in ("Charging", "SwitchWarming", "Holding (driven)", "StablePersistent"):
            with self.subTest(status=status):
                h = self.make(mode="Angle+Field", outer="100", span=("0", "10", "10"))
                magnet = h.panel.rte_controllers["lakeshore"]
                magnet.driven, magnet.held_persistent, magnet.setpoint_a = True, False, 12000.0
                magnet.reading = dict(magnet.reading, at_setpoint=False, field_status=status)
                h.state.last_readback = {"field_oe": 8000.0, "field_status": status}
                self.start(h)
                h.showerror.assert_not_called()
                self.assertEqual(self.field_commands(h), points(100))

    def test_a_scans_reads_keep_the_ppms_tabs_latest_reading(self):
        # Review, 2026-12-21: the PPMS tab's poll waits while these tabs hold the PPMS; the next start must not judge a
        # reading from before the last scan.
        h = self.make(mode="Angle+Field", outer="100", span=("0", "10", "10"))
        h.state.last_readback = {"field_oe": 20000.0, "field_status": "StablePersistent", "kept": 1}
        self.start(h)
        h.showerror.assert_not_called()
        self.assertEqual(h.state.last_readback["field_oe"], h.remote.field_oe)
        self.assertEqual(h.state.last_readback["kept"], 1, "keys only the PPMS tab writes stay")
        h.remote.status_override = "Quench"
        app.MAGNON_LINK.read()
        self.assertEqual(h.state.last_readback["field_status"], "Quench")

    def test_a_fault_just_before_a_field_command_sends_nothing(self):
        # Review, 2026-12-21: each field step reads the PPMS first and sends no field command at a fault.
        h = self.make(measurement="SHHV-angle", mode="Angle+Field", outer="100", span=("0", "10", "10"))
        magnet = h.panel.rte_controllers["lakeshore"]
        h.remote.status_override = "Quench"
        h.remote.commands.clear()
        with self.assertRaises(app.LakeShoreRampError) as caught:
            magnet.ramp_to(100, 50, threading.Event())
        self.assertIn("100 Oe was not sent", str(caught.exception))
        self.assertEqual(self.field_commands(h), [])

    def test_every_tab_starts_at_any_field(self):
        # User, 2026-12-21: "make it can scan at any field for other modules in PPMS-Magnon program pls.": every scan of
        # every tab starts while the PPMS still ramps, after a stopped scan left the magnet's record Driven.
        cases = [("SHHV-angle", "Angle+Field", dict(outer="100", span=("0", "10", "10"))),
                 ("SHHV-angle", "Single-Angle", dict(outer="100", span=("0", "2", "2"))),
                 ("SHHV-angle", "Angle+Current", dict(outer=("0.5", "1", "0.5"), span=("0", "10", "10"), held_field="150", rate="75")),
                 ("SHHV-field", "Field", dict(span=("-100", "100", "100"))),
                 ("AHE", "Field+Angle", dict(span=("-100", "100", "100"), outer="0, 10")),
                 ("AHE", "Field+Current", dict(span=("-100", "100", "100"), outer="0.5, 2", rate="120")),
                 ("NLH", "Current", dict(span=("0.5", "1.5", "0.5"))),
                 ("IV", "Current", dict(span=("0.01", "0.03", "0.01"))),
                 ("Switch-IP", "Switch-loop", dict(switch=True, span=("2", "-2", "2"), outer="300, -300", rate="50")),
                 ("Switch-IP", "Switch", dict(switch=True, rate="50")),
                 ("Switch-OOP", "Switch-loop", dict(switch=True, span=("2", "-2", "2"), outer="300, -300", rate="50")),
                 ("Switch-OOP", "Switch", dict(switch=True, rate="50"))]
        self.assertEqual({(m, mode) for m, mode, _ in cases} | {(m, "Switch2") for m in ("Switch-IP", "Switch-OOP")} | {("SHHV-field", "Field+Angle"), ("SHHV-field", "Field+Current"), ("AHE", "Field")},
                         {(m, mode) for m, scans in app.RTE_MEASUREMENTS.items() for mode in scans}, "every tab and scan (Switch2 needs the Avtech)")
        for measurement, mode, kwargs in cases:
            with self.subTest(measurement=measurement, mode=mode):
                switch = kwargs.pop("switch", False)
                h = SwitchScans.make_switch(self, mode, measurement=measurement, **kwargs) if switch else self.make(measurement=measurement, mode=mode, **kwargs)
                magnet = h.panel.rte_controllers["lakeshore"]
                magnet.driven, magnet.held_persistent, magnet.setpoint_a = True, False, 12000.0
                magnet.reading = dict(magnet.reading, at_setpoint=False, ramping=True, field_status="Charging")
                h.state.last_readback = {"field_oe": 8000.0, "field_status": "Charging"}
                self.start(h)
                h.showerror.assert_not_called()
                self.assertTrue(self.events(h), "the run started")

    def test_a_field_fault_is_refused_at_start(self):
        for status in ("Quench", "CurrentError"):
            with self.subTest(status=status):
                h = self.make(mode="Angle+Field", outer="100", span=("0", "10", "10"))
                magnet = h.panel.rte_controllers["lakeshore"]
                magnet.reading = dict(magnet.reading, at_setpoint=True)
                h.state.last_readback = {"field_oe": 12000.0, "field_status": status}
                h.remote.commands.clear()
                h.log.clear()
                self.start(h)
                h.showerror.assert_called_once()
                self.assertIn(f"reports the field status {status!r}, a fault", h.showerror.call_args.args[1])
                self.assertEqual(self.field_commands(h), [])
                self.assertEqual(h.rotator.moves, [])

    def test_a_bad_decel_code_is_refused_at_start(self):
        for typed in ("", "3.7", "20", "-1"):
            with self.subTest(decel=typed):
                h = self.make(mode="Angle+Field", outer="100", span=("0", "10", "10"))
                h.tab.ppms_motor_speed_var.set(typed)
                self.start(h)
                h.showerror.assert_called_once()
                self.assertEqual(self.field_commands(h), [], "refused before the field is set")
                self.assertEqual(h.rotator.moves, [])

    def test_the_decel_code_of_the_ppms_tab_is_sent_with_every_step(self):
        h = self.make(mode="Single-Angle", outer="100", span=("0", "2", "2"))
        h.tab.ppms_motor_speed_var.set("14")
        self.start(h)
        h.showerror.assert_not_called()
        self.assertEqual(h.rotator.moves, [(0.9, 14, 2.0), (1.8, 14, 2.0), (2.0, 14, 2.0)])

    def test_the_speed_typed_beside_the_stage_buttons_is_sent_in_shhv(self):
        """User, 2026-12-07: "add the speed setting of rotator here, apply the value when do PHE, SHHV angle scan"."""
        for measurement in ("SHHV-angle",):
            with self.subTest(measurement=measurement):
                h = self.make(measurement=measurement, mode="Angle+Field", outer="100", span=("0", "2", "2"))
                h.tab.ppms_motor_speed_var.set("6")      # the box beside the stage buttons is this variable (test_magnon_tabs)
                self.start(h)
                h.showerror.assert_not_called()
                self.assertEqual(h.rotator.moves, [(0.9, 6, 2.0), (1.8, 6, 2.0), (2.0, 6, 2.0)])

    def test_the_rotator_speed_is_in_the_run_log(self):
        """User, 2026-12-07: "log the rotator speed setting in the PPMS-Magnon program"."""
        h = self.make(measurement="SHHV-angle", mode="Angle+Field", outer="100", span=("0", "2", "2"))
        h.tab.ppms_motor_speed_var.set("6")
        self.start(h)
        h.showerror.assert_not_called()
        events = self.events(h)
        text = json.dumps(events[0])
        self.assertIn('"rotator": {"slowdown_code": 6', text, "the first event (the run's settings) has the speed")

    def test_a_scan_that_does_not_turn_the_rotator_logs_no_speed(self):
        h = self.make(measurement="SHHV-field", mode="Field", span=("-100", "100", "100"))
        self.start(h)
        self.assertNotIn('"rotator"', json.dumps(self.events(h)[0]))

    def test_the_ppms_tabs_live_readings_follow_the_scan(self):
        """User, 2026-12-07: "the live readings seem not get the right value when do PHE & SHHV scan"."""
        for measurement in ("SHHV-angle",):
            with self.subTest(measurement=measurement):
                h = self.make(measurement=measurement, mode="Angle+Field", outer="100", span=("0", "10", "10"))
                tab, shown, real_set = h.tab, [], h.tab.ppms_field_var.set
                tab.ppms_field_var.set = lambda value: (shown.append(value), real_set(value))
                self.start(h)
                h.showerror.assert_not_called()
                self.assertIn("+100.5 Oe", shown, "the field the scan read at its points")
                self.assertEqual(tab.ppms_field_var.get(), "+100.5 Oe", "the end leaves the field")
                self.assertEqual(tab.ppms_temperature_var.get(), "300 K")
                self.assertTrue(tab.ppms_angle_live_var.get().startswith("10.0100° / "), tab.ppms_angle_live_var.get())
                self.assertEqual(tab.ppms_current_live_var.get(), "In use by the measurement tab (see its 6221 line)")

    def test_a_second_scan_after_a_stopped_one(self):
        h = self.make(measurement="SHHV-field", mode="Field", span=("-100", "100", "100"))
        panel = h.panel
        h.remote.set_hooks[0.0] = panel.stop_ppms_field_scan
        self.start(h)
        self.assertEqual(panel.ppms_field_scan_status_var.get(), "Stopped; 6221 zeroed; PPMS field left as it was")
        h.remote.commands.clear()
        h.log.clear()
        self.start(h)
        h.showerror.assert_not_called()
        self.assertEqual(self.field_commands(h), driven(-100, 0, 100) + [persistent_at_end(100)])
        self.assertEqual(panel.ppms_field_scan_status_var.get(), "Completed; 6221 zeroed; PPMS field left as it was")
        self.assert_held_busy(h)

    def test_two_harmonic_passes_of_a_field_sweep(self):
        h = self.make(measurement="SHHV-field", mode="Field", span=("-100", "100", "200"))
        h.panel.ppms_transport_harmonic_a_var.set("1+2")
        self.start(h)
        h.showerror.assert_not_called()
        self.assertEqual(self.field_commands(h), driven(-100, 100, -100, 100) + [persistent_at_end(100)],
                         "the field is not zeroed between the passes, nor set Persistent")
        self.assertEqual([(r["harmonic_pass"], r["sr830_8_harmonic"], r["measured_field_g"]) for r in self.rows(h)],
                         [("1", "1", "-99.5"), ("1", "1", "100.5"), ("2", "2", "-99.5"), ("2", "2", "100.5")])
        self.assertEqual([entry[1] for entry in h.log if entry[0] == "sr830"], ["HARM 2"])
        self.assert_held_busy(h)


class RefusalTests(Scans):
    def assert_not_started(self, h, asked=False):
        self.assertEqual(self.field_commands(h), [])
        self.assertEqual(h.rotator.moves, [])
        self.assertEqual(h.log, [], "nothing was commanded")
        self.assertFalse(h.panel.ppms_field_scan_running)
        self.assertIs(h.link.claimed, False)
        self.assertEqual(h.tab.ui_calls, [], "the PPMS tab was not held")
        if not asked:
            h.askyesno.assert_not_called()
        self.assertIsNone(h.panel.__dict__.get("rte_run_folder"), "no run folder")

    def test_start_while_the_ppms_tab_is_busy(self):
        for text, on in (("The program is closing", lambda h: setattr(h.state, "closed", True)),
                         ("A scan of the PPMS tab is running", lambda h: setattr(h.state, "scan_running", True)),
                         ("A macro of the PPMS tab is running", lambda h: setattr(h.tab.macro_runner, "running", True)),
                         ("A macro of the PPMS tab is running", lambda h: setattr(h.tab, "_macro_scan_pending", True)),
                         ("The PPMS tab is moving the rotator", lambda h: setattr(h.tab.motor_service, "pending", True)),
                         ("The PPMS tab is busy with a PPMS command", lambda h: setattr(h.state, "environment_busy", True))):
            for kwargs in (dict(mode="Angle+Field", outer="100"), dict(measurement="NLH", mode="Current", span=("0.5", "1.5", "0.5"))):
                with self.subTest(reason=text, mode=kwargs["mode"]):
                    h = self.make(**kwargs)
                    on(h)
                    busy_before = h.state.environment_busy
                    self.start(h)
                    h.showinfo.assert_called_once()
                    self.assertEqual(h.showinfo.call_args.args, ("SHHV scan", f"{text}. Wait for it to end, or stop it there, then try again here."))
                    h.showerror.assert_not_called()
                    self.assert_not_started(h)
                    self.assertIs(h.state.environment_busy, busy_before, "the PPMS tab's own busy state is not touched")

    def test_start_with_the_ppms_not_connected(self):
        for kwargs in (dict(mode="Angle+Field", outer="100"), dict(measurement="SHHV-field", mode="Field", span=("-100", "100", "100")),
                       dict(measurement="NLH", mode="Current", span=("0.5", "1.5", "0.5"))):
            with self.subTest(mode=kwargs["mode"]):
                h = self.make(**kwargs)
                h.remote.connected = False
                self.start(h)
                h.showerror.assert_called_once()
                self.assertEqual(h.showerror.call_args.args[0], "SHHV scan")
                self.assertIn("The PPMS is not connected: connect it in the PPMS tab first.", h.showerror.call_args.args[1])
                self.assert_not_started(h)
                self.assertEqual(h.remote.reads, 0)

    def test_start_with_the_ppms_tabs_safety_tick_off(self):
        for kwargs, text in ((dict(mode="Angle+Field", outer="100"), "this scan sets the PPMS field and turns its rotator."),
                             (dict(mode="Single-Angle", outer="100"), "this scan sets the PPMS field and turns its rotator."),
                             (dict(mode="Angle+Current", outer=("0.5", "1", "0.5")), "this scan sets the PPMS field and turns its rotator."),
                             (dict(measurement="AHE", mode="Field+Angle", span=("-100", "100", "100"), outer="0, 10"), "this scan sets the PPMS field and turns its rotator."),
                             (dict(measurement="SHHV-field", mode="Field", span=("-100", "100", "100")), "this scan sets the PPMS field."),
                             (dict(measurement="AHE", mode="Field+Current", span=("-100", "100", "100"), outer="0.5, 2"), "this scan sets the PPMS field."),
                             (dict(measurement="Switch-IP", mode="Switch-loop", span=("2", "-2", "2"), outer="300"), "this scan sets the PPMS field.")):
            with self.subTest(mode=kwargs["mode"]):
                h = self.make(**kwargs)
                h.tab.ppms_control_safety_var.set(False)
                self.start(h)
                h.showerror.assert_called_once()
                self.assertEqual(h.showerror.call_args.args, ("SHHV scan", "Tick the safety confirmation of the PPMS tab first: " + text))
                self.assert_not_started(h)

    def test_start_with_the_pages_own_safety_tick_off(self):
        h = self.make(mode="Angle+Field", outer="100")
        h.panel.ppms_control_safety_var.set(False)
        self.start(h)
        h.showerror.assert_called_once()
        self.assertIn("safety confirmation first", h.showerror.call_args.args[1])
        self.assert_not_started(h)

    def test_no_to_the_question_starts_nothing(self):
        h = self.make(mode="Angle+Field", outer="100")
        h.askyesno.return_value = False
        self.start(h)
        h.askyesno.assert_called_once()
        self.assert_not_started(h, asked=True)

    def test_a_rotator_scan_without_the_qdinstrument_backend(self):
        for kwargs in (dict(mode="Angle+Field", outer="100"), dict(mode="Single-Angle", outer="100"), dict(mode="Angle+Current", outer=("0.5", "1", "0.5")),
                       dict(measurement="AHE", mode="Field+Angle", span=("-100", "100", "100"), outer="0, 10")):
            with self.subTest(mode=kwargs["mode"]):
                h = self.make(backend=MULTIPYVU, **kwargs)
                self.start(h)
                h.showerror.assert_called_once()
                self.assertEqual(h.showerror.call_args.args[0], "SHHV scan parameters")
                self.assertIn("PPMS rotator", h.showerror.call_args.args[1])
                self.assert_not_started(h)

    def test_switch_states_with_angles_without_the_qdinstrument_backend(self):
        h = self.make(measurement="Switch-IP", mode="Switch", backend=MULTIPYVU)
        type_states(h.panel, [("0", "100", "-2", "30"), ("90", "-50", "2", "50")])
        self.start(h)
        h.showerror.assert_called_once()
        self.assertIn("PPMS rotator", h.showerror.call_args.args[1])
        self.assert_not_started(h)

    def test_a_field_scan_runs_without_the_qdinstrument_backend(self):
        # The field goes through either backend; only the rotator needs QDInstrument.
        h = self.make(measurement="SHHV-field", mode="Field", span=("-100", "100", "100"), backend=MULTIPYVU)
        self.start(h)
        h.showerror.assert_not_called()
        self.assertEqual(self.field_commands(h), driven(-100, 0, 100) + [persistent_at_end(100)])
        self.assertEqual({r["stage_angle_deg"] for r in self.rows(h)}, {""}, "no rotator angle without QDInstrument: left blank")
        self.assertEqual(h.rotator.reads, 0)
        self.assertEqual(h.panel.ppms_field_scan_status_var.get(), "Completed; 6221 zeroed; PPMS field left as it was")

    def test_a_field_outside_the_ppms_limit(self):
        for kwargs, states in ((dict(mode="Angle+Field", outer="100, 89901"), None),
                               (dict(mode="Angle+Field", outer="-90000"), None),
                               (dict(mode="Single-Angle", outer="89900.5"), None),
                               (dict(mode="Angle+Current", outer=("0.5", "1", "0.5"), held_field="89901"), None),
                               (dict(measurement="SHHV-field", mode="Field", span=("-100", "89901", "100")), None),
                               (dict(measurement="AHE", mode="Field+Angle", span=("-90000", "100", "100"), outer="0, 10"), None),
                               (dict(measurement="AHE", mode="Field+Current", span=("-100", "90000", "100"), outer="0.5, 2"), None),
                               (dict(measurement="Switch-IP", mode="Switch-loop", span=("2", "-2", "2"), outer="89901"), None),
                               (dict(measurement="Switch-IP", mode="Switch"), [("", "89901", "2", "30"), ("", "0", "-2", "30")])):
            with self.subTest(mode=kwargs["mode"], typed=kwargs.get("outer"), span=kwargs.get("span")):
                h = self.make(**kwargs)
                if states:
                    type_states(h.panel, states)
                self.start(h)
                h.showerror.assert_called_once()
                self.assertEqual(h.showerror.call_args.args[0], "SHHV scan parameters")
                self.assertIn("89900", h.showerror.call_args.args[1])
                self.assert_not_started(h)

    def test_the_largest_field_is_accepted(self):
        h = self.make(mode="Single-Angle", outer="-89900", span=("0", "0", "5"))
        self.start(h)
        h.showerror.assert_not_called()
        self.assertEqual(self.field_commands(h), points(-89900))

    def test_a_rate_at_or_above_the_ppms_limit(self):
        for rate in ("150", "200", "0", "-10", "fast", ""):
            for kwargs in (dict(mode="Angle+Field", outer="100"), dict(measurement="SHHV-field", mode="Field", span=("-100", "100", "100"))):
                with self.subTest(rate=rate, mode=kwargs["mode"]):
                    h = self.make(rate=rate, **kwargs)
                    self.start(h)
                    h.showerror.assert_called_once()
                    self.assertEqual(h.showerror.call_args.args[0], "SHHV scan parameters")
                    self.assertRegex(h.showerror.call_args.args[1], "below 150 Oe/s|Rate Oe/s must be a number")
                    self.assert_not_started(h)

    def test_a_rate_just_below_the_limit_is_sent_as_typed(self):
        h = self.make(mode="Single-Angle", outer="100", span=("0", "0", "5"), rate="149.5")
        self.start(h)
        h.showerror.assert_not_called()
        self.assertEqual(self.field_commands(h), points(100, rate=149.5))

    def test_an_angle_outside_the_limit(self):
        for kwargs, states in ((dict(mode="Angle+Field", outer="100", span=("0", "371", "1")), None),
                               (dict(mode="Angle+Current", outer=("0.5", "1", "0.5"), span=("-10.5", "0", "0.5")), None),
                               (dict(mode="Single-Angle", outer="100", span=("400", "400", "5")), None),
                               (dict(measurement="AHE", mode="Field+Angle", span=("-100", "100", "100"), outer="0, 371"), None),
                               (dict(measurement="Switch-IP", mode="Switch"), [("371", "100", "2", "30"), ("0", "0", "-2", "30")])):
            with self.subTest(mode=kwargs["mode"]):
                h = self.make(**kwargs)
                if states:
                    type_states(h.panel, states)
                self.start(h)
                h.showerror.assert_called_once()
                self.assertEqual(h.showerror.call_args.args[0], "SHHV scan parameters")
                self.assertIn("-10 to 370", h.showerror.call_args.args[1])
                self.assert_not_started(h)

    def test_the_whole_turn_is_accepted(self):
        h = self.make(mode="Single-Angle", outer="100", span=("0", "360", "180"))
        self.start(h)
        h.showerror.assert_not_called()
        self.assertEqual(self.moves(h), [0.0, 180.0, 360.0])
        self.assertIn(len(h.rotator.moves), (400, 401))
        # (0.01 more between two commanded angles where a new turn starts from the simulated readback, 0.01 high)
        self.assertLessEqual(max(abs(b[0] - a[0]) for a, b in zip(h.rotator.moves, h.rotator.moves[1:])), 0.9 + 0.011)
        # The turning ends at the first step whose readback is within 0.06 degrees of the angle asked for (here one step
        # before -360, the simulated rotator reading 0.01 degrees high), so the last angle is within that window.
        angles = [float(r["stage_angle_deg"]) for r in self.rows(h)]
        for angle, target in zip(angles, (0.0, 180.0, 360.0)):
            self.assertAlmostEqual(angle, target, delta=0.06)
        self.assertEqual(angles, [h.log[index][2] for index, entry in enumerate(h.log) if entry[:2] == ("stage", "at")], "the angle read back")

    def test_a_rotator_that_is_not_at_target_at_start(self):
        h = self.make(mode="Angle+Field", outer="100")
        h.rotator.status = "Moving"
        self.start(h)
        self.assertEqual(self.field_commands(h), [])
        self.assertEqual(h.rotator.moves, [])
        self.assertFalse(h.panel.ppms_field_scan_running)
        self.assertIn("The PPMS rotator reports Moving at +0.000°, so no move is sent: check MultiVu", h.showerror.call_args.args[1])
        self.assertIs(h.state.environment_busy, False)


class ButtonsAndIdleTests(Scans):
    def test_the_idle_reading_shows_the_ppms_tabs_cached_reading_without_asking_the_ppms(self):
        h = self.make(mode="Angle+Field", outer="100")
        panel = h.panel
        h.state.last_readback = {"field_oe": 1234.56, "field_status": "Persistent", "angle_deg": 12.3456, "temperature_k": 300.0}
        panel.ppms_poll_inflight = False
        panel._ppms_poll_timer()
        self.pump(h)
        self.assertEqual(h.remote.reads, 0, "the PPMS is not asked")
        self.assertEqual(h.rotator.reads, 0)
        self.assertEqual(panel.rte_field_live.get(), "PPMS field: +1234.6 Oe (Persistent)")
        self.assertEqual(panel.rte_stage_live.get(), "Rotator: +12.346°")
        self.assertEqual(panel.rte_drive_live.get(), "+1234.6 Oe Persistent")
        self.assertIs(h.state.environment_busy, False, "the idle reading does not hold the PPMS tab")
        self.assertEqual(h.tab.ui_calls, [])
        self.assertIn(1000, [item[0] for item in h.root.pending], "the next reading in 1 s")

    def test_the_idle_reading_with_no_ppms_and_before_the_first_reading(self):
        h = self.make(mode="Angle+Field", outer="100")
        panel = h.panel
        panel._ppms_poll_timer()
        self.pump(h)
        self.assertEqual((panel.rte_field_live.get(), panel.rte_stage_live.get()),
                         ("PPMS field: waiting for the PPMS tab's reading", "Rotator: waiting for the PPMS tab's reading"))
        h.remote.connected = False
        h.state.last_readback = {"field_oe": 5.0, "field_status": "Persistent"}
        panel._ppms_poll_timer()
        self.pump(h)
        self.assertEqual((panel.rte_field_live.get(), panel.rte_stage_live.get()),
                         ("PPMS: not connected (connect it in the PPMS tab)", "Rotator: PPMS not connected"))
        self.assertEqual(h.remote.reads, 0)

    def test_the_idle_reading_without_qdinstrument(self):
        h = self.make(mode="Angle+Field", outer="100", backend=MULTIPYVU)
        h.state.last_readback = {"field_oe": 5.0, "field_status": "Holding (driven)"}
        h.panel._ppms_poll_timer()
        self.pump(h)
        self.assertEqual((h.panel.rte_field_live.get(), h.panel.rte_stage_live.get()),
                         ("PPMS field: +5.0 Oe (Holding (driven))", "Rotator: needs the QDInstrument backend"))

    def test_go_turns_the_rotator_and_holds_the_ppms_tab(self):
        h = self.make(mode="Angle+Field", outer="100")
        panel = h.panel
        panel._rte_stage_move(2.0)
        self.pump(h)
        h.showerror.assert_not_called()
        self.assertEqual([entry[2:5] for entry in h.log if entry[0] == "rotator"], [(0.9, 0, 2.0), (1.8, 0, 2.0), (2.0, 0, 2.0)])
        self.assertEqual([entry[-2] for entry in h.log if entry[0] == "rotator"], [True, True, True], "the PPMS tab was held during the move")
        self.assertEqual(h.tab.ui_calls, [(True, True), (True, False)])
        self.assertIs(h.state.environment_busy, False)
        self.assertEqual(self.field_commands(h), [])
        self.assertEqual(panel.rte_stage_live.get(), "Rotator: +2.010°")

    def test_go_is_refused_without_the_ppms_tabs_safety_tick_or_while_the_tab_is_busy(self):
        h = self.make(mode="Angle+Field", outer="100")
        h.tab.ppms_control_safety_var.set(False)
        h.panel._rte_stage_move(2.0)
        self.pump(h)
        self.assertEqual(h.showerror.call_args.args, ("SHHV rotator", "Tick the safety confirmation of the PPMS tab first: this turns the PPMS rotator."))
        self.assertEqual(h.rotator.moves, [])
        h.tab.ppms_control_safety_var.set(True)
        h.state.scan_running = True
        h.panel._rte_stage_move(2.0)
        self.pump(h)
        self.assertEqual(h.showinfo.call_args.args, ("SHHV", "A scan of the PPMS tab is running. Wait for it to end, or stop it there, then try again here."))
        self.assertEqual(h.rotator.moves, [])
        self.assertEqual(h.tab.ui_calls, [])
        self.assertEqual(h.log, [])

    def test_ppms_to_0_oe_zeroes_the_field_persistent(self):
        h = self.make(mode="Angle+Field", outer="100")
        h.remote.set_field(700.0, 100.0, LINEAR, DRIVEN)
        h.remote.commands.clear()
        h.log.clear()
        h.panel._rte_zero()
        self.pump(h)
        self.assertEqual(self.field_commands(h), [ZERO_COMMAND])
        self.assertEqual(h.remote.status(), "Persistent")
        self.assertIn("PPMS", h.panel.rte_drive_live.get())

    def test_ppms_to_0_oe_shows_the_field_in_the_live_readings_on_its_way(self):
        # User, 2026-12-08, with a figure of Live readings stuck at -30000 Oe: "when set PPMS to 0 Oe, the live readings
        # should also work!"
        h = self.make(mode="Angle+Field", outer="100")
        h.remote.set_field(700.0, 100.0, LINEAR, DRIVEN)
        h.remote.commands.clear()
        h.log.clear()
        tab, shown, real_set = h.tab, [], h.tab.ppms_field_var.set
        tab.ppms_field_var.set = lambda value: (shown.append(value), real_set(value))
        h.panel._rte_zero()
        self.pump(h)
        self.assertEqual(self.field_commands(h), [ZERO_COMMAND])
        self.assertGreater(len(shown), 1, "the Live readings follow the 0 Oe ramp, not only its last read")
        self.assertEqual(tab.ppms_field_status_var.get(), "Status: " + h.remote.read_environment()["field_status"])
        self.assertEqual(float(tab.ppms_field_var.get().split()[0]), float(h.remote.read_environment()["field_oe"]))

    def test_ppms_to_0_oe_during_a_scan_that_did_not_set_the_field(self):
        # User, 2026-12-07: "only the "PPMS to 0 Oe" button will takes field to 0 Oe pls!": the press always ends at 0 Oe.
        h = self.make(measurement="NLH", mode="Current", span=("0.5", "1.5", "0.5"))
        panel, real = h.panel, h.panel._average_ppms_transport_sample

        def average(*args):
            panel._rte_zero()
            return real(*args)
        panel._average_ppms_transport_sample = average
        self.start(h)
        self.pump(h)
        self.assertEqual(self.field_commands(h), [ZERO_COMMAND], "the scan set no field, yet the press takes it to 0 Oe once the scan has ended")
        self.assertEqual(panel.rte_drive_live.get(), "PPMS field: 0 Oe, Persistent")

    def test_ppms_to_0_oe_pressed_after_the_ends_field_step(self):
        h = self.make(mode="Angle+Field", outer="100", span=("0", "10", "10"))
        panel, real = h.panel, h.panel._rte_zero_outputs_after_scan

        def end():
            results = real()
            panel._rte_zero()           # the scan still runs: its end's field step has passed
            return results
        panel._rte_zero_outputs_after_scan = end
        self.start(h)
        self.pump(h)
        self.assertEqual(self.field_commands(h), points(100) + [ZERO_COMMAND], "the 0 Oe follows once the scan has ended")
        self.assertEqual(h.remote.commands.count(ZERO_COMMAND), 1)

    def test_ppms_to_0_oe_sends_nothing_while_the_ppms_tab_runs_a_scan(self):
        h = self.make(mode="Angle+Field", outer="100")
        h.state.scan_running = True
        h.panel._rte_zero()
        self.pump(h)
        self.assertEqual(self.field_commands(h), [], "the PPMS tab's scan owns the field")

    def test_ppms_to_0_oe_holds_the_ppms_tab_busy_while_it_ramps(self):
        h = self.make(mode="Angle+Field", outer="100")
        h.panel._rte_zero()
        self.pump(h)
        self.assertEqual(self.field_commands(h), [ZERO_COMMAND])
        self.assertEqual([entry[-2] for entry in h.log if entry[0] == "ppms"], [True], "the PPMS tab was held during the zeroing")


if __name__ == "__main__":
    unittest.main()
