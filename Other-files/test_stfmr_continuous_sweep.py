"""The STFMR page's continuous field sweep (user, 2026-12-09: "check the FMR
raw script. make it suitable for fast FMR and STFMR measurement. you can
search online to write the code and some settings for instruments").

With the LS643 or LS648 chosen and a rate above 0 in "Sweep A/s (0 =
stepped)", each frequency is Loop ramps of the supply between Start A and Stop
A at that rate, alternating direction, while a second thread reads the 475 and
then the lock-in.  0 in the box, no box, or the 4886 chosen: the stepped scan,
as it was.  The magnet supply, the SMB100A and the lock-ins are sent nothing
new; the 475 is set from 5 3/4 to 4 3/4 digits for a sweep and put back.

The ST-FMR sweep harness (the real scan methods on a bare page, stand-in
lock-ins and SMB100A), the real Lake Shore controller on FakeLS64x (its ramp
on a virtual clock) and a real one-thread worker.  No VISA session, no window."""
import math
import queue
import sys
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest import mock

_HERE = Path(__file__).resolve().parent
for _path in (_HERE / "test", _HERE.parent):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from test_lakeshore_magnet_supply import connected_supply
from test_lakeshore_pages import WorkerExecutor, setUpModule, tearDownModule     # noqa: F401 (the harness's module set-up)
from test_stfmr_realtime_recording import Variable, events, harness, read_csv
from test_stfmr_realtime_recording import app      # the ST-FMR harness's own module
from test_stfmr_sr830_tc_fixed_current import NoWindows

GAUSS_PER_AMPERE = 200.0


class Gauss:
    """The 475: the field of the supply's output; every call with its thread."""
    connected = True

    def __init__(self, fake):
        self.fake, self.calls, self.reads, self.each_read, self.unit_code = fake, [], 0, None, 1
        self.sweep = 0                  # readings since the first ramp's setpoint, Stop A, was sent

    def read_field(self):
        self.calls.append(("read_field", threading.get_ident()))
        return {"field": GAUSS_PER_AMPERE * self.fake.current, "unit_code": 1, "unit": "G"}

    def begin_fast_reading(self):
        self.calls.append(("begin", threading.get_ident()))
        return "RDGMODE 1,3,1,1,1: DC resolution set to 2 (4 3/4 digits, 10 Hz) for the sweep"

    def end_fast_reading(self):
        self.calls.append(("end", threading.get_ident()))

    def read_field_fast(self, check_unit=False):
        self.calls.append(("unit" if check_unit else "fast", threading.get_ident()))
        if not check_unit:
            self.reads += 1
            self.sweep += "SETI 1.000" in self.fake.commands
            if self.each_read is not None:
                self.each_read()
        return {"field": GAUSS_PER_AMPERE * self.fake.current, "unit_code": self.unit_code, "unit": "G"}


class Sweep(NoWindows):
    def setUp(self):
        super().setUp()
        # Real seconds in the program's sweep: the settle before a ramp and the time between two readings.
        for name, value in (("STFMR_LOCKIN_CONTINUOUS_SETTLE_TAUS", 0.001), ("STFMR_LOCKIN_SAMPLE_INTERVAL_S", 0.001)):
            patcher = mock.patch.object(app, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def page(self, sweep="0.5", rate="2", meter="SR830", loop=1, stop="6", choice="LS643", **fake_options):
        h = harness(self.tmp.name, meter=meter, stop=stop)
        h.stfmr_lockin_executor = WorkerExecutor(self, "stfmr-lockin")
        app._INSTRUMENT_LEASES.clear()
        controller, fake = connected_supply("643", owner="STFMR", module=app, **fake_options)[:2]
        self.addCleanup(app._INSTRUMENT_LEASES.clear)
        h.stfmr_lockin_controllers["lakeshore"] = controller
        h.stfmr_lockin_magnet_choice = choice
        h.stfmr_lockin_magnet_rate_var = Variable(rate)
        h.stfmr_lockin_sweep_rate_var = Variable(sweep)
        h.stfmr_lockin_loop_var.set(loop)
        h.stfmr_lockin_live_started = 0.0
        h.ls, h.fake = controller, fake
        gauss = h.gauss = h.stfmr_lockin_controllers["gauss"] = Gauss(fake)
        # The supply's clock is virtual and the reading thread's is real: during a sweep's ramp each of the supply's
        # waits lasts until one more reading was taken (or 50 ms, when the readings have ended), on any machine.
        virtual = controller.sleep
        self.turns = None               # run_async counts its loop's turns here

        def sleep(seconds):
            virtual(seconds)
            target, turn, until = gauss.reads + 1, self.turns, time.monotonic() + 0.05
            while self.sweeping(h) and (gauss.reads < target or self.turns == turn is not None) and time.monotonic() < until:
                time.sleep(0.0005)
        controller.sleep = sleep
        return h

    @staticmethod
    def sweeping(h):
        return any(thread.name == "stfmr-lockin-continuous" and thread.is_alive() for thread in threading.enumerate())

    def run_scan(self, h):
        h.start_stfmr_lockin_scan()
        recorder = h.stfmr_lockin_recorder
        h.root.drain()
        return recorder

    def run_async(self, h, each_turn=lambda: None):
        """The scan with a worker that does not wait: jobs run beside this loop, which stands for Tk's (posted
        callbacks, then one root.after timer, every few ms)."""
        pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="stfmr-lockin")
        self.addCleanup(pool.shutdown, wait=True)
        h.stfmr_lockin_executor, posted = pool, queue.SimpleQueue()
        h.post_ui = posted.put
        until, self.turns = time.monotonic() + 120.0, 0
        h.start_stfmr_lockin_scan()
        recorder = h.stfmr_lockin_recorder
        while h.stfmr_lockin_running or h.__dict__.get("stfmr_lockin_ending") or h.root.pending or not posted.empty():
            while not posted.empty():
                posted.get()()
            if h.root.pending:
                h.root.step()
            each_turn()
            self.turns += 1
            time.sleep(0.002)
            self.assertLess(time.monotonic(), until, "the scan did not end")
        self.turns = None
        return recorder, pool.submit(threading.get_ident).result(timeout=30)

    @staticmethod
    def once_sweeping(h, action, readings=3):
        """Run ``action`` inside the third reading after the first ramp's setpoint was sent (readings start at Start A,
        a moment before it)."""
        def each_read():
            if h.gauss.sweep == readings:
                action()
        return each_read


class SweepTests(Sweep):
    def test_each_frequency_is_one_ramp_read_all_the_way(self):
        h = self.page()
        recorder = self.run_scan(h)
        self.error.assert_not_called()
        question = self.confirm.call_args.args[1]
        self.assertIn("Microwave: 5 → 6 GHz, 2 frequencies\n", question)
        self.assertIn("Current: -1 → 1 A in one continuous ramp at 0.5 A/s (4 s), one ramp for each frequency; the LS643 goes to -1 A, "
                      "and to 0 A after each frequency, at 2 A/s", question)
        self.assertIn("the 475 and the SR830 are read about every 0.15 s (about 54 rows saved); Step A and Acquire s are not used", question)
        self.assertIn("its output follows the field about 2 s late (1 A)", question)
        self.assertIn("the LS643 is zeroed and the SMB100A RF switched off", question)
        self.assertTrue(question.endswith("Start now and enable the LS643 and SMB100A outputs?"))
        # The supply: to Start A at Rate A/s (the stepped scan's own set-up), the ramp at Sweep A/s; zero between and after.
        one = ["SETI -1.000", "RATE 0.5000", "SETI 1.000", "RATE 2.0000", "SETI 0.000"]
        self.assertEqual(h.fake.sent(), ["RATE 2.0000", *one, *one])
        self.assertEqual(h.fake.page_threads(), {h.stfmr_lockin_executor.ident}, "the supply is the worker's alone")
        kepco = h.stfmr_lockin_controllers["kepco"]
        self.assertFalse([call for call in kepco.calls if call[0] in ("set_output", "set_scan_current", "zero", "force_off", "output", "current")])
        self.assertLessEqual(abs(h.fake.current), 0.01)
        self.assertEqual(h.ls.program_rate_a_s, 2.0, "a zero without a rate (closing the window) is at Rate A/s, not at Sweep A/s")
        # The 475: set for the sweep and put back, once for each frequency; read during the ramp on the reading thread only.
        kinds = [kind for kind, _thread in h.gauss.calls]
        self.assertEqual([kind for kind in kinds if kind in ("begin", "end")], ["begin", "end"] * 2)
        self.assertEqual(kinds.count("unit"), 2, "the unit is asked once more at the end of each ramp")
        readers = {thread for kind, thread in h.gauss.calls if kind in ("fast", "unit")}
        self.assertNotIn(h.stfmr_lockin_executor.ident, readers)
        self.assertNotIn(threading.get_ident(), readers)
        self.assertEqual({thread for kind, thread in h.gauss.calls if kind in ("begin", "end")}, {h.stfmr_lockin_executor.ident})
        # The rows: the stepped scan's columns.
        rows = read_csv(recorder.csv_path)
        self.assertEqual(tuple(rows[0]), tuple(app.STFMRScanRecorder.FIELDNAMES))
        self.assertEqual([row["index"] for row in rows], [str(n) for n in range(1, len(rows) + 1)])
        for frequency, index in (("5.0", "1"), ("6.0", "2")):
            sweep = [row for row in rows if row["microwave_frequency_ghz"] == frequency]
            fields = [float(row["field_g"]) for row in sweep]
            self.assertGreaterEqual(len(sweep), 5, "read during the ramp, not only at its ends")
            self.assertEqual(fields, sorted(fields), "the field only rises")
            self.assertLess(fields[0], -100.0)
            self.assertAlmostEqual(fields[-1], 200.0, places=6, msg="the last reading is taken at the end current")
            self.assertGreater(len(set(fields)), 3, "fields in between")
            self.assertEqual({row["frequency_index"] for row in sweep}, {index})
            currents = [float(row["current_a"]) for row in sweep]
            self.assertEqual(currents, sorted(currents))
            self.assertAlmostEqual(currents[0], -1.0, delta=0.02)
            self.assertAlmostEqual(currents[-1], 1.0, delta=0.02)
            self.assertGreater(len(set(currents)), len(set(row["magnet_measured_current_a"] for row in sweep)) - 1)
            self.assertEqual([row["point_in_loop"] for row in sweep], [str(n) for n in range(1, len(sweep) + 1)])
        for row in rows:
            self.assertEqual((row["meter"], row["loop"], row["acquire_s"], row["sample_count"], row["magnet_supply"], row["sr830_ref_in"],
                              row["sr830_time_constant_s"], row["settle_s"], row["effective_settle_s"], row["stage_angle_deg"]),
                             ("SR830", "1", "0.0", "1", "LS643", "Sine", "1.0", "0.0", "0.001", ""))
            self.assertEqual((float(row["x_v"]), float(row["y_v"]), float(row["voltage_v"]), row["reference_valid"]), (3e-6, 4e-6, 5e-6, "True"))
            # The current: on the line between the supply's own readings around the row's time; beside it the last of
            # those readings as it was.  Here only that both are the ramp's (the stand-in supply moves on its own
            # clock, up to 0.4 A between two of its readings); the times and the line itself: TimingTests, CurrentTests.
            self.assertLessEqual(abs(float(row["current_a"]) - float(row["field_g"]) / GAUSS_PER_AMPERE), 0.5)
            self.assertLessEqual(abs(float(row["magnet_measured_current_a"]) - float(row["current_a"])), 0.5)
            self.assertEqual((row["mfli_input_overload"], row["mfli_auto_range_action"], row["sr830_auto_range_action"]), ("", "", ""))
        elapsed = [float(row["elapsed_s"]) for row in rows]
        self.assertEqual(elapsed, sorted(elapsed))
        # The log: the settings, the stepped scan's entries for each frequency, no entry for each reading.
        history = events(recorder)
        names = [e["event"] for e in history if e["event"] != "note"]
        one = ["frequency_configure", "frequency_ready", "startup_prime_discarded", "frequency_complete"]
        self.assertEqual(names, ["run_prepared", "scan_started", *one, *one, "outputs_zeroed", "run_finished"])
        notes = [e["text"] for e in history if e["event"] == "note"]
        self.assertEqual(notes[:2], [f"STFMR continuous sweep, {ghz} GHz: Lake Shore 475 RDGMODE 1,3,1,1,1: DC resolution set to 2 (4 3/4 digits, 10 Hz) "
                                     "for the sweep" for ghz in (5, 6)], "what was set on the 475 is in the run's log")
        settings = history[0]["settings"]
        self.assertEqual((settings["sweep"], settings["sweep_rate_a_s"], settings["travel_rate_a_s"], settings["current_start_a"],
                          settings["current_stop_a"], settings["current_step_a"], settings["loops"], settings["acquire_s"],
                          settings["discard_first_points_per_frequency"], settings["loops_alternate_direction"], settings["lockin_lag_s"],
                          settings["lockin_lag_a"], settings["gauss475_dc_resolution_in_sweep"], settings["gauss475_time_constant_s"]),
                         ("continuous", 0.5, 2.0, -1.0, 1.0, None, 1, 0.0, 0, True, 2.0, 1.0, 2, 0.1))
        self.assertIn("about every 0.65 s", settings["current_a_column"])
        complete = [e for e in history if e["event"] == "frequency_complete"]
        self.assertEqual([e["frequency_ghz"] for e in complete], [5.0, 6.0])
        self.assertEqual(sum(e["saved_points"] for e in complete), len(rows))
        self.assertEqual((complete[0]["sweep"], complete[0]["ramps"][0]["rate_a_s"], complete[0]["ramps"][0]["target_a"]), ("continuous", 0.5, 1.0))
        self.assertEqual(history[-1]["points_saved"], len(rows))
        self.assertTrue(history[-1]["status"].startswith(f"Completed; LS643 and RF zeroed; {len(rows)} points saved"), history[-1]["status"])
        self.assertEqual(len(h.stfmr_lockin_rows), len(rows))
        self.assertEqual(len(h.stfmr_lockin_live_rows), len(rows), "the live plots have the rows too")
        self.assertFalse(h.root.pending, "no timer is left after the end")

    def test_loops_are_ramps_in_alternating_directions(self):
        h = self.page(loop=3, stop="5")
        recorder = self.run_scan(h)
        self.error.assert_not_called()
        self.assertIn("3 ramps for each frequency, alternating direction", self.confirm.call_args.args[1])
        self.assertEqual(h.fake.sent(), ["RATE 2.0000", "SETI -1.000", "RATE 0.5000", "SETI 1.000", "SETI -1.000", "SETI 1.000",
                                         "RATE 2.0000", "SETI 0.000"])
        rows = read_csv(recorder.csv_path)
        self.assertEqual(sorted({row["loop"] for row in rows}), ["1", "2", "3"])
        for loop, rising in (("1", True), ("2", False), ("3", True)):
            fields = [float(row["field_g"]) for row in rows if row["loop"] == loop]
            self.assertGreaterEqual(len(fields), 5)
            self.assertEqual(fields, sorted(fields, reverse=not rising), f"ramp {loop}")
            self.assertEqual([row["point_in_loop"] for row in rows if row["loop"] == loop], [str(n) for n in range(1, len(fields) + 1)])
        self.assertEqual([len(e["ramps"]) for e in events(recorder) if e["event"] == "frequency_complete"], [3])

    def test_the_mfli_and_both_lockins(self):
        for meter, per_reading in (("MFLI", 1), ("MFLI + SR830", 2)):
            with self.subTest(meter=meter):
                h = self.page(meter=meter, stop="5")
                h.stfmr_lockin_mfli_timeconstant_var.set("0.001")
                h.stfmr_lockin_sr830_time_constant_var.set("1 ms")
                recorder = self.run_scan(h)
                self.error.assert_not_called()
                rows = read_csv(recorder.csv_path)
                self.assertGreaterEqual(len(rows), 5 * per_reading)
                self.assertEqual(tuple(rows[0]), tuple(app.STFMRScanRecorder.FIELDNAMES))
                mfli = [row for row in rows if row["meter"] == "MFLI"]
                self.assertEqual(len(mfli) * per_reading, len(rows))
                self.assertEqual([row["index"] for row in mfli], [str(n) for n in range(1, len(mfli) + 1)])
                for row in mfli:
                    self.assertEqual((row["mfli_timeconstant_s"], row["mfli_input_overload"], row["mfli_auto_range_enabled"], row["mfli_input_range_v"],
                                      row["sr830_ref_in"], row["sr830_sensitivity_index"]), ("0.001", "False", "True", "0.1", "", ""))
                if meter == "MFLI + SR830":
                    sr830 = [row for row in rows if row["meter"] == "SR830"]
                    self.assertEqual([row["index"] for row in sr830], [row["index"] for row in mfli], "a pair has one index")
                    self.assertEqual([row["field_g"] for row in sr830], [row["field_g"] for row in mfli])
                    self.assertEqual({(row["sr830_ref_in"], row["sr830_sensitivity_index"], row["mfli_input_range_v"], row["mfli_timeconstant_s"])
                                      for row in sr830}, {("Sine", "15", "", "nan")})
                # The MFLI's range: found by its autorange once, at Start A of the first frequency.
                calls = [call for call in h.stfmr_lockin_mfli_controller.calls if call[0] == "autorange"]
                self.assertEqual(calls, [("autorange", "STFMR frequency start")])
                found = [e for e in events(recorder) if e["event"] == "mfli_autorange"]
                self.assertEqual([(e["reason"], e["frequency_ghz"]) for e in found], [("start of the first frequency", 5.0)])

    def test_the_mfli_autorange_off_runs_no_autorange(self):
        h = self.page(meter="MFLI", stop="5")
        h.stfmr_lockin_mfli_auto_range_var.set(False)
        h.stfmr_lockin_mfli_timeconstant_var.set("0.001")
        recorder = self.run_scan(h)
        self.error.assert_not_called()
        self.assertFalse([call for call in h.stfmr_lockin_mfli_controller.calls if call[0] == "autorange"])
        self.assertEqual({row["mfli_auto_range_enabled"] for row in read_csv(recorder.csv_path)}, {"False"})

    def test_the_passes_follow_one_another_as_in_the_stepped_scan(self):
        def passes(sweep):
            h = self.page(sweep=sweep)
            h.stfmr_lockin_power_stop_var.set("11")
            smb = h.stfmr_lockin_controllers["smb"]
            smb.set_power = lambda dbm: smb.calls.append(("power", dbm)) or dbm
            recorder = self.run_scan(h)
            self.error.assert_not_called()
            history = events(recorder)
            order = [(e["frequency_ghz"], e["power_dbm"], e["initial"], e["power_change"]) for e in history if e["event"] == "frequency_configure"]
            done = [(e["frequency_ghz"], e["power_dbm"]) for e in history if e["event"] == "frequency_complete"]
            return order, done, [call for call in smb.calls if call[0] in ("frequency", "power", "rf_off")]
        stepped, continuous = passes("0"), passes("0.5")
        self.assertEqual(continuous, stepped)
        self.assertEqual(continuous[1], [(5.0, 10.0), (6.0, 10.0), (5.0, 11.0), (6.0, 11.0)])


class SteppedTests(Sweep):
    def stepped(self, h):
        recorder = self.run_scan(h)
        self.error.assert_not_called()
        points = ["SETI -1.000", "SETI -0.500", "SETI 0.000", "SETI 0.500", "SETI 1.000"]
        self.assertEqual(h.fake.sent(), ["RATE 2.0000", *points, "SETI 0.000", *points, "SETI 0.000"])
        self.assertNotIn("begin", [kind for kind, _thread in h.gauss.calls], "the 475 is left as it is")
        self.assertNotIn("fast", [kind for kind, _thread in h.gauss.calls])
        history = events(recorder)
        self.assertNotIn("sweep", history[0]["settings"])
        self.assertEqual(history[0]["settings"]["current_step_a"], 0.5)
        self.assertTrue(history[-1]["status"].startswith("Completed; LS643 and RF zeroed; 6 points saved"), history[-1]["status"])
        self.assertIsNone(h.stfmr_lockin_continuous)

    def test_sweep_rate_0_is_the_stepped_scan(self):
        for typed in ("0", "", " 0.0 "):
            with self.subTest(typed=typed):
                self.stepped(self.page(sweep=typed))
                self.assertIn("5 points per frequency (start→stop)", self.confirm.call_args.args[1])
                self.assertEqual(self.confirm.call_args.args[1].count("continuous"), 0)

    def test_a_page_without_the_box_is_the_stepped_scan(self):
        h = self.page()
        del h.stfmr_lockin_sweep_rate_var
        self.stepped(h)
        self.assertEqual(app.CombinedControlApp.__new__(app.CombinedControlApp)._stfmr_lockin_sweep_rate(), 0.0)

    def test_with_the_4886_chosen_the_scan_is_the_stepped_one(self):
        h = self.page(choice=app.MAGNET_SUPPLY_KEPCO)
        recorder = self.run_scan(h)
        self.error.assert_not_called()
        self.assertEqual(h.fake.sent(), [], "the LS643 is sent nothing")
        self.assertNotIn("begin", [kind for kind, _thread in h.gauss.calls])
        self.assertEqual({row["magnet_supply"] for row in read_csv(recorder.csv_path)}, {"KEPCO 4886"})
        self.assertNotIn("sweep", events(recorder)[0]["settings"])

    def test_a_stepped_scan_after_a_sweep_is_stepped(self):
        h = self.page(stop="5")
        self.run_scan(h)
        self.assertIsNotNone(h.stfmr_lockin_continuous)
        h.stfmr_lockin_sweep_rate_var.set("0")
        before = len(h.fake.sent())
        recorder = self.run_scan(h)
        self.error.assert_not_called()
        self.assertIsNone(h.stfmr_lockin_continuous)
        self.assertEqual(h.fake.sent()[before:], ["SETI -1.000", "SETI -0.500", "SETI 0.000", "SETI 0.500", "SETI 1.000", "SETI 0.000"])
        self.assertEqual(len(read_csv(recorder.csv_path)), 3)


class StartTests(Sweep):
    def refused(self, h, said):
        h.start_stfmr_lockin_scan()
        self.assertIn(said, self.error.call_args.args[1])
        self.assertFalse(h.stfmr_lockin_running)
        self.assertEqual(h.fake.sent(), [])
        self.confirm.assert_not_called()
        self.assertIsNone(h.stfmr_lockin_recorder)

    def test_a_sweep_rate_that_cannot_be_used_starts_nothing(self):
        for typed, said in (("abc", 'Sweep A/s: "abc" is not a number'), ("-0.2", "Rate A/s must be from"),
                            ("11", "Rate A/s must be from"), ("nan", "Rate A/s must be from")):
            with self.subTest(typed=typed):
                self.refused(self.page(sweep=typed), said)

    def test_the_same_start_and_stop_starts_nothing(self):
        h = self.page(loop=3)
        h.stfmr_lockin_stop_var.set("-1")
        self.refused(h, "Start A and Stop A are the same: there is no field sweep to make")

    def test_too_many_readings_start_nothing(self):
        self.refused(self.page(sweep="0.0001", meter="MFLI"), "more than 100000: raise Sweep A/s")

    def test_step_a_is_not_used_by_a_sweep(self):
        # Two current points a loop: the stepped scan saves nothing of them and refuses; a sweep does not use Step A.
        h = self.page(sweep="0", stop="5")
        h.stfmr_lockin_step_var.set("2")
        h.start_stfmr_lockin_scan()
        self.assertIn("nothing would be saved", self.error.call_args.args[1])
        self.error.reset_mock()
        h = self.page(stop="5")
        h.stfmr_lockin_step_var.set("2")
        recorder = self.run_scan(h)
        self.error.assert_not_called()
        self.assertGreaterEqual(len(read_csv(recorder.csv_path)), 5)

    def test_the_plan(self):
        h = self.page()
        h.stfmr_lockin_points_per_loop = 5
        points = [-1.0, -0.5, 0.0, 0.5, 1.0] * 2
        with mock.patch.object(app, "STFMR_LOCKIN_CONTINUOUS_SETTLE_TAUS", 7.0):
            plan = h._stfmr_lockin_continuous_plan(points, [5.0, 6.0], [10.0], [317.3], [], "MFLI + SR830", 0.5, app.STFMR_LOCKIN_SR830_TIME_CONSTANTS["30 ms"], 0.1)
            long_settle = h._stfmr_lockin_continuous_plan(points, [5.0], [10.0], [317.3], [], "SR830", 3.0, app.STFMR_LOCKIN_SR830_TIME_CONSTANTS["30 ms"], 0.1)
        self.assertEqual((plan["start_a"], plan["end_a"], plan["loops"], plan["passes"], plan["rate_a_s"], plan["travel_rate_a_s"]), (-1.0, 1.0, 2, 2, 0.5, 1.0))
        self.assertEqual((plan["tau_s"], plan["sweep_s"], plan["point_s"]), (0.1, 4.0, 0.2), "the longer time constant of the two lock-ins")
        self.assertAlmostEqual(plan["start_settle_s"], 0.7, msg="7 time constants: 99 % at 12 dB/oct")
        self.assertAlmostEqual(plan["lag_s"], 0.2, msg="2 time constants")
        self.assertEqual((plan["planned"], plan["rows"]), (80, 160), "2 frequencies x 2 ramps x 4 s / 0.2 s; two rows a reading")
        # 16 s of ramps, 4 settles and overheads, and for each frequency 1 s to Start A and (an even number of ramps ends at Start A) 1 s back.
        travel = 2 * 2 * (1.0 + app.LAKESHORE_SETPOINT_OVERHEAD_S)
        self.assertAlmostEqual(plan["estimate_s"], 16.0 + 4 * (0.7 + app.STFMR_LOCKIN_CONTINUOUS_OVERHEAD_S) + travel)
        self.assertAlmostEqual(plan["ramp_s"], 16.0 + travel)
        self.assertEqual(long_settle["start_settle_s"], 3.0, "Settle s when it is the longer")
        self.assertEqual(app.STFMR_LOCKIN_CONTINUOUS_SETTLE_TAUS, 0.001, "(this test's own value again)")

    def test_the_start_window_warns_of_a_lag_of_more_than_one_reading(self):
        warning = app.CombinedControlApp._stfmr_lockin_continuous_warning
        self.assertEqual(warning(None), "")
        self.assertEqual(warning(dict(lag_s=0.06, point_s=0.15, sweep_s=20.0, tau_s=0.03, rate_a_s=0.05)), "", "30 ms time constants at 0.05 A/s")
        self.assertEqual(warning(dict(lag_s=0.1, point_s=0.1, sweep_s=20.0, tau_s=0.05, rate_a_s=0.05)), "", "one reading late is not yet more than one")
        # The page's own 1 s time constants on a long sweep (-6 to 6 A at 0.05 A/s is 240 s): 2 s = 0.1 A late, whatever the sweep's length.
        text = warning(dict(lag_s=2.0, point_s=0.15, sweep_s=240.0, tau_s=1.0, rate_a_s=0.05))
        self.assertIn("Lock-in TC 1 s with Sweep 0.05 A/s: the signal follows the field about 2 s late (0.1 A, more than one reading)", text)
        self.assertIn("A shorter TC or a lower Sweep A/s avoids it.", text)
        # It is the start window's warning (the fifth argument), with the expected time.
        seen = []
        h = self.page()
        with mock.patch.object(app, "ask_scan_start", lambda parent, title, question, expected, warning="", **options: seen.append((expected, warning)) or False):
            h.start_stfmr_lockin_scan()
            h.stfmr_lockin_sweep_rate_var.set("0")
            h.start_stfmr_lockin_scan()
        self.assertTrue(seen[0][0].startswith("at least "))
        self.assertIn("Lock-in TC 1 s with Sweep 0.5 A/s", seen[0][1])
        self.assertEqual(seen[1][1], "", "the stepped scan has no such warning")
        self.assertEqual(h.fake.sent(), [])


class EndTests(Sweep):
    def test_stop_during_the_ramp_stops_the_supply_and_keeps_the_readings(self):
        h = self.page()
        h.gauss.each_read = self.once_sweeping(h, h.stfmr_lockin_stop_event.set)
        recorder = self.run_scan(h)
        self.error.assert_not_called()
        self.assertEqual(h.fake.sent(), ["RATE 2.0000", "SETI -1.000", "RATE 0.5000", "SETI 1.000", "STOP", "RATE 2.0000", "SETI 0.000"])
        self.assertLessEqual(abs(h.fake.current), 0.01)
        self.assertGreaterEqual(len(read_csv(recorder.csv_path)), 3)
        self.assertTrue(h.stfmr_lockin_status_var.get().startswith("Stopped; LS643 and RF zeroed;"), h.stfmr_lockin_status_var.get())
        history = events(recorder)
        self.assertEqual(history[-1]["outcome"], "stopped")
        self.assertNotIn("frequency_complete", [e["event"] for e in history])
        self.assertEqual([kind for kind, _thread in h.gauss.calls if kind in ("begin", "end")], ["begin", "end"], "the 475 is put back")
        self.assertIn(("rf_off",), h.stfmr_lockin_controllers["smb"].calls)

    def test_the_pages_stop_button_during_a_ramp_ends_the_scan_stopped_and_zeroed(self):
        # The page's own Stop (not the event alone): no timer is pending during a ramp, so the ramp's end must finish the scan.
        h = self.page(stop="5")
        pressed = []

        def each_turn():
            if not pressed and h.gauss.sweep >= 3:
                pressed.append(True)
                h.stop_stfmr_lockin_scan()
        recorder, _worker = self.run_async(h, each_turn)
        self.assertTrue(pressed)
        self.error.assert_not_called()
        self.assertEqual(h.fake.sent(), ["RATE 2.0000", "SETI -1.000", "RATE 0.5000", "SETI 1.000", "STOP", "RATE 2.0000", "SETI 0.000"])
        self.assertLessEqual(abs(h.fake.current), 0.01)
        self.assertFalse(h.stfmr_lockin_running)
        self.assertEqual(events(recorder)[-1]["outcome"], "stopped")
        self.assertGreaterEqual(len(read_csv(recorder.csv_path)), 3, "the readings taken are saved")
        self.assertFalse(self.sweeping(h), "the reading thread has ended")

    def test_a_failure_after_a_frequency_ends_the_scan_zeroed(self):
        # Whatever fails once the ramps are over (here the step to the next frequency) must not leave the scan "running" with
        # no job and the supply at the ramp's end, where Stop would do nothing.
        h = self.page()
        with mock.patch.object(app.CombinedControlApp, "_stfmr_lockin_next_pass", side_effect=RuntimeError("no next pass")):
            recorder = self.run_scan(h)
        self.assertIn("no next pass", self.error.call_args.args[1])
        self.assertFalse(h.stfmr_lockin_running)
        self.assertEqual(h.fake.sent()[-2:], ["RATE 2.0000", "SETI 0.000"])
        self.assertLessEqual(abs(h.fake.current), 0.01)
        self.assertEqual(events(recorder)[-1]["outcome"], "error")
        self.assertGreater(len(read_csv(recorder.csv_path)), 3, "the ramp's readings are saved")

    def test_a_plot_that_cannot_be_drawn_does_not_end_the_sweep(self):
        h = self.page(stop="5")

        def redraw():
            if h.stfmr_lockin_rows:                 # (the start's own, empty, redraw is not the sweep's)
                raise RuntimeError("no canvas")
        h._redraw_stfmr_lockin_plot = redraw
        recorder = self.run_scan(h)
        self.error.assert_not_called()
        history = events(recorder)
        self.assertEqual(history[-1]["outcome"], "completed")
        notes = [e["text"] for e in history if e["event"] == "note" and "plots could not be redrawn" in e["text"]]
        self.assertEqual(len(notes), 1, "said once")
        self.assertIn("no canvas", notes[0])
        self.assertIn("the readings are saved", notes[0])

    def test_a_reading_that_fails_as_stop_is_pressed_is_said(self):
        h = self.page(stop="5")

        def both():
            h.stfmr_lockin_stop_event.set()
            raise RuntimeError("the 475 did not answer")
        h.gauss.each_read = self.once_sweeping(h, both)
        recorder = self.run_scan(h)
        self.error.assert_not_called()
        history = events(recorder)
        self.assertEqual(history[-1]["outcome"], "stopped")
        self.assertTrue([e for e in history if e["event"] == "note" and "a reading also failed as the scan was stopped: the 475 did not answer" in e["text"]])

    def test_stop_while_the_lockin_settles_sends_no_ramp(self):
        h = self.page()
        with mock.patch.object(app, "STFMR_LOCKIN_CONTINUOUS_SETTLE_TAUS", 30.0):        # 30 s at the 1 s time constant
            threading.Timer(0.2, h.stfmr_lockin_stop_event.set).start()
            began = time.monotonic()
            recorder = self.run_scan(h)
        self.assertLess(time.monotonic() - began, 20.0, "the settle ends with the Stop")
        self.error.assert_not_called()
        self.assertEqual(h.fake.sent(), ["RATE 2.0000", "SETI -1.000", "SETI 0.000"], "to Start A, then to zero: no sweep")
        self.assertEqual(read_csv(recorder.csv_path), [])
        self.assertEqual(events(recorder)[-1]["outcome"], "stopped")
        self.assertEqual([kind for kind, _thread in h.gauss.calls if kind in ("begin", "end")], ["begin", "end"])

    def test_a_reading_that_fails_stops_the_ramp_and_fails_the_scan(self):
        h = self.page()

        def fail():
            raise RuntimeError("the 475 did not answer")
        h.gauss.each_read = self.once_sweeping(h, fail)
        recorder = self.run_scan(h)
        self.assertEqual(h.fake.sent(), ["RATE 2.0000", "SETI -1.000", "RATE 0.5000", "SETI 1.000", "STOP", "RATE 2.0000", "SETI 0.000"])
        self.assertLessEqual(abs(h.fake.current), 0.01)
        self.assertEqual(len(read_csv(recorder.csv_path)), h.gauss.reads - 1, "the readings before the failure are saved")
        self.assertGreaterEqual(h.gauss.reads, 3)
        self.assertEqual(h.stfmr_lockin_status_var.get(), "Failed: the 475 did not answer")
        self.assertIn("the 475 did not answer", self.error.call_args.args[1])
        self.assertEqual(events(recorder)[-1]["outcome"], "error")
        self.assertEqual([kind for kind, _thread in h.gauss.calls if kind in ("begin", "end")], ["begin", "end"])
        self.assertFalse(h.ls._stop_request.is_set(), "the end's zero cleared the stop")

    def test_an_sr830_out_of_lock_or_overloaded_fails_the_scan(self):
        h = self.page()
        sr830 = h.stfmr_lockin_controllers["830"]
        read = sr830.read_sample

        def read_sample(expected, **options):
            sample = read(expected, **options)
            if h.gauss.sweep >= 3:
                sample.update(measurement_valid=False, status=4)
            return sample
        sr830.read_sample = read_sample
        recorder = self.run_scan(h)
        self.assertIn("SR830 reference unlocked or input overload; the sweep stopped: REF=317.3 Hz, LIAS=4", self.error.call_args.args[1])
        self.assertIn("STOP", h.fake.sent())
        self.assertEqual(len(read_csv(recorder.csv_path)), h.gauss.reads - 1)
        self.assertLessEqual(abs(h.fake.current), 0.01)

    def test_a_475_whose_unit_changes_fails_the_scan(self):
        h = self.page()
        h.gauss.read_field_fast = mock.Mock(side_effect=RuntimeError("The Lake Shore 475's unit changed during the sweep (UNIT? 1 -> 2)"))
        recorder = self.run_scan(h)
        self.assertIn("unit changed during the sweep", self.error.call_args.args[1])
        self.assertEqual(read_csv(recorder.csv_path), [])
        self.assertLessEqual(abs(h.fake.current), 0.01)

    def test_a_475_that_cannot_be_set_fails_before_any_ramp_and_is_still_put_back(self):
        h = self.page()
        h.gauss.begin_fast_reading = mock.Mock(side_effect=RuntimeError("Lake Shore 475 RDGMODE? read back (1, 3, 1, 1, 1) after RDGMODE (1, 2, 1, 1, 1)"))
        h.gauss.end_fast_reading = mock.Mock()
        recorder = self.run_scan(h)
        self.assertIn("RDGMODE? read back", self.error.call_args.args[1])
        self.assertEqual(h.fake.sent(), ["RATE 2.0000", "SETI -1.000", "SETI 0.000"], "no sweep")
        h.gauss.end_fast_reading.assert_called_once()
        self.assertEqual(events(recorder)[-1]["outcome"], "error")

    def test_a_475_that_cannot_be_put_back_is_said_and_the_scan_goes_on(self):
        h = self.page(stop="5")
        notes = []
        h.append_log = notes.append
        h.gauss.end_fast_reading = mock.Mock(side_effect=RuntimeError("VI_ERROR_TMO"))
        recorder = self.run_scan(h)
        self.error.assert_not_called()
        self.assertEqual(events(recorder)[-1]["outcome"], "completed")
        self.assertTrue([text for text in notes if "reading mode was NOT set back (VI_ERROR_TMO): check its resolution" in text], notes)

    def test_a_ramp_that_ends_in_compliance_fails_the_scan_with_its_readings_saved(self):
        h = self.page()

        def trip(supply):
            if supply.rate == 0.5 and supply.current > 0.0:
                supply.compliance = True
        h.fake.on_advance = trip
        recorder = self.run_scan(h)
        self.assertIn("in compliance", self.error.call_args.args[1])
        self.assertEqual(h.fake.sent()[-3:], ["STOP", "RATE 2.0000", "SETI 0.000"])
        self.assertTrue(h.stfmr_lockin_status_var.get().startswith("Failed:"))
        self.assertGreaterEqual(len(read_csv(recorder.csv_path)), 1)

    def test_readings_that_do_not_end_fail_the_scan_and_send_no_late_stop(self):
        h = self.page()
        release = threading.Event()

        def block():
            release.wait(30.0)
            raise RuntimeError("the 475 timed out")
        h.gauss.each_read = self.once_sweeping(h, block)
        with mock.patch.object(app, "STFMR_FMR_CONTINUOUS_JOIN_S", 0.05):
            self.run_scan(h)
        self.assertTrue(h.stfmr_lockin_status_var.get().startswith("Failed: the 475 / lock-in readings did not end"), h.stfmr_lockin_status_var.get())
        self.assertLessEqual(abs(h.fake.current), 0.01)
        self.assertFalse(h.ls._stop_request.is_set())
        readers = [thread for thread in threading.enumerate() if thread.name == "stfmr-lockin-continuous"]
        release.set()
        for thread in readers:
            thread.join(30.0)
        self.assertFalse(h.ls._stop_request.is_set(), "the reading that failed after its scan ended stops nothing")

    def test_the_window_takes_the_readings_while_the_ramp_goes_on(self):
        h = self.page(stop="5")
        during = []

        def each_turn():
            recorder = h.stfmr_lockin_recorder
            if recorder is not None and self.sweeping(h) and h.stfmr_lockin_rows and abs(h.fake.current - h.fake.setpoint) > 0.05:
                during.append((len(h.stfmr_lockin_rows), len(read_csv(recorder.csv_path))))
        with mock.patch.object(app, "STFMR_FMR_CONTINUOUS_DRAIN_BUDGET_S", 0.0):     # one row a turn: a slow disk
            recorder, worker = self.run_async(h, each_turn)
        self.error.assert_not_called()
        self.assertTrue(during, "rows were taken while a ramp was still going")
        self.assertTrue(all(shown == saved for shown, saved in during), "what the plot has is in the file")
        self.assertLess(during[0][0], len(h.stfmr_lockin_rows))
        self.assertEqual(h.fake.page_threads(), {worker})
        rows = read_csv(recorder.csv_path)
        self.assertEqual([row["index"] for row in rows], [str(n) for n in range(1, len(rows) + 1)], "no row twice, none lost")
        self.assertFalse(h.root.pending, "no timer is left after the end")

    def test_a_row_that_cannot_be_saved_during_the_ramp_stops_it_and_fails_the_scan(self):
        h = self.page(stop="5")
        write, written = app.ScanRunRecorder.append_row, []

        def append_row(recorder, row):
            if len(written) >= 3:
                raise OSError("disk full")
            written.append(row)
            write(recorder, row)
        with mock.patch.object(app.ScanRunRecorder, "append_row", append_row):
            recorder, _worker = self.run_async(h)
        self.assertEqual(h.fake.sent(), ["RATE 2.0000", "SETI -1.000", "RATE 0.5000", "SETI 1.000", "STOP", "RATE 2.0000", "SETI 0.000"])
        self.assertLessEqual(abs(h.fake.current), 0.01)
        self.assertEqual(h.stfmr_lockin_status_var.get(), "Failed: disk full")
        self.assertEqual(len(read_csv(recorder.csv_path)), 3)
        self.assertEqual(len(h.stfmr_lockin_rows), 3, "a row that is not in the file is not in the plot either")
        self.assertIn("disk full", self.error.call_args.args[1])


class RangeTests(Sweep):
    def test_an_sr830_range_change_is_not_saved_and_is_written_on_the_next_row(self):
        h = self.page(stop="5")
        h.stfmr_lockin_sr830_time_constant_var.set("10 ms")            # readings of 5 x 10 ms, at least 0.1 s, are left out
        sr830 = h.stfmr_lockin_controllers["830"]

        before = []

        def each_read():
            time.sleep(0.02)
            if h.gauss.sweep == 3:
                sr830.retry_next = True
                before.append(h.gauss.reads - 1)
        h.gauss.each_read = each_read
        recorder = self.run_scan(h)
        self.error.assert_not_called()
        rows = read_csv(recorder.csv_path)
        marked = [n for n, row in enumerate(rows) if row["sr830_auto_range_action"]]
        self.assertEqual(marked, before, "the readings before it are rows; the action is on the first row saved after it")
        at = marked[0]
        self.assertEqual(rows[at]["sr830_auto_range_action"], "15 -> 16")
        self.assertGreaterEqual(float(rows[at]["elapsed_s"]) - float(rows[at - 1]["elapsed_s"]), 0.1)
        self.assertEqual([row["point_in_loop"] for row in rows], [str(n) for n in range(1, len(rows) + 1)])
        self.assertLess(len(rows), h.gauss.reads, "the reading that changed the range and those of the wait are not rows")
        changes = [e for e in events(recorder) if e["event"] == "sr830_autorange"]
        self.assertEqual([(e["action"], e["loop"], e["not_saved_for_s"]) for e in changes], [("15 -> 16", 1, 0.1)])

    def mfli_page(self, high_from=3, **options):
        h = self.page(meter="MFLI", stop="5", **options)
        h.stfmr_lockin_mfli_timeconstant_var.set("0.001")               # readings of 10 x 1 ms, at least 0.2 s, are left out
        mfli = h.stfmr_lockin_mfli_controller
        read = mfli.read_mfli

        def read_mfli(expected):
            sample = read(expected)
            if h.gauss.sweep >= high_from and mfli.mfli_config["input_range_v"] < 1.0:
                if not self.before:
                    self.before.append(h.gauss.reads - 1)
                sample.update(input_utilization=0.95, input_extrema_valid=True)
            return sample
        self.before = []
        mfli.read_mfli = read_mfli
        h.gauss.each_read = lambda: time.sleep(0.03)
        return h, mfli

    def test_an_mfli_near_full_scale_is_ranged_up_and_the_wait_is_not_saved(self):
        h, mfli = self.mfli_page()
        run = mfli._run_mfli_autorange

        def autorange(reason):
            text = run(reason)
            if reason != "STFMR frequency start":
                mfli.mfli_config["input_range_v"] = 1.0
            return text
        mfli._run_mfli_autorange = autorange
        recorder = self.run_scan(h)
        self.error.assert_not_called()
        self.assertEqual([call[1] for call in mfli.calls if call[0] == "autorange"], ["STFMR frequency start", "overload/high"])
        rows = read_csv(recorder.csv_path)
        marked = [n for n, row in enumerate(rows) if row["mfli_auto_range_action"]]
        self.assertEqual(marked, self.before)
        at = marked[0]
        self.assertIn("(overload/high)", rows[at]["mfli_auto_range_action"])
        self.assertEqual((rows[at - 1]["mfli_input_range_v"], rows[at]["mfli_input_range_v"]), ("0.1", "1.0"))
        self.assertGreaterEqual(float(rows[at]["elapsed_s"]) - float(rows[at - 1]["elapsed_s"]), 0.2)
        changes = [e for e in events(recorder) if e["event"] == "mfli_autorange"]
        self.assertEqual([e.get("not_saved_for_s") for e in changes], [None, 0.2])
        self.assertEqual((changes[1]["input_range_before_v"], changes[1]["input_range_after_v"]), (0.1, 1.0))

    def test_an_mfli_that_stays_near_full_scale_fails_after_three_range_changes(self):
        h, mfli = self.mfli_page()
        h.gauss.each_read = lambda: time.sleep(0.09)
        recorder = self.run_scan(h)
        self.assertIn("MFLI auto-range ran 3 times in the ramps of 5 GHz and the input is still overloaded or near full scale", self.error.call_args.args[1])
        self.assertEqual([call[1] for call in mfli.calls if call[0] == "autorange"], ["STFMR frequency start"] + ["overload/high"] * 3)
        self.assertIn("STOP", h.fake.sent())
        self.assertLessEqual(abs(h.fake.current), 0.01)
        self.assertEqual(events(recorder)[-1]["outcome"], "error")

    def test_with_the_mfli_autorange_off_an_overload_is_saved_and_flagged(self):
        h, mfli = self.mfli_page()
        h.stfmr_lockin_mfli_auto_range_var.set(False)
        read = mfli.read_mfli

        def read_mfli(expected):
            sample = read(expected)
            sample["input_overload"] = h.gauss.sweep >= 3
            if sample["input_overload"] and not clean:
                clean.append(h.gauss.reads - 1)
            return sample
        clean = []
        mfli.read_mfli = read_mfli
        recorder = self.run_scan(h)
        self.error.assert_not_called()
        self.assertFalse([call for call in mfli.calls if call[0] == "autorange"])
        flags = [row["mfli_input_overload"] for row in read_csv(recorder.csv_path)]
        self.assertEqual(set(flags[:clean[0]]), {"False"})
        self.assertEqual(set(flags[clean[0]:]), {"True"})

    def test_in_a_dual_sweep_an_mfli_overload_with_autorange_off_fails_the_scan(self):
        h = self.page(meter="MFLI + SR830", stop="5")
        h.stfmr_lockin_mfli_auto_range_var.set(False)
        mfli = h.stfmr_lockin_mfli_controller
        read = mfli.read_mfli

        def read_mfli(expected):
            sample = read(expected)
            sample["input_overload"] = h.gauss.sweep >= 3
            return sample
        mfli.read_mfli = read_mfli
        recorder = self.run_scan(h)
        self.assertIn("MFLI reference unlocked or overloaded in a dual-meter sweep", self.error.call_args.args[1])
        self.assertEqual(len(read_csv(recorder.csv_path)), 2 * (h.gauss.reads - 1), "the readings before it, two rows each")


class ReadingLoopTests(unittest.TestCase):
    def test_it_reads_until_the_ramp_has_ended_and_once_more(self):
        done, taken = threading.Event(), []

        def read():
            if len(taken) == 3:
                done.set()                  # the ramp ends during the fourth reading
            taken.append(len(taken) + 1)
        self.assertEqual(app.stfmr_read_every(read, done, 0.0), 5)
        self.assertEqual(taken, [1, 2, 3, 4, 5])

    def test_a_ramp_already_over_still_gets_its_one_reading(self):
        done, taken = threading.Event(), []
        done.set()
        self.assertEqual(app.stfmr_read_every(lambda: taken.append("end"), done, 10.0), 1)
        self.assertEqual(taken, ["end"])

    def test_readings_start_one_interval_apart_and_the_wait_ends_with_the_ramp(self):
        done, taken = threading.Event(), []
        timer = threading.Timer(0.35, done.set)
        timer.start()

        def read():
            taken.append(time.monotonic())
            time.sleep(0.03)
        began = time.monotonic()
        app.stfmr_read_every(read, done, 0.1)
        self.assertLess(time.monotonic() - began, 5.0)
        self.assertIn(len(taken), (4, 5), "0, 0.1, 0.2, 0.3 s and the one after the end")
        gaps = [b - a for a, b in zip(taken, taken[1:-1])]
        self.assertTrue(all(0.09 <= gap <= 0.2 for gap in gaps), gaps)

    def test_a_reading_longer_than_the_interval_is_followed_at_once(self):
        done, taken = threading.Event(), []

        def read():
            taken.append(time.monotonic())
            time.sleep(0.05)
            if len(taken) == 3:
                done.set()
        began = time.monotonic()
        self.assertEqual(app.stfmr_read_every(read, done, 0.01), 4)
        self.assertLess(time.monotonic() - began, 1.0)

    def test_a_failed_reading_is_the_callers(self):
        with self.assertRaisesRegex(RuntimeError, "no answer"):
            app.stfmr_read_every(mock.Mock(side_effect=RuntimeError("no answer")), threading.Event(), 0.0)


class CurrentTests(unittest.TestCase):
    def test_a_rows_current_is_on_the_line_between_the_supplys_readings_around_it(self):
        polls = [(10.0, -1.0), (10.1, -1.0), (10.6, -0.75), (11.1, -0.5)]
        at = app.stfmr_current_at
        self.assertEqual(at(polls, 9.0), -1.0, "before the first reading: that reading")
        self.assertEqual(at(polls, 10.05), -1.0)
        self.assertAlmostEqual(at(polls, 10.35), -0.875)
        self.assertAlmostEqual(at(polls, 10.6), -0.75)
        self.assertAlmostEqual(at(polls, 11.0), -0.55)
        self.assertEqual(at(polls, 12.0), -0.5, "after the last reading: the last")
        self.assertEqual(at([(5.0, 0.25)], 7.0), 0.25)
        self.assertEqual(at([(5.0, 0.25), (5.0, 0.5)], 5.0), 0.25, "two readings of one moment: no division by the zero between them")
        self.assertTrue(math.isnan(at([(5.0, math.nan), (6.0, 1.0)], 5.5)), "a current that was never read is not made up")


class TimingTests(Sweep):
    def test_the_supplys_current_counts_at_the_time_rdgi_was_answered(self):
        # The ramp's check asks RDGI?, RDGV?, OPST? and ERST? and only then hands its reading on: 0.3 s later on the bench.
        # A row's current is taken from these readings by their times, so the time must be the RDGI?'s.
        h = self.page(stop="5")
        fake, ls, answered, handed_on, used = h.fake, h.ls, [], [], []
        query, update, at = fake.query, ls._update_reading, app.stfmr_current_at

        def slow_query(command):
            reply = query(command)
            if command == "RDGI?":
                answered.append(time.monotonic())
            elif command == "RDGV?" and self.sweeping(h):
                self.assertGreaterEqual(ls.current_read_at, answered[-1], "stamped before the next question is asked")
                time.sleep(0.01)                      # the bench's other questions take time
            return reply

        def update_reading(*values):
            handed_on.append((ls.__dict__.get("current_read_at"), time.monotonic()))
            return update(*values)

        def current_at(polls, when):
            used.append(list(polls))
            return at(polls, when)
        fake.query, ls._update_reading = slow_query, update_reading
        with mock.patch.object(app, "stfmr_current_at", current_at):
            self.run_scan(h)
        self.error.assert_not_called()
        stamps = {stamp for stamp, _now in handed_on}
        late = [now - stamp for stamp, now in handed_on if stamp is not None]
        self.assertTrue(used and late)
        times = {moment for polls in used for moment, _current in polls[1:]}
        self.assertTrue(times, "the ramp's own readings of the supply were used")
        self.assertLessEqual(times, stamps, "each of the supply's readings counts at the time its RDGI? was answered")
        self.assertGreaterEqual(max(late), 0.009, "(the hand-over is later than that, as on the bench)")
        for stamp in times:
            self.assertTrue(any(0.0 <= stamp - moment < 0.005 for moment in answered), "right after the answer")

    def test_a_475_whose_resolution_was_just_changed_gets_half_a_second_before_the_first_ramp(self):
        waits, wait = [], threading.Event.wait

        def spy(event, timeout=None):
            waits.append(timeout)
            return wait(event, timeout)
        for changed, expected in ((True, 2), (False, 0)):
            with self.subTest(changed=changed):
                h = self.page(loop=2)
                if changed:
                    h.gauss.fast_restore_mode = (1, 3, 1, 1, 1)      # what the real controller keeps while its setting is changed
                del waits[:]
                with mock.patch.object(app, "GAUSS475_MODE_SETTLE_S", 0.0371), mock.patch.object(threading.Event, "wait", spy):
                    self.run_scan(h)
                self.error.assert_not_called()
                self.assertEqual(waits.count(0.0371), expected, "before the first ramp of each of the two frequencies, not before the second ramp")
        self.assertEqual(app.GAUSS475_MODE_SETTLE_S, 0.5)

    def test_in_a_sweep_the_sr830s_range_is_never_lowered_also_not_before_a_frequency(self):
        # The stepped scan's reading before each frequency may lower SENS; in a sweep that range would be raised again at
        # the line, in the ramp, with a gap there.
        for sweep, lowering in (("0.5", False), ("0", True)):
            with self.subTest(sweep=sweep):
                h = self.page(sweep=sweep, stop="7")
                sr830, asked = h.stfmr_lockin_controllers["830"], []
                read = sr830.read_sample

                options_seen = []

                def read_sample(expected, **options):
                    asked.append(options.get("allow_down", True))
                    options_seen.append(dict(options))
                    return read(expected, **options)
                sr830.read_sample = read_sample
                self.run_scan(h)
                self.error.assert_not_called()
                self.assertGreater(len(asked), 3)
                self.assertEqual(any(asked), lowering, "three frequencies, each with its reading before the first point")
                if lowering:
                    self.assertIn({}, options_seen, "the stepped scan's reading before a frequency is asked for as it always was")


class Meter:
    """A 475 session: records what it is sent, in order, with how it was asked."""

    def __init__(self, mode="1,3,1,1,1", unit="1", field="+000.213E+03", accepts=True):
        self.commands, self.mode, self.unit, self.field, self.accepts = [], mode, unit, field, accepts
        self.query_delay = 0.05

    def write(self, command):
        self.commands.append(("write", command))
        if command.startswith("RDGMODE ") and self.accepts:
            self.mode = command.split(" ", 1)[1]

    def read(self):
        self.commands.append(("read",))
        return self.field + "\r\n"

    def query(self, command):
        self.commands.append(("query", command))
        return {"RDGMODE?": self.mode, "UNIT?": self.unit, "RDGFIELD?": self.field}[command]


class Gauss475Tests(unittest.TestCase):
    def meter(self, resource="GPIB0::12::INSTR", **options):
        controller = app.STFMRGauss475Controller(lambda _text: None)
        controller.instrument, controller.resource_name = Meter(**options), resource
        return controller, controller.instrument

    def test_the_settings(self):
        self.assertEqual((app.GAUSS475_FAST_DC_RESOLUTION, app.GAUSS475_UNIT_CHECK_S), (2, 1.0), "4 3/4 digits: 10 Hz, 30 readings a second")
        self.assertEqual((app.GAUSS475_FAST_TIME_CONSTANT_S, app.GAUSS475_MODE_SETTLE_S), (0.1, 0.5), "its time constant there; five of them after a change")

    def test_five_and_three_quarter_digits_are_set_to_four_and_three_quarters_and_put_back(self):
        controller, fake = self.meter(mode="1,3,2,1,3")
        note = controller.begin_fast_reading()
        self.assertEqual(fake.commands, [("query", "RDGMODE?"), ("write", "RDGMODE 1,2,2,1,3"), ("query", "RDGMODE?")])
        self.assertEqual(note, "RDGMODE 1,3,2,1,3: DC resolution set to 2 (4 3/4 digits, 10 Hz) for the sweep")
        self.assertEqual(controller.fast_restore_mode, (1, 3, 2, 1, 3))
        del fake.commands[:]
        controller.end_fast_reading()
        self.assertEqual(fake.commands, [("write", "RDGMODE 1,3,2,1,3"), ("query", "RDGMODE?")], "the other four fields as they were")
        self.assertIsNone(controller.fast_restore_mode)
        del fake.commands[:]
        controller.end_fast_reading()
        self.assertEqual(fake.commands, [], "put back once")

    def test_a_475_already_fast_or_not_in_dc_mode_is_sent_nothing(self):
        for mode, said in (("1,2,1,1,1", ""), ("1,1,1,1,1", ""), ("2,3,1,1,1", "RDGMODE 2,3,1,1,1: not in DC mode, left as it is"),
                           ("3,3,1,2,1", "RDGMODE 3,3,1,2,1: not in DC mode, left as it is")):
            with self.subTest(mode=mode):
                controller, fake = self.meter(mode=mode)
                self.assertEqual(controller.begin_fast_reading(), said)
                controller.end_fast_reading()
                self.assertEqual(fake.commands, [("query", "RDGMODE?")])

    def test_a_second_begin_keeps_the_first_setting_to_put_back(self):
        controller, fake = self.meter()
        controller.begin_fast_reading()
        fake.mode = "1,3,1,1,1"             # changed back at the front panel between two sweeps
        controller.begin_fast_reading()
        self.assertEqual(controller.fast_restore_mode, (1, 3, 1, 1, 1))
        controller.end_fast_reading()
        self.assertEqual(fake.mode, "1,3,1,1,1")

    def test_a_setting_that_does_not_read_back_or_a_reply_that_is_not_five_numbers_is_an_error(self):
        controller, fake = self.meter(accepts=False)
        with self.assertRaisesRegex(RuntimeError, r"RDGMODE\? read back \(1, 3, 1, 1, 1\) after RDGMODE \(1, 2, 1, 1, 1\)"):
            controller.begin_fast_reading()
        self.assertEqual(controller.fast_restore_mode, (1, 3, 1, 1, 1), "what to put back is kept from before the 475 was written to")
        controller.end_fast_reading()
        self.assertEqual((fake.mode, controller.fast_restore_mode), ("1,3,1,1,1", None))
        for reply in ("1,3,1", "", "a,b,c,d,e"):
            controller, fake = self.meter(mode=reply)
            with self.assertRaisesRegex(RuntimeError, "RDGMODE\\? answered .* not its five settings"):
                controller.begin_fast_reading()
        controller, fake = self.meter()
        controller.instrument = None
        with self.assertRaisesRegex(RuntimeError, "Lake Shore 475 is not connected"):
            controller.begin_fast_reading()
        controller.end_fast_reading()

    def test_a_475_that_took_the_setting_but_did_not_answer_the_read_back_is_still_put_back(self):
        # Else it would stay at 4 3/4 digits for good: the next sweep would find it "already fast" and say nothing.
        controller, fake = self.meter()
        with mock.patch.object(controller, "read_mode", side_effect=[(1, 3, 1, 1, 1), RuntimeError("VI_ERROR_TMO")]):
            with self.assertRaisesRegex(RuntimeError, "VI_ERROR_TMO"):
                controller.begin_fast_reading()
        self.assertEqual(fake.mode, "1,2,1,1,1", "the 475 did take it")
        self.assertEqual(controller.fast_restore_mode, (1, 3, 1, 1, 1))
        controller.end_fast_reading()               # the sweep's own end, or the disconnect
        self.assertEqual((fake.mode, controller.fast_restore_mode), ("1,3,1,1,1", None))

    def test_answers_that_are_out_of_step_with_the_questions_are_an_error_not_a_field(self):
        # After a reading that timed out, a late answer can be read as the answer to the next question.
        controller, fake = self.meter(unit="+000.213E+03")
        with self.assertRaisesRegex(RuntimeError, r"answered '\+000\.213E\+03' to UNIT\?, not a unit \(1 to 4\): its answers are out of step"):
            controller.read_field_fast()
        for reply in ("1", "1,2,1,1,1"):
            controller, fake = self.meter(field=reply)
            with self.assertRaises((RuntimeError, ValueError)) as caught:
                controller.read_field_fast()
            if reply == "1":
                self.assertRegex(str(caught.exception), r"answered '1' to RDGFIELD\?, not a field: its answers are out of step")

    def test_after_a_reading_that_failed_the_unit_is_asked_again_first(self):
        controller, fake = self.meter()
        controller.read_field_fast()
        read, fails = fake.read, [TimeoutError("VI_ERROR_TMO")]

        def failing_read():
            if fails:
                fake.commands.append(("read",))
                raise fails.pop()
            return read()
        fake.read = failing_read
        with self.assertRaises(TimeoutError):
            controller.read_field_fast()
        del fake.commands[:]
        fake.unit = "+000.213E+03"                  # the late answer, read as the unit's
        with self.assertRaisesRegex(RuntimeError, "out of step"):
            controller.read_field_fast()
        self.assertEqual(fake.commands, [("query", "UNIT?")], "caught at the unit's question: no field is taken from a 475 one answer behind")
        fake.unit = "1"
        self.assertEqual(controller.read_field_fast()["field"], 213.0)

    def test_a_reading_is_the_field_alone_with_no_wait_before_the_answer_on_gpib(self):
        # The lab's LabVIEW program: VISA Write "RDGFIELD?", VISA Read, answered in 6 ms (NI I/O Trace, 2026-12-01).
        controller, fake = self.meter()
        first = controller.read_field_fast()
        self.assertEqual(first, {"field": 213.0, "unit_code": 1, "unit": "G"})
        self.assertEqual(fake.commands, [("query", "UNIT?"), ("write", "RDGFIELD?"), ("read",)])
        del fake.commands[:]
        for _ in range(5):
            controller.read_field_fast()
        self.assertEqual(fake.commands, [("write", "RDGFIELD?"), ("read",)] * 5, "the unit is not asked again within a second")
        self.assertEqual(app.STFMRGauss475Controller.value_in_gauss(first), 213.0)

    def test_on_another_bus_the_reading_is_a_query(self):
        controller, fake = self.meter(resource="ASRL7::INSTR")
        controller.read_field_fast()
        self.assertEqual(fake.commands, [("query", "UNIT?"), ("query", "RDGFIELD?")])

    def test_the_unit_is_asked_again_after_a_second_and_at_the_end_of_a_ramp(self):
        controller, fake = self.meter(unit="2", field="+0.02130E+00")
        with mock.patch.object(app.time, "monotonic", return_value=100.0):
            self.assertEqual(controller.read_field_fast(), {"field": 0.0213, "unit_code": 2, "unit": "T"})
        with mock.patch.object(app.time, "monotonic", return_value=100.9):
            controller.read_field_fast()
        with mock.patch.object(app.time, "monotonic", return_value=101.0):
            controller.read_field_fast()
        with mock.patch.object(app.time, "monotonic", return_value=101.1):
            controller.read_field_fast(check_unit=True)
        self.assertEqual([command for command in fake.commands if command == ("query", "UNIT?")].__len__(), 3)

    def test_a_unit_that_changes_during_a_sweep_is_an_error(self):
        controller, fake = self.meter()
        controller.read_field_fast()
        fake.unit = "2"
        with self.assertRaisesRegex(RuntimeError, r"unit changed during the sweep \(UNIT\? 1 -> 2\)"):
            controller.read_field_fast(check_unit=True)
        # A new sweep starts with the unit it finds.
        controller.begin_fast_reading()
        self.assertEqual(controller.read_field_fast()["unit"], "T")

    def test_a_reading_that_is_not_a_number_is_refused(self):
        controller, fake = self.meter(field="+9.999E+999")
        with self.assertRaisesRegex(RuntimeError, "non-finite"):
            controller.read_field_fast()
        controller, fake = self.meter(field="nan")
        with self.assertRaisesRegex(RuntimeError, "not a field"):
            controller.read_field_fast()
        controller.instrument = None
        with self.assertRaisesRegex(RuntimeError, "Lake Shore 475 is not connected"):
            controller.read_field_fast()

    def test_the_stepped_reading_is_as_it_was(self):
        controller, fake = self.meter()
        self.assertEqual(controller.read_field(), {"field": 213.0, "unit_code": 1, "unit": "G"})
        self.assertEqual(fake.commands, [("query", "RDGFIELD?"), ("query", "UNIT?")])

    def test_a_disconnect_puts_the_setting_back_first(self):
        controller, fake = self.meter()
        controller.begin_fast_reading()
        del fake.commands[:]
        with mock.patch.object(app.SafeVisaIdentityController, "disconnect") as base:
            controller.disconnect()
        self.assertEqual(fake.commands, [("write", "RDGMODE 1,3,1,1,1"), ("query", "RDGMODE?")])
        base.assert_called_once()
        # One that fails to be put back is said, and the disconnect still happens.
        said = []
        controller = app.STFMRGauss475Controller(said.append)
        controller.instrument, controller.resource_name = Meter(accepts=False), "GPIB0::12::INSTR"
        controller.fast_restore_mode = (1, 3, 1, 1, 1)
        controller.instrument.mode = "1,2,1,1,1"
        with mock.patch.object(app.SafeVisaIdentityController, "disconnect") as base:
            controller.disconnect()
        base.assert_called_once()
        self.assertTrue(said and "its reading mode was not set back before the disconnect" in said[0], said)


class PlotAndBoxTests(unittest.TestCase):
    def test_the_box_is_beside_the_start_button_and_starts_at_0(self):
        source = open(app.__file__, encoding="utf-8").read()
        self.assertIn('self.stfmr_lockin_sweep_rate_var = tk.StringVar(value="0")', source)
        self.assertIn('ttk.Label(button_row, text="Sweep A/s (0 = stepped):")', source)
        self.assertIn("ttk.Entry(button_row, textvariable=self.stfmr_lockin_sweep_rate_var, width=7)", source)
        self.assertLess(source.index("self.stfmr_lockin_save_button.pack("), source.index('text="Sweep A/s (0 = stepped):")'))
        self.assertIn('self.stfmr_lockin_parameter_inputs.append((sweep_rate_entry, "normal"))', source)

    def test_the_numbers(self):
        self.assertEqual((app.STFMR_LOCKIN_CONTINUOUS_SETTLE_TAUS, app.STFMR_LOCKIN_CONTINUOUS_LAG_TAUS), (7.0, 2.0),
                         "12 dB/oct: 99 % after 7 time constants; a ramp is followed 2 time constants late")
        self.assertEqual(app.STFMR_LOCKIN_CONTINUOUS_POINT_S, {"MFLI": 0.1, "SR830": 0.15, "MFLI + SR830": 0.2})
        self.assertEqual(app.STFMR_LOCKIN_SAMPLE_INTERVAL_S, 0.1)

    def draw(self, count, continuous=True):
        obj = app.CombinedControlApp.__new__(app.CombinedControlApp)
        obj.stfmr_lockin_continuous = dict(error=None) if continuous else None
        canvas = obj.stfmr_lockin_canvas = mock.Mock()
        canvas.winfo_width.return_value, canvas.winfo_height.return_value = 900, 400
        obj.stfmr_lockin_meter_var, obj.stfmr_lockin_selected_meter = Variable("SR830"), "SR830"
        obj.stfmr_lockin_frequencies_ghz = [5.0]
        obj.stfmr_lockin_rows = [dict(meter="SR830", loop=1, field_g=float(n), microwave_frequency_ghz=5.0, modulation_frequency_hz=317.3,
                                      microwave_power_dbm=10.0, stage_angle_deg="", voltage_v=1e-6 + 1e-9 * n, x_v=1e-6, y_v=1e-6, phase_deg=45.0,
                                      current_a=0.001 * n) for n in range(count)]
        obj._redraw_stfmr_lockin_plot()
        return canvas

    def test_a_long_sweep_is_drawn_as_its_line_alone(self):
        limit = app.STFMR_FMR_PLOT_MARKER_POINTS
        self.assertEqual(self.draw(limit).create_oval.call_count, limit)
        self.assertEqual(self.draw(limit + 1).create_oval.call_count, 0)

    def test_a_stepped_scan_keeps_every_marker(self):
        count = app.STFMR_FMR_PLOT_MARKER_POINTS + 50
        self.assertEqual(self.draw(count, continuous=False).create_oval.call_count, count)


if __name__ == "__main__":
    unittest.main()
