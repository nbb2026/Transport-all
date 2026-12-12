"""The lock-in range rule of 2026-12-03 (owner: "Automatically decrease the
lock-in amplifier's sensitivity range by one step when the measured signal
falls below 10% of the current full-scale range. Implement appropriate
hysteresis and a minimum delay between range adjustments to prevent the
lock-in amplifier from getting stuck in a continuous loop of switching back
and forth between sensitivity ranges. In the PPMS program.").

- Down: one SENS code, after three readings in a row under 10 % of full
  scale, the reference locked.
- Hysteresis: a step is x2 or x2.5, so the signal is then at 20-25 % of the
  finer range; a range that overloaded is not stepped down to again.
- Minimum delay: no step down within LOCKIN_RANGE_MIN_DELAY_S of the last
  range change, up or down.  An overload steps up at once.

The real PPMSScanRunner._autorange_sr830 and ZurichMFLIController on
test_lockin_downrange's stand-ins, with the program's clock a test clock.
"""
import math
import unittest
from unittest import mock

import test_lockin_downrange as base
import transport.ppms.controllers.sr830 as sr830_ctrl
import transport.ppms.controllers.zurich as zurich_ctrl
import transport.ppms.engine.runner as runner_mod

SCALES = sr830_ctrl.NONLOCAL_SR830_FULL_SCALE_V
DELAY = sr830_ctrl.LOCKIN_RANGE_MIN_DELAY_S


class Clock:
    def __init__(self):
        self.now = 1000.0

    def monotonic(self):
        return self.now


class WithClock(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        for module in (runner_mod, zurich_ctrl):
            patcher = mock.patch.object(module.time, "monotonic", self.clock.monotonic)
            patcher.start()
            self.addCleanup(patcher.stop)
        patcher = mock.patch.object(base.time, "sleep")
        patcher.start()
        self.addCleanup(patcher.stop)


class TheNumbers(unittest.TestCase):
    def test_ten_percent_three_readings_three_seconds(self):
        self.assertEqual(sr830_ctrl.LOCKIN_DOWNRANGE_FRACTION, 0.10)
        self.assertEqual(runner_mod.PPMS_SR830_DOWNRANGE_FRACTION, 0.10)
        self.assertEqual(runner_mod.PPMS_SR830_DOWNRANGE_READINGS, 3)
        self.assertEqual(DELAY, 3.0)

    def test_the_first_points_floor_did_not_follow_the_threshold(self):
        self.assertTrue(math.isclose(runner_mod.PPMS_FIRST_POINT_FLOOR_FRACTION, 0.0005))


class SR830Tests(WithClock):
    make = base.PpmsSR830RuleTests.make

    def reading(self, device, step, volts, seconds=1.0, overload=False):
        self.clock.now += seconds
        return step(volts, device.status() | (4 if overload else 0))

    def test_under_ten_percent_steps_one_code_down_after_three_readings(self):
        device, step = self.make(17)
        volts = 0.09 * SCALES[17]
        actions = [self.reading(device, step, volts, seconds=5.0) for _ in range(8)]
        self.assertEqual(actions[:3], ["", "", "SENS 17->16 (low signal)"])
        self.assertEqual(actions[3:], [""] * 5, "18 % of the finer range: it stays")
        self.assertEqual(device.index, 16)

    def test_at_ten_percent_and_above_the_range_stays(self):
        for fraction in (0.101, 0.2, 0.5, 0.98):
            with self.subTest(fraction=fraction):
                device, step = self.make(17)
                actions = [self.reading(device, step, fraction * SCALES[17], seconds=5.0) for _ in range(20)]
                self.assertEqual((actions, device.index), ([""] * 20, 17))

    def test_no_step_down_within_the_minimum_delay_of_the_last_change(self):
        device, step = self.make(20)
        changes = []
        for _ in range(400):                              # a signal far under every range, read every 0.1 s
            before = device.index
            self.reading(device, step, 1e-9, seconds=0.1)
            if device.index != before:
                changes.append(self.clock.now)
        self.assertGreater(len(changes), 3, "it still walks down")
        gaps = [later - earlier for earlier, later in zip(changes, changes[1:])]
        self.assertTrue(all(gap >= DELAY - 1e-9 for gap in gaps), gaps)

    def test_an_overload_is_answered_at_once_and_is_not_undone(self):
        device, step = self.make(17)
        for _ in range(3):
            self.reading(device, step, 0.05 * SCALES[17], seconds=5.0)
        self.assertEqual(device.index, 16)
        action = self.reading(device, step, 0.05 * SCALES[17], seconds=0.01, overload=True)
        self.assertEqual((action, device.index), ("SENS 16->17 (overload)", 17), "no delay for an overload")
        later = [self.reading(device, step, 0.05 * SCALES[17], seconds=5.0) for _ in range(40)]
        self.assertEqual((later, device.index), ([""] * 40, 17), "never back to the range that overloaded")

    def test_a_signal_on_the_threshold_changes_the_range_once(self):
        device, step = self.make(17)
        volts = 0.099 * SCALES[17]
        actions = [a for a in (self.reading(device, step, volts, seconds=1.0) for _ in range(300)) if a]
        self.assertEqual((actions, device.index), (["SENS 17->16 (low signal)"], 16))
        self.assertLess(volts / SCALES[16], 0.5, "far from the finer range's full scale")


class ZurichTests(WithClock):
    def test_a_low_autorange_waits_the_minimum_delay_too(self):
        controller = zurich_ctrl.ZurichMFLIController(lambda _text: None)
        firmware = base.Firmware(0.03, 0.01, 0.003, 0.001, 0.001)
        firmware.range = 0.1
        controller.mfli_bridge = firmware
        controller.mfli_config = {"input_range_v": 0.1}
        times = []
        for _ in range(600):
            self.clock.now += 0.1
            if controller._auto_range_mfli({"input_utilization": 0.002}):
                times.append(self.clock.now)
        self.assertGreaterEqual(len(times), 3)
        gaps = [later - earlier for earlier, later in zip(times, times[1:])]
        self.assertTrue(all(gap >= DELAY - 1e-9 for gap in gaps), gaps)

    def test_ten_percent_of_the_input_range_is_the_zurichs_threshold(self):
        for utilization, calls in ((0.11, 0), (0.5, 0), (0.09, 1)):
            with self.subTest(utilization=utilization):
                controller = zurich_ctrl.ZurichMFLIController(lambda _text: None)
                firmware = base.Firmware(0.1)
                firmware.range = 0.1
                controller.mfli_bridge = firmware
                controller.mfli_config = {"input_range_v": 0.1}
                for _ in range(40):
                    self.clock.now += 5.0
                    controller._auto_range_mfli({"input_utilization": utilization})
                self.assertEqual(firmware.calls, calls)


if __name__ == "__main__":
    unittest.main()
