"""PPMS / RT-E review fixes (2026-10-13), one check each.

No Tk and no instrument: stand-ins record what the code asks of them."""
import tempfile
import threading
import types
import unittest
from unittest.mock import MagicMock, Mock, patch

import test_rte_panel as rte_tests
from test_ppms_motor_debug import app
from test_ppms_two_panels import ImmediateExecutor, Var


class RTECurrentScanStartsAtItsLargestCurrent(unittest.TestCase):
    """The real RT-E worker with the real 6221 configure and live updates."""

    def run_scan(self, plan, expand=None):
        panel = rte_tests.RTE.make_worker(self)
        # Use the program's own configure (PPMSPanel -> CombinedControlApp)
        # and live-amplitude update instead of the helper's mocks.
        del panel._configure_ppms_transport_scan, panel._rte_update_current
        panel.zurich_scan_enabled = False
        settings = app.validate_ppms_transport_scan_settings(.1, 317.3, 50., 1, 2, ('830_a',))
        source = Mock(connected=True, label='6221', lock=MagicMock())
        panel.ppms_instrument_controllers = {
            '6221': source,
            '830_a': Mock(connected=True, label='SR830 #8', resource_name='GPIB0::8::INSTR')}
        panel._initialize_ppms_6221 = Mock()
        writes, state = [], {'OUTP': 0., **(expand or {})}

        def sr830_write(key, command):
            writes.append(command)
            if command.startswith('OEXP '):
                channel, offset, code = command[5:].split(',')
                state[f'OEXP? {channel}'] = (float(offset), float(code))
        panel._ppms_write_sr830_checked = Mock(side_effect=sr830_write)

        def write(command):
            writes.append(command)
            name, _, value = command.partition(' ')
            if name in ('SOUR:CURR:RANG', 'SOUR:WAVE:AMPL'):
                state[name] = float(value)
            elif name == 'SOUR:WAVE:INIT':
                state['OUTP'] = 1.
            elif command == 'OUTP OFF':
                state['OUTP'] = 0.

        def query(key, command, count):
            if command.startswith('OEXP?'):
                return state.setdefault(command, (0., 0.))      # X/Y offset %, expand code (read at every scan start)
            replies = {
                'SOUR:CURR:RANG?': state.get('SOUR:CURR:RANG'), 'CURR:COMP?': settings['compliance_v'],
                'SOUR:WAVE:FREQ?': settings['frequency_hz'], 'SOUR:WAVE:AMPL?': state.get('SOUR:WAVE:AMPL'),
                'OUTP?': state['OUTP'], 'HARM?': settings['harmonic_a'], 'FMOD?': 0,
                'RSLP?': app.PPMS_SR830_REFERENCE_SLOPE, 'FREQ?': settings['frequency_hz'], 'LIAS?': 0,
                # RT-E's scan start reads each SR830's time constant for
                # the LOCKIN_SETTLE_TAUS x TC wait (1 x TC, user,
                # 2026-10-14): 1 s, as Connect set.
                'OFLT?': 10}
            return (replies[command],)

        panel._ppms_write_6221_checked = write
        panel._ppms_query_numbers = query
        panel._rte_scan_worker('Current', plan, settings, 5., 0., .001)
        return panel, writes

    def check(self, plan):
        panel, writes = self.run_scan(plan)
        def peak(current_ma):
            return app.validate_ppms_transport_scan_settings(
                current_ma, 317.3, 50., 1, 2, ('830_a',))['peak_a']
        largest = peak(max(p[2] for p in plan))
        self.assertEqual([w for w in writes if w.startswith('SOUR:CURR:RANG')],
                         [f'SOUR:CURR:RANG {largest:.12e}'])
        self.assertEqual([w for w in writes if w.startswith('SOUR:WAVE:AMPL')],
                         [f'SOUR:WAVE:AMPL {peak(p[2]):.12e}' for p in plan])
        self.assertEqual(len(panel.ppms_field_scan_rows), len(plan))
        panel._stop_ppms_transport_source.assert_not_called()

    def test_the_sr830_x_and_y_expand_is_set_to_x1(self):
        # User, 2026-12-07: "the lock-in 830, pls set the expand to 1* not 10* and 100* in X and Y in RT program also!"
        panel, writes = self.run_scan(app.rte_scan_plan('Current', .1, .1, .01), expand={'OEXP? 1': (12.5, 1.), 'OEXP? 2': (0., 2.)})
        self.assertEqual([w for w in writes if w.startswith('OEXP')], ['OEXP 1,12.50,0', 'OEXP 2,0.00,0'], "offsets kept, expand x1")
        panel, writes = self.run_scan(app.rte_scan_plan('Current', .1, .1, .01))
        self.assertEqual([w for w in writes if w.startswith('OEXP')], [], "already x1: nothing sent")

    def test_descending_scan_passes_the_range_check(self):
        # Start 0.1 -> End 0.01 mA: the first point is the largest current.
        self.check(app.rte_scan_plan('Current', .1, .01, .01, 1, False))

    def test_single_point_at_the_default_current(self):
        plan = app.rte_scan_plan('Current', .1, .1, .01)
        self.assertEqual(plan, ((1, 1, .1),))
        self.check(plan)

    def test_other_single_currents_and_an_ascending_scan(self):
        for start in (.3, .7, 1.1, 2.9, 3.3, 7.7, 10., 70.7):
            with self.subTest(start=start):
                self.check(app.rte_scan_plan('Current', start, start, .01))
        self.check(app.rte_scan_plan('Current', .01, .1, .01, 1, False))


class PPMSExitKeepsFieldOutsideFieldScans(unittest.TestCase):
    def stand_in(self, mode, owner=None):
        a = owner if owner is not None else types.SimpleNamespace()
        a.ppms_closed = False
        a.ppms_field_scan_running = True
        a.ppms_field_scan_stop_event = threading.Event()
        a.ppms_poll_after_id = None
        a.ppms_environment_controller = Mock(connected=True)
        a.ppms_field_rate_var = Var('100')
        a.ppms_field_approach_var = Var('No overshoot')
        a._ppms_field_approach_code = app.CombinedControlApp._ppms_field_approach_code
        a.ppms_instrument_controllers = {}
        a.ppms_executor = Mock()
        a.append_log = Mock()
        if owner is None:
            # No scan worker active: the close cleans up itself (review,
            # 2026-10-18: a running worker does it after its end).
            handoff = app.ScanCloseHandoff()
            a._ppms_close_handoff = lambda: handoff
        if mode is not None:
            a.ppms_active_scan_mode = mode
        return a

    def test_only_field_scans_zero_the_field_on_exit(self):
        for mode in ('Temperature', 'Angle', 'Current', 'Angle+Temperature',
                     'Current+Temperature', 'Field', 'Field+Temperature'):
            with self.subTest(mode=mode):
                a = self.stand_in(mode)
                app.CombinedControlApp.safe_close_ppms(a)
                remote = a.ppms_environment_controller
                if mode in ('Field', 'Field+Temperature'):
                    remote.set_field.assert_called_once_with(0.0, 100.0, 1, 1)
                else:
                    remote.set_field.assert_not_called()
                remote.disconnect.assert_called_once()
                self.assertTrue(a.ppms_field_scan_stop_event.is_set())

    def test_ppms_page_close_path(self):
        # PPMSPanel.safe_close_ppms -> the base body on the panel itself; its
        # __getattr__ refuses ppms* names, so a missing mode reads as "".
        for mode in ('Temperature', None, 'Field'):
            with self.subTest(mode=mode):
                panel = app.PPMSPanel.__new__(app.PPMSPanel)
                panel.parent_app = Mock()
                panel.zurich_closed = False
                panel.zurich_after_id = None
                panel.zurich_executor = Mock()
                panel.zurich_controller = Mock()
                self.stand_in(mode, panel)
                panel.safe_close_ppms()
                remote = panel.ppms_environment_controller
                if mode == 'Field':
                    remote.set_field.assert_called_once_with(0.0, 100.0, 1, 1)
                else:
                    remote.set_field.assert_not_called()
                remote.disconnect.assert_called_once()


class WarmUpFromBaseTemperature(unittest.TestCase):
    def set_t(self, target, rate, readback_k):
        a = types.SimpleNamespace(
            ppms_temperature_target_var=Var(target), ppms_temperature_rate_var=Var(rate),
            ppms_last_readback=None if readback_k is None else {'temperature_k': readback_k},
            ppms_temperature_approach_var=Var('Fast settle'),
            _ppms_temperature_approach_code=app.CombinedControlApp._ppms_temperature_approach_code,
            ppms_environment_controller=Mock(), _run_ppms_command=Mock(), root=None)
        with patch.object(app.messagebox, 'showerror') as showerror:
            app.CombinedControlApp.set_ppms_temperature(a)
        showerror.assert_not_called()
        a._run_ppms_command.assert_called_once()
        a._run_ppms_command.call_args.args[1]()   # the queued PPMS operation
        return a

    def macro_panel(self, live_k):
        panel = app.CombinedControlApp.__new__(app.CombinedControlApp)
        panel.ppms_macro_stop = threading.Event()
        panel.closing = False
        panel.ppms_environment_controller = Mock()
        panel.ppms_environment_controller.read_environment.return_value = {'temperature_k': live_k}
        panel.thread_log = Mock()
        return panel

class RTESR830AddressesCanBeTyped(unittest.TestCase):
    """minor #20: RT-E builds its SR830 addresses as plain entries."""

    def state(self, panel_class, widget_class, key, connected=False, busy=False):
        panel = panel_class.__new__(panel_class)
        panel._set_connection_indicator = Mock()
        panel.ppms_field_scan_running = busy
        panel.ppms_device_connect_buttons = {key: Mock()}
        panel.ppms_device_disconnect_buttons = {key: Mock()}
        widget = Mock(spec=widget_class)
        panel.ppms_device_resource_widgets = {key: widget}
        panel._set_ppms_device_ui(key, connected)
        widget.configure.assert_called_once()
        return widget.configure.call_args.kwargs['state']

    def test_rte_entries_are_editable_when_idle(self):
        for key in app.PPMS_SR830_KEYS:
            with self.subTest(key=key):
                # 'readonly' on a ttk.Entry refused every keystroke.
                self.assertEqual(self.state(app.RTEPanel, app.ttk.Entry, key), 'normal')
                self.assertEqual(self.state(app.RTEPanel, app.ttk.Entry, key, connected=True), 'disabled')
                self.assertEqual(self.state(app.RTEPanel, app.ttk.Entry, key, busy=True), 'disabled')

    def test_ppms_page_lists_and_keithley_entries_unchanged(self):
        for panel_class in (app.CombinedControlApp, app.PPMSPanel):
            with self.subTest(panel=panel_class.__name__):
                self.assertEqual(self.state(panel_class, app.ttk.Combobox, '830_b'), 'readonly')
                self.assertEqual(self.state(panel_class, app.ttk.Combobox, '830_b', connected=True), 'disabled')
                self.assertEqual(self.state(panel_class, app.ttk.Entry, '6221'), 'normal')
        self.assertEqual(self.state(app.RTEPanel, app.ttk.Entry, '2400'), 'normal')


class TracedVar(Var):
    """A StringVar stand-in whose write trace runs, as Tk's does."""

    def __init__(self, value, on_write):
        super().__init__(value)
        self.on_write = on_write

    def set(self, value):
        super().set(value)
        self.on_write()


class MacroTempKeepsItsRate(unittest.TestCase):
    """minor #21 and the review's status line: the real _ppms_macro_next and
    _ppms_macro_operation with the real target trace."""

    def run_macro(self, text, box_rate='3', live_k=300.):
        panel = app.CombinedControlApp.__new__(app.CombinedControlApp)
        panel.closing = False
        panel.ppms_macro_stop = threading.Event()
        panel.ppms_macro_commands = iter(app.parse_ppms_macro(text))
        panel.ppms_macro_status = Mock()
        panel.ppms_macro_editor = Mock()
        panel.thread_log = Mock()
        panel.ppms_temperature_rate_var = Var(box_rate)
        panel.ppms_temperature_target_var = TracedVar('300', panel._ppms_adjust_low_temperature_rate)
        panel.ppms_environment_controller = Mock()
        panel.ppms_environment_controller.read_environment.return_value = {'temperature_k': live_k}
        panel.ppms_executor = ImmediateExecutor()
        panel.post_ui = lambda callback: callback()
        # The next line runs from the Tk event loop (root.after), not inside
        # the post_ui callback (review, 2026-10-18); here at once.
        panel.root = types.SimpleNamespace(after=lambda _ms, callback: callback())
        panel._set_ppms_environment_ui = Mock()
        panel._ppms_macro_finish = Mock()
        panel.ppms_field_scan_running = False   # the SCAN stand-in starts nothing
        seen = []
        panel.start_ppms_field_scan = Mock(side_effect=lambda: seen.append(
            (panel.ppms_temperature_target_var.get(), panel.ppms_temperature_rate_var.get())))
        panel._ppms_macro_next()
        return panel, seen

class RTEStartIgnoresUnusedKepcoBoxes(unittest.TestCase):
    """minor #23: the real RTEPanel.start_ppms_field_scan up to its submit."""

    def start(self, mode, drive_a, limit_v):
        panel = rte_tests.RTE.make_worker(self)
        panel._require_ppms_control_ready = Mock()
        panel._rte_capture_zurich = Mock()
        panel.zurich_scan_enabled = False
        panel.ppms_simple_mode = Var(mode)
        panel.ppms_simple_range = [Var('0.01'), Var('0.03'), Var('0.01')]
        panel.ppms_field_scan_loop_var = Var('1')
        panel.rte_round_trip = Var(False)
        panel.rte_controllers['gauss'].connected = True
        panel.rte_controllers['kepco'].connected = True
        panel.rte_drive_target = Var(drive_a)
        panel.rte_voltage_limit = Var(limit_v)
        settings = app.validate_ppms_transport_scan_settings(.1, 17.3, 50., 1, 2, ('830_a',))
        panel._ppms_direct_transport_settings = Mock(return_value=settings)
        panel._rte_harmonic_passes = Mock(return_value=[settings])
        panel.ppms_field_scan_stable_var = Var('0')
        panel.ppms_acquisition_time_var = Var('1')
        panel.ppms_field_scan_progress = Mock()
        panel.ppms_field_scan_status_var = Var('')
        panel._update_ppms_control_ui = Mock()
        panel._redraw_ppms_transport_plot = Mock()
        panel.thread_log = Mock()
        panel.ppms_executor = Mock()
        with tempfile.TemporaryDirectory() as folder, \
                patch.object(app.filedialog, 'askdirectory', return_value=folder), \
                patch.object(app.simpledialog, 'askstring', return_value=''), \
                patch.object(app.messagebox, 'showerror') as showerror:
            panel.start_ppms_field_scan()
        return panel, showerror

    def test_current_scan_ignores_both_kepco_boxes(self):
        for drive, limit in (('', ''), ('12', '25'), ('0', '5')):
            with self.subTest(drive=drive, limit=limit):
                panel, showerror = self.start('Current', drive, limit)
                showerror.assert_not_called()
                # (worker, mode, plan, passes, limit, stable, duration)
                args = panel.ppms_executor.submit.call_args.args
                self.assertEqual(args[1], 'Current')
                self.assertIsNone(args[4])
                self.assertTrue(panel.ppms_field_scan_running)

    def test_field_scan_checks_only_the_voltage_limit(self):
        for drive in ('', '12', '0'):
            with self.subTest(drive=drive):
                panel, showerror = self.start('Field', drive, '5')
                showerror.assert_not_called()
                self.assertEqual(panel.ppms_executor.submit.call_args.args[4], 5.)
        for limit in ('', '25', '0', 'nan'):
            with self.subTest(limit=limit):
                panel, showerror = self.start('Field', '0', limit)
                showerror.assert_called_once()
                self.assertEqual(showerror.call_args.args[0], 'SHHV scan parameters')
                panel.ppms_executor.submit.assert_not_called()

    def test_apply_still_checks_both(self):
        panel = rte_tests.RTE.make_worker(self)
        for drive, limit, error in (('12', '5', '10 A'), ('1', '25', '20 V'), ('', '5', 'float')):
            with self.subTest(drive=drive, limit=limit):
                panel.rte_drive_target, panel.rte_voltage_limit = Var(drive), Var(limit)
                with self.assertRaisesRegex(ValueError, error):
                    panel._rte_drive_parameters()
        panel.rte_drive_target, panel.rte_voltage_limit = Var('-1.5'), Var('5')
        self.assertEqual(panel._rte_drive_parameters(), (-1.5, 5.))


if __name__ == '__main__':
    unittest.main()
