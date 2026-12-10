"""The LS643's temperature state, a line under the field lines (user, 2026-12-09: "add a
temperature status show of LS643 & LS648 in RT & FMR program
correspondingly", then "warning if it exceed 35 degree").

The 643 sends no temperature over GPIB (its manual's command list has no such
query; the number is on its front panel only), so there is no 35 °C warning.
It reports two bits of ERST?, which the program reads already: "temperature
high" (cold plate above 40 °C: the supply sets its output to 0 A) and
"temperature fault" (above 45 °C: it turns itself off).  The line shows which
side of 40 °C the supply is on, and turns red with a line in the log when
either bit is set.  Nothing new is sent to the supply.

Where: beside the 2400's row in the stacked window (under Field G) and beside
the Avtech row in the two-column one, where it takes no width and no row
(right of Set field, tried first, the row no longer fitted either window).

Stand-ins for the line, its label and the supply; the real window on GitHub's
machines only."""
import inspect
import tkinter as tk
import unittest

from test_ppms_motor_debug import app

LS643 = app.RTE_MAGNET_CHOICES[1]


class Variable:
    def __init__(self, value=""):
        self.value = value

    def set(self, value):
        self.value = value

    def get(self):
        return self.value


class Label:
    def __init__(self):
        self.options = {}

    def configure(self, **options):
        self.options.update(options)


class Supply:
    short_label = "LS643"

    def __init__(self, connected=True, hardware=0, operational=0):
        self.connected = connected
        self.reading = dict(hardware_errors=hardware, operational_errors=operational)


def panel(supply, choice=LS643):
    p = object.__new__(app.RTEPanel)
    p.rte_magnet_temperature, p.rte_magnet_temperature_label = Variable(), Label()
    p.rte_controllers = {"lakeshore": supply}
    p.rte_magnet_choice = choice
    p.ppms_page_name = "RT"
    p.logged = []
    p.thread_log = p.logged.append
    return p


class TheLine(unittest.TestCase):
    def test_the_bits_are_the_error_tables_temperature_bits(self):
        self.assertEqual(app.LAKESHORE_HARDWARE_ERRORS[app.LAKESHORE_TEMPERATURE_FAULT_BIT], "temperature fault")
        self.assertEqual(app.LAKESHORE_OPERATIONAL_ERRORS[app.LAKESHORE_TEMPERATURE_HIGH_BIT], "temperature high")

    def test_one_line_for_each_state(self):
        status = app.lakeshore_temperature_status
        self.assertEqual(status(dict(hardware_errors=0, operational_errors=0), "LS643"), ("LS643 temp < 40 °C", "ok"))
        self.assertEqual(status(dict(hardware_errors=0, operational_errors=4), "LS643"), ("LS643 temp > 40 °C", "high"))
        self.assertEqual(status(dict(hardware_errors=16, operational_errors=0), "LS643"), ("LS643 temp > 45 °C", "fault"))
        self.assertEqual(status(dict(hardware_errors=16, operational_errors=4), "LS648"), ("LS648 temp > 45 °C", "fault"))
        # Every other error bit says nothing about the temperature.
        self.assertEqual(status(dict(hardware_errors=0b101111, operational_errors=0b11111011), "LS643")[1], "ok")
        # No reading: not connected, or not read yet.
        self.assertEqual(status(None, "LS643"), ("LS643 temp --", "unknown"))
        self.assertEqual(status({}, "LS643"), ("LS643 temp --", "unknown"))

    def test_every_line_fits_the_label(self):
        for reading in (None, dict(), dict(hardware_errors=16), dict(operational_errors=4)):
            for label in ("LS643", "LS648"):
                self.assertLessEqual(len(app.lakeshore_temperature_status(reading, label)[0]), app.LAKESHORE_TEMPERATURE_LABEL_CHARS)


class ThePage(unittest.TestCase):
    def test_below_40_is_shown_plain(self):
        p = panel(Supply())
        p._rte_show_magnet_temperature()
        self.assertEqual(p.rte_magnet_temperature.get(), "LS643 temp < 40 °C")
        self.assertEqual(p.rte_magnet_temperature_label.options, {"foreground": ""})
        self.assertEqual(p.logged, [])

    def test_temperature_high_is_red_and_logged_once(self):
        supply = Supply(operational=4)
        p = panel(supply)
        for _ in range(3):
            p._rte_show_magnet_temperature()
        self.assertEqual(p.rte_magnet_temperature.get(), "LS643 temp > 40 °C")
        self.assertEqual(p.rte_magnet_temperature_label.options, {"foreground": app.THEME_COLORS["danger"]})
        self.assertEqual(len(p.logged), 1)
        self.assertIn("WARNING: LS643 temperature high", p.logged[0])
        self.assertIn("above 40 °C", p.logged[0])
        self.assertTrue(p.logged[0].startswith("RT "))
        # Cooled down: plain again; hot again: a new line in the log.
        supply.reading = dict(hardware_errors=0, operational_errors=0)
        p._rte_show_magnet_temperature()
        self.assertEqual(p.rte_magnet_temperature_label.options, {"foreground": ""})
        supply.reading = dict(hardware_errors=0, operational_errors=4)
        p._rte_show_magnet_temperature()
        self.assertEqual(len(p.logged), 2)

    def test_temperature_fault_is_red_and_logged(self):
        p = panel(Supply(hardware=16, operational=4))
        p._rte_show_magnet_temperature()
        self.assertEqual(p.rte_magnet_temperature.get(), "LS643 temp > 45 °C")
        self.assertEqual(p.rte_magnet_temperature_label.options, {"foreground": app.THEME_COLORS["danger"]})
        self.assertEqual(len(p.logged), 1)
        self.assertIn("temperature fault", p.logged[0])
        self.assertIn("turns itself off", p.logged[0])

    def test_not_connected_shows_no_state(self):
        p = panel(Supply(connected=False, operational=4))
        p._rte_show_magnet_temperature()
        self.assertEqual(p.rte_magnet_temperature.get(), "LS643 temp --")
        self.assertEqual(p.rte_magnet_temperature_label.options, {"foreground": ""})
        self.assertEqual(p.logged, [])

    def test_with_the_kepco_chosen_the_line_is_empty(self):
        p = panel(Supply(operational=4), choice=app.MAGNET_SUPPLY_KEPCO)
        p._rte_show_magnet_temperature()
        self.assertEqual(p.rte_magnet_temperature.get(), "")
        self.assertEqual(p.rte_magnet_temperature_label.options, {"foreground": ""})
        self.assertEqual(p.logged, [])

    def test_a_page_without_the_line_is_left_alone(self):
        p = object.__new__(app.RTEPanel)
        self.assertIsNone(p._rte_show_magnet_temperature())

    def test_nothing_is_sent_to_the_supply(self):
        source = inspect.getsource(app.RTEPanel._rte_show_magnet_temperature) + inspect.getsource(app.lakeshore_temperature_show)
        for word in ("read_state", "_number", "query", "write", "ERST"):
            self.assertNotIn(word, source)

    def test_the_line_is_built_with_the_live_lines_and_follows_the_supplys_live_line(self):
        source = inspect.getsource(app.RTEPanel.build_ppms_ui).replace('"', "'")
        self.assertIn("ttk.Label(live_parent, textvariable=self.rte_magnet_temperature, width=LAKESHORE_TEMPERATURE_LABEL_CHARS)", source)
        self.assertIn("self.rte_magnet_temperature_label.grid(row=3, column=6", source)
        self.assertIn("self.rte_drive_live.trace_add('write', lambda *_: self._rte_show_magnet_temperature())", source)
        # ... and moves with them between the stacked and the two-column layout.
        source = inspect.getsource(app.RTEPanel._rte_arrange_connection_columns).replace('"', "'")
        self.assertIn("temperature.grid(in_=instruments if side else rack, row=4 if side else 3, column=1 if side else 6, columnspan=2 if side else 1", source)


class TheWindow(unittest.TestCase):
    """The real window (GitHub's machines; no display, no test)."""

    @classmethod
    def setUpClass(cls):
        from lab_screen import build_lab_app
        try:
            cls.root = tk.Tk()
        except tk.TclError as error:
            raise unittest.SkipTest(f"no display: {error}")
        cls.a = build_lab_app(app, cls.root)
        cls.root.update()

    @classmethod
    def tearDownClass(cls):
        cls.a.closing = True
        try:
            cls.a.safe_close_hardware()
        finally:
            cls.root.destroy()

    def show(self, width):
        from lab_screen import lab_window
        self.root.geometry(f"{width}x{lab_window(self.a)[1]}+0+0")
        for _ in range(4):
            self.root.update()
        self.assertEqual(self.root.winfo_width(), width)

    def test_the_line_takes_no_width_and_no_row(self):
        """Stacked (the 1101 px window): beside the 2400's row, under Field G.  Two columns (2000 px): beside the
        Avtech row, under the LS475's line.  In both it is inside a row that was there, and inside the box."""
        from lab_screen import LAB_WIDE, lab_window
        panel_ = self.a.rte_panel
        label, set_field = panel_.rte_magnet_temperature_label, panel_.rte_set_field_button
        field_line = next(w for w in panel_.rte_measurement_frame.winfo_children()
                          if isinstance(w, tk.ttk.Label) and str(w.cget("textvariable")) == str(panel_.rte_field_live))
        middle = lambda widget: widget.winfo_rooty() + widget.winfo_height() / 2
        box = panel_.rte_measurement_frame
        try:
            for width in (lab_window(self.a)[0], LAB_WIDE, lab_window(self.a)[0]):
                self.show(width)
                wide = width == LAB_WIDE
                with self.subTest(width=width):
                    self.assertIs(box._pair_side_by_side, wide)
                    self.assertTrue(label.winfo_ismapped())
                    self.assertEqual(int(label.cget("width")), app.LAKESHORE_TEMPERATURE_LABEL_CHARS)
                    self.assertGreaterEqual(label.winfo_width(), label.winfo_reqwidth(), "squeezed")
                    self.assertLessEqual(label.winfo_rootx() + label.winfo_width(), box.winfo_rootx() + box.winfo_width())
                    self.assertEqual(label.winfo_rootx(), field_line.winfo_rootx(), "in the live lines' column")
                    self.assertGreaterEqual(label.winfo_rooty(), set_field.winfo_rooty() + set_field.winfo_height() - 2)
                    beside = panel_.rte_avtech_row if wide else panel_.ppms_device_resource_widgets["2400"]
                    self.assertLessEqual(abs(middle(label) - middle(beside)), 8)
                    self.assertGreater(label.winfo_rootx(), beside.winfo_rootx() + beside.winfo_width() - 2)
                    # No row of its own: it is inside the row of the connection beside it, and no taller.
                    self.assertLessEqual(label.winfo_height(), beside.winfo_height() + 2)
                    self.assertGreaterEqual(label.winfo_rooty(), beside.winfo_rooty() - 4)
                    self.assertLessEqual(label.winfo_rooty() + label.winfo_height(), beside.winfo_rooty() + beside.winfo_height() + 4)
        finally:
            self.show(lab_window(self.a)[0])

    def test_the_line_follows_the_supply(self):
        panel_ = self.a.rte_panel
        label = panel_.rte_magnet_temperature_label
        real, choice = panel_.rte_controllers["lakeshore"], panel_.__dict__.get("rte_magnet_choice")
        try:
            # With the KEPCO chosen there is no line.
            panel_.rte_magnet_choice = app.MAGNET_SUPPLY_KEPCO
            panel_.rte_drive_live.set("KEPCO: no output command sent")
            self.assertEqual(panel_.rte_magnet_temperature.get(), "")
            panel_.rte_magnet_choice = LS643
            panel_.rte_controllers["lakeshore"] = supply = Supply()
            panel_.rte_drive_live.set("+1.000 A (set +1.000) 2.00 V")
            self.assertEqual(panel_.rte_magnet_temperature.get(), "LS643 temp < 40 °C")
            plain = str(label.cget("foreground"))
            supply.reading = dict(hardware_errors=0, operational_errors=4)
            panel_.rte_drive_live.set("+0.000 A (set +0.000) 0.00 V")
            self.assertEqual(panel_.rte_magnet_temperature.get(), "LS643 temp > 40 °C")
            self.assertEqual(str(label.cget("foreground")), app.THEME_COLORS["danger"])
            supply.reading = dict(hardware_errors=0, operational_errors=0)
            panel_.rte_drive_live.set("+0.000 A (set +0.000) 0.00 V")
            self.assertEqual(str(label.cget("foreground")), plain)
            supply.connected = False
            panel_.rte_drive_live.set("LS643: not connected")
            self.assertEqual(panel_.rte_magnet_temperature.get(), "LS643 temp --")
        finally:
            panel_.rte_controllers["lakeshore"] = real
            if choice is None:
                panel_.__dict__.pop("rte_magnet_choice", None)
            else:
                panel_.rte_magnet_choice = choice
            panel_.rte_magnet_temperature_level = None
            panel_._rte_show_magnet_choice()
            self.root.update()


if __name__ == "__main__":
    unittest.main()
