"""The FMR page's continuous field sweep (user, 2026-12-01, with an NI I/O
Trace of the lab's LabVIEW FMR program: "make the Transport_FMR measure like
the labview pls. the field sweep should be very fast").

With the LS648 chosen and a rate above 0 in "Sweep A/s", a frequency is one
ramp of the supply from Start A to Stop A at that rate, while a second thread
reads the freely sweeping PNA (Re, Im; the dB value worked out from them) and
the 475 about 25 times a second (twelve, as the LabVIEW program, until
2026-12-09: "make it suitable for fast FMR").  The magnet supply is sent
nothing new: both ramps are the controller's ramp_to on the page's one worker.
For a sweep the 475 is set from 5 3/4 to 4 3/4 digits and put back, and asked
for the field alone (test_stfmr_continuous_sweep has the 475's own tests).

test_lakeshore_pages' FMR harness: the real scan methods on a bare page, the
real LS648 controller on FakeLS64x (its ramp on a virtual clock), a real
one-thread worker, a stand-in PNA and a 475 that reads 300 G per ampere of the
supply's output.  No VISA session, no window."""
import inspect
import math
import queue
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest import mock

import test_fmr_scan_run as fmr_run
from test_lakeshore_magnet_supply import connected_supply
from test_lakeshore_pages import WorkerExecutor, setUpModule, tearDownModule     # noqa: F401 (the harness's module set-up)
from test_ppms_motor_debug import app



class Pna(fmr_run.Pna):
    """The stand-in PNA with the three calls of the continuous sweep."""
    each_read = None                # run inside every reading
    sweeping = False                # between start_continuous and hold
    sweep_time_s = 0.002

    def start_continuous(self, selected):
        self.log.append(("pna", "continuous"))
        self.sweeping = True
        return {"if_bandwidth_hz": 1000.0, "sweep_time_s": self.sweep_time_s}

    def read_continuous(self, selected):
        self.reads += 1
        self.log.append(("pna", "read", self.reads, threading.get_ident()))
        if self.each_read is not None:
            self.each_read()
        return {name: (-20.0 - self.reads, 0.01 * self.reads, -0.02 * self.reads) for name in selected}

    def hold(self):
        self.sweeping = False
        self.log.append(("pna", "hold"))


class ContinuousSweep(fmr_run.FmrRun):
    def make_ls(self, sweep="0.2", rate=5.0, lakeshore=True, **fake_options):
        a = self.make()
        a.stfmr_executor = WorkerExecutor(self, "stfmr-control")
        app._INSTRUMENT_LEASES.clear()
        controller, fake = connected_supply("648", owner="FMR", **fake_options)[:2]
        self.addCleanup(app._INSTRUMENT_LEASES.clear)
        a.stfmr_controllers["lakeshore"] = controller
        if lakeshore:
            a.stfmr_magnet_choice = "LS648"
        a.stfmr_magnet_rate_a_s = rate
        a.stfmr_magnet_rate_var = fmr_run.Var(f"{rate:g}")
        a.stfmr_fmr_sweep_rate_var = fmr_run.Var(sweep)
        a.stfmr_closed = False
        pna = a.stfmr_controllers["vna"] = Pna(a.log)
        # The supply's clock is virtual and the reading thread's is real: during a sweep each of the supply's waits
        # lasts until one more reading was taken (or 50 ms, when the readings have ended), on any machine.
        virtual = controller.sleep

        self.turns = None               # run_async counts its loop's turns here

        def sleep(seconds):
            virtual(seconds)
            target, turn, until = pna.reads + 1, self.turns, time.monotonic() + 0.05
            while pna.sweeping and (pna.reads < target or self.turns == turn is not None) and time.monotonic() < until:
                time.sleep(0.0005)
        controller.sleep = sleep
        patcher = mock.patch.object(app, "STFMR_FMR_CONTINUOUS_WAIT_S", 0.001)
        patcher.start()
        self.addCleanup(patcher.stop)

        class Gauss:
            connected = True

            def read_field(self):
                a.log.append(("475", "read_field"))
                return {"field": 300.0 * fake.current, "unit_code": 1, "unit": "G"}

            def begin_fast_reading(self):
                a.log.append(("475", "begin", len(fake.commands)))
                return "RDGMODE 1,3,1,1,1: DC resolution set to 2 (4 3/4 digits, 10 Hz) for the sweep"

            def end_fast_reading(self):
                a.log.append(("475", "end", len(fake.commands)))

            def read_field_fast(self, check_unit=False):
                a.log.append(("475", "unit" if check_unit else "fast", threading.get_ident()))
                return {"field": 300.0 * fake.current, "unit_code": 1, "unit": "G"}

        a.stfmr_controllers["gauss"] = Gauss()
        return a, controller, fake

    def run_async(self, a, each_turn=lambda: None):
        """The scan with a worker that does not wait: jobs run beside this loop, which stands for Tk's (posted
        callbacks, then one root.after timer, every few ms).  The program's clock is the real one here, and during
        a sweep each of the supply's waits also lasts until this loop has made a turn (or 50 ms): however slow the
        disk is, the ramp cannot be over before the window has had its turns."""
        pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="stfmr-control")
        self.addCleanup(pool.shutdown, wait=True)
        a.stfmr_executor, posted = pool, queue.SimpleQueue()
        a.post_ui = posted.put
        until, self.turns = time.monotonic() + 120.0, 0
        a.start_stfmr_fmr_scan()
        while a.stfmr_fmr_running or a.__dict__.get("stfmr_fmr_ending") or a.root.queue or not posted.empty():
            while not posted.empty():
                posted.get()()
            if a.root.queue:
                a.root.queue.pop(0)[1]()
            each_turn()
            self.turns += 1
            time.sleep(0.002)
            self.assertLess(time.monotonic(), until, "the scan did not end")
        self.turns = None
        return pool.submit(threading.get_ident).result(timeout=30)

    def run_scan(self, a):
        self.drive(a, a.start_stfmr_fmr_scan, done=lambda: not a.stfmr_fmr_running
                   and not a.__dict__.get("stfmr_fmr_ending"))
        a.root.run(lambda: False)           # the end's dialog, shown from root.after

    @staticmethod
    def once_sweeping(fake, action, readings=3):
        """Run ``action`` inside the third reading after the sweep's setpoint was sent."""
        seen = []

        def each_read():
            if "SETI 0.500" in fake.commands:
                seen.append(None)
                if len(seen) == readings:
                    action()
        return each_read

    def table(self):
        rows = self.rows(self.folder)
        return rows[0], [dict(zip(rows[0], row)) for row in rows[1:]]


class SweepTests(ContinuousSweep):
    def test_each_frequency_is_one_ramp_read_all_the_way(self):
        a, controller, fake = self.make_ls()
        self.run_scan(a)
        self.error.assert_not_called()
        question = self.confirm.call_args.args[1]
        self.assertIn("Current: -0.5 → 0.5 A in one continuous ramp at 0.2 A/s for each frequency (5 s), the next frequency back from 0.5 to -0.5 A and so on in turn", question)
        self.assertIn("the LS648 goes to -0.5 A, and to 0 A at the end, at 5 A/s", question)
        self.assertIn("Step A, Settle s and Acquire s are not used", question)
        self.assertIn("the LS648 is ramped to 0 A and the PNA RF switched off", question)
        # The supply: to the start at Rate A/s, the sweep at Sweep A/s, the next frequency's sweep straight back (user,
        # 2026-12-18: "first frequency from -20A to 20A then next frequency 20A to -20A"; the rate is read back before
        # each ramp and is still Sweep A/s, so no RATE is sent again); then to zero.
        self.assertEqual(fake.sent(), ["RATE 5.0000", "SETI -0.500", "RATE 0.2000", "SETI 0.500", "SETI -0.500", "RATE 5.0000", "SETI 0.000"])
        self.assertEqual(fake.page_threads(), {a.stfmr_executor.ident}, "the supply is the worker's alone")
        self.assertFalse([entry for entry in a.log if entry[0] == "4886"], "the 4886 is sent nothing")
        self.assertLessEqual(abs(fake.current), 0.01)
        # The PNA: set up, left sweeping, read on the reading thread only, put on hold; RF off at the end.
        pna = [entry[:2] for entry in a.log if entry[0] == "pna" and entry[1] != "read"]
        self.assertEqual(pna, [("pna", "configure"), ("pna", "continuous"), ("pna", "hold")] * 2 + [("pna", "rf_off")])
        readers = {entry[3] for entry in a.log if entry[:2] == ("pna", "read")}
        self.assertNotIn(a.stfmr_executor.ident, readers)
        self.assertNotIn(threading.get_ident(), readers)
        # The 475: set for the sweep before the ramp to the start and put back after the sweep, for each frequency;
        # the field alone at each reading, on the reading thread, and the unit once more at the end of each ramp.
        gauss = [entry for entry in a.log if entry[0] == "475"]
        self.assertEqual([entry[1] for entry in gauss if entry[1] in ("begin", "end")], ["begin", "end"] * 2)
        begun = next(entry[2] for entry in gauss if entry[1] == "begin")
        self.assertFalse([command for command in fake.commands[fake.connect_commands:begun] if str(command).startswith(("SETI ", "RATE "))],
                         "before the ramp to the start")
        self.assertEqual(sum(entry[1] == "fast" for entry in gauss), sum(entry[:2] == ("pna", "read") for entry in a.log))
        self.assertEqual(sum(entry[1] == "unit" for entry in gauss), 2)
        self.assertEqual({entry[2] for entry in gauss if entry[1] in ("fast", "unit")}, readers)
        self.assertFalse([entry for entry in gauss if entry[1] == "read_field"], "not the stepped scan's two queries")
        self.assertIn(("log", "FMR continuous sweep, 5 GHz: Lake Shore 475 RDGMODE 1,3,1,1,1: DC resolution set to 2 (4 3/4 digits, 10 Hz) for the sweep"),
                      [entry[:2] for entry in a.log])
        # The rows.
        header, rows = self.table()
        self.assertEqual(tuple(header), (*a._stfmr_fmr_csv_fields(), "S11_re", "S11_im", "S12_re", "S12_im",
                                         "S21_re", "S21_im", "S22_re", "S22_im"))
        self.assertEqual([row["index"] for row in rows], [str(n) for n in range(1, len(rows) + 1)])
        for frequency, sign in (("5000000000.0", 1.0), ("6000000000.0", -1.0)):
            sweep = [row for row in rows if row["pna_frequency_hz"] == frequency]
            fields = [sign * float(row["measured_field_g"]) for row in sweep]
            self.assertGreaterEqual(len(sweep), 5, "read during the ramp, not only at its ends")
            self.assertEqual(fields, sorted(fields), "the field only rises in the first sweep and only falls in the second")
            self.assertLess(fields[0], -100.0)
            self.assertAlmostEqual(fields[-1], 150.0, places=6, msg="the last reading is taken at the end current")
            self.assertGreater(len(set(fields)), 3, "fields in between")
            self.assertEqual({row["current_setpoint_a"] for row in sweep}, {"0.5" if sign > 0 else "-0.5"}, "where its own ramp goes")
        for row in rows:
            n = round(-20.0 - float(row["S21"]))
            self.assertAlmostEqual(float(row["S21_re"]), 0.01 * n)
            self.assertAlmostEqual(float(row["S21_im"]), -0.02 * n)
            self.assertTrue(all(math.isnan(float(row[key])) for key in ("S11", "S11_re", "S11_im", "S22_im")))
            self.assertEqual((row["magnet_supply"], row["acquire_s"], row["pna_reading_count"],
                              row["pna_actual_power_dbm"]), ("LS648", "0.0", "1", "port1=-10"))
        elapsed = [float(row["elapsed_s"]) for row in rows]
        self.assertEqual(elapsed, sorted(elapsed))
        # The log: the settings, one entry for each sweep, no entry for each reading.
        events = self.events(self.folder)
        self.assertEqual([e["event"] for e in events], ["run_prepared", "scan_started", "sweep_saved", "sweep_saved",
                                                         "outputs_zeroed", "run_finished"])
        settings = events[0]["settings"]
        self.assertEqual((settings["scan"], settings["sweep"], settings["sweep_rate_a_s"], settings["travel_rate_a_s"],
                          settings["current_start_a"], settings["current_stop_a"]),
                         ("field sweep", "continuous", 0.2, 5.0, -0.5, 0.5))
        self.assertEqual(settings["sweep_s_parameters"], [["S21"]], "one sweep a frequency unless the Output port is Port 1+2")
        self.assertEqual(events[2]["pna"], {"if_bandwidth_hz": 1000.0, "sweep_time_s": 0.002, "cal_set": ""})  # cal_set: the PNA cal tab (2026-12-11)
        self.assertEqual((events[2]["frequency_hz"], events[3]["frequency_hz"]), (5e9, 6e9))
        self.assertEqual(events[3]["points_saved"], len(rows))
        self.assertEqual(events[2]["ramp"]["rate_a_s"], 0.2)
        self.assertEqual((settings["read_wait_s"], settings["gauss475_dc_resolution_in_sweep"]), (app.STFMR_FMR_CONTINUOUS_WAIT_S, 2))
        self.assertEqual(settings["gauss475_time_constant_s"], 0.1, "the 475's own lag at 4 3/4 digits, for whoever reads the file")
        self.assertEqual(settings["level_db"], "20 log10 |S| of the Re, Im read (CALC1:DATA? SDATA)")
        self.assertEqual(controller.program_rate_a_s, 5.0, "a zero without a rate (closing the window) is at Rate A/s, not at Sweep A/s")
        self.assertFalse([entry for entry in a.log if entry[0] == "log" and "readings will repeat" in entry[1]])
        self.assertEqual(events[-1]["points_saved"], len(rows))
        self.assertEqual(a.stfmr_fmr_status_var.get(), f"Completed; LS648 and RF zeroed; {len(rows)} points saved")
        self.assertEqual(a.stfmr_fmr_rows[-1]["index"], len(rows))

    def test_the_copy_saved_by_hand_has_the_re_and_im_columns(self):
        a, controller, fake = self.make_ls()
        self.run_scan(a)
        target = self.folder / "copy.csv"
        a.stfmr_fmr_canvas = None
        a.save_plot_canvas_snapshot = mock.Mock()
        with mock.patch.object(app.filedialog, "asksaveasfilename", return_value=str(target)):
            a.save_stfmr_fmr_results()
        self.error.assert_not_called()
        header, rows = self.table()
        copied = target.read_text(encoding="utf-8-sig").splitlines()
        self.assertEqual(copied[0].split(","), header)
        self.assertEqual(len(copied) - 1, len(rows))

    def test_sweep_rate_0_is_the_stepped_scan(self):
        for typed in ("0", "", " 0.0 "):
            with self.subTest(typed=typed):
                a, controller, fake = self.make_ls(sweep=typed)
                self.folder = self.folder / f"run{len(typed)}"
                self.folder.mkdir()
                self.run_scan(a)
                self.error.assert_not_called()
                points = ["SETI -0.500", "SETI 0.000", "SETI 0.500"]
                self.assertEqual(fake.sent(), ["RATE 5.0000", *points, "SETI 0.000", *points, "SETI 0.000"])
                self.assertFalse([entry for entry in a.log if entry[:2] == ("pna", "continuous")])
                self.assertEqual({entry[1] for entry in a.log if entry[0] == "475"}, {"read_field"}, "the 475 is left as it is")
                self.assertEqual(tuple(self.rows(self.folder)[0]), a._stfmr_fmr_csv_fields(), "the stepped scan's columns")
                self.assertEqual(a.stfmr_fmr_status_var.get(), "Completed; LS648 and RF zeroed; 6 points saved")

    def test_with_the_4886_chosen_the_scan_is_the_stepped_one(self):
        a, controller, fake = self.make_ls(lakeshore=False)
        self.run_scan(a)
        self.error.assert_not_called()
        self.assertEqual(fake.sent(), [], "the LS648 is sent nothing")
        self.assertFalse([entry for entry in a.log if entry[:2] == ("pna", "continuous")])
        self.assertEqual(a.stfmr_fmr_status_var.get(), "Completed; 4886 and RF zeroed; 6 points saved")

    def test_a_sweep_rate_that_cannot_be_used_starts_nothing(self):
        for typed, said in (("abc", 'Sweep A/s: "abc" is not a number'), ("-0.2", "Rate A/s must be from"),
                            ("11", "Rate A/s must be from"), ("nan", "Rate A/s must be from")):
            with self.subTest(typed=typed):
                a, controller, fake = self.make_ls(sweep=typed)
                a.start_stfmr_fmr_scan()
                self.assertIn(said, self.error.call_args.args[1])
                self.assertFalse(a.stfmr_fmr_running)
                self.assertEqual(fake.sent(), [])
                self.confirm.assert_not_called()

    def test_the_same_start_and_stop_or_too_many_readings_start_nothing(self):
        a, controller, fake = self.make_ls()
        a._stfmr_fmr_inputs = lambda: (("S21",), [5e9], -10.0, [0.5], 5.0, 0.2, 0.0)
        a.start_stfmr_fmr_scan()
        self.assertIn("Start A and Stop A are the same", self.error.call_args.args[1])
        a, controller, fake = self.make_ls(sweep="0.0001")
        a._stfmr_fmr_inputs = lambda: (("S21",), [5e9], -10.0, [-1.0, 1.0], 5.0, 0.2, 0.0)
        a.start_stfmr_fmr_scan()
        self.assertIn(f"more than {app.STFMR_FMR_CONTINUOUS_MAX_POINTS}: raise Sweep A/s", self.error.call_args.args[1])
        self.assertEqual(fake.sent(), [])
        self.confirm.assert_not_called()


class EndTests(ContinuousSweep):
    def test_stop_during_the_ramp_stops_the_supply_and_keeps_the_readings(self):
        a, controller, fake = self.make_ls()
        a.stfmr_controllers["vna"].each_read = self.once_sweeping(fake, a.stfmr_fmr_stop_event.set)
        self.run_scan(a)
        self.assertEqual(fake.sent(), ["RATE 5.0000", "SETI -0.500", "RATE 0.2000", "SETI 0.500", "STOP", "RATE 5.0000", "SETI 0.000"])
        self.assertLessEqual(abs(fake.current), 0.01)
        header, rows = self.table()
        self.assertGreaterEqual(len(rows), 3)
        self.assertTrue(a.stfmr_fmr_status_var.get().startswith("Stopped; LS648 and RF zeroed;"), a.stfmr_fmr_status_var.get())
        self.assertIn(("pna", "hold"), [entry[:2] for entry in a.log])
        self.assertEqual([entry[1] for entry in a.log if entry[0] == "475" and entry[1] in ("begin", "end")], ["begin", "end"], "the 475 is put back")
        self.assertEqual([entry[:2] for entry in a.log if entry[0] == "pna"][-1], ("pna", "rf_off"))
        events = self.events(self.folder)
        self.assertEqual(events[-1]["outcome"], "stopped")
        self.assertNotIn("sweep_saved", [e["event"] for e in events])

    def test_a_reading_that_fails_stops_the_ramp_and_fails_the_scan(self):
        a, controller, fake = self.make_ls()
        def fail():
            raise RuntimeError("PNA did not answer")
        pna = a.stfmr_controllers["vna"]
        pna.each_read = self.once_sweeping(fake, fail)
        self.run_scan(a)
        self.assertEqual(fake.sent(), ["RATE 5.0000", "SETI -0.500", "RATE 0.2000", "SETI 0.500", "STOP", "RATE 5.0000", "SETI 0.000"])
        self.assertLessEqual(abs(fake.current), 0.01)
        header, rows = self.table()
        self.assertEqual(len(rows), pna.reads - 1, "the readings before the failure are saved")
        self.assertGreaterEqual(len(rows), 2)
        self.assertEqual(a.stfmr_fmr_status_var.get(), "Failed: PNA did not answer")
        self.assertIn("PNA did not answer", self.error.call_args.args[1])
        self.assertIn(("pna", "hold"), [entry[:2] for entry in a.log])
        self.assertEqual(self.events(self.folder)[-1]["outcome"], "error")

    def test_a_pna_that_refuses_the_continuous_sweep_fails_before_the_ramp(self):
        a, controller, fake = self.make_ls()
        a.stfmr_controllers["vna"].start_continuous = mock.Mock(side_effect=RuntimeError("the PNA refused the continuous sweep: -113"))
        self.run_scan(a)
        self.assertEqual(fake.sent(), ["RATE 5.0000", "SETI -0.500", "SETI 0.000"], "to the start, then to zero: no sweep")
        self.assertEqual(self.rows(self.folder), [], "no reading")
        self.assertTrue(a.stfmr_fmr_status_var.get().startswith("Failed: the PNA refused"), a.stfmr_fmr_status_var.get())
        self.assertIn(("pna", "hold"), [entry[:2] for entry in a.log])
        self.assertEqual([entry[1] for entry in a.log if entry[0] == "475" and entry[1] in ("begin", "end")], ["begin", "end"])

    def test_a_475_that_cannot_be_set_fails_before_anything_is_sent_to_the_supply(self):
        a, controller, fake = self.make_ls()
        gauss = a.stfmr_controllers["gauss"]
        gauss.begin_fast_reading = mock.Mock(side_effect=RuntimeError("Lake Shore 475 RDGMODE? read back (1, 3, 1, 1, 1) after RDGMODE (1, 2, 1, 1, 1)"))
        gauss.end_fast_reading = mock.Mock()
        self.run_scan(a)
        self.assertIn("RDGMODE? read back", self.error.call_args.args[1])
        self.assertNotIn("SETI -0.500", fake.sent())
        self.assertEqual(self.rows(self.folder), [])
        gauss.end_fast_reading.assert_called_once()
        self.assertLessEqual(abs(fake.current), 0.01)

    def test_a_475_that_cannot_be_put_back_is_said_and_the_scan_goes_on(self):
        a, controller, fake = self.make_ls()
        a.stfmr_controllers["gauss"].end_fast_reading = mock.Mock(side_effect=RuntimeError("VI_ERROR_TMO"))
        self.run_scan(a)
        self.error.assert_not_called()
        notes = [entry[1] for entry in a.log if entry[0] == "log" and "reading mode was NOT set back (VI_ERROR_TMO)" in entry[1]]
        self.assertEqual(len(notes), 2, "once for each frequency")
        self.assertTrue(a.stfmr_fmr_status_var.get().startswith("Completed; LS648 and RF zeroed;"))

    def test_a_ramp_that_ends_in_compliance_fails_the_scan_with_its_readings_saved(self):
        a, controller, fake = self.make_ls()

        def trip(supply):
            if supply.rate == 0.2 and supply.current > 0.0:
                supply.compliance = True
        fake.on_advance = trip
        self.run_scan(a)
        self.assertIn("in compliance", self.error.call_args.args[1])
        self.assertEqual(fake.sent()[-3:], ["STOP", "RATE 5.0000", "SETI 0.000"])
        self.assertTrue(a.stfmr_fmr_status_var.get().startswith("Failed:"))
        self.assertGreaterEqual(len(self.table()[1]), 1)

    def test_the_window_takes_the_readings_while_the_ramp_goes_on(self):
        a, controller, fake = self.make_ls()
        during = []

        def each_turn():
            if a.stfmr_controllers["vna"].sweeping and a.stfmr_fmr_rows and abs(fake.current - fake.setpoint) > 0.05:
                during.append((len(a.stfmr_fmr_rows), len(self.rows(self.folder)) - 1))
        with mock.patch.object(app, "STFMR_FMR_CONTINUOUS_DRAIN_BUDGET_S", 0.0):     # one row a turn: a slow disk
            worker = self.run_async(a, each_turn)
        self.error.assert_not_called()
        self.assertTrue(during, "rows were taken while a ramp was still going")
        self.assertTrue(all(shown == saved for shown, saved in during), "what the plot has is in the file")
        self.assertLess(during[0][0], len(a.stfmr_fmr_rows))
        self.assertEqual(fake.page_threads(), {worker})
        header, rows = self.table()
        self.assertEqual([row["index"] for row in rows], [str(n) for n in range(1, len(rows) + 1)], "no row twice, none lost")
        self.assertEqual(a.stfmr_fmr_status_var.get(), f"Completed; LS648 and RF zeroed; {len(rows)} points saved")
        self.assertFalse(a.root.queue, "no timer is left after the end")

    def test_a_row_that_cannot_be_saved_during_the_ramp_stops_it_and_fails_the_scan(self):
        a, controller, fake = self.make_ls()
        write, written = app.ScanRunRecorder.append_row, []

        def append_row(recorder, row):
            if len(written) >= 3 and "SETI 0.500" in fake.commands:
                raise OSError("disk full")
            written.append(row)
            write(recorder, row)
        with mock.patch.object(app.ScanRunRecorder, "append_row", append_row):
            self.run_async(a)
        self.assertEqual(fake.sent(), ["RATE 5.0000", "SETI -0.500", "RATE 0.2000", "SETI 0.500", "STOP", "RATE 5.0000", "SETI 0.000"])
        self.assertLessEqual(abs(fake.current), 0.01)
        self.assertEqual(a.stfmr_fmr_status_var.get(), "Failed: disk full")
        self.assertEqual(len(self.table()[1]), len(written))
        self.assertEqual(len(a.stfmr_fmr_rows), len(written))
        self.assertIn("disk full", self.error.call_args.args[1])

    def test_a_failure_in_the_windows_own_part_ends_the_scan_and_zeroes(self):
        a, controller, fake = self.make_ls()
        log, saved = a._stfmr_fmr_scan_log, []

        def scan_log(kind, name, **details):
            log(kind, name, **details)
            if name == "sweep_saved":
                saved.append(name)

        def show():
            if saved:                       # the call at the end of a sweep, after its log entry
                saved.clear()
                raise RuntimeError("no such widget")
        a._stfmr_fmr_scan_log, a._show_stfmr_lakeshore_state = scan_log, show
        self.run_scan(a)
        self.assertEqual(a.stfmr_fmr_status_var.get(), "Failed: no such widget")
        self.assertFalse(a.stfmr_fmr_running)
        self.assertEqual(fake.sent()[-2:], ["RATE 5.0000", "SETI 0.000"])
        self.assertLessEqual(abs(fake.current), 0.01)

    def test_readings_that_do_not_end_fail_the_scan_and_send_no_late_stop(self):
        a, controller, fake = self.make_ls()
        release = threading.Event()

        def block():
            release.wait(30.0)
            raise RuntimeError("PNA timed out")
        a.stfmr_controllers["vna"].each_read = self.once_sweeping(fake, block)
        with mock.patch.object(app, "STFMR_FMR_CONTINUOUS_JOIN_S", 0.05):
            self.run_scan(a)
        self.assertTrue(a.stfmr_fmr_status_var.get().startswith("Failed: the PNA / 475 readings did not end"), a.stfmr_fmr_status_var.get())
        self.assertLessEqual(abs(fake.current), 0.01)
        self.assertFalse(controller._stop_request.is_set())
        readers = [thread for thread in threading.enumerate() if thread.name == "stfmr-fmr-continuous"]
        release.set()
        for thread in readers:
            thread.join(30.0)
        self.assertFalse(controller._stop_request.is_set(), "the reading that failed after its scan ended stops nothing")

    def test_a_pna_sweep_slower_than_the_readings_is_said_in_the_log(self):
        a, controller, fake = self.make_ls()
        a.stfmr_controllers["vna"].sweep_time_s = 0.2
        self.run_scan(a)
        self.error.assert_not_called()
        notes = [entry[1] for entry in a.log if entry[0] == "log" and "readings will repeat" in entry[1]]
        self.assertEqual(len(notes), 2, "once for each frequency")
        self.assertIn("one PNA sweep takes 0.2 s (IF bandwidth 1000 Hz)", notes[0])

    def test_one_turn_of_the_window_writes_for_a_short_time_only(self):
        a, controller, fake = self.make_ls()
        a.stfmr_fmr_continuous = dict(rate_a_s=0.2, pending=app.queue.SimpleQueue(), error=None, after_id=None)
        a.stfmr_fmr_started, a.stfmr_fmr_currents, a.stfmr_fmr_power_dbm = 0.0, [-0.5, 0.5], -10.0
        a.stfmr_scan_supply_name, a.stfmr_fmr_planned_points = "LS648", 10
        a.stfmr_fmr_recorder = mock.Mock()
        for n in range(5):
            a.stfmr_fmr_continuous["pending"].put((1.0 + n, 5e9, {1: -10.0}, 0.1, {"field": 30.0, "unit_code": 1, "unit": "G"},
                                                   {"S21": (-20.0, 0.1, 0.2)}))
        with mock.patch.object(app, "STFMR_FMR_CONTINUOUS_DRAIN_BUDGET_S", 0.0):
            a._stfmr_fmr_continuous_drain()
            self.assertEqual(len(a.stfmr_fmr_rows), 1, "one row at least, then the window is given back")
            a._stfmr_fmr_continuous_drain(everything=True)
        self.assertEqual(len(a.stfmr_fmr_rows), 5, "at a sweep's end every reading is written")
        self.assertEqual(a.stfmr_fmr_recorder.append_row.call_count, 5)

    def test_a_row_that_cannot_be_saved_stops_the_ramp(self):
        a, controller, fake = self.make_ls()
        a.stfmr_fmr_continuous = dict(rate_a_s=0.2, pending=app.queue.SimpleQueue(), error=None, after_id=None)
        a.stfmr_fmr_started, a.stfmr_fmr_currents, a.stfmr_fmr_power_dbm = 0.0, [-0.5, 0.5], -10.0
        a.stfmr_scan_supply_name, a.stfmr_fmr_planned_points = "LS648", 10
        a.stfmr_fmr_recorder = mock.Mock(append_row=mock.Mock(side_effect=OSError("disk full")))
        a.stfmr_fmr_continuous["pending"].put((1.0, 5e9, {1: -10.0}, 0.1, {"field": 30.0, "unit_code": 1, "unit": "G"},
                                               {"S21": (-20.0, 0.1, 0.2)}))
        a._stfmr_fmr_continuous_drain()
        self.assertIsInstance(a.stfmr_fmr_continuous["error"], OSError)
        self.assertTrue(controller._stop_request.is_set(), "the ramp is told to stop")
        self.assertEqual(a.stfmr_fmr_rows, [], "a row that is not in the file is not in the plot either")


class ReadingLoopTests(unittest.TestCase):
    def test_it_reads_until_the_ramp_has_ended_and_once_more(self):
        done, taken = threading.Event(), []

        def read():
            if len(taken) == 3:
                done.set()                  # the ramp ends during the fourth reading
            return len(taken) + 1
        self.assertEqual(app.stfmr_fmr_read_while_ramping(read, done, taken.append, 0.0), 5)
        self.assertEqual(taken, [1, 2, 3, 4, 5])

    def test_a_ramp_already_over_still_gets_its_one_reading(self):
        done, taken = threading.Event(), []
        done.set()
        self.assertEqual(app.stfmr_fmr_read_while_ramping(lambda: "end", done, taken.append, 10.0), 1)
        self.assertEqual(taken, ["end"])

    def test_the_wait_ends_with_the_ramp(self):
        done, taken = threading.Event(), []
        timer = threading.Timer(0.3, done.set)
        timer.start()
        began = time.monotonic()
        app.stfmr_fmr_read_while_ramping(lambda: None, done, taken.append, 30.0)
        self.assertLess(time.monotonic() - began, 5.0)
        self.assertEqual(len(taken), 2)

    def test_a_failed_reading_is_the_callers(self):
        with self.assertRaisesRegex(RuntimeError, "no answer"):
            app.stfmr_fmr_read_while_ramping(mock.Mock(side_effect=RuntimeError("no answer")), threading.Event(), list().append, 0.0)


class Instrument:
    """A PNA session: records what it is sent."""

    def __init__(self, sdata="+7.97538700000E-002,+1.24415400000E-002", errors=()):
        self.commands, self.sdata, self.errors = [], sdata, list(errors)

    def write(self, command):
        self.commands.append(command)

    def query(self, command):
        self.commands.append(command)
        if command == "SYST:ERR?":
            return self.errors.pop(0) if self.errors else '+0,"No error"'
        return {"*OPC?": "1", "SENS1:BAND?": "+1.00000000000E+003", "SENS1:SWE:TIME?": "+2.5E-003",
                "CALC1:DATA? FDATA": "-2.18605400000E+001", "CALC1:DATA? SDATA": self.sdata}[command]


class PnaCommandTests(unittest.TestCase):
    def pna(self, **options):
        controller = app.STFMRPNAFMRController(lambda _text: None)
        controller.instrument = Instrument(**options)
        controller.measurements = {"S12": "TRANSPORT_FMR_S12", "S21": "TRANSPORT_FMR_S21"}
        return controller, controller.instrument

    def test_it_is_left_sweeping_after_one_whole_sweep_at_the_new_settings(self):
        controller, fake = self.pna()
        self.assertEqual(controller.start_continuous(("S12",)), {"if_bandwidth_hz": 1000.0, "sweep_time_s": 0.0025})
        self.assertEqual(fake.commands, ["CALC1:PAR:SEL 'TRANSPORT_FMR_S12'", "CALC1:FORM MLOG", "SENS1:SWE:MODE SING", "*OPC?",
                                         "SENS1:BAND?", "SENS1:SWE:TIME?", "SENS1:SWE:MODE CONT", "SYST:ERR?"])

    def test_a_reading_is_one_query_re_and_im_untriggered_with_the_db_value_from_them(self):
        # The values of the LabVIEW trace's first pass: its CALC1:DATA? FDATA answered -21.86054 dB for this point.
        controller, fake = self.pna()
        values = controller.read_continuous(("S12",))
        level, real, imaginary = values["S12"]
        self.assertEqual((real, imaginary), (0.0797538700000, 0.0124415400000))
        self.assertEqual(level, 20.0 * math.log10(math.hypot(real, imaginary)))
        self.assertAlmostEqual(level, -21.86054, places=4)
        self.assertEqual(fake.commands, ["CALC1:PAR:SEL 'TRANSPORT_FMR_S12'", "CALC1:DATA? SDATA"], "one query a reading since 2026-12-09")
        controller, fake = self.pna()
        self.assertEqual(set(controller.read_continuous(("S12", "S21"))), {"S12", "S21"})
        self.assertEqual(len(fake.commands), 4)
        # A point of no signal at all is a very low level, not an error.
        controller, fake = self.pna(sdata="+0.0E+000,+0.0E+000")
        self.assertEqual(controller.read_continuous(("S12",))["S12"], (-6000.0, 0.0, 0.0))
        self.assertFalse([command for command in fake.commands if "SWE:MODE" in command or command == "*OPC?"])

    def test_complex_data_that_is_not_two_numbers_is_refused(self):
        for reply in ("+7.9E-002", "1,2,3", "", "nan,1"):
            controller, fake = self.pna(sdata=reply)
            with self.assertRaisesRegex(RuntimeError, "PNA complex data cannot be parsed"):
                controller.read_continuous(("S12",))

    def test_a_refused_continuous_sweep_and_a_measurement_not_set_up(self):
        controller, fake = self.pna(errors=['-113,"Undefined header"'])
        with self.assertRaisesRegex(RuntimeError, "the PNA refused the continuous sweep: -113"):
            controller.start_continuous(("S12",))
        controller, fake = self.pna()
        with self.assertRaisesRegex(RuntimeError, "PNA measurement not yet configured: S11"):
            controller.start_continuous(("S11",))
        self.assertEqual(fake.commands, [])

    def test_hold(self):
        controller, fake = self.pna()
        controller.hold()
        self.assertEqual(fake.commands, ["SENS1:SWE:MODE HOLD"])
        controller.instrument = None
        controller.hold()


class PlotTests(unittest.TestCase):
    def draw(self, count, continuous=True, bin_g="0"):
        obj = app.CombinedControlApp.__new__(app.CombinedControlApp)
        obj.stfmr_fmr_bin_var = mock.Mock(**{"get.return_value": bin_g})
        obj.stfmr_fmr_continuous = dict(error=None) if continuous else None
        canvas = obj.stfmr_fmr_canvas = mock.Mock()
        canvas.winfo_width.return_value, canvas.winfo_height.return_value = 900, 400
        obj.stfmr_fmr_selected = ("S21",)
        obj.stfmr_fmr_port_var = mock.Mock(**{"get.return_value": "Port 1"})  # S21 is the left plot of Port 1
        obj.stfmr_fmr_rows = [dict(measured_field_g=float(n), pna_frequency_hz=3e9, S21=-20.0 + 0.001 * n) for n in range(count)]
        obj._redraw_stfmr_fmr_plot()
        return canvas

    def test_a_long_sweep_is_drawn_as_markers_joined_by_a_line(self):
        """User, 2026-12-18: "can you use point to show it?" (a noisy sweep drawn as a line), "each field use one point pls."."""
        limit = app.STFMR_FMR_PLOT_MARKER_POINTS
        short = self.draw(limit)
        self.assertEqual(short.create_oval.call_count, limit)
        self.assertEqual(len([call for call in short.create_line.call_args_list if len(call.args) == 2 * limit]), 1, "a short sweep keeps its line")
        canvas = self.draw(limit + 1)
        self.assertEqual(canvas.create_oval.call_count, 0)
        joined = [call for call in canvas.create_line.call_args_list if len(call.args) > 4]
        self.assertEqual([(len(call.args), call.kwargs["width"]) for call in joined], [(2 * (limit + 1), 1)], 'a thin line joins the markers (user: "Use markers connected by lines")')
        squares = [call for call in canvas.create_rectangle.call_args_list if call.kwargs.get("fill") == "#0072b2"]
        self.assertEqual(len(squares), limit + 1, "bin 0: one small square for each reading")
        self.assertTrue(all(abs(call.args[2] - call.args[0] - 2) < 1e-6 and abs(call.args[3] - call.args[1] - 2) < 1e-6 for call in squares), "3 px squares")

    def test_one_point_for_each_field_step_at_the_mean_of_its_readings(self):
        """User, 2026-12-18: "yes, fixed field step, default 1 G"."""
        self.assertEqual(app.FMR_PLOT_DEFAULT_BIN_G, 2.0, 'user, 2026-12-18: "plot bin default 2G pls" (1 G at first)')
        made = inspect.getsource(app.CombinedControlApp).replace("'", '"')
        self.assertIn('self.stfmr_fmr_bin_var = tk.StringVar(value=f"{FMR_PLOT_DEFAULT_BIN_G:g}")', made)
        self.assertIn('ttk.Label(scan_controls, text="Plot bin G (0 = every reading):").grid(row=1, column=7', made)
        count = 4 * (app.STFMR_FMR_PLOT_MARKER_POINTS + 100)   # a reading every 0.25 G, fields 0 … 399.75 G
        for bin_g, points in (("1", 401), ("5", 81), ("0", count), ("", count), ("1e", count), ("-2", count)):
            with self.subTest(bin_g=bin_g):
                obj = app.CombinedControlApp.__new__(app.CombinedControlApp)
                obj.stfmr_fmr_continuous = dict(error=None)
                obj.stfmr_fmr_bin_var = mock.Mock(**{"get.return_value": bin_g})
                canvas = obj.stfmr_fmr_canvas = mock.Mock()
                canvas.winfo_width.return_value, canvas.winfo_height.return_value = 900, 400
                obj.stfmr_fmr_selected = ("S21",)
                obj.stfmr_fmr_port_var = mock.Mock(**{"get.return_value": "Port 1"})
                obj.stfmr_fmr_rows = [dict(measured_field_g=0.25 * n, pna_frequency_hz=3e9, S21=-20.0 + (n % 2)) for n in range(count)]
                obj._redraw_stfmr_fmr_plot()
                squares = [call for call in canvas.create_rectangle.call_args_list if call.kwargs.get("fill") == "#0072b2"]
                self.assertEqual(len(squares), points)
                self.assertEqual([len(call.args) for call in canvas.create_line.call_args_list if len(call.args) > 4], [2 * points], "the line goes through the steps' means")
                self.assertEqual(len(obj.stfmr_fmr_rows), count, "the readings themselves are untouched")

    def test_readings_at_the_same_field_are_one_point_at_their_mean(self):
        obj = app.CombinedControlApp.__new__(app.CombinedControlApp)
        obj.stfmr_fmr_bin_var = mock.Mock(**{"get.return_value": "1"})
        obj.stfmr_fmr_continuous = dict(error=None)
        canvas = obj.stfmr_fmr_canvas = mock.Mock()
        canvas.winfo_width.return_value, canvas.winfo_height.return_value = 900, 400
        obj.stfmr_fmr_selected = ("S21",)
        obj.stfmr_fmr_port_var = mock.Mock(**{"get.return_value": "Port 1"})
        count = app.STFMR_FMR_PLOT_MARKER_POINTS + 100   # two readings at each field, 1 dB apart
        obj.stfmr_fmr_rows = [dict(measured_field_g=float(n // 2), pna_frequency_hz=3e9, S21=-20.0 + (n % 2)) for n in range(count)]
        obj._redraw_stfmr_fmr_plot()
        squares = [call for call in canvas.create_rectangle.call_args_list if call.kwargs.get("fill") == "#0072b2"]
        self.assertEqual(len(squares), count // 2, "one point a field")
        self.assertEqual(len({round(call.args[1], 6) for call in squares}), 1, "all at the mean, -19.5 dB")
        self.assertEqual(len(obj.stfmr_fmr_rows), count, "the readings themselves are untouched")

    def test_a_stepped_scan_keeps_every_marker(self):
        count = app.STFMR_FMR_PLOT_MARKER_POINTS + 50
        self.assertEqual(self.draw(count, continuous=False).create_oval.call_count, count)


class BoxTests(unittest.TestCase):
    def test_the_box_and_its_start_value(self):
        source = open(app.__file__, encoding="utf-8").read()
        self.assertEqual(app.STFMR_FMR_DEFAULT_SWEEP_RATE_A_S, 0.05, 'user, 2026-12-18: "default Sweep A/s 0.05 pls." (0.2 before)')
        self.assertGreaterEqual(app.STFMR_FMR_CONTINUOUS_MAX_POINTS, 11 * (40.0 / 0.05) / app.STFMR_FMR_CONTINUOUS_POINT_S, "2-12 GHz over ±20 A starts at the default rate")
        self.assertEqual((app.STFMR_FMR_CONTINUOUS_WAIT_S, app.STFMR_FMR_CONTINUOUS_POINT_S), (0.02, 0.04),
                         "about 25 readings a second (the LabVIEW loop: a 50 ms wait, 85 ms a pass)")
        self.assertIn('self.stfmr_fmr_sweep_rate_var = tk.StringVar(value=f"{STFMR_FMR_DEFAULT_SWEEP_RATE_A_S:g}")', source)
        self.assertIn("ttk.Entry(scan_controls, textvariable=self.stfmr_fmr_sweep_rate_var", source)
        self.assertIn("command=self.start_stfmr_fmr_scan", source)

    def test_without_the_box_the_scan_is_the_stepped_one(self):
        obj = app.CombinedControlApp.__new__(app.CombinedControlApp)
        self.assertEqual(obj._stfmr_fmr_sweep_rate(), 0.0)


if __name__ == "__main__":
    unittest.main()
