"""The Keithley 3706A with a Model 3730 6x16 matrix card in Transport_PPMS2_Magnon, as in Transport_RT (user, 2026-12-07:
"also add 3706A in it like the RT program"); the controller's tests are Transport_RT's.  Originally (user, 2026-12-06: "I'm planning to switch
with it, the current and voltage pins of a cross from Transport_RT"; "Four pad boxes"; "use GPIB pls"; wiring agreed:
row 1 = I+, row 2 = I-, row 3 = V+, row 4 = V-, column N = pad N).

The instrument here is a stand-in that answers the TSP commands the program sends as the Series 3700A Reference Manual
(3700AS-901-01 Rev. B) describes them; nothing in these tests has been run on the real mainframe."""
import re
import unittest
import unittest.mock
from unittest.mock import Mock, patch

import magnon_test_support as support
from magnon_test_support import app


def setUpModule():
    support.install_guards()


def tearDownModule():
    support.remove_guards()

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
        self.assertEqual((tuple(app.K3706_SLOTS), app.K3706_CARD, app.K3706_COLUMNS), ((1, 2, 3, 4, 5, 6), "3730", 16))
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
    """The page of the measurement tabs has the matrix, its row (address, Connect, Disconnect, four pad boxes, Apply
    pads, Open all), and every scan writes the pad columns: blank without the matrix."""

    def setUp(self):
        self.shell, _link = support.attach_link(self)
        self.panel = support.build_page(self.shell)
        self.addCleanup(self.panel.ppms_executor.shutdown, wait=False)

    def test_the_page_has_the_matrix_its_row_and_four_empty_pad_boxes(self):
        panel = self.panel
        self.assertIsInstance(panel.rte_controllers["matrix"], app.Keithley3706Matrix)
        self.assertEqual(panel.rte_resources["matrix"].get(), app.K3706_DEFAULT_RESOURCE)
        self.assertEqual([variable.get() for variable in panel.rte_matrix_pad_vars], ["", "", "", ""])
        self.assertEqual(len(panel.rte_matrix_widgets), 6, "four pad boxes, Apply pads and Open all")
        self.assertIn("matrix", panel.rte_connection_widgets)
        self.assertEqual(app.RTE_MATRIX_TABS, (), "no Auto-SHHV tab here")

    def test_the_scan_columns_are_blank_without_the_matrix(self):
        with patch.object(self.panel, "_rte_log"), patch.object(self.panel, "_rte_log_check", create=True):
            self.assertEqual(self.panel._rte_scan_matrix_columns("Field"), dict.fromkeys(app.K3706_PAD_COLUMNS, ""))

    def test_apply_without_the_matrix_connected_says_so(self):
        with patch.object(app.messagebox, "showinfo") as info:
            self.panel._rte_matrix_apply()
        self.assertIn("not connected", info.call_args[0][1])


if __name__ == "__main__":
    unittest.main()
