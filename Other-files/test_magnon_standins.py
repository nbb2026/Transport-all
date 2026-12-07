"""The stand-ins of the Magnon tabs (Transport_PPMS2_Magnon), one by one, on a
simulated PPMS: MagnonPPMSLink (the PPMS tab's one connection and its busy
state), MagnonPPMSMagnet (where the page had its Lake Shore supply),
MagnonPPMSField (where it had the LS475) and MagnonPPMSRotator (where it had
the Newmark stage).  Offline: no window, no PPMS, nothing connected."""
import threading
import time
import unittest
from unittest.mock import patch

import magnon_test_support as support
from magnon_test_support import app, DRIVEN, LINEAR, PERSISTENT, ZERO_COMMAND, ZERO_RATE


def setUpModule():
    support.install_guards()


def tearDownModule():
    support.remove_guards()


class Base(unittest.TestCase):
    def setUp(self):
        support.fast_timing(self)
        self.shell, self.link = support.attach_link(self)
        self.state, self.tab, self.remote = self.shell.state, self.shell.ppms_panel, self.shell.remote
        self.rotator = self.remote.rotator
        self.logged = []


class LinkTests(Base):
    def test_no_link_before_attach(self):
        with patch.object(app, "MAGNON_LINK", None):
            with self.assertRaisesRegex(RuntimeError, "not attached to the PPMS program"):
                app.magnon_link()
            self.assertIs(app.MagnonPPMSMagnet(print).connected, False)
            self.assertIs(app.MagnonPPMSField(print).connected, False)
            self.assertIs(app.MagnonPPMSRotator(print).connected, False)
        self.assertIs(app.magnon_link(), self.link)

    def test_it_uses_the_ppms_tabs_connection(self):
        link = self.link
        self.assertIs(link.remote, self.remote)
        self.assertIs(link.panel, self.tab)
        self.assertIs(link.state, self.state)
        self.assertIs(link.connected, True)
        self.remote.connected = False
        self.assertIs(link.connected, False)

    def test_the_rotator_needs_the_qdinstrument_backend(self):
        self.assertIs(self.link.rotator_ready, True)
        self.remote.backend = "MultiPyVu"
        self.assertIs(self.link.rotator_ready, False)
        self.remote.backend = app.PPMS_QDINSTRUMENT_BACKEND
        self.remote.connected = False
        self.assertIs(self.link.rotator_ready, False)

    def test_each_busy_reason(self):
        link, state, tab, shell = self.link, self.state, self.tab, self.shell
        self.assertEqual(link.busy_reason(), "")
        for text, on, off in (
                ("The program is closing", lambda: setattr(shell, "closing", True), lambda: setattr(shell, "closing", False)),
                ("The program is closing", lambda: setattr(state, "closed", True), lambda: setattr(state, "closed", False)),
                ("A scan of the PPMS tab is running", lambda: setattr(state, "scan_running", True), lambda: setattr(state, "scan_running", False)),
                ("A macro of the PPMS tab is running", lambda: setattr(tab.macro_runner, "running", True), lambda: setattr(tab.macro_runner, "running", False)),
                ("A macro of the PPMS tab is running", lambda: setattr(tab, "_macro_scan_pending", True), lambda: setattr(tab, "_macro_scan_pending", False)),
                ("The PPMS tab is moving the rotator", lambda: setattr(tab.motor_service, "pending", True), lambda: setattr(tab.motor_service, "pending", False)),
                ("The PPMS tab is busy with a PPMS command", lambda: setattr(state, "environment_busy", True), lambda: setattr(state, "environment_busy", False))):
            on()
            with self.subTest(reason=text):
                self.assertEqual(link.busy_reason(), text)
                self.assertIs(link.claim(True), False, "refused, and it says so")
                self.assertIs(link.claimed, False, "no claim while the PPMS tab is busy")
                self.assertEqual(tab.ui_calls, [], "the PPMS tab's controls were not touched")
            off()
            self.assertEqual(link.busy_reason(), "")

    def test_the_order_of_the_reasons(self):
        # A scan of the PPMS tab also sets environment_busy on some paths: the scan is what is named.
        self.state.scan_running = self.state.environment_busy = True
        self.tab.macro_runner.running = True
        self.assertEqual(self.link.busy_reason(), "A scan of the PPMS tab is running")
        self.shell.closing = True
        self.assertEqual(self.link.busy_reason(), "The program is closing")

    def test_a_claim_holds_the_ppms_tab_busy_and_refreshes_its_controls(self):
        link, state, tab = self.link, self.state, self.tab
        self.assertIs(link.claim(True), True)
        self.assertIs(link.claimed, True)
        self.assertIs(state.environment_busy, True)
        self.assertEqual(tab.ui_calls, [(True, True)])
        self.assertEqual(link.busy_reason(), "", "its own claim is no reason to refuse its own jobs")
        self.assertIs(link.claim(True), True)
        self.assertEqual(tab.ui_calls, [(True, True)], "a second claim does nothing")
        self.assertIs(link.claim(False), True)
        self.assertIs(link.claimed, False)
        self.assertIs(state.environment_busy, False)
        self.assertEqual(tab.ui_calls, [(True, True), (True, False)])
        self.assertIs(link.claim(False), True)
        self.assertEqual(len(tab.ui_calls), 2, "a second release does nothing")

    def test_a_release_does_not_free_a_ppms_tab_that_was_busy_itself(self):
        # The PPMS tab is busy with its own command: a refused claim must not be followed by a release that frees it.
        self.state.environment_busy = True
        self.assertIs(self.link.claim(True), False)
        self.assertIs(self.link.claim(False), True)
        self.assertIs(self.state.environment_busy, True)
        self.assertEqual(self.tab.ui_calls, [])

    def test_a_failing_refresh_of_the_ppms_tab_is_logged_and_the_claim_stands(self):
        def broken(_connected):
            raise RuntimeError("widget gone")
        self.tab._set_ppms_environment_ui = broken
        self.link.claim(True)
        self.assertIs(self.state.environment_busy, True)
        self.assertEqual(self.shell.logged, ["Magnon: the PPMS tab's controls were not updated: widget gone"])

    def test_the_safety_tick_the_cached_reading_the_slowdown_and_a_read(self):
        link = self.link
        self.assertIs(link.safety_ticked(), True)
        self.tab.ppms_control_safety_var.set(False)
        self.assertIs(link.safety_ticked(), False)
        self.assertIsNone(link.cached())
        self.state.last_readback = {"field_oe": 12.0}
        self.assertEqual(link.cached(), {"field_oe": 12.0})
        self.remote.connected = False
        self.assertIsNone(link.cached(), "no reading of a PPMS that is not connected")
        self.remote.connected = True
        self.assertEqual(self.remote.reads, 0, "the cached reading does not ask the PPMS")
        self.assertEqual(link.read()["field_status"], "Persistent")
        self.assertEqual(self.remote.reads, 1)


    def test_the_slow_down_code_is_read_once_at_the_claim(self):
        link, box = self.link, self.tab.ppms_motor_speed_var
        with self.assertRaises(app.NewmarkRefused):
            link.slowdown()             # nothing claimed yet: no code to send
        box.set(" 3 ")
        self.assertIs(link.claim(True), True)
        self.assertEqual((link.slowdown_code, link.slowdown()), (3, 3))
        box.set("9")
        self.assertEqual(link.slowdown(), 3, "a box changed during the scan does not change the scan")
        link.claim(False)
        link.claim(True)
        self.assertEqual(link.slowdown(), 9)
        link.claim(False)
        for typed in ("0", "14"):
            box.set(typed)
            link.claim(True)
            self.assertEqual(link.slowdown(), int(typed))
            link.claim(False)

    def test_a_slow_down_code_that_is_not_a_whole_number_from_0_to_14_refuses_the_move(self):
        link, box = self.link, self.tab.ppms_motor_speed_var
        for typed in ("", "3.7", "15", "-1", "fast", None):
            box.set(typed)
            self.assertIs(link.claim(True), True, "the claim itself stands: a field scan needs no rotator")
            with self.subTest(typed=typed), self.assertRaises(app.NewmarkRefused) as caught:
                link.slowdown()
            self.assertIn("must be a whole number from 0 to 14; no move was sent", str(caught.exception))
            link.claim(False)


class PanelClaimTests(Base):
    def setUp(self):
        super().setUp()
        self.panel = support.build_page(self.shell)
        self.addCleanup(self.panel.ppms_executor.shutdown, wait=False)

    def test_the_pages_busy_flags_claim_and_release_the_ppms_tab(self):
        panel = self.panel
        panel.ppms_environment_busy = True
        self.assertEqual((self.link.claimed, self.state.environment_busy), (True, True))
        panel.ppms_field_scan_running = True
        panel.ppms_environment_busy = False
        self.assertEqual((self.link.claimed, self.state.environment_busy), (True, True), "held while either flag is up")
        panel.ppms_field_scan_running = False
        self.assertEqual((self.link.claimed, self.state.environment_busy), (False, False))
        self.assertEqual(self.tab.ui_calls, [(True, True), (True, False)])

    def test_a_refused_claim_raises_and_resets_both_flags(self):
        panel = self.panel
        for name in ("ppms_environment_busy", "ppms_field_scan_running"):
            self.state.scan_running = True      # the PPMS tab started its scan between the page's check and here
            with self.subTest(flag=name):
                with self.assertRaisesRegex(RuntimeError, "A scan of the PPMS tab is running: nothing was started here"):
                    setattr(panel, name, True)
                self.assertEqual((panel.ppms_environment_busy, panel.ppms_field_scan_running), (False, False))
                self.assertIs(self.link.claimed, False)
                self.assertEqual(self.tab.ui_calls, [])
            self.state.scan_running = False
        self.state.environment_busy = True
        with self.assertRaisesRegex(RuntimeError, "The PPMS tab is busy with a PPMS command: nothing was started here"):
            panel.ppms_environment_busy = True
        self.assertIs(self.state.environment_busy, True, "the PPMS tab's own busy state is left")


class MagnetTests(Base):
    def setUp(self):
        super().setUp()
        self.magnet = app.MagnonPPMSMagnet(self.logged.append)

    def test_what_it_says_it_is(self):
        magnet = self.magnet
        self.assertEqual((magnet.label, magnet.short_label, magnet.arm_problem), ("PPMS magnet", "PPMS", ""))
        self.assertIs(magnet.connected, True)
        self.assertEqual(magnet.effective_max_a, 89900.0)
        self.assertIs(magnet.driven, False)
        self.assertIs(magnet.output_on, False)
        self.assertEqual(magnet.describe(), dict(model="PPMS magnet", backend=app.PPMS_QDINSTRUMENT_BACKEND, unit="Oe", field_limit_oe=89900.0,
                                                 approach="Linear", mode_during_scan="Driven to each field, then Persistent there",
                                                 end_of_scan="left where it is (only PPMS to 0 Oe zeroes it)"))

    def test_the_field_limit(self):
        magnet = self.magnet
        self.assertEqual(magnet.check_current("89900"), 89900.0)
        self.assertEqual(magnet.check_current(-89900), -89900.0)
        self.assertEqual(str(magnet.check_current(-0.0)), "0.0")
        for bad in ("89900.1", -89901, "nan", "inf", "", None, "abc"):
            with self.subTest(value=bad), self.assertRaisesRegex(ValueError, "within ±89900 Oe"):
                magnet.check_current(bad)

    def test_the_rate_limit(self):
        magnet = self.magnet
        self.assertEqual(magnet.check_rate("50"), 50.0)
        self.assertEqual(magnet.check_rate(" 149.9 "), 149.9)
        for bad in ("150", "200", "0", "-5"):
            with self.subTest(rate=bad), self.assertRaisesRegex(ValueError, "greater than 0 and below 150 Oe/s"):
                magnet.check_rate(bad)
        for bad in ("", "fast", None):
            with self.subTest(rate=bad), self.assertRaisesRegex(ValueError, "Rate Oe/s must be a number"):
                magnet.check_rate(bad)
        with self.assertRaises(ValueError):
            magnet.check_rate("nan")

    def test_a_ramp_goes_driven_linear_to_holding_then_persistent_at_the_same_field(self):
        # User, 2026-12-07: "when use the PPMS magnet, after it reach the setting field, pls change from driven to
        # persistent": the field reached Driven is set Persistent at the same field, and the ramp returns (the page
        # measures) only once the PPMS reports Persistent there.
        magnet, remote = self.magnet, self.remote
        seen = []
        reading = magnet.ramp_to(200, 50, threading.Event(), seen.append)
        self.assertEqual(remote.commands, [(200.0, 50.0, LINEAR, DRIVEN), (200.0, 50.0, LINEAR, PERSISTENT)])
        # The Driven ramp to Holding, the reading that finds it there, the switch closing (this fake's two
        # readings), Persistent.
        self.assertEqual([r["field_status"] for r in seen], ["Charging", "Charging", "Holding (driven)", "Holding (driven)",
                                                             "Charging", "Charging", "Persistent"])
        self.assertEqual([r["at_setpoint"] for r in seen[:3]], [False, False, True])
        self.assertEqual(reading["current_a"], 200.5, "the PPMS readback, not the target")
        self.assertEqual((reading["field_status"], reading["at_setpoint"], reading["ramping"]), ("Persistent", True, False))
        self.assertEqual((reading["setpoint_a"], reading["output_on"], reading["fault"]), (200.0, True, False))
        self.assertEqual((magnet.setpoint_a, magnet.current_a, magnet.driven, magnet.output_on, magnet.held_persistent),
                         (200.0, 200.5, True, True, True), "still marked set by these tabs: the scan's end zeroes it")
        self.assertEqual({k: magnet.last_ramp[k] for k in ("start_oe", "target_oe", "rate_oe_s")}, dict(start_oe=0.0, target_oe=200.0, rate_oe_s=50.0))
        self.assertEqual(self.logged[:2], ["Magnon: PPMS field to +200 Oe at 50 Oe/s (Linear, Driven)",
                                           "Magnon: PPMS field +200 Oe reached; setting it Persistent"])
        self.assertEqual(self.logged[-1], "Magnon: PPMS field +200 Oe Persistent")

    def test_the_next_field_starts_from_persistent_with_a_driven_command(self):
        magnet, remote = self.magnet, self.remote
        magnet.ramp_to(200, 50, threading.Event())
        seen = []
        magnet.ramp_to(-100, 50, threading.Event(), seen.append)
        self.assertEqual(remote.commands, [(200.0, 50.0, LINEAR, DRIVEN), (200.0, 50.0, LINEAR, PERSISTENT),
                                           (-100.0, 50.0, LINEAR, DRIVEN), (-100.0, 50.0, LINEAR, PERSISTENT)])
        self.assertEqual(seen[0]["field_status"], "Charging", "the old Persistent reading is not taken for the new field")
        self.assertEqual(magnet.read_state()["at_setpoint"], True)

    def test_persistent_never_confirmed_fails_the_ramp(self):
        magnet, remote = self.magnet, self.remote
        remote.never_persistent = True
        clock = [1000.0]

        def monotonic():
            clock[0] += 700.0
            return clock[0]
        with patch.object(support.field_lifecycle.time, "monotonic", monotonic):
            with self.assertRaises(app.LakeShoreRampError) as caught:
                magnet.ramp_to(200, 50, threading.Event())
        self.assertNotIsInstance(caught.exception, app.LakeShoreRampStopped)
        self.assertIn("+200 Oe was not confirmed Persistent (timed_out)", str(caught.exception))
        self.assertIn("check MultiVu", str(caught.exception))
        self.assertEqual(remote.commands, [(200.0, 50.0, LINEAR, DRIVEN), (200.0, 50.0, LINEAR, PERSISTENT)])
        self.assertEqual((magnet.driven, magnet.held_persistent), (True, False), "the scan's end zeroes it")

    def test_stop_while_it_goes_persistent(self):
        for stopper in ("scan Stop", "request_stop", "closing"):
            with self.subTest(stopper=stopper):
                remote = self.shell.state.ppms_environment_controller = support.FakeRemote(self.shell.log)
                remote.ramp_reads, self.shell.closing = 50, False
                magnet, stop = app.MagnonPPMSMagnet(self.logged.append), threading.Event()
                stoppers = {"scan Stop": stop.set, "request_stop": magnet.request_stop, "closing": lambda: setattr(self.shell, "closing", True)}
                remote.set_hooks[300.0] = lambda: remote.set_hooks.update({300.0: stoppers[stopper]}) or setattr(remote, "pending", 0)
                with self.assertRaises(app.LakeShoreRampStopped) as caught:
                    magnet.ramp_to(300, 50, stop)
                self.assertIn("Stop was pressed while the PPMS field went Persistent at +300 Oe", str(caught.exception))
                self.assertEqual(remote.commands, [(300.0, 50.0, LINEAR, DRIVEN), (300.0, 50.0, LINEAR, PERSISTENT)])
                self.assertEqual((magnet.driven, magnet.held_persistent), (True, False), "the scan's end zeroes it")
                self.shell.closing = False

    def test_a_ramp_without_a_stop_event_or_a_progress_callback(self):
        self.assertEqual(self.magnet.ramp_to(-30, 10)["current_a"], -29.5)
        self.assertEqual(self.remote.commands, [(-30.0, 10.0, LINEAR, DRIVEN), (-30.0, 10.0, LINEAR, PERSISTENT)])

    def test_persistent_at_the_target_is_not_arrival_for_a_driven_ramp(self):
        # The magnet is Persistent at 0 Oe and a scan asks for 0 Oe Driven: the old status must not be taken for arrival.
        remote = self.remote
        remote.offset = 0.0
        seen = []
        self.magnet.ramp_to(0, 50, threading.Event(), seen.append)
        self.assertEqual(remote.commands, [(0.0, 50.0, LINEAR, DRIVEN), (0.0, 50.0, LINEAR, PERSISTENT)])
        driven = [r["field_status"] for r in seen][:[r["field_status"] for r in seen].index("Holding (driven)") + 1]
        self.assertNotIn("Persistent", driven, "Persistent asked only after Holding (driven) was read")
        self.assertEqual(seen[-1]["field_status"], "Persistent")

    def test_the_field_must_hold_for_the_hold_time(self):
        support.fast_timing(self, hold_s=0.05)
        remote, seen, marks = self.remote, [], []
        self.magnet = app.MagnonPPMSMagnet(lambda text: marks.append(len(seen)) if "setting it Persistent" in text else None)
        flicker = iter(["Holding (driven)", "Charging"])

        def hook(sim):
            if not sim.pending and sim.status_override is None and sim.commands:
                sim.status_override = next(flicker, None)
            elif sim.status_override is not None:
                sim.status_override = next(flicker, None)
        remote.read_hooks.append(hook)
        started = time.monotonic()
        self.magnet.ramp_to(100, 50, threading.Event(), seen.append)
        statuses = [r["field_status"] for r in seen][:marks[0]]      # the Driven part, before Persistent is asked
        self.assertIn("Charging", statuses[statuses.index("Holding (driven)"):], "the status left Holding once")
        last_break = len(statuses) - 1 - statuses[::-1].index("Charging")
        self.assertGreaterEqual(len(statuses) - last_break - 1, 2, "held over more than one reading after the break")
        self.assertGreaterEqual(time.monotonic() - started, 0.05)

    def test_a_small_step_is_not_accepted_before_its_wait(self):
        # A step within the 2 Oe arrival window reads "Holding" at the old field at once: it is given time to be made.
        self.assertEqual((app.MAGNON_FIELD_SMALL_STEP_OE, app.MAGNON_FIELD_SMALL_STEP_WAIT_S), (4.0, 0.0), "3 s in the program; 0 in these tests")
        magnet, remote = self.magnet, self.remote
        remote.offset, remote.ramp_reads = 0.0, 0
        magnet.ramp_to(100, 50, threading.Event())
        for step, waits in ((1.0, True), (4.0, True), (-3.0, True), (4.5, False), (0.0, False)):
            with self.subTest(step=step), patch.object(app, "MAGNON_FIELD_SMALL_STEP_WAIT_S", 0.08):
                here, seen, started = remote.target, [], time.monotonic()
                magnet.ramp_to(here + step, 50, threading.Event(), seen.append)
                took = time.monotonic() - started
                if waits:
                    self.assertGreaterEqual(took, 0.08)
                    self.assertGreater(len(seen), 2, "read on while it waits")
                else:
                    self.assertLess(took, 0.07)
                self.assertEqual(remote.commands[-2:], [(here + step, 50.0, LINEAR, DRIVEN), (here + step, 50.0, LINEAR, PERSISTENT)])

    def test_stop_during_the_wait_of_a_small_step(self):
        magnet, remote, stop = self.magnet, self.remote, threading.Event()
        remote.offset, remote.ramp_reads = 0.0, 0
        magnet.ramp_to(100, 50, threading.Event())
        remote.read_hooks.append(lambda sim: stop.set() if sim.target == 101.0 else None)
        with patch.object(app, "MAGNON_FIELD_SMALL_STEP_WAIT_S", 30.0), self.assertRaises(app.LakeShoreRampStopped):
            magnet.ramp_to(101, 50, stop)

    def test_stop_before_a_ramp_sends_nothing(self):
        stop = threading.Event()
        stop.set()
        with self.assertRaises(app.LakeShoreRampStopped) as caught:
            self.magnet.ramp_to(500, 50, stop)
        self.assertIn("nothing was sent", str(caught.exception))
        self.assertEqual(self.remote.commands, [])
        self.assertIs(self.magnet.driven, False, "a scan that sent nothing has not set the field")

    def test_request_stop_before_a_ramp_sends_nothing_until_it_is_cleared(self):
        magnet = self.magnet
        magnet.request_stop()
        with self.assertRaises(app.LakeShoreRampStopped):
            magnet.ramp_to(500, 50, threading.Event())
        self.assertEqual(self.remote.commands, [])
        magnet.clear_stop_request()
        magnet.ramp_to(500, 50, threading.Event())
        self.assertEqual(self.remote.commands, [(500.0, 50.0, LINEAR, DRIVEN), (500.0, 50.0, LINEAR, PERSISTENT)])

    def test_the_program_closing_stops_a_ramp_before_it_is_sent(self):
        self.shell.closing = True
        with self.assertRaises(app.LakeShoreRampStopped):
            self.magnet.ramp_to(500, 50, threading.Event())
        self.assertEqual(self.remote.commands, [])

    def test_stop_during_a_ramp(self):
        magnet, remote, stop = self.magnet, self.remote, threading.Event()
        remote.ramp_reads = 50
        remote.read_hooks.append(lambda sim: stop.set() if sim.reads == 4 else None)
        with self.assertRaises(app.LakeShoreRampStopped) as caught:
            magnet.ramp_to(1000, 50, stop)
        self.assertIn("Stop was pressed while the PPMS field went to +1000 Oe", str(caught.exception))
        self.assertEqual(remote.commands, [(1000.0, 50.0, LINEAR, DRIVEN)], "nothing further is sent by the ramp")
        self.assertEqual(remote.reads, 4, "no further reading after Stop")
        self.assertIs(magnet.driven, True, "the scan's end knows the field was set")
        self.assertTrue(0 < caught.exception.current_a < 1000, caught.exception.current_a)

    def test_a_fault_status_fails_the_ramp(self):
        for status in ("Magnet fault", "Quench", "Unknown", "Power supply error"):
            with self.subTest(status=status):
                remote = self.shell.state.ppms_environment_controller = support.FakeRemote(self.shell.log)
                remote.set_hooks[300.0] = lambda remote=remote, status=status: setattr(remote, "status_override", status)
                magnet = app.MagnonPPMSMagnet(self.logged.append)
                with self.assertRaises(app.LakeShoreRampError) as caught:
                    magnet.ramp_to(300, 50, threading.Event())
                self.assertIn(repr(status), str(caught.exception))
                self.assertIn("check MultiVu", str(caught.exception))
                self.assertNotIsInstance(caught.exception, app.LakeShoreRampStopped)
                self.assertEqual(remote.commands, [(300.0, 50.0, LINEAR, DRIVEN)])
                self.assertEqual(remote.reads, 2, "the reading before the command and the one that showed the fault")

    def test_a_field_that_never_arrives_times_out(self):
        remote = self.remote
        remote.status_override = "Charging"
        clock = [1000.0]

        def monotonic():
            clock[0] += 400.0
            return clock[0]
        with patch.object(app.time, "monotonic", monotonic):
            with self.assertRaises(app.LakeShoreRampError) as caught:
                self.magnet.ramp_to(100, 50, threading.Event())
        self.assertIn("did not reach +100 Oe in time", str(caught.exception))
        self.assertIn("(Charging)", str(caught.exception))
        self.assertEqual(remote.commands, [(100.0, 50.0, LINEAR, DRIVEN)])

    def test_a_ramp_refuses_a_field_or_a_rate_outside_the_limits_before_anything_is_sent(self):
        for target, rate in ((90000, 50), (-89901, 50), (100, 150), (100, 0), (float("nan"), 50)):
            with self.subTest(target=target, rate=rate), self.assertRaises(ValueError):
                self.magnet.ramp_to(target, rate, threading.Event())
        self.assertEqual(self.remote.commands, [])
        self.assertEqual(self.remote.reads, 0)
        self.assertIs(self.magnet.driven, False)

    def test_a_ramp_needs_the_ppms_connected(self):
        self.remote.connected = False
        with self.assertRaisesRegex(RuntimeError, "The PPMS is not connected: connect it in the PPMS tab first"):
            self.magnet.ramp_to(100, 50, threading.Event())
        with self.assertRaisesRegex(RuntimeError, "The PPMS is not connected"):
            self.magnet.read_state()
        with self.assertRaisesRegex(RuntimeError, "The PPMS is not connected"):
            self.magnet.zero()
        self.assertEqual(self.remote.commands, [])

    def test_zero_goes_to_0_oe_persistent_at_the_zero_rate(self):
        magnet, remote = self.magnet, self.remote
        magnet.ramp_to(800, 50, threading.Event())
        self.logged.clear()
        reading = magnet.zero(50)
        self.assertEqual(remote.commands, [(800.0, 50.0, LINEAR, DRIVEN), (800.0, 50.0, LINEAR, PERSISTENT), ZERO_COMMAND],
                         "one command: 0 Oe, 100 Oe/s, Linear, Persistent")
        self.assertEqual(ZERO_RATE, 100.0)
        self.assertIs(magnet.driven, False)
        self.assertEqual((magnet.setpoint_a, reading["field_status"], reading["at_setpoint"], reading["output_on"]), (0.0, "Persistent", True, False))
        self.assertEqual(self.logged[0], "Magnon: PPMS field to 0 Oe at 100 Oe/s, then Persistent")

    def test_zero_that_is_not_confirmed_raises_and_the_field_stays_marked_driven(self):
        magnet, remote = self.magnet, self.remote
        magnet.ramp_to(800, 50, threading.Event())
        remote.never_persistent = True
        clock = [1000.0]

        def monotonic():
            clock[0] += 700.0
            return clock[0]
        with patch.object(support.field_lifecycle.time, "monotonic", monotonic):
            with self.assertRaises(RuntimeError) as caught:
                magnet.zero()
        self.assertIn("0 Oe Persistent was not confirmed (timed_out)", str(caught.exception))
        self.assertIn("check MultiVu", str(caught.exception))
        self.assertEqual(remote.commands[-1], ZERO_COMMAND)
        self.assertEqual(remote.commands.count(ZERO_COMMAND), 1, "the zero is sent once, not again by the confirmation")
        self.assertIs(magnet.driven, True, "not confirmed: the next scan's end zeroes again")

    def test_zero_with_a_fault_status_raises(self):
        magnet, remote = self.magnet, self.remote
        magnet.ramp_to(800, 50, threading.Event())
        remote.set_hooks[0.0] = lambda: setattr(remote, "status_override", "Magnet fault")
        with self.assertRaisesRegex(RuntimeError, r"0 Oe Persistent was not confirmed \(blocked\)"):
            magnet.zero()
        self.assertIs(magnet.driven, True)

    def test_zero_whose_command_fails_raises(self):
        self.magnet.driven = True
        self.remote.set_error = RuntimeError("SetField return code 3")
        with self.assertRaisesRegex(RuntimeError, "SetField return code 3"):
            self.magnet.zero()
        self.assertIs(self.magnet.driven, True)

    def test_read_state(self):
        magnet, remote = self.magnet, self.remote
        reading = magnet.read_state()
        self.assertEqual(reading, dict(current_a=0.0, setpoint_a=0.0, voltage_v=reading["voltage_v"], output_on=False, field_status="Persistent",
                                       at_setpoint=True, fault=False, temperature_k=300.0, ramping=False))
        self.assertNotEqual(reading["voltage_v"], reading["voltage_v"], "no voltage on a PPMS magnet: NaN")
        self.assertEqual(magnet.read_current(), 0.0)
        remote.status_override = "Quench"
        self.assertIs(magnet.read_state()["fault"], True)
        self.assertIs(magnet.reading["fault"], True)
        self.assertEqual(remote.commands, [], "reading sends nothing")

    def test_the_parts_the_page_calls_on_a_supply_do_nothing_to_the_ppms(self):
        magnet = self.magnet
        self.assertEqual(magnet.connect(), "PPMS magnet")
        self.assertIsNone(magnet.disconnect())
        self.assertIsNone(magnet.disconnect(closing=True))
        self.assertIsNone(magnet.safe_output_off())
        self.assertEqual(self.remote.commands, [])
        self.assertIs(self.remote.connected, True, "the connection is the PPMS tab's to close")

    def test_the_live_texts_are_in_oe(self):
        self.assertEqual(app.lakeshore_live_text({}), "-- Oe")
        self.assertEqual(app.lakeshore_live_text(dict(current_a=199.96, setpoint_a=200.0, field_status="Holding (driven)")),
                         "+200.0 Oe (set +200.0) Holding (driven)")
        self.assertEqual(app.lakeshore_state_word({}), "Connected")
        self.assertEqual(app.lakeshore_state_word(dict(fault=True)), "FIELD FAULT")
        self.assertEqual(app.lakeshore_state_word(dict(at_setpoint=True)), "At setpoint")
        self.assertEqual(app.lakeshore_state_word(dict(at_setpoint=False)), "Ramping")


class FieldTests(Base):
    def test_it_reads_the_ppms_field_in_oe(self):
        field = app.MagnonPPMSField(self.logged.append)
        self.assertIs(field.connected, True)
        self.remote.field_oe = -1234.5
        self.assertEqual(field.read_field(), -1234.5)
        self.assertEqual(field.value_in_gauss(field.read_field()), -1234.5)
        self.assertEqual(field.connect(), "PPMS field")
        self.assertIsNone(field.disconnect())
        self.assertEqual(self.remote.commands, [])
        self.assertEqual(self.remote.reads, 3)

    def test_it_needs_the_ppms_connected(self):
        field = app.MagnonPPMSField(self.logged.append)
        self.remote.connected = False
        self.assertIs(field.connected, False)
        with self.assertRaisesRegex(RuntimeError, "The PPMS is not connected: connect it in the PPMS tab first"):
            field.read_field()
        self.assertEqual(self.remote.reads, 0)


class RotatorTests(Base):
    def setUp(self):
        super().setUp()
        self.stage = app.MagnonPPMSRotator(self.logged.append)
        self.rotator.offset = 0.0
        self.progress = []
        self.claim("0")

    def claim(self, code):
        """The page's claim, which reads the PPMS tab's slow-down box."""
        self.link.claim(False)
        self.tab.ppms_motor_speed_var.set(code)
        self.assertIs(self.link.claim(True), True)

    def move(self, target, stop=None):
        return self.stage.move_to_deg(target, threading.Event() if stop is None else stop, lambda px, degrees: self.progress.append((px, degrees)))

    def targets(self):
        return [target for target, _speed, _index in self.rotator.moves]

    def test_what_it_says_it_is(self):
        stage = self.stage
        self.assertEqual((stage.label, stage.identity, stage.steps_per_degree), ("PPMS rotator", "PPMS Horizontal Rotator", 1.0))
        self.assertIs(stage.connected, True)
        self.assertEqual((stage.in_move, stage.motion_may_run), (False, False))
        self.assertEqual(app.MAGNON_ROTATOR_STEP_DEG, 0.9)
        self.assertEqual((app.MAGNON_ROTATOR_MIN_DEG, app.MAGNON_ROTATOR_MAX_DEG, app.NEWMARK_CABLE_LIMIT_DEG), (-10.0, 370.0, 370.0))

    def test_a_5_degree_move_goes_in_steps_of_at_most_0_9(self):
        self.claim("2")
        state = self.move(5)
        self.assertEqual(self.targets(), [0.9, 1.8, 2.7, 3.6, 4.5, 5.0])
        self.assertEqual({(speed, index) for _target, speed, index in self.rotator.moves}, {(2, 5.0)},
                         "the PPMS tab's decel code, and the final angle as each step's index target")
        self.assertEqual(self.progress, [(angle, angle) for angle in (0.9, 1.8, 2.7, 3.6, 4.5, 5.0)])
        self.assertEqual(state, dict(px=5.0, mst="AtTarget", moving=False, status_text="AtTarget", steps_per_degree=1.0, angle_deg=5.0))
        self.assertEqual((self.stage.in_move, self.stage.motion_may_run), (False, False))
        self.assertIs(self.stage.last_state, state)

    def test_a_360_degree_move(self):
        self.move(360)
        targets = self.targets()
        self.assertEqual(len(targets), 400)
        self.assertEqual((targets[0], targets[1], targets[-2], targets[-1]), (0.9, 1.8, 359.1, 360.0))
        for before, after in zip([0.0] + targets, targets):
            self.assertGreater(after, before)
            self.assertLessEqual(after - before, 0.9 + 1e-9)
        self.assertEqual(self.rotator.angle, 360.0)

    def test_a_move_back_from_360_degrees(self):
        self.rotator.angle = 360.0
        self.move(0)
        targets = self.targets()
        self.assertEqual(len(targets), 400)
        self.assertEqual((targets[0], targets[-2], targets[-1]), (359.1, 0.9, 0.0))
        for before, after in zip([360.0] + targets, targets):
            self.assertLess(after, before)
            self.assertLessEqual(before - after, 0.9 + 1e-9)

    def test_minus_360_degrees_is_outside_the_rotators_travel(self):
        with self.assertRaises(app.NewmarkRefused) as caught:
            self.move(-360)
        self.assertEqual(str(caught.exception), "The PPMS rotator travels from -10° to 370°; -360° was not sent")
        self.assertEqual(self.rotator.moves, [])

    def test_a_bad_slow_down_code_refuses_the_move_before_anything_is_sent(self):
        for typed in ("", "15", "3.5"):
            self.claim(typed)
            with self.subTest(typed=typed), self.assertRaisesRegex(app.NewmarkRefused, "whole number from 0 to 14; no move was sent"):
                self.move(5)
        self.assertEqual(self.rotator.moves, [])
        self.assertIs(self.stage.in_move, False)

    def test_a_move_from_where_the_rotator_is(self):
        self.rotator.angle = 10.0
        self.move(8.5)
        self.assertEqual(self.targets(), [9.1, 8.5])

    def test_no_move_when_it_is_there_already(self):
        self.rotator.angle = 45.0
        state = self.move(45)
        self.assertEqual(self.rotator.moves, [])
        self.assertEqual(state["angle_deg"], 45.0)

    def test_the_angle_limit(self):
        for bad in (370.1, -10.1, -361, 720, float("nan"), float("inf")):
            with self.subTest(angle=bad), self.assertRaises(app.NewmarkRefused) as caught:
                self.move(bad)
            self.assertIn("The PPMS rotator travels from -10° to 370°", str(caught.exception))
        self.assertEqual(self.rotator.moves, [])
        self.assertEqual(self.rotator.reads, 0, "refused before the rotator is asked anything")
        self.move(-10)
        self.assertEqual(self.targets()[-1], -10.0)
        self.move(370)
        self.assertEqual(self.targets()[-1], 370.0)

    def test_a_bad_status_refuses_the_move(self):
        for status in ("Moving", "AtLimitSwitch", "PositionFailure", "PositionUnknown"):
            self.rotator.status = status
            with self.subTest(status=status):
                with self.assertRaises(app.NewmarkRefused) as caught:
                    self.move(5)
                self.assertIn(f"The PPMS rotator reports {status} at +0.000°, so no move is sent", str(caught.exception))
                with self.assertRaises(app.NewmarkRefused):
                    self.stage.check_ready()
        self.assertEqual(self.rotator.moves, [])
        self.rotator.status = "AtIndexSwitch"
        self.assertEqual(self.stage.check_ready(), "AtIndexSwitch")
        self.move(0.5)
        self.assertEqual(self.targets(), [0.5])

    def test_stop_before_a_move_sends_nothing(self):
        stop = threading.Event()
        stop.set()
        with self.assertRaises(app.NewmarkStopRequested) as caught:
            self.move(5, stop)
        error = caught.exception
        self.assertEqual((error.stopped, error.px, error.before), (True, 0.0, True))
        self.assertEqual(self.rotator.moves, [])
        self.assertIs(self.stage.in_move, False)

    def test_stop_during_a_move_ends_it_after_the_step_under_way(self):
        stop = threading.Event()
        self.rotator.hooks[2.7] = stop.set
        with self.assertRaises(app.NewmarkStopRequested) as caught:
            self.move(5, stop)
        error = caught.exception
        self.assertEqual(self.targets(), [0.9, 1.8, 2.7], "no step after the one under way")
        self.assertEqual((error.stopped, error.px, error.before), (True, 2.7, False))
        self.assertEqual((self.stage.in_move, self.stage.motion_may_run), (False, False))

    def test_the_program_closing_ends_a_move(self):
        self.rotator.hooks[1.8] = lambda: setattr(self.shell, "closing", True)
        with self.assertRaises(app.NewmarkStopRequested):
            self.move(5)
        self.assertEqual(self.targets(), [0.9, 1.8])

    def test_stop_while_the_rotator_still_reads_moving(self):
        stop = threading.Event()

        def pressed():
            stop.set()
            self.rotator.status = "Moving"
        self.rotator.hooks[0.9] = pressed
        with self.assertRaises(app.NewmarkStopRequested) as caught:
            self.move(5, stop)
        self.assertIs(caught.exception.stopped, False, "not confirmed still after the settle time")
        self.assertIs(self.stage.motion_may_run, True)

    def test_stop_and_then_an_unreadable_angle(self):
        stop = threading.Event()

        def pressed():
            stop.set()
            self.rotator.read_error = RuntimeError("GetPPMSItem failed")
        self.rotator.hooks[0.9] = pressed
        with self.assertRaises(app.NewmarkMotionError) as caught:
            self.move(5, stop)
        self.assertIn("the angle could not be read afterwards (GetPPMSItem failed): check MultiVu", str(caught.exception))
        self.assertIs(self.stage.motion_may_run, True)
        self.assertIs(self.stage.in_move, False)

    def test_a_failed_step_is_a_motion_error_and_nothing_further_is_sent(self):
        self.rotator.fail_at = 1.8
        with self.assertRaises(app.NewmarkMotionError) as caught:
            self.move(5)
        self.assertIn("The PPMS rotator move to +5° failed: Abnormal motor status", str(caught.exception))
        self.assertEqual(self.targets(), [0.9, 1.8])
        self.assertIs(self.stage.in_move, False)

    def test_it_needs_the_qdinstrument_backend(self):
        self.remote.backend = "MultiPyVu"
        self.assertIs(self.stage.connected, False)
        for call in (lambda: self.move(5), self.stage.read_state, self.stage.check_ready, self.stage.stop):
            with self.assertRaisesRegex(app.NewmarkStageError, "needs the PPMS connected in the PPMS tab with the QDInstrument backend"):
                call()
        self.assertEqual(self.rotator.moves, [])

    def test_read_state_and_stop(self):
        self.rotator.angle = -12.5
        self.assertEqual(self.stage.read_state(), dict(px=-12.5, mst="AtTarget", moving=False, status_text="AtTarget", steps_per_degree=1.0, angle_deg=-12.5))
        self.assertEqual(self.stage.stop(), dict(stopped=True, px=-12.5, notes=[], steps_per_degree=1.0, angle_deg=-12.5, aborted=False))
        self.assertIs(self.stage.motion_may_run, False)
        self.rotator.status = "Moving"
        self.assertIs(self.stage.read_state()["moving"], True)
        self.assertIs(self.stage.stop()["stopped"], False)
        self.assertIs(self.stage.motion_may_run, True)
        self.assertEqual(self.rotator.moves, [], "there is no stop command: nothing is sent")

    def test_what_the_page_cannot_do_to_the_ppms_rotator(self):
        for call, text in ((self.stage.clear_limit_error, "use MultiVu"), (self.stage.enable_driver, "use MultiVu"), (self.stage.set_zero, "set in MultiVu")):
            with self.assertRaisesRegex(app.NewmarkStageError, text):
                call()
        self.assertEqual(self.stage.connect(), "PPMS Horizontal Rotator")
        self.assertIsNone(self.stage.disconnect())
        self.assertEqual(app.newmark_stage_text(dict(angle_deg=5, status_text="AtTarget")), "Rotator: +5.000°")
        self.assertEqual(app.newmark_stage_text(dict(angle_deg=5, status_text="Moving")), "Rotator: +5.000°, Moving")
        self.assertEqual(app.newmark_angle_text(None, 1.0), "an unread angle")
        self.assertEqual(app.newmark_angle_text(-2.5, 1.0), "-2.500°")


class OutputsTextTests(unittest.TestCase):
    def test_the_end_of_scan_texts(self):
        left = app.MAGNON_FIELD_LEFT
        self.assertEqual(left, "left as it was")
        self.assertEqual(app.rte_outputs_text({"6221": "zeroed", "kepco": "zeroed"}, supply="PPMS"), "PPMS and 6221 zeroed")
        self.assertEqual(app.rte_outputs_text({"6221": "zeroed", "kepco": left}, supply="PPMS"), "6221 zeroed; PPMS field left as it was")
        self.assertEqual(app.rte_outputs_text({"6221": "zero FAILED: x", "kepco": left}, supply="PPMS"), "6221 zero FAILED: check it; PPMS field left as it was")
        self.assertIn("PPMS zero FAILED", app.rte_outputs_text({"6221": "zeroed", "kepco": "zero FAILED: no"}, supply="PPMS"))
        self.assertEqual(app.rte_unconfirmed_outputs({"6221": "zeroed", "kepco": left}, "PPMS"), [])
        self.assertEqual(app.rte_unconfirmed_outputs({"6221": "zeroed", "kepco": "zero FAILED: no"}, "PPMS"), ["PPMS"])
        self.assertEqual(app.rte_unconfirmed_outputs(None, "PPMS"), ["6221", "PPMS"])


if __name__ == "__main__":
    unittest.main()
