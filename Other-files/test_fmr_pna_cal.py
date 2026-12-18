"""The "PNA cal" tab (user, 2026-12-11: "can you make a program to auto perform it?" with the lab's N4694A ECal, then
"add the calibration to a new module on the left of FMR"; one calibration for each frequency, the user's choice).

What is sent to the PNA is checked here on a stand-in session that records the commands; nothing has been tried on the
PNA itself.  No Tk window opens."""
import inspect
import tempfile
from pathlib import Path
import unittest

from test_ppms_motor_debug import app


class Instrument:
    """A PNA session: records what it is sent; cal sets as a set of names."""

    def __init__(self, sets=(), errors=(), active="CH1_CALREG", exists_fails=False, opc_fails=False, on_at="chosen", cw_hz=3e9):
        self.on_at, self.cw_hz = on_at, cw_hz   # on_at: what switches correction on (chosen / switched / stimulus / never)
        self.commands, self.sets, self.errors, self.active, self.correction = [], set(sets), list(errors), active, False
        self.exists_fails, self.opc_fails, self.timeout = exists_fails, opc_fails, 20000
        self.terms = None   # error terms of every set: {term: reply}; None = a PNA without CSET:ETERm

    def active_with_stimulus(self):
        return self.on_at == "switched" or any(c.endswith(",1") for c in self.commands if isinstance(c, str) and c.startswith("SENS1:CORR:CSET:ACT "))

    def clear(self):
        self.commands.append("(device clear)")

    def write(self, command):
        self.commands.append(command)
        if command.startswith("SENS1:CORR:CSET:ACT "):
            self.active = command.split('"')[1]
            self.correction = self.on_at == "chosen" or (command.endswith(",1") and self.on_at == "stimulus")
        elif command == "SENS1:CORR:STAT ON":
            self.correction = self.correction or self.on_at in ("switched", "stimulus") and self.active_with_stimulus()
        elif command.startswith("CSET:COPY "):
            self.sets.add(command.split('"')[3])
        elif command.startswith("CSET:DEL "):
            self.sets.discard(command.split('"')[1])
        elif command == "SENS1:CORR:STAT OFF":
            self.correction = False
        elif command.startswith("SENS1:CORR:COLL:GUID:ECAL:ACQ") and self.errors:
            pass   # refused: nothing is calibrated
        elif command.startswith(("SENS1:CORR:COLL:GUID:ECAL:ACQ", "SENS1:CORR:COLL:ACQ ECAL1")):
            self.active, self.correction = "CH1_CALREG", True
            self.sets.add("CH1_CALREG")

    def query(self, command):
        self.commands.append(command)
        if command == "SYST:ERR?":
            return self.errors.pop(0) if self.errors else '+0,"No error"'
        if command == "*OPC?" and self.opc_fails:
            raise TimeoutError("VI_ERROR_TMO")
        if command.startswith("CSET:EXIS? "):
            if self.exists_fails:
                raise TimeoutError("VI_ERROR_TMO")
            return "1" if command.split('"')[1] in self.sets else "0"
        if command == "SENS1:CORR:CSET:ACT? NAME":
            return f'"{self.active}"'
        if command == "SENS1:CORR:STAT?":
            return "1" if self.correction else "0"
        if command == "SENS1:FREQ:CW?":
            return f"{self.cw_hz:+.11E}"
        if command.startswith("CSET:ETER:CAT? "):
            if self.terms is None:
                raise TimeoutError("VI_ERROR_TMO")
            return '"' + ",".join(self.terms) + '"'
        if command.startswith("CSET:ETER? "):
            return self.terms[command.split('"')[3]]
        if command == "CSET:CAT?":
            return '"' + ",".join(sorted(self.sets)) + '"'
        return "1"


def controller(**options):
    lines = []
    pna = app.STFMRPNAFMRController(lines.append)
    pna.instrument = Instrument(**options)
    return pna, pna.instrument, lines


class Names(unittest.TestCase):
    def test_one_cal_set_a_frequency_named_in_khz(self):
        self.assertEqual(app.fmr_cal_set_name(3e9), "TFMR_3GHz")   # user, 2026-12-18: "TFMR_5GHz is too long. change it to TFMR_5GHz pls."
        self.assertEqual(app.fmr_cal_set_name(3.25e9), "TFMR_3250MHz")
        self.assertEqual(app.fmr_cal_set_name(3.2505e9), "TFMR_3250500kHz")
        self.assertEqual(app.fmr_cal_set_name(2999999999.9999), "TFMR_3GHz", "float dust does not make another name")
        self.assertEqual([app.fmr_cal_set_khz(name) for name in ("TFMR_3GHz", "TFMR_3250MHz", "TFMR_3250500kHz", "TFMR_3000" + "000kHz", "TFMR_x")], [3000000, 3250000, 3250500, 3000000, 0])
        self.assertEqual(app.fmr_cal_set_listed("TFMR_12GHz"), "12 GHz")
        self.assertIn("old name", app.fmr_cal_set_listed("TFMR_5000" + "000kHz"))

    def test_flags(self):
        for reply, value in (("1", True), ("+1", True), ("ON", True), ('"0"', False), ("+0", False), ("OFF", False)):
            self.assertIs(app.fmr_pna_flag(reply), value)
        with self.assertRaisesRegex(RuntimeError, "not ON or OFF"):
            app.fmr_pna_flag("2")


class SwitchedOnInTheScans(unittest.TestCase):
    def test_the_frequencys_cal_set_is_switched_on_and_checked(self):
        pna, fake, lines = controller(sets={"TFMR_3GHz"})
        self.assertEqual(app.fmr_apply_cal_set(pna, 3e9), "TFMR_3GHz")
        self.assertEqual(fake.commands, ['CSET:EXIS? "TFMR_3GHz"', 'SENS1:CORR:CSET:ACT "TFMR_3GHz",0', "SYST:ERR?", "SENS1:CORR:STAT?", "SENS1:FREQ:CW?"])
        self.assertEqual(lines, ["PNA: calibration TFMR_3GHz on for 3 GHz"])
        app.fmr_apply_cal_set(pna, 3e9)
        self.assertEqual(len(lines), 1, "said once while it stays the same")

    def test_none_saved_leaves_the_pna_as_it_is_and_says_so(self):
        pna, fake, lines = controller(active="MyOwnCal")
        fake.correction = True
        self.assertEqual(app.fmr_apply_cal_set(pna, 4e9), "")
        self.assertEqual(fake.commands, ['CSET:EXIS? "TFMR_4GHz"', "SENS1:CORR:CSET:ACT? NAME", "SENS1:CORR:STAT?"])
        self.assertTrue(fake.correction, "a calibration the user made by hand is not touched")
        self.assertEqual(lines, ["PNA: no TFMR_ calibration for 4 GHz: the PNA's own correction MyOwnCal stays on"], "not called uncorrected (review)")
        self.assertEqual(pna.cal_set, "none (MyOwnCal on)", "what the scan's log gets")
        app.fmr_apply_cal_set(pna, 5e9)
        self.assertEqual(len(lines), 1)

    def test_another_frequencys_cal_set_is_switched_off(self):
        pna, fake, lines = controller(sets={"TFMR_3GHz"})
        app.fmr_apply_cal_set(pna, 3e9)
        fake.commands.clear()
        self.assertEqual(app.fmr_apply_cal_set(pna, 4e9), "")
        self.assertEqual(fake.commands, ['CSET:EXIS? "TFMR_4GHz"', "SENS1:CORR:CSET:ACT? NAME", "SENS1:CORR:STAT?", "SENS1:CORR:STAT OFF"])
        self.assertFalse(fake.correction)
        self.assertEqual(lines[-1], "PNA: no TFMR_ calibration for 4 GHz: measured uncorrected")

    def test_a_cal_set_that_will_not_switch_on_stops_the_scan_and_says_what_was_tried(self):
        pna, fake, _ = controller(sets={"TFMR_3GHz"}, errors=['-221,"Settings conflict"'], on_at="never")
        pna.measurements = {"S12": "TRANSPORT_FMR_S12", "S22": "TRANSPORT_FMR_S22"}
        with self.assertRaisesRegex(RuntimeError, "TFMR_3GHz for 3 GHz could not be switched on .chosen: -221.*correction off for S12, S22 . "
                                    "correction switched on: no error, correction off for S12, S22 . chosen with its stimulus: .*PNA cal tab"):
            app.fmr_apply_cal_set(pna, 3e9, -5.0, (2,))

    def test_chosen_but_correction_off_is_switched_on_for_each_measurement(self):
        """Bench, 2026-12-11: at the scan's second frequency "TFMR_4GHz for 4 GHz could not be switched on", with no PNA error."""
        pna, fake, lines = controller(sets={"TFMR_4GHz"}, on_at="switched", cw_hz=4e9)
        pna.measurements = {"S12": "TRANSPORT_FMR_S12", "S22": "TRANSPORT_FMR_S22"}
        self.assertEqual(app.fmr_apply_cal_set(pna, 4e9, -5.0, (2,)), "TFMR_4GHz")
        self.assertEqual(fake.commands[1:], [
            'SENS1:CORR:CSET:ACT "TFMR_4GHz",0', "SYST:ERR?", "CALC1:PAR:SEL 'TRANSPORT_FMR_S12'", "SENS1:CORR:STAT?", "CALC1:PAR:SEL 'TRANSPORT_FMR_S22'", "SENS1:CORR:STAT?",
            "CALC1:PAR:SEL 'TRANSPORT_FMR_S12'", "SENS1:CORR:STAT ON", "CALC1:PAR:SEL 'TRANSPORT_FMR_S22'", "SENS1:CORR:STAT ON", "SYST:ERR?",
            "CALC1:PAR:SEL 'TRANSPORT_FMR_S12'", "SENS1:CORR:STAT?", "CALC1:PAR:SEL 'TRANSPORT_FMR_S22'", "SENS1:CORR:STAT?", "SENS1:FREQ:CW?"])
        self.assertIn("correction switched on: no error, correction on", lines[0])

    def test_last_the_set_is_chosen_with_its_own_stimulus_and_the_power_sent_again(self):
        pna, fake, lines = controller(sets={"TFMR_4GHz"}, on_at="stimulus", cw_hz=4e9)
        self.assertEqual(app.fmr_apply_cal_set(pna, 4e9, -7.0, (2,)), "TFMR_4GHz")
        at = fake.commands.index('SENS1:CORR:CSET:ACT "TFMR_4GHz",1')
        self.assertEqual(fake.commands[at + 1:at + 3], ["SOUR1:POW2 -7", "SENS1:CORR:STAT ON"])
        pna, fake, lines = controller(sets={"TFMR_4GHz"}, on_at="stimulus", cw_hz=5e9)
        with self.assertRaisesRegex(RuntimeError, "moved the PNA to 5 GHz, not 4 GHz"):
            app.fmr_apply_cal_set(pna, 4e9, -7.0, (2,))

    def test_a_pna_that_cannot_be_asked_is_asked_once_a_connection(self):
        pna, fake, lines = controller(exists_fails=True)
        self.assertEqual(app.fmr_apply_cal_set(pna, 3e9), "")
        self.assertIn("cannot ask it for saved calibrations", lines[-1])
        fake.commands.clear()
        self.assertEqual(app.fmr_apply_cal_set(pna, 4e9), "")
        self.assertEqual(fake.commands, [])
        pna.instrument = Instrument(sets={"TFMR_4GHz"}, cw_hz=4e9)   # connected again (review: the mark must not outlive the connection)
        self.assertEqual(app.fmr_apply_cal_set(pna, 4e9), "TFMR_4GHz")

    def test_it_is_done_in_the_cw_set_up_before_the_rf_goes_on(self):
        source = inspect.getsource(app.STFMRPNAFMRController.configure_cw)
        self.assertLess(source.index("fmr_apply_cal_set(self, frequency, power, source_ports)"), source.index('self._write("OUTP ON")'))
        self.assertGreater(source.index("fmr_apply_cal_set(self, frequency, power, source_ports)"), source.index("the PNA refused part of the FMR set-up"))


class TheEcal(unittest.TestCase):
    def test_a_pna_that_does_not_list_its_sets_does_not_stop_the_run(self):
        pna, fake, lines = controller()
        fake.query = lambda command: (_ for _ in ()).throw(TimeoutError("VI_ERROR_TMO"))
        self.assertEqual(app.fmr_delete_old_cal_sets(pna), [])
        self.assertEqual(len(lines), 1)
        self.assertIn("VI_ERROR_TMO", lines[0])

    def test_a_run_deletes_only_this_programs_sets_under_the_old_names(self):
        """User, 2026-12-18: "delete the old TFMR_ kHz sets on the PNA automatically pls."."""
        old = ["TFMR_4000" + "000kHz", "TFMR_2500" + "000kHz"]
        keep = {"CH1_CALREG", "FMRbackup_ch1_20261211_135510", "TFMR_4GHz", "TFMR_2500MHz", "TFMR_3250500kHz", "TFMR_mine_5000000kHz", "My cal 5000000kHz", "TFMR_5000000kHz_copy"}
        pna, fake, lines = controller(sets=keep | set(old))
        self.assertEqual(sorted(app.fmr_delete_old_cal_sets(pna)), sorted(old))
        self.assertEqual(fake.sets, keep)
        self.assertEqual(sorted(c for c in fake.commands if c.startswith("CSET:DEL")), sorted(f'CSET:DEL "{name}"' for name in old))
        self.assertEqual(lines, [])
        pna, fake, lines = controller(sets=keep)
        self.assertEqual((app.fmr_delete_old_cal_sets(pna), fake.commands), ([], ["CSET:CAT?"]))

    def test_an_old_set_the_pna_keeps_is_logged_and_the_run_goes_on(self):
        name = "TFMR_4000" + "000kHz"
        pna, fake, lines = controller(sets={name}, errors=['-221,"Settings conflict"'])
        fake.sets = type("Kept", (set,), {"discard": lambda self, name: None})(fake.sets)
        self.assertEqual(app.fmr_delete_old_cal_sets(pna), [])
        self.assertEqual(lines, [f'PNA: the old calibration {name} could not be deleted (-221,"Settings conflict")'])

    def run_one(self, **options):
        pna, fake, _ = controller(**options)
        pna.configure_cw = lambda *args: fake.commands.append(("configure_cw",) + args)
        return pna, fake, app.fmr_ecal_one_frequency(pna, 3e9, -5.0)

    def test_cw_on_both_ports_then_one_ecal_then_saved_under_the_frequency(self):
        pna, fake, name = self.run_one()
        self.assertEqual(name, "TFMR_3GHz")
        self.assertEqual(fake.commands, [
            'CSET:DEL "TFMR_3GHz"', ("configure_cw", 3e9, app.STFMR_S_PARAMETERS, -5.0),
            "SENS1:CORR:COLL:GUID:ECAL:ACQ SOLT,1,2", "*OPC?", "SYST:ERR?", "SENS1:CORR:CSET:ACT? NAME",
            'CSET:DEL "TFMR_3GHz"', 'CSET:COPY "CH1_CALREG","TFMR_3GHz"', 'SENS1:CORR:CSET:ACT "TFMR_3GHz",0',
            "SYST:ERR?", 'CSET:EXIS? "TFMR_3GHz"', "SENS1:CORR:STAT?"])
        self.assertEqual(fake.timeout, 20000, "the long time-out is for the ECal only")
        self.assertEqual(pna.cal_set, name)

    def test_a_pna_without_the_one_shot_command_gets_the_unguided_ecal(self):
        """Bench, 2026-12-11: -113 "Undefined header;SENS1:CORR:COLL:GUID:ECAL:<Err>ACQ SOLT,1,2"."""
        pna, fake, lines = controller(errors=['-113,"Undefined header;SENS1:CORR:COLL:GUID:ECAL:<Err>ACQ SOLT,1,2"'])
        pna.configure_cw = lambda *args: None
        pna.measurements = {"S21": "TRANSPORT_FMR_S21"}
        self.assertEqual(app.fmr_ecal_one_frequency(pna, 3e9, -5.0), "TFMR_3GHz")
        start = fake.commands.index("SENS1:CORR:COLL:GUID:ECAL:ACQ SOLT,1,2")
        self.assertEqual(fake.commands[start:start + 10], [
            "SENS1:CORR:COLL:GUID:ECAL:ACQ SOLT,1,2", "*OPC?", "SYST:ERR?", "SYST:ERR?",
            "CALC1:PAR:SEL 'TRANSPORT_FMR_S21'", "SENS1:CORR:COLL:METH SPARSOLT", "SENS1:CORR:PREF:ECAL:ORI ON",
            "SENS1:CORR:COLL:ACQ ECAL1,CHAR0", "*OPC?", "SYST:ERR?"])
        self.assertIn("unguided ECal is used", lines[0])
        fake.commands.clear()
        app.fmr_ecal_one_frequency(pna, 4e9, -5.0)
        self.assertNotIn("SENS1:CORR:COLL:GUID:ECAL:ACQ SOLT,1,2", fake.commands, "the refused command is not sent again in this connection")
        self.assertIn("SENS1:CORR:COLL:ACQ ECAL1,CHAR0", fake.commands)

    def test_an_old_set_is_deleted_before_the_cw_set_up(self):
        """Review, 2026-12-11: an old set that will not switch on must not block its own recalibration."""
        pna, fake, _ = controller(sets={"TFMR_3GHz"})
        seen = []
        pna.configure_cw = lambda *args: seen.append(set(fake.sets))
        app.fmr_ecal_one_frequency(pna, 3e9, -5.0)
        self.assertEqual(seen, [set()])

    def test_an_ecal_that_does_not_end_clears_the_session(self):
        with self.assertRaisesRegex(RuntimeError, "3 GHz: the ECal did not end"):
            pna, fake, _ = self.run_one(opc_fails=True)
        pna, fake, _ = controller(opc_fails=True)
        pna.configure_cw = lambda *args: None
        with self.assertRaises(RuntimeError):
            app.fmr_ecal_one_frequency(pna, 3e9, -5.0)
        self.assertEqual(fake.commands[-2:], ["(device clear)", "*CLS"])
        self.assertEqual(fake.timeout, 20000)

    def test_the_cal_register_is_backed_up_first(self):
        pna, fake, _ = controller(sets={"CH1_CALREG"})
        backup = app.fmr_backup_cal_register(pna)
        self.assertRegex(backup, r"^FMRbackup_ch1_\d{8}_\d{6}$")
        self.assertFalse(backup.upper().startswith("CH1_CALREG"), "the PNA keeps such names for itself (+214 on the bench, 2026-12-11)")
        self.assertIn(backup, fake.sets)
        self.assertIn(f'CSET:COPY "CH1_CALREG","{backup}"', fake.commands)
        pna, fake, _ = controller()
        self.assertEqual(app.fmr_backup_cal_register(pna), "", "nothing to keep")
        pna, fake, _ = controller(sets={"CH1_CALREG"}, errors=['+0,"No error"', '-200,"Execution error"'])
        with self.assertRaisesRegex(RuntimeError, "could not be backed up, so it was not calibrated"):
            app.fmr_backup_cal_register(pna)
        # An error from before (the -113 of SYST:LOC on the bench) is cleared and logged, not taken for the copy's.
        pna, fake, lines = controller(sets={"CH1_CALREG"}, errors=['-113,"Undefined header;SYST:LOC<Err>"'])
        self.assertTrue(app.fmr_backup_cal_register(pna))
        self.assertEqual(fake.commands[:3], ["SYST:ERR?", "SYST:ERR?", "*CLS"])
        self.assertIn("cleared: -113", lines[0])
        source = inspect.getsource(app.CombinedControlApp._fmr_cal_job)
        self.assertLess(source.index("fmr_backup_cal_register(vna)"), source.index("fmr_ecal_one_frequency(vna"))

    def test_a_refused_ecal_says_what_to_check(self):
        with self.assertRaisesRegex(RuntimeError, "3 GHz: the PNA refused the ECal .*USB cable"):
            self.run_one(errors=['-200,"Execution error"'])

    def test_power_of_all_four_s_parameters_means_both_ports_are_driven(self):
        self.assertEqual(app.STFMRPNAFMRController.source_ports_for(app.STFMR_S_PARAMETERS), (1, 2))


class TheCheck(unittest.TestCase):
    """User, 2026-12-18: "can you analysis the calibration file the check the status of PNA?" ... "go ahead"."""
    TERMS = {"Directivity(1,1)": "+1.0E-02,+0.0E+00", "SourceMatch(1,1)": "+0.0E+00,-1.0E-01", "ReflectionTracking(1,1)": "+1.0E+00,+0.0E+00",
             "LoadMatch(2,1)": "+7.0E-01,+0.0E+00", "TransmissionTracking(2,1)": "+5.0E-01,+0.0E+00"}

    def read(self, terms=TERMS, **options):
        pna, fake, lines = controller(sets={"TFMR_3GHz"}, **options)
        fake.terms = terms
        return pna, fake, lines

    def test_terms_are_read_by_name_and_nothing_else_is_sent(self):
        pna, fake, _ = self.read()
        terms = app.fmr_read_cal_terms(pna, "TFMR_3GHz")
        self.assertEqual(terms[0], ("Directivity(1,1)", complex(0.01, 0.0)))
        self.assertEqual(terms[1], ("SourceMatch(1,1)", complex(0.0, -0.1)))
        self.assertEqual(fake.commands, ['CSET:ETER:CAT? "TFMR_3GHz"'] + [f'CSET:ETER? "TFMR_3GHz","{term}"' for term in self.TERMS] + ["SYST:ERR?"])
        self.assertEqual([c for c in fake.commands if not c.endswith("?") and "? " not in c], [], "queries only: nothing selected or changed on the PNA")

    def test_a_pna_without_the_command_says_so_with_its_errors(self):
        pna, fake, _ = self.read(terms=None, errors=['-113,"Undefined header"'])
        with self.assertRaisesRegex(RuntimeError, "did not give the error terms of TFMR_3GHz: VI_ERROR_TMO .-113"):
            app.fmr_read_cal_terms(pna, "TFMR_3GHz")
        pna, fake, _ = self.read(terms={"Directivity(1,1)": "1.0"})
        with self.assertRaisesRegex(RuntimeError, "not a real and an imaginary part"):
            app.fmr_read_cal_terms(pna, "TFMR_3GHz")

    def test_the_line_in_db_with_marks_and_the_change_from_the_calibration_before(self):
        pna, _, _ = self.read()
        terms = app.fmr_read_cal_terms(pna, "TFMR_3GHz")
        self.assertEqual(app.fmr_cal_check_line("TFMR_3GHz", terms, {}),
                         "3 GHz (dB):  Dir(1,1) -40.00   SrcM(1,1) -20.00   RefT(1,1) 0.00   LoadM(2,1) -3.10 !   TransT(2,1) -6.02")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "sub" / app.FMR_CAL_CHECK_FILE
            earlier = [(term, value * 2 if term.startswith("Trans") else value) for term, value in terms]
            app.fmr_cal_check_save(path, "2026-12-17 10:00:00", [("TFMR_3GHz", earlier)])
            app.fmr_cal_check_save(path, "2026-12-18 10:00:00", [("TFMR_3GHz", terms)])
            app.fmr_cal_check_save(path, "2026-12-18 11:00:00", [("TFMR_3GHz", terms)])   # checked twice: still compared with the calibration before
            rows = path.read_text(encoding="utf-8").splitlines()
            self.assertEqual(rows[0], ",".join(app.FMR_CAL_CHECK_COLUMNS))
            self.assertEqual(len(rows), 1 + 3 * len(terms))
            self.assertEqual(rows[1], "2026-12-17 10:00:00,TFMR_3GHz,3,\"Directivity(1,1)\",0.01,0.0,-40.0000")
            line = app.fmr_cal_check_line("TFMR_3GHz", terms, app.fmr_cal_check_before(path))
            shortened = {key: [(f"{float(real):.6g}", f"{float(imag):.6g}") for real, imag in pairs] for key, pairs in app.fmr_cal_check_before(path).items()}
            self.assertEqual(app.fmr_cal_check_line("TFMR_3GHz", terms, shortened), line, "a CSV saved again from Excel (review)")
        self.assertTrue(app.fmr_cal_check_line("TFMR_2500001kHz", terms, {}).startswith("2.500001 GHz"))
        self.assertTrue(line.endswith("RefT(1,1) 0.00   LoadM(2,1) -3.10 !   TransT(2,1) -6.02 (-6.02) !"), line)
        self.assertEqual(app.fmr_cal_check_before("/no/such/file.csv"), {})

    def test_a_calibration_run_asks_the_folder_first_and_saves_its_results_at_the_end(self):
        """User, 2026-12-18: "when I click calibrate button, first to choose file folder, then auto save the result after finishing the calibration."."""
        start = inspect.getsource(app.CombinedControlApp._fmr_cal_start)
        self.assertLess(start.index("self._fmr_cal_inputs()"), start.index("self._fmr_cal_ask_folder("))
        self.assertLess(start.index("self._fmr_cal_ask_folder("), start.index("messagebox.askyesno("))
        self.assertIn("folder / FMR_CAL_CHECK_FILE), name=", start)
        job = inspect.getsource(app.CombinedControlApp._fmr_cal_job)
        self.assertLess(job.index("vna.rf_off_read_back()"), job.index("fmr_cal_results_saved(vna, names, results_path"), "read back with RF off")
        pna, fake, _ = self.read()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / app.FMR_CAL_CHECK_FILE
            lines = app.fmr_cal_results_saved(pna, ["TFMR_3GHz"], path, "2026-12-18 19:00:00")
            self.assertEqual(len(path.read_text(encoding="utf-8").splitlines()), 1 + len(self.TERMS))
            self.assertEqual((len(lines), lines[0][:12], lines[1]), (2, "3 GHz (dB): ", f"results of 1 calibrations added to {path}"))
            self.assertEqual(app.fmr_cal_results_saved(pna, [], path, "x"), [])

    def test_the_button_does_not_run_on_the_tk_thread_and_holds_the_tab(self):
        source = inspect.getsource(app.CombinedControlApp._fmr_cal_check)
        self.assertIn("threading.Thread(target=job", source)
        self.assertIn("self.fmr_cal_running = True", source)
        self.assertIn('self._fmr_page_busy("fmr")', source)
        self.assertIn("self.fmr_cal_running = False", inspect.getsource(app.CombinedControlApp._fmr_cal_check_done))
        self.assertIn("stale = vna._read_errors()", source, "an old error on the PNA is not the check's (review)")
        self.assertIn('self.fmr_cal_stop_button.configure(state="normal")', source, "Stop works during a check (review)")
        self.assertEqual(app.fmr_cal_check_path().name, "PNA_cal_check.csv")
        self.assertLess(source.index("self._fmr_cal_ask_folder("), source.index("self.fmr_cal_running = True"), "the folder is asked first (user, 2026-12-18); no folder, no check")
        self.assertIn("path, checked_at = folder / FMR_CAL_CHECK_FILE", source)
        self.assertIn("filedialog.askdirectory(", inspect.getsource(app.CombinedControlApp._fmr_cal_ask_folder))


class TheTab(unittest.TestCase):
    def test_left_of_fmr_and_the_program_opens_on_fmr(self):
        source = inspect.getsource(app.CombinedControlApp.build_ui).replace("'", '"')
        self.assertLess(source.index("self.notebook.add(self.fmr_cal_tab, text=FMR_CAL_TAB_TEXT)"), source.index('self.notebook.add(self.stfmr_tab, text="FMR")'))
        self.assertIn("self.notebook.select(self.stfmr_tab)", source)
        self.assertEqual(app.FMR_CAL_TAB_TEXT, "PNA cal")

    def test_it_opens_with_2_to_12_ghz(self):
        """User, 2026-12-11: "default 2 to 12 GHz in the PNA cal"."""
        source = inspect.getsource(app.CombinedControlApp._fmr_build_cal_tab).replace("'", '"')
        self.assertIn('self.fmr_cal_start_var = tk.StringVar(value="2")', source)
        self.assertIn('self.fmr_cal_stop_var = tk.StringVar(value="12")', source)
        self.assertIn("self.fmr_cal_step_var = tk.StringVar(value=self.stfmr_fmr_frequency_step_var.get())", source)

    def test_scans_wait_for_the_calibration(self):
        for method in (app.CombinedControlApp._stfmr_fmr_inputs, app.CombinedControlApp._stfmr_frequency_inputs):
            self.assertIn("self._fmr_cal_not_running()", inspect.getsource(method))
        obj = app.CombinedControlApp.__new__(app.CombinedControlApp)
        obj.fmr_cal_running = True
        with self.assertRaisesRegex(RuntimeError, "being calibrated"):
            obj._fmr_cal_not_running()
        obj.fmr_cal_running = False
        obj._fmr_cal_not_running()

    def test_the_pna_is_not_disconnected_mid_calibration_and_closing_stops_it(self):
        source = inspect.getsource(app.CombinedControlApp.disconnect_stfmr_device)
        self.assertIn('if key == "vna" and self.__dict__.get("fmr_cal_running") and not self.closing:', source)
        self.assertIn("cal_stop.set()", inspect.getsource(app.CombinedControlApp.safe_close_stfmr))
        self.assertIn("threading.Thread(target=job", inspect.getsource(app.CombinedControlApp._fmr_cal_list), "not on the Tk thread (review)")

    def test_the_scans_log_the_calibration_used(self):
        self.assertIn('pna_cal_set=self.stfmr_controllers["vna"].__dict__.get("cal_set", "")', inspect.getsource(app.CombinedControlApp).replace("'", '"'))
        self.assertIn('pna["cal_set"] = vna.__dict__.get("cal_set", "")', inspect.getsource(app.CombinedControlApp._stfmr_fmr_continuous_job))

    def test_the_power_is_kept_under_the_limits(self):
        self.assertLessEqual(min(app.STFMR_PNA_MAX_POWER_DBM, app.FMR_ECAL_MAX_POWER_DBM), 10.0)
        source = inspect.getsource(app.CombinedControlApp._fmr_cal_job)
        self.assertIn("vna.rf_off_read_back()", source.split("finally:")[1], "RF off at the end, whatever happened")


if __name__ == "__main__":
    unittest.main()
