"""The Lake Shore supply's temperature state right of Set field, on the FMR
page (LS648) and the STFMR page (LS643 or LS648) (user, 2026-12-09: "add a
temperature status show of LS643 & LS648 in RT & FMR program
correspondingly", then "warning if it exceed 35 degree").

The 643 and the 648 send no temperature over GPIB (their manuals' command
lists have no such query; the number is on the front panel only), so there is
no 35 °C warning.  They report two bits of ERST?, which the program reads
already: "temperature high" (cold plate above 40 °C: the supply sets its
output to 0 A) and "temperature fault" (above 45 °C: it turns itself off).
The line shows which side of 40 °C the supply is on, and turns red with a line
in the log when either bit is set.  Nothing new is sent to the supply.

Stand-ins for the line, its label and the supply; the real window on GitHub's
machines only."""
import inspect
import tkinter as tk
import unittest

from test_ppms_motor_debug import app

PAGES = (("stfmr", "FMR ", False), ("stfmr_lockin", "STFMR ", True))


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
    def __init__(self, short_label="LS648", connected=True, hardware=0, operational=0):
        self.short_label = short_label
        self.connected = connected
        self.reading = dict(hardware_errors=hardware, operational_errors=operational)


def window(prefix, supply, choice="Lake Shore"):
    a = object.__new__(app.CombinedControlApp)
    setattr(a, prefix + "_magnet_temperature_var", Variable())
    setattr(a, prefix + "_magnet_temperature_label", Label())
    setattr(a, prefix + "_controllers", {"lakeshore": supply})
    setattr(a, prefix + "_magnet_choice", choice)
    a.logged = []
    a.thread_log = a.logged.append
    return a


def line(a, prefix):
    return getattr(a, prefix + "_magnet_temperature_var").get(), getattr(a, prefix + "_magnet_temperature_label").options


class TheLine(unittest.TestCase):
    def test_the_bits_are_the_error_tables_temperature_bits(self):
        self.assertEqual(app.LAKESHORE_HARDWARE_ERRORS[app.LAKESHORE_TEMPERATURE_FAULT_BIT], "temperature fault")
        self.assertEqual(app.LAKESHORE_OPERATIONAL_ERRORS[app.LAKESHORE_TEMPERATURE_HIGH_BIT], "temperature high")

    def test_one_line_for_each_state(self):
        status = app.lakeshore_temperature_status
        self.assertEqual(status(dict(hardware_errors=0, operational_errors=0), "LS648"), ("LS648 temp < 40 °C", "ok"))
        self.assertEqual(status(dict(hardware_errors=0, operational_errors=4), "LS648"), ("LS648 temp > 40 °C", "high"))
        self.assertEqual(status(dict(hardware_errors=16, operational_errors=0), "LS648"), ("LS648 temp > 45 °C", "fault"))
        self.assertEqual(status(dict(hardware_errors=16, operational_errors=4), "LS643"), ("LS643 temp > 45 °C", "fault"))
        # Every other error bit says nothing about the temperature.
        self.assertEqual(status(dict(hardware_errors=0b101111, operational_errors=0b11111011), "LS648")[1], "ok")
        # No reading: not connected, or not read yet.
        self.assertEqual(status(None, "LS648"), ("LS648 temp --", "unknown"))
        self.assertEqual(status({}, "LS648"), ("LS648 temp --", "unknown"))

    def test_every_line_fits_the_label(self):
        for reading in (None, dict(), dict(hardware_errors=16), dict(operational_errors=4)):
            for label in ("LS643", "LS648"):
                self.assertLessEqual(len(app.lakeshore_temperature_status(reading, label)[0]), app.LAKESHORE_TEMPERATURE_LABEL_CHARS)


class ThePages(unittest.TestCase):
    def test_below_40_is_shown_plain(self):
        for prefix, _page, lockin in PAGES:
            with self.subTest(page=prefix):
                a = window(prefix, Supply())
                a._show_stfmr_magnet_temperature(lockin=lockin)
                self.assertEqual(line(a, prefix), ("LS648 temp < 40 °C", {"foreground": ""}))
                self.assertEqual(a.logged, [])

    def test_temperature_high_is_red_and_logged_once(self):
        for prefix, page, lockin in PAGES:
            with self.subTest(page=prefix):
                supply = Supply("LS643", operational=4)
                a = window(prefix, supply)
                for _ in range(3):
                    a._show_stfmr_magnet_temperature(lockin=lockin)
                self.assertEqual(line(a, prefix), ("LS643 temp > 40 °C", {"foreground": app.THEME_COLORS["danger"]}))
                self.assertEqual(len(a.logged), 1)
                self.assertTrue(a.logged[0].startswith(page + "WARNING: LS643 temperature high"), a.logged[0])
                self.assertIn("above 40 °C", a.logged[0])
                # Cooled down: plain again; hot again: a new line in the log.
                supply.reading = dict(hardware_errors=0, operational_errors=0)
                a._show_stfmr_magnet_temperature(lockin=lockin)
                self.assertEqual(line(a, prefix)[1], {"foreground": ""})
                supply.reading = dict(hardware_errors=0, operational_errors=4)
                a._show_stfmr_magnet_temperature(lockin=lockin)
                self.assertEqual(len(a.logged), 2)

    def test_temperature_fault_is_red_and_logged(self):
        for prefix, _page, lockin in PAGES:
            with self.subTest(page=prefix):
                a = window(prefix, Supply(hardware=16, operational=4))
                a._show_stfmr_magnet_temperature(lockin=lockin)
                self.assertEqual(line(a, prefix), ("LS648 temp > 45 °C", {"foreground": app.THEME_COLORS["danger"]}))
                self.assertEqual(len(a.logged), 1)
                self.assertIn("temperature fault", a.logged[0])
                self.assertIn("turns itself off", a.logged[0])

    def test_not_connected_shows_no_state(self):
        for prefix, _page, lockin in PAGES:
            with self.subTest(page=prefix):
                a = window(prefix, Supply(connected=False, operational=4))
                a._show_stfmr_magnet_temperature(lockin=lockin)
                self.assertEqual(line(a, prefix), ("LS648 temp --", {"foreground": ""}))
                self.assertEqual(a.logged, [])

    def test_with_the_kepco_chosen_the_line_is_empty(self):
        for prefix, _page, lockin in PAGES:
            with self.subTest(page=prefix):
                a = window(prefix, Supply(operational=4), choice=app.MAGNET_SUPPLY_KEPCO)
                a._show_stfmr_magnet_temperature(lockin=lockin)
                self.assertEqual(line(a, prefix), ("", {"foreground": ""}))
                self.assertEqual(a.logged, [])

    def test_a_page_without_the_line_is_left_alone(self):
        a = object.__new__(app.CombinedControlApp)
        self.assertIsNone(a._show_stfmr_magnet_temperature())
        self.assertIsNone(a._show_stfmr_magnet_temperature(lockin=True))

    def test_each_page_writes_its_own_line(self):
        a = window("stfmr", Supply("LS648", operational=4))
        setattr(a, "stfmr_lockin_magnet_temperature_var", Variable("untouched"))
        a._show_stfmr_magnet_temperature()
        self.assertEqual(a.stfmr_lockin_magnet_temperature_var.get(), "untouched")
        self.assertEqual(a.stfmr_magnet_temperature_level, "high")
        self.assertNotIn("stfmr_lockin_magnet_temperature_level", a.__dict__)

    def test_the_line_is_written_wherever_the_supplys_state_is_shown(self):
        # The FMR page's supply state, and the STFMR page's (one method for both of its supplies): on a page with
        # no state boxes yet the line is written and the rest is skipped.
        a = window("stfmr", Supply(operational=4))
        a._show_stfmr_lakeshore_state()
        self.assertEqual(a.stfmr_magnet_temperature_var.get(), "LS648 temp > 40 °C")
        a = window("stfmr_lockin", Supply("LS643"))
        a._show_stfmr_lockin_kepco_state()
        self.assertEqual(a.stfmr_lockin_magnet_temperature_var.get(), "LS643 temp < 40 °C")
        # ... and when the supply is chosen.
        for name, call in (("_stfmr_show_magnet_choice", "self._show_stfmr_magnet_temperature()"),
                           ("_stfmr_lockin_show_magnet_choice", "self._show_stfmr_magnet_temperature(lockin=True)")):
            self.assertIn(call, inspect.getsource(getattr(app.CombinedControlApp, name)))

    def test_nothing_is_sent_to_the_supply(self):
        source = inspect.getsource(app.CombinedControlApp._show_stfmr_magnet_temperature) + inspect.getsource(app.lakeshore_temperature_show)
        for word in ("read_state", "_number", "query", "write", "ERST"):
            self.assertNotIn(word, source)

    def test_the_line_is_built_right_of_set_field_on_both_pages(self):
        for builder, prefix in (("build_stfmr_ui", "stfmr"), ("build_stfmr_lockin_ui", "stfmr_lockin")):
            source = inspect.getsource(getattr(app.CombinedControlApp, builder)).replace('"', "'")
            self.assertIn(f"ttk.Label(field_row, textvariable=self.{prefix}_magnet_temperature_var, width=LAKESHORE_TEMPERATURE_LABEL_CHARS)", source)
            self.assertIn(f"self.{prefix}_magnet_temperature_label.grid(row=0, column=5", source)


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

    def test_the_line_is_right_of_set_field_and_follows_the_supply(self):
        a = self.a
        for prefix, button in (("stfmr", a.stfmr_set_field_button), ("stfmr_lockin", a.stfmr_lockin_set_field_button)):
            with self.subTest(page=prefix):
                label, variable = getattr(a, prefix + "_magnet_temperature_label"), getattr(a, prefix + "_magnet_temperature_var")
                self.assertEqual(str(label.master), str(button.master))
                self.assertEqual(int(label.grid_info()["row"]), int(button.grid_info()["row"]))
                self.assertGreater(int(label.grid_info()["column"]), int(button.grid_info()["column"]))
                self.assertEqual(int(label.cget("width")), app.LAKESHORE_TEMPERATURE_LABEL_CHARS)
                controllers, lockin = getattr(a, prefix + "_controllers"), prefix == "stfmr_lockin"
                real, choice = controllers["lakeshore"], a.__dict__.get(prefix + "_magnet_choice")
                try:
                    setattr(a, prefix + "_magnet_choice", app.MAGNET_SUPPLY_KEPCO)
                    a._show_stfmr_magnet_temperature(lockin=lockin)
                    self.assertEqual(variable.get(), "")
                    setattr(a, prefix + "_magnet_choice", "Lake Shore")
                    controllers["lakeshore"] = supply = Supply()
                    a._show_stfmr_magnet_temperature(lockin=lockin)
                    self.assertEqual(variable.get(), "LS648 temp < 40 °C")
                    plain = str(label.cget("foreground"))
                    supply.reading = dict(hardware_errors=0, operational_errors=4)
                    a._show_stfmr_magnet_temperature(lockin=lockin)
                    self.assertEqual(variable.get(), "LS648 temp > 40 °C")
                    self.assertEqual(str(label.cget("foreground")), app.THEME_COLORS["danger"])
                    supply.reading = dict(hardware_errors=0, operational_errors=0)
                    a._show_stfmr_magnet_temperature(lockin=lockin)
                    self.assertEqual(str(label.cget("foreground")), plain)
                finally:
                    controllers["lakeshore"] = real
                    if choice is None:
                        a.__dict__.pop(prefix + "_magnet_choice", None)
                    else:
                        setattr(a, prefix + "_magnet_choice", choice)
                    setattr(a, prefix + "_magnet_temperature_level", None)
                    a._show_stfmr_magnet_temperature(lockin=lockin)
                    self.root.update()


if __name__ == "__main__":
    unittest.main()
