"""One connections panel above the tabs (user, 2026-12-10: "make the
connections panel common like RT & PPMS-magnon pls"; by dialog: each
instrument once, and the two LS475 rows were the same gaussmeter).

The magnet supply (KEPCO 4886, LS643 or LS648) and the LS475 are connected
once and used by the FMR, FMR frequency and STFMR tabs: the STFMR page's
controllers and address boxes for them are the FMR page's.  While one page
uses the magnet (a scan, a ramp, a field held, the stage turning) the other
page waits, either page's Zero / OFF acts on the page that is using it, and
at closing the supply is zeroed and disconnected by one page only.

Window-free: the real methods run on bare objects; the panel's place and
size in a real window are checked by test_stfmr_field_output on GitHub."""
import inspect
import unittest
from unittest import mock

from test_ppms_motor_debug import app

App = app.CombinedControlApp


def bare(**state):
    a = object.__new__(App)
    a.closing = False
    a.__dict__.update(state)
    return a


class TheSharing(unittest.TestCase):
    def test_the_three_shared_instruments(self):
        self.assertEqual(app.FMR_SHARED_INSTRUMENTS, ("kepco", "gauss", "lakeshore"))

    def test_the_stfmr_page_is_given_the_fmr_pages_controllers_and_address_boxes(self):
        made = inspect.getsource(App.__init__).replace("'", '"')
        self.assertIn("**{key: self.stfmr_controllers[key] for key in FMR_SHARED_INSTRUMENTS},", made)
        self.assertIn("self.stfmr_lockin_resource_vars.update({key: self.stfmr_resource_vars[key] for key in FMR_SHARED_INSTRUMENTS})", made)
        self.assertNotIn('LakeShoreMagnetSupplyController(self.thread_log, "643", owner_scope="STFMR")', made)
        # one choice, starting where the FMR page started: on the LS648
        self.assertIn('self.stfmr_magnet_choice = "LS648"', made)
        self.assertIn("self.stfmr_lockin_magnet_choice = self.stfmr_magnet_choice", made)
        self.assertIn("self.stfmr_lockin_magnet_choice_var = tk.StringVar(value=self.stfmr_magnet_choice_var.get())", made)

    def test_the_rows_are_built_in_the_panel_and_the_twins_out_of_sight(self):
        ui = inspect.getsource(App.build_ui).replace("'", '"')
        self.assertIn('self.fmr_connection_frame = ttk.LabelFrame(self.root, text="Instrument connections"', ui)
        self.assertIn("self.fmr_connection_frame.grid(row=0, column=0", ui)
        self.assertIn("self.notebook.grid(row=1, column=0", ui)
        fmr = inspect.getsource(App.build_stfmr_ui).replace("'", '"')
        stfmr = inspect.getsource(App.build_stfmr_lockin_ui).replace("'", '"')
        for page in (fmr, stfmr):
            self.assertIn('instruments = self.__dict__.get("fmr_connection_rows") or ttk.Frame(top)', page)
            self.assertNotIn("instrument connections", page)
        self.assertIn('frame = ttk.Frame((self.__dict__.get("fmr_connection_unshown") or instruments) if key in FMR_SHARED_INSTRUMENTS else instruments)', stfmr)
        self.assertIn("values=STFMR_LOCKIN_MAGNET_CHOICES", fmr)

    def test_columns(self):
        """With the widths GitHub's Windows machine measured (rows 660 px, state texts 121 px, room 1982 and 1079 px)."""
        plan = app.fmr_connection_plan
        self.assertEqual(plan(0, 660, 121, 18, 12, 19, 7, 7), (2, False), "before the window has a width")
        self.assertEqual(plan(1982, 660, 121, 18, 12, 19, 7, 7), (3, False), "the lab's 2000 px window: the rows give a little")
        self.assertEqual(plan(1982, 700, 121, 18, 12, 19, 7, 7), (2, False))
        self.assertEqual(plan(1079, 660, 121, 18, 12, 19, 7, 7), (2, True), "the 1101 px window: two columns, lamps without the state texts")
        self.assertEqual(plan(1079, 500, 121, 18, 12, 19, 7, 7), (2, False))
        self.assertEqual(plan(700, 660, 121, 18, 12, 19, 7, 7), (1, False), "one column keeps the state texts")
        self.assertEqual(plan(5000, 420, 100, 17, 12, 19, 7, 2), (2, False), "never more columns than rows")
        self.assertEqual(plan(5000, 420, 100, 17, 12, 19, 7, 1), (1, False))


class TabRow(unittest.TestCase):
    """User, 2026-12-10: "move the status of field, V, ref, MFLI to the right of log, the same row of instruments
    connected in STFMR"."""

    def test_the_readouts_are_built_on_the_tab_row_and_not_gridded_in_the_page(self):
        ui = inspect.getsource(App.build_ui).replace("'", '"')
        self.assertLess(ui.index('self.fmr_status_strip = ttk.Frame(self.root, style="Overview.TFrame")'), ui.index("self.build_stfmr_lockin_ui()"))
        self.assertIn("self._fmr_build_status_strip()", ui)
        page = inspect.getsource(App.build_stfmr_lockin_ui) + inspect.getsource(App._stfmr_lockin_page_layout)
        self.assertEqual(page.count("status.grid(in_="), 3)
        self.assertEqual(page.count('if self.__dict__.get("fmr_status_strip") is None else None'), 3)
        strip = inspect.getsource(App._fmr_build_status_strip)
        for variable in ("stfmr_lockin_field_var", "stfmr_lockin_voltage_var", "stfmr_lockin_reference_status_var", "stfmr_lockin_overload_var"):
            self.assertIn(f"self.{variable}", strip)
        self.assertIn("self.stfmr_lockin_reference_indicator = cell(", strip)
        self.assertIn("self.stfmr_lockin_overload_indicator = cell(", strip)
        self.assertIn('!= "STFMR"', inspect.getsource(App._fmr_place_status_strip))

    def test_the_empty_top_row_leaves_the_wide_layout(self):
        """User, 2026-12-10: "delete the gap and make it compact" (an empty band under the tabs at 2000 px)."""
        layout = inspect.getsource(App._stfmr_lockin_page_layout)
        wide = layout[layout.index("def to_wide()"):layout.index("def to_narrow()")]
        narrow = layout[layout.index("def to_narrow()"):layout.index("def arrange_page(")]
        self.assertIn("top.grid_remove()", wide)
        # Nothing else goes into it there: only the readouts' old place, not used with the tab row's readouts.
        self.assertEqual(wide.count("in_=top"), 1)
        self.assertIn('status.grid(in_=top, row=0, column=1, columnspan=1, sticky="nw", padx=(status_gap, 0), pady=0) if self.__dict__.get("fmr_status_strip") is None else None', wide.replace("'", '"'))
        self.assertLess(narrow.index("top.grid()"), narrow.index("field_output.grid(in_=top"))

    def test_the_panels_lamps_are_counted_on_the_tab_row(self):
        counted = inspect.getsource(app.ConnectionOverview.pages)
        self.assertIn("if FMR_UNSHOWN_ROWS not in path:", counted)
        self.assertIn("pages.setdefault(FMR_CONNECTIONS_PAGE, [])", counted)
        self.assertIn('name="fmr_unshown"', inspect.getsource(App.build_ui).replace("'", '"'))
        self.assertEqual(app.FMR_UNSHOWN_ROWS, ".fmr_unshown.")


class Busy(unittest.TestCase):
    FMR = ("stfmr_fmr_running", "stfmr_frequency_running", "stfmr_fmr_ending", "stfmr_field_running")
    STFMR = ("stfmr_lockin_running", "stfmr_lockin_starting", "stfmr_lockin_motor_check_pending", "stfmr_lockin_motor_busy",
             "stfmr_lockin_stage_prompt_open", "stfmr_lockin_stage_stop_pending", "stfmr_lockin_field_setting")

    def test_each_page_is_busy_with_its_scans_ramps_field_holds_and_stage_jobs(self):
        idle = bare()
        self.assertFalse(idle._fmr_page_busy("fmr") or idle._fmr_page_busy("stfmr"))
        for page, other, names, counter in (("fmr", "stfmr", self.FMR, "stfmr_magnet_job_pending"),
                                            ("stfmr", "fmr", self.STFMR, "stfmr_lockin_magnet_job_pending")):
            for name in names:
                a = bare(**{name: True})
                self.assertTrue(a._fmr_page_busy(page), name)
                self.assertFalse(a._fmr_page_busy(other), name)
            a = bare(**{counter: 1})
            self.assertTrue(a._fmr_page_busy(page))
            self.assertFalse(a._fmr_page_busy(other))

    def test_a_page_waits_while_the_other_uses_the_magnet(self):
        a = bare()
        self.assertFalse(a._stfmr_magnet_jobs_pending() or a._stfmr_lockin_magnet_jobs_pending())
        a = bare(stfmr_lockin_running=True)
        self.assertTrue(a._stfmr_magnet_jobs_pending(), "FMR waits for the STFMR scan")
        self.assertFalse(a._stfmr_lockin_magnet_jobs_pending(), "the STFMR page's own jobs are judged as before")
        a = bare(stfmr_fmr_running=True)
        self.assertTrue(a._stfmr_lockin_magnet_jobs_pending(), "STFMR waits for the FMR scan")
        self.assertFalse(a._stfmr_magnet_jobs_pending())
        a = bare(stfmr_magnet_job_pending=1)
        self.assertTrue(a._stfmr_magnet_jobs_pending() and a._stfmr_lockin_magnet_jobs_pending())

    def test_the_entry_points_ask(self):
        source = {name: inspect.getsource(getattr(App, name)).replace("'", '"') for name in (
            "connect_stfmr_device", "disconnect_stfmr_device", "_update_stfmr_lockin_ui", "_stfmr_lockin_live_timer", "_set_stfmr_scan_busy")}
        for name in ("connect_stfmr_device", "disconnect_stfmr_device"):
            self.assertIn('if key in FMR_SHARED_INSTRUMENTS and self._fmr_page_busy("stfmr"):\n            return', source[name])
        self.assertIn('and (not self._fmr_page_busy("fmr")) else "disabled")', source["_update_stfmr_lockin_ui"])
        self.assertIn('if self.stfmr_lockin_running or self._fmr_page_busy("fmr"):', source["_stfmr_lockin_live_timer"])
        self.assertTrue(source["_update_stfmr_lockin_ui"].rstrip().endswith('self._fmr_follow_other_page("stfmr")'))
        self.assertTrue(source["_set_stfmr_scan_busy"].rstrip().endswith('self._fmr_follow_other_page("fmr")'))

    def test_neither_page_reads_the_ls475_by_itself_while_the_other_uses_it(self):
        fmr = inspect.getsource(App.read_stfmr_gauss_once).replace("'", '"')
        stfmr = inspect.getsource(App.read_stfmr_lockin_gauss_once).replace("'", '"')
        self.assertIn('or self.stfmr_frequency_running or self._fmr_page_busy("stfmr"):', fmr)
        self.assertIn('or (not self._stfmr_lockin_connected("gauss")) or self._fmr_page_busy("fmr"):', stfmr)

    def test_the_other_pages_buttons_follow_once_per_change(self):
        a = bare(stfmr_lockin_start_button=object(), stfmr_fmr_stop_button=object())
        a._update_stfmr_lockin_ui = mock.Mock()
        a._set_stfmr_scan_busy = mock.Mock()
        a._stfmr_scans_busy = lambda: False
        a._stfmr_lakeshore_chosen = lambda: False
        a.read_stfmr_kepco_once = mock.Mock()
        a._fmr_follow_other_page("fmr")
        a._fmr_follow_other_page("fmr")
        self.assertEqual(a._update_stfmr_lockin_ui.call_count, 1, "nothing changed the second time")
        a.stfmr_fmr_running = True
        a._fmr_follow_other_page("fmr")
        self.assertEqual(a._update_stfmr_lockin_ui.call_count, 2)
        a._set_stfmr_scan_busy.assert_not_called()
        a._fmr_follow_other_page("stfmr")
        a._set_stfmr_scan_busy.assert_called_once_with(False)
        a.read_stfmr_kepco_once.assert_called_once_with()
        # one page's update inside the other's is not followed back
        a.fmr_following = True
        a.stfmr_lockin_running = True
        a._fmr_follow_other_page("stfmr")
        a._set_stfmr_scan_busy.assert_called_once()


class ZeroOff(unittest.TestCase):
    def test_either_red_button_acts_on_the_page_that_uses_the_magnet(self):
        a = bare(stfmr_lockin_running=True)
        a.zero_stfmr_lockin_kepco_output = mock.Mock()
        App.zero_stfmr_kepco_output(a)
        a.zero_stfmr_lockin_kepco_output.assert_called_once_with()
        b = bare(stfmr_fmr_running=True)
        b.zero_stfmr_kepco_output = mock.Mock()
        App.zero_stfmr_lockin_kepco_output(b)
        b.zero_stfmr_kepco_output.assert_called_once_with()

    def test_a_page_that_is_busy_itself_zeroes_itself(self):
        fmr = inspect.getsource(App.zero_stfmr_kepco_output)
        stfmr = inspect.getsource(App.zero_stfmr_lockin_kepco_output)
        self.assertIn('if self._fmr_page_busy("stfmr") and not self._fmr_page_busy("fmr"):', fmr.replace("'", '"'))
        # Whenever the FMR page uses the magnet, also with a stage job running here (review, 2026-12-10): this page's
        # own zero would not stop the FMR page's scan or field hold, which would then ramp a Lake Shore up again.
        self.assertIn('if self._fmr_page_busy("fmr"):\n            self.zero_stfmr_kepco_output()', stfmr.replace("'", '"'))
        c = bare(stfmr_field_running=True, stfmr_lockin_stage_stop_pending=True)
        c.zero_stfmr_kepco_output = mock.Mock()
        App.zero_stfmr_lockin_kepco_output(c)
        c.zero_stfmr_kepco_output.assert_called_once_with()


class Connecting(unittest.TestCase):
    def page(self, key="gauss"):
        a = bare(stfmr_fmr_running=False, stfmr_frequency_running=False)
        a._set_connection_indicator = mock.Mock()
        widgets = (mock.Mock(), mock.Mock(), mock.Mock())
        a._stfmr_row = lambda _key: widgets
        a._stfmr_magnet_key = lambda: "kepco"
        for name in ("stfmr_apply_output_button", "stfmr_read_output_button", "stfmr_zero_output_button", "stfmr_read_gauss_button",
                     "stfmr_fmr_start_button", "stfmr_frequency_start_button", "stfmr_lockin_start_button"):
            setattr(a, name, mock.Mock())
        a.stfmr_controllers = {name: mock.Mock(connected=False) for name in ("kepco", "gauss", "vna", "lakeshore")}
        a.stfmr_lockin_connection_vars = {"kepco": 1, "gauss": 1, "lakeshore": 1}
        a._set_stfmr_lockin_device_ui = mock.Mock()
        return a

    def test_the_stfmr_page_is_told_of_a_shared_connection(self):
        for key in app.FMR_SHARED_INSTRUMENTS:
            a = self.page()
            a._set_stfmr_device_ui(key, True)
            a._set_stfmr_lockin_device_ui.assert_called_once_with(key, True)
            a._set_stfmr_device_ui(key, False)
            a._set_stfmr_lockin_device_ui.assert_called_with(key, False)

    def test_the_pna_is_the_fmr_pages_alone(self):
        a = self.page()
        a._set_stfmr_device_ui("vna", True)
        a._set_stfmr_lockin_device_ui.assert_not_called()


class Closing(unittest.TestCase):
    def app(self, **state):
        a = bare(**state)
        shared = {key: mock.Mock(name=key) for key in app.FMR_SHARED_INSTRUMENTS}
        a.stfmr_controllers = {**shared, "vna": mock.Mock()}
        a.stfmr_lockin_controllers = {**shared, "smb": mock.Mock(), "830": mock.Mock()}
        a.order = []
        def close(page, mine):
            def run():
                a.order.append((page, {key: type(value).__name__ for key, value in getattr(a, mine).items()}))
            return run
        a.safe_close_stfmr = close("FMR", "stfmr_controllers")
        a.safe_close_stfmr_lockin = close("STFMR", "stfmr_lockin_controllers")
        a.append_log = mock.Mock()
        return a

    def test_the_fmr_page_closes_the_shared_instruments_when_no_stfmr_scan_runs(self):
        a = self.app()
        a.safe_close_hardware()
        (first, own), (second, others) = a.order
        self.assertEqual((first, second), ("FMR", "STFMR"))
        self.assertEqual(set(own), {"kepco", "gauss", "lakeshore", "vna"})
        self.assertEqual(others, {"kepco": "FmrClosedInstrument", "gauss": "FmrClosedInstrument", "smb": "Mock", "830": "Mock"},
                         "the second page gets stand-ins and no Lake Shore: nothing is zeroed or disconnected twice")

    def test_a_running_stfmr_scan_closes_them_itself(self):
        a = self.app(stfmr_lockin_running=True)
        a.safe_close_hardware()
        (first, own), (second, others) = a.order
        self.assertEqual((first, second), ("STFMR", "FMR"))
        self.assertEqual(set(own), {"kepco", "gauss", "lakeshore", "smb", "830"})
        self.assertEqual(others, {"kepco": "FmrClosedInstrument", "gauss": "FmrClosedInstrument", "vna": "Mock"})

    def test_a_page_that_fails_to_close_does_not_stop_the_other(self):
        a = self.app()
        a.safe_close_stfmr = mock.Mock(side_effect=RuntimeError("stuck"))
        a.safe_close_hardware()
        self.assertEqual([page for page, _ in a.order], ["STFMR"])
        self.assertIn("FMR safe close incomplete: stuck", a.append_log.call_args.args[0])
        self.assertEqual({key: type(value).__name__ for key, value in a.stfmr_lockin_controllers.items()}.get("lakeshore"), "Mock",
                         "the page that did close still has the real supply to zero")
        self.assertEqual(a.order[0][1]["kepco"], "Mock")

    def test_the_stand_in_answers_what_a_closing_page_asks(self):
        stand_in = app.FmrClosedInstrument()
        self.assertFalse(stand_in.connected or stand_in.output_owned or stand_in.output_on)
        self.assertIsNone(stand_in.zero_output())
        self.assertIsNone(stand_in.disconnect())


if __name__ == "__main__":
    unittest.main()
