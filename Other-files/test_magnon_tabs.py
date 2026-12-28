"""The Magnon tabs on the PPMS program's notebook (MagnonTabs, attach), the
close sequence (request_stop, safe_close) and a check of the generated
source: one PPMS connection, the PPMS tab's, and no KEPCO, LS475 or Newmark
behind the page.  Offline: a stand-in notebook, no window, no PPMS."""
import re
import threading
import time
import types
import unittest
from unittest.mock import Mock, patch

import magnon_test_support as support
from magnon_test_support import app, DRIVEN, LINEAR, PERSISTENT, ZERO_COMMAND

# No PHE tab since 2026-12-21 (user: "delete the PHE module pls.").
ORDER = ["SHHV-angle", "SHHV-field", "Switch-IP", "NLH", "IV", "AHE", "Switch-OOP"]


def setUpModule():
    support.install_guards()


def tearDownModule():
    support.remove_guards()


class TabsTests(unittest.TestCase):
    def setUp(self):
        support.fast_timing(self)
        self.shell, _link = support.attach_link(self)
        self.tabs = support.build_tabs(self.shell)
        self.addCleanup(self.tabs.panel.ppms_executor.shutdown, wait=True)
        self.notebook, self.panel = self.shell.notebook, self.tabs.panel
        self.showinfo = Mock()
        for name, value in (("showinfo", self.showinfo), ("showerror", Mock())):
            guard = patch.object(app.messagebox, name, value)
            guard.start()
            self.addCleanup(guard.stop)
        guard = patch.object(app.CombinedControlApp, "_draw_nonlocal_series", Mock())
        guard.start()
        self.addCleanup(guard.stop)

    def choose(self, title):
        """As a click on the tab with that title."""
        self.notebook.select(self.notebook.names().index(title))
        self.tabs.tab_changed()

    def test_the_measurements_and_their_scans(self):
        self.assertEqual(list(app.RTE_MEASUREMENTS), ORDER)
        self.assertEqual(app.RTE_MEASUREMENTS, {
            "SHHV-angle": ("Angle+Field", "Single-Angle", "Angle+Current"),
            "SHHV-field": ("Field", "Field+Angle", "Field+Current"), "Switch-IP": ("Switch", "Switch-loop", "Switch2"), "NLH": ("Current",), "IV": ("Current",),
            "AHE": ("Field", "Field+Angle", "Field+Current"), "Switch-OOP": ("Switch", "Switch-loop", "Switch2")})

    def test_the_tabs_stand_between_ppms_and_log(self):
        self.assertEqual(self.notebook.names(), ["PPMS", *ORDER, "Log"])
        self.assertIs(self.notebook.tabs[0], self.shell.ppms_panel_tab, "the PPMS tab stays the leftmost")
        self.assertIs(self.notebook.tabs[-1], self.shell.log_tab)
        self.assertEqual(self.tabs.first, 1)
        self.assertIs(self.notebook.tabs[1], self.tabs.page_tab, "the page is under SHHV-angle, the measurement it starts on")
        self.assertEqual(len(self.tabs.spare_tabs), 6)
        self.assertIs(type(self.panel), app.MagnonPanel)
        self.assertIs(self.panel.parent_app, self.shell)
        self.assertIs(self.panel.ppms_tab, self.tabs.page_tab)
        self.assertEqual(self.panel.rte_measurement, "SHHV-angle")
        self.assertEqual(self.notebook.bound, [("<<NotebookTabChanged>>", self.tabs.tab_changed, "+")], "added to the shell's own handler")
        self.assertIs(self.notebook.chosen, self.shell.ppms_panel_tab, "the program still opens on the PPMS tab")

    def test_attach_sets_the_link_and_names_the_hooks(self):
        self.assertIs(type(app.MAGNON_LINK), app.MagnonPPMSLink)
        self.assertIs(app.MAGNON_LINK.shell, self.shell)
        self.assertEqual(self.tabs.hooks, dict(request_stop=self.tabs.request_stop, safe_close=self.tabs.safe_close, busy=self.tabs.busy))

    def test_choosing_a_tab_moves_the_page_and_keeps_the_titles(self):
        spare = {title: child for title, child in zip(self.notebook.names(), self.notebook.tabs)}
        self.choose("AHE")
        self.assertEqual(self.notebook.names(), ["PPMS", *ORDER, "Log"])
        self.assertIs(self.notebook.tabs[6], self.tabs.page_tab, "the page is under AHE")
        self.assertIs(self.notebook.tabs[1], spare["AHE"], "the empty frame took the page's old place")
        self.assertIs(self.notebook.chosen, self.tabs.page_tab, "and the page is shown")
        self.assertEqual(self.panel.rte_measurement, "AHE")
        self.assertEqual(self.panel.ppms_simple_mode.get(), "Field")
        self.assertEqual(self.shell.logged[-1], "Measurement: AHE (scans: Field, Field+Angle, Field+Current)")
        self.choose("SHHV-angle")
        self.assertEqual(self.notebook.names(), ["PPMS", *ORDER, "Log"])
        self.assertIs(self.notebook.tabs[1], self.tabs.page_tab)
        self.assertEqual(self.panel.rte_measurement, "SHHV-angle")
        self.choose("Switch-OOP")
        self.assertIs(self.notebook.tabs[7], self.tabs.page_tab)
        self.assertEqual((self.panel.rte_measurement, self.panel.ppms_simple_mode.get()), ("Switch-OOP", "Switch"))
        self.assertEqual(self.notebook.names(), ["PPMS", *ORDER, "Log"])
        self.assertEqual(len(set(map(id, self.notebook.tabs))), 9, "no tab lost or doubled")
        self.assertIs(self.notebook.tabs[0], self.shell.ppms_panel_tab)
        self.assertIs(self.notebook.tabs[8], self.shell.log_tab)

    def test_ahe_field_scan_starts_at_minus_3_t_to_3_t_in_1500_oe(self):
        # User, 2026-12-07: "the AHE scan in the program, default use −3 T to +3 T, step 1500Oe".
        self.choose("AHE")
        self.assertEqual(self.panel.ppms_simple_mode.get(), "Field")
        self.assertEqual([v.get() for v in self.panel.ppms_simple_range], ["-30000", "30000", "1500"])
        self.choose("SHHV-field")
        self.assertEqual((self.panel.ppms_simple_mode.get(), [v.get() for v in self.panel.ppms_simple_range]), ("Field", ["-20000", "20000", "500"]),
                         "SHHV-field's own (2026-12-21)")
        self.panel.ppms_simple_mode.set("Field+Angle")
        self.panel._rte_mode_changed()
        self.assertEqual([v.get() for v in self.panel.ppms_simple_range], ["-200", "200", "5"], "its other field sweeps unchanged")

    def test_shhv_starts_as_the_users_figure(self):
        # User's figure of the SHHV tab, 2026-12-21: "use this for default value for PPMS-magnon-SHHV" (Outer field G
        # 7000 ... 1000 and SR830-1 on harmonic 2 before; Measure on SR830-1 only).
        p = self.panel
        self.choose("SHHV-angle")
        self.assertEqual(p.ppms_simple_mode.get(), "Angle+Field")
        self.assertEqual([v.get() for v in p.ppms_simple_range], ["0", "360", "5"])
        self.assertEqual((str(p.ppms_field_scan_loop_var.get()), p.ppms_field_scan_stable_var.get(), p.ppms_acquisition_time_var.get()), ("1", "1", "3"))
        self.assertIs(bool(p.rte_round_trip.get()), False)
        self.assertEqual(p.rte_outer_ranges["Angle+Field"][0].get(), "20000")
        self.assertLessEqual(20000, app.PPMS_FIELD_LIMIT_OE)
        self.assertEqual((p.rte_drive_target.get(), p.rte_magnet_rate.get()), ("200", "100"))
        self.assertEqual((p.ppms_transport_current_var.get(), p.ppms_transport_frequency_var.get(), p.ppms_transport_compliance_var.get()), ("1.5", "317.3", "100"))
        self.assertEqual((p.rte_pulse_current_ma.get(), p.rte_pulse_width_us.get(), p.rte_pulse_count.get()), ("10", "1000", "1"))
        self.assertEqual((p.ppms_transport_harmonic_a_var.get(), p.ppms_transport_harmonic_b_var.get(), p.ppms_transport_harmonic_c_var.get(), p.zurich_harmonic.get()),
                         ("1", "2", "3", "1+2"))
        self.assertEqual({key: bool(v.get()) for key, v in p.ppms_lockin_selection.items() if key in ("830_a", "830_b", "830_c", "zurich")},
                         {"830_a": True, "830_b": True, "830_c": False, "zurich": False})
        self.assertIs(bool(p.ppms_control_safety_var.get()), False, "the safety tick stays the user's")
        self.choose("AHE")
        self.assertEqual({key: bool(v.get()) for key, v in p.ppms_lockin_selection.items() if key in ("830_a", "830_b", "830_c", "zurich")},
                         {"830_a": True, "830_b": False, "830_c": False, "zurich": False}, "the other tabs keep SR830-1 alone")
        self.assertEqual(p.ppms_transport_harmonic_a_var.get(), "1")
        self.choose("Switch-IP")
        self.assertEqual(p.ppms_transport_harmonic_a_var.get(), "2", "Switch-IP keeps its own")
        self.choose("SHHV-angle")
        self.assertEqual(p.rte_outer_ranges["Angle+Field"][0].get(), "20000")
        self.assertEqual(p.ppms_transport_harmonic_a_var.get(), "1")

    def test_iv_starts_as_the_users_figure(self):
        # User's figure of the Current scan, 2026-12-21: "add this settings to a new module named IV", "between NLH and AHE".
        p = self.panel
        self.assertEqual(ORDER.index("IV"), ORDER.index("NLH") + 1)
        self.choose("IV")
        self.assertEqual(p.rte_measurement, "IV")
        self.assertEqual(p.ppms_simple_mode.get(), "Current")
        self.assertEqual([v.get() for v in p.ppms_simple_range], ["0.01", "1", "0.01"])
        self.assertEqual((str(p.ppms_field_scan_loop_var.get()), p.ppms_field_scan_stable_var.get(), p.ppms_acquisition_time_var.get()), ("1", "0.5", "2"))
        self.assertIs(bool(p.rte_round_trip.get()), False)
        self.assertEqual((p.rte_drive_target.get(), p.rte_magnet_rate.get()), ("200", "100"))
        self.assertEqual((p.ppms_transport_current_var.get(), p.ppms_transport_frequency_var.get(), p.ppms_transport_compliance_var.get()), ("1.5", "317.3", "100"))
        self.assertEqual((p.rte_pulse_current_ma.get(), p.rte_pulse_width_us.get(), p.rte_pulse_count.get()), ("10", "1000", "1"))
        self.assertEqual((p.ppms_transport_harmonic_a_var.get(), p.ppms_transport_harmonic_b_var.get(), p.ppms_transport_harmonic_c_var.get(), p.zurich_harmonic.get()),
                         ("1", "2", "3", "1+2"))
        self.assertEqual({key: bool(v.get()) for key, v in p.ppms_lockin_selection.items() if key in ("830_a", "830_b", "830_c", "zurich")},
                         {"830_a": True, "830_b": True, "830_c": False, "zurich": False})
        self.assertIs(bool(p.ppms_control_safety_var.get()), False, "the safety tick stays the user's")
        self.assertEqual(p._rte_run_name(), "IV")
        self.choose("NLH")
        self.assertEqual({key: bool(v.get()) for key, v in p.ppms_lockin_selection.items() if key in ("830_a", "830_b")}, {"830_a": True, "830_b": False},
                         "NLH keeps its own")

    def test_the_plots_are_those_of_the_tabs_harmonics_whatever_tab_was_before(self):
        # Found in Transport_RT, 2026-12-28: between two tabs both on harmonic 1 the plots stayed laid out for the page's
        # start-up harmonic 2 (the row of SR830-1 empty in a scan; saved data right).  Every ordered pair of tabs, on a new page.
        laid_out, layout = [], app.MagnonPanel._refresh_ppms2_plot_layout

        def recorded(panel):
            laid_out.append({order: list(meters) for order, meters in panel._ppms2_measured_orders().items() if meters})
            return layout(panel)

        def due(panel):
            return {order: list(meters) for order, meters in panel._ppms2_measured_orders().items() if meters}

        wrong = []
        with patch.object(app.MagnonPanel, "_refresh_ppms2_plot_layout", recorded):
            for first in ORDER:
                for second in ORDER:
                    laid_out.clear()
                    shell, _link = support.attach_link(self)
                    tabs = support.build_tabs(shell)
                    self.addCleanup(tabs.panel.ppms_executor.shutdown, wait=True)
                    if laid_out[-1] != due(tabs.panel):
                        wrong.append(("start", laid_out[-1], due(tabs.panel)))
                    for title in (first, second, first):
                        shell.notebook.select(shell.notebook.names().index(title))
                        tabs.tab_changed()
                        if laid_out[-1] != due(tabs.panel):
                            wrong.append((first, second, title, laid_out[-1], due(tabs.panel)))
        self.assertEqual(wrong, [])

    def test_shhv_angle_w_field_is_gone_again(self):
        # User, 2026-12-07 night: "delete the Wfield scan again pls." (it was back for a few hours, 30000 → 1000 Oe).
        for table in (app.RTE_ANGLE_MODES, app.RTE_ANGLE_FIELD_MODES, app.RTE_ALTERNATING_MODES, app.RTE_STAGE_MODES, app.RTE_FIELD_OUTER_MODES,
                      app.RTE_FIELD_LIST_MODES, app.RTE_SCAN_MODES, app.RTE_OUTER_ROWS, app.RTE_SCAN_NOTES, *app.RTE_MEASUREMENTS.values()):
            self.assertNotIn("Angle+W-Field", table)

    def test_shhv_oop_starts_as_the_users_figure(self):
        # User's figure of the SSE tab, 2026-12-21: "use this as default settings. change the name of SSE to SHHV-OOP."
        p = self.panel
        self.assertNotIn("SSE", app.RTE_MEASUREMENTS)
        self.assertEqual(app.RTE_GEOMETRY_TABS, ("SHHV-field",))
        self.choose("SHHV-field")
        self.assertEqual(p.ppms_simple_mode.get(), "Field")
        self.assertEqual([v.get() for v in p.ppms_simple_range], ["-20000", "20000", "500"])
        self.assertEqual((str(p.ppms_field_scan_loop_var.get()), p.ppms_field_scan_stable_var.get(), p.ppms_acquisition_time_var.get()), ("1", "0.5", "2"))
        self.assertIs(bool(p.rte_round_trip.get()), True)
        self.assertEqual((p.rte_drive_target.get(), p.rte_magnet_rate.get()), ("200", "100"))
        self.assertEqual((p.ppms_transport_current_var.get(), p.ppms_transport_frequency_var.get(), p.ppms_transport_compliance_var.get()), ("1.5", "317.3", "100"))
        self.assertEqual((p.rte_pulse_current_ma.get(), p.rte_pulse_width_us.get(), p.rte_pulse_count.get()), ("10", "1000", "1"))
        self.assertEqual((p.ppms_transport_harmonic_a_var.get(), p.ppms_transport_harmonic_b_var.get(), p.ppms_transport_harmonic_c_var.get(), p.zurich_harmonic.get()),
                         ("1", "2", "3", "1+2"))
        self.assertEqual({key: bool(v.get()) for key, v in p.ppms_lockin_selection.items() if key in ("830_a", "830_b", "830_c", "zurich")},
                         {"830_a": True, "830_b": True, "830_c": False, "zurich": False})
        self.assertIs(bool(p.ppms_control_safety_var.get()), False, "the safety tick stays the user's")

    def test_h_parallel_i_puts_the_shhv_angle_in_the_stage_box(self):
        # User, 2026-12-21: "When I click H || I, use the value calculate from SHHV module."
        p, logged = self.panel, []
        self.choose("SHHV-field")
        p.thread_log = logged.append
        p.rte_stage_target.set("0")
        p._rte_pick_geometry("H\u2225I")
        self.assertEqual(p.rte_stage_target.get(), "0", "nothing found yet: the box is left")
        self.assertIn("no H || I found yet", logged[-1])
        p._rte_pick_geometry("H\u2225I")      # off again
        p.magnon_h_parallel_i = dict(axis_deg=95.4, outer="Oe 20000.0", run="SHHV_20261221_123407", warnings=[])
        self.shell.state.last_readback = dict(self.shell.state.last_readback or {}, angle_deg=274.99)
        p._rte_pick_geometry("H\u2225I")
        self.assertEqual((p.rte_stage_target.get(), p.rte_sse_geometry.get()), ("275.4", "H\u2225I"), "the one nearest the rotator")
        self.assertIn("press Move stage", logged[-1])
        p._rte_pick_geometry("H\u22a5I")
        self.assertEqual((p.rte_stage_target.get(), p.rte_sse_geometry.get()), ("185.4", "H\u22a5I"))
        self.shell.state.last_readback["angle_deg"] = 0.0
        p._rte_pick_geometry("H\u2225I")
        self.assertEqual(p.rte_stage_target.get(), "95.4")
        self.assertEqual(app.magnon_axis_near(5.0, -8.0), 5.0)
        self.assertEqual(app.magnon_axis_near(175.0, 369.0), 355.0, "within the rotator's -10 to 370")

    def test_the_kept_h_parallel_i_is_the_highest_decided_field(self):
        events = [dict(outer="Oe 7000.0", decided=True, h_parallel_i_deg=40.0, warnings=[]), dict(outer="Oe -20000.0", decided=True, h_parallel_i_deg=275.4, warnings=["x"]),
                  dict(outer="Oe 30000.0", decided=False, candidates_deg=[1.0, 91.0])]
        kept = app.magnon_h_parallel_i_kept(events, "run")
        self.assertAlmostEqual(kept.pop("axis_deg"), 95.4, places=9)
        self.assertEqual(kept, dict(outer="Oe -20000.0", run="run", warnings=["x"]))
        self.assertIsNone(app.magnon_h_parallel_i_kept(events[2:], "run"))

    def test_there_is_no_phe_tab(self):
        self.assertNotIn("PHE", app.RTE_MEASUREMENTS)
        self.assertNotIn("PHE", app.RTE_MEASUREMENT_START)
        self.assertNotIn("PHE", self.notebook.names())

    def test_every_measurement_can_be_chosen_in_turn(self):
        for title in ORDER + ORDER[::-1]:
            self.choose(title)
            self.assertEqual(self.panel.rte_measurement, title)
            self.assertEqual(self.notebook.names(), ["PPMS", *ORDER, "Log"])
            self.assertIs(self.notebook.tabs[1 + ORDER.index(title)], self.tabs.page_tab)
            self.assertIn(self.panel.ppms_simple_mode.get(), app.RTE_MEASUREMENTS[title])

    def test_the_ppms_tab_the_log_tab_and_the_page_itself_change_nothing(self):
        for title in ("PPMS", "Log", "SHHV-angle"):
            before = list(self.notebook.tabs)
            self.choose(title)
            self.assertEqual(self.notebook.tabs, before)
            self.assertEqual(self.panel.rte_measurement, "SHHV-angle")
            self.assertIs(self.notebook.chosen, before[self.notebook.names().index(title)], "the tab clicked stays shown")
        self.assertEqual(self.shell.logged, ["SHHV magnet supply: Lake Shore 643"][:len(self.shell.logged)])

    def test_the_measurement_stays_while_the_page_is_busy(self):
        before = list(self.notebook.tabs)
        self.panel.ppms_field_scan_running = True
        self.assertIs(self.tabs.busy(), True)
        self.assertIs(self.shell.state.environment_busy, True)
        self.choose("AHE")
        self.assertEqual(self.notebook.tabs, before, "nothing moved")
        self.assertEqual(self.panel.rte_measurement, "SHHV-angle")
        self.assertIs(self.notebook.chosen, self.tabs.page_tab, "the page, with its running scan, is shown")
        for _delay, callback in list(self.shell.root.pending):      # once each: the page's own timers re-arm themselves
            callback()
        self.assertEqual(self.showinfo.call_args.args, ("Measurement", "The measurement stays SHHV-angle while a scan runs or the page is busy. Stop the scan, or wait, then choose AHE."))
        self.panel.ppms_field_scan_running = False
        self.assertIs(self.tabs.busy(), False)
        self.assertIs(self.shell.state.environment_busy, False)
        self.choose("AHE")
        self.assertEqual(self.panel.rte_measurement, "AHE")

    def test_busy_follows_both_flags_and_the_claim(self):
        link = app.MAGNON_LINK
        self.assertIs(self.tabs.busy(), False)
        self.panel.ppms_environment_busy = True
        self.assertEqual((self.tabs.busy(), link.claimed, self.shell.state.environment_busy), (True, True, True))
        self.panel.ppms_field_scan_running = True
        self.panel.ppms_environment_busy = False
        self.assertEqual((self.tabs.busy(), link.claimed, self.shell.state.environment_busy), (True, True, True), "held while either flag is up")
        self.panel.ppms_field_scan_running = False
        self.assertEqual((self.tabs.busy(), link.claimed, self.shell.state.environment_busy), (False, False, False))
        self.assertEqual(self.shell.ppms_panel.ui_calls, [(True, True), (True, False)])

    def test_request_stop_sets_both_stop_events(self):
        self.panel.ppms_field_scan_stop_event.clear()
        self.panel.rte_stage_stop_event.clear()
        self.tabs.request_stop()
        self.assertTrue(self.panel.ppms_field_scan_stop_event.is_set())
        self.assertTrue(self.panel.rte_stage_stop_event.is_set())

    def test_safe_close_of_an_idle_page_leaves_the_ppms_connection_alone(self):
        self.tabs.safe_close()
        remote = self.shell.remote
        self.assertEqual((remote.commands, remote.connected), ([], True), "the PPMS connection is the PPMS tab's to close")
        self.assertIs(self.panel.rte_closed, True)
        self.assertIs(app.MAGNON_LINK.claimed, False)
        self.assertIs(self.shell.state.environment_busy, False)
        self.tabs.safe_close()      # a second call does nothing


class CloseDuringAScanTests(support.MagnonEndToEnd):
    def running(self, **kwargs):
        """A scan of the page on the program's notebook, held in a long field ramp to 1000 Oe."""
        h = self.make(tabs=True, **kwargs)
        h.remote.set_hooks[1000.0] = lambda: setattr(h.remote, "pending", 10 ** 9)
        h.panel.start_ppms_field_scan()
        self.pump(h, until=lambda: h.panel.ppms_field_scan_running)
        deadline = time.monotonic() + 30
        while (1000.0, 50.0, LINEAR, DRIVEN) not in h.remote.commands and time.monotonic() < deadline:
            time.sleep(0.005)
        self.assertIn((1000.0, 50.0, LINEAR, DRIVEN), h.remote.commands)
        self.assertIs(h.tabs.busy(), True)
        self.assertIs(h.state.environment_busy, True)
        return h

    def close(self, h):
        """The program's close: closing, request_stop on the Tk thread, then safe_close on the closing thread."""
        h.shell.closing = True
        h.tabs.request_stop()
        closer = threading.Thread(target=h.tabs.safe_close, name="ppms-safe-shutdown")
        closer.start()
        closer.join(timeout=60)
        self.assertFalse(closer.is_alive(), "safe_close returned")

    def test_safe_close_waits_for_the_scans_own_end_and_releases_the_claim(self):
        h = self.running(measurement="SHHV-field", mode="Field", span=("1000", "2000", "1000"))
        self.close(h)
        self.assertEqual(self.field_commands(h), [(1000.0, 50.0, LINEAR, DRIVEN), (1000.0, 50.0, LINEAR, PERSISTENT)],
                         "when safe_close returns the scan's end has run: no further field, no 0 Oe (only PPMS to 0 Oe zeroes it); the field sweep's end sets it Persistent where it is")
        self.assertEqual([entry[:2] for entry in h.log if entry[0] == "6221"], [("6221", "on"), ("6221", "off"), ("6221", "OUTP?")])
        self.assertIs(h.link.claimed, False, "the claim is released")
        self.assertIs(h.remote.connected, True, "the PPMS connection is left for the PPMS tab to close")
        with self.assertRaises(RuntimeError):
            h.executor.submit(lambda: None)         # the page's worker has ended
        events = self.events(h)
        self.assertEqual((events[-1]["event"], events[-1]["outcome"], events[-1]["outputs"]), ("run_finished", "stopped", {"6221": "zeroed", "kepco": "left as it was"}))
        self.assertEqual(self.rows(h), [], "no point was read")
        # What the scan and the page had posted for the Tk thread runs without touching a closed page.
        while h.ui:
            h.ui.pop(0)()
        self.assertFalse(h.panel.ppms_field_scan_running)
        self.assertIs(h.tabs.busy(), False)

    def test_safe_close_frees_the_ppms_tab(self):
        h = self.running(measurement="SHHV-field", mode="Field", span=("1000", "2000", "1000"))
        self.close(h)
        while h.ui:
            h.ui.pop(0)()
        self.assertIs(h.link.claimed, False)
        self.assertIs(h.state.environment_busy, False, "the PPMS tab is not left marked busy")

    def test_safe_close_during_a_rotator_move_ends_it_after_the_step_under_way(self):
        h = self.make(tabs=True, mode="Angle+Field", outer="1000", span=("0", "90", "90"))
        gate, reached = threading.Event(), threading.Event()

        def hold():
            reached.set()
            gate.wait(30)
        h.rotator.hooks[4.5] = hold
        h.panel.start_ppms_field_scan()
        self.pump(h, until=lambda: h.panel.ppms_field_scan_running)
        self.assertTrue(reached.wait(30))
        h.shell.closing = True
        h.tabs.request_stop()
        closer = threading.Thread(target=h.tabs.safe_close)
        closer.start()
        time.sleep(0.05)
        self.assertTrue(closer.is_alive(), "safe_close waits while the step is under way")
        gate.set()
        closer.join(timeout=60)
        self.assertFalse(closer.is_alive())
        self.assertEqual([entry[2] for entry in h.log if entry[0] == "rotator"], [0.9, 1.8, 2.7, 3.6, 4.5], "no step after the one under way")
        self.assertEqual(self.field_commands(h), [(1000.0, 50.0, LINEAR, DRIVEN), (1000.0, 50.0, LINEAR, PERSISTENT)])
        self.assertIs(h.link.claimed, False)
        self.assertEqual(self.events(h)[-1]["outcome"], "stopped")


class SourceTests(unittest.TestCase):
    """The generated transport/magnon/app.py as text."""

    @classmethod
    def setUpClass(cls):
        cls.source = support.SOURCE.read_text(encoding="utf-8")

    def constructed(self, name):
        return re.findall(rf"(?<!class )(?<![A-Za-z_]){name}\(", self.source)

    def test_no_second_ppms_connection(self):
        self.assertEqual(self.constructed("PPMSQDInstrumentReadbackController"), [], "no QDInstrument connection is made by the page")
        self.assertEqual(self.constructed("PPMSMultiPyVuReadbackController"), [])
        self.assertNotRegex(self.source, r"\bimport MultiPyVu|\bfrom MultiPyVu|MultiVuClient\(")
        # The page's own PPMS object (the base page's) is an empty holder: nothing can put a connection in it.
        self.assertEqual(len(self.constructed("PPMSRemoteReadbackController")), 1)
        self.assertFalse(hasattr(app.PPMSRemoteReadbackController, "connect"))
        self.assertEqual(re.findall(r"self\.active = (?!None)", self.source.split("class PPMSRemoteReadbackController:")[1].split("\ndef ")[0]), [])
        self.assertEqual(re.findall(r"ppms_environment_controller\.(?!connected)\w+", self.source), [],
                         "only the link's property names the PPMS connection, and it is the shell's")
        self.assertIn("return self.shell.state.ppms_environment_controller", self.source)

    def test_the_stand_ins_are_what_the_page_builds(self):
        for name in ("STFMRGauss475Controller", "NewmarkNSCA1Controller", "LakeShoreMagnetSupplyController"):
            with self.subTest(controller=name):
                self.assertEqual(self.constructed(name), [], "never built")
        for line in ("'gauss': MagnonPPMSField(self.thread_log),", "'newmark': MagnonPPMSRotator(self.thread_log),", "'lakeshore': MagnonPPMSMagnet(self.thread_log),"):
            self.assertIn(line, self.source)
        self.assertNotIn("newmark_load_performax(", self.source)

    def test_the_stand_ins_talk_through_the_link_only(self):
        body = self.source.split("class MagnonPPMSLink:")[1].split("class MagnonPanel(RTEPanel):")[0]
        self.assertEqual(sorted(set(re.findall(r"remote\.(\w+)", body))), ["active", "backend", "connected", "read_environment", "set_field"],
                         "what the stand-ins ask of the PPMS tab's connection")
        self.assertEqual(len(re.findall(r"\.set_field\(", body)), 2, "one Driven command in ramp_to, one Persistent in zero")
        self.assertNotRegex(body, r"set_temperature|set_chamber|\.disconnect\(\)\s*$")

    def test_the_page_starts_on_the_ppms_magnet_with_the_kepco_unconnected(self):
        shell, _link = support.attach_link(self)
        panel = support.build_page(shell)
        self.addCleanup(panel.ppms_executor.shutdown, wait=False)
        supply = panel._rte_supply()
        self.assertIs(supply.lakeshore, True)
        self.assertIs(type(supply.controller), app.MagnonPPMSMagnet)
        self.assertEqual((supply.name, supply.label, supply.max_current_a()), ("PPMS", "PPMS", 89900.0))
        self.assertEqual({key: type(value).__name__ for key, value in panel.rte_controllers.items() if key != "avtech"},
                         {"kepco": "STFMRKepco4886Controller", "gauss": "MagnonPPMSField", "newmark": "MagnonPPMSRotator", "lakeshore": "MagnonPPMSMagnet",
                          "matrix": "Keithley3706Matrix"})  # the 3706A since 2026-12-07 (user: "also add 3706A in it like the RT program")
        self.assertIs(panel.rte_controllers["kepco"].connected, False)
        self.assertIsNone(panel.rte_controllers["kepco"].instrument)
        self.assertEqual(shell.remote.reads, 0, "building the page asks the PPMS nothing")
        self.assertEqual(shell.remote.commands, [])
        self.assertEqual(shell.ppms_panel.ui_calls, [], "and does not touch the PPMS tab")
        # The start-up boxes are in Oe and Oe/s, inside the PPMS limits.
        self.assertEqual([v.get() for v in panel.ppms_simple_range], ["0", "360", "5"])
        self.assertEqual(panel.rte_magnet_rate.get(), "100")
        self.assertEqual(panel.rte_drive_target.get(), "200")
        self.assertEqual(panel.rte_controllers["lakeshore"].check_rate(panel.rte_magnet_rate.get()), 100.0)


class SharedInstrumentsTests(unittest.TestCase):
    """User, 2026-12-07: "once the device is connected. it should be also showed in green LED in other module"; their
    choice "Share connections": one 6221, 2400 and SR830-1/2/3 connection for the PPMS tab and the measurement tabs."""

    class Device:
        def __init__(self, label):
            self.label, self.connected, self.resource_name, self.lock = label, False, "", threading.RLock()
            self.disconnects = 0

        def disconnect(self):
            self.disconnects += 1
            self.connected = False

    class PPMSTabWithInstruments(support.FakeTab):
        def __init__(self, state):
            super().__init__(state)
            self.ppms_device_connection_vars = {key: support.Var("Not connected") for key in app.MAGNON_SHARED_INSTRUMENTS}
            self.ppms_resource_vars = {key: support.Var("") for key in app.MAGNON_SHARED_INSTRUMENTS}
            self.calls, self.refreshed = [], 0
            for name in ("ppms_host_var", "ppms_port_var", "ppms_connection_var", "ppms_temperature_var", "ppms_temperature_status_var",
                         "ppms_field_var", "ppms_field_status_var", "ppms_angle_live_var", "ppms_pressure_live_var", "ppms_helium_live_var",
                         "ppms_current_live_var"):
                setattr(self, name, support.Var(name))
            for name, state in (("ppms_host_entry", "disabled"), ("ppms_port_entry", "disabled"), ("ppms_connect_button", "disabled"),
                                ("ppms_disconnect_button", "normal"), ("ppms_read_button", "normal")):
                setattr(self, name, types.SimpleNamespace(cget=lambda option, state=state: state if option == "state" else ("192.168.137.5", "192.168.137.109")))

        def connect_ppms_environment(self):
            self.calls.append(("connect PPMS",))

        def disconnect_ppms_environment(self):
            self.calls.append(("disconnect PPMS",))

        def read_ppms_environment_once(self):
            self.calls.append(("read PPMS",))

        def ppms_sources_off(self):
            self.calls.append(("I off",))

        def connect_ppms_device(self, key):
            self.calls.append(("connect", key))

        def disconnect_ppms_device(self, key):
            self.calls.append(("disconnect", key))

        def _update_ppms_control_ui(self):
            self.refreshed += 1

    def setUp(self):
        support.fast_timing(self)
        self.shell = support.FakeShell()
        self.devices = {key: self.Device(key) for key in app.MAGNON_SHARED_INSTRUMENTS}
        self.shell.state.ppms_instrument_controllers = self.devices
        self.shell.ppms_panel = self.PPMSTabWithInstruments(self.shell.state)
        support.attach_link(self, self.shell)
        self.tabs = support.build_tabs(self.shell)
        self.panel = self.tabs.panel
        self.addCleanup(self.panel.ppms_executor.shutdown, wait=True)
        self.showinfo = Mock()
        for name, value in (("showinfo", self.showinfo), ("showerror", Mock())):
            guard = patch.object(app.messagebox, name, value)
            guard.start()
            self.addCleanup(guard.stop)

    def test_the_measurement_tabs_use_the_ppms_tabs_instruments(self):
        for key in app.MAGNON_SHARED_INSTRUMENTS:
            self.assertIs(self.panel.ppms_instrument_controllers[key], self.devices[key])
        self.assertNotIn("zurich", app.MAGNON_SHARED_INSTRUMENTS, "the Zurich is shared through the connection panel (SharedPanelTests)")

    def test_a_change_of_tab_shows_the_connections_on_both_sides(self):
        device = self.devices["6221"]
        device.connected, device.resource_name = True, "GPIB0::30::INSTR"
        self.tabs.tab_changed()
        ppms = self.shell.ppms_panel
        self.assertEqual(self.panel.ppms_device_connection_vars["6221"].get(), "Connected")
        self.assertEqual(ppms.ppms_device_connection_vars["6221"].get(), "Connected")
        self.assertEqual(self.panel.ppms_resource_vars["6221"].get(), "GPIB0::30::INSTR")
        self.assertGreaterEqual(ppms.refreshed, 1)
        device.connected = False
        self.tabs.tab_changed()
        self.assertEqual(self.panel.ppms_device_connection_vars["6221"].get(), "Not connected")
        self.assertEqual(ppms.ppms_device_connection_vars["6221"].get(), "Not connected")
        self.assertEqual(self.panel.ppms_device_connection_vars["2400"].get(), "Not connected")

    def test_the_ppms_tab_does_not_connect_or_disconnect_while_the_measurement_tabs_run(self):
        ppms = self.shell.ppms_panel
        ppms.disconnect_ppms_device("6221")
        self.assertEqual(ppms.calls, [("disconnect", "6221")])
        self.panel.__dict__["ppms_field_scan_running"] = True
        ppms.disconnect_ppms_device("6221")
        ppms.connect_ppms_device("830_a")
        self.assertEqual(ppms.calls, [("disconnect", "6221")], "refused while a scan of the measurement tabs runs")
        self.assertEqual(self.showinfo.call_count, 2)

    def test_the_measurement_tabs_do_not_disconnect_while_the_ppms_tab_scans(self):
        self.devices["6221"].connected = True
        self.shell.state.scan_running = True
        self.panel.disconnect_ppms_device("6221")
        self.assertEqual(self.devices["6221"].disconnects, 0)
        self.assertIn("A scan of the PPMS tab is running", self.showinfo.call_args[0][1])
        self.shell.state.scan_running = False
        self.panel.disconnect_ppms_device("6221")
        self.assertEqual(self.devices["6221"].disconnects, 1)

    def test_i_off_in_the_ppms_tab_also_stops_a_scan_here(self):
        # Independent review, 2026-12-07: a Switch scan here would switch the 6221 on again at its next pulse.
        self.panel.ppms_field_scan_stop_event.clear()
        self.shell.ppms_panel.ppms_sources_off()
        self.assertEqual(self.shell.ppms_panel.calls, [("I off",)])
        self.assertTrue(self.panel.ppms_field_scan_stop_event.is_set())
        self.assertTrue(self.panel.rte_stage_stop_event.is_set())

    def test_i_off_here_also_stops_a_scan_of_the_ppms_tab(self):
        with patch.object(app.RTEPanel, "ppms_sources_off") as own:
            self.panel.ppms_sources_off()
            self.assertEqual(self.shell.ppms_panel.calls, [], "no PPMS-tab scan: nothing sent there")
            self.shell.state.scan_running = True
            self.panel.ppms_sources_off()
        self.assertEqual(own.call_count, 2)
        self.assertEqual(self.shell.ppms_panel.calls, [("I off",)])

    def test_nothing_starts_here_while_the_ppms_tab_connects_an_instrument(self):
        self.shell.ppms_panel.ppms_device_connection_vars["830_b"].set("Connecting and initialising…")
        self.assertEqual(app.MAGNON_LINK.busy_reason(), "The PPMS tab is connecting or disconnecting an instrument")
        self.shell.ppms_panel.ppms_device_connection_vars["830_b"].set("Connected")
        self.assertEqual(app.MAGNON_LINK.busy_reason(), "")

    def test_the_close_here_leaves_the_shared_instruments_to_the_ppms_tab(self):
        # Independent review, 2026-12-07: disconnecting them here broke a PPMS-tab scan's zero-field end at close.
        for device in self.devices.values():
            device.connected = True
        self.panel.safe_close_ppms()
        self.assertEqual({key: device.disconnects for key, device in self.devices.items()}, dict.fromkeys(self.devices, 0))

    def test_no_instrument_reads_while_the_ppms_tab_scans(self):
        self.devices["830_a"].connected = True
        self.shell.state.scan_running = True
        with patch.object(self.panel, "_ppms_query_numbers", side_effect=AssertionError("read while the PPMS tab scans")), \
                patch.object(self.panel, "_read_ppms_current_display", side_effect=AssertionError("read while the PPMS tab scans")):
            data = self.panel._rte_idle_read(317.3)
        self.assertEqual(data["references"]["830_a"][0], "In use by the PPMS tab")
        self.assertEqual(data["current_display"], "in use by the PPMS tab")


class SharedPanelTests(unittest.TestCase):
    """User, 2026-12-07: "all module use the same connection panel pls; 2. add 3706A connection"; their choices: the
    panel above all tabs, and the Zurich shared ("Share it, test well")."""

    class Zurich:
        def __init__(self):
            self.mfli_connected, self.lock, self.disconnects = True, threading.RLock(), 0
            self.mfli_device = "dev4435"

        def disconnect_mfli(self):
            self.disconnects += 1
            self.mfli_connected = False

    class PPMSTabWithPanel(SharedInstrumentsTests.PPMSTabWithInstruments):
        def __init__(self, state):
            super().__init__(state)
            self.ppms_instruments_frame = support.Recorder(None, name="instruments")
            self.zurich_resource, self.zurich_reference, self.zurich_timeconstant = support.Var("MF-DEV4414"), support.Var("Trigger In 2"), support.Var("0.3")
            self.zurich_connect_button, self.zurich_disconnect_button = support.Recorder(None), support.Recorder(None)
            self.polls = 0

        def connect_ppms2_zurich(self, *, apply_only=False):
            self.calls.append(("zurich", apply_only))

        def disconnect_ppms2_zurich(self):
            self.calls.append(("zurich off",))

        def _poll_ppms2_zurich(self):
            self.polls += 1

    def setUp(self):
        support.fast_timing(self)
        self.shell = support.FakeShell()
        self.shell.connection_area = support.Widget()
        self.devices = {key: SharedInstrumentsTests.Device(key) for key in app.MAGNON_SHARED_INSTRUMENTS}
        self.zurich = self.Zurich()
        self.shell.state.ppms_instrument_controllers = self.devices
        self.shell.state.zurich_controller, self.shell.state.zurich_busy = self.zurich, False
        self.shell.ppms_panel = self.PPMSTabWithPanel(self.shell.state)
        support.attach_link(self, self.shell)
        self.tabs = support.build_tabs(self.shell)
        self.panel = self.tabs.panel
        self.made = list(support.Recorder.made)
        self.addCleanup(self.panel.ppms_executor.shutdown, wait=True)
        self.showinfo = Mock()
        for name, value in (("showinfo", self.showinfo), ("showerror", Mock())):
            guard = patch.object(app.messagebox, name, value)
            guard.start()
            self.addCleanup(guard.stop)

    def test_the_pages_own_instrument_rows_are_not_shown(self):
        self.assertTrue(self.panel.rte_measurement_frame.grid_removed)
        self.panel.rte_measurement_frame.grid(row=0, column=0)
        self.assertTrue(self.panel.rte_measurement_frame.grid_removed, "the page's layout cannot put it back")

    def test_the_3706a_cell_is_under_the_2400_with_set_pad(self):
        # User, 2026-12-07: "3706 under 2400, add a button named Set pad. after click it then to set pad pls".
        (cell,) = self.panel.rte_matrix_rows
        self.assertIs(cell.parent, self.shell.ppms_panel.ppms_instruments_frame)
        self.assertEqual((cell.grid_options["row"], cell.grid_options["column"]), (2, 0), "left column, under the 2400")
        parts = {w.options.get("text"): w for w in self.made if w.parent is cell}
        self.assertEqual(parts["3706A matrix:"].options["width"], app.PPMS_CELL_LABEL_CHARS[0], "lined up with the Keithleys")
        self.assertEqual([w.options["textvariable"] for w in self.made if w.parent is cell and "textvariable" in w.options][0],
                         self.panel.rte_resources["matrix"])
        # Short status words, as the PPMS tab's cells (user, 2026-12-07: "make the instruments connection module more
        # compact to leave live reading module more room").
        (status,) = [w for w in self.made if w.parent is cell and w.options.get("width") == app.PPMS_CELL_STATUS_CHARS and "command" not in w.options]
        self.assertEqual(status.options["textvariable"].get(), "Offline")
        self.panel.rte_connections["matrix"].set("Connected: GPIB0::16::INSTR")
        self.assertEqual(status.options["textvariable"].get(), "Online")
        self.panel.rte_connections["matrix"].set("Connection failed: timeout")
        self.assertEqual(status.options["textvariable"].get(), "Warning")
        window = self.panel.magnon_pads_window
        self.assertIs(window.options["shown"], False, "the pads wait for Set pad")
        self.assertEqual(window.options["title"], "3706A pads")
        parts["Set pad"].options["command"]()
        self.assertIs(window.options["shown"], True)
        window.options["WM_DELETE_WINDOW"]()
        self.assertIs(window.options["shown"], False, "closing only hides it")
        pads = [w for w in self.made if w.options.get("textvariable") in self.panel.rte_matrix_pad_vars]
        self.assertEqual(len(pads), 4)
        self.assertEqual({w.parent.parent for w in pads}, {window}, "the I+, I-, V+, V- boxes are in the window")
        buttons = {w.options.get("text"): w for w in self.made if w.parent is pads[0].parent}
        self.assertEqual(buttons["Apply pads"].options["command"], self.panel._rte_matrix_apply)
        with patch.object(self.panel, "_rte_matrix_apply") as apply:
            buttons["Open all"].options["command"]()
        apply.assert_called_once_with(open_all=True)
        self.assertEqual(len(self.panel.rte_matrix_widgets), 6, "boxes and buttons follow the page's busy state")
        for name in app.RTE_MEASUREMENTS:
            self.panel.__dict__["rte_measurement"] = name
            self.panel._rte_show_matrix_rows(False)
            self.assertFalse(cell.grid_removed, name)

    def test_the_rotator_speed_box_beside_the_stage_buttons(self):
        # User, 2026-12-07: "add the speed setting of rotator here, apply the value when do PHE, SHHV angle scan".
        entry = self.panel.magnon_rotator_speed_entry
        self.assertIs(entry.options["textvariable"], self.shell.ppms_panel.ppms_motor_speed_var, "one value with the PPMS tab's Decel box")
        self.assertIn((entry, "normal"), self.panel.rte_edit_widgets, "locked while a scan runs")
        self.assertIs(entry.parent.parent, self.panel.rte_stage_slot, "beside Go to 0°")
        texts = [w.options.get("text") for w in self.made if w.parent is entry.parent]
        self.assertEqual(texts, ["Speed", None, "(0 fast, 14 slow)"])

    def test_the_zurich_is_the_connection_panels(self):
        ppms = self.shell.ppms_panel
        self.assertIs(self.panel.zurich_controller, self.zurich)
        for name in ("zurich_resource", "zurich_reference", "zurich_timeconstant"):
            self.assertIs(getattr(self.panel, name), getattr(ppms, name), name)
        self.assertIsNot(self.panel.zurich_harmonic, getattr(ppms, "zurich_harmonic", None), "the harmonic stays per tab")

    def test_the_ppms_tab_does_not_set_or_read_the_zurich_while_these_tabs_run(self):
        ppms = self.shell.ppms_panel
        ppms.zurich_connect_button.options["command"]()
        ppms._poll_ppms2_zurich()
        self.assertEqual((ppms.calls, ppms.polls), ([("zurich", False)], 1))
        self.panel.__dict__["ppms_field_scan_running"] = True
        ppms.zurich_connect_button.options["command"]()
        ppms.zurich_disconnect_button.options["command"]()
        ppms.connect_ppms2_zurich(apply_only=True)
        ppms._poll_ppms2_zurich()
        self.assertEqual((ppms.calls, ppms.polls), ([("zurich", False)], 1), "refused, and the read waits")
        self.assertEqual(self.showinfo.call_count, 3)
        self.assertEqual(self.shell.root.pending[-1], (1000, ppms._poll_ppms2_zurich), "the PPMS tab's poll is kept going")
        self.panel.__dict__["ppms_field_scan_running"] = False
        self.panel.__dict__["zurich_busy"] = True
        ppms.zurich_disconnect_button.options["command"]()
        self.assertEqual(ppms.calls, [("zurich", False)], "nor while these tabs set the Zurich")

    def test_these_tabs_do_not_read_the_zurich_while_the_ppms_tab_holds_it(self):
        for holder in ("scan_running", "zurich_busy"):
            with self.subTest(holder=holder):
                setattr(self.shell.state, holder, True)
                self.shell.root.pending.clear()
                with patch.object(app.RTEPanel, "_poll_ppms2_zurich") as own_poll:
                    self.panel._poll_ppms2_zurich()
                self.assertEqual(own_poll.call_count, 0)
                self.assertEqual(self.shell.root.pending[-1][0], 1000, "the page's poll is kept going")
                setattr(self.shell.state, holder, False)
        self.assertEqual(app.MAGNON_LINK.busy_reason(), "")
        self.shell.state.zurich_busy = True
        self.assertEqual(app.MAGNON_LINK.busy_reason(), "The PPMS tab is connecting or setting the Zurich")
        self.shell.state.zurich_busy = False
        with patch.object(app.RTEPanel, "_poll_ppms2_zurich") as own_poll:
            self.panel._poll_ppms2_zurich()
        own_poll.assert_called_once_with()

    def test_these_tabs_never_set_or_disconnect_the_shared_zurich(self):
        # Independent review, 2026-12-07: a tab change applied this tab's harmonic to the device, which could land
        # under a PPMS-tab scan that started in between.  The scans set the Zurich at their own start.
        with patch.object(app.RTEPanel, "connect_ppms2_zurich") as own_set, patch.object(app.RTEPanel, "disconnect_ppms2_zurich") as own_off:
            self.panel.connect_ppms2_zurich(apply_only=True)
            self.panel.connect_ppms2_zurich()
            self.panel.disconnect_ppms2_zurich()
        self.assertEqual((own_set.call_count, own_off.call_count), (0, 0))

    def test_the_mf_md_check_follows_the_panels_connection(self):
        self.shell.state.zurich_has_md = False
        self.assertIn("has no MF-MD option", self.panel._zurich_needs_md_text("1+2"))
        self.assertIsNone(self.panel._zurich_needs_md_text("2"))
        self.shell.state.zurich_has_md = True
        self.assertIsNone(self.panel._zurich_needs_md_text("1+2+3"))

    def test_the_avtech_row_is_in_the_connection_panel_for_switch2(self):
        # Independent review, 2026-12-07: hidden with the page's own rows, Switch2 could not be started.
        row = self.panel.rte_avtech_row
        self.assertIs(row.parent, self.shell.ppms_panel.ppms_instruments_frame)
        self.assertEqual((row.grid_options["row"], row.grid_options["column"]), (4, 0), "left column, under the 3706A")
        entry, on, _off = self.panel.rte_connection_widgets["avtech"]
        self.assertIs(entry.parent, row)
        self.assertIs(entry.options["textvariable"], self.panel.rte_resources["avtech"])
        self.assertTrue(row.grid_removed, "not shown for SHHV")
        self.panel.ppms_simple_mode.set(app.SWITCH2_SCAN_MODE)
        self.panel._rte_show_avtech_row()
        self.assertFalse(row.grid_removed, "shown for Switch2")
        with patch.object(self.panel, "_rte_connect") as connect:
            on.options["command"]()
        connect.assert_called_once_with("avtech")

    def test_the_close_here_leaves_the_shared_zurich_to_the_ppms_tab(self):
        self.panel.safe_close_ppms()
        self.assertEqual((self.zurich.disconnects, self.zurich.mfli_connected), (0, True))


if __name__ == "__main__":
    unittest.main()
