"""The stage and the field at the same time, and the known G per A (user, 2026-12-23: "Enable parallel execution wherever
possible to improve measurement efficiency, such as adjusting the rotation angle and ramping the magnetic field
simultaneously.").  The page, worker and stage controller are test_rte_angle_end_to_end's; no window opens."""
import bisect
import inspect
import math
import threading
import time
import types
import unittest
from unittest.mock import Mock, patch

import test_rte_angle_end_to_end as ete
from test_ppms_motor_debug import app

WAIT_S = 20.0
setUpModule, tearDownModule = ete.setUpModule, ete.tearDownModule


class Together(ete.RunLogBase):
    make_outer, make_field_list = ete.OuterScanTests.make_outer, ete.OuterScanTests.make_field_list

    def test_the_field_is_set_while_the_stage_turns(self):
        """The first angle's move ends only after the field has been changed: one after the other this would never end."""
        h = self.make_field_list("100", span=("300", "310", "10"))
        changed, seen = threading.Event(), []
        real = h.kepco.set_scan_current

        def set_current(value):
            real(value)
            changed.set()
        h.kepco.set_scan_current = set_current
        h.move_hooks[300.0] = lambda: seen.append(changed.wait(WAIT_S))
        self.start(h)
        h.showerror.assert_not_called()
        self.assertEqual(seen, [True])
        self.on_their_threads(h)
        beside = {entry[-1] for entry in h.log if entry[:2] == ("kepco", "set_scan_current")}
        self.assertEqual(len(beside), 1)
        self.assertNotIn(h.worker, beside, "beside the stage's move, which is on the worker")
        self.assertEqual(len(self.rows(h)), 2)
        self.assertEqual([thread.name for thread in threading.enumerate() if thread.name == "rte-field"], [])

    def test_nothing_is_read_before_both_have_arrived(self):
        for slow in ("stage", "field"):
            with self.subTest(slow=slow):
                h = self.make_field_list("100", span=("300", "310", "10"))
                arrived = threading.Event()
                if slow == "stage":         # the field's last correction long before the stage's end
                    real_set = app.run_magnet_field_set

                    def set_field(*args, **kwargs):
                        try:
                            return real_set(*args, **kwargs)
                        finally:
                            arrived.set()
                    h.move_hooks[300.0] = lambda: (arrived.wait(WAIT_S), time.sleep(0.05))
                    guard = patch.object(app, "run_magnet_field_set", set_field)
                else:                       # the stage there long before the field
                    real_read = h.gauss.read_field

                    def read_field():
                        deadline = time.monotonic() + WAIT_S
                        while not [e for e in h.log if e[:2] == ("stage", "at")] and time.monotonic() < deadline:
                            time.sleep(0.001)
                        return real_read()
                    h.gauss.read_field = read_field
                    guard = patch.object(app, "MAGNET_FIELD_SET_SETTLE_S", 0.0)
                with guard:
                    self.start(h)
                h.showerror.assert_not_called()
                first = next(i for i, e in enumerate(h.log) if e[0] == "lockins")
                last_step = max(i for i, e in enumerate(h.log) if e[:2] == ("kepco", "set_scan_current"))
                at = next(i for i, e in enumerate(h.log) if e[:2] == ("stage", "at"))
                self.assertLess(max(last_step, at), first)
                self.assertAlmostEqual(float(self.rows(h)[0]["measured_field_g"]), 100.0, delta=2.0)
                self.assertEqual(float(self.rows(h)[0]["stage_angle_deg"]), 300.0)

    def test_a_field_failure_stops_the_stage(self):
        h = self.make_field_list("100", gauss_class=ete.StuckGauss, span=("300", "310", "10"))
        # The stage is on its way while the field fails, then goes on for as long as it is let.
        real_sleep = h.stage._sleep
        h.stage._sleep = lambda seconds: (time.sleep(0.01), real_sleep(seconds))      # 300° take 6 s here, the failure far less
        self.start(h)
        status = h.panel.ppms_field_scan_status_var.get()
        self.assertTrue(status.startswith("Failed:"), status)
        self.assertIn("gaussmeter", status + str(h.showerror.call_args))
        self.assertRegex(h.panel.rte_stage_where, r"stage stopped at \+[\d.]+°")
        self.assertFalse([e for e in h.log if e[:2] == ("stage", "at")], "stopped on its way")
        self.assertFalse(h.stage.motion_may_run)
        self.assertEqual(self.rows(h), [])
        self.assertIn(("kepco", "force_off"), [e[:2] for e in h.log])
        self.assertEqual(self.events(h)[-1]["outputs"], {"6221": "zeroed", "kepco": "zeroed"})

    def test_a_stage_failure_stops_the_field_before_the_supply_is_zeroed(self):
        h = self.make_field_list("100", span=("300", "310", "10"))
        reading = threading.Event()
        inside = []
        real_read = h.gauss.read_field

        def read_field():
            inside.append("in")
            reading.set()
            time.sleep(0.02)
            inside.append("out")
            return real_read()
        h.gauss.read_field = read_field
        real_off = h.kepco.force_output_off
        h.kepco.force_output_off = lambda: (inside.append("off"), real_off())[1]

        def fail():
            reading.wait(WAIT_S)
            raise app.NewmarkMotionError("the stage lost steps", True, 0)
        h.move_hooks[300.0] = fail
        self.start(h)
        status = h.panel.ppms_field_scan_status_var.get()
        self.assertTrue(status.startswith("Failed:"), status)
        self.assertIn("the stage lost steps", status + str(h.showerror.call_args))
        self.assertIn("stage_failure", [e["event"] for e in self.events(h)])
        self.assertIn("off", inside)
        self.assertNotIn("in", inside[inside.index("off"):], "no field setting goes on after the zeroing")
        self.assertEqual(inside[inside.index("off") - 1], "out")
        self.assertEqual(self.rows(h), [])
        self.assertEqual(self.events(h)[-1]["outputs"], {"6221": "zeroed", "kepco": "zeroed"})

    def test_both_failures_are_told(self):
        h = self.make_field_list("100", gauss_class=ete.StuckGauss, span=("300", "310", "10"))
        ended = threading.Event()
        real = app.run_magnet_field_set

        def set_field(*args, **kwargs):
            try:
                return real(*args, **kwargs)
            finally:
                ended.set()

        def fail():
            ended.wait(WAIT_S)
            raise app.NewmarkMotionError("the stage lost steps", True, 0)
        h.move_hooks[300.0] = fail
        with patch.object(app, "run_magnet_field_set", set_field):
            self.start(h)
        self.assertIn("the stage lost steps", h.panel.ppms_field_scan_status_var.get() + str(h.showerror.call_args))
        self.assertTrue(any("the field, beside it" in line and "gaussmeter" in line for line in h.logged))

    def test_a_field_failure_with_a_stage_that_does_not_confirm_its_stop_says_both(self):
        """Review, 2026-12-23: it said "Stop was pressed", and the gaussmeter was in the log only."""
        h = self.make_field_list("100", gauss_class=ete.StuckGauss, span=("300", "310", "10"))
        ended = threading.Event()
        real = app.run_magnet_field_set

        def set_field(*args, **kwargs):
            try:
                return real(*args, **kwargs)
            finally:
                ended.set()

        def fail():
            ended.wait(WAIT_S)
            raise app.NewmarkStopRequested(False, 0)
        h.move_hooks[300.0] = fail
        with patch.object(app, "run_magnet_field_set", set_field):
            self.start(h)
        said = self.events(h)[-1]["error"]
        for text in ("gaussmeter", "CHECK THE STAGE"):
            self.assertIn(text, said)
        self.assertNotIn("Stop was pressed", said)

    def test_stop_stage_while_the_held_field_settles_ends_an_angle_scan(self):
        h = self.make_field_list("0.5", mode="Angle+Current", span=("300", "310", "10"))
        settle = h.panel._rte_settle_field
        h.panel._rte_settle_field = lambda *args: (h.panel.rte_stage_stop_event.set(), settle(*args))[1]
        self.start(h)
        self.assertTrue(h.panel.ppms_field_scan_status_var.get().startswith("Stopped"), h.panel.ppms_field_scan_status_var.get())
        self.assertEqual(self.rows(h), [])

    def test_stop_stops_both(self):
        for button in ("stop_ppms_field_scan", "_rte_stage_stop"):
            with self.subTest(button=button):
                h = self.make_field_list("100", span=("300", "310", "10"))
                stops = []
                real = app.run_magnet_field_set

                def set_field(supply, *args, **kwargs):
                    try:
                        return real(supply, *args, **kwargs)
                    except BaseException as error:
                        stops.append((type(error).__name__, supply.stop_event.is_set()))
                        raise
                h.gauss.field_g = lambda: 0.0 if h.kepco.cached_current_a < 0.1 else (h.clock.t, 50.0 * h.kepco.cached_current_a)[1]
                h.move_hooks[300.0] = lambda: getattr(h.panel, button)()
                with patch.object(app, "run_magnet_field_set", set_field), patch.object(app, "MAGNET_FIELD_SET_READ_INTERVAL_S", 0.05):
                    self.start(h)
                h.showerror.assert_not_called()
                self.assertTrue(h.panel.ppms_field_scan_status_var.get().startswith("Stopped"), h.panel.ppms_field_scan_status_var.get())
                self.assertEqual(stops, [("MagnetFieldStopped", True)])
                self.assertEqual(self.rows(h), [])
                self.assertFalse(h.stage.motion_may_run)
                self.assertIn(("kepco", "force_off"), [e[:2] for e in h.log])

    def test_a_switch_state_turns_the_stage_with_the_field_standing(self):
        """Its magnetic history: a field on its way while the sample turns would write another state."""
        source = inspect.getsource(app.RTEPanel._rte_state_write)
        self.assertNotIn("_rte_stage_and_field", source)
        self.assertEqual(inspect.getsource(app.RTEPanel).count("self._rte_stage_and_field("), 3)


class Settling(unittest.TestCase):
    def panel(self, read_s):
        panel, clock, calls = types.SimpleNamespace(), [0.0], []

        def wait(seconds):
            calls.append(("wait", round(seconds, 3)))
            clock[0] += seconds

        def read():
            calls.append(("read", round(clock[0], 3)))
            clock[0] += read_s
            return 123.0
        panel._rte_wait, panel._rte_read_field = wait, read
        return panel, clock, calls

    def test_the_field_is_read_in_the_last_moments_of_the_settling(self):
        panel, clock, calls = self.panel(0.15)
        with patch.object(app.time, "monotonic", lambda: clock[0]):
            for expected in (1.15, 1.0, 1.0):       # the first one measures how long a reading takes
                start = clock[0]
                self.assertEqual(app.RTEPanel._rte_settle_and_read_field(panel, 1.0), 123.0)
                self.assertAlmostEqual(clock[0] - start, expected, places=6)
        self.assertEqual(calls[2:4], [("wait", 0.85), ("read", 2.0)])

    def test_the_lock_ins_never_settle_for_less(self):
        for first, later, settle in ((0.3, 0.05, 1.0), (0.9, 0.1, 1.0), (0.15, 0.15, 0.0), (0.15, 0.4, 0.2)):
            with self.subTest(first=first, later=later, settle=settle):
                panel, clock, _calls = self.panel(later)
                panel.rte_field_read_s = first
                with patch.object(app.time, "monotonic", lambda: clock[0]):
                    app.RTEPanel._rte_settle_and_read_field(panel, settle)
                self.assertGreaterEqual(clock[0], settle - 1e-9)


class AnyEvent(unittest.TestCase):
    def test_any_of_them(self):
        events = [threading.Event() for _ in range(3)]
        both = app.RteAnyEvent(*events)
        self.assertFalse(both.is_set())
        self.assertFalse(both.wait(0.0))
        began = time.monotonic()
        self.assertFalse(both.wait(0.12))
        self.assertGreaterEqual(time.monotonic() - began, 0.12)
        for event in events:
            threading.Timer(0.02, event.set).start()
            began = time.monotonic()
            self.assertTrue(both.wait(WAIT_S))
            self.assertLess(time.monotonic() - began, 5.0)
            event.clear()


class Magnet:
    """The 2026-12-23 run's fields and currents (SHHV_20261223_151933's log), a little noise, 1 A/s."""
    AMPS = (0, 4.13, 6.24, 8.35, 10.83, 13.83, 16.8, 20.66, 25.06, 31.95, 40)
    GAUSS = (0, 1000, 1500, 2000, 2600, 3300, 4000, 4900, 5900, 7000, 7900)

    def __init__(self):
        self.current, self.clock, self.steps, self.frozen, self.scale = 0.0, 0.0, [], None, 1.0

    def field(self):
        amps = abs(self.current)
        k = max(1, min(len(self.AMPS) - 1, bisect.bisect_left(self.AMPS, amps)))
        a, b = self.AMPS[k - 1:k + 1]
        low, high = self.GAUSS[k - 1:k + 1]
        return 20.0 - self.scale * math.copysign(low + (high - low) * (amps - a) / (b - a), self.current)

    def read(self):
        self.clock += 0.14
        return self.field() + 0.3 * math.sin(7 * self.clock) if self.frozen is None else self.frozen

    def set(self, value):
        self.steps.append(round(value - self.current, 3))
        self.clock += abs(value - self.current) + 0.9
        self.current = value

    def wait(self, seconds):
        self.clock += seconds

    def go(self, target, known=None):
        self.steps, began = [], self.clock
        pid = app.MagnetFieldPID(target, 2.0, 40.0, supply="LS643")
        pid.known = known
        reached = app.set_magnet_field(pid, self.current, self.set, self.read, self.wait)
        self.took = self.clock - began
        return dict(g_per_a=reached["g_per_a"], confirmed=reached["confirmed"], current_a=reached["current_a"], field_g=reached["field_g"])


class KnownSlope(unittest.TestCase):
    FIELDS = (7000, 5900, 4900, 4000, 3300, 2600, 2000, 1500, 1000)

    def test_the_next_fields_take_fewer_corrections(self):
        for reuse in (False, True):
            magnet, known, counts, seconds = Magnet(), None, [], 0.0
            for target in self.FIELDS:
                known = magnet.go(target, known if reuse else None)
                self.assertAlmostEqual(magnet.field(), target, delta=2.5)
                self.assertLessEqual(max(map(abs, magnet.steps)), 4.0, "a tenth of the maximum, as before")
                counts.append(len(magnet.steps))
                seconds += magnet.took if target != 7000 else 0.0
            if reuse:
                self.assertLessEqual(sorted(counts[1:])[-2], 5, counts)      # one of the eight fields begins with 0.5 A steps: its slope was not confirmed
                self.assertLessEqual(max(counts[1:]), 8, counts)
                self.assertLess(seconds, 0.7 * before)
            else:
                self.assertGreaterEqual(min(counts[1:]), 6, counts)
                before = seconds

    def test_the_first_field_and_a_moved_magnet_or_probe_start_with_the_probe_steps(self):
        for change in ("first", "current", "field", "slope"):
            with self.subTest(change=change):
                magnet = Magnet()
                known = magnet.go(1000)
                if change == "first":
                    known = None
                elif change == "current":
                    magnet.current += 0.5
                elif change == "field":
                    magnet.scale = 0.9
                else:
                    known["g_per_a"] = 0.5
                magnet.go(2000, known)
                self.assertEqual(magnet.steps[0], 0.02)
                self.assertLessEqual(max(map(abs, magnet.steps[:2])), 0.5)

    def test_a_slope_no_step_has_confirmed_gives_small_first_steps(self):
        """Review, 2026-12-23: 0 G from a few G away, read in whole G, gave a slope wrong by half; 4 A on it overshot by 470 G."""
        for confirmed, largest in ((False, app.MAGNET_FIELD_SET_MAX_STEP_A), (True, 4.0)):
            with self.subTest(confirmed=confirmed):
                magnet = Magnet()
                known = dict(magnet.go(0), g_per_a=-100.0, confirmed=confirmed)
                highest, real = [0.0], magnet.set
                magnet.set = lambda value: (real(value), highest.__setitem__(0, max(highest[0], magnet.field())))[0]
                magnet.go(500, known)
                self.assertAlmostEqual(abs(magnet.steps[0]), largest, delta=0.02)
                self.assertAlmostEqual(magnet.field(), 500, delta=2.5)
                if not confirmed:
                    self.assertLess(highest[0], 600.0)

    def test_a_gaussmeter_that_stops_answering_ends_it_after_one_step(self):
        for target in (7000, 0):
            with self.subTest(target=target):
                magnet = Magnet()
                known = magnet.go(1000)
                magnet.frozen = known["field_g"]
                with self.assertRaisesRegex(app.MagnetFieldError, "the field did not respond"):
                    magnet.go(target, known)
                self.assertEqual(len(magnet.steps), 1)
                self.assertLessEqual(abs(magnet.steps[0]), 4.0)

    def test_the_scan_keeps_it_for_the_same_supply(self):
        panel = types.SimpleNamespace(rte_controllers={"gauss": None}, rte_scan_field_tolerance_g=2.0, ppms_field_scan_stop_event=threading.Event(), ppms_page_name="SHHV", closing=False, rte_closed=False)
        asked, supply = [], lambda name: types.SimpleNamespace(name=name)

        def set_field(supply, gauss, target, *args, known=None, **kwargs):
            asked.append(known)
            if target == 13:
                raise app.MagnetFieldError("the field did not respond")
            return dict(g_per_a=-230.0, confirmed=target == 1000, current_a=-4.0, field_g=float(target))
        reach = lambda name, target, **options: app.RTEPanel._rte_scan_reach_field(panel, supply(name), target, 5.0, 1, 1, **options)
        kept = lambda field: dict(supply="LS643", g_per_a=-230.0, confirmed=True, current_a=-4.0, field_g=field)
        with patch.object(app, "run_magnet_field_set", set_field):
            reach("LS643", 1000, follow=True)
            reach("LS643", 1001, follow=True)
            reach("LS643", 2000, follow=True)
            self.assertEqual(asked, [None, kept(1000.0), kept(1001.0)], "still confirmed after a field that needed no measuring step")
            reach("KEPCO", 1000, follow=True)
            self.assertIsNone(asked[-1], "another supply")
            reach("KEPCO", 1000)
            self.assertIsNone(asked[-1], "a Switch scan's field")
            with self.assertRaises(app.MagnetFieldError):
                reach("KEPCO", 13, follow=True)
            self.assertIsNotNone(asked[-1])
            reach("KEPCO", 1000, follow=True)
            self.assertIsNone(asked[-1], "none after a failed field")
        self.assertNotIn("follow=", inspect.getsource(app.RTEPanel._rte_state_write))
        self.assertEqual(inspect.getsource(app.RTEPanel._rte_scan_worker).count("follow=True"), 1)

    def test_a_field_already_reached_keeps_it_for_the_next_one(self):
        """The field sequence of 2026-12-30: 7000 G held from the pre-scans, then 5900 G took 13 corrections from the 0.02 A probe on."""
        panel = types.SimpleNamespace(rte_controllers={"gauss": None}, rte_scan_field_tolerance_g=2.0, ppms_field_scan_stop_event=threading.Event(), ppms_page_name="SHHV", closing=False, rte_closed=False)
        magnet, supply = Magnet(), types.SimpleNamespace(name="LS643")
        reach = lambda target, **options: app.RTEPanel._rte_scan_reach_field(panel, supply, target, 5.0, 1, 1, **options)
        with patch.object(app, "run_magnet_field_set", lambda supply, gauss, target, *args, known=None, **kwargs: magnet.go(target, known)):
            reach(7000, follow=True)
            slope = panel.rte_field_known
            for _pre_scan_and_first_field in range(2):
                self.assertFalse(reach(7000, follow=True).get("g_per_a"), "no correction, so no slope of its own")
                self.assertEqual((magnet.steps, panel.rte_field_known), ([], slope))
            reach(5900, follow=True)
            self.assertGreater(abs(magnet.steps[0]), 0.5, "no probe step")
            self.assertLessEqual(max(map(abs, magnet.steps)), 4.0)
            self.assertLessEqual(len(magnet.steps), 6)
            self.assertAlmostEqual(magnet.field(), 5900, delta=2.5)
            reach(5900, follow=True)
            magnet.current += 0.5                       # moved by hand meanwhile: not the same place, so the probes again
            reach(4900, follow=True)
            self.assertEqual(magnet.steps[0], 0.02)
            reach(4900)
            self.assertNotIn("rte_field_known", vars(panel), "a Switch scan's field that needed no correction leaves none")


if __name__ == "__main__":
    unittest.main()
