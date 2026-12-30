"""The measurements of Transport_RT (user, 2026-11-27: "split SHHV and
Switch to two modes. also add modes named NLH, AHE, PHE. In the order: PHE,
AHE, NLH, SHHV, Switch pls. PHE-scan: angle+field, angle+current; AHE-scan:
field, field+angle, field+current; NLH-scan: current; SHHV-scan: angle+field,
angle+current; Switch-scan: switch, switch-loop, switch2. the others remain
the same. put scan on the left side and settings in the right side pls.").
Then "rename the switch to switch-OOP" (the tab; its scans keep their names)
and, with a figure of the page, "default settings use fig in switch mode in
RT": what the Switch-OOP tab starts with.

They are tabs of one page, so the instruments stay connected when the
measurement changes: the page's tab is the chosen measurement's, and choosing
another tab moves the page there and offers that measurement's scans.  Nothing
else follows the measurement: the settings, harmonics and scans are as before.
The saved rows and the run's settings name the measurement.

These tests use test_rte_angle_end_to_end's harness (stand-in widgets, no
window); test_rt_measurement_tabs.py builds the real window for the tabs."""
import json
import csv
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import test_rte_angle_end_to_end as ete
from test_ppms_motor_debug import app

setUpModule, tearDownModule = ete.setUpModule, ete.tearDownModule

MEASUREMENTS = {
    "PHE": ("Angle+Field", "Angle+Current"),
    "SHHV": ("Angle+Field", "Single-Angle", "Angle+Current"),
    "SSE": ("Field", "Field+Angle", "Field+Current"),
    "Switch-IP": ("Switch", "Switch-loop", "Switch2"),
    "NLH": ("Current",),
    "AHE": ("Field", "Field+Angle", "Field+Current"),
    "Switch-OOP": ("Switch", "Switch-loop", "Switch2"),
    "Auto-SHHV-1I": ("Angle+Field", "Single-Angle", "Angle+Current"),
    "Auto-SHHV-4I": ("Angle+Field", "Single-Angle", "Angle+Current"),
    "Auto-Switch-IP-FF": ("Angle+Field", "Field", "Switch", "Switch-loop"),
    "Auto-Switch-OOP": ("Field", "Switch", "Switch-loop"),
    "Auto-Switch-OOP-FF": ("Field", "Switch", "Switch-loop"),
}


class TheTable(unittest.TestCase):
    def test_the_measurements_their_order_and_their_scans_are_the_users(self):
        self.assertEqual(dict(app.RTE_MEASUREMENTS), MEASUREMENTS)
        self.assertEqual(tuple(app.RTE_MEASUREMENTS), ("PHE", "SHHV", "SSE", "Switch-IP", "NLH", "AHE", "Switch-OOP", "Auto-SHHV-1I", "Auto-SHHV-4I", "Auto-Switch-IP-FF", "Auto-Switch-OOP", "Auto-Switch-OOP-FF"))

    def test_every_scan_is_one_the_page_has(self):
        for name, scans in app.RTE_MEASUREMENTS.items():
            for scan in scans:
                self.assertIn(scan, app.RTE_SCAN_MODES, name)

    def test_the_program_starts_on_shhv_where_the_start_up_settings_belong(self):
        self.assertEqual(app.RTE_DEFAULT_MEASUREMENT, "Auto-SHHV-1I", 'user, 2026-12-19: "default to auto-SHHV module"')
        self.assertIn(app.RTE_DEFAULT_SCAN_MODE, app.RTE_MEASUREMENTS["SHHV"])


class ThePage(unittest.TestCase):
    def page(self):
        # The stand-in plots cannot be drawn on: what a scan change would redraw is left out.
        guard = patch.object(app.CombinedControlApp, "_draw_nonlocal_series")
        guard.start()
        self.addCleanup(guard.stop)
        panel = ete.build_page(kepco=False)
        # The program opens on Auto-SHHV since 2026-12-19; these tests are about the tabs from SHHV on.
        self.assertEqual(panel.rte_measurement, "Auto-SHHV-1I", 'user, 2026-12-19: "when open the Tranport-RT program, default to auto-SHHV module pls."')
        self.assertEqual(tuple(panel.rte_scan_mode_combo.options["values"]), MEASUREMENTS["Auto-SHHV-1I"])
        self.assertTrue(str(panel.ppms_plot_frame.options["text"]) == "Auto-SHHV-1I plots")
        self.assertTrue(panel.rte_set_measurement("SHHV"))
        return panel

    @staticmethod
    def loop_in_oop(panel):
        """Switch-OOP on Switch-loop, the scan it opens on since 2026-12-28; it comes back on the scan it was left on."""
        panel.rte_set_measurement("Switch-OOP")
        panel.ppms_simple_mode.set("Switch-loop")
        panel._rte_mode_changed()

    @classmethod
    def loop_in_both(cls, panel):
        """Switch-loop chosen in both Switch tabs (Switch-IP opens on the Switch scan too since 2026-12-05); ends on Switch-OOP."""
        for name in ("Switch-IP", "Switch-OOP"):
            panel.rte_set_measurement(name)
            panel.ppms_simple_mode.set("Switch-loop")
            panel._rte_mode_changed()

    def test_it_starts_on_shhv_with_shhvs_scans_and_the_start_up_scan(self):
        panel = self.page()
        self.assertEqual(panel.rte_measurement, "SHHV")
        self.assertEqual(tuple(panel.rte_scan_mode_combo.options["values"]), MEASUREMENTS["SHHV"])
        self.assertEqual(panel.ppms_simple_mode.get(), "Angle+Field")
        self.assertTrue(str(panel.ppms_plot_frame.options["text"]) == "SHHV plots")

    def test_each_measurement_offers_its_scans_and_starts_on_its_first(self):
        """Switch-OOP opens on Switch-loop, the scan of the user's figure of
        2026-12-28 (Switch from 2026-11-28 to then)."""
        panel = self.page()
        for name in ("Switch-OOP", "NLH", "AHE", "PHE", "SHHV"):
            self.assertTrue(panel.rte_set_measurement(name))
            self.assertEqual(panel.rte_measurement, name)
            self.assertEqual(tuple(panel.rte_scan_mode_combo.options["values"]), MEASUREMENTS[name])
            self.assertEqual(panel.ppms_simple_mode.get(), "Switch-loop" if name == "Switch-OOP" else MEASUREMENTS[name][0])
            self.assertTrue(str(panel.ppms_plot_frame.options["text"]) == f"{name} plots")

    def test_a_new_scan_is_set_up_as_choosing_it_in_the_list_does(self):
        panel = self.page()
        panel.rte_set_measurement("AHE")
        self.assertEqual([v.get() for v in panel.ppms_simple_range], ["-3", "3", "0.1"])
        self.assertTrue(panel.rte_round_trip.get())
        self.assertEqual(panel.rte_scan_units.get(), "LS643 A")
        panel.rte_set_measurement("NLH")
        self.assertEqual([v.get() for v in panel.ppms_simple_range], ["0.01", "1", "0.01"])
        self.assertEqual(panel.rte_scan_units.get(), "6221 mA RMS")
        panel.rte_set_measurement("Switch-OOP")
        self.assertEqual(([w.grid_removed for w in panel.rte_pulse_widgets], panel.rte_states_frame.grid_removed), ([False] * 5, True), "Switch-loop: one Pulse us box, no table")
        panel.ppms_simple_mode.set("Switch")
        panel._rte_mode_changed()
        self.assertEqual([w.grid_removed for w in panel.rte_pulse_widgets], [False, True, True, False, False], "Switch: the width is each state's")
        self.assertFalse(panel.rte_states_frame.grid_removed)

    def test_the_plots_are_those_of_the_tabs_harmonic_whatever_tab_was_before(self):
        """User, 2026-12-28, with a figure of a running Switch-loop: "the switch-OOP seem not correct because the UI show 2nd
        harmonic and no results show in first row."  From AHE, on the 1st harmonic too, the plots stayed those of the start-up 2nd."""
        workflows = {*app.RTE_AUTO_TABS, *app.RTE_ASW_TABS}
        for first in MEASUREMENTS:
            for name in MEASUREMENTS:
                if name == first or name in workflows:
                    continue
                panel = self.page()
                panel.rte_set_measurement(first)
                for visit in ("the first", "with its kept boxes"):
                    panel.rte_set_measurement(name)
                    with self.subTest(first=first, name=name, visit=visit):
                        order = int(panel.ppms_transport_harmonic_a_var.get())
                        shown = {key[0] for key, frame in panel.ppms_harmonic_plot_frames.items() if not frame.grid_removed and key[1] == "x"}
                        self.assertEqual(shown, {order})
                        self.assertTrue(str(panel.ppms_harmonic_plot_frames[(order, "x")].options["text"]).startswith(app.PPMS_HARMONIC_LABELS[order]))
                        self.assertEqual(panel._switch_time_order()[0], order)
                    panel.rte_set_measurement(first)

    def test_a_measurement_keeps_the_scan_it_was_left_on(self):
        panel = self.page()
        panel.rte_set_measurement("Switch-OOP")
        panel.ppms_simple_mode.set("Switch2")
        panel._rte_mode_changed()
        panel.rte_set_measurement("AHE")
        panel.ppms_simple_mode.set("Field+Current")
        panel._rte_mode_changed()
        panel.rte_set_measurement("Switch-OOP")
        self.assertEqual(panel.ppms_simple_mode.get(), "Switch2")
        panel.rte_set_measurement("AHE")
        self.assertEqual(panel.ppms_simple_mode.get(), "Field+Current")

    def test_a_typed_range_is_the_tabs_own_also_on_a_scan_both_tabs_have(self):
        """SHHV and PHE both offer Angle+Field.  Until 2026-12-01 a range
        typed in one came along to the other; now each tab has its own
        (user: "make the all boxes in the RT program separate too pls")."""
        panel = self.page()
        for variable, value in zip(panel.ppms_simple_range, ("10", "-80", "2")):
            variable.set(value)
        self.assertTrue(panel.rte_set_measurement("PHE"))
        self.assertEqual(panel.ppms_simple_mode.get(), "Angle+Field")
        self.assertEqual([v.get() for v in panel.ppms_simple_range], list(app.RTE_ANGLE_DEFAULT_RANGE))
        self.assertTrue(panel.rte_set_measurement("SHHV"))
        self.assertEqual([v.get() for v in panel.ppms_simple_range], ["10", "-80", "2"])

    BOXES_OF_THE_PROGRAM = ("rte_drive_target", "rte_voltage_limit", "rte_magnet_rate", "rte_stage_target", "rte_field_target", "rte_field_tolerance",
                            "ppms_transport_compliance_var")

    @staticmethod
    def boxes(panel):
        return {key: variable.get() for key, variable in panel._rte_tab_boxes().items()}

    def test_every_box_of_the_scan_and_settings_boxes_is_each_tabs_own(self):
        """User, 2026-12-01: "make the all boxes in the RT program separate
        too pls".  A tab opens with its start-up values whatever was typed
        elsewhere, and comes back with what was typed in it.  The magnet's
        and the stage's boxes, Set field and the safety tick are the
        program's."""
        fresh = {}
        for name in app.RTE_MEASUREMENTS:
            panel = self.page()
            panel.rte_set_measurement(name)
            fresh[name] = (panel.ppms_simple_mode.get(), self.boxes(panel))
        # Every box of the lists is on the page, and the lists name every entry of the two boxes but the program's.
        keys = set(fresh["SHHV"][1])
        self.assertTrue(set(app.RTE_TAB_BOXES) <= keys)
        for group, count in (("ppms_simple_range", 3), ("ppms_lockin_selection", 3), ("rte_state_vars", app.SWITCH_STATES_MAX * len(app.SWITCH_STATE_COLUMNS)),
                             ("rte_outer_ranges", sum(len(row["defaults"]) for row in app.RTE_OUTER_ROWS.values()))):
            self.assertEqual(sum(key.startswith(group + "/") for key in keys), count, group)
        # Every entry, list and tick of the Scan and Settings boxes is a tab's or one named as the program's:
        # a box added later cannot stay shared unnoticed.
        panel = self.page()
        own = {id(variable): key for key, variable in panel._rte_tab_boxes().items()}
        programs = {id(getattr(panel, name)) for name in self.BOXES_OF_THE_PROGRAM} | {id(panel.ppms_control_safety_var), id(panel.ppms_simple_mode)} | {id(v) for v in (*panel.rte_matrix_pad_vars, *panel.rte_four_ticks)}  # the ticks are in Auto-SHHV-4I's box only; the pads are wired once: the program's
        widgets = [widget for widget, _state in (*panel.rte_edit_widgets, *panel.ppms_lockin_choice_widgets)] + [panel.zurich_harmonic_combo, panel.zurich_select]
        shown = [options.get("textvariable") or options.get("variable") for options in (getattr(widget, "options", {}) for widget in widgets)]
        shown = [variable for variable in shown if variable is not None]
        self.assertGreater(len(shown), 60)
        for variable in shown:
            self.assertTrue(id(variable) in own or id(variable) in programs, variable.get())
        # The other way round: every box of a tab is on the page.  Eight are shown by pointing an entry the page already
        # has at them when their scan is chosen (nine with Angle+W-Field 2026-12-04 to 12-07, eight again since) (the Avtech's and Switch2's, and the other scans' outer field lists).
        # SR830-3's harmonic box is no longer on the page (user, 2026-12-06: "delete SR830-3 in all module in RT program").
        self.assertEqual(sorted(key for number, key in own.items() if number not in {id(variable) for variable in shown}),
                         ["ppms_transport_harmonic_c_var", "rte_avtech_count", "rte_avtech_width_ns", "rte_outer_ranges/Field+Angle/0", "rte_outer_ranges/Field+Current/0", "rte_outer_ranges/Single-Angle/0",
                          "rte_outer_ranges/Switch-loop/0", "rte_outer_ranges/Switch/0", "rte_outer_ranges/Switch2/0", "rte_switch2_pulses_var"])
        typed = {}
        for round_number, order in enumerate((("SHHV", "PHE", "AHE", "NLH", "Switch-OOP", "Switch-IP"), ("Switch-IP", "NLH", "SHHV", "Switch-OOP", "PHE", "AHE"))):
            for name in order:
                self.assertTrue(panel.rte_set_measurement(name), name)
                # First time: what a newly started program shows on this tab.  Later: what was typed here.
                self.assertEqual((panel.ppms_simple_mode.get(), self.boxes(panel)), typed.get(name, fresh[name]), (round_number, name))
                scan, tab = app.RTE_MEASUREMENTS[name][-1], list(app.RTE_MEASUREMENTS).index(name)
                panel.ppms_simple_mode.set(scan)
                panel._rte_mode_changed()
                for index, (key, variable) in enumerate(panel._rte_tab_boxes().items()):
                    if key.startswith("ppms_lockin_selection/") or key == "rte_round_trip":
                        variable.set((index + tab + round_number) % 2 == 0)
                    elif "harmonic" in key:
                        variable.set(str(1 + (index + tab + round_number) % 3))
                    elif key == "rte_states_count":
                        variable.set(str(2 + (tab + round_number) % 4))
                    else:
                        variable.set(f"{tab}{round_number}.{index}")
                typed[name] = (scan, self.boxes(panel))
        self.assertEqual(len({str(sorted(boxes.items())) for _scan, boxes in typed.values()}), len(typed))

    def test_the_magnets_and_the_stages_boxes_and_the_safety_tick_are_the_programs(self):
        """A limit typed for the magnet or the sample must not go back to
        its start-up value in the next tab: Magnet current A, Voltage limit V,
        Rate A/s, Compliance V (100 V at start-up), Stage, Set field and its
        tolerance, and the safety tick, are not a tab's."""
        panel = self.page()
        self.assertFalse(set(self.BOXES_OF_THE_PROGRAM) & (set(app.RTE_TAB_BOXES) | set(app.RTE_TAB_BOX_GROUPS)))
        for index, name in enumerate(self.BOXES_OF_THE_PROGRAM):
            getattr(panel, name).set(f"0.{index + 1}")
        panel.ppms_control_safety_var.set(True)
        for name in ("PHE", "Switch-OOP", "SHHV", "PHE"):
            panel.rte_set_measurement(name)
            self.assertEqual([getattr(panel, box).get() for box in self.BOXES_OF_THE_PROGRAM], [f"0.{index + 1}" for index in range(len(self.BOXES_OF_THE_PROGRAM))], name)
            self.assertTrue(panel.ppms_control_safety_var.get(), name)

    def test_a_tab_change_applies_only_the_harmonics_it_alters(self):
        """A harmonic box a tab change alters is applied as choosing in it
        is; a box it leaves alone is not, and the other boxes send nothing."""
        panel = self.page()
        with patch.object(type(panel), "_rte_apply_tab_harmonics") as apply, patch.object(type(panel), "_rte_submit") as submit, \
                patch.object(type(panel), "_ppms_apply_selected_harmonic") as chosen, patch.object(type(panel), "_apply_ppms2_zurich_harmonic") as zurich:
            panel.rte_set_measurement("NLH")                      # the same harmonics and ticks as SHHV
            self.assertEqual(apply.call_args_list, [])
            panel.rte_set_measurement("PHE")                      # SR830-1 on the 1st harmonic
            self.assertEqual([call.args for call in apply.call_args_list], [(["830_a"], False)])
            # SR830-2 stands in for the deleted SR830-3 (user, 2026-12-06: "delete SR830-3 in all module in RT program").
            panel.ppms_transport_harmonic_b_var.set("1")
            panel.zurich_harmonic.set("1")
            panel.ppms_lockin_selection["830_b"].set(True)
            for name in self.BOXES_OF_THE_PROGRAM:
                getattr(panel, name).set("0.25")
            for variable in (panel.ppms_transport_current_var, panel.ppms_transport_frequency_var, panel.rte_pulse_current_ma, *panel.ppms_simple_range):
                variable.set("7")
            apply.reset_mock()
            panel.rte_set_measurement("AHE")                      # harmonic 1 on SR830-1 as in PHE
            self.assertEqual([call.args for call in apply.call_args_list], [(["830_b"], True)])
            panel.rte_set_measurement("NLH")
            apply.reset_mock()
            panel.ppms_lockin_selection["830_b"].set(True)
            panel.rte_set_measurement("SHHV")                     # only a Measure tick differs: the plots are laid out again
            self.assertEqual([call.args for call in apply.call_args_list], [([], False)])
            # Nothing reached an instrument any other way.
            self.assertEqual((submit.call_args_list, chosen.call_args_list, zurich.call_args_list), ([], [], []))

    def test_a_tab_change_sets_every_connected_sr830_whose_harmonic_it_alters(self):
        """The page is busy from the first write on, so the SR830s a tab
        change alters are set in one job (one job each would set only the
        first).  An SR830 that is not connected, or whose box the tab change
        leaves alone, gets nothing."""
        panel = self.page()
        panel.post_ui = lambda callback: callback()
        panel._rte_set_harmonic = Mock()
        for key in app.PPMS_SR830_KEYS:
            panel.ppms_instrument_controllers[key] = Mock(connected=True)

        def sent():
            calls = [call.args for call in panel._rte_set_harmonic.call_args_list]
            panel._rte_set_harmonic.reset_mock()
            return calls
        panel.rte_set_measurement("Switch-OOP")
        self.assertEqual(sent(), [("830_a", 1)])
        panel.rte_set_measurement("PHE")                          # the 1st harmonic too: nothing to send
        self.assertEqual(sent(), [])
        panel.ppms_transport_harmonic_b_var.set("3")
        panel.rte_set_measurement("SHHV")
        # Two SR830s since the user's 2026-12-06 request (SR830-3 deleted in RT).
        self.assertEqual(sent(), [("830_a", 2), ("830_b", 2)])
        self.assertFalse(panel.ppms_environment_busy)
        panel.ppms_instrument_controllers["830_b"].connected = False
        panel.rte_set_measurement("PHE")
        self.assertEqual(sent(), [("830_a", 1)])
        # While the page is busy nothing is sent (a tab change is refused then anyway).
        panel.ppms_environment_busy = True
        panel._rte_apply_tab_harmonics(["830_a"], False)
        self.assertEqual(sent(), [])

    def test_a_cleared_loops_box_does_not_stop_the_tab_change(self):
        """Loops is a whole number: an empty box cannot be read.  The tab
        still changes, and the tab that was left comes back with its
        start-up Loops."""
        panel = self.page()
        loops = panel.ppms_field_scan_loop_var
        with patch.object(loops, "get", side_effect=app.tk.TclError('expected integer but got ""')):
            self.assertTrue(panel.rte_set_measurement("PHE"))
            self.assertEqual(panel.rte_measurement, "PHE")
        self.assertEqual(str(loops.get()), "1")
        loops.set(4)
        self.assertTrue(panel.rte_set_measurement("SHHV"))
        self.assertEqual(str(loops.get()), "1")
        self.assertTrue(panel.rte_set_measurement("PHE"))
        self.assertEqual(str(loops.get()), "4")

    def test_a_running_scan_or_a_busy_page_keeps_the_measurement(self):
        for flag in ("ppms_field_scan_running", "ppms_environment_busy", "rte_stage_prompt_open", "rte_closed"):
            panel = self.page()
            setattr(panel, flag, True)
            self.assertFalse(panel.rte_set_measurement("Switch-OOP"), flag)
            self.assertEqual(panel.rte_measurement, "SHHV", flag)
            self.assertEqual(tuple(panel.rte_scan_mode_combo.options["values"]), MEASUREMENTS["SHHV"], flag)
            self.assertEqual(panel.ppms_simple_mode.get(), "Angle+Field", flag)
            # The measurement it is on is not a change.
            self.assertTrue(panel.rte_set_measurement("SHHV"), flag)

    def test_a_name_that_is_no_measurement_changes_nothing(self):
        panel = self.page()
        self.assertFalse(panel.rte_set_measurement("Log"))
        self.assertEqual(panel.rte_measurement, "SHHV")

    def test_nothing_else_follows_the_measurement(self):
        """ "the others remain the same": the read current, the harmonics and
        which lock-ins are measured are not the measurement's to change
        (PHE, AHE and the Switch tabs have start-up values of their own since:
        below)."""
        panel = self.page()

        def settings():
            return (panel.ppms_transport_current_var.get(), panel.ppms_transport_frequency_var.get(),
                    panel.ppms_transport_compliance_var.get(), panel.ppms_transport_harmonic_a_var.get(),
                    panel.ppms_transport_harmonic_b_var.get(),
                    panel.zurich_harmonic.get(), {key: v.get() for key, v in panel.ppms_lockin_selection.items()},
                    panel.ppms_page_name, {c.owner_scope for c in panel.rte_controllers.values()})
        before = settings()
        for name in ("NLH", "SHHV"):
            panel.rte_set_measurement(name)
            self.assertEqual(settings(), before, name)

    def shown(self, panel):
        return (panel.ppms_simple_mode.get(), [v.get() for v in panel.ppms_simple_range], str(panel.ppms_field_scan_loop_var.get()),
                panel.ppms_field_scan_stable_var.get(), panel.ppms_acquisition_time_var.get(), panel.rte_round_trip.get(),
                panel.rte_outer_ranges["Switch-loop"][0].get(), panel.rte_pulse_width_us.get(), panel.rte_pulse_count.get(),
                panel.ppms_transport_current_var.get(), panel.ppms_transport_frequency_var.get(),
                panel.ppms_transport_compliance_var.get(), panel.ppms_transport_harmonic_a_var.get())

    def test_the_switch_oop_tab_starts_as_the_users_figure(self):
        """User's figure, 2026-11-28 ("default use this settings in
        RT-Switch-OOP"): Switch-loop, 24 to -24 mA in 2 mA steps, 1 loop,
        Settle s 10, Acquire s 10, Round trip, 500 G.  From the figure of
        2026-11-27 (22 to -22, 30 s, 30 s, 200 G then): 1000 us pulses, 1
        pulse; read current 0.5 mA RMS at 317.3 Hz, compliance 100 V, SR830-1
        on the 1st harmonic and measured.  Figure of 2026-12-28 ("use this
        parameter for default in switch-OOP"): the tab opens on Switch-loop,
        8 to -8 mA in 1 mA, 0 G, 30 us."""
        panel = self.page()
        panel.rte_set_measurement("Switch-OOP")
        self.assertEqual(self.shown(panel), ("Switch-loop", ["8", "-8", "1"], "1", "10", "10", True, "0", "30", "1",
                                             "0.5", "317.3", "100", "1"))
        self.assertEqual({key: v.get() for key, v in panel.ppms_lockin_selection.items()},
                         {"830_a": True, "830_b": False, "zurich": False})  # no SR830-3 since the user's 2026-12-06 request
        self.assertEqual((panel.ppms_transport_harmonic_b_var.get(), panel.zurich_harmonic.get()), ("2", "1+2"))
        self.assertEqual(panel.rte_scan_units.get(), "6221 pulse mA")
        # The safety tick is the user's to make.
        self.assertFalse(panel.ppms_control_safety_var.get())
        # The plan: 8 down to -8 and back, 33 pulses.
        plan = [v for _l, _p, v in app.rte_scan_plan("Switch-loop", "8", "-8", "1", 1, True)]
        self.assertEqual((plan[0], plan[16], plan[-1], len(plan)), (8.0, -8.0, 8.0, 33))

    def test_the_switch_oop_tabs_switch_scan_has_the_figures_states(self):
        """User's figure, 2026-11-28 ("Switch-OOP default use the figure's settings"): the Switch scan, States 4,
        -360 deg / 1000 G / 0 mA, -270 / 200 / -10, -270 / 200 / 10, -360 / -1000 / 0, 50 us each; Settle s 10,
        Acquire s 10, Cycles 1, Pulses 1.  Figure of the table later that day ("switching default use this
        settings."): 600 G / 0 mA, 100 G / -17 mA, 100 G / 17 mA, -600 G / 0 mA at the same angles, 1000 us each.
        The other tabs show the table's own start-up states, a typed cell
        is its tab's, and the tab's Switch-loop values are as they were."""
        figure = [["-360", "600", "0", "1000"], ["-270", "100", "-17", "1000"], ["-270", "100", "17", "1000"], ["-360", "-600", "0", "1000"]]
        own = [list(row) for row in app.SWITCH_DEFAULT_STATES]
        panel = self.page()

        def table():
            return [[v.get() for v in row] for row in panel.rte_state_vars[:4]]
        self.assertEqual(table(), own)
        panel.rte_set_measurement("Switch-OOP")
        self.assertEqual(panel.ppms_simple_mode.get(), "Switch-loop", "the scan the tab opens on since 2026-12-28")
        panel.ppms_simple_mode.set("Switch")
        panel._rte_mode_changed()
        self.assertEqual((panel.rte_states_count.get(), table()), ("4", figure))
        self.assertEqual((panel.ppms_field_scan_stable_var.get(), panel.ppms_acquisition_time_var.get(), str(panel.ppms_field_scan_loop_var.get()),
                          panel.rte_pulse_count.get(), panel.ppms_transport_current_var.get(), panel.ppms_transport_harmonic_a_var.get()),
                         ("10", "10", "1", "1", "0.5", "1"))
        self.assertEqual([[v.get() for v in row] for row in panel.rte_state_vars[4:6]], [[""] * 4] * 2)
        self.assertFalse(panel.ppms_control_safety_var.get(), "the safety tick is the user's to make")
        # The states are ones the scan takes: they parse, and the stage turns (every state has an angle).
        states = app.rte_switch_states(table(), "4")
        self.assertEqual([(s["angle_deg"], s["field_g"], s["pulse_ma"], round(s["width_s"] * 1e6, 6)) for s in states],
                         [(-360.0, 600.0, 0.0, 1000.0), (-270.0, 100.0, -17.0, 1000.0), (-270.0, 100.0, 17.0, 1000.0), (-360.0, -600.0, 0.0, 1000.0)])
        # Switch-IP and the other tabs: the table's own states (30 us on Switch-IP); back: the figure's again.
        panel.rte_set_measurement("Switch-IP")
        self.assertEqual(table(), [["-90", "500", "0", "50"], ["-90", "-68", "-6", "50"], ["-90", "-68", "6", "50"], ["-90", "-500", "0", "50"]], "Switch-IP's own states since 2026-12-05")
        panel.rte_set_measurement("SHHV")
        self.assertEqual(table(), own)
        panel.rte_set_measurement("Switch-OOP")
        self.assertEqual((panel.ppms_simple_mode.get(), table()), ("Switch", figure))
        # A typed cell is the tab's (since 2026-12-01): Switch-IP shows its own table, Switch-OOP the typed cells again.
        panel.rte_state_vars[1][1].set("350")
        panel.rte_state_vars[2][3].set("80")
        panel.rte_set_measurement("Switch-IP")
        self.assertEqual(table(), [["-90", "500", "0", "50"], ["-90", "-68", "-6", "50"], ["-90", "-68", "6", "50"], ["-90", "-500", "0", "50"]])
        panel.rte_set_measurement("Switch-OOP")
        self.assertEqual(table(), [figure[0], ["-270", "350", "-17", "1000"], ["-270", "100", "17", "80"], figure[3]])
        # Switch-loop in this tab keeps the figure of the morning.
        panel.ppms_simple_mode.set("Switch-loop")
        panel._rte_mode_changed()
        self.assertEqual(([v.get() for v in panel.ppms_simple_range], panel.rte_outer_ranges["Switch-loop"][0].get()), (["8", "-8", "1"], "0"))

    def test_shhv_has_single_angle_at_200_g(self):
        """User, 2026-12-04: "add a single angle scan in SHHV, the field is only 200 Oe default."."""
        self.assertEqual([name for name, scans in app.RTE_MEASUREMENTS.items() if "Single-Angle" in scans], ["SHHV", "Auto-SHHV-1I", "Auto-SHHV-4I"])
        row = app.RTE_OUTER_ROWS["Single-Angle"]
        self.assertEqual((row["label"], row["defaults"], row["index_column"], row["listed"]), ("Outer field G:", ("200",), "outer_field_index", True))
        self.assertLessEqual(len(app.RTE_SCAN_NOTES["Single-Angle"]), 40)
        for table in (app.RTE_ANGLE_MODES, app.RTE_ANGLE_FIELD_MODES, app.RTE_STAGE_MODES, app.RTE_FIELD_OUTER_MODES, app.RTE_FIELD_LIST_MODES, app.RTE_SCAN_MODES):
            self.assertIn("Single-Angle", table)
        panel = self.page()
        panel.ppms_simple_mode.set("Single-Angle")
        panel._rte_mode_changed()
        self.assertIs(panel.rte_outer_list_entry.options["textvariable"], panel.rte_outer_ranges["Single-Angle"][0])
        self.assertEqual(panel.rte_outer_ranges["Single-Angle"][0].get(), "200")
        self.assertEqual(([v.get() for v in panel.ppms_simple_range], panel.ppms_field_scan_stable_var.get(), panel.ppms_acquisition_time_var.get(), panel.rte_round_trip.get()),
                         (["0", "-360", "5"], "1", "3", False))
        self.assertEqual(panel.rte_scan_note.get(), "Single-Angle: Stage °; field G")
        panel.ppms_simple_mode.set("Angle+Field")
        panel._rte_mode_changed()
        self.assertEqual(panel.rte_outer_ranges["Angle+Field"][0].get(), "7000, 5900, 4900, 4000, 3300, 2600, 2000, 1500, 1000")

    def test_shhv_angle_field_starts_with_the_users_fields_and_w_field_is_gone(self):
        """User, 2026-12-07: "7000 → 5900 → 5000 → 4100 → 3400 → 2800 → 2200 → 1700 → 1200 Oe use this for RT-SHHV scan
        field default sequence. delete the Wfield scan mode. only use this for Angle+Field scan pls."."""
        fields = "7000, 5900, 4900, 4000, 3300, 2600, 2000, 1500, 1000"  # since 2026-12-08 (user: "7000, 5900, 4900, 4000, 3300, 2600, 2000, 1500, 1000 for RT-SHHV default field sequence")
        self.assertEqual(app.RTE_OUTER_ROWS["Angle+Field"]["defaults"], (fields,))
        self.assertEqual([abs(v) for v in app.rte_outer_list_plan(fields)], [7000.0, 5900.0, 4900.0, 4000.0, 3300.0, 2600.0, 2000.0, 1500.0, 1000.0])
        self.assertLessEqual(7000.0, app.RTE_OUTER_FIELD_MAX_G)
        self.assertNotIn("Angle+W-Field", app.RTE_OUTER_ROWS)
        self.assertNotIn("Angle+W-Field", app.RTE_SCAN_NOTES)
        for table in (app.RTE_ANGLE_MODES, app.RTE_ANGLE_FIELD_MODES, app.RTE_ALTERNATING_MODES, app.RTE_STAGE_MODES, app.RTE_FIELD_OUTER_MODES,
                      app.RTE_FIELD_LIST_MODES, app.RTE_SCAN_MODES, *app.RTE_MEASUREMENTS.values()):
            self.assertNotIn("Angle+W-Field", table)
        panel = self.page()
        self.assertEqual(panel.rte_measurement, "SHHV")
        panel.ppms_simple_mode.set("Angle+Field")
        panel._rte_mode_changed()
        self.assertIs(panel.rte_outer_list_entry.options["textvariable"], panel.rte_outer_ranges["Angle+Field"][0])
        self.assertEqual(panel.rte_outer_ranges["Angle+Field"][0].get(), fields)
        # Every SHHV scan: Settle s 1, Acquire s 3 (user's figure, 2026-12-04: "use settle 1s acquire 3s for all SHHV scan's default settings pls.").
        for scan in app.RTE_MEASUREMENTS["SHHV"]:
            panel.ppms_simple_mode.set(scan)
            panel._rte_mode_changed()
            self.assertEqual((panel.ppms_field_scan_stable_var.get(), panel.ppms_acquisition_time_var.get()), ("1", "3"), scan)

    def test_the_phe_tab_starts_as_the_users_figure(self):
        """User's figure, 2026-11-27 ("default setting as the figure for PHE
        module"): Angle+Field 0 to -360 in 5, 1 loop, Settle s 0.5, no round
        trip; 1.5 mA RMS at 317.3 Hz, 100 V; SR830-1 on the 1st harmonic and
        the only one measured.  Figure of 2026-11-28 ("PHE default use these
        parameters pls."): Acquire s 2 (was 5), Outer field G 1000 (was 200).
        Figure with the Settings box, 2026-11-29 ("default use these settings
        for PHE in RT"): 0.5 mA RMS (was 1.5); magnet current 1 A, 10 mA /
        1000 us / 1 pulse and the harmonics were as in the figure already."""
        panel = self.page()
        panel.rte_set_measurement("PHE")
        self.assertEqual((panel.ppms_simple_mode.get(), [v.get() for v in panel.ppms_simple_range], str(panel.ppms_field_scan_loop_var.get()),
                          panel.ppms_field_scan_stable_var.get(), panel.ppms_acquisition_time_var.get(), panel.rte_round_trip.get(),
                          panel.rte_outer_ranges["Angle+Field"][0].get()),
                         ("Angle+Field", ["0", "-360", "5"], "1", "0.5", "2", False, "1000"))  # 1000 alone since 2026-12-06 (user: "default use 1k Oe for PHE")
        self.assertEqual((panel.ppms_transport_current_var.get(), panel.ppms_transport_frequency_var.get(),
                          panel.ppms_transport_compliance_var.get(), panel.rte_drive_target.get()), ("0.5", "317.3", "100", "1"))
        self.assertEqual((panel.ppms_transport_harmonic_a_var.get(), panel.ppms_transport_harmonic_b_var.get()), ("1", "2"))
        self.assertEqual({key: v.get() for key, v in panel.ppms_lockin_selection.items()},
                         {"830_a": True, "830_b": False, "zurich": False})  # no SR830-3 since the user's 2026-12-06 request
        self.assertEqual((panel.rte_pulse_current_ma.get(), panel.rte_pulse_width_us.get(), panel.rte_pulse_count.get()), ("10", "1000", "1"))
        self.assertFalse(panel.ppms_control_safety_var.get())
        # Two fields (200, 1000 since 2026-12-04): a turn of 73 angles at each.
        self.assertEqual(list(app.rte_outer_list_plan(panel.rte_outer_ranges["Angle+Field"][0].get())), [1000.0])
        # The figure shows Angle+Field: Angle+Current keeps the page's 5 s, and a typed time stays.
        panel.ppms_simple_mode.set("Angle+Current")
        panel._rte_mode_changed()
        self.assertEqual(panel.ppms_acquisition_time_var.get(), f"{app.RTE_ACQUISITION_S:g}")
        panel.ppms_simple_mode.set("Angle+Field")
        panel._rte_mode_changed()
        self.assertEqual(panel.ppms_acquisition_time_var.get(), "2")
        panel.ppms_acquisition_time_var.set("3")
        panel.rte_set_measurement("SHHV")
        panel.rte_set_measurement("PHE")
        self.assertEqual(panel.ppms_acquisition_time_var.get(), "3")

    def test_phes_field_and_harmonic_go_back_with_shhv_and_the_field_list_is_each_tabs_own(self):
        """User's figure of a list typed in one tab, 2026-12-01: "do not use
        the same outer field sequence for PHE and SHHV module pls. usually I
        need to use the different one."  The Angle+Field Outer field G list
        is the tab's: its start-up list, or what its box held when the tab
        was left (until then a typed list came along to the other tab)."""
        fields = app.RTE_OUTER_ROWS["Angle+Field"]["defaults"][0]
        panel = self.page()
        box = panel.rte_outer_ranges["Angle+Field"][0]
        self.assertEqual((box.get(), panel.ppms_transport_harmonic_a_var.get()), (fields, "2"))
        panel.rte_set_measurement("PHE")
        self.assertEqual((box.get(), panel.ppms_transport_harmonic_a_var.get(), panel.ppms_acquisition_time_var.get()), ("1000", "1", "2"))
        panel.rte_set_measurement("SHHV")
        self.assertEqual((box.get(), panel.ppms_transport_harmonic_a_var.get(), panel.ppms_acquisition_time_var.get()), (fields, "2", "3"))  # SHHV: Settle s 1, Acquire s 3 since 2026-12-04 (user's figure)
        # Typed in PHE: SHHV still shows its own list, and PHE has the typed one again.
        panel.rte_set_measurement("PHE")
        box.set("350, 700")
        panel.rte_set_measurement("SHHV")
        self.assertEqual(box.get(), fields)
        panel.rte_set_measurement("PHE")
        self.assertEqual(box.get(), "350, 700")
        # Typed in SHHV (the list of the user's figure): kept for SHHV through the other tabs, not taken to PHE.
        typed = "1200, 1400, 1600, 1800, 2000, 2400, 2800, 3200, 4000, 4500, 5000"
        panel.rte_set_measurement("SHHV")
        box.set(typed)
        for name, shown in (("PHE", "350, 700"), ("AHE", None), ("Switch-OOP", None), ("NLH", None), ("SHHV", typed), ("PHE", "350, 700"), ("SHHV", typed)):
            self.assertTrue(panel.rte_set_measurement(name), name)
            if shown is not None:
                self.assertEqual(box.get(), shown, name)
        self.assertEqual(list(app.rte_outer_list_plan(box.get()))[:2] + [len(app.rte_outer_list_plan(box.get()))], [1200.0, 1400.0, 11])
        # Typed in SHHV before PHE was ever opened: PHE opens with its own 1000 G.
        panel = self.page()
        box = panel.rte_outer_ranges["Angle+Field"][0]
        box.set("500")
        panel.rte_set_measurement("PHE")
        self.assertEqual((box.get(), panel.ppms_transport_harmonic_a_var.get()), ("1000", "1"))
        panel.rte_set_measurement("SHHV")
        self.assertEqual(box.get(), "500")

    def test_sse_has_h_parallel_and_perpendicular_i_in_place_of_set_stage_0(self):
        """User, 2026-12-02, with a figure of the stage row: "delete the set
        stage 0 button and the (10000 steps/degree). add a H || I button and H
        perpendicular I button here in SSE. after I push it, the default save
        file name should contain the H || I or H p I information. use the
        corresponding pattern for perpendicular pls."  Then, the same day:
        "delete the set stage 0 button and the (10000 steps/degree) in all
        module in RT program."  Nothing is sent to the stage."""
        panel = self.page()
        parallel, perpendicular = panel.rte_geometry_buttons["H\u2225I"], panel.rte_geometry_buttons["H\u22a5I"]
        panel.rte_set_measurement("AHE")
        self.assertEqual((panel.rte_geometry_frame.grid_removed, panel.rte_stage_zero_cell.grid_removed), (True, True))
        panel.rte_stage_live.set("Stage: -49.600° (10000 steps/°)")
        self.assertEqual(panel.rte_stage_live.variable.get(), "Stage: -49.600°", "no steps text in any tab")
        self.assertEqual(panel._rte_run_name(), "AHE")
        panel.rte_set_measurement("SSE")
        self.assertEqual((panel.rte_geometry_frame.grid_removed, panel.rte_stage_zero_cell.grid_removed), (False, True))
        self.assertEqual(panel.rte_stage_live.variable.get(), "Stage: -49.600°")
        self.assertEqual(panel.rte_stage_live.get(), "Stage: -49.600° (10000 steps/°)")
        panel.rte_stage_live.set("Stage: +10.000° (10000 steps/°), moving")
        self.assertEqual(panel.rte_stage_live.variable.get(), "Stage: +10.000°, moving")
        self.assertEqual((parallel.options["text"], perpendicular.options["text"]), ("H \u2225 I", "H \u22a5 I"))
        self.assertEqual(panel._rte_run_name(), "SSE", "nothing picked yet")
        parallel.options["command"]()
        self.assertEqual(panel._rte_run_name(), "SSE_H\u2225I")
        self.assertEqual((parallel.options["text"], perpendicular.options["text"]), ("H \u2225 I \u2713", "H \u22a5 I"))
        perpendicular.options["command"]()
        self.assertEqual(panel._rte_run_name(), "SSE_H\u22a5I")
        self.assertEqual((parallel.options["text"], perpendicular.options["text"]), ("H \u2225 I", "H \u22a5 I \u2713"))
        perpendicular.options["command"]()
        self.assertEqual(panel._rte_run_name(), "SSE", "pressed again: dropped")
        parallel.options["command"]()
        panel.rte_set_measurement("Switch-IP")
        self.assertEqual(panel._rte_run_name(), "Switch-IP", "the other tabs' names are as they were")
        self.assertEqual((panel.rte_geometry_frame.grid_removed, panel.rte_stage_zero_cell.grid_removed), (True, True))
        panel.rte_set_measurement("SSE")
        self.assertEqual(panel._rte_run_name(), "SSE_H\u2225I", "the pick stays with SSE")
        self.assertEqual(app.scan_file_stem("SSE_H\u2225I_20261202_120000"), "SSE_H\u2225I_20261202_120000", "a valid Windows file name")
        self.assertEqual(app.scan_file_stem("SSE_H\u22a5I_20261202_120000"), "SSE_H\u22a5I_20261202_120000")

    def test_the_sse_tab_starts_as_the_user_gave_it(self):
        """User, 2026-12-02: "add a SSE module between AHE and NLH in the RT.
        the default is -1A to +1A 0.02 A step, SR830-1 harmonic 2, 1.5 mA.
        Other remains the same pls."  The field scans, as AHE has them; the
        rest is the page's.  Then: "put the module between Switch-OOP and
        Switch-IP pls.".  Then, with a figure of the Scan box ("default use
        the settings for SSE module in RT in the figure pls."): Field from -2
        to 2 A in 0.05 A, Loops 1, Settle s 0.5, Acquire s 2, Round trip."""
        self.assertEqual(tuple(app.RTE_MEASUREMENTS).index("SSE"), 2, "PHE, SHHV, SSE, ...: the Auto tabs are left of Log since 2026-12-28")
        self.assertEqual(app.RTE_MEASUREMENTS["SSE"], app.RTE_MEASUREMENTS["AHE"])
        self.assertEqual(app.RTE_MEASUREMENT_START["SSE"], dict(scan="Field", current_ma="1.5", harmonic_a="2", ranges={"Field": ("-2", "2", "0.05")}))
        panel = self.page()
        panel.rte_set_measurement("AHE")
        panel.rte_set_measurement("SSE")
        self.assertEqual((panel.ppms_simple_mode.get(), [v.get() for v in panel.ppms_simple_range], str(panel.ppms_field_scan_loop_var.get()),
                          panel.ppms_field_scan_stable_var.get(), panel.ppms_acquisition_time_var.get(), panel.rte_round_trip.get()),
                         ("Field", ["-2", "2", "0.05"], "1", "0.5", "2", True))
        self.assertEqual((panel.ppms_transport_current_var.get(), panel.ppms_transport_frequency_var.get(),
                          panel.ppms_transport_compliance_var.get()), ("1.5", "317.3", "100"))
        self.assertEqual((panel.ppms_transport_harmonic_a_var.get(), panel.ppms_transport_harmonic_b_var.get()), ("2", "2"))
        # A value typed in SSE is SSE's: AHE keeps its own, and SSE has the typed one again.
        panel.ppms_simple_range[1].set("3")
        panel.rte_set_measurement("AHE")
        self.assertEqual([v.get() for v in panel.ppms_simple_range], ["-3", "3", "0.1"])
        self.assertEqual((panel.ppms_transport_current_var.get(), panel.ppms_transport_harmonic_a_var.get()), ("0.5", "1"))
        panel.rte_set_measurement("SSE")
        self.assertEqual([v.get() for v in panel.ppms_simple_range], ["-2", "3", "0.05"])

    def test_the_ahe_tab_starts_as_the_users_figure(self):
        """User's figure, 2026-11-27 ("default setting as the figure for AHE
        module"): Field -3 to 3 A in 0.1 A, 1 loop, Settle s 0.5, Acquire s 2,
        Round trip; 0.5 mA RMS at 317.3 Hz, 100 V; SR830-1 on the 1st harmonic
        and the only one measured."""
        panel = self.page()
        panel.rte_set_measurement("AHE")
        self.assertEqual((panel.ppms_simple_mode.get(), [v.get() for v in panel.ppms_simple_range], str(panel.ppms_field_scan_loop_var.get()),
                          panel.ppms_field_scan_stable_var.get(), panel.ppms_acquisition_time_var.get(), panel.rte_round_trip.get()),
                         ("Field", ["-3", "3", "0.1"], "1", "0.5", "2", True))
        self.assertEqual((panel.ppms_transport_current_var.get(), panel.ppms_transport_frequency_var.get(),
                          panel.ppms_transport_compliance_var.get()), ("0.5", "317.3", "100"))
        self.assertEqual((panel.ppms_transport_harmonic_a_var.get(), panel.ppms_transport_harmonic_b_var.get(),
                          panel.zurich_harmonic.get()), ("1", "2", "1+2"))
        self.assertEqual({key: v.get() for key, v in panel.ppms_lockin_selection.items()},
                         {"830_a": True, "830_b": False, "zurich": False})  # no SR830-3 since the user's 2026-12-06 request
        self.assertEqual((panel.rte_pulse_current_ma.get(), panel.rte_pulse_width_us.get(), panel.rte_pulse_count.get()), ("10", "1000", "1"))
        self.assertFalse(panel.ppms_control_safety_var.get())
        # -3 to 3 and back: 121 points.
        plan = [v for _l, _p, v in app.rte_scan_plan("Field", "-3", "3", "0.1", 1, True)]
        self.assertEqual((plan[0], round(plan[60], 9), plan[-1], len(plan)), (-3.0, 3.0, -3.0, 121))
        # The figure is the Field scan: the other two field sweeps keep theirs,
        # and Field shows -3 to 3 again when it is chosen again.
        for scan in ("Field+Angle", "Field+Current"):
            panel.ppms_simple_mode.set(scan)
            panel._rte_mode_changed()
            self.assertEqual([v.get() for v in panel.ppms_simple_range], list(app.RTE_FIELD_DEFAULT_RANGE), scan)
        panel.ppms_simple_mode.set("Field")
        panel._rte_mode_changed()
        self.assertEqual([v.get() for v in panel.ppms_simple_range], ["-3", "3", "0.1"])

    def test_the_read_current_and_harmonic_go_back_with_the_other_measurements(self):
        panel = self.page()
        self.assertEqual((panel.ppms_transport_current_var.get(), panel.ppms_transport_harmonic_a_var.get()), ("1.5", "2"))
        panel.rte_set_measurement("Switch-OOP")
        self.assertEqual((panel.ppms_transport_current_var.get(), panel.ppms_transport_harmonic_a_var.get()), ("0.5", "1"))
        for name, current, harmonic in (("SHHV", "1.5", "2"), ("AHE", "0.5", "1"), ("PHE", "0.5", "1"), ("NLH", "1.5", "2")):
            panel.rte_set_measurement(name)
            self.assertEqual((panel.ppms_transport_current_var.get(), panel.ppms_transport_harmonic_a_var.get()), (current, harmonic), name)
        panel.rte_set_measurement("Switch-OOP")
        self.assertEqual((panel.ppms_transport_current_var.get(), panel.ppms_transport_harmonic_a_var.get()), ("0.5", "1"))

    def test_the_read_current_and_the_harmonic_are_each_tabs_own(self):
        """User, 2026-11-29: "SHHV use the different default current as 1.5mA
        pls. when I switch from PHE to SHHV, it should change
        correspondingly."  The read current is the tab's: its start-up value,
        or what its box held when the tab was left.  A current typed in one
        tab does not come along to the next (until then it did).  Since
        2026-12-01 the harmonic, like every box, is the tab's too."""
        panel = self.page()
        panel.rte_set_measurement("PHE")
        self.assertEqual(panel.ppms_transport_current_var.get(), "0.5")
        panel.rte_set_measurement("SHHV")
        self.assertEqual(panel.ppms_transport_current_var.get(), "1.5")
        # Typed in PHE: SHHV still shows its own, and PHE has the typed one again.
        panel.rte_set_measurement("PHE")
        panel.ppms_transport_current_var.set("0.8")
        panel.rte_set_measurement("SHHV")
        self.assertEqual(panel.ppms_transport_current_var.get(), "1.5")
        panel.rte_set_measurement("PHE")
        self.assertEqual(panel.ppms_transport_current_var.get(), "0.8")
        # Typed in SHHV: kept for SHHV, not taken to the tabs after it.
        panel.rte_set_measurement("SHHV")
        panel.ppms_transport_current_var.set("2")
        for name, current in (("NLH", "1.5"), ("AHE", "0.5"), ("Switch-OOP", "0.5"), ("Switch-IP", "1.5"), ("SHHV", "2"), ("PHE", "0.8")):
            panel.rte_set_measurement(name)
            self.assertEqual(panel.ppms_transport_current_var.get(), current, name)
        # The harmonic: a typed one is the tab's.
        panel = self.page()
        panel.ppms_transport_harmonic_a_var.set("3")
        panel.rte_set_measurement("Switch-OOP")
        self.assertEqual(panel.ppms_transport_harmonic_a_var.get(), "1")
        panel.rte_set_measurement("SHHV")
        self.assertEqual(panel.ppms_transport_harmonic_a_var.get(), "3")

    def test_the_switch_ip_tab_is_switch_oop_with_14_ma_30_us_and_the_2nd_harmonic(self):
        """User, 2026-11-27: "add a Switch-IP module which use 14mA to -14mA
        step 2mA as default and SR830-1 use harmonic 2 pls. pulse width
        default 30us. the other settings are the same as Switch-OOP"."""
        self.assertEqual(app.RTE_MEASUREMENTS["Switch-IP"], app.RTE_MEASUREMENTS["Switch-OOP"])
        panel = self.page()
        self.loop_in_oop(panel)
        oop = self.shown(panel)
        panel = self.page()
        panel.rte_set_measurement("Switch-IP")
        self.assertEqual(panel.ppms_simple_mode.get(), "Switch", "the tab opens on the Switch scan since 2026-12-05")
        panel.ppms_simple_mode.set("Switch-loop")
        panel._rte_mode_changed()
        # Since 2026-12-02 (user's figure: "default use the setting in figure for Switch-IP switch-loop"): 12 to
        # -12 mA in 2, Loops 3, Settle s 10, Acquire s 10, Round trip, Outer field 0 G, Pulse us 50, Pulses 1.
        # Read current 1.5 mA RMS since the same day ("switch-IP default 6221 1.5mA RMS for readout pls.").
        self.assertEqual(self.shown(panel), ("Switch-loop", ["12", "-12", "2"], "3", "10", "10", True, "0", "50", "1",
                                             "1.5", "317.3", "100", "2"))
        self.assertEqual([i for i, (a, b) in enumerate(zip(self.shown(panel), oop)) if a != b], [1, 2, 7, 9, 12])
        self.assertEqual({key: v.get() for key, v in panel.ppms_lockin_selection.items()},
                         {"830_a": True, "830_b": False, "zurich": False})  # no SR830-3 since the user's 2026-12-06 request
        self.assertFalse(panel.ppms_control_safety_var.get())
        plan = [v for _l, _p, v in app.rte_scan_plan("Switch-loop", "12", "-12", "2", 3, True)]
        self.assertEqual((plan[0], plan[12], plan[24], len(plan)), (12.0, -12.0, 12.0, 3 * 25))
        # 30 us is a width the 6221 takes.
        self.assertLessEqual(app.K6221_MIN_PULSE_WIDTH_S, 30e-6)

    def test_the_switch_ip_tab_opens_on_the_switch_scan_with_the_figures_states(self):
        """User's figure of the Scan box, 2026-12-05 ("use these settings for switch-IP"): the Switch scan, Zero G -68,
        States 4 at -90 deg and 50 us: 500 G / 0 mA, -68 G / -6 mA, -68 G / 6 mA, -500 G / 0 mA; Settle s 10,
        Acquire s 10, Cycles 1, Pulses 1.  Zero G follows the tab only while it holds what the program put there."""
        panel = self.page()
        self.assertEqual(panel.rte_states_read_field_g.get(), "0")
        panel.rte_set_measurement("Switch-IP")
        self.assertEqual((panel.ppms_simple_mode.get(), panel.rte_states_count.get(), panel.rte_states_read_field_g.get()), ("Switch", "4", "-68"))
        self.assertEqual([[v.get() for v in row] for row in panel.rte_state_vars[:4]], [["-90", "500", "0", "50"], ["-90", "-68", "-6", "50"], ["-90", "-68", "6", "50"], ["-90", "-500", "0", "50"]])
        self.assertEqual((panel.ppms_field_scan_stable_var.get(), panel.ppms_acquisition_time_var.get(), str(panel.ppms_field_scan_loop_var.get()), panel.rte_pulse_count.get(),
                          panel.ppms_transport_current_var.get(), panel.ppms_transport_harmonic_a_var.get()), ("10", "10", "1", "1", "1.5", "2"))
        self.assertFalse(panel.ppms_control_safety_var.get(), "the safety tick is the user's to make")
        states = app.rte_switch_states([[v.get() for v in row] for row in panel.rte_state_vars[:4]], "4")
        self.assertEqual([(s["angle_deg"], s["field_g"], s["pulse_ma"], round(s["width_s"] * 1e6, 6)) for s in states],
                         [(-90.0, 500.0, 0.0, 50.0), (-90.0, -68.0, -6.0, 50.0), (-90.0, -68.0, 6.0, 50.0), (-90.0, -500.0, 0.0, 50.0)])
        for name, zero in (("Switch-OOP", "0"), ("SHHV", "0"), ("Switch-IP", "-68")):
            panel.rte_set_measurement(name)
            self.assertEqual(panel.rte_states_read_field_g.get(), zero, name)
        panel.rte_states_read_field_g.set("-62")
        panel.rte_set_measurement("Switch-OOP")
        self.assertEqual(panel.rte_states_read_field_g.get(), "0")
        panel.rte_set_measurement("Switch-IP")
        self.assertEqual(panel.rte_states_read_field_g.get(), "-62", "a typed Zero G is the tab's")

    def test_the_loop_the_pulse_width_and_the_harmonic_follow_between_the_two_switch_tabs(self):
        panel = self.page()

        def three():
            return ([v.get() for v in panel.ppms_simple_range], panel.rte_pulse_width_us.get(), panel.ppms_transport_harmonic_a_var.get())
        self.loop_in_both(panel)
        for name, expected in (("Switch-OOP", (["8", "-8", "1"], "30", "1")), ("Switch-IP", (["12", "-12", "2"], "50", "2")),
                               ("Switch-OOP", (["8", "-8", "1"], "30", "1")), ("Switch-IP", (["12", "-12", "2"], "50", "2"))):
            panel.rte_set_measurement(name)
            self.assertEqual(panel.ppms_simple_mode.get(), "Switch-loop", name)
            self.assertEqual(three(), expected, name)
        # Choosing Switch-loop again in the list gives this tab's loop.
        panel.ppms_simple_mode.set("Switch")
        panel._rte_mode_changed()
        panel.ppms_simple_mode.set("Switch-loop")
        panel._rte_mode_changed()
        self.assertEqual([v.get() for v in panel.ppms_simple_range], ["12", "-12", "2"])
        self.assertEqual(panel.ppms_field_scan_loop_var.get(), "3", "and its Loops")
        # The other tabs show 1000 us again.
        panel.rte_set_measurement("SHHV")
        self.assertEqual((panel.rte_pulse_width_us.get(), panel.ppms_transport_harmonic_a_var.get(), panel.ppms_transport_current_var.get()),
                         ("1000", "2", "1.5"))

    def test_a_typed_loop_and_pulse_width_are_each_switch_tabs_own(self):
        """Until 2026-12-01 a typed loop or width stayed between the two
        Switch tabs; now each keeps its own."""
        panel = self.page()
        self.loop_in_both(panel)

        def loop():
            return (panel.ppms_simple_mode.get(), [v.get() for v in panel.ppms_simple_range], panel.rte_pulse_width_us.get())
        for variable, value in zip(panel.ppms_simple_range, ("18", "-18", "1")):
            variable.set(value)
        panel.rte_pulse_width_us.set("500")
        panel.rte_set_measurement("Switch-IP")
        self.assertEqual(loop(), ("Switch-loop", ["12", "-12", "2"], "50"))
        for variable, value in zip(panel.ppms_simple_range, ("10", "-10", "2")):
            variable.set(value)
        panel.rte_pulse_width_us.set("40")
        panel.rte_set_measurement("Switch-OOP")
        self.assertEqual(loop(), ("Switch-loop", ["18", "-18", "1"], "500"))
        panel.rte_set_measurement("Switch-IP")
        self.assertEqual(loop(), ("Switch-loop", ["10", "-10", "2"], "40"))

    def test_the_states_pulse_widths_follow_the_tab_as_the_pulse_us_box_does(self):
        """The table's own states start with 1000 us; on Switch-IP, whose pulses are 30 us (user, 2026-11-27), a
        1000 us pulse would be 33 times the one expected, so the table of that tab starts with 30 us.  A width
        typed in a tab is that tab's (since 2026-12-01), and a row not typed yet stays empty."""
        panel = self.page()
        self.assertEqual({row[3] for row in app.SWITCH_DEFAULT_STATES}, {f"{app.SWITCH_DEFAULT_PULSE_WIDTH_US:g}"})

        def widths():
            return [row[3].get() for row in panel.rte_state_vars[:5]]
        self.assertEqual(widths(), ["1000"] * 4 + [""])
        panel.rte_state_vars[1][3].set("200")
        panel.rte_set_measurement("Switch-IP")
        self.assertEqual(widths(), ["50", "50", "50", "50", ""], "the tab's Pulse us: 30 until 2026-12-02, 50 since")
        panel.rte_set_measurement("SHHV")
        self.assertEqual(widths(), ["1000", "200", "1000", "1000", ""])
        panel.rte_set_measurement("Switch-OOP")
        self.assertEqual(widths(), ["1000", "1000", "1000", "1000", ""])
        self.assertEqual({row[3] for row in app.RTE_MEASUREMENT_START["Switch-OOP"]["states"]}, {"1000"})

    def test_settle_acquire_and_the_field_follow_between_the_two_switch_tabs(self):
        """Switch-OOP's Switch-loop shows Settle s 10, Acquire s 10 and 500 G (user's figure, 2026-11-28);
        Switch-IP's shows 30, 30 and 200 G.  Both tabs stay on Switch-loop, so nothing but the tab changes."""
        panel = self.page()

        def three():
            return (panel.ppms_field_scan_stable_var.get(), panel.ppms_acquisition_time_var.get(), panel.rte_outer_ranges["Switch-loop"][0].get())
        self.loop_in_both(panel)
        for name, expected in (("Switch-OOP", ("10", "10", "0")), ("Switch-IP", ("10", "10", "0")), ("Switch-OOP", ("10", "10", "0")),
                               ("Switch-IP", ("10", "10", "0"))):
            panel.rte_set_measurement(name)
            self.assertEqual(panel.ppms_simple_mode.get(), "Switch-loop", name)
            self.assertEqual(three(), expected, name)
        # The Switch scan shows its own 10 s on every tab (user, 2026-11-28: "settle 10s aqcuire 10s default"),
        # Switch2 keeps its times, and Switch-loop chosen again shows this tab's 10 s.
        panel.rte_set_measurement("Switch-OOP")
        for scan, times in (("Switch", ("10", "10")), ("Switch2", ("0.5", "30")), ("Switch-loop", ("10", "10"))):
            panel.ppms_simple_mode.set(scan)
            panel._rte_mode_changed()
            self.assertEqual(three()[:2], times, scan)
        # The other measurements show their scans' times as before, and the box keeps 500 G only for this tab.
        panel.rte_set_measurement("SHHV")
        self.assertEqual(three(), ("1", "3", "200"))  # SHHV: Settle s 1, Acquire s 3 since 2026-12-04
        panel.rte_set_measurement("AHE")
        self.assertEqual(three()[:2], ("0.5", "2"))

    def test_typed_times_and_a_typed_field_are_each_switch_tabs_own(self):
        """Until 2026-12-01 they stayed between the two Switch tabs."""
        panel = self.page()
        self.loop_in_both(panel)
        panel.ppms_field_scan_stable_var.set("15")
        panel.ppms_acquisition_time_var.set("20")
        panel.rte_outer_ranges["Switch-loop"][0].set("350")
        for name, expected in (("Switch-IP", ("10", "10", "0")), ("Switch-OOP", ("15", "20", "350")), ("SHHV", None), ("Switch-OOP", ("15", "20", "350")),
                               ("Switch-IP", ("10", "10", "0"))):
            panel.rte_set_measurement(name)
            if expected is None:
                self.assertEqual(panel.rte_outer_ranges["Switch-loop"][0].get(), "200", name)
                continue
            self.assertEqual(panel.ppms_simple_mode.get(), "Switch-loop")
            self.assertEqual((panel.ppms_field_scan_stable_var.get(), panel.ppms_acquisition_time_var.get(), panel.rte_outer_ranges["Switch-loop"][0].get()), expected, name)

    def test_the_other_switch_scans_keep_their_own_values(self):
        panel = self.page()
        panel.rte_set_measurement("Switch-OOP")
        self.assertEqual(panel.rte_outer_ranges["Switch"][0].get(), "-12")
        self.assertEqual(panel.rte_switch_pulses_var.get(), app.SWITCH_DEFAULT_PULSES_MA)
        self.assertEqual(app.SWITCH_LOOP_DEFAULT_FIELDS_G, "200")

    def test_the_scan_box_is_left_of_the_settings_box(self):
        panel = self.page()
        made = list(ete.Recorder.made)
        # Auto-SHHV has its own Scan box since 2026-12-19, made after the page's: the page's are the ones under rte_controls.
        boxes = {str(w.options.get("text")): w for w in made if w.options.get("text") in ("Scan", "Settings") and w.parent in (panel.rte_controls, panel.rte_settings_side)}
        self.assertEqual(boxes["Scan"].grid_options["column"], 0)
        self.assertEqual((panel.rte_settings_side.grid_options["column"], boxes["Settings"].grid_options["column"]), (1, 0))
        self.assertIs(boxes["Scan"].parent, panel.rte_settings_side.parent)
        self.assertIs(panel.rte_start_button.parent.parent, boxes["Scan"])


class SavedWithTheScan(ete.EndToEnd):
    def test_the_rows_and_the_run_settings_name_the_measurement(self):
        h = self.make()
        panel = h.panel
        # The program opens on Auto-SHHV (2026-12-19) and the harness set its lock-in and times there: they are put on SHHV too.
        ready = panel._rte_tab_snapshot()
        self.assertTrue(panel.rte_set_measurement("SHHV"))
        panel._rte_tab_restore(ready)
        panel.ppms_simple_mode.set("Angle")
        panel._rte_mode_changed()
        for variable, value in zip(panel.ppms_simple_range, ("0", "10", "10")):
            variable.set(value)
        self.start(h)
        h.showerror.assert_not_called()
        rows = self.rows(h)
        self.assertTrue(rows)
        self.assertEqual({row["measurement"] for row in rows}, {"SHHV"})
        self.assertEqual(list(rows[0])[:3], ["module", "measurement", "scan_mode"])
        self.assertEqual({row["module"] for row in rows}, {"SHHV"})
        log = next(h.panel.rte_run_folder.glob("*.log"), None) or next(h.panel.rte_run_folder.glob("*.jsonl"))
        prepared = next(json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()
                        if '"run_prepared"' in line)
        self.assertIn('"measurement": "SHHV"', json.dumps(prepared))

    def in_phe(self):
        """The harness's page moved to PHE, on the harness's own short Angle
        scan again (the move puts PHE's first scan in the list)."""
        h = self.make()
        panel = h.panel
        # The harness set its lock-in and times on SHHV; PHE opens with its own (2026-12-01), so they are put there too.
        ready = panel._rte_tab_snapshot()
        self.assertTrue(panel.rte_set_measurement("PHE"))
        panel._rte_tab_restore(ready)
        panel.ppms_simple_mode.set("Angle")
        panel._rte_mode_changed()
        for variable, value in zip(panel.ppms_simple_range, ("0", "10", "10")):
            variable.set(value)
        panel.rte_round_trip.set(False)
        return h

    def test_a_blank_file_name_is_the_measurements_name_date_and_time(self):
        """User, 2026-11-27: "change the default saved files' name
        corresponding to its children module name": PHE_<date>_<time> and so
        on, where every tab's run was SHHV_<date>_<time>."""
        h = self.in_phe()
        with patch.object(app.simpledialog, "askstring", return_value=""):
            self.start(h)
        self.assertEqual(h.showerror.call_args_list, [])
        folder = h.panel.rte_run_folder
        self.assertRegex(folder.name, r"^PHE_\d{8}_\d{6}$")
        self.assertEqual(sorted(p.name for p in folder.iterdir()), [f"{folder.name}.csv", f"{folder.name}.log"])
        self.assertEqual({row["measurement"] for row in self.rows(h)}, {"PHE"})
        # Save CSV as: the name of the measurement the rows were taken in,
        # also from another tab.
        self.assertTrue(h.panel.rte_set_measurement("SHHV"))
        with patch.object(app.filedialog, "asksaveasfilename", return_value="") as ask:
            h.panel.save_ppms_field_scan_csv()
        # ... in its title; the file suggested is the run's own name with _copy (2026-11-28).
        self.assertEqual(ask.call_args.kwargs["title"], "PHE: save CSV as")
        self.assertEqual(ask.call_args.kwargs["initialfile"], f"{folder.name}_copy.csv")
        self.assertEqual(ask.call_args.kwargs["initialdir"], str(folder))

    def test_a_typed_file_name_is_kept_in_every_measurement(self):
        h = self.in_phe()
        self.start(h)
        self.assertEqual(h.showerror.call_args_list, [])
        self.assertEqual(h.panel.rte_run_folder.name, "angle")

    def test_the_questions_at_the_start_are_named_after_the_measurement(self):
        """User, 2026-11-28: "standardize the file-saving logic ... ensure that the file and variable naming
        conventions are consistent".  The folder and the name were asked as "SHHV live CSV folder" and "SHHV
        file name" on every tab, while the files were named after the tab."""
        h = self.in_phe()
        made = []
        real = app.SHHVScanRecorder
        with patch.object(app.filedialog, "askdirectory", return_value=h.folder.name) as where, \
                patch.object(app.simpledialog, "askstring", return_value="") as name, \
                patch.object(app, "SHHVScanRecorder", side_effect=lambda *args: made.append(real(*args)) or made[-1]):
            self.start(h)
        self.assertEqual(h.showerror.call_args_list, [])
        self.assertEqual(where.call_args.kwargs["title"], "PHE: folder to save the run in")
        self.assertEqual(name.call_args.args[0], "PHE: file name")
        # One name, asked once, also names the run and the recorder's messages; the blank name's date and time
        # are the recorder's.
        (recorder,) = made
        self.assertEqual((recorder.page, recorder.label), ("PHE", "PHE"))
        self.assertRegex(recorder.stem, r"^PHE_\d{8}_\d{6}$")
        self.assertEqual(recorder.directory, h.panel.rte_run_folder)
        # Every row went through the recorder: it counted them, and the page keeps no path or header of its own.
        rows = self.rows(h)
        self.assertEqual(recorder.rows_written, len(rows))
        self.assertGreater(len(rows), 0)
        self.assertEqual(recorder.fieldnames, list(rows[0]))
        self.assertNotIn("ppms_live_csv_path", h.panel.__dict__)
        self.assertTrue(recorder.closed)

    def test_a_row_without_an_open_run_stops_the_scan(self):
        panel = self.make().panel
        panel.__dict__.pop("rte_recorder", None)
        with self.assertRaisesRegex(RuntimeError, "No run is open; the point was not saved"):
            panel._append_ppms_live_csv({"a": 1})

    def test_every_other_file_of_a_run_is_stem_part_extension(self):
        with tempfile.TemporaryDirectory() as folder:
            first = app.SHHVScanRecorder(Path(folder), "loop", "Switch-OOP")
            second = app.SHHVScanRecorder(Path(folder), "loop", "Switch-OOP")      # the name is taken: loop_01
            self.assertEqual((first.stem, second.stem), ("loop", "loop_01"))
            self.assertEqual(second.csv_path, Path(folder) / "loop_01" / "loop_01.csv")
            self.assertEqual(second.part_path("trace", "csv"), Path(folder) / "loop_01" / "loop_01_trace.csv")
            self.assertEqual(second.part_path("plots_snapshot", "png").name, "loop_01_plots_snapshot.png")
            # The trace CSV is written as the live CSV is: header once, the byte-order mark, appended, on the disk.
            path = first.append_part_rows("trace", app.SWITCH_TRACE_COLUMNS, [("0.100", "SR830 #9 X", "1e-06", "V", "#1 +24 mA")])
            self.assertEqual(first.append_part_rows("trace", app.SWITCH_TRACE_COLUMNS, [("0.200", "SR830 #9 Y", "2e-06", "V", "#1 +24 mA")]), path)
            self.assertEqual(path, Path(folder) / "loop" / "loop_trace.csv")
            self.assertTrue(path.read_bytes().startswith(b"\xef\xbb\xbf"))
            first.append_row({"module": "SHHV", "measurement": "Switch-OOP"})
            self.assertTrue(first.csv_path.read_bytes().startswith(b"\xef\xbb\xbf"))
            with path.open(encoding="utf-8-sig", newline="") as handle:
                lines = list(csv.reader(handle))
            self.assertEqual(lines, [list(app.SWITCH_TRACE_COLUMNS), ["0.100", "SR830 #9 X", "1e-06", "V", "#1 +24 mA"],
                                     ["0.200", "SR830 #9 Y", "2e-06", "V", "#1 +24 mA"]])
            # A closed run takes nothing more, as its live CSV.
            first.close("completed")
            with self.assertRaisesRegex(RuntimeError, "The Switch-OOP run is closed"):
                first.append_part_rows("trace", app.SWITCH_TRACE_COLUMNS, [])
            second.close("completed")

    def test_the_page_has_one_writer_and_the_names_of_the_program(self):
        with open(app.__file__, encoding="utf-8") as source:
            text = source.read()
        # The recorder's part writer and Save CSV as: no other CSV is written in this module.
        self.assertEqual((text.count("csv.writer("), text.count("csv.DictWriter(")), (1, 1))
        self.assertNotIn("ppms_live_csv_path", text)
        self.assertNotIn("ppms_live_csv_fields", text)
        self.assertNotIn("live CSV folder", text)
        # The program log's suggested name is this program's.
        self.assertIn("Transport_RT_Switch_box_log_%Y%m%d_%H%M%S.txt", text)
        self.assertNotIn('"Transport_log_', text)

    def test_every_measurements_name_is_a_valid_file_name(self):
        for name in app.RTE_MEASUREMENTS:
            stem = f"{name}_20261127_120000"
            self.assertEqual(app.scan_file_stem(stem), stem)


if __name__ == "__main__":
    unittest.main()
