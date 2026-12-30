"""The Keithley 3706A with a Model 3730 6x16 matrix card in Transport_RT (user, 2026-12-06: "I'm planning to switch
with it, the current and voltage pins of a cross from Transport_RT"; "Four pad boxes"; "use GPIB pls"; wiring agreed:
row 1 = I+, row 2 = I-, row 3 = V+, row 4 = V-, column N = pad N).

The instrument here is a stand-in that answers the TSP commands the program sends as the Series 3700A Reference Manual
(3700AS-901-01 Rev. B) describes them; nothing in these tests has been run on the real mainframe."""
import re
import unittest
import unittest.mock
from unittest.mock import Mock, patch

import test_rte_angle_end_to_end as ete
from test_ppms_motor_debug import app

_same_column = patch.dict(app.K3706_COLUMN_OF_PAD, {number: number for number in range(1, 17)}, clear=True)


def setUpModule():      # Transport_RT's tests with its wiring, pad N on column N; this program's own is in test_switch_box.py
    ete.setUpModule()
    _same_column.start()


def tearDownModule():
    _same_column.stop()
    ete.tearDownModule()


EMPTY = "0.00000e+00\tQueue Is Empty\t0.00000e+00\tnil"


class Mainframe:
    """A 3706A with a 3730 in slot 1: the closed crosspoints, the error queue and every message it was sent."""

    def __init__(self, card="3730,6x16 High Density Matrix,01.40e,1234567", separator=";", slot=1, cards=None):
        self.card, self.separator, self.slot = card, separator, slot
        self.cards = cards if cards is not None else {slot: card}
        self.closed, self.errors, self.sent, self.rule = set(), [], [], None
        self.stuck, self.tied, self.cleared, self.closed_session = False, {}, 0, False

    def clear(self):
        self.cleared += 1

    def close(self):
        self.closed_session = True

    def exists(self, specifier):
        return bool(re.fullmatch(rf"{self.slot}[1-6](0[1-9]|1[0-6])|{self.slot}91[1-6]", specifier))

    def write(self, message):
        self.sent.append(message)
        if message == "channel.connectrule = channel.BREAK_BEFORE_MAKE":
            self.rule = "BBM"
            return
        if message in ("localnode.prompts = 0", "localnode.showerrors = 0"):
            return
        match = re.fullmatch(r'channel\.exclusiveclose\("([^"]*)"\)', message)
        if match is None:
            self.errors.append("-285\tTSP Syntax error\t20\tnil")
            return
        wanted = [part for part in match.group(1).split(",") if part.strip()]
        if not all(self.exists(part) for part in wanted):
            self.errors.append("1115\tParameter error channel does not exist\t20\tnil")
            return
        if not self.stuck:
            self.closed = set(wanted) | {relay for channel in wanted for relay in self.tied.get(channel, ())}

    def query(self, message):
        self.sent.append(message)
        if message == "print(errorqueue.next())":
            return (self.errors.pop(0) if self.errors else EMPTY) + "\n"
        match = re.fullmatch(r"print\(slot\[([1-6])\]\.idn\)", message)
        if match:
            return self.cards.get(int(match.group(1)), "Empty Slot") + "\n"
        if message == f'print(channel.getbackplane("slot{self.slot}"))':
            return ";".join(",".join(self.tied.get(f"{self.slot}{row}{column:02d}", ())) for row in range(1, 7) for column in range(1, 17)) + "\n"
        if message == f'print(channel.getclose("slot{self.slot}"))':
            return (self.separator.join(sorted(self.closed)) if self.closed else "nil") + "\n"
        raise AssertionError(f"unexpected query {message!r}")

    def commands(self):
        """What could switch or configure a channel: everything but the questions and the two reply settings."""
        return [m for m in self.sent if not m.startswith("print(") and not m.startswith("localnode.")]


def matrix(mainframe=None):
    controller = app.Keithley3706Matrix(Mock())
    controller.instrument = mainframe or Mainframe()
    return controller


class TheConstants(unittest.TestCase):
    def test_the_wiring_is_the_agreed_one(self):
        self.assertEqual(app.K3706_LINES, (("I+", 1), ("I-", 2), ("V+", 3), ("V-", 4)))
        self.assertEqual((tuple(app.K3706_SLOTS), app.K3706_CARD), ((1, 2, 3, 4, 5, 6), "3730"))
        self.assertEqual(app.K3706_DEFAULT_RESOURCE, "GPIB0::16::INSTR", "the factory GPIB address")
        self.assertEqual(app.K3706_PAD_COLUMNS, ("pad_i_plus", "pad_i_minus", "pad_v_plus", "pad_v_minus"))

    def test_address_16_is_no_other_instruments_default(self):
        others = [app.AVTECH_DEFAULT_RESOURCE, *app.PPMS_DEFAULT_RESOURCES.values(), *(f"GPIB0::{a}::INSTR" for a in app.RTE_SR830_ADDRESSES)]
        self.assertNotIn(app.K3706_DEFAULT_RESOURCE, others)


class TheController(unittest.TestCase):
    def test_pads_become_slot_row_column_specifiers(self):
        m = matrix()
        self.assertEqual(m.apply({"I+": "12", "I-": "10", "V+": "11", "V-": "13"}), ["1112", "1210", "1311", "1413"])
        self.assertEqual(m.instrument.commands(), ["channel.connectrule = channel.BREAK_BEFORE_MAKE", 'channel.exclusiveclose("1112,1210,1311,1413")'])
        self.assertEqual(m.pads(), ({"I+": [12], "I-": [10], "V+": [11], "V-": [13]}, []))

    def test_break_before_make_is_set_before_every_change(self):
        m = matrix()
        m.apply({"I+": "1", "I-": "2"})
        m.apply({"I+": "3", "I-": "4"})
        sent = m.instrument.commands()
        self.assertEqual(sent[0::2], ["channel.connectrule = channel.BREAK_BEFORE_MAKE"] * 2)
        self.assertTrue(all(c.startswith("channel.exclusiveclose(") for c in sent[1::2]))

    def test_one_command_changes_the_pads_and_the_old_ones_open(self):
        m = matrix()
        m.apply({"I+": "1", "I-": "2", "V+": "3", "V-": "4"})
        m.apply({"I+": "5", "I-": "6", "V+": "7", "V-": "8"})
        self.assertEqual(m.closed(), ["1105", "1206", "1307", "1408"])

    def test_a_blank_line_stays_open_and_all_blank_opens_everything(self):
        m = matrix()
        m.apply({"I+": "1", "I-": "2", "V+": "", "V-": None})
        self.assertEqual(m.pads()[0], {"I+": [1], "I-": [2], "V+": [], "V-": []})
        self.assertEqual(m.apply({}), [])
        self.assertEqual(m.instrument.commands()[-1], 'channel.exclusiveclose("")')
        self.assertEqual(m.closed(), [])

    def test_a_voltage_line_may_share_a_current_pad(self):
        m = matrix()
        self.assertEqual(m.apply({"I+": "3", "I-": "7", "V+": "3", "V-": "7"}), ["1103", "1207", "1303", "1407"])

    def test_bad_pads_are_refused_before_anything_is_sent(self):
        for pads, word in (({"I+": "0"}, "1 to 16"), ({"I+": "17"}, "1 to 16"), ({"V-": "a"}, "1 to 16"), ({"V+": "1.5"}, "1 to 16"), ({"I-": "-2"}, "1 to 16"),
                           ({"I+": "4", "I-": "4"}, "both on pad 4"), ({"I+": "04", "I-": "4"}, "both on pad 4")):
            m = matrix()
            with self.assertRaises(ValueError) as caught:
                m.apply(pads)
            self.assertIn(word, str(caught.exception))
            self.assertEqual(m.instrument.sent, [], pads)

    def test_the_backplane_relays_are_never_asked_for(self):
        m = matrix()
        for pads in ({"I+": "1", "I-": "16", "V+": "9", "V-": "11"}, {}):
            m.apply(pads)
        self.assertFalse([c for c in m.instrument.commands() if re.search(r"\b19\d\d\b", c)])

    def test_closed_channels_read_with_either_separator_and_nil(self):
        for separator in (";", ",", ", "):
            m = matrix(Mainframe(separator=separator))
            m.instrument.closed = {"1112", "1210", "1911"}
            self.assertEqual(m.closed(), ["1112", "1210", "1911"])
            self.assertEqual(m.pads(), ({"I+": [12], "I-": [10], "V+": [], "V-": []}, ["1911"]))
        self.assertEqual(matrix().closed(), [])

    def test_pads_found_on_spare_rows_or_twice_on_a_line_are_reported(self):
        m = matrix()
        m.instrument.closed = {"1101", "1102", "1503"}
        self.assertEqual(m.pads(), ({"I+": [1, 2], "I-": [], "V+": [], "V-": []}, ["1503"]))

    def test_backplane_relays_tied_to_the_channels_refuse_the_change_before_anything_is_switched(self):
        m = matrix()
        m.instrument.closed = {"1101", "1202"}
        m.instrument.tied = {"1104": ("1911",)}
        with self.assertRaises(RuntimeError) as caught:
            m.apply({"I+": "4", "I-": "5"})
        self.assertIn("1911", str(caught.exception))
        self.assertIn("Nothing was switched", str(caught.exception))
        self.assertEqual(m.instrument.commands(), [])
        self.assertEqual(m.instrument.closed, {"1101", "1202"})

    def test_an_entry_in_the_error_queue_with_the_pads_as_asked_is_logged_not_raised(self):
        m = matrix()
        real = m.instrument.write

        def write(message):
            real(message)
            if message.startswith("channel.exclusiveclose"):
                m.instrument.errors.append("5512\tSome status message\t10\tnil")
        m.instrument.write = write
        self.assertEqual(m.apply({"I+": "1", "I-": "2"}), ["1101", "1202"])
        self.assertIn("Some status message", m.logger.call_args[0][0])

    def test_a_timeout_clears_the_buffers_so_the_next_reply_is_not_a_late_one(self):
        m = matrix()
        real = m.instrument.query

        def query(message):
            if "getclose" in message:
                raise TimeoutError("VI_ERROR_TMO")
            return real(message)
        m.instrument.query = query
        for call in (m.closed, lambda: m.apply({"I+": "1", "I-": "2"})):
            before = m.instrument.cleared
            with self.assertRaises(TimeoutError):
                call()
            self.assertGreater(m.instrument.cleared, before)

    def test_an_error_from_the_instrument_is_raised_with_what_is_closed(self):
        m = matrix()
        m.apply({"I+": "1", "I-": "2"})
        m.instrument.errors.append("1114\tSettings conflict with interlock\t20\tnil")
        m.instrument.stuck = True
        with self.assertRaises(RuntimeError) as caught:
            m.apply({"I+": "3", "I-": "4"})
        text = str(caught.exception)
        self.assertIn("1101, 1202", text)
        self.assertIn("Keep every source off", text)

    def test_a_readback_that_differs_is_an_error_even_without_an_error_entry(self):
        m = matrix()
        m.instrument.stuck = True
        with self.assertRaises(RuntimeError) as caught:
            m.apply({"I+": "3", "I-": "4"})
        self.assertIn("Asked for 1103, 1204; the 3706A reports closed: none", str(caught.exception))

    def test_old_errors_are_read_first_and_do_not_fail_the_change(self):
        m = matrix()
        m.instrument.errors.append("-285\tTSP Syntax error at line 1\t20\tnil")
        self.assertEqual(m.apply({"I+": "1", "I-": "2"}), ["1101", "1202"])
        self.assertIn("TSP Syntax error", m.logger.call_args[0][0])

    def test_not_connected_is_said(self):
        m = app.Keithley3706Matrix(Mock())
        for call in (m.closed, m.pads, lambda: m.apply({"I+": "1"})):
            with self.assertRaises(RuntimeError) as caught:
                call()
            self.assertIn("not connected", str(caught.exception))

    def connect(self, mainframe):
        m = app.Keithley3706Matrix(Mock())

        def opened(controller, resource):
            controller.instrument, controller.identity = mainframe, "KEITHLEY INSTRUMENTS INC.,MODEL 3706A,04123456,01.56a"
            return controller.identity
        with patch.object(app.SafeVisaIdentityController, "connect", opened), patch.object(app, "release_shared_visa_manager"), patch.object(app, "release_instrument_lease"):
            return m, m.connect("GPIB0::16::INSTR")

    def test_connect_checks_the_card_and_switches_nothing(self):
        mainframe = Mainframe()
        mainframe.closed = {"1112"}
        m, identity = self.connect(mainframe)
        self.assertIn("3706A", identity)
        self.assertTrue(m.card.startswith("3730"))
        self.assertEqual(mainframe.commands(), [])
        self.assertEqual(mainframe.closed, {"1112"})
        self.assertEqual(mainframe.cleared, 1, "a device clear first: no late reply of an earlier session")
        self.assertEqual([x for x in mainframe.sent if not x.startswith("print(")], ["localnode.prompts = 0", "localnode.showerrors = 0"])

    def test_the_card_in_slot_5_is_found_and_its_channels_are_slot_5s(self):
        """User's photo of the rear panel, 2026-12-06: the 3730 is in slot 5."""
        mainframe = Mainframe(slot=5)
        mainframe.closed = {"5112"}
        m, _ = self.connect(mainframe)
        self.assertEqual((m.slot, m.card), (5, "3730,6x16 High Density Matrix,01.40e,1234567 in slot 5"))
        self.assertEqual(m.pads(), ({"I+": [12], "I-": [], "V+": [], "V-": []}, []))
        self.assertEqual(m.apply({"I+": "12", "I-": "10", "V+": "11", "V-": "13"}), ["5112", "5210", "5311", "5413"])
        self.assertEqual(mainframe.commands()[-1], 'channel.exclusiveclose("5112,5210,5311,5413")')
        self.assertEqual(mainframe.closed, {"5112", "5210", "5311", "5413"})

    def test_connect_says_when_backplane_relays_are_tied_to_the_channels(self):
        mainframe = Mainframe()
        mainframe.tied = {"1101": ("1911", "1912")}
        m, _ = self.connect(mainframe)
        self.assertIn("1911, 1912", m.logger.call_args[0][0])

    def test_disconnect_sends_nothing_and_leaves_the_relays(self):
        mainframe = Mainframe()
        mainframe.closed = {"1112", "1210"}
        m, _ = self.connect(mainframe)
        m.resource_manager = object()
        sent = list(mainframe.sent)
        with patch.object(app, "release_shared_visa_manager") as manager, patch.object(app, "release_instrument_lease") as lease:
            m.disconnect()
        self.assertEqual(mainframe.sent, sent, "no SYST:LOC, no open")
        self.assertTrue(mainframe.closed_session)
        self.assertEqual(mainframe.closed, {"1112", "1210"})
        self.assertFalse(m.connected)
        manager.assert_called_once()
        lease.assert_called_once()

    def test_connect_refuses_another_card_or_an_empty_slot(self):
        three = "3730,6x16 High Density Matrix,01.40e,1"
        for cards, word in (({}, "no Model 3730"), ({1: "3723,Dual 1x30 Reed Multiplexer,01.40e,1243657"}, "no Model 3730"),
                            ({2: three, 5: three}, "more than one Model 3730")):
            mainframe = Mainframe(cards=cards)
            with self.assertRaises(RuntimeError) as caught:
                self.connect(mainframe)
            self.assertIn(word, str(caught.exception))
            self.assertEqual(mainframe.commands(), [])
            self.assertTrue(mainframe.closed_session, "and the session is closed again")

    def test_the_identity_token_takes_a_3706a_and_a_3706_emulation(self):
        m = app.Keithley3706Matrix(Mock())
        self.assertEqual(m.identity_token, "3706")
        self.assertEqual(m.safe_off_commands, (), "connecting and disconnecting send no switching command")


class ThePage(unittest.TestCase):
    def page(self, closed=()):
        panel = ete.build_page(kepco=False)
        panel.post_ui = lambda callback: callback()
        panel.root = Mock()
        mainframe = Mainframe()
        mainframe.closed = set(closed)
        panel.rte_controllers["matrix"].instrument = mainframe
        self.logged = []
        for name, value in (("thread_log", lambda _self, message: self.logged.append(message)), ("_draw_nonlocal_series", Mock())):
            guard = patch.object(app.CombinedControlApp, name, value)
            guard.start()
            self.addCleanup(guard.stop)
        panel._update_ppms_control_ui = Mock()
        self.box = {}
        for name, answer in (("askyesno", True), ("showerror", None), ("showinfo", None), ("showwarning", None)):
            guard = patch.object(app.messagebox, name, Mock(return_value=answer))
            self.box[name] = guard.start()
            self.addCleanup(guard.stop)
        panel.rte_set_measurement("SHHV")       # the program opens on Auto-SHHV since 2026-12-19
        return panel, mainframe

    @staticmethod
    def type_pads(panel, *pads):
        for variable, pad in zip(panel.rte_matrix_pad_vars, pads):
            variable.set(pad)

    def source(self, panel, output):
        panel.ppms_instrument_controllers["6221"] = Mock(connected=True, label="Keithley 6221")
        panel.ppms_instrument_controllers["2400"] = Mock(connected=False, label="Keithley 2400")
        asked = []

        def numbers(key, command, count):
            asked.append((key, command))
            return (float(output),)
        panel._ppms_query_numbers = numbers
        return asked

    def test_the_page_has_the_matrix_its_row_and_four_pad_boxes(self):
        """The boxes start with the user's pads 11 to 14, as in 11I+_12V-_13I-_14V+ (2026-12-29: "default use 11-14")."""
        panel, _ = self.page()
        self.assertIsInstance(panel.rte_controllers["matrix"], app.Keithley3706Matrix)
        self.assertEqual(panel.rte_controllers["matrix"].owner_scope, panel.ppms_page_name)
        self.assertEqual(panel.rte_resources["matrix"].get(), "GPIB0::16::INSTR")
        self.assertIn("matrix", panel.rte_connection_widgets)
        self.assertEqual({name: v.get() for (name, _row), v in zip(app.K3706_LINES, panel.rte_matrix_pad_vars)}, {"I+": "11", "V-": "12", "I-": "13", "V+": "14"})
        boxes = [widget for widget, _state in panel.rte_matrix_widgets]
        self.assertEqual(len(boxes), 6, "four boxes, Apply pads, Open all")
        self.assertTrue(all(any(widget is w for w, _s in panel.rte_edit_widgets) for widget in boxes), "locked with the other boxes while the page is busy")

    def test_apply_with_the_6221_off_switches_and_shows_the_readback(self):
        panel, mainframe = self.page()
        asked = self.source(panel, 0)
        self.type_pads(panel, "12", "10", "11", "13")
        panel._rte_matrix_apply()
        self.assertEqual(asked, [("6221", "OUTP?")], "the 2400 is not connected: not asked")
        self.assertEqual(mainframe.closed, {"1112", "1210", "1311", "1413"})
        self.assertEqual(([v.get() for v in panel.rte_matrix_pad_vars], panel.rte_connections["matrix"].get()), (["12", "10", "11", "13"], "Pads set"))
        self.box["askyesno"].assert_not_called()
        self.box["showerror"].assert_not_called()
        self.assertFalse(panel.ppms_environment_busy)
        self.assertTrue(any("I+ 12, I- 10, V+ 11, V- 13 (as the 3706A reports)" in line for line in self.logged))

    def test_apply_is_refused_while_the_6221_output_is_on(self):
        panel, mainframe = self.page(closed=("1101", "1202"))
        self.source(panel, 1)
        self.type_pads(panel, "3", "4", "", "")
        with patch.object(panel, "_rte_dialog") as dialog:
            panel._rte_matrix_apply()
        self.assertEqual(mainframe.commands(), [], "nothing was sent to the matrix")
        self.assertEqual(mainframe.closed, {"1101", "1202"})
        self.assertIn("its output is on", dialog.call_args[0][1])
        self.assertEqual(panel.rte_connections["matrix"].get(), "Not confirmed")
        self.assertEqual([v.get() for v in panel.rte_matrix_pad_vars], ["3", "4", "", ""], "the boxes keep what was typed")

    def test_a_connected_2400_with_its_output_on_also_refuses(self):
        panel, mainframe = self.page()
        self.source(panel, 0)
        panel.ppms_instrument_controllers["2400"] = Mock(connected=True, label="Keithley 2400")
        panel._ppms_query_numbers = lambda key, command, count: (1.0 if key == "2400" else 0.0,)
        self.type_pads(panel, "3", "4", "", "")
        with patch.object(panel, "_rte_dialog") as dialog:
            panel._rte_matrix_apply()
        self.assertEqual(mainframe.commands(), [])
        self.assertIn("Keithley 2400", dialog.call_args[0][1])

    def test_without_the_6221_in_the_program_it_asks_and_no_changes_nothing(self):
        panel, mainframe = self.page()
        panel.ppms_instrument_controllers["6221"] = Mock(connected=False, label="Keithley 6221")
        panel.ppms_instrument_controllers["2400"] = Mock(connected=False, label="Keithley 2400")
        self.type_pads(panel, "3", "4", "", "")
        self.box["askyesno"].return_value = False
        panel._rte_matrix_apply()
        self.assertIn("cannot be read", self.box["askyesno"].call_args[0][1])
        self.assertEqual(mainframe.sent, [])
        self.box["askyesno"].return_value = True
        panel._rte_matrix_apply()
        self.assertEqual(mainframe.closed, {"1103", "1204"})

    def test_apply_does_nothing_during_a_scan_or_another_operation(self):
        for flag in ("ppms_field_scan_running", "ppms_environment_busy", "rte_closed"):
            panel, mainframe = self.page()
            self.source(panel, 0)
            self.type_pads(panel, "3", "4", "", "")
            setattr(panel, flag, True)
            panel._rte_matrix_apply()
            self.assertEqual(mainframe.sent, [], flag)

    def test_apply_without_the_matrix_connected_says_so(self):
        panel, _ = self.page()
        panel.rte_controllers["matrix"].instrument = None
        panel._rte_matrix_apply()
        self.assertIn("not connected", self.box["showinfo"].call_args[0][1])

    def test_a_bad_pad_is_said_and_nothing_is_sent(self):
        panel, mainframe = self.page()
        self.source(panel, 0)
        self.type_pads(panel, "5", "5", "", "")
        panel._rte_matrix_apply()
        self.assertIn("both on pad 5", self.box["showerror"].call_args[0][1])
        self.assertEqual(mainframe.sent, [])

    def test_connect_with_all_pads_open_keeps_the_pads_to_apply(self):
        panel, mainframe = self.page()
        self.source(panel, 0)
        matrix = panel.rte_controllers["matrix"]
        matrix.instrument = None

        def connect(resource):
            matrix.instrument, matrix.card = mainframe, "3730"
            return "MODEL 3706A"
        with patch.object(matrix, "connect", connect):
            panel._rte_matrix_connect()
        self.assertEqual(([v.get() for v in panel.rte_matrix_pad_vars], panel.rte_connections["matrix"].get()), (["11", "13", "14", "12"], "All pads open"))
        self.assertEqual((mainframe.commands(), mainframe.closed), ([], set()), "Connect switches nothing")
        panel._rte_matrix_apply()
        self.assertEqual((mainframe.closed, panel.rte_connections["matrix"].get()), ({"1111", "1213", "1314", "1412"}, "Pads set"))

    def test_open_all_opens_everything_and_leaves_the_boxes(self):
        panel, mainframe = self.page(closed=("1101", "1202", "1303", "1404"))
        self.source(panel, 0)
        self.type_pads(panel, "1", "2", "3", "4")
        panel._rte_matrix_apply(open_all=True)
        self.assertEqual(mainframe.closed, set())
        self.assertEqual([v.get() for v in panel.rte_matrix_pad_vars], ["", "", "", ""], "the boxes show what the 3706A reports")

    def test_open_all_is_also_refused_with_the_output_on(self):
        panel, mainframe = self.page(closed=("1101", "1202"))
        self.source(panel, 1)
        with patch.object(panel, "_rte_dialog"):
            panel._rte_matrix_apply(open_all=True)
        self.assertEqual(mainframe.closed, {"1101", "1202"})

    def test_connect_fills_the_boxes_with_the_pads_the_3706a_reports(self):
        panel, mainframe = self.page(closed=("1112", "1210"))
        matrix = panel.rte_controllers["matrix"]
        matrix.instrument = None
        self.type_pads(panel, "1", "2", "3", "4")

        def connect(resource):
            matrix.instrument, matrix.card = mainframe, "3730"
            return "MODEL 3706A"
        with patch.object(matrix, "connect", connect):
            panel._rte_matrix_connect()
        self.assertEqual(([v.get() for v in panel.rte_matrix_pad_vars], panel.rte_connections["matrix"].get()), (["12", "10", "", ""], "Connected"))
        self.assertEqual(mainframe.commands(), [])

    def test_the_rows_follow_the_avtech_rule(self):
        panel, _ = self.page()
        rows = panel.rte_matrix_rows
        self.assertEqual(len(rows), 1, "Pads boxes in the 3706A row (user, 2026-12-06: put them on the right of 3706A)")
        calls = {id(row): [] for row in rows}
        for row in rows:
            row.grid = lambda r=row: calls[id(r)].append("grid")
            row.grid_remove = lambda r=row: calls[id(r)].append("remove")
        panel.rte_matrix_rows_shown = None
        panel._rte_show_matrix_rows(False)
        self.assertEqual([calls[id(r)][-1] for r in rows], ["grid"], "connected (the stand-in instrument): shown")
        panel.rte_controllers["matrix"].instrument = None
        panel._rte_show_matrix_rows(False)
        self.assertEqual([calls[id(r)][-1] for r in rows], ["remove"], "stacked window, not connected: hidden")
        panel._rte_show_matrix_rows(True)
        self.assertEqual([calls[id(r)][-1] for r in rows], ["grid"], "two-column window: shown")

    def test_auto_shhv_shows_the_rows_in_any_window(self):
        """User, 2026-12-06: "add a new module named Auto-SHHV which make the 3706A rows always visible."."""
        panel, _ = self.page()
        rows = panel.rte_matrix_rows
        self.assertEqual(len(rows), 1, "Pads boxes in the 3706A row (user, 2026-12-06: put them on the right of 3706A)")
        calls = {id(row): [] for row in rows}
        for row in rows:
            row.grid = lambda r=row: calls[id(r)].append("grid")
            row.grid_remove = lambda r=row: calls[id(r)].append("remove")
        panel.rte_controllers["matrix"].instrument = None
        panel.rte_matrix_rows_shown = None
        panel._rte_show_matrix_rows(False)
        self.assertEqual([calls[id(r)][-1] for r in rows], ["remove"], "SHHV, stacked window, not connected: hidden")
        panel.rte_set_measurement("Auto-SHHV-1I")
        self.assertEqual([calls[id(r)][-1] for r in rows], ["grid"], "choosing Auto-SHHV shows them")
        panel._rte_show_matrix_rows(False)
        self.assertEqual([calls[id(r)][-1] for r in rows], ["grid"], "Auto-SHHV, stacked window, not connected: shown")
        panel.rte_set_measurement("SHHV")
        self.assertEqual([calls[id(r)][-1] for r in rows], ["remove"], "back on SHHV: the Avtech rule again")

    def test_auto_shhv_is_shhv_in_everything_else(self):
        self.assertEqual(app.RTE_MEASUREMENTS["Auto-SHHV-1I"], app.RTE_MEASUREMENTS["SHHV"])
        self.assertEqual(app.RTE_MEASUREMENT_START["Auto-SHHV-1I"], app.RTE_MEASUREMENT_START["SHHV"])
        self.assertIsNot(app.RTE_MEASUREMENT_START["Auto-SHHV-1I"]["settle_s"], app.RTE_MEASUREMENT_START["SHHV"]["settle_s"])
        panel, _ = self.page()
        panel.rte_set_measurement("SHHV")
        shhv = ({k: str(v) for k, v in panel._rte_tab_values().items()}, panel.ppms_simple_mode.get(), panel._rte_run_name())
        panel.rte_set_measurement("Auto-SHHV-1I")
        auto = ({k: str(v) for k, v in panel._rte_tab_values().items()}, panel.ppms_simple_mode.get(), panel._rte_run_name())
        self.assertEqual(auto, shhv, "same boxes, same scan, and runs named SHHV (files SHHV_..., as the analysis scripts read)")
        self.assertEqual(panel.rte_measurement, "Auto-SHHV-1I")

    def test_the_pad_boxes_are_the_same_on_every_tab(self):
        panel, _ = self.page()
        self.type_pads(panel, "12", "10", "11", "13")
        for name in ("PHE", "Switch-IP", "SHHV"):
            panel.rte_set_measurement(name)
            self.assertEqual([v.get() for v in panel.rte_matrix_pad_vars], ["12", "10", "11", "13"], name)

    def test_the_scan_columns_are_the_pads_read_back_not_the_boxes(self):
        panel, mainframe = self.page(closed=("1112", "1210", "1311", "1413"))
        self.type_pads(panel, "1", "2", "3", "4")
        panel._rte_log, panel._rte_log_check = Mock(), Mock()
        self.assertEqual(panel._rte_scan_matrix_columns("Field"), dict(pad_i_plus=12, pad_i_minus=10, pad_v_plus=11, pad_v_minus=13))
        self.assertEqual(mainframe.commands(), [], "a scan reads the matrix, it switches nothing")
        panel._rte_log.assert_called_once_with("matrix_read", connected=True, also_closed="", pad_i_plus=12, pad_i_minus=10, pad_v_plus=11, pad_v_minus=13)

    def test_the_scan_columns_are_blank_without_the_matrix_or_when_it_cannot_be_read(self):
        blank = dict(pad_i_plus="", pad_i_minus="", pad_v_plus="", pad_v_minus="")
        panel, mainframe = self.page(closed=("1112",))
        panel._rte_log, panel._rte_log_check = Mock(), Mock()
        mainframe.query = Mock(side_effect=RuntimeError("VI_ERROR_TMO"))
        self.assertEqual(panel._rte_scan_matrix_columns("Field"), blank)
        self.assertEqual(panel._rte_log.call_args_list[0], unittest.mock.call("matrix_read", connected=True, error="VI_ERROR_TMO"))
        self.assertTrue(any("could not be read (VI_ERROR_TMO)" in line for line in self.logged))
        panel.rte_controllers["matrix"].instrument = None
        self.assertEqual(panel._rte_scan_matrix_columns("Field"), blank)
        self.assertEqual(panel._rte_log.call_args[1], dict(connected=False))

    def test_open_voltage_lines_are_blank_and_the_scan_may_run(self):
        panel, _ = self.page(closed=("1101", "1202"))
        panel._rte_log, panel._rte_log_check = Mock(), Mock()
        self.assertEqual(panel._rte_scan_matrix_columns("Field"), dict(pad_i_plus=1, pad_i_minus=2, pad_v_plus="", pad_v_minus=""))

    def test_a_scan_is_not_run_on_a_current_path_that_is_not_one_pad_each(self):
        for closed, word in ((("1101",), "not on exactly one pad"), (("1202", "1303"), "not on exactly one pad"), (("1101", "1102", "1203"), "not on exactly one pad"),
                             (("1105", "1205"), "on the same pad"), (("1101", "1202", "1911"), "other channels are closed too (1911)"), (("1101", "1202", "1503"), "1503"), ((), "not on exactly one pad")):
            panel, mainframe = self.page(closed=closed)
            panel._rte_log, panel._rte_log_check = Mock(), Mock()
            with self.assertRaises(RuntimeError) as caught:
                panel._rte_scan_matrix_columns("Field")
            self.assertIn(word, str(caught.exception), closed)
            self.assertIn("scan not run", str(caught.exception))
            self.assertEqual(panel._rte_log.call_args_list[0][0], ("matrix_read",), "what was found is in the run log")
            self.assertEqual(mainframe.commands(), [])

    def test_disconnect_says_the_pads_are_no_longer_known(self):
        panel, mainframe = self.page(closed=("1101", "1202"))
        self.type_pads(panel, "1", "2", "", "")
        with patch.object(app, "release_shared_visa_manager"), patch.object(app, "release_instrument_lease"):
            panel._rte_matrix_disconnect()
        self.assertEqual(([v.get() for v in panel.rte_matrix_pad_vars], panel.rte_connections["matrix"].get()), (["11", "13", "14", "12"], "Not connected"))
        self.assertEqual(mainframe.commands(), [])
        self.assertEqual(mainframe.closed, {"1101", "1202"})


class TheRows(ete.RunLogBase):
    def test_a_field_scan_saves_the_pads_in_every_row_after_the_stage_columns(self):
        h = self.make_mode("Field", ("0", "1", "1"))
        mainframe = Mainframe()
        mainframe.closed = {"1112", "1210", "1311", "1413"}
        h.panel.rte_controllers["matrix"].instrument = mainframe
        self.start(h)
        h.showerror.assert_not_called()
        rows = self.rows(h)
        self.assertEqual({(r["pad_i_plus"], r["pad_i_minus"], r["pad_v_plus"], r["pad_v_minus"]) for r in rows}, {("12", "10", "11", "13")})
        header = list(rows[0])
        at = header.index("stage_steps_per_degree")
        self.assertEqual(header[at + 1:at + 5], list(app.K3706_PAD_COLUMNS))
        (read,) = [e for e in self.events(h) if e["event"] == "matrix_read"]
        self.assertEqual((read["connected"], read["pad_i_plus"], read["pad_v_minus"]), (True, 12, 13))
        self.assertEqual(mainframe.commands(), [], "the scan switched nothing")
        self.assertEqual(mainframe.closed, {"1112", "1210", "1311", "1413"}, "and the pads stay closed after it")

    def test_without_the_matrix_the_pad_columns_are_blank_and_the_scan_runs(self):
        h = self.make_mode("Field", ("0", "1", "1"))
        self.start(h)
        h.showerror.assert_not_called()
        rows = self.rows(h)
        self.assertEqual(len(rows), 3)
        self.assertEqual({(r["pad_i_plus"], r["pad_i_minus"], r["pad_v_plus"], r["pad_v_minus"]) for r in rows}, {("", "", "", "")})
        (read,) = [e for e in self.events(h) if e["event"] == "matrix_read"]
        self.assertEqual(read["connected"], False)

    def test_a_scan_with_the_current_line_open_does_not_run_and_ends_zeroed(self):
        h = self.make_mode("Field", ("0", "1", "1"))
        mainframe = Mainframe()
        mainframe.closed = {"1112"}
        h.panel.rte_controllers["matrix"].instrument = mainframe
        self.start(h)
        self.assertIn("scan not run", " ".join(str(c) for c in h.showerror.call_args_list))
        self.assertEqual(h.panel.ppms_field_scan_rows, [])
        self.assertFalse(h.panel.ppms_field_scan_running)
        self.assertEqual([entry for entry in h.log if entry[0] == "6221" and entry[1] == "current"], [], "the 6221 was not given its current")
        self.assertEqual(mainframe.commands(), [])

    def test_an_angle_scan_saves_the_pads_too(self):
        h = self.make()
        mainframe = Mainframe()
        mainframe.closed = {"1103", "1204"}
        h.panel.rte_controllers["matrix"].instrument = mainframe
        self.start(h)
        rows = self.rows(h)
        self.assertTrue(rows)
        self.assertEqual({(r["pad_i_plus"], r["pad_i_minus"], r["pad_v_plus"], r["pad_v_minus"]) for r in rows}, {("3", "4", "", "")})


if __name__ == "__main__":
    unittest.main()
