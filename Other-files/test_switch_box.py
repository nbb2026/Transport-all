"""Transport-RT-Switch box: the Wiring tab, the gate before every scan and the pads' columns (user, 2026-12-29: "Add a
module selector and a display of the current wiring configuration at the far left ... Ensure that the appropriate wiring
configuration is selected before proceeding with measurements using the other modules.").

The 3706A here is test_rt_matrix.py's stand-in; nothing in these tests has been run on the real mainframe."""
import itertools
import unittest
from unittest.mock import Mock, patch

import test_rt_matrix as rtm
import test_rte_angle_end_to_end as ete
from test_ppms_motor_debug import app

setUpModule, tearDownModule = ete.setUpModule, ete.tearDownModule
FIRST = {"I+": "11", "I-": "13", "V+": "14", "V-": "12"}
FIRST_CLOSED = {"1111", "1213", "1316", "1401"}      # pad 12 is on column 1, pad 14 on column 16


class ThePads(unittest.TestCase):
    def matrix(self, closed=()):
        m = app.Keithley3706Matrix(Mock())
        m.instrument = rtm.Mainframe()
        m.instrument.closed = set(closed)
        return m

    def test_pad_12_is_on_column_1_and_pad_14_on_column_16(self):
        self.assertEqual({pad: column for pad, column in app.K3706_COLUMN_OF_PAD.items() if pad != column}, {12: 1, 14: 16})
        self.assertEqual(sorted(app.K3706_COLUMN_OF_PAD), list(range(3, 15)))
        self.assertEqual(len(set(app.K3706_COLUMN_OF_PAD.values())), 12, "no two pads on one column")
        self.assertEqual([app.K3706_COLUMN_PINS[app.K3706_COLUMN_OF_PAD[pad]] for pad in (11, 12, 13, 14)], [26, 34, 28, 45], "the COLUMNS pins told to the user")

    def test_every_wiring_closes_its_columns_and_reads_back_its_pads(self):
        for pads in app.RTE_WIRING_CHOICES:
            wanted = {name: pad for (name, _row), pad in zip(app.K3706_LINES, pads)}
            m = self.matrix()
            m.apply(wanted)
            self.assertEqual(m.instrument.closed, {f"1{row}{ {11: 11, 12: 1, 13: 13, 14: 16}[int(wanted[name])]:02d}" for name, row in app.K3706_LINES})
            self.assertEqual(m.pads(), ({name: [int(pad)] for name, pad in wanted.items()}, []))

    def test_the_four_wirings_are_the_first_one_turned(self):
        turn = {"11": "12", "12": "13", "13": "14", "14": "11"}
        self.assertEqual(app.RTE_WIRING_CHOICES[0], app.K3706_DEFAULT_PADS)
        for before, after in zip(app.RTE_WIRING_CHOICES, app.RTE_WIRING_CHOICES[1:]):
            self.assertEqual(tuple(turn[pad] for pad in before), after)

    def test_a_pad_without_a_wire_is_refused_and_an_empty_column_is_not_a_pad(self):
        for pad in ("1", "2", "15", "16"):
            with self.assertRaisesRegex(ValueError, "from 3 to 14"):
                app.Keithley3706Matrix.check({"I+": pad})
        self.assertEqual(self.matrix(("1112", "1214")).pads(), ({"I+": [], "I-": [], "V+": [], "V-": []}, ["1112", "1214"]))


class Var:
    """A StringVar without a window; its traces run at every set, as Tk's do."""
    def __init__(self, value=""):
        self.value, self.traces = value, []

    def get(self):
        return self.value

    def set(self, value):
        self.value = str(value)
        for trace in self.traces:
            trace()

    def trace_add(self, _mode, call):
        self.traces.append(call)


class TheGate(unittest.TestCase):
    def setUp(self):
        guard = patch.object(app, "RTE_WIRING_REQUIRED", True)
        guard.start()
        self.addCleanup(guard.stop)

    def page(self, closed=()):
        panel, mainframe = rtm.ThePage.page(self, closed)
        rtm.ThePage.source(self, panel, 0)
        panel._rte_submit = self.submit
        panel.ppms_control_safety_var.set(True)
        panel._rte_log, panel._rte_log_check = Mock(), Mock()
        return panel, mainframe

    @staticmethod
    def submit(operation, done=None, then=None, stage_fix=None, failed=None):
        try:
            result = operation()
        except Exception as error:
            if failed:
                failed(error)
            return
        if done:
            done(result)

    def refused(self, panel, start):
        self.box["showerror"].reset_mock()
        start()
        self.box["showerror"].assert_called_once()
        text = str(self.box["showerror"].call_args[0][1])
        self.assertFalse(panel.ppms_field_scan_running)
        return text

    def starts(self, panel):
        yield "SHHV", panel.start_ppms_field_scan
        yield "Auto-SHHV-1I", panel._rte_start_pressed
        for tab in app.RTE_ASW_TABS:
            yield tab, panel._rte_start_pressed

    def test_no_measurement_starts_without_an_applied_wiring(self):
        panel, _ = self.page()
        for tab, start in self.starts(panel):
            self.assertTrue(panel.rte_set_measurement(tab))
            self.assertIn("Set the wiring first: no complete wiring is applied", self.refused(panel, start), tab)

    def test_pads_found_closed_at_connect_are_not_yet_the_chosen_wiring(self):
        panel, mainframe = self.page(FIRST_CLOSED)
        matrix = panel.rte_controllers["matrix"]
        with patch.object(matrix, "connect", Mock()):
            panel._rte_matrix_connect()
        self.assertEqual(panel._rte_wiring_typed(), FIRST)
        self.assertIn("no complete wiring is applied (Pads: I+ 11, I- 13, V+ 14, V- 12)", panel._rte_wiring_problem())
        panel._rte_matrix_apply()
        self.assertIsNone(panel._rte_wiring_problem())
        self.assertEqual(mainframe.closed, FIRST_CLOSED)

    def test_with_the_wiring_applied_the_gate_is_open(self):
        panel, mainframe = self.page()
        panel._rte_matrix_apply()
        self.assertEqual((mainframe.closed, panel.rte_wiring), (FIRST_CLOSED, FIRST))
        panel._rte_wiring_check()
        self.assertEqual(panel._rte_scan_matrix_columns("Field"), dict(pad_i_plus=11, pad_i_minus=13, pad_v_plus=14, pad_v_minus=12))
        panel.rte_set_measurement("SHHV")
        self.assertNotIn("wiring", self.refused(panel, panel.start_ppms_field_scan), "the next check of the scan speaks, not the gate")

    def test_another_choice_that_is_not_applied_blocks(self):
        panel, _ = self.page()
        panel._rte_matrix_apply()
        rtm.ThePage.type_pads(panel, *app.RTE_WIRING_CHOICES[1])
        self.assertIn("chosen: I+ 12, I- 14, V+ 11, V- 13; applied: I+ 11, I- 13, V+ 14, V- 12", self.refused(panel, panel.start_ppms_field_scan))
        panel._rte_matrix_apply()
        panel._rte_wiring_check()

    def test_every_line_needs_a_pad_of_its_own(self):
        panel, _ = self.page()
        for pads in (("11", "13", "14", ""), ("11", "13", "11", "12"), ("11", "13", "14", "14")):
            rtm.ThePage.type_pads(panel, *pads)
            panel._rte_matrix_apply()
            self.assertIn("no complete wiring is applied", panel._rte_wiring_problem(), pads)

    def tab(self, closed=()):
        panel, mainframe = self.page(closed)
        panel.rte_matrix_pad_vars = [Var(pad) for pad in app.K3706_DEFAULT_PADS]
        panel.rte_edit_widgets = []
        panel._rte_wiring_draw = Mock()
        with patch.object(app, "ttk", Mock()), patch.object(app, "tk", Mock(StringVar=Var)):
            panel._rte_wiring_build(Mock())
        self.assertEqual([state for _widget, state in panel.rte_edit_widgets].count("readonly"), 4, "the four lists are locked while a scan runs")
        return panel, mainframe

    @staticmethod
    def pick(panel, line, pad):
        panel.rte_wiring_custom_vars[line].set(pad)
        panel._rte_wiring_custom_pick(line)

    @staticmethod
    def custom_row(panel):
        return tuple(variable.get() for variable in panel.rte_wiring_custom_vars)

    def test_custom_puts_every_line_on_any_of_the_four_pads(self):
        for wanted in itertools.permutations(("11", "12", "13", "14")):
            panel, mainframe = self.tab()
            for line, pad in enumerate(wanted):
                self.pick(panel, line, pad)
                self.assertEqual(sorted(self.custom_row(panel)), ["11", "12", "13", "14"], "never two lines on one pad")
            self.assertEqual(self.custom_row(panel), wanted)
            self.assertEqual(panel.rte_wiring_choice.get(), "custom")
            self.assertEqual(mainframe.closed, set(), "nothing is switched before Apply")
            self.assertIn("no complete wiring is applied", panel._rte_wiring_problem())
            panel._rte_matrix_apply()
            column = {"11": 11, "12": 1, "13": 13, "14": 16}
            self.assertEqual(mainframe.closed, {f"1{row}{column[pad]:02d}" for (_name, row), pad in zip(app.K3706_LINES, wanted)})
            self.assertEqual(tuple(panel.rte_wiring.values()), wanted)
            panel._rte_wiring_check()

    def test_a_new_custom_choice_blocks_until_it_is_applied(self):
        panel, _ = self.tab()
        panel._rte_matrix_apply()
        self.pick(panel, 2, "12")      # V+ and V- change places
        self.assertEqual(self.custom_row(panel), ("11", "13", "12", "14"))
        self.assertIn("the chosen wiring is not applied (chosen: I+ 11, I- 13, V+ 12, V- 14", self.refused(panel, panel.start_ppms_field_scan))

    def test_the_custom_pads_are_kept_while_a_wiring_of_the_list_is_used(self):
        panel, _ = self.tab()
        self.pick(panel, 0, "12")
        kept = self.custom_row(panel)
        for pads in (app.RTE_WIRING_CHOICES[2], app.RTE_WIRING_CHOICES[0]):
            panel.rte_wiring_choice.set(" ".join(pads))
            panel._rte_wiring_pick()
            self.assertEqual((tuple(panel._rte_wiring_typed().values()), panel.rte_wiring_choice.get()), (pads, " ".join(pads)))
            panel._rte_matrix_apply()
            self.assertEqual((self.custom_row(panel), panel.rte_wiring_choice.get()), (kept, " ".join(pads)))
        panel.rte_wiring_choice.set("custom")
        panel._rte_wiring_pick()
        self.assertEqual((tuple(panel._rte_wiring_typed().values()), panel.rte_wiring_choice.get()), (kept, "custom"))

    def test_custom_pads_found_closed_at_connect_are_shown_in_the_custom_row(self):
        panel, _ = self.tab({"1111", "1201", "1313", "1416"})
        with patch.object(panel.rte_controllers["matrix"], "connect", Mock()):
            panel._rte_matrix_connect()
        self.assertEqual((self.custom_row(panel), panel.rte_wiring_choice.get()), (("11", "12", "13", "14"), "custom"))
        self.assertIn("no complete wiring is applied", panel._rte_wiring_problem())

    def test_open_all_disconnect_and_a_failed_change_take_the_wiring_away(self):
        for change in ("open", "disconnect", "fail"):
            panel, mainframe = self.page()
            panel._rte_matrix_apply()
            self.assertIsNone(panel._rte_wiring_problem())
            if change == "open":
                panel._rte_matrix_apply(open_all=True)
            elif change == "disconnect":
                with patch.object(app, "release_shared_visa_manager"), patch.object(app, "release_instrument_lease"):
                    panel._rte_matrix_disconnect()
            else:
                mainframe.stuck, mainframe.closed = True, set()
                panel._rte_matrix_apply()
                self.assertEqual(panel.rte_connections["matrix"].get(), "Not confirmed")
            self.assertIsNone(panel.rte_wiring, change)
            with self.assertRaisesRegex(RuntimeError, "Set the wiring first"):
                panel._rte_wiring_check()

    def test_a_change_refused_because_the_6221_is_on_leaves_the_wiring(self):
        panel, mainframe = self.page()
        panel._rte_matrix_apply()
        rtm.ThePage.source(self, panel, 1)
        panel._rte_matrix_apply()
        self.assertEqual((panel.rte_wiring, mainframe.closed), (FIRST, FIRST_CLOSED))

    def test_the_scan_itself_reads_the_pads_again(self):
        panel, mainframe = self.page()
        panel._rte_matrix_apply()
        mainframe.closed = {"1101", "1216", "1311", "1413"}      # changed at the front panel: I+ 12, I- 14, V+ 11, V- 13
        with self.assertRaisesRegex(RuntimeError, "not the applied wiring"):
            panel._rte_scan_matrix_columns("Field")
        with patch.object(panel.rte_controllers["matrix"], "pads", side_effect=OSError("no answer")), self.assertRaisesRegex(RuntimeError, "could not be read"):
            panel._rte_scan_matrix_columns("Field")
        panel.rte_controllers["matrix"].instrument = None
        with self.assertRaisesRegex(RuntimeError, "3706A is not connected"):
            panel._rte_scan_matrix_columns("Field")

    def test_the_refusal_brings_the_wiring_tab_to_the_front(self):
        panel, _ = self.page()
        panel.parent_app = Mock()
        panel.parent_app.rte_wiring_tab = "wiring tab"
        with self.assertRaises(RuntimeError):
            panel._rte_wiring_check()
        panel.parent_app.notebook.select.assert_called_once_with("wiring tab")


if __name__ == "__main__":
    unittest.main()
