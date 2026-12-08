"""Set H and Zero H on the PPMS page end Persistent, and the status line says
when the PPMS reports Persistent at the setpoint.  Field scans starting at a
Persistent field wait for the Driven status.

Offline, without Tk: the field commands go to a mock or a fake PPMS, and
readings are fed in by hand, each with the time it was begun.
"""
import inspect
import threading
import types
import unittest
from concurrent.futures import Future
from unittest.mock import Mock, patch

import transport.ppms.engine.runner as runner_mod
import transport.ppms.ui.panel as panel_mod
from transport.ppms.controllers.environment import PPMS_MULTIPYVU_BACKEND, PPMS_QDINSTRUMENT_BACKEND
from transport.ppms.engine.errors import PPMSMotorScanError
from transport.ppms.engine.runner import PPMSScanRunner, ppms_field_is_ready
from transport.ppms.state import PPMSAppState
from transport.ppms.ui.panel import PPMSPanelView, PPMS_PERSISTENT_CONFIRM_S, PPMS_PERSISTENT_MARGIN_S

GOING = "Going to +5000 Oe, then Persistent…"
CONFIRMED = "Field +5000 Oe reached; Persistent confirmed"
SCAN_TOOK_OVER = "The field scan now sets the field; Persistent no longer followed"
MACRO_TOOK_OVER = "The Macro now sets the field; Persistent no longer followed"


class Var:
    def __init__(self, value=None): self.value = value
    def get(self): return self.value
    def set(self, value): self.value = value


class ImmediateExecutor:
    def submit(self, fn, *args):
        result = Future()
        try: result.set_result(fn(*args))
        except BaseException as error: result.set_exception(error)
        return result


class Clock:
    def __init__(self): self.now = 1000.
    def __call__(self): return self.now


def reading(field, status):
    return dict(field_oe=float(field), field_status=status, temperature_k=300., temperature_status="Stable")


class PersistentSetpointTests(unittest.TestCase):
    def make_panel(self):
        panel = PPMSPanelView.__new__(PPMSPanelView)
        panel.state = PPMSAppState()
        panel.shell = types.SimpleNamespace(closing=False, root=None, post_ui=lambda callback: callback(), thread_log=Mock())
        panel.root = None
        panel.state.environment_busy = False
        panel.state.scan_running = False
        panel.state.scan_stop_event = threading.Event()
        panel.state.ppms_executor = ImmediateExecutor()
        panel.runner = PPMSScanRunner(panel.state, post_ui=lambda callback: callback())
        panel.post_ui = lambda callback: callback()
        panel._require_ppms_control_ready = lambda: None
        panel._set_ppms_environment_ui = lambda connected: None
        panel._draw_ppms_helium_history = lambda: None
        panel._check_ppms_helium_warning = lambda result: None
        for name in ("ppms_connection_var", "ppms_temperature_var", "ppms_temperature_status_var",
                     "ppms_field_var", "ppms_field_status_var", "ppms_angle_live_var",
                     "ppms_current_live_var", "ppms_pressure_live_var", "ppms_helium_live_var"):
            setattr(panel, name, Var(""))
        panel.ppms_field_target_var = Var("5000")
        panel.ppms_field_rate_var = Var("100")
        panel.ppms_field_approach_var = Var("No overshoot")
        panel.ppms_field_mode_var = Var("Persistent")
        panel.state.ppms_environment_controller = Mock(backend=PPMS_QDINSTRUMENT_BACKEND)
        self.clock = Clock()
        patcher = patch.object(panel_mod.time, "monotonic", self.clock)
        patcher.start()
        self.addCleanup(patcher.stop)
        msg_patcher = patch.object(panel_mod, "messagebox")
        msg_patcher.start()
        self.addCleanup(msg_patcher.stop)
        return panel

    def press(self, panel, button, before):
        """Press a field button; the command's own readback shows ``before``."""
        panel.state.ppms_environment_controller.set_field.return_value = reading(*before)
        button()
        self.sent = self.clock.now

    def feed(self, panel, field, status, after=None, taken=None):
        """A live reading arriving ``after`` s after the command, begun at ``taken``."""
        if after is not None:
            self.clock.now = self.sent + after
        data = dict(reading(field, status), read_at=self.clock.now if taken is None else taken)
        panel._apply_ppms_environment_readback(data)
        return panel.ppms_connection_var.get()

    def test_set_h_and_zero_h_send_the_persistent_end_mode(self):
        panel = self.make_panel()
        self.press(panel, panel.set_ppms_field, (0, "StablePersistent"))
        panel.state.ppms_environment_controller.set_field.assert_called_once_with(5000., 100., 1, 0)
        self.assertEqual(panel.ppms_connection_var.get(), GOING)
        panel.state.ppms_environment_controller.reset_mock()
        self.press(panel, panel.zero_ppms_field, (5000, "StablePersistent"))
        panel.state.ppms_environment_controller.set_field.assert_called_once_with(0., 100., 1, 0)
        self.assertEqual(panel.ppms_field_target_var.get(), "0")
        self.assertEqual(panel.ppms_connection_var.get(), "Going to +0 Oe, then Persistent…")

    def test_status_follows_the_field_until_persistent_at_the_setpoint(self):
        panel = self.make_panel()
        self.press(panel, panel.set_ppms_field, (0, "StablePersistent"))
        for after, field, status in ((1, 0, "WarmingSwitch"), (20, 2000, "Charging"),
                                     (50, 5000, "Charging"), (60, 5000, "CoolingSwitch")):
            self.assertEqual(self.feed(panel, field, status, after), GOING, status)
        self.assertEqual(panel.ppms_field_status_var.get(), "Status: CoolingSwitch")
        self.assertEqual(self.feed(panel, 5000.4, "StablePersistent", 90), CONFIRMED)
        self.assertEqual(panel.ppms_field_status_var.get(), "Status: StablePersistent")
        self.assertIsNone(panel.state.persistent_watch)
        panel.ppms_connection_var.set("Temperature command")
        self.assertEqual(self.feed(panel, 5000, "StablePersistent", 200), "Temperature command",
                         "said once, then the line is free for other commands")

    def test_zero_h_confirms_persistent_within_the_field_tolerance(self):
        panel = self.make_panel()
        self.press(panel, panel.zero_ppms_field, (5000, "StablePersistent"))
        self.feed(panel, 2500, "Discharging", 25)
        self.assertEqual(self.feed(panel, -0.2181174, "StablePersistent", 80),
                         "Field +0 Oe reached; Persistent confirmed")

    def test_readings_taken_before_the_command_never_count(self):
        # Another target: a late reading of the old Persistent field must not
        # be reported as "Persistent away from the setpoint".
        panel = self.make_panel()
        self.press(panel, panel.set_ppms_field, (0, "WarmingSwitch"))
        self.assertEqual(self.feed(panel, 0, "StablePersistent", 0.2, taken=self.sent - 0.3), GOING)
        self.assertIsNotNone(panel.state.persistent_watch)
        # The same field again: a late reading from before the switch cycle
        # must not confirm it.
        panel = self.make_panel()
        self.press(panel, panel.set_ppms_field, (5000, "WarmingSwitch"))
        self.assertEqual(self.feed(panel, 5000, "StablePersistent", 15, taken=self.sent - 0.3), GOING)
        self.assertEqual(self.feed(panel, 5000, "CoolingSwitch", 20), GOING)
        self.assertEqual(self.feed(panel, 5000, "StablePersistent", 40), CONFIRMED)
        # A reading begun in the same clock tick as the command's end is not
        # known to follow it (Windows clocks tick every 15.6 ms).
        panel = self.make_panel()
        self.press(panel, panel.set_ppms_field, (0, "WarmingSwitch"))
        self.feed(panel, 1000, "Charging", 5)
        self.assertEqual(self.feed(panel, 0, "StablePersistent", 6, taken=self.sent), GOING)
        # Readings without a time (other commands' readbacks) say nothing either.
        panel = self.make_panel()
        self.press(panel, panel.set_ppms_field, (0, "WarmingSwitch"))
        self.clock.now = self.sent + 100
        panel._apply_ppms_environment_readback(reading(5000, "StablePersistent"))
        self.assertEqual(panel.ppms_connection_var.get(), GOING)

    def test_already_persistent_at_the_setpoint_is_confirmed_after_a_few_seconds(self):
        panel = self.make_panel()
        self.press(panel, panel.set_ppms_field, (5000, "StablePersistent"))
        self.assertEqual(self.feed(panel, 5000, "StablePersistent", 1), GOING)
        self.assertEqual(self.feed(panel, 5000, "StablePersistent", PPMS_PERSISTENT_CONFIRM_S - 0.5), GOING)
        self.assertEqual(self.feed(panel, 5000, "StablePersistent", PPMS_PERSISTENT_CONFIRM_S), CONFIRMED)
        # Timed by when the reading was begun, not when it arrived: one begun
        # 1 s after the command and delayed by a slow lock-in proves nothing.
        panel = self.make_panel()
        self.press(panel, panel.set_ppms_field, (5000, "StablePersistent"))
        self.assertEqual(self.feed(panel, 5000, "StablePersistent", 30, taken=self.sent + 1), GOING)
        # The command's own readback never ends the follow-up, however late it
        # is handled, so its "Going to…" text cannot overwrite a confirmation.
        panel = self.make_panel()
        panel.state.ppms_environment_controller.set_field.return_value = reading(5000, "StablePersistent")
        panel.state.ppms_environment_controller.set_field.side_effect = lambda *args: (
            setattr(self.clock, "now", self.clock.now + 30) or reading(5000, "StablePersistent"))
        panel.set_ppms_field()
        self.assertEqual(panel.ppms_connection_var.get(), GOING)
        self.assertIsNotNone(panel.state.persistent_watch)

    def test_persistent_away_from_the_setpoint_is_reported_not_confirmed(self):
        panel = self.make_panel()
        self.press(panel, panel.set_ppms_field, (0, "StablePersistent"))
        # Not acted on yet: Persistent at the old field is only waited on.
        self.assertEqual(self.feed(panel, 0, "StablePersistent", 30), GOING)
        self.feed(panel, 1000, "Charging", 40)
        text = self.feed(panel, 4997, "StablePersistent", 90)
        self.assertEqual(text, "Persistent at +4997 Oe, not +5000 Oe; check MultiVu, not resent")
        self.assertIsNone(panel.state.persistent_watch)
        panel.state.ppms_environment_controller.set_field.assert_called_once()  # Nothing resent.

    def test_gives_up_after_the_ramp_time_plus_the_margin(self):
        panel = self.make_panel()
        self.press(panel, panel.set_ppms_field, (0, "StablePersistent"))
        limit = 5000 / 100 + PPMS_PERSISTENT_MARGIN_S
        self.assertEqual(self.feed(panel, 5000, "StableDriven", limit - 1), GOING)
        self.assertEqual(self.feed(panel, 5000, "StableDriven", limit),
                         "StableDriven at +5000 Oe, not Persistent at +5000 Oe in time; check MultiVu, not resent")
        self.assertIsNone(panel.state.persistent_watch)
        panel.state.ppms_environment_controller.set_field.assert_called_once()
        # The PPMS never acted on the setpoint.
        panel = self.make_panel()
        self.press(panel, panel.set_ppms_field, (0, "StablePersistent"))
        self.assertEqual(self.feed(panel, 0.1, "StablePersistent", limit),
                         "Still Persistent at +0.1 Oe, +5000 Oe not reached; check MultiVu, not resent")

    def test_readings_during_a_scan_or_macro_keep_following(self):
        # A Temperature scan, or a temperature wait before a field block,
        # leaves the field alone: the Set H result is still reported.
        for mode in ("Temperature", "Angle", "Field+Temperature"):
            with self.subTest(mode=mode):
                panel = self.make_panel()
                self.press(panel, panel.set_ppms_field, (0, "StablePersistent"))
                panel.ppms_field_scan_running = True
                panel.ppms_active_scan_mode = mode
                self.feed(panel, 2000, "Charging", 20)
                self.assertEqual(self.feed(panel, 5000, "StablePersistent", 90), CONFIRMED)
        panel = self.make_panel()
        self.press(panel, panel.set_ppms_field, (0, "StablePersistent"))
        panel.ppms_macro_running = True
        self.feed(panel, 2000, "Charging", 20)
        self.assertEqual(self.feed(panel, 5000, "StablePersistent", 90), CONFIRMED)

    def test_the_hand_off_comes_with_the_field_command(self):
        # Not when a scan or Macro starts: one stopped at its motor check, or
        # a Macro without FIELD lines, never commands the field.
        source = inspect.getsource(PPMSScanRunner.nested_scan_worker)
        # The Field scans' block field: after the motor check.  Angle+Field
        # (user, 2026-10-18) has its own hand-off with each outer field's
        # command, before that field's angle sweep, so each command's own
        # hand-off is the last one before it.
        command = source.index("remote.set_field(field_target, rate, approach, 1)")
        hand_off = source.rindex('on_persistent_follow_up_ended("The field scan")', 0, command)
        self.assertIn("field kept, not zeroed", source)
        self.assertLess(source.index("PPMSMotorScanError("), hand_off)
        outer_command = source.index("remote.set_field(field, rate, approach, 1)")
        outer_hand_off = source.rindex('on_persistent_follow_up_ended("The field scan")', 0, outer_command)
        self.assertLess(source.index('"Scan stopped; the next field was not set"'), outer_hand_off,
                        "a stopped Angle+Field scan ends no follow-up")
        for method, call in ((PPMSScanRunner.run, 'on_persistent_follow_up_ended("Zero + 300 K")'),
                             (PPMSScanRunner._zero_field_after_interrupted_scan, 'on_persistent_follow_up_ended("The scan clean-up")')):
            with self.subTest(name=method.__name__):
                self.assertIn(call, inspect.getsource(method))
        for name in ("start_ppms_field_scan", "open_ppms_macro"):
            with self.subTest(name=name):
                self.assertNotIn("_end_ppms_persistent_follow_up", inspect.getsource(getattr(PPMSPanelView, name)))
        panel = self.make_panel()
        self.press(panel, panel.set_ppms_field, (0, "StablePersistent"))
        panel._end_ppms_persistent_follow_up("The Macro")
        self.assertEqual(panel.ppms_connection_var.get(), MACRO_TOOK_OVER)
        self.assertIsNone(panel.state.persistent_watch)
        panel.ppms_connection_var.set("Temperature command")
        panel._end_ppms_persistent_follow_up("The field scan")
        self.assertEqual(panel.ppms_connection_var.get(), "Temperature command", "nothing to end")

    def test_only_a_macro_field_line_ends_the_follow_up(self):
        from transport.ppms.engine.macro import MacroRunner

        for op, args, ended in (("TEMP", (10., 1., 0), False), ("FIELD", (0., 100., 0, 1), True)):
            with self.subTest(op=op):
                panel = self.make_panel()
                self.press(panel, panel.set_ppms_field, (0, "StablePersistent"))
                panel.ppms_macro_status = Var("")
                panel.ppms_macro_editor = Mock()
                panel.ppms_macro_edit_buttons = []
                panel.ppms_macro_window = None
                panel.ppms_temperature_target_var = Var("300")
                # A TEMP line with a rate also fills the rate box (audit, 2026-10-13).
                panel.ppms_temperature_rate_var = Var("10")
                panel.state.ppms_executor = Mock()
                runner = MacroRunner(
                    environment_controller=panel.state.ppms_environment_controller,
                    executor=panel.state.ppms_executor,
                    macro_stop_event=panel.state.macro_stop_event,
                    is_closed=lambda: False,
                    field_ready_fn=ppms_field_is_ready,
                    stop_scan_fn=lambda: None,
                    post_ui=lambda cb: cb(),
                )
                runner.start(
                    [(1, op, args)],
                    sink=panel,
                    start_scan=lambda: False,
                    is_scan_running=lambda: False,
                    schedule_poll=lambda _ms, _cb: None,
                )
                self.assertEqual(panel.state.persistent_watch is None, ended)
                self.assertEqual(panel.ppms_connection_var.get(), MACRO_TOOK_OVER if ended else GOING)

    def test_the_scan_clean_up_zeroing_ends_the_follow_up(self):
        # Also reached by "I off" during a Temperature, Angle or Current scan.
        panel = self.make_panel()
        self.press(panel, panel.set_ppms_field, (0, "StablePersistent"))
        panel.thread_log = lambda text: None
        panel.runner._zero_field_after_interrupted_scan(100., 1, sink=panel)
        panel.state.ppms_environment_controller.set_field.assert_called_with(0., 100., 1, 0)
        self.assertEqual(panel.ppms_connection_var.get(),
                         "The scan clean-up now sets the field; Persistent no longer followed")
        self.assertIsNone(panel.state.persistent_watch)

    def test_zero_and_persist_after_a_scan_ends_the_follow_up(self):
        from transport.ppms.engine.runner import ScanRequest

        panel = self.make_panel()
        self.press(panel, panel.set_ppms_field, (0, "StablePersistent"))
        panel.ppms_field_scan_status_var = Var("")
        panel.ppms_field_scan_eta_var = Var("")
        panel.macro_runner = Mock()
        panel.ppms_field_scan_stop_button = Mock()
        panel.ppms_field_scan_save_button = Mock()
        panel.ppms_control_widgets = []
        panel.ppms_control_safety_var = Var(True)
        panel.ppms_zero_persist_button = Mock()
        panel.state.zero_persist_pending = True
        panel.runner.nested_scan_worker = Mock()
        panel.state.ppms_environment_controller.connected = True
        panel.state.ppms_environment_controller.read_environment.side_effect = [
            reading(0, "StableDriven"),
            reading(0, "StablePersistent"),
            reading(0, "StablePersistent"),
            reading(0, "StablePersistent"),
        ]
        panel.on_scan_finished = Mock(wraps=panel.on_scan_finished)
        panel.runner._zero_outputs_after_scan = lambda sink=None: {"6221": "zeroed"}
        panel.runner.run(
            ScanRequest(
                mode="Field",
                sequence=(),
                rate_oe_s=100.0,
                stable_s=0.0,
                approach_code=0,
                transport_settings={"harmonic_passes": ({"active_lockins": ()},)},
                total_points=0,
                sr830_tc_code=10,
            ),
            sink=panel,
        )
        finished = panel.on_scan_finished.call_args.kwargs
        self.assertEqual((finished["outcome"], finished["error"]), ("completed", None))
        self.assertEqual(panel.ppms_connection_var.get(),
                         "Zero + 300 K now sets the field; Persistent no longer followed")
        self.assertIsNone(panel.state.persistent_watch)

    def test_multipyvu_sends_persistent_without_the_follow_up(self):
        panel = self.make_panel()
        panel.state.ppms_environment_controller.backend = PPMS_MULTIPYVU_BACKEND
        self.press(panel, panel.set_ppms_field, (0, "Stable"))
        panel.state.ppms_environment_controller.set_field.assert_called_once_with(5000., 100., 1, 0)
        self.assertEqual(panel.ppms_connection_var.get(),
                         "Sent +5000 Oe, ending Persistent; see the field status")
        self.assertIsNone(panel.state.persistent_watch)

    def test_a_failed_command_starts_no_follow_up(self):
        panel = self.make_panel()
        panel.state.ppms_environment_controller.set_field.side_effect = RuntimeError("refused (test)")
        with patch.object(panel_mod, "messagebox") as box:
            panel.set_ppms_field()
        box.showerror.assert_called_once()
        self.assertTrue(panel.ppms_connection_var.get().startswith("Command failed"))
        self.assertIsNone(panel.__dict__.get("ppms_persistent_watch"))

    def test_a_new_setpoint_replaces_the_follow_up(self):
        panel = self.make_panel()
        self.press(panel, panel.set_ppms_field, (0, "StablePersistent"))
        panel.ppms_field_mode_var.set("Driven")
        panel.ppms_field_target_var.set("3000")
        self.press(panel, panel.set_ppms_field, (100, "Charging"))
        panel.state.ppms_environment_controller.set_field.assert_called_with(3000., 100., 1, 1)
        self.assertIsNone(panel.state.persistent_watch)
        self.assertEqual(panel.ppms_connection_var.get(), "Command completed; live readback in progress")
        self.assertEqual(self.feed(panel, 5000, "StablePersistent", 90),
                         "Command completed; live readback in progress")

    def test_disconnect_ends_the_follow_up(self):
        panel = self.make_panel()
        self.press(panel, panel.set_ppms_field, (0, "StablePersistent"))
        panel.ppms_control_safety_var = Var(True)
        panel.ppms_zero_persist_button = Mock()
        panel.state.ppms_environment_controller.disconnect = Mock()
        panel.disconnect_ppms_environment()
        self.assertIsNone(panel.state.persistent_watch)

    def test_live_readings_carry_the_time_they_were_taken(self):
        panel = self.make_panel()
        panel.state.ppms_environment_controller = types.SimpleNamespace(
            backend="fake", read_environment=lambda: reading(0, "StablePersistent"))
        panel.state.ppms_instrument_controllers = {}
        panel._read_ppms_current_display = lambda: "OFF / 0 mA"
        panel._read_ppms_cryogen_display = lambda: {}
        panel._ppms_sr830_keys = lambda: ()
        self.clock.now = 1234.5
        self.assertEqual(panel._read_ppms_live()["read_at"], 1234.5)

    def test_field_scans_and_their_clean_up_still_send_driven(self):
        for method in (PPMSScanRunner.nested_scan_worker, PPMSScanRunner.field_scan_worker,
                       PPMSScanRunner._zero_field_after_interrupted_scan):
            source = inspect.getsource(method)
            self.assertNotIn("ppms_field_mode_var", source, method.__name__)
            self.assertNotIn("_send_ppms_field_setpoint", source, method.__name__)



class FakeEvent:
    """A stop event that never fires; each wait moves the fake clock on."""
    def __init__(self, clock): self.clock = clock
    def is_set(self): return False
    def set(self): pass
    def wait(self, seconds):
        self.clock.now += seconds
        return False


class FakePPMS:
    """Persistent at ``field``.  After the first Driven command it still
    reports StablePersistent for ``latency`` s, then WarmingSwitch for
    ``warm`` s, then StableDriven.  A Persistent command then reports
    CoolingSwitch for ``cool`` s, then StablePersistent."""
    backend = "fake"
    connected = True

    def __init__(self, clock, field, latency, warm, cool=10.0):
        self.clock, self.field, self.latency, self.warm, self.cool = clock, field, latency, warm, cool
        self.driven_at, self.persistent_at, self.calls = None, None, []

    def set_field(self, target, rate, approach, mode):
        self.calls.append((target, mode))
        if self.driven_at is None and mode == 1:
            self.driven_at = self.clock.now
        if self.driven_at is not None and mode == 0:
            self.persistent_at = self.clock.now
        return self.read_environment()

    def read_environment(self):
        status = "StablePersistent"
        if self.persistent_at is not None:
            status = "StablePersistent" if self.clock.now - self.persistent_at >= self.cool else "CoolingSwitch"
        elif self.driven_at is not None:
            elapsed = self.clock.now - self.driven_at
            if elapsed >= self.latency + self.warm:
                status = "StableDriven"
            elif elapsed >= self.latency:
                status = "WarmingSwitch"
        return reading(self.field, status)


class FieldScanFromPersistentTests(unittest.TestCase):
    """Set H or Zero H leaves the magnet Persistent; a field scan starting at
    that field must not take the old Persistent status as settled."""

    def run_scan(self, field, latency, warm):
        clock = Clock()
        patcher = patch.object(runner_mod.time, "monotonic", clock)
        patcher.start()
        self.addCleanup(patcher.stop)
        remote = FakePPMS(clock, field, latency, warm)
        panel = PPMSPanelView.__new__(PPMSPanelView)
        panel.state = PPMSAppState()
        panel.state.ppms_environment_controller = remote
        panel.state.last_readback = remote.read_environment()
        panel.state.scan_stop_event = FakeEvent(clock)
        panel.state.scan_preserve_on_stop = False
        # The Tk queue and the field commands, in the order they happen.
        self.events = events = []
        remote.set_field = lambda *args, send=remote.set_field: (events.append(("field", args)), send(*args))[1]
        panel.shell = types.SimpleNamespace(closing=False, post_ui=lambda callback: events.append(("ui", callback)), thread_log=lambda *args: None)
        panel.post_ui = panel.shell.post_ui
        panel.runner = PPMSScanRunner(panel.state, post_ui=panel.post_ui, read_live_fn=remote.read_environment)
        panel.runner.configure_transport_scan = lambda settings, sink=None: None
        panel.runner._stop_transport_source = Mock()
        panel.runner._rec_append_row = lambda row: None

        def acquire(*args, **kwargs):
            clock.now += 1.
            return {}, 1
        panel.runner._acquire_first_point = acquire
        panel.runner.average_transport_sample = lambda *args, **kwargs: (setattr(clock, "now", clock.now + 1.), {})[1]
        settings = dict(scan_mode="Field", acquisition_s=1.0, frequency_hz=317.3, active_lockins=(),
                        current_rms_ma=1.0, compliance_v=50.0, nested={"temperature": (None,)})
        panel.runner.nested_scan_worker(((1, 1, 1, field),), 100.0, 0.5, 1, settings, sink=panel)
        return panel, remote

    def test_the_scan_waits_for_driven_instead_of_aborting_and_zeroing(self):
        # The last case: the supply re-matching 15 kOe takes longer than a
        # scan point's 180 s allowance, which only the block's first wait has.
        for latency, warm in ((0.3, 2.0), (1.8, 2.0), (5.0, 2.0), (5.0, 400.0)):
            with self.subTest(latency=latency, warm=warm):
                panel, remote = self.run_scan(-15000., latency, warm)
                self.assertEqual(len(panel.state.scan_rows), 1)
                # A field sweep is measured Driven (user, 2026-12-08); no zeroing.
                self.assertEqual(remote.calls, [(-15000., 1), (-15000., 1)], "no zeroing, no Persistent during the scan")
                self.assertNotIn("Persistent", panel.state.scan_rows[0]["field_status"])
                # What the Tk thread runs before the first field command ends
                # a Set H follow-up still running.
                first = next(i for i, (kind, _) in enumerate(self.events) if kind == "field")
                panel.ppms_connection_var = Var(GOING)
                panel.state.persistent_watch = {"target": 5000., "sent": 0., "left_persistent": True, "deadline": 1e9}
                for kind, callback in self.events[:first]:
                    callback()
                self.assertIsNone(panel.state.persistent_watch)
                self.assertEqual(panel.ppms_connection_var.get(), SCAN_TOOK_OVER)

    def test_driven_readiness_rejects_only_persistent_statuses(self):
        ready = ppms_field_is_ready
        for status, driven, expected in (("StablePersistent", False, True), ("StablePersistent", True, False),
                                         ("Persistent", True, False), ("StableDriven", True, True),
                                         ("Holding (driven)", True, True), ("WarmingSwitch", True, False)):
            with self.subTest(status=status, driven=driven):
                self.assertEqual(ready(reading(100, status), 100, driven=driven), expected)
        self.assertFalse(ready(reading(103, "StableDriven"), 100, driven=True), "outside 2 Oe")



class StopEvent(FakeEvent):
    """A stop event the test can set; ``on_wait`` sees each wait first."""
    def __init__(self, clock, on_wait=None):
        super().__init__(clock)
        self.flag, self.on_wait = False, on_wait

    def is_set(self): return self.flag
    def set(self): self.flag = True

    def wait(self, seconds):
        if self.on_wait is not None:
            self.on_wait(seconds)
        if not self.flag:
            self.clock.now += seconds
        return self.flag


class SteppingPPMS:
    """A magnet that follows each command: Driven reads Charging for ``ramp`` s, then StableDriven; Persistent
    reads CoolingSwitch for ``cool`` s, then StablePersistent.  Every command and point reading goes in ``log``."""
    backend = "fake"
    connected = True

    def __init__(self, clock, log, ramp=5.0, cool=10.0):
        self.clock, self.log, self.ramp, self.cool = clock, log, ramp, cool
        self.field, self.mode, self.sent_at, self.calls = 0.0, 0, -1e9, []

    def set_field(self, target, rate, approach, mode):
        self.calls.append((float(target), int(mode)))
        self.log.append(("set", float(target), int(mode), self.clock.now))
        self.__dict__.setdefault("approaches", []).append((int(mode), int(approach)))
        self.field, self.mode, self.sent_at = float(target), int(mode), self.clock.now
        return self.read_environment()

    def read_environment(self):
        waited = self.clock.now - self.sent_at
        if self.mode == 1:
            status = "StableDriven" if waited >= self.ramp else "Charging"
        else:
            status = "StablePersistent" if waited >= self.cool else "CoolingSwitch"
        return reading(self.field, status)


class EveryFieldPointPersistentTests(unittest.TestCase):
    """User, 2026-12-07: "when use the PPMS magnet, after it reach the setting field, pls change from driven to
    persistent", at every field point of every scan: each point is reached Driven, set Persistent at the same field,
    and measured only once the PPMS reports Persistent there."""

    def run_scan(self, fields, cool=10.0, on_wait=None):
        clock = Clock()
        patcher = patch.object(runner_mod.time, "monotonic", clock)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.log = log = []
        remote = SteppingPPMS(clock, log, cool=cool)
        panel = PPMSPanelView.__new__(PPMSPanelView)
        panel.state = PPMSAppState()
        panel.state.ppms_environment_controller = remote
        panel.state.scan_stop_event = StopEvent(clock, on_wait and (lambda seconds: on_wait(panel, remote, seconds)))
        panel.state.scan_preserve_on_stop = False
        panel.shell = types.SimpleNamespace(closing=False, post_ui=lambda callback: None, thread_log=lambda *args: None)
        panel.post_ui = panel.shell.post_ui
        panel.runner = PPMSScanRunner(panel.state, post_ui=panel.post_ui, read_live_fn=remote.read_environment)
        panel.runner.configure_transport_scan = lambda settings, sink=None: None
        panel.runner._stop_transport_source = Mock()
        panel.runner._rec_append_row = lambda row: None

        def measure():
            log.append(("measure", remote.field, remote.read_environment()["field_status"], clock.now))
            clock.now += 1.
            return {}
        panel.runner._acquire_first_point = lambda *args, **kwargs: (measure(), 1)
        panel.runner.average_transport_sample = lambda *args, **kwargs: measure()
        settings = dict(scan_mode="Field", acquisition_s=1.0, frequency_hz=317.3, active_lockins=(),
                        current_rms_ma=1.0, compliance_v=50.0)
        sequence = tuple((1, index, len(fields), field) for index, field in enumerate(fields, 1))
        panel.state.scan_total = len(fields)
        self.error = None
        try:
            panel.runner.field_scan_worker(sequence, 100.0, 0.5, 1, settings, sink=None)
        except Exception as error:
            self.error = error
        return panel, remote

    def test_a_field_sweep_measures_each_point_driven_and_sends_no_persistent_during_the_scan(self):
        # User, 2026-12-08: "the field no need to change to persistent during the scan. after the scan finished change
        # it into persistent is okay." (all field sweeps): Field / Field+Temperature points are measured Driven; the
        # scan's end (run_field_scan's release, not this worker) sets the last field Persistent.
        panel, remote = self.run_scan((100., -200., 300.))
        self.assertIsNone(self.error)
        self.assertEqual(remote.calls, [(100., 1), (-200., 1), (300., 1)])
        for field in (100., -200., 300.):
            driven = next(entry for entry in self.log if entry[:3] == ("set", field, 1))
            measured = next(entry for entry in self.log if entry[0] == "measure" and entry[1] == field)
            self.assertEqual(measured[2], "StableDriven", "measured Driven, once the field is reached")
            self.assertGreaterEqual(measured[3] - driven[3], 5., "measured only once the field is reached")
        self.assertEqual([row["field_status"] for row in panel.state.scan_rows], ["StableDriven"] * 3)
        self.assertFalse(panel.state.scan_field_zero_accepted, "a completed scan is not zeroed here")
        panel.runner._stop_transport_source.assert_not_called()

    def test_stop_during_a_field_sweep_ends_the_scan_and_zeroes_the_field(self):
        def on_wait(panel, remote, _seconds):
            if remote.calls[-1] == (-200., 1):
                panel.state.scan_stop_event.set()
        panel, remote = self.run_scan((100., -200., 300.), on_wait=on_wait)
        self.assertIsNone(self.error)
        self.assertEqual(remote.calls, [(100., 1), (-200., 1), (0., 0)], "the field goes to 0 Oe, Persistent, as after any stopped field scan")
        self.assertEqual([entry[1] for entry in self.log if entry[0] == "measure"], [100.])
        self.assertTrue(panel.state.scan_field_zero_accepted)
        panel.runner._stop_transport_source.assert_called_once()

    def test_closing_during_a_field_sweep_does_not_zero_the_field(self):
        # User, 2026-12-08: "also when closed the exe, only persistent current field and not set it to zero."
        def on_wait(panel, remote, _seconds):
            if remote.calls[-1] == (-200., 1):
                panel.state.closed = True
                panel.state.scan_stop_event.set()
        panel, remote = self.run_scan((100., -200., 300.), on_wait=on_wait)
        self.assertIsNone(self.error)
        self.assertEqual(remote.calls, [(100., 1), (-200., 1)], "no 0 Oe; the close's release sets the field Persistent")
        self.assertFalse(panel.state.scan_field_zero_accepted)

    # _persist_field_point is still what Angle+Field's outer fields use (test_ppms_angle_field.py): its own rules here.
    def test_the_persistent_command_is_linear_whatever_the_scans_approach(self):
        # Independent review, 2026-12-07: a new No-overshoot or Oscillate command to the field already held could
        # move the field around the point.  The scan here uses No overshoot (1); the Persistent command is Linear.
        panel, remote = self.run_scan((100.,))
        self.assertIsNone(self.error)
        self.assertTrue(panel.runner._persist_field_point(100., 100., 1, None))
        self.assertEqual(remote.approaches, [(1, 1), (0, 0)])

    def test_persistent_never_confirmed_is_a_field_failure(self):
        panel, remote = self.run_scan((100.,), cool=float("inf"))
        self.assertIsNone(self.error)
        with self.assertRaises(runner_mod.PPMSFieldScanError) as caught:
            panel.runner._persist_field_point(100., 100., 1, None)
        self.assertIn("+100 Oe not confirmed Persistent", str(caught.exception))
        self.assertIn("Timed out confirming Persistent", str(caught.exception))
        self.assertEqual(remote.calls, [(100., 1), (100., 0)])


if __name__ == "__main__":
    unittest.main()
