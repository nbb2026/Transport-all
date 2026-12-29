"""The host window of the standalone SHHV & Switch application, and what steers its
extraction from the main program (tools/extract_app.py reads this file;
it is not imported by the application).

* Methods of ``CombinedControlApp`` below replace the main program's methods
  of the same name: the window with the SHHV & Switch page and the log only, and a
  close that shuts down that page only.
* Top-level definitions below replace, or add to, the main program's.
"""
# What is extracted, and where to.
PAGE_CLASS = "RTEPanel"
APP_NAME = "the SHHV & Switch page"
# This program's own version (user, 2026-11-27: "name PPMS, RT, MOKE, FMR exe all as v1.0"), not the
# main program's.  It is in the .exe's properties and in every results file, and it names the release
# ("Transport_RT v1.0"): raise it here, and in pyproject.toml, and push the tag rt-v<version>, to start a new release.
APP_VERSION = "1.1"
OUTPUT = "transport/rt/app.py"
GLUE_FILES = ("ppms_package_glue.py", "switch_box_host.py")      # the second: what makes this Transport_RT the program Transport-RT-Switch box
# Everything named after the page is kept, used by kept code or not.
KEEP_PATTERNS = ("(?i)(^|_)rte(_|$)", "(?i)shhv")

# Pages and parts of the main program the SHHV & Switch application does not have.
# A name here is left out even where kept code still names it.
DROP = (
    "create_motor_subsystem", "run_pco_dll_self_test",
    "TkCameraWindow", "CameraAcquisitionWorker", "CameraVideoRecorder", "AutoFocusManager",
    # The MOKE light page's LED controller and its methods of the main window
    # (kept by name only: connect, disconnect ... are also instrument methods).
    "LEDSerialController", "ChannelSettings", "LEDProtocolError", "set_connected_ui", "update_action_state",
    "set_busy", "run_task", "connect", "disconnect", "load_state", "query_channel", "query_all", "all_off",
)
# Stand-ins for dropped names that kept code tests with isinstance().
STUBS = {}
# Statements of the main window's __init__ that start other pages.
INIT_DROP = (
    "self.nonlocal_vi_mfli_device_var.trace_add(",
    "self.refresh_ports()",
    "self.set_connected_ui(",
    "self.update_stage_controls()",
    "self._update_magnet_controls()",
    "self.root.after(250, self._magnet_poll_timer)",
    "self.controller = LEDSerialController(",
    "self.port_var = ", "self.channel_vars", "self.action_widgets",
)
# Names kept whatever the reachability says (helpers only tests call).
KEEP = ("recycle_bin_available",)
# What the program is started from.  Everything it cannot reach from these is taken out of the generated module
# (user, 2026-11-28: "remove the unused code in RT to make it as shorter as possible"): the PPMS page's own
# window, scans, macro and cryostat commands, which this page replaces, the parts of the instrument classes only
# other pages use, and the helpers only tests called (KEEP and KEEP_PATTERNS above no longer hold those).
PRUNE_ROOTS = ("main", "run")
# Names the transport package already has: imported, not copied.
PACKAGE_IMPORTS = {}
# Lines after the imports.  _PROGRAM_FILE stands for the main program's
# __file__ everywhere in the generated module: the entry script's place (the
# repository root, or the unpacked folder of the .exe), where the assets,
# DLLs kept beside the program and the helium history are looked for.
EXTRA_IMPORTS = (
    '_PROGRAM_FILE = str(Path(__MODULE_FILE__).resolve().parents[2] / "Transport_RT.py")',
    '# Installed with pip, the package is in site-packages: the folder the program is started in stands in.',
    'if not getattr(sys, "frozen", False) and {"site-packages", "dist-packages"} & set(Path(_PROGRAM_FILE).parts):',
    '    _PROGRAM_FILE = str(Path.cwd() / "Transport_RT.py")',
)
# Literal text of the generated module to replace.  Its own taskbar identity,
# so it does not group under the main program's button when both are open.
REPLACE = {
    "'NH.ProfChen.MagnetoElectroOpticalMicrowaveTransport'": "'NH.ProfChen.TransportRT'",
    # Files are named after the program or the measurement that made them (see "How a run is saved" below).
    '"Transport_log_%Y%m%d_%H%M%S.txt"': '"Transport_RT_log_%Y%m%d_%H%M%S.txt"',
    "f'{self.ppms_page_name} run folder'": "f'{self._rte_run_name()}: run folder'",
    "f'{self.ppms_page_name} run log'": "f'{self._rte_run_name()}: run log'",
}

# Changes to the main program's text made before the extraction (old text, new text; each old text occurs once).
# The main program is not changed for this program's measurement tabs (user, 2026-11-27: "no need to main"), so
# what its SHHV & Switch page needs for them is put in here: the three settings below it reads
# (RTE_MEASUREMENTS, RTE_DEFAULT_MEASUREMENT; the values further down replace them),
# rte_set_measurement, the Scan box before the Settings box, and the measurement in the saved rows and settings.
SOURCE_REPLACE = (
    # The wait between the pulse and the read: Settle s after 5 time constants; in the Auto-Switch tabs the typed Delay, all in all.
    ("            switch_settle_s = stable + SWITCH_READ_SETTLE_TAUS * slowest_tc_s\n", "            switch_settle_s = self._rte_switch_read_wait(stable, slowest_tc_s)\n"),
    ("                           else f'{stable:g} s (Settle s)')\n            least_s = sum(((stable", "                           else f'{stable:g} s (Settle s)')\n            if (self.__dict__.get('rte_auto') or {}).get('kind') == 'switch':\n                settle_text = f'{switch_settle_s:g} s (Delay {stable:g} s, at least {SWITCH_READ_SETTLE_TAUS:g} time constants)'\n            least_s = sum(((stable"),
    ("            least_s = sum(((stable + SWITCH_READ_SETTLE_TAUS * tc + duration) * per_pass", "            least_s = sum(((self._rte_switch_read_wait(stable, tc) + duration) * per_pass"),
    ("                    settle_s = stable + SWITCH_READ_SETTLE_TAUS * slowest_tc_s\n", "                    settle_s = self._rte_switch_read_wait(stable, slowest_tc_s)\n"),
    # The Measurement instruments box sits above the tabs, in the window's connection area (see build_ui below).
    ("        measurement = ttk.LabelFrame(outer, text='Measurement instruments', padding=4)\n",
     "        area = getattr(self.__dict__.get('parent_app'), 'rte_connection_area', None)\n"
     "        measurement = ttk.LabelFrame(outer if area is None else area, text='Measurement instruments', padding=4)\n"),
    # Every scan sets each SR830's X and Y expand to x1, offsets kept, read back (user, 2026-12-07: "the lock-in 830, pls
    # set the expand to 1* not 10* and 100* in X and Y in RT program also!").
    ("            self._ppms_read_sr830_time_constant_for_scan(key, address)\n",
     "            for channel, name in ((1, 'X'), (2, 'Y')):\n"
     "                offset, expand = self._ppms_query_numbers(key, f'OEXP? {channel}', 2)\n"
     "                if int(round(expand)) != 0:\n"
     "                    self._ppms_write_sr830_checked(key, f'OEXP {channel},{offset:.2f},0')\n"
     "                    expand = self._ppms_query_numbers(key, f'OEXP? {channel}', 2)[1]\n"
     "                    if int(round(expand)) != 0:\n"
     "                        raise RuntimeError(f'SR830 #{address} {name} expand readback mismatch: requested x1, read code {int(round(expand))}')\n"
     "            self._ppms_read_sr830_time_constant_for_scan(key, address)\n"),
    ("RTE_TAB_TITLE = 'SHHV & Switch'\n",
     (
         "RTE_TAB_TITLE = 'SHHV & Switch'\n"
         'RTE_MEASUREMENTS = {}\n'
         'RTE_MEASUREMENT_START = {}\n'
         'RTE_TAB_BOXES = RTE_TAB_BOX_GROUPS = RTE_TAB_SHOWN = RTE_GEOMETRY_TABS = RTE_GEOMETRY_BUTTONS = ()\n'
         'class RteStageLine:\n'
         '    pass\n'
         "RTE_DEFAULT_MEASUREMENT = ''\n"
     )),
    ("        self.ppms_plot_frame.configure(text=f'{self.ppms_page_name}: X, Y, phase vs measured field / excitation current / sample angle / pulse current')\n",
     "        self.ppms_plot_frame.configure(text=f'{self.ppms_page_name} plots')\n"),
    ((
        '        self.ppms_simple_mode.set(self.rte_default_scan_mode)\n'
        '        self._rte_mode_changed()\n'
    ),
     (
         '        self.ppms_simple_mode.set(self.rte_default_scan_mode)\n'
         '        self._rte_mode_changed()\n'
         '        if RTE_MEASUREMENTS:\n'
         '            self.rte_set_measurement(RTE_DEFAULT_MEASUREMENT if RTE_DEFAULT_MEASUREMENT in RTE_MEASUREMENTS else next(iter(RTE_MEASUREMENTS)))\n'
     )),
    ((
        '        controls.columnconfigure(1, weight=1)\n'
        "        settings = ttk.LabelFrame(controls, text='Settings', padding=4)\n"
        "        settings.grid(row=0, column=0, sticky='nsew')\n"
    ),
     (
         # The Scan box on the left; right of it the Settings box and the instruments' readings (user, 2026-12-23: "put the
         # status on the right like auto-SHHV for all modules pls."), built in _rte_auto_build_controls.
         '        controls.columnconfigure(0, weight=1)\n'
         '        side = self.rte_settings_side = ttk.Frame(controls)\n'
         "        side.grid(row=0, column=1, sticky='nsew')\n"
         '        side.columnconfigure(0, weight=1)\n'
         '        side.rowconfigure(0, weight=1)\n'
         "        settings = ttk.LabelFrame(side, text='Settings', padding=4)\n"
         "        settings.grid(row=0, column=0, sticky='nsew')\n"
     )),
    ((
        "        scan = ttk.LabelFrame(controls, text='Scan', padding=4)\n"
        "        scan.grid(row=0, column=1, sticky='nsew', padx=(6, 0))\n"
    ),
     (
         "        scan = ttk.LabelFrame(controls, text='Scan', padding=4)\n"
         "        scan.grid(row=0, column=0, sticky='nsew', padx=(0, 6))\n"
     )),
    ((
        "        combo.bind('<<ComboboxSelected>>', self._rte_mode_changed)\n"
        "        self.rte_edit_widgets.append((combo, 'readonly'))\n"
    ),
     (
         "        combo.bind('<<ComboboxSelected>>', self._rte_mode_changed)\n"
         '        self.rte_scan_mode_combo = combo\n'
         "        self.rte_edit_widgets.append((combo, 'readonly'))\n"
     )),
    ('            self._arrange_pair_by_width(controls, settings, scan, gap=controls_gap, stack_gap=4, right_width=scan_stacked_width, left_width=settings_without_block)\n',
     '            self._arrange_pair_by_width(controls, scan, side, gap=controls_gap, stack_gap=4, left_width=scan_stacked_width, right_width=lambda: settings_without_block() + self._rte_readings_room()[0])\n'),
    ((
        '                    room = self._pair_natural_width(settings) + controls_gap\n'
        '                    room = max(room, min(room + 4, controls.winfo_width() - scan_stacked_width()))\n'
        '                controls.columnconfigure(0, minsize=room)\n'
    ),
     (
         '                    room = self._pair_natural_width(settings)\n'
         '                # The readings: their whole lines where there is room, else without the lock-ins\' serial numbers.\n'
         '                least, most = self._rte_readings_room()\n'
         '                left = controls.winfo_width() - (max(scan_stacked_width(), self._rte_states_wide_px()) + controls_gap + room if room else settings_without_block() - lockins.winfo_reqwidth())\n'
         '                readings = max(least, min(most, left))\n'
         '                side.columnconfigure(1, minsize=readings)\n'
         '                controls.columnconfigure(1, minsize=room + readings if room else 0)\n'
         '            self.rte_keep_settings_room = keep_settings_room\n'
     )),
    # The stage's row beside the lock-ins: the readings take their part of the width.
    ('                        room = controls.winfo_width() - self._pair_inset(controls) - controls_gap - max(scan_stacked_width(), status_room) - self._pair_inset(settings)\n',
     '                        room = controls.winfo_width() - self._pair_inset(controls) - controls_gap - max(scan_stacked_width(), status_room) - self._pair_inset(settings) - self._rte_readings_room()[1]\n'),
    ('    def _rte_mode_changed(self, _event=None):\n',
     (
         '    def rte_measurement_busy(self) -> bool:\n'
         '        state = self.__dict__\n'
         "        return bool(state.get('ppms_environment_busy') or state.get('ppms_field_scan_running') or state.get('rte_closed') or state.get('rte_stage_prompt_open') or state.get('rte_auto'))\n"
         '    def _rte_tab_boxes(self):\n'
         '        state, boxes = self.__dict__, {name: self.__dict__[name] for name in RTE_TAB_BOXES if self.__dict__.get(name) is not None}\n'
         '        for name in RTE_TAB_BOX_GROUPS:\n'
         '            group = state.get(name) or ()\n'
         '            for key, part in (group.items() if isinstance(group, dict) else enumerate(group)):\n'
         '                for index, variable in enumerate(part if isinstance(part, (list, tuple)) else (part,)):\n'
         "                    boxes[f'{name}/{key}/{index}'] = variable\n"
         '        return boxes\n'
         '    def _rte_tab_values(self):\n'
         "        values, start = {}, (self.__dict__.get('rte_tab_start') or ({},))[0]\n"
         '        for key, variable in self._rte_tab_boxes().items():\n'
         '            try:\n'
         '                values[key] = variable.get()\n'
         '            except (tk.TclError, ValueError):\n'
         '                if key in start:\n'
         '                    values[key] = start[key]\n'
         '        return values\n'
         '    def _rte_tab_snapshot(self):\n'
         '        state = self.__dict__\n'
         '        return self._rte_tab_values(), {name: dict(state[name]) if isinstance(state[name], dict) else state[name] for name in RTE_TAB_SHOWN if name in state}\n'
         '    def _rte_tab_restore(self, snapshot):\n'
         '        values, shown = snapshot\n'
         '        for key, variable in self._rte_tab_boxes().items():\n'
         '            if key in values:\n'
         '                variable.set(values[key])\n'
         '        for name in RTE_TAB_SHOWN:\n'
         '            if name in shown:\n'
         '                self.__dict__[name] = dict(shown[name]) if isinstance(shown[name], dict) else shown[name]\n'
         '            else:\n'
         '                self.__dict__.pop(name, None)\n'
         '    def rte_set_measurement(self, name) -> bool:\n'
         '        scans = RTE_MEASUREMENTS.get(name)\n'
         '        if not scans:\n'
         '            return False\n'
         '        state = self.__dict__\n'
         "        was = state.get('rte_measurement')\n"
         '        if was == name:\n'
         '            return True\n'
         '        if was is not None and self.rte_measurement_busy():\n'
         '            return False\n'
         "        kept, before = state.setdefault('rte_measurement_boxes', {}), {}\n"
         '        if was is not None:\n'
         '            kept[was] = (self.ppms_simple_mode.get(), self._rte_tab_snapshot())\n'
         '            before = {key: str(value) for key, value in kept[was][1][0].items()}\n'
         '        self.rte_measurement = name\n'
         "        combo = state.get('rte_scan_mode_combo')\n"
         '        if combo is not None:\n'
         '            combo.configure(values=scans)\n'
         '        start = RTE_MEASUREMENT_START.get(name, {})\n'
         '        scan, own = kept.get(name) or (None, None)\n'
         '        if scan not in scans:\n'
         "            scan, own = start.get('scan') if start.get('scan') in scans else scans[0], None\n"
         '            if was is not None:\n'
         "                self._rte_tab_restore(state['rte_tab_start'])\n"
         '        self.ppms_simple_mode.set(scan)\n'
         '        self._rte_mode_changed()\n'
         '        if own is None:\n'
         '            self._rte_show_measurement_start(start)\n'
         '        else:\n'
         '            self._rte_tab_restore(own)\n'
         '            self._rte_show_state_rows()\n'
         "        self._rte_show_tab_stage_parts()\n"
         "        frame = state.get('ppms_plot_frame')\n"
         '        if frame is not None:\n'
         "            frame.configure(text=f'{name} plots')\n"
         '        if was is None:\n'
         '            self.rte_tab_start = self._rte_tab_snapshot()\n'
         '            return True\n'
         '        now = {key: str(value) for key, value in self._rte_tab_values().items()}\n'
         '        altered = [key for key in PPMS_SR830_KEYS if now.get(PPMS_SR830_HARMONIC_ATTRS[key]) != before.get(PPMS_SR830_HARMONIC_ATTRS[key])]\n'
         "        zurich = now.get('zurich_harmonic') != before.get('zurich_harmonic')\n"
         "        if altered or zurich or any(now[key] != before.get(key) for key in now if key.startswith('ppms_lockin_selection/')):\n"
         '            self._rte_apply_tab_harmonics(altered, zurich)\n'
         '        else:       # always: they were laid out above with the start-up harmonic, before the tab\'s own was in its box\n'
         '            self._refresh_ppms2_plot_layout()\n'
         '        return True\n'
         '    def _rte_apply_tab_harmonics(self, keys, zurich):\n'
         '        self._refresh_ppms2_plot_layout()\n'
         '        if zurich:\n'
         '            self._apply_ppms2_zurich_harmonic()\n'
         '        if self.ppms_environment_busy or self.ppms_field_scan_running:\n'
         '            return\n'
         '        jobs = [(key, self._rte_harmonic_orders(key)[0]) for key in keys if self.ppms_instrument_controllers[key].connected]\n'
         '        if jobs:\n'
         '            self.ppms_field_scan_stop_event.clear()\n'
         '            self._rte_submit(lambda: [self._rte_set_harmonic(key, harmonic) for key, harmonic in jobs])\n'
         '    def _rte_show_measurement_start(self, start):\n'
         '        state = self.__dict__\n'
         "        shown = state.setdefault('rte_measurement_shown', {})\n"
         "        fields = (state.get('rte_outer_ranges') or {}).get('Angle+Field') or [None]\n"
         "        loop_fields = (state.get('rte_outer_ranges') or {}).get(SWITCH_LOOP_SCAN_MODE) or [None]\n"
         "        for variable, own in ((state.get('ppms_transport_current_var'), start.get('current_ma', f'{RTE_TRANSPORT_CURRENT_RMS_MA:g}')), (fields[0], start.get('angle_field_g', RTE_OUTER_ROWS['Angle+Field']['defaults'][0]))):\n"
         '            if variable is not None and str(variable.get()).strip() != str(own):\n'
         '                variable.set(str(own))\n'
         "        for key, variable, base in (('harmonic_a', state.get('ppms_transport_harmonic_a_var'), '2'), ('pulse_width_us', state.get('rte_pulse_width_us'), f'{SWITCH_DEFAULT_PULSE_WIDTH_US:g}'), ('loop_field_g', loop_fields[0], RTE_OUTER_ROWS[SWITCH_LOOP_SCAN_MODE]['defaults'][0]), ('read_field_g', state.get('rte_states_read_field_g'), f'{SWITCH_STATE_READ_FIELD_G:g}')):\n"
         '            new, was = str(start.get(key, base)), shown.get(key, base)\n'
         '            if variable is None or new == was or str(variable.get()).strip() != was:\n'
         '                continue\n'
         '            variable.set(new)\n'
         '            shown[key] = new\n'
         "        own, cells = start.get('states') or (), [('states_count', state.get('rte_states_count'), str(len(SWITCH_DEFAULT_STATES)), str(len(start.get('states') or SWITCH_DEFAULT_STATES)))]\n"
         "        for index, variables in enumerate(state.get('rte_state_vars') or ()):\n"
         "            base = SWITCH_DEFAULT_STATES[index] if index < len(SWITCH_DEFAULT_STATES) else ('',) * len(variables)\n"
         "            new = own[index] if index < len(own) else (*base[:3], str(start.get('pulse_width_us', base[3]))) if base[3] and not own else base\n"
         "            cells += [(f'state_{index + 1}_{column}', variable, base[column], str(new[column])) for column, variable in enumerate(variables)]\n"
         '        for key, variable, base, new in cells:\n'
         '            was = shown.get(key, base)\n'
         '            if variable is not None and new != was and str(variable.get()).strip() == was:\n'
         '                variable.set(new)\n'
         '                shown[key] = new\n'
         '        self._rte_show_state_rows()\n'
         '    def _rte_run_name(self) -> str:\n'
         "        name, geometry = RTE_RUN_NAMES.get(self.__dict__.get('rte_measurement'), self.__dict__.get('rte_measurement')) or self.ppms_page_name, self.__dict__.get('rte_sse_geometry')\n"
         "        return f'{name}_{geometry.get()}' if name in RTE_GEOMETRY_TABS and geometry is not None and geometry.get() else name\n"
         '    def _append_ppms_live_csv(self, row):\n'
         "        recorder = self.__dict__.get('rte_recorder')\n"
         '        if recorder is None:\n'
         "            raise RuntimeError('No run is open; the point was not saved and the scan stopped')\n"
         '        recorder.append_row(row)\n'
         '    def _rte_scan_time_default(self, key, mode) -> str:\n'
         "        own = RTE_MEASUREMENT_START.get(self.__dict__.get('rte_measurement'), {}).get(key, {}).get(mode)\n"
         '        if own:\n'
         '            return str(own)\n'
         '        if mode == SWITCH_SCAN_MODE:\n'
         '            return f"{SWITCH_STATES_ACQUIRE_S if key == \'acquire_s\' else SWITCH_STATES_SETTLE_S:g}"\n'
         "        if key == 'acquire_s':\n"
         "            return f'{RTE_FIELD_ACQUISITION_S if mode in RTE_FIELD_SWEEP_MODES else SWITCH_ACQUISITION_S if mode in SWITCH_MODES else RTE_ACQUISITION_S:g}'\n"
         "        return f'{SWITCH_SETTLE_S if mode in SWITCH_6221_MODES else RTE_SETTLE_S:g}'\n"
         '    def _rte_follow_scan_times(self, mode):\n'
         "        acquire = self.__dict__.get('ppms_acquisition_time_var')\n"
         '        if acquire is not None:\n'
         "            shown = self.__dict__.get('rte_acquisition_default_shown')\n"
         "            new = self._rte_scan_time_default('acquire_s', mode)\n"
         '            if shown is None or str(acquire.get()).strip() == shown:\n'
         '                acquire.set(new)\n'
         '                self.rte_acquisition_default_shown = new\n'
         "        settle = self.__dict__.get('ppms_field_scan_stable_var')\n"
         "        if settle is not None and 'rte_settle_default_shown' in self.__dict__:\n"
         "            new = self._rte_scan_time_default('settle_s', mode)\n"
         '            if str(settle.get()).strip() == self.rte_settle_default_shown:\n'
         '                settle.set(new)\n'
         '                self.rte_settle_default_shown = new\n'
         '    def _rte_mode_changed(self, _event=None):\n'
     )),
    ('                row = dict(module=self.ppms_page_name, scan_mode=mode, loop=loop, point=point,\n',
     "                row = dict(module=self.ppms_page_name, **({'measurement': self.rte_measurement} if self.__dict__.get('rte_measurement') else {}), scan_mode=mode, loop=loop, point=point,\n"),
    ((
        '            file_name=typed_name, mode=mode,\n'
        "            plan=dict(**(dict(typed=box(state.get('rte_switch2_pulses_var'"
    ),
     (
         "            file_name=typed_name, **({'measurement': state['rte_measurement']} if state.get('rte_measurement') else {}), mode=mode,\n"
         "            plan=dict(**(dict(typed=box(state.get('rte_switch2_pulses_var'"
     )),
    ("SWITCH_DEFAULT_FIELDS_G = '-12'\n",
     "SWITCH_DEFAULT_FIELDS_G = '-12'\nSWITCH_LOOP_DEFAULT_FIELDS_G = SWITCH_DEFAULT_FIELDS_G\n"),
    ("    SWITCH_LOOP_SCAN_MODE: dict(label='Outer field G:', defaults=(SWITCH_DEFAULT_FIELDS_G,),\n",
     "    SWITCH_LOOP_SCAN_MODE: dict(label='Outer field G:', defaults=(SWITCH_LOOP_DEFAULT_FIELDS_G,),\n"),
    # One row where there were two (user, 2026-11-27: "shrink the two row in the figure to one row", "this also
    # one row"): the scan note beside Round trip wherever there is room, the stage block in one row under the
    # parameters and lock-ins where it fits, and the supply's and field's live lines wide enough for one line
    # where the connections are in two columns.  A narrow window keeps the two rows.
    ((
        '    def _rte_arrange_connection_columns(self, measurement, rack, instruments, live):\n'
        '        def rack_width() -> int:\n'
    ),
     (
         '    def _rte_arrange_connection_columns(self, measurement, rack, instruments, live):\n'
         '        def live_zero_px(widget) -> int:\n'
         "            return tkfont.nametofont('TkDefaultFont', root=widget).measure('0')\n"
         '        def rack_width() -> int:\n'
     )),
    ('            moved = max((widget.winfo_reqwidth() for widget in live), default=0)\n',
     "            moved = max((RTE_LIVE_WIDE_CHARS * live_zero_px(live[0]) + 16, RTE_LIVE_FIELD_CHARS * live_zero_px(live[1]) + 16 + live[2].winfo_reqwidth() + 6)) if len(live) == 3 else max((RTE_LIVE_WIDE_CHARS * live_zero_px(widget) + 16 if widget.winfo_class() == 'TLabel' else widget.winfo_reqwidth() for widget in live), default=0)\n"),
    ((
        '            measurement._rte_live_beside_rack = not side\n'
        '            try:\n'
    ),
     (
         '            measurement._rte_live_beside_rack = not side\n'
         '            try:\n'
         '                for widget in live:\n'
         "                    if widget.winfo_class() == 'TLabel':\n"
         '                        chars = (RTE_LIVE_FIELD_CHARS if len(live) == 3 and widget is live[1] else RTE_LIVE_WIDE_CHARS) if side else 32\n'
         '                        widget.configure(width=chars, wraplength=chars * live_zero_px(widget))\n'
     )),
    ('                    note = stacked and room > 1 and room >= rows_width + note_label.winfo_reqwidth() + 14\n',
     '                    note = room > 1 and room >= rows_width + note_label.winfo_reqwidth() + 14\n'),
    ((
        "                if self.__dict__.get('rte_note_place', 'under') != ('beside' if note else 'under'):\n"
        "                    self.rte_note_place = 'beside' if note else 'under'\n"
        '                    note_label.grid_configure(**(note_beside if note else note_under))\n'
    ),
     (
         "                note_place = ('beside' if stacked else 'beside, wide') if note else 'under'\n"
         "                if self.__dict__.get('rte_note_place', 'under') != note_place:\n"
         '                    self.rte_note_place = note_place\n'
         "                    note_label.grid_configure(**({**note_beside, 'sticky': 'e' if stacked else 'w'} if note else note_under))\n"
     )),
    ('            def arrange_stage_block(_event=None):\n',
     (
         '            zero_cell = self.rte_stage_slot\n'
         '            stage_live, stage_widths = live, {}\n'
         '            def stage_tall_width():\n'
         "                if not getattr(stage_box, '_rte_stage_one_row', False):\n"
         "                    stage_widths['tall'] = stage_box.winfo_reqwidth()\n"
         "                return stage_widths.get('tall', 0)\n"
         '            def stage_one_row(one_row):\n'
         "                if getattr(stage_box, '_rte_stage_one_row', False) is one_row:\n"
         '                    return\n'
         '                stage_box._rte_stage_one_row = one_row\n'
         '                if one_row:\n'
         "                    zero_cell.grid_configure(row=0, column=5, columnspan=1, sticky='ew', padx=(6, 0))\n"
         "                    stage_live.grid_configure(row=0, column=6, columnspan=1, sticky='w', padx=(6, 0))\n"
         '                else:\n'
         "                    zero_cell.grid_configure(row=1, column=0, columnspan=2, sticky='ew', padx=0)\n"
         "                    stage_live.grid_configure(row=1, column=2, columnspan=3, sticky='w', padx=(2, 0))\n"
         '            def arrange_stage_block(_event=None):\n'
     )),
    ('                    block = 16 + stage_box.winfo_reqwidth()\n',
     '                    block = 16 + stage_tall_width()\n'),
    ((
        "                place = 'beside lock-ins' if beside else 'under params' if side else 'under lock-ins'\n"
        "                if getattr(stage_box, '_rte_stage_place', None) == place:\n"
        '                    return\n'
        '                stage_box._rte_stage_place = place\n'
    ),
     (
         "                place = 'beside lock-ins' if beside else 'under params' if side else 'under lock-ins'\n"
         '                try:\n'
         "                    one_row = place == 'under params' and params.winfo_reqwidth() + lockins.winfo_reqwidth() >= stage_tall_width() + zero_cell.winfo_reqwidth() + 16\n"
         '                except (tk.TclError, ValueError):\n'
         '                    return\n'
         "                if getattr(stage_box, '_rte_stage_place', None) == place and getattr(stage_box, '_rte_stage_one_row', False) is one_row:\n"
         '                    return\n'
         '                stage_box._rte_stage_place = place\n'
         '                stage_one_row(one_row)\n'
     )),
    ("                    stage_box.grid_configure(in_=body, row=1, column=0, columnspan=1, sticky='nw', padx=0, pady=(4, 0))\n",
     "                    stage_box.grid_configure(in_=body, row=1, column=0, columnspan=2 if one_row else 1, sticky='nw', padx=0, pady=(4, 0))\n"),
    ("RTE_ANGLE_DEFAULT_RANGE if angle else SWITCH_LOOP_DEFAULT_RANGE if mode == SWITCH_LOOP_SCAN_MODE else () if switch else RTE_FIELD_DEFAULT_RANGE",
     "RTE_ANGLE_DEFAULT_RANGE if angle else (RTE_MEASUREMENT_START.get(self.__dict__.get('rte_measurement'), {}).get('ranges', {}).get(mode) or SWITCH_LOOP_DEFAULT_RANGE) if mode == SWITCH_LOOP_SCAN_MODE else () if switch else (RTE_MEASUREMENT_START.get(self.__dict__.get('rte_measurement'), {}).get('ranges', {}).get(mode) or RTE_FIELD_DEFAULT_RANGE)"),
    # Settle s and Acquire s of a scan may be the measurement's own (settle_s, acquire_s in RTE_MEASUREMENT_START):
    # the page's two blocks, word for word, are _rte_follow_scan_times above, which also runs when the tab changes
    # and the scan stays.
    ((
        "        acquire = self.__dict__.get('ppms_acquisition_time_var')\n"
        '        if acquire is not None:\n'
        "            shown = self.__dict__.get('rte_acquisition_default_shown')\n"
        "            new = f'{RTE_FIELD_ACQUISITION_S if mode in RTE_FIELD_SWEEP_MODES else SWITCH_ACQUISITION_S if switch else RTE_ACQUISITION_S:g}'\n"
        '            if shown is None or str(acquire.get()).strip() == shown:\n'
        '                acquire.set(new)\n'
        '                self.rte_acquisition_default_shown = new\n'
        "        settle = self.__dict__.get('ppms_field_scan_stable_var')\n"
        "        if settle is not None and 'rte_settle_default_shown' in self.__dict__:\n"
        "            new = f'{SWITCH_SETTLE_S if mode in SWITCH_6221_MODES else RTE_SETTLE_S:g}'\n"
        '            if str(settle.get()).strip() == self.rte_settle_default_shown:\n'
        '                settle.set(new)\n'
        '                self.rte_settle_default_shown = new\n'
    ),
     '        loops = RTE_MEASUREMENT_START.get(self.__dict__.get(\'rte_measurement\'), {}).get(\'loops\', {}).get(mode)\n'
     '        if loops is not None:\n'
     '            self.ppms_field_scan_loop_var.set(loops)\n'
     '        self._rte_follow_scan_times(mode)\n'),
    # How a run is saved (user, 2026-11-28: "standardize the file-saving logic across all parts of the code and ensure
    # that the file and variable naming conventions are consistent"):
    # - one name: the measurement's (the tab's), in the two questions at the start, in a blank name's
    #   <name>_<date>_<time>, in the error windows about the run's files and in Save CSV as;
    # - one writer: the run's recorder (SHHVScanRecorder below) makes the folder and writes the live CSV, the log
    #   and the Switch scans' trace CSV, each under its lock, flushed to the disk, the CSVs as UTF-8 with a BOM;
    # - one rule for file names: <folder>/<stem>/<stem>.csv, <stem>.log and <stem>_<part>.<ext> for the rest
    #   (<stem>_trace.csv, <stem>_plots_snapshot.png, Save CSV as: <stem>_copy.csv).
    # The names of the files and of the CSV's columns and the log's fields are as they were: the analysis scripts
    # read them.
    ("        folder = filedialog.askdirectory(parent=self.root, title=f'{self.ppms_page_name} live CSV folder')\n",
     "        folder = self._rte_auto_folder() or filedialog.askdirectory(parent=self.root, title=f'{self._rte_run_name()}: folder to save the run in')\n"),
    ("        typed = ask_scan_file_stem(self.root, f'{self.ppms_page_name} file name')\n",
     "        typed = '' if self._rte_auto_launching() else ask_scan_file_stem(self.root, f'{self._rte_run_name()}: file name')\n"),
    ("        stem = typed or time.strftime(f'{self.ppms_page_name}_%Y%m%d_%H%M%S')\n",
     '        run_name = self._rte_auto_run_name() or self._rte_run_name()\n'),
    ('                recorder = SHHVScanRecorder(Path(folder), stem, self.ppms_page_name)\n',
     '                recorder = SHHVScanRecorder(Path(folder), typed, run_name)\n'),
    ('            self.ppms_live_csv_path, self.ppms_live_csv_fields = path, None\n', ''),
    # The lamps of the instruments box, which is above the tabs, are counted too (user, 2026-12-19, with "0 of 0 instruments
    # connected": "the light of instruments connected seems not correct"); a supply that is not the chosen one is not shown and not counted.
    ("                if path.startswith(tab + \".\"):\n                    pages[name].append(getattr(canvas, \"_lamp_state\", \"off\"))\n                    break\n",
     "                if path.startswith(tab + \".\"):\n                    pages[name].append(getattr(canvas, \"_lamp_state\", \"off\"))\n                    break\n"
     "            else:\n                if canvas.winfo_manager():\n                    pages.setdefault(\"Instruments\", []).append(getattr(canvas, \"_lamp_state\", \"off\"))\n"),
    # Auto-SHHV: the LS643 stays at the pre-scan's field for the field sequence that starts at the same field (user,
    # 2026-12-19: "from step 1 to step 2, no need to zero the field. because they're all 7000Oe setting.").  Only after
    # a scan that ran to its end; the 6221 is zeroed as ever.
    ("            self._rte_harmonic_passes_worker(mode, plan, passes, limit, stable, duration, field_current, outer)\n        finally:\n            self.rte_scan_outputs = self._rte_zero_outputs_after_scan()\n",
     "            self._rte_harmonic_passes_worker(mode, plan, passes, limit, stable, duration, field_current, outer)\n            clean = True\n        finally:\n"
     "            self.rte_scan_outputs = self._rte_zero_outputs_after_scan(hold_field=clean and self._rte_auto_hold_field())\n"),
    # Review, 2026-12-19: a refused start of the field sequence shows a box that waits for OK: the held supply is zeroed before it.
    ("            messagebox.showerror(f'{self.ppms_page_name} scan parameters', str(error), parent=self.root)\n",
     "            self._rte_auto_zero_held()\n            messagebox.showerror(f'{self.ppms_page_name} scan parameters', str(error), parent=self.root)\n"),
    # ... and the held supply is not called a failed zero in the status and the run log.
    ("def rte_outputs_text(results, check=True, supply='KEPCO'):\n    names = (\"6221\", supply)\n",
     "def rte_outputs_text(results, check=True, supply='KEPCO'):\n    if results and results.get('kepco') == RTE_AUTO_FIELD_HELD:\n"
     "        return rte_outputs_text({key: value for key, value in results.items() if key != 'kepco'} | {'kepco': 'not connected'}, check, supply).replace(f'{supply} not connected', f'{supply} {RTE_AUTO_FIELD_HELD}')\n"
     "    names = (\"6221\", supply)\n"),
    ("    def _rte_harmonic_scan_worker(self, mode, plan, passes, limit, stable, duration, field_current=None, outer=None):\n        self.rte_scan_outputs = None\n",
     "    def _rte_harmonic_scan_worker(self, mode, plan, passes, limit, stable, duration, field_current=None, outer=None):\n        self.rte_scan_outputs = None\n        clean = False\n"),
    ("    def _rte_zero_outputs_after_scan(self):\n        supply = self._rte_supply()\n",
     "    def _rte_zero_outputs_after_scan(self, hold_field=False):\n        supply = self._rte_supply()\n        hold_field = bool(hold_field and supply.lakeshore and supply.connected)\n"),
    ("        steps = [('6221', self._rte_zero_6221_after_scan), ('kepco', kepco_off)]\n        avtech = self.rte_controllers.get('avtech')\n",
     "        steps = [('6221', self._rte_zero_6221_after_scan)] + ([] if hold_field else [('kepco', kepco_off)])\n        avtech = self.rte_controllers.get('avtech')\n"),
    ("        results = zero_scan_outputs(steps)\n        self._rte_log('outputs_zeroed', **results, **{'magnet_supply': supply.name} if supply.lakeshore else {})\n",
     "        results = zero_scan_outputs(steps)\n        if hold_field:\n            results['kepco'] = RTE_AUTO_FIELD_HELD\n"
     "        self._rte_log('outputs_zeroed', **results, **{'magnet_supply': supply.name} if supply.lakeshore else {})\n"),
    ((
        "        path = recorder.directory / f'{recorder.csv_path.stem}_trace.csv'\n"
    ),
     "        path = recorder.part_path('trace', 'csv')\n"),
    ((
        '        try:\n'
        '            new = not path.exists()\n'
        "            with path.open('a', newline='', encoding='utf-8') as handle:\n"
        '                writer = csv.writer(handle)\n'
        '                if new:\n'
        '                    writer.writerow(SWITCH_TRACE_COLUMNS)\n'
        '                writer.writerows(lines)\n'
        '            self.rte_switch_trace_path = path\n'
        '        except OSError as error:\n'
    ),
     (
         '        try:\n'
         "            self.rte_switch_trace_path = recorder.append_part_rows('trace', SWITCH_TRACE_COLUMNS, lines)\n"
         '        except (OSError, RuntimeError) as error:\n'
     )),
    ("title=f'Save {self.ppms_page_name} CSV as'",
     "title=f\"{self.ppms_field_scan_rows[0].get('measurement') or self.ppms_page_name}: save CSV as\""),
    ("initialfile=time.strftime(f'{self.ppms_page_name}_%Y%m%d_%H%M%S.csv'),",
     "initialfile=f'{Path(folder).name}_copy.csv' if where else time.strftime(f\"{self.ppms_field_scan_rows[0].get('measurement') or self.ppms_page_name}_%Y%m%d_%H%M%S.csv\"),"),
    ("f'{self.ppms_page_name} CSV export'",
     "f\"{self.ppms_field_scan_rows[0].get('measurement') or self.ppms_page_name}: CSV export\""),
    # The Switch scan runs states (user, 2026-11-28: "change the switch scan mode to set the state 1, 2, 3, 4... like
    # MS_four state? the each state can contain settings like stage angle, field, pulse mA, pulse us, the readout
    # current remains the value in the setting"; then chosen from three questions: a table with one row a state,
    # every state read at 0 G as MS-fourState reads, the states in their order times Cycles).
    # - The Scan box shows a table in place of "Pulses mA", "Outer field G" and the Pulse us box: States (how many
    #   rows), and Angle, Field G, Pulse mA, Pulse us for each state.
    # - One state: the read current off; the stage to the state's angle (at the read field, 0 G); the field to the
    #   state's; the pulse; the field back to 0 G; the read current on again, the settling and the read.  The read
    #   current, its frequency, the compliance and the number of pulses a write are the Settings boxes', as before.
    # - The pulse is logged when it is sent, before the field goes back (review, 2026-11-28: a Stop or a failure on
    #   the way back must not leave a delivered pulse out of the run log); the row's event is "state_written".  A
    #   state's field is held to the +/-7300 G of the page's typed fields, and Stop stage also holds the next pulse.
    # - The Angle boxes are filled for every state or for none: with none the stage is not moved and need not be
    #   connected, as in the Switch scan before.
    # - In the scan's own terms the read field is its one "outer" field, so the start, the end and the files of a
    #   Switch scan are the page's as they were.  Switch-loop and Switch2 are not changed.
    ("        self.rte_edit_widgets.append((pulses, 'normal'))\n",
     "        self.rte_edit_widgets.append((pulses, 'normal'))\n        self._rte_build_states_table(scan, scan_rows)\n"),
    ('        self._rte_show_avtech_row()\n        if not self.ppms_field_scan_rows:\n',
     '        self._rte_show_avtech_row()\n        self._rte_show_states(mode)\n        if not self.ppms_field_scan_rows:\n'),
    ("            note.set(RTE_SCAN_NOTES.get(mode, RTE_SCAN_NOTES['Current']).replace('KEPCO', name))\n",
     "            note.set(RTE_SCAN_NOTES.get(mode, RTE_SCAN_NOTES['Current']).replace('KEPCO', name))\n        self._rte_hide_state_parts()\n"),
    ('                    for widget, options in zip(pulse_widgets, pulse_beside if pulse else self.rte_pulse_under_options):\n                        widget.grid_configure(**options)\n',
     '                    for widget, options in zip(pulse_widgets, pulse_beside if pulse else self.rte_pulse_under_options):\n                        widget.grid_configure(**options)\n                    self._rte_hide_state_parts()\n'),
    ("    SWITCH_SCAN_MODE: 'Switch: 6221 pulse mA; outer: field G',\n",
     "    SWITCH_SCAN_MODE: 'States x Cycles; read at Zero G',\n"),
    ('            turns = mode in RTE_STAGE_MODES\n',
     "            turns = mode in RTE_STAGE_MODES or (mode == SWITCH_SCAN_MODE and self._rte_switch_states_typed()[0]['angle_deg'] is not None)\n"),
    ('else rte_pulse_list(self.rte_switch_pulses_var.get()) if mode == SWITCH_SCAN_MODE else None)\n',
     "else tuple(state['pulse_ma'] for state in self._rte_switch_states_typed()) if mode == SWITCH_SCAN_MODE else None)\n"),
    ('                                 self.ppms_field_scan_loop_var.get(), self.rte_round_trip.get(),\n',
     '                                 self.ppms_field_scan_loop_var.get(), self.rte_round_trip.get() and mode != SWITCH_SCAN_MODE,\n'),
    ("                kind = 'a Field+Angle scan' if field_angle else 'an angle scan'\n",
     "                kind = 'a Field+Angle scan' if field_angle else 'the angles of the states (or empty every Angle ° box: the stage is then not moved)' if switch else 'an angle scan'\n"),
    ('                outer = rte_outer_list_plan(self.rte_outer_ranges[mode][0].get())\n                for value in outer:\n',
     '                outer = (self._rte_states_read_field(),) if mode == SWITCH_SCAN_MODE else rte_outer_list_plan(self.rte_outer_ranges[mode][0].get())\n                for value in outer:\n'),
    ('self._rte_switch_pulse_settings(plan, settings) if switch else None\n',
     '(self._rte_states_pulse_settings(settings) if mode == SWITCH_SCAN_MODE else self._rte_switch_pulse_settings(plan, settings)) if switch else None\n'),
    ('        if outer and angle:\n            angles = [target for _loop, _point, target in plan] * (len(outer) * len(passes))\n',
     "        if switch and pulse.get('states'):\n            least_s += self._rte_states_least_extra_s(pulse, plan, passes)\n        if outer and angle:\n            angles = [target for _loop, _point, target in plan] * (len(outer) * len(passes))\n"),
    ("                    order='read current off, pulse, read current on again, settle, read',\n                    read_settle_s=switch_settle_s, read_settle_time_constants=SWITCH_READ_SETTLE_TAUS)\n",
     "                    order='read current off, pulse, read current on again, settle, read',\n                    read_settle_s=switch_settle_s, read_settle_time_constants=SWITCH_READ_SETTLE_TAUS)\n                if pulse.get('states'):\n                    self._rte_states_run_settings(run_settings, pulse)\n"),
    ("            self.ppms_plot_x_range = (min((p[2] for p in plan)), max((p[2] for p in plan))) if switch or mode == 'Current' else None\n",
     "            self.rte_plot_states = len(pulse['states']) if switch and pulse.get('states') else 0\n            self.ppms_plot_x_range = (0.5, self.rte_plot_states * plan[-1][0] + 0.5) if self.rte_plot_states else (min((p[2] for p in plan)), max((p[2] for p in plan))) if switch or mode == 'Current' else None\n"),
    ("            elif switch:\n                self.ppms_field_scan_status_var.set(f'{self.ppms_page_name} {mode}: {len(outer)} fields x {len(plan)} pulses; {self.ppms_field_scan_total} points')\n",
     "            elif switch and pulse.get('states'):\n                self.rte_stage_where = 'stage not moved'\n                self.ppms_field_scan_status_var.set(f\"{self.ppms_page_name} {mode}: {len(pulse['states'])} states x {len(plan) // len(pulse['states'])} cycle(s); {self.ppms_field_scan_total} points\")\n            elif switch:\n                self.ppms_field_scan_status_var.set(f'{self.ppms_page_name} {mode}: {len(outer)} fields x {len(plan)} pulses; {self.ppms_field_scan_total} points')\n"),
    ("                               if outer and angle else\n                               f'; fields as typed: {rte_outer_values_text(outer, 50)} (± '\n",
     "                               if outer and angle else\n                               self._rte_states_log_text(pulse, plan, settings) if switch and pulse.get('states') else\n                               f'; fields as typed: {rte_outer_values_text(outer, 50)} (± '\n"),
    ("        if pulse.get('source') == 'Avtech':\n            return self._rte_switch2_question(plan, outer, passes, limit, pulse, settings, settle_text, least_text, ramp_text)\n",
     "        if pulse.get('states'):\n            return self._rte_states_question(plan, passes, limit, pulse, settings, settle_text, least_text, ramp_text)\n        if pulse.get('source') == 'Avtech':\n            return self._rte_switch2_question(plan, outer, passes, limit, pulse, settings, settle_text, least_text, ramp_text)\n"),
    ("                    self._rte_log('pulse', index=progress, step_index=step_index, loop=loop, point=point, **pulse_columns)\n",
     "                    self._rte_log('state_written' if pulse.get('states') else 'pulse', index=progress, step_index=step_index, loop=loop, point=point, **pulse_columns)\n"),
    ('                    pulse_columns = self._rte_avtech_pulse(target, pulse) if avtech else self._rte_switch_pulse(target, pulse)\n',
     (
         "                    if pulse.get('states'):\n"
         '                        try:\n'
         '                            pulse_columns = self._rte_state_write(supply, limit, pulse, loop, point, progress)\n'
         '                        except PPMSScanCancelled:\n'
         '                            raise\n'
         '                        except Exception as state_error:\n'
         "                            stage_failure, field_failure = (getattr(state_error, 'rte_state_part', '') == part for part in ('stage', 'field'))\n"
         '                            raise\n'
         '                    else:\n'
         '                        pulse_columns = self._rte_avtech_pulse(target, pulse) if avtech else self._rte_switch_pulse(target, pulse)\n'
     )),
    ("'pulse_amplitude_v' if avtech else 'pulse_current_ma' if switch else '6221_current_rms_ma'\n",
     "'pulse_amplitude_v' if avtech else 'state' if switch and pulse.get('states') else 'pulse_current_ma' if switch else '6221_current_rms_ma'\n"),
    ("                          'pulse': ('pulse_current_ma', '6221 pulse current (mA)'),\n",
     "                          'pulse': ('pulse_current_ma', '6221 pulse current (mA)'),\n                          'state': ('state', 'State'),\n"),
    # The Switch scan's cycles side by side (user's figure of two cycles drawn over each other, 2026-11-28: "for
    # switch cycle, the first row should have 1,2,3,4,5,6,1,2,3,4,5,6... this type x-axis"): a point is drawn at
    # (cycle - 1) x states + state, all cycles are one line, and the axis is labelled with the states' numbers.
    ("            x_value = row.get(x_key)\n            if isinstance(x_value, (float, int)):\n                step = rte_outer_step_of(row)\n                tail = f\"P{row.get('harmonic_pass', 1)} L{row['loop']}\"\n",
     "            x_value = row.get(x_key)\n            if isinstance(x_value, (float, int)):\n                step = rte_outer_step_of(row)\n                x_value, tail = (x_value + (row['loop'] - 1) * cycle, f\"P{row.get('harmonic_pass', 1)}\") if cycle else (x_value, f\"P{row.get('harmonic_pass', 1)} L{row['loop']}\")\n"),
    ("        prepared = []\n        for row in self.ppms_field_scan_rows:\n            x_value = row.get(x_key)\n            if isinstance(x_value, (float, int)):\n                step = rte_outer_step_of(row)\n",
     "        prepared, cycle = [], self.__dict__.get('rte_plot_states', 0) if axis == 'state' else 0\n        for row in self.ppms_field_scan_rows:\n            x_value = row.get(x_key)\n            if isinstance(x_value, (float, int)):\n                step = rte_outer_step_of(row)\n"),
    ("                    x_range=None if axis == 'angle' else (self.__dict__.get('ppms_plot_x_range') if axis != 'field' else None) or (math.inf, -math.inf),\n",
     "                    x_range=None if axis == 'angle' else (self.__dict__.get('ppms_plot_x_range') if axis != 'field' else None) or (math.inf, -math.inf),\n                    **({'x_cycle': cycle} if cycle else {}),\n"),
    ("        angle_x_range=None,\n        x_range=None,\n    ) -> None:\n",
     "        angle_x_range=None,\n        x_range=None,\n        x_cycle=None,\n    ) -> None:\n"),
    ("        for tick_index, x_value in enumerate(x_ticks):\n            x = left + (x_value - x_min) / (x_max - x_min) * plot_width\n            canvas.create_line(x, top + plot_height, x, top + plot_height + 4)\n            if not hide_x_labels:\n",
     "        cycle_ticks = rte_state_cycle_ticks(x_cycle, x_min, x_max, plot_width) if x_cycle else None\n        for tick_index, x_value in enumerate(x_ticks if cycle_ticks is None else [tick[0] for tick in cycle_ticks]):\n            x = left + (x_value - x_min) / (x_max - x_min) * plot_width\n            canvas.create_line(x, top + plot_height, x, top + plot_height + 4)\n            if cycle_ticks is not None:\n                if cycle_ticks[tick_index][1] and not hide_x_labels:\n                    canvas.create_text(x, top + plot_height + 15, text=cycle_ticks[tick_index][1])\n                continue\n            if not hide_x_labels:\n"),
    ("        pulse_axis = axis in ('pulse', 'avtech')\n",
     "        pulse_axis = axis in ('pulse', 'avtech', 'state')\n"),
    ("        return self.__dict__.get('ppms_plot_axis') in ('pulse', 'avtech')\n",
     "        return self.__dict__.get('ppms_plot_axis') in ('pulse', 'avtech', 'state')\n"),
    # The table goes beside the scan's rows where the Scan box is wide enough (it then costs the plots little height),
    # and in the first row, beside the scan list, where it is not; beside, the pulse row and the note stay under.
    # (The scan rows' width is counted without the table, then with it in the first row: the Scan box asks for the
    # second, and the table goes beside the rows when the box is at least the first plus the table.)
    ('                    if (not outer_row and str(widget) in under) or widget is note_label:\n',
     "                    if (not outer_row and str(widget) in under) or widget is note_label or widget in self._rte_states_not_rows():\n"),
    ('                    info = pulse_under.get(str(widget)) or under.get(str(widget)) or widget.grid_info()\n',
     "                    info = pulse_under.get(str(widget)) or under.get(str(widget)) or (self.__dict__.get('rte_states_moved') or {}).get(str(widget), (None, None))[1] or widget.grid_info()\n"),
    ('        scan_notes.columnconfigure(0, weight=1)\n',
     '        scan_notes.columnconfigure(0, weight=1)\n        self.rte_scan_status_box, self.rte_scan_notes_box = scan_status, scan_notes\n'),
    ('                if outer_row:\n                    self.rte_scan_rows_columns = widths\n                return sum(widths)\n',
     '                base = sum(widths)\n                widths[6] += max(0, self._rte_states_under_px() - sum(widths[1:]))\n                if outer_row:\n                    self.rte_scan_rows_columns, self.rte_scan_rows_base = widths, base\n                return sum(widths)\n'),
    ("                    pulse = stacked and room > 1 and self.rte_outer_place == 'under' and room >= rows_width + pulse_need\n",
     "                    pulse = stacked and room > 1 and self.rte_outer_place == 'under' and room >= rows_width + pulse_need + self._rte_states_beside_px()\n"),
    ('                    note = room > 1 and room >= rows_width + note_label.winfo_reqwidth() + 14\n',
     '                    note = room > 1 and room >= rows_width + note_label.winfo_reqwidth() + 14 + self._rte_states_beside_px()\n'),
    ('    def _rte_mode_changed(self, _event=None):\n', r"""    def _rte_build_states_table(self, scan, scan_rows):
        self.rte_states_count = tk.StringVar(value=str(len(SWITCH_DEFAULT_STATES)))
        self.rte_state_vars = [tuple(tk.StringVar(value=text) for text in (SWITCH_DEFAULT_STATES[index] if index < len(SWITCH_DEFAULT_STATES) else ('',) * len(SWITCH_STATE_COLUMNS))) for index in range(SWITCH_STATES_MAX)]
        frame = ttk.Frame(scan_rows)
        head = ttk.Frame(frame)
        head.grid(row=0, column=0, sticky='w')
        ttk.Label(head, text='States').grid(row=0, column=0)
        count = ttk.Entry(head, textvariable=self.rte_states_count, width=3)
        count.grid(row=0, column=1, padx=(3, 6))
        self.rte_edit_widgets.append((count, 'normal'))
        self.rte_states_read_field_g = tk.StringVar(value=f'{SWITCH_STATE_READ_FIELD_G:g}')
        read = ttk.Entry(scan_rows, textvariable=self.rte_states_read_field_g, width=6)
        self.rte_states_read_widgets = [ttk.Label(scan_rows, text='Zero G'), read]
        self.rte_states_read_widgets[0].grid(row=1, column=1, sticky='e', padx=(4, 0))
        read.grid(row=1, column=2, padx=2, sticky='ew')
        for widget in self.rte_states_read_widgets:
            widget.grid_remove()
        self.rte_edit_widgets.append((read, 'normal'))
        for column, title in enumerate(SWITCH_STATE_COLUMNS, 1):
            ttk.Label(frame, text=title).grid(row=0, column=column, padx=2)
        self.rte_state_rows = []
        for number, variables in enumerate(self.rte_state_vars, 1):
            widgets = [ttk.Label(frame, text=str(number))]
            widgets[0].grid(row=number, column=0, sticky='e', padx=(0, 6))
            for column, variable in enumerate(variables, 1):
                entry = ttk.Entry(frame, textvariable=variable, width=6)
                entry.grid(row=number, column=column, padx=2, pady=1)
                self.rte_edit_widgets.append((entry, 'normal'))
                widgets.append(entry)
            self.rte_state_rows.append(widgets)
        self.rte_states_under = dict(row=0, column=1, columnspan=RTE_SCAN_ROWS_LAST_COLUMN, rowspan=1, sticky='w', padx=(4, 2))
        self.rte_states_beside = dict(row=1, column=0, columnspan=1, rowspan=5, sticky='nw', padx=(2, 16))
        frame.grid(**self.rte_states_under)
        frame.grid_remove()
        self.rte_states_frame, self.rte_states_scan_box, self.rte_states_place = frame, scan, 'under'
        for widget in (scan, scan_rows):
            widget.bind('<Configure>', self._rte_arrange_states, add='+')
        for event in ('<KeyRelease>', '<FocusOut>'):
            count.bind(event, lambda _event: self._rte_show_state_rows(), add='+')
        self._rte_show_state_rows()
    def _rte_show_state_rows(self):
        rows = self.__dict__.get('rte_state_rows') or ()
        try:
            count = int(str(self.rte_states_count.get()).strip())
        except (ValueError, tk.TclError):
            return
        if not 1 <= count <= len(rows):
            return
        for number, widgets in enumerate(rows, 1):
            for widget in widgets:
                if number <= count:
                    widget.grid()
                else:
                    widget.grid_remove()
    def _rte_show_states(self, mode):
        frame = self.__dict__.get('rte_states_frame')
        if frame is None:
            return
        if mode != SWITCH_SCAN_MODE and self.__dict__.get('rte_states_moved'):
            self._rte_states_place_rows(False)
            self.rte_states_place, self.rte_states_guard = 'under', {}
        for widget in (frame, *(self.__dict__.get('rte_states_read_widgets') or ())):
            widget.grid() if mode == SWITCH_SCAN_MODE else widget.grid_remove()
        combo = self.__dict__.get('rte_scan_mode_combo')
        if combo is not None:
            combo.grid(row=0, column=0, sticky='w' if self.__dict__.get('rte_states_moved') else 'n' if mode == SWITCH_SCAN_MODE else '')
        self._rte_hide_state_parts()
        room = self.__dict__.get('rte_keep_settings_room')
        if room is not None:
            self.root.after_idle(room)
        self._rte_arrange_states()
    def _rte_states_under_px(self) -> int:
        frame = self.__dict__.get('rte_states_frame')
        try:
            return frame.winfo_reqwidth() + 6 if frame is not None and frame.winfo_manager() == 'grid' else 0
        except (tk.TclError, AttributeError):
            return 0
    def _rte_states_wide_px(self) -> int:       # the Scan box with its rows right of the states' table
        state = self.__dict__
        scan, columns = state.get('rte_states_scan_box'), state.get('rte_scan_rows_columns')
        if not self._rte_states_under_px() or scan is None or not columns:
            return 0
        first = max(self.rte_start_button.winfo_reqwidth(), self.rte_pulse_widgets[0].winfo_reqwidth())     # without the scan list's column
        return self._pair_inset(scan) + state['rte_states_frame'].winfo_reqwidth() + 18 + state['rte_scan_rows_base'] - columns[0] + first
    def _rte_states_not_rows(self) -> tuple:
        state = self.__dict__
        return state.get('rte_states_frame'), state.get('rte_scan_status_box'), state.get('rte_scan_notes_box')
    def _rte_states_place_rows(self, beside):
        # Beside: the scan list and the states' table at the left, the boxes, Start and Stop, the progress and the status lines
        # right of the table (user, 2026-12-23: "put left scan/stop, progress bar, etc on the right of pulse us pls.").  Not
        # beside (a narrow window, another scan): every part back in its own cell, the table in the first row.
        state = self.__dict__
        (frame, status, notes), combo, moved = self._rte_states_not_rows(), state['rte_scan_mode_combo'], state.setdefault('rte_states_moved', {})
        for widget, options in moved.values():
            shown = widget.winfo_manager() == 'grid'
            widget.grid_configure(**options)
            if not shown:
                widget.grid_remove()
        moved.clear()
        rows = frame.master
        if beside:
            for widget in rows.grid_slaves():
                if widget not in (frame, combo):
                    options = widget.grid_info()
                    moved[str(widget)] = widget, options
                    widget.grid_configure(row=max(0, min(2, int(options['row']) - 1)), column=int(options['column']) + RTE_STATES_SHIFT)
            for row, widget in ((3, status), (4, notes)):
                moved[str(widget)] = widget, widget.grid_info()
                widget.grid_configure(in_=rows, row=row, column=RTE_STATES_SHIFT, columnspan=RTE_SCAN_ROWS_LAST_COLUMN)
                self._stfmr_lockin_raise(widget, rows)
        rows.rowconfigure(5, weight=1 if beside else 0)     # a long table does not pull the rows beside it apart
        rows.columnconfigure(RTE_STATES_SHIFT + RTE_SCAN_ROWS_LAST_COLUMN - 1, weight=1 if beside else 0)
        rows.columnconfigure(RTE_SCAN_ROWS_LAST_COLUMN, weight=0 if beside else 1)
        frame.grid_configure(**(self.rte_states_beside if beside else self.rte_states_under))
        combo.grid_configure(sticky='w' if beside else 'n')
    def _rte_states_beside_px(self) -> int:
        return 10 ** 6 if self.__dict__.get('rte_states_place') == 'beside' and self._rte_states_under_px() else 0
    def _rte_arrange_states(self, _event=None):
        state = self.__dict__
        frame, scan = state.get('rte_states_frame'), state.get('rte_states_scan_box')
        try:
            if frame is None or scan is None or frame.winfo_manager() != 'grid':
                return
            room, need = scan.winfo_width(), self._rte_states_wide_px()
            place = 'beside' if room > 1 and need and room >= need else 'under'
            if state.get('rte_states_place') == place:
                return
            guard, window_width = state.setdefault('rte_states_guard', {}), scan.winfo_toplevel().winfo_width()
            if guard.get('window') != window_width:
                guard.update(window=window_width, flips=0)
            guard['flips'] += 1
            if guard['flips'] > PAIR_FLIP_LIMIT:
                if state.get('rte_states_place') == 'under':
                    return
                place = 'under'
            self.rte_states_place = place
            arrange = state.get('rte_arrange_beside_rows')
            if place == 'beside' and arrange is not None:
                arrange()       # the pulse row and the note in their own rows before they are moved
            self._rte_states_place_rows(place == 'beside')
            if arrange is not None:
                self.root.after_idle(arrange)
        except (tk.TclError, ValueError, AttributeError, TypeError):
            return
    def _rte_hide_state_parts(self):
        mode = self.__dict__.get('ppms_simple_mode')
        if 'rte_states_frame' not in self.__dict__ or mode is None or mode.get() != SWITCH_SCAN_MODE:
            return
        for widget in (*(self.__dict__.get('rte_switch_pulse_list_widgets') or ()), *(widget for widget, _options in self.__dict__.get('rte_outer_list_widgets') or ()), *(self.__dict__.get('rte_pulse_widgets') or ())[1:3]):
            widget.grid_remove()
    def _rte_switch_states_typed(self):
        own = self._rte_asw_states()
        if own is not None:
            return own
        return rte_switch_states([[variable.get() for variable in row] for row in self.__dict__.get('rte_state_vars') or ()], self.rte_states_count.get())
    def _rte_states_read_field(self):
        variable = self.__dict__.get('rte_states_read_field_g')
        text = str(variable.get()).strip() if variable is not None else f'{SWITCH_STATE_READ_FIELD_G:g}'
        try:
            value = float(text)
        except ValueError:
            raise ValueError(f'Zero G: "{text}" is not a number') from None
        if not math.isfinite(value):
            raise ValueError(f'Zero G: "{text}" is not a number')
        return value
    def _rte_states_pulse_settings(self, settings):
        states = [dict(state) for state in self._rte_switch_states_typed()]
        supply, compliance_v, checked = self._rte_supply(), float(settings['compliance_v']), None
        read_field_g = self._rte_states_read_field()
        try:
            self._field_setting_inputs(read_field_g, self.rte_field_tolerance.get(), supply)
        except ValueError as error:
            raise ValueError(f'Zero G: {error}') from None
        for state in states:
            try:
                checked = Keithley6221Controller._validate(state['pulse_ma'] * 1e-3, state['width_s'], compliance_v, self.rte_pulse_count.get())
                self._field_setting_inputs(state['field_g'], self.rte_field_tolerance.get(), supply)
            except ValueError as error:
                raise ValueError(f"State {state['state']}: {error}") from None
            state['width_s'] = checked[1]
        return dict(width_s=sum(state['width_s'] for state in states) / len(states), compliance_v=checked[2], count=checked[3], states=tuple(states), read_field_g=read_field_g)
    def _rte_states_least_extra_s(self, pulse, plan, passes):
        states = pulse['states']
        repeats = len(plan) // len(states) * len(passes)
        angles = [state['angle_deg'] for state in states if state['angle_deg'] is not None] * repeats
        fields = 2 * sum(state['field_g'] != pulse['read_field_g'] for state in states) * repeats
        return sum(abs(b - a) for a, b in zip(angles, angles[1:])) / NEWMARK_SPEED_DEG_S + fields * STFMR_FIELD_SETTLE_REQUIRED_SAMPLES * RTE_FIELD_SETTLE_POLL_S
    @staticmethod
    def _rte_state_text(state):
        return (f"{state['state']}: " + ('' if state['angle_deg'] is None else f"stage {state['angle_deg']:g}°, ")
                + f"{state['field_g']:+g} G, {state['pulse_ma']:+g} mA, {state['width_s'] * 1e6:g} µs")
    def _rte_states_log_text(self, pulse, plan, settings):
        states = pulse['states']
        return (f'; {len(states)} states x {len(plan) // len(states)} cycle(s), each write {pulse["count"]} pulse(s): '
                + '; '.join(self._rte_state_text(state) for state in states)
                + f'; each state read at {pulse["read_field_g"]:g} G (± {self.rte_scan_field_tolerance_g:g} G) with {settings["current_rms_ma"]:g} mA RMS')
    def _rte_states_run_settings(self, run_settings, pulse):
        states = [dict(state=state['state'], stage_angle_deg=state['angle_deg'], field_g=state['field_g'], pulse_current_ma=state['pulse_ma'], pulse_width_s=state['width_s']) for state in pulse['states']]
        run_settings['plan'] = dict(run_settings['plan'], typed='the states (pulse.states), in their order', unit='state')
        run_settings['outer'] = dict(unit='G (LS475 target)', tolerance_g=self.__dict__.get('rte_scan_field_tolerance_g'), steps=1, values=[pulse['read_field_g']],
                                     order='the field every state is read at: each state leaves it for its own field and comes back to it')
        run_settings['pulse'] = dict(run_settings['pulse'], width_s='per state (pulse.states)', states=states, read_field_g=pulse['read_field_g'],
                                     order="read current off, stage to the state's angle at the read field, field to the state's, pulse, field back to the read field, read current on again, settle, read")
    def _rte_states_question(self, plan, passes, limit, pulse, settings, settle_text, least_text, ramp_text=''):
        states, name, terms, read = pulse['states'], self._rte_supply_label(), self._rte_magnet_terms(limit), pulse['read_field_g']
        tolerance = self.__dict__.get('rte_scan_field_tolerance_g', MAGNET_FIELD_SET_DEFAULT_TOLERANCE_G)
        cycles, turns = len(plan) // len(states), states[0]['angle_deg'] is not None
        largest = max(states, key=lambda state: abs(state['pulse_ma']))
        start = "the KEPCO's output is switched on at 0 A first if it is off" if name == 'KEPCO' else f'each change is a ramp at the rate, and the {name} must be at its setpoint at Start'
        passes_text = f' Each of the {len(passes)} harmonic passes runs the whole scan, its pulses again.' if len(passes) > 1 else ''
        stage = (f'The Newmark stage turns the SAMPLE HOLDER with its wires attached, at {NEWMARK_SPEED_DEG_S:g}°/s, to each state\'s angle '
                 f'counted from the stage zero (absolute moves, all within ±{NEWMARK_CABLE_LIMIT_DEG:g}° of it), always at '
                 f'{read:g} G (Zero G) with the read current off. Can the wires follow? It stays where the scan left it.'
                 if turns else 'The stage is not moved: no state has an angle.')
        return (f'{self.ppms_simple_mode.get()} scan: {len(states)} states in their order, {cycles} cycle(s).\n\n'
                + '\n'.join(self._rte_state_text(state) for state in states) + '\n\n'
                'Each state: the read current off; ' + ("the stage to the state's angle; " if turns else '')
                + f'the field to the state\'s; one write of {pulse["count"]} pulse(s) at the state\'s current and width (compliance '
                f'{pulse["compliance_v"]:g} V; 0 mA sends no pulse); the field back to {read:g} G (Zero G); then the read current on '
                f'again, {settings["current_rms_ma"]:g} mA RMS at {settings["frequency_hz"]:g} Hz, {settle_text} of settling, and the lock-ins read.\n\n'
                f'Each field, {read:g} G too, is found within ±{tolerance:g} G on the LS475 as Set field finds it ({terms}; {start}), '
                f'never beyond ±{self._rte_supply().max_current_a():g} A, and is not corrected while it is held.\n\n'
                f'{len(states)} states x {cycles} cycle(s) x {len(passes)} harmonic pass(es) = {len(plan) * len(passes)} points.{passes_text} '
                f'Largest pulse {abs(largest["pulse_ma"]):g} mA ({largest["width_s"] * 1e6:g} µs). The scan takes at least {least_text}; '
                f'finding each field takes longer than is counted.{ramp_text}\n\n'
                'The pulse has not been checked on an oscilloscope by this program: check its height and width '
                'on yours before trusting a new setting.\n\n'
                f'When the scan ends (completed, stopped or failed) the 6221 and then the {name} are zeroed. {stage}\n\nStart the scan?')
    def _rte_state_field(self, supply, target_g, limit, progress, state, count, purpose):
        try:
            self._rte_wait(0)
            reached = self._rte_scan_reach_field(supply, target_g, limit, state['state'], count)
        except PPMSScanCancelled:
            raise
        except Exception as error:
            error.rte_state_part = 'field'
            raise
        self._rte_log('field_programmed', index=progress, state=state['state'], purpose=purpose, target_field_g=target_g,
                      tolerance_g=self.rte_scan_field_tolerance_g, current_a=float(reached['current_a']), field_g=float(reached['field_g']),
                      corrections=reached.get('step'), g_per_a=reached.get('g_per_a'), voltage_limit_v=limit,
                      **self._rte_magnet_log(supply, supply.lakeshore_controller.reading if supply.lakeshore else None))
        self._rte_log_check()
        return reached
    def _rte_state_write(self, supply, limit, pulse, loop, point, progress):
        states = pulse['states']
        state = states[point - 1]
        self._rte_wait(0)
        self._rte_zero_6221_after_scan()
        columns = dict(state=state['state'], write_target_field_g=state['field_g'], write_field_g='', write_current_a='')
        if state['angle_deg'] is not None:
            if self.rte_stage_stop_event.is_set():
                raise PPMSScanCancelled(f"{self.ppms_page_name} stopped: Stop stage was pressed; {self.rte_stage_where or 'stage not moved'}")
            try:
                moved = self._rte_scan_move_stage(state['angle_deg'])
            except PPMSScanCancelled:
                raise
            except Exception as error:
                error.rte_state_part = 'stage'
                raise
            self._rte_log('stage_move', index=progress, state=state['state'], target_deg=state['angle_deg'], angle_deg=moved['angle_deg'], px=moved['px'], steps_per_degree=moved['steps_per_degree'])
            self._rte_log_check()
            columns.update(stage_target_deg=state['angle_deg'], stage_angle_deg=moved['angle_deg'], stage_position_steps=moved['px'], stage_steps_per_degree=moved['steps_per_degree'])
        away = state['field_g'] != pulse['read_field_g']
        if away:
            reached = self._rte_state_field(supply, state['field_g'], limit, progress, state, len(states), 'write')
            columns.update(write_field_g=float(reached['field_g']), write_current_a=float(reached['current_a']))
        if state['angle_deg'] is not None and self.rte_stage_stop_event.is_set():
            raise PPMSScanCancelled(f"{self.ppms_page_name} stopped before the pulse of state {state['state']}: Stop stage was pressed; {self.rte_stage_where or 'stage not moved'}")
        sent = self._rte_switch_pulse(state['pulse_ma'], dict(pulse, width_s=state['width_s']))
        columns.update(sent)
        self._rte_log('pulse', index=progress, loop=loop, point=point, state=state['state'], write_field_g=columns['write_field_g'], **sent)
        self._rte_log_check()
        if away:
            self._rte_state_field(supply, pulse['read_field_g'], limit, progress, state, len(states), 'read')
        return columns
    def _rte_mode_changed(self, _event=None):
"""),
    # The sample angle in every results file (user, 2026-12-02: "the RT program should save the sample angle in the
    # results file correspondingly.").  The scans that turn the stage (the Angle scans, Field+Angle, a Switch scan
    # whose states have angles) had stage_target_deg, stage_angle_deg, stage_position_steps and
    # stage_steps_per_degree at each point.  The others (Field, Field+Current, Current, Switch-loop, Switch2, a Switch
    # scan without angles) had no angle at all: they now read the stage once, when the scan starts (it cannot be
    # turned by hand during a scan), and write stage_angle_deg, stage_position_steps and stage_steps_per_degree in
    # every row, after measured_field_g where the turning scans have them.  With the stage not connected, or a read
    # that fails, the three columns are there and blank (the scan does not need the stage), and the run log's
    # stage_read entry says which.  One read of the stage's status and position; nothing is moved.
    ("            steps = tuple(enumerate(outer, 1)) if outer else ((None, None),)\n",
     "            stage_fixed = {} if angle or field_angle or (pulse and pulse.get('states') and pulse['states'][0]['angle_deg'] is not None) else self._rte_scan_stage_columns(mode)\n"
     "            matrix_columns = self._rte_scan_matrix_columns(mode)\n"
     "            steps = tuple(enumerate(outer, 1)) if outer else ((None, None),)\n"),
    ("                stage_columns = {} if not (angle or field_angle) else dict(\n",
     "                stage_columns = stage_fixed if not (angle or field_angle) else dict(\n"),
    ("        if 'stage_angle_deg' in row:\n", "        if row.get('stage_angle_deg') not in (None, ''):\n"),
    ("    def _rte_scan_move_stage(self, target):\n",
     "    def _rte_scan_stage_columns(self, mode):\n"
     "        columns = dict(stage_angle_deg='', stage_position_steps='', stage_steps_per_degree='')\n"
     "        stage = self.rte_controllers.get('newmark')\n"
     "        if stage is None or not stage.connected:\n"
     "            self._rte_log('stage_read', connected=False)\n"
     "            self._rte_log_check()\n"
     "            return columns\n"
     "        try:\n"
     "            state = stage.read_state()\n"
     "            found = dict(stage_angle_deg=float(state['angle_deg']), stage_position_steps=int(state['px']), stage_steps_per_degree=state['steps_per_degree'])\n"
     "            moving = bool(state['moving'])\n"
     "        except Exception as error:\n"
     "            self._rte_log('stage_read', connected=True, error=str(error))\n"
     "            self._rte_log_check()\n"
     "            self.thread_log(f'{self.ppms_page_name} {mode} scan: the stage angle could not be read ({error}); it is left blank in the results file')\n"
     "            return columns\n"
     "        self._rte_log('stage_read', connected=True, angle_deg=found['stage_angle_deg'], px=found['stage_position_steps'], steps_per_degree=found['stage_steps_per_degree'], moving=moving)\n"
     "        self._rte_log_check()\n"
     "        return found\n"
     "    def _rte_scan_move_stage(self, target):\n"),
    # SSE's stage row (user, 2026-12-02, with a figure of the stage row: "delete the set stage 0 button and the (10000
    # steps/degree). add a H || I button and H perpendicular I button here in SSE. after I push it, the default save
    # file name should contain the H || I or H p I information. use the corresponding pattern for perpendicular pls."):
    # in SSE the place of "Set stage 0°" holds two buttons, "H ∥ I" and "H ⊥ I"; pressing one picks it (and drops the
    # other), pressing it again drops it.  The picked one is added to the run name SSE, so a blank file name gives
    # SSE_H∥I_<date>_<time> or SSE_H⊥I_<date>_<time> ("|" cannot be in a Windows file name; ∥ and ⊥ can).  The stage
    # line shows the angle without "(N steps/°)" in SSE.  Nothing is sent to the stage by either button.
    # Since the same day in every tab (user: "delete the set stage 0 button and the (10000 steps/degree) in all module in
    # RT program."): Set stage 0° is never shown and no stage line has "(N steps/°)"; the slot holds SSE's two buttons
    # in SSE and nothing in the other tabs.  The stage's zero is still the one the controller keeps.
    (
        "        zero = ttk.Button(stage_box, text='Set stage 0°', width=11, style='Inline.TButton', command=self._rte_stage_set_zero)\n"
        "        if laid_out:\n"
        "            zero = red_button_in_place_of(zero, 'Set stage 0°', self._rte_stage_set_zero, row=1, column=0, columnspan=2, sticky='ew')\n"
        "            self.rte_red_buttons = [zero, *self.__dict__.get('rte_off_buttons', ())]\n"
        "        else:\n"
        "            zero.grid(row=1, column=0, columnspan=2, sticky='ew')\n"
        "        self.rte_stage_zero_button = zero\n",
        "        slot = ttk.Frame(stage_box)\n"
        "        slot.grid(row=1, column=0, columnspan=2, sticky='ew')\n"
        "        slot.columnconfigure(0, weight=1)\n"
        "        zero_box = ttk.Frame(slot)\n"
        "        zero_box.grid(row=0, column=0, sticky='ew')\n"
        "        zero_box.columnconfigure(0, weight=1)\n"
        "        zero = ttk.Button(zero_box, text='Set stage 0°', width=11, style='Inline.TButton', command=self._rte_stage_set_zero)\n"
        "        if laid_out:\n"
        "            zero = red_button_in_place_of(zero, 'Set stage 0°', self._rte_stage_set_zero, row=0, column=0, sticky='ew')\n"
        "            self.rte_red_buttons = [zero, *self.__dict__.get('rte_off_buttons', ())]\n"
        "        else:\n"
        "            zero.grid(row=0, column=0, sticky='ew')\n"
        "        self.rte_stage_zero_button, self.rte_stage_slot = zero, slot\n"
        "        self.rte_stage_zero_cell = zero_box\n"
        "        self.rte_sse_geometry = tk.StringVar(value='')\n"
        "        geometry = ttk.Frame(slot)\n"
        "        geometry.grid(row=0, column=0, sticky='ew')\n"
        "        self.rte_geometry_buttons = {}\n"
        "        for column, (text, tag) in enumerate(RTE_GEOMETRY_BUTTONS):\n"
        "            button = ttk.Button(geometry, text=text, width=6, style='Inline.TButton', command=lambda tag=tag: self._rte_pick_geometry(tag))\n"
        "            button.grid(row=0, column=column, padx=(0 if column == 0 else 2, 0), sticky='ew')\n"
        "            self.rte_geometry_buttons[tag] = button\n"
        "        geometry.grid_remove()\n"
        "        self.rte_geometry_frame = geometry\n",
    ),
    ("        live = ttk.Label(stage_box, textvariable=self.rte_stage_live, width=32)\n",
     "        self.rte_stage_live = RteStageLine(self.rte_stage_live)\n"
     "        live = ttk.Label(stage_box, textvariable=self.rte_stage_live.variable, width=32)\n"),
    ('    def _rte_run_name(self) -> str:\n',
     "    def _rte_pick_geometry(self, tag):\n"
     "        geometry = self.rte_sse_geometry\n"
     "        geometry.set('' if geometry.get() == tag else tag)\n"
     "        self._rte_show_geometry()\n"
     "    def _rte_show_geometry(self):\n"
     "        picked = self.rte_sse_geometry.get()\n"
     "        for tag, button in (self.__dict__.get('rte_geometry_buttons') or {}).items():\n"
     "            try:\n"
     "                button.configure(text=next(text for text, own in RTE_GEOMETRY_BUTTONS if own == tag) + (' ✓' if tag == picked else ''))\n"
     "            except (tk.TclError, AttributeError):\n"
     "                pass\n"
     "    def _rte_show_tab_stage_parts(self):\n"
     "        state = self.__dict__\n"
     "        sse = state.get('rte_measurement') in RTE_GEOMETRY_TABS\n"
     "        zero, geometry = state.get('rte_stage_zero_cell'), state.get('rte_geometry_frame')\n"
     "        if zero is not None and geometry is not None:\n"
     "            (geometry.grid if sse else geometry.grid_remove)()\n"
     "            zero.grid_remove()\n"
     "            state['rte_stage_slot'].configure(width=1, height=1)       # empty, it kept the height of what it had held\n"
     "            self._rte_show_geometry()\n"
     "        live = state.get('rte_stage_live')\n"
     "        if isinstance(live, RteStageLine):\n"
     "            live.set(live.get())\n"
     "    def _rte_run_name(self) -> str:\n"),
    # Lock-in ranges (user, 2026-12-02: "Automatically decrease the lock-in amplifier's sensitivity range by one step
    # when the measured signal falls below 10% of the current full-scale range. Implement appropriate hysteresis and a
    # minimum delay between range adjustments to prevent the lock-in amplifier from getting stuck in a continuous loop
    # of switching back and forth between sensitivity ranges. In the RT program.").  Transport_RT only: main and the
    # other programs keep the 1 % of 2026-11-16.
    #  * Down at 10 % of full scale (was 1 %), one step, after 3 low readings in a row with the reference locked, as
    #    before.  Up only on overload, at once, as before (the Zurich: 85 % of its input range, as before).
    #  * Hysteresis: one SR830 step is x2 or x2.5, so a signal just under 10 % lands at 20-25 % of the finer range, far
    #    from overload; and a range that overloaded is a floor the scan never steps down below again (as before).
    #  * Minimum delay: no step down within LOCKIN_RANGE_MIN_DELAY_S (3 s, the user's number, same day) of the last range change (up or down), on top of
    #    the 3 readings' cooldown and the 5-time-constant wait after a change.  An overload is answered at once.
    ('LOCKIN_DOWNRANGE_FRACTION = 0.01\n', 'LOCKIN_DOWNRANGE_FRACTION = 0.10\nLOCKIN_RANGE_MIN_DELAY_S = 3.0\n'),
    # The first point's settling tolerance floor stays what it was (0.05 % of full scale): it was written as 2.5 x the
    # 1 % step-down threshold, and following the 10 % would make it ten times looser (review, 2026-12-02).
    ('PPMS_FIRST_POINT_FLOOR_FRACTION = PPMS_FIRST_POINT_TOLERANCE_FRACTION * 2.5 * LOCKIN_DOWNRANGE_FRACTION\n',
     'PPMS_FIRST_POINT_FLOOR_FRACTION = PPMS_FIRST_POINT_TOLERANCE_FRACTION * 2.5 * 0.01\n'),
    ('                elif enabled and old > max(0, floor) and (not status & 8) and (magnitude < PPMS_SR830_DOWNRANGE_FRACTION * scales[old]):\n',
     "                elif enabled and old > max(0, floor) and (not status & 8) and (magnitude < PPMS_SR830_DOWNRANGE_FRACTION * scales[old]) and time.monotonic() - getattr(state, 'range_changed_at', -math.inf) >= LOCKIN_RANGE_MIN_DELAY_S:\n"),
    ('                        action = f"SENS {old}->{requested} (low signal)"\n',
     '                        action = f"SENS {old}->{requested} (low signal)"\n                        state.range_changed_at = time.monotonic()\n'),
    ('                action = f"SENS {old}->{requested} (overload)"\n',
     '                action = f"SENS {old}->{requested} (overload)"\n                state.range_changed_at = time.monotonic()\n'),
    ('        if utilization < LOCKIN_DOWNRANGE_FRACTION and not kept_here:\n',
     "        if utilization < LOCKIN_DOWNRANGE_FRACTION and not kept_here and time.monotonic() - self.__dict__.get('mfli_range_changed_at', -math.inf) >= LOCKIN_RANGE_MIN_DELAY_S:\n"),
    ('        self.mfli_range_cooldown = 3\n        self.mfli_initial_autorange_pending = False\n',
     '        self.mfli_range_cooldown = 3\n        self.mfli_range_changed_at = time.monotonic()\n        self.mfli_initial_autorange_pending = False\n'),
# The range is right at a scan's first point (user, 2026-12-03, with a figure of a noisy 2nd-harmonic angle scan:
    # "the SR830 autorange should be applied or checked at each point pls. In the RT program.", then "maybe not every
    # point. but in the initial scan point, it should be right.").  During the first point of a pass or outer step
    # (_acquire_ppms_first_point) every reading is a check: under 10 % of full scale (reference locked, not at the
    # overload floor) -> one step down at once, wait 5 time constants and at least the 3 s minimum delay, read again,
    # until the reading is in range; then the point is acquired.  An overload steps up at once and that range is the
    # floor, so the first point cannot go down and up twice; its ranging has the old time limit
    # (PPMS_SR830_RANGE_LIMIT_S, or 36 waits).  The later points keep the rule as it was: a point's first reading
    # counts, three low ones in a row, three skipped after a change.
    ('    def _acquire_ppms_first_point(self, frequency, lockins, acquisition_s):\n',
     '    def _acquire_ppms_first_point(self, frequency, lockins, acquisition_s):\n'
     '        self.ppms_range_first_point = True\n'
     '        try:\n'
     '            return self._acquire_ppms_first_point_windows(frequency, lockins, acquisition_s)\n'
     '        finally:\n'
     '            self.ppms_range_first_point = False\n'
     '    def _acquire_ppms_first_point_windows(self, frequency, lockins, acquisition_s):\n'),
    ('                if state.range_cooldown > 0:\n                    state.range_cooldown -= 1\n',
     "                if state.range_cooldown > 0 and not self.__dict__.get('ppms_range_first_point'):\n                    state.range_cooldown -= 1\n"),
    ('                    if state.low_range_count >= PPMS_SR830_DOWNRANGE_READINGS:\n',
     "                    if state.low_range_count >= (1 if self.__dict__.get('ppms_range_first_point') else PPMS_SR830_DOWNRANGE_READINGS):\n"),
    ('                start = time.monotonic()\n                count, sums, overloaded_samples = 0, {}, 0\n',
     "                start = time.monotonic()\n                count, sums, overloaded_samples = 0, {}, 0\n                first_reading = bool(self.__dict__.get('ppms_range_first_point'))\n"),
    ('            if action:\n                return self._ppms_sr830_settle_s(key, 5.0)\n            return 0.\n',
     "            if action:\n                return max(self._ppms_sr830_settle_s(key, 5.0), LOCKIN_RANGE_MIN_DELAY_S if 'low signal' in action else 0.)\n            return 0.\n"),
    # Angle+Field, sweeps that alternate (user, 2026-12-03: "Improve the SHHV-Angle+field scan mode, First, move to
    # either 0° or −360°, depending on which angle is closer to the current position. For example, if the initial
    # position is 0°, sweep from 0° to −360° at the first magnetic field, then from −360° to 0° at the second magnetic
    # field, and from 0° to −360° at the third magnetic field. Continue alternating the sweep direction for subsequent
    # magnetic fields."): the stage is read once when the scan (each harmonic pass) starts; the first field's sweep
    # starts at whichever of the first and the last angle of the Start / End / Step sweep is nearer, and each next
    # field's sweep runs the other way, so the stage is never turned back between fields.  A sweep that ends where it
    # starts (Round trip) is never reversed.  With Loops above 1 the whole of a field's angles is reversed.  The
    # "point" and "loop" of a row count in the order measured.  A stage that cannot be read: first sweep from Start.
    # Angle+Current alternates the same way per current since 2026-12-07 (user: "also angle + current use this mode in PPMS and RT").
    ("            points = [(step_index, step_value, loop, point, target) for step_index, step_value in steps for loop, point, target in plan]\n",
     "            points = self._rte_alternating_angle_points(mode, steps, plan) if mode in RTE_ALTERNATING_MODES and outer else [(step_index, step_value, loop, point, target) for step_index, step_value in steps for loop, point, target in plan]\n"),
    ('    def _rte_scan_move_stage(self, target):\n',
     "    def _rte_alternating_angle_points(self, mode, steps, plan):\n"
     "        first, last = plan[0][2], plan[-1][2]\n"
     "        back = False\n"
     "        if first != last:\n"
     "            here = self._rte_scan_stage_columns(mode)['stage_angle_deg']\n"
     "            back = here != '' and math.isfinite(here) and abs(here - last) < abs(here - first)\n"
     "            self._rte_log('angle_sweep_order', stage_angle_deg=here, first_sweep_from_deg=last if back else first, first_sweep_to_deg=first if back else last, alternating=True)\n"
     "            self._rte_log_check()\n"
     "        turned = [(loop, point, target) for (loop, point, _old), (_loop, _point, target) in zip(plan, reversed(plan))]\n"
     "        points = []\n"
     "        for step_index, step_value in steps:\n"
     "            points += [(step_index, step_value, loop, point, target) for loop, point, target in (turned if back else plan)]\n"
     "            back = back != (first != last)\n"
     "        return points\n"
     "    def _rte_scan_move_stage(self, target):\n"),
    ("            turning = sum(abs(b - a) for a, b in zip(angles, angles[1:]))\n            steps_s = len(outer)",
     "            turning = sum(abs(b - a) for a, b in zip(angles, angles[1:]))\n"
     "            if mode in RTE_ALTERNATING_MODES:\n"
     "                turning = sum(abs(b[2] - a[2]) for a, b in zip(plan, plan[1:])) * len(outer) * len(passes)\n"
     "            steps_s = len(outer)"),
    ("{len(plan)} angles. The stage goes back '\n                f'to {first:g}° as the first move of each {unit}\\'s sweep, after the {unit} has changed.\\n\\n'\n",
     "{len(plan)} angles. ' + (f'The first {unit}\\'s sweep starts at whichever of {first:g}° and {plan[-1][2]:g}° is nearer to where the stage is, and each next {unit}\\'s sweep runs the other way, so the stage is not turned back between {unit}s.\\n\\n' if mode in RTE_ALTERNATING_MODES and plan[-1][2] != first else f'The stage goes back '\n                f'to {first:g}° as the first move of each {unit}\\'s sweep, after the {unit} has changed.\\n\\n') + (\n"),
    ("{moves} stage moves ({steps - 1} of them back to '\n                f'{first:g}°), {turning:g}° of turning in all.\\n\\n'\n",
     "{moves} stage moves' + ('' if mode in RTE_ALTERNATING_MODES and plan[-1][2] != first else f' ({steps - 1} of them back to {first:g}°)') + (\n                f', {turning:g}° of turning in all.\\n\\n'\n"),
    ("                f'within ±{NEWMARK_CABLE_LIMIT_DEG:g}° of it). Can the wires follow?\\n\\nStart the scan?')\n    def _rte_run_settings(",
     "                f'within ±{NEWMARK_CABLE_LIMIT_DEG:g}° of it). Can the wires follow?\\n\\nStart the scan?')))\n    def _rte_run_settings("),
    # Angle+W-Field (user, 2026-12-04: "200, 300, 400, 500, 600, 700, 800, 900, 1000, 1200, 1400, 1600, 1800, 2000,
    # 2400, 2800, 3200, 4000, 4500, 5000, 5500, 6000. add this the a new Angle+W-Field scan mode in SHHV pls"): a scan
    # of the SHHV tab that is Angle+Field in everything (typed fields outside, each reached as Set field reaches it,
    # the alternating angle sweeps, the same columns) with its own field list, which starts as the user's 22 fields.
    # Single-Angle (user, 2026-12-04: "add a single angle scan in SHHV, the field is only 200 Oe default."): the same
    # scan again with its own list box, which starts as the one field 200 G.  Rows say scan_mode "Single-Angle".
    # Rows say scan_mode "Angle+W-Field".
    # Since 2026-12-06 (user: "6500, 5450, 4550, 3750, 3050, 2450, 1850, 1350, 900, 500 use this for default Angle+WField scan in the SHHV."): the list started as
    # these 10 fields.  Deleted 2026-12-07 (user: "7000 → 5900 → ... → 1200 Oe use this for RT-SHHV scan field default
    # sequence. delete the Wfield scan mode. only use this for Angle+Field scan pls."): Angle+W-Field is gone from every
    # tab; old SHHV files keep scan_mode "Angle+W-Field".
    ("RTE_ANGLE_MODES = ('Angle', 'Angle+Field', 'Angle+Current')\n",
     "RTE_ANGLE_FIELD_MODES = ('Angle+Field', 'Single-Angle')\nRTE_ANGLE_MODES = ('Angle', *RTE_ANGLE_FIELD_MODES, 'Angle+Current')\n"
     # Angle+Current sweeps alternate direction per current too (user, 2026-12-07: "also angle + current use this mode in PPMS and RT").
     "RTE_ALTERNATING_MODES = (*RTE_ANGLE_FIELD_MODES, 'Angle+Current')\n"),
    ("RTE_SCAN_MODES = ('Field', 'Current', 'Angle+Field', 'Angle+Current',", "RTE_SCAN_MODES = ('Field', 'Current', 'Angle+Field', 'Single-Angle', 'Angle+Current',"),
    ("RTE_FIELD_OUTER_MODES = ('Angle+Field', *SWITCH_MODES)\nRTE_FIELD_LIST_MODES = ('Angle+Field', *SWITCH_MODES)\n",
     "RTE_FIELD_OUTER_MODES = ('Angle+Field', 'Single-Angle', *SWITCH_MODES)\nRTE_FIELD_LIST_MODES = ('Angle+Field', 'Single-Angle', *SWITCH_MODES)\n"),
    ("    'Angle+Current': dict(label='Outer 6221 mA RMS:'",
     "    'Single-Angle': dict(label='Outer field G:', defaults=('200',), index_column='outer_field_index', listed=True),\n"
     "    'Angle+Current': dict(label='Outer 6221 mA RMS:'"),
    ("    'Angle+Field': 'Angle+Field: Stage °; outer: field G',\n",
     "    'Angle+Field': 'Angle+Field: Stage °; outer: field G',\n    'Single-Angle': 'Single-Angle: Stage °; field G',\n"),
    ("                                if mode == 'Angle+Field' else\n", "                                if mode in RTE_ANGLE_FIELD_MODES else\n"),
    ("\n        if mode == 'Angle+Field':\n            tolerance", "\n        if mode in RTE_ANGLE_FIELD_MODES:\n            tolerance"),
    ("                    if mode == 'Angle+Field' and new_step:\n", "                    if mode in RTE_ANGLE_FIELD_MODES and new_step:\n"),
    # The Keithley 3706A with one Model 3730 6x16 matrix card (in slot 5, found at Connect) (user, 2026-12-06: "I'm planning to switch with
    # it, the current and voltage pins of a cross from Transport_RT"; "Four pad boxes"; "use GPIB pls"; wiring "agreed":
    # row 1 = I+ (6221 HI), row 2 = I- (6221 LO), row 3 = V+ (SR830 A), row 4 = V- (SR830 B), column N = pad N, HI
    # terminals only).  A row of the instruments column (address, Connect, Disconnect) and a row of four pad boxes with
    # Apply pads and Open all; after Connect and after each change the boxes show the pads the 3706A reports.  The two
    # rows follow the Avtech row's rule: shown in the two-column window (the lab's), in the stacked 1101 px window only
    # while connected (two rows there took the plots below 55 px on the CI window check, 2026-12-06).  A change of pads is one channel.exclusiveclose (break before make, read back), and it
    # is refused while a scan or another operation runs and while the 6221 or the 2400 says its output is on: the
    # relays must not switch a current, and a current path opened under a source puts its compliance voltage on the
    # device at the next close.  With the 6221 not connected to the program it asks first.  The analog backplane
    # relays are never closed.  Every scan reads the closed crosspoints once at its start and writes the four pads in
    # every row (pad_i_plus, pad_i_minus, pad_v_plus, pad_v_minus: blank without the matrix); nothing is switched by
    # a scan.  With the matrix connected a scan does not run unless I+ and I- are each on one pad, on different pads,
    # and nothing else is closed (independent review, 2026-12-06: it would measure nothing, or with the pads on the
    # backplane); the voltage lines may be open.  Apply is refused while backplane relays are tied to the card's
    # channels (channel.setbackplane from an earlier setup: exclusiveclose would close them).  Commands from the Series 3700A Reference Manual 3700AS-901-01 Rev. B (channel.exclusiveclose,
    # channel.getclose, channel.connectrule, errorqueue.next, slot[X].idn); the relays latch, so the pads stay as they
    # were left when the program or the mainframe is off.
    ("        two_columns = getattr(self.__dict__.get('rte_measurement_frame'), '_pair_side_by_side', False) is True\n"
     "        shown = two_columns or (mode is not None and mode.get() == SWITCH2_SCAN_MODE) or controller.connected or (state is not None and state.get() == 'Check output')\n",
     "        two_columns = getattr(self.__dict__.get('rte_measurement_frame'), '_pair_side_by_side', False) is True\n"
     "        self._rte_show_matrix_rows(two_columns)\n"
     "        shown = two_columns or (mode is not None and mode.get() == SWITCH2_SCAN_MODE) or controller.connected or (state is not None and state.get() == 'Check output')\n"),
    ("            'avtech': AvtechPulserController(self.thread_log),\n",
     "            'avtech': AvtechPulserController(self.thread_log),\n            'matrix': Keithley3706Matrix(self.thread_log),\n"),
    ("        self.rte_controllers['avtech'].owner_scope = self.ppms_page_name\n",
     "        self.rte_controllers['avtech'].owner_scope = self.ppms_page_name\n        self.rte_controllers['matrix'].owner_scope = self.ppms_page_name\n"),
    ("        self.rte_avtech_row, self.rte_measurement_frame = group, measurement\n",
     "        self.rte_avtech_row, self.rte_measurement_frame = group, measurement\n        self._rte_build_matrix_rows(instruments)\n"),
    ("        self.rte_edit_widgets = []\n", "        self.rte_edit_widgets = list(self.__dict__.get('rte_matrix_widgets', []))\n"),
    ("                    measured_field_g=measured, **stage_columns, stable_s=stable,\n",
     "                    measured_field_g=measured, **stage_columns, **matrix_columns, stable_s=stable,\n"),
    ("    def _rte_disconnect(self, key):\n", r"""    def _rte_build_matrix_rows(self, instruments):
        self.rte_resources['matrix'] = tk.StringVar(value=K3706_DEFAULT_RESOURCE)
        self.rte_connections['matrix'] = tk.StringVar(value='Not connected')
        group = ttk.Frame(instruments)
        group.grid(row=5, column=0, columnspan=3, sticky='w', padx=0)
        ttk.Label(group, text='3706A matrix', width=13).grid(row=0, column=0, sticky='w')
        entry = ttk.Entry(group, textvariable=self.rte_resources['matrix'], width=18)
        entry.grid(row=0, column=1)
        connect = ttk.Button(group, text='Connect', width=8, command=self._rte_matrix_connect)
        connect.grid(row=0, column=2)
        disconnect = ttk.Button(group, text='Disconnect', width=10, command=self._rte_matrix_disconnect)
        disconnect.grid(row=0, column=3)
        self._create_connection_indicator(group, 'rte_matrix').grid(row=0, column=4, padx=3)
        ttk.Label(group, textvariable=self.rte_connections['matrix'], width=13).grid(row=0, column=5, sticky='w')
        self.rte_connection_widgets['matrix'] = (entry, connect, disconnect)
        pads = ttk.Frame(group)
        pads.grid(row=0, column=6, sticky='w', padx=(6, 0))
        ttk.Label(pads, text='Pads').grid(row=0, column=0, sticky='w', padx=(0, 4))
        self.rte_matrix_pad_vars, self.rte_matrix_widgets = [], []
        for index, (name, _row) in enumerate(K3706_LINES):
            variable = tk.StringVar(value=K3706_DEFAULT_PADS[index])
            ttk.Label(pads, text=name).grid(row=0, column=1 + 2 * index, padx=(6 if index else 0, 2))
            box = ttk.Entry(pads, textvariable=variable, width=3)
            box.grid(row=0, column=2 + 2 * index)
            self.rte_matrix_pad_vars.append(variable)
            self.rte_matrix_widgets.append((box, 'normal'))
        apply_pads = ttk.Button(pads, text='Apply pads', width=10, command=self._rte_matrix_apply)
        apply_pads.grid(row=0, column=9, padx=(8, 0))
        open_all = ttk.Button(pads, text='Open all', width=8, command=lambda: self._rte_matrix_apply(open_all=True))
        open_all.grid(row=0, column=10)
        self.rte_matrix_widgets += [(apply_pads, 'normal'), (open_all, 'normal')]
        self.rte_matrix_rows, self.rte_matrix_rows_shown, self.rte_matrix_pads = (group,), True, pads
        self._rte_show_matrix_rows(False)
    def _rte_show_matrix_rows(self, two_columns):
        rows = self.__dict__.get('rte_matrix_rows')
        matrix = (self.__dict__.get('rte_controllers') or {}).get('matrix')
        if rows is None or matrix is None:
            return
        shown = two_columns or matrix.connected or self.__dict__.get('rte_measurement') in RTE_MATRIX_TABS
        place = dict(row=0, column=6, columnspan=1, padx=(6, 0)) if two_columns else dict(row=1, column=1, columnspan=6, padx=0)
        if place != self.__dict__.get('rte_matrix_pads_place'):
            self.rte_matrix_pads_place = place
            self.rte_matrix_pads.grid(sticky="w", **place)
        if shown != self.__dict__.get('rte_matrix_rows_shown'):
            self.rte_matrix_rows_shown = shown
            for row in rows:
                row.grid() if shown else row.grid_remove()
    def _rte_matrix_show_pads(self, found):
        for (name, _row), variable in zip(K3706_LINES, self.rte_matrix_pad_vars):
            variable.set('+'.join(str(pad) for pad in found[name]))
    @staticmethod
    def _rte_matrix_text(found, extra=()):
        text = ', '.join(f"{name} {'+'.join(str(pad) for pad in found[name]) if found[name] else 'open'}" for name, _row in K3706_LINES)
        return f'Pads: {text}' + (f'; also closed: {", ".join(extra)}' if extra else '')
    def _rte_matrix_connect(self):
        matrix = self.rte_controllers['matrix']
        resource = self.rte_resources['matrix'].get().strip()
        def connect_matrix():
            matrix.connect(resource)
            return matrix.pads()
        def connected(result):
            closed = any(result[0].values()) or bool(result[1])
            self.rte_connections['matrix'].set('Connected' if closed else 'All pads open')
            if closed:      # with all pads open the boxes keep what is to be applied
                self._rte_matrix_show_pads(result[0])
            self.thread_log(f'{self.ppms_page_name} {matrix.label}: card {matrix.card}; {self._rte_matrix_text(*result)} (as the 3706A reports, nothing switched)')
        self._rte_submit(connect_matrix, connected)
    def _rte_matrix_disconnect(self):
        def disconnected(_result):
            self.rte_connections['matrix'].set('Not connected')
            for variable, pad in zip(self.rte_matrix_pad_vars, K3706_DEFAULT_PADS):
                variable.set(pad)
        self._rte_submit(self.rte_controllers['matrix'].disconnect, disconnected)
    def _rte_matrix_sources_off(self):
        for key in ('6221', '2400'):
            controller = self.ppms_instrument_controllers.get(key)
            if controller is None or not controller.connected:
                continue
            state = int(round(self._ppms_query_numbers(key, 'OUTP?', 1)[0]))
            if state != 0:
                raise RuntimeError(f'{controller.label}: its output is on (OUTP? {state}). The pads are not changed: turn the output off first, the relays must not switch a current.')
    def _rte_matrix_apply(self, open_all=False):
        if self.rte_closed or self.closing or self.ppms_environment_busy or self.ppms_field_scan_running:
            return
        matrix = self.rte_controllers['matrix']
        title = f'{self.ppms_page_name} {matrix.label}'
        if not matrix.connected:
            messagebox.showinfo(title, 'The 3706A is not connected: press Connect in its row first.', parent=self.root)
            return
        try:
            pads = Keithley3706Matrix.check({name: '' if open_all else variable.get() for (name, _row), variable in zip(K3706_LINES, self.rte_matrix_pad_vars)})
        except ValueError as error:
            messagebox.showerror(title, str(error), parent=self.root)
            return
        source = self.ppms_instrument_controllers.get('6221')
        if (source is None or not source.connected) and not messagebox.askyesno(
                title, 'The 6221 is not connected to this program, so its output cannot be read.\n\nThe relays must not switch a current. '
                'Is the output of every source on the sample off?', parent=self.root):
            return
        self._rte_asw_forget('the 3706A pads are changed')
        def switch():
            self._rte_matrix_sources_off()
            matrix.apply(pads)
            return matrix.pads()
        def switched(result):
            self.rte_connections['matrix'].set('Pads set')
            self._rte_matrix_show_pads(result[0])
            self.thread_log(f'{self.ppms_page_name} {matrix.label}: {self._rte_matrix_text(*result)} (as the 3706A reports)')
        def failed(_error):
            self.rte_connections['matrix'].set('Not confirmed')
        self._rte_submit(switch, switched, failed=failed)
    def _rte_scan_matrix_columns(self, mode):
        columns = dict.fromkeys(K3706_PAD_COLUMNS, '')
        matrix = (self.__dict__.get('rte_controllers') or {}).get('matrix')
        if matrix is None or not matrix.connected:
            self._rte_log('matrix_read', connected=False)
            self._rte_log_check()
            return columns
        try:
            found, extra = matrix.pads()
        except Exception as error:
            self._rte_log('matrix_read', connected=True, error=str(error))
            self._rte_log_check()
            self.thread_log(f'{self.ppms_page_name} {mode} scan: the 3706A pads could not be read ({error}); they are left blank in the results file')
            return columns
        for column, (name, _row) in zip(K3706_PAD_COLUMNS, K3706_LINES):
            columns[column] = found[name][0] if len(found[name]) == 1 else '+'.join(str(pad) for pad in found[name])
        self._rte_log('matrix_read', connected=True, also_closed=','.join(extra), **columns)
        self._rte_log_check()
        problem = ('the current line I+ or I- is not on exactly one pad' if len(found['I+']) != 1 or len(found['I-']) != 1 else
                   'I+ and I- are on the same pad' if found['I+'] == found['I-'] else
                   f"other channels are closed too ({', '.join(extra)})" if extra else None)
        if problem:
            raise RuntimeError(f'{self.ppms_page_name} {mode} scan not run: the 3706A is connected and {problem} ({self._rte_matrix_text(found, extra)}). Set the pads with Apply pads, or disconnect the 3706A if the sample is wired without it.')
        return columns
    def _rte_disconnect(self, key):
"""),
    # The LS643's program cap is 50 A in Transport_RT (user, 2026-12-06, about Angle+W-Field's 6500 G: "the current
    # limit is 40A. change it", then 50 A and Transport_RT only).  The 643's own LIMIT? current still applies below it.
    ('"643": {"label": "Lake Shore 643", "short": "LS643", "model": "MODEL643", "max_current_a": 40.0,',
     '"643": {"label": "Lake Shore 643", "short": "LS643", "model": "MODEL643", "max_current_a": 50.0,'),
    # No SR830-3 in Transport_RT (user, 2026-12-06: "delete SR830-3 in all module in RT program pls."): its instrument
    # row, harmonic box and Measure tick are gone from every tab, and it is never measured.  The Pads boxes, Apply pads
    # and Open all sit on the 3706A matrix row, right of its status (same request, with a figure of the Pads row).
    ('PPMS_SR830_KEYS = ("830_a", "830_b", "830_c")', 'PPMS_SR830_KEYS = ("830_a", "830_b")'),
    ("for key, measured in (('830_a', True), ('830_b', False), ('830_c', False), ('zurich', False)):",
     "for key, measured in (('830_a', True), ('830_b', False), ('zurich', False)):"),
    ('            "830_c": SafeVisaIdentityController(\n                self.thread_log, "SR830-3", "SR830"\n            ),\n', ''),
    # Angle+Field's Outer field G list: 1000 G down to 200 G from 2026-12-06 (user: "change the Angle+Field from 1000 to
    # 200G"); since 2026-12-07 the nine fields 7000 → 1200 (user: "7000 → 5900 → 5000 → 4100 → 3400 → 2800 → 2200 →
    # 1700 → 1200 Oe use this for RT-SHHV scan field default sequence ... only use this for Angle+Field scan pls."), in
    # SHHV and Auto-SHHV; since later that day the seven fields 6500 → 1000 (user: "6500 → 5200 → 4100 → 3100 → 2300 → 1600 → 1000 Oe for RT"); since 2026-12-08 the nine fields 7000 → 1000
    # (user: "7000, 5900, 4900, 4000, 3300, 2600, 2000, 1500, 1000 for RT-SHHV default field sequence").  PHE's own is 1000 alone.
    ("                         defaults=('200, 300, 400, 500, 600, 700, 800, 900, 1000',),\n", "                         defaults=('7000, 5900, 4900, 4000, 3300, 2600, 2000, 1500, 1000',),\n"),
    # Wide window: Field G / ± / Set field right of the LS475's line, on its row; the supply's line spans both columns
    # (user, 2026-12-06: "put the field G on the right of LS475 not connected row in all module in RT pls.").
    ("                        widget.grid(in_=instruments, row=index, column=1, columnspan=1, sticky='w', padx=(RTE_LIVE_BESIDE_PAD_PX, 0), pady=0)\n",
     "                        row, column, span = ((0, 1, 2), (1, 1, 1), (1, 2, 1))[index] if len(live) == 3 else (index, 1, 1)\n"
     "                        widget.grid(in_=instruments, row=row, column=column, columnspan=span, sticky='w', padx=(RTE_LIVE_BESIDE_PAD_PX if column == 1 else 6, 0), pady=0)\n"),
    # The LS643's temperature state, a line under the field lines (user, 2026-12-09: "add a temperature status show of LS643 & LS648
    # in RT & FMR program correspondingly", then "warning if it exceed 35 degree").  The 643 sends no temperature over
    # GPIB (its manual's command list, and Lake Shore's own driver, have no such query: the number is on the front panel
    # only), so the 35 °C warning cannot be made; what it does report is two bits of ERST?, which the program reads
    # already (every second while idle, and at every poll of a ramp): "temperature high" (cold plate above 40 °C: the
    # supply sets its output to 0 A and takes no setpoint until it is below 40 °C) and "temperature fault" (above
    # 45 °C: it turns itself off within 10 s).  The line shows which side of 40 °C the supply is on and turns red, with
    # a line in the log, when either bit is set.  Nothing new is sent to the supply.  The line is written again each
    # time the supply's live line is (a trace on it): that is everywhere a new reading of the supply is shown.
    # Where: a line of its own that takes no width and no row.  Right of Set field (tried first) the row was too wide:
    # the two-column layout no longer fitted 2000 px and the stacked one was cut at 1101 px.  So it is beside the 2400's
    # row in the stacked window (under Field G), and beside the Avtech row in the two-column one (that row is always
    # shown there, and its cells right of the Avtech were empty).
    ("        self.rte_set_field_button.grid(row=0, column=4, padx=(3, 0))\n",
     "        self.rte_set_field_button.grid(row=0, column=4, padx=(3, 0))\n"
     "        self.rte_magnet_temperature = tk.StringVar(value='')\n"
     "        if laid_out:\n"
     "            self.rte_drive_live.trace_add('write', lambda *_: self._rte_show_magnet_temperature())\n"),
    ("    def _rte_magnet_progress(self, reading):\n", r"""    def _rte_show_magnet_temperature(self):
        state = self.__dict__
        variable = state.get('rte_magnet_temperature')
        if variable is None:
            return
        controller = (state.get('rte_controllers') or {}).get('lakeshore')
        level = lakeshore_temperature_show(variable, [labels['temperature'] for _box, labels in state.get('rte_readings_boxes') or ()], controller, self._rte_lakeshore_chosen())
        if level != state.get('rte_magnet_temperature_level'):
            self.rte_magnet_temperature_level = level
            if level in ('high', 'fault'):
                self.thread_log(f'{self.ppms_page_name} ' + lakeshore_temperature_warning(controller.short_label, level))
    def _rte_magnet_progress(self, reading):
"""),
    # Auto-SHHV's workflow (see RTE_AUTO_TABS below): Start scan on that tab starts it; its three scans are ordinary
    # scans whose start question, folder and file name are answered by the workflow (one question and one folder at
    # its start); a scan's end starts the next; a line under the scan's status says where the workflow is.
    ("        self.rte_start_button = ttk.Button(scan_rows, text='Start scan', command=self.start_ppms_field_scan)\n",
     "        self.rte_start_button = ttk.Button(scan_rows, text='Start scan', command=self._rte_start_pressed)\n"),
    ("            run_settings['magnet_supply'] = self._rte_magnet_settings(supply, mode, ramp_rate, ramp_s)\n",
     "            run_settings['magnet_supply'] = self._rte_magnet_settings(supply, mode, ramp_rate, ramp_s)\n"
     "            run_settings.update(self._rte_auto_run_settings())\n"),
    ("                    self.ppms_field_scan_status_var.set(status)\n                    self._update_ppms_control_ui()\n            self.rte_scan_outputs = None\n",
     "                    self.ppms_field_scan_status_var.set(status)\n                    self._update_ppms_control_ui()\n"
     "                    self._rte_auto_scan_ended(outcome, results)\n            self.rte_scan_outputs = None\n"),
    # A workflow counts as busy between its scans too, and Stop stage also stops the Auto-Switch tabs' scans that do not turn the
    # stage (review, 2026-12-23).
    ("        busy = self.ppms_environment_busy or self.ppms_field_scan_running or self.rte_closed or self.__dict__.get('rte_stage_prompt_open', False)\n",
     "        busy = self.ppms_environment_busy or self.ppms_field_scan_running or self.rte_closed or self.__dict__.get('rte_stage_prompt_open', False) or bool(self.__dict__.get('rte_auto'))\n"),
    ("        self.rte_stage_stop_event.set()\n        try:\n            self._rte_stage_stop_queue()\n",
     "        self.rte_stage_stop_event.set()\n        if (self.__dict__.get('rte_auto') or {}).get('kind') == 'switch':\n            self.ppms_field_scan_stop_event.set()\n        try:\n            self._rte_stage_stop_queue()\n"),
    # Auto-SHHV's own control row (user, 2026-12-19, with a figure of the tab: "delete the right settings whole module,
    # only remain the individual stage angle status show and set. put the Auto-SHHV on the right. the Scan module only
    # remain a start scan button. where's the status of workflow show???"): on that tab the Scan and Settings boxes are
    # hidden and _rte_auto_build_controls' row is shown in their place.
    ("        controls = ttk.Frame(outer)\n        controls.grid(row=2, column=0, sticky='ew')\n",
     "        controls = ttk.Frame(outer)\n        controls.grid(row=2, column=0, sticky='ew')\n        self.rte_controls, self.rte_page_frame = controls, outer\n"),
    ("        self.rte_start_button.configure(state='normal' if not busy and self.ppms_control_safety_var.get() else 'disabled')\n",
     "        self.rte_start_button.configure(state='normal' if not busy and self.ppms_control_safety_var.get() else 'disabled')\n        self._rte_auto_buttons(busy)\n"),
    ("    def _rte_show_tab_stage_parts(self):\n        state = self.__dict__\n",
     "    def _rte_show_tab_stage_parts(self):\n        state = self.__dict__\n"
     "        self._rte_auto_show_controls()\n"),
    ("    def _rte_show_point(self, row, progress):\n        if self.rte_closed or self.closing:\n            return\n",
     "    def _rte_show_point(self, row, progress):\n        if self.rte_closed or self.closing:\n            return\n        self._rte_auto_point(progress, row)\n"),
    # The page's own plots are not drawn while a workflow's plots stand in their place (measured 2026-12-23: 3700 hidden items per point late in a run).
    ("    def _redraw_ppms_transport_plot(self):\n        canvases = self.__dict__.get('ppms_harmonic_canvases', {})\n        orders = self._ppms2_measured_orders()\n",
     "    def _redraw_ppms_transport_plot(self):\n        if self._rte_page_plots_hidden():\n            return\n        canvases = self.__dict__.get('ppms_harmonic_canvases', {})\n        orders = self._ppms2_measured_orders()\n"),
    ("        if not canvases or not self._rte_time_row_shown():\n            return\n",
     "        if not canvases or not self._rte_time_row_shown() or self._rte_page_plots_hidden():\n            return\n"),
    ("        self.rte_time_frame, self.rte_time_row_on = frame, False\n",
     "        self.rte_time_frame, self.rte_time_row_on = frame, False\n        self._rte_auto_build_plots()\n"),
    ("    def _refresh_ppms2_plot_layout(self):\n        super()._refresh_ppms2_plot_layout()\n        frame = self.__dict__.get('rte_time_frame')\n",
     "    def _refresh_ppms2_plot_layout(self):\n        super()._refresh_ppms2_plot_layout()\n        if any([self._rte_auto_layout(), self._rte_asw_layout()]):\n            return\n        frame = self.__dict__.get('rte_time_frame')\n"),
    ("    def _rte_apply_pulse(self):\n", r"""    def _rte_auto_build_plots(self):
        start = RTE_AUTO_SAMPLES[RTE_AUTO_SAMPLE]
        self.rte_auto_rahe, self.rte_auto_hk, self.rte_auto_result = tk.StringVar(value=start['R_AHE_ohm']), tk.StringVar(value=start['mu0Hk_oe']), tk.StringVar(value='')
        self.rte_auto_ms, self.rte_auto_py = tk.StringVar(value=start['Py_mu0Ms_T']), tk.StringVar(value=start['Py_nm'])
        self.rte_auto_alpha0 = tk.StringVar(value='')       # empty: from the pre-scan (see _rte_auto_alpha0)
        # The 6221's current of the 2ω and the 1ω scans, under the stage (user, 2026-12-22: "add 6221 current setting for 1w and 2w
        # scan below the stage settings. default is 0.5mA for 1w and 1.5mA for 2w pls.").
        self.rte_auto_i2w, self.rte_auto_i1w = tk.StringVar(value=RTE_AUTO_2W_CURRENT_MA), tk.StringVar(value=RTE_AUTO_1W_CURRENT_MA)
        frame = ttk.Frame(self.ppms_plot_frame)
        top = self._rte_auto_build_controls()
        self.rte_auto_stack = {name: tk.StringVar(value=start[name]) for name in ('py_rho', 'source_nm', 'source_rho', 'width_um')}
        # The unit right of its box (user, 2026-12-19, with the boxes: "put the unit on the right of input pls.").
        boxes = (('I_2ω:', 'mA', self.rte_auto_i2w), ('I_1ω:', 'mA', self.rte_auto_i1w), ('R_AHE:', 'Ω', self.rte_auto_rahe), ('μ0H_k:', 'Oe', self.rte_auto_hk), ('Py μ0M_s:', 'T', self.rte_auto_ms), ('Py t:', 'nm', self.rte_auto_py),
                 ('Py ρ:', 'µΩ·cm', self.rte_auto_stack['py_rho']), ('SRO t:', 'nm', self.rte_auto_stack['source_nm']), ('SRO ρ:', 'µΩ·cm', self.rte_auto_stack['source_rho']), ('Bar width:', 'µm', self.rte_auto_stack['width_um']),
                 ('Fit α0:', '°', self.rte_auto_alpha0))
        for index, (text, unit, variable) in enumerate(boxes):
            index += 2 * (index >= 2) + (variable is self.rte_auto_alpha0)       # the currents on a row of their own; Fit α0 right of Sample
            column = index % 4
            rte_subscript_label(top, text).grid(row=index // 4, column=3 * column, padx=(8 if column else 2, 2), sticky='e')
            ttk.Entry(top, textvariable=variable, width=6).grid(row=index // 4, column=3 * column + 1)
            ttk.Label(top, text=unit).grid(row=index // 4, column=3 * column + 2, padx=(2, 0), sticky='w')
            if callable(getattr(variable, 'trace_add', None)):      # the window-free tests' stand-ins have none
                variable.trace_add('write', lambda *_, refit=variable is self.rte_auto_alpha0: self._rte_auto_refit() if refit else self._rte_auto_request_redraw())
        # The sample's numbers in one choice (user, 2026-12-20: "add a sample selection here, B23B, B26A, B26B. when I select it
        # using corresponding parameters. also can be edited myself."): a choice fills the boxes, which stay editable.
        self.rte_auto_sample = tk.StringVar(value=RTE_AUTO_SAMPLE)
        ttk.Label(top, text='Sample:').grid(row=3, column=0, padx=(2, 2), sticky='e')
        combo = ttk.Combobox(top, textvariable=self.rte_auto_sample, values=tuple(RTE_AUTO_SAMPLES), state='readonly', width=6)
        combo.grid(row=3, column=1, sticky='w')
        combo.bind('<<ComboboxSelected>>', lambda _event: self._rte_auto_pick_sample(self.rte_auto_sample.get()))
        if isinstance(self.rte_auto_side, tk.Widget):       # drawn, for the subscripts of H_DL, ξ_DL, ...
            label = self.rte_auto_result_canvas = tk.Canvas(self.rte_auto_side, width=1, height=int(1.4 * tkfont.nametofont('TkDefaultFont', root=self.root).metrics('linespace')) + 2, highlightthickness=0, borderwidth=0,
                                                            background=ttk.Style(self.root).lookup('TFrame', 'background') or self.root.cget('background'))
        else:
            label = ttk.Label(self.rte_auto_side, width=1, wraplength=0)
            show_trimmed(label, self.rte_auto_result)
        label.grid(row=3, column=0, sticky='ew', padx=2, pady=(2, 0))
        # Under the results: the Fit α0 chosen by the program, or, in red, that a typed one does not suit the scans (user, 2026-12-20, by the data session: B23B-45C was fitted with
        # α0 still 0 and gave H_DL +1.78 Oe for +0.16 ± 0.16).  It never changes α0 itself.
        self.rte_auto_alpha0_said = tk.StringVar(value='')
        warning = self.rte_auto_alpha0_label = ttk.Label(self.rte_auto_side, width=1, wraplength=0)
        show_trimmed(warning, self.rte_auto_alpha0_said)
        warning.grid(row=4, column=0, sticky='ew', padx=2)
        self._rte_auto_show_controls()
        self._rte_auto_show()
        try:
            self._rte_readings_take_over()
        except Exception as error:      # the window still opens; the lines then show in both places
            self.thread_log(f'Instrument readings: the old status lines were not taken out ({error!r})')
        self.rte_auto_canvases = []
        for index, title in enumerate((*RTE_AUTO_PLOT_TITLES, *RTE_AUTO_FIT_TITLES)):       # the left column: one field's fit and its terms
            box = ttk.LabelFrame(frame, text=title, padding=2)
            if isinstance(box, tk.Widget):
                box.configure(labelwidget=rte_subscript_label(box, title, 'TLabelframe.Label', level=True))
            row, column = (index // 2, 1 + index % 2) if index < len(RTE_AUTO_PLOT_TITLES) else (index - len(RTE_AUTO_PLOT_TITLES), 0)     # user, 2026-12-20: "single field on the leftest"
            box.grid(row=1 + row, column=column, sticky='nsew')
            box.rowconfigure(0, weight=1)
            box.columnconfigure(0, weight=1)
            canvas = tk.Canvas(box, height=PPMS_PLOT_ROW_MIN_HEIGHT_PX, width=300, background='white', highlightthickness=0)
            canvas.ppms_compact_plot = True
            canvas.grid(row=0, column=0, sticky='nsew')
            canvas.bind('<Configure>', lambda event: self._rte_auto_request_redraw())
            if index == 0:      # the fields' colour bar, right of the V_2ω plot
                self.rte_auto_colorbar = tk.Canvas(box, height=PPMS_PLOT_ROW_MIN_HEIGHT_PX, width=RTE_AUTO_COLORBAR_WIDTH, background='white', highlightthickness=0)
                self.rte_auto_colorbar.grid(row=0, column=1, sticky='ns')
            elif index == 2:    # under it, the same room left free: both axes equally wide (user, 2026-12-20: "same width for these two axis")
                tk.Canvas(box, height=PPMS_PLOT_ROW_MIN_HEIGHT_PX, width=RTE_AUTO_COLORBAR_WIDTH, background='white', highlightthickness=0).grid(row=0, column=1, sticky='ns')
            self.rte_auto_canvases.append(canvas)
        self.rte_auto_canvases, self.rte_auto_fit_canvases = self.rte_auto_canvases[:len(RTE_AUTO_PLOT_TITLES)], self.rte_auto_canvases[len(RTE_AUTO_PLOT_TITLES):]
        self.rte_auto_fit_shown = None      # the field_index clicked to; None: the latest fitted field
        self.rte_auto_fit_canvases[0].bind('<Button-1>', lambda _event: self._rte_auto_next_fit())
        for row in (1, 2):
            frame.rowconfigure(row, weight=1, uniform='rte_auto_plots')
        for column in (0, 1, 2):
            frame.columnconfigure(column, weight=1, uniform='rte_auto_plots')
        self.rte_auto_plot_frame = frame
        self._rte_asw_build()
    def _rte_auto_build_controls(self):
        made = self._rte_workflow_controls('Auto-SHHV', RTE_AUTO_SHOWN, step_gap=22, value_chars=9, detail_chars=RTE_AUTO_DETAIL_CHARS)
        self.rte_auto_panel, self.rte_auto_side, self.rte_auto_button, self.rte_auto_bar, self.rte_auto_now, self.rte_auto_stage_stop_button = (made[name] for name in ('panel', 'side', 'button', 'bar', 'now', 'stage_stop'))
        self.rte_auto_value_vars, self.rte_auto_detail_vars, self.rte_auto_value_labels = made['values'], made['details'], made['value_labels']
        line = ttk.Frame(made['status'])
        line.grid(row=3, column=0, columnspan=len(RTE_AUTO_SHOWN), sticky='ew', pady=(4, 0))
        line.columnconfigure(4, weight=1)
        self.rte_auto_whole, self.rte_auto_centre = tk.StringVar(value=''), tk.StringVar(value='')
        for column, (title, variable) in enumerate((('Whole workflow:', self.rte_auto_whole), ('2ω maximum:', self.rte_auto_centre))):
            ttk.Label(line, text=title, foreground=RTE_AUTO_GREY).grid(row=0, column=2 * column, padx=(0 if column == 0 else 12, 3))
            ttk.Label(line, textvariable=variable).grid(row=0, column=2 * column + 1)
        point = ttk.Label(line, width=1, wraplength=0)      # "Scan: ..." by itself
        point.grid(row=0, column=4, sticky='ew', padx=(12, 0))
        show_trimmed(point, self.ppms_field_scan_status_var)
        side = self.__dict__.get('rte_settings_side')
        if side is not None:        # the other tabs: right of their Settings box
            self._rte_build_readings(side).grid(row=0, column=1, sticky='nsew', padx=(6, 0))
            self._rte_tighten_settings()
        return made['boxes']
    def _rte_workflow_controls(self, title, steps, step_gap, value_chars, detail_chars):
        # The control row of a workflow's tab: the Scan box (the safety tick, one Start/Stop button, the bar, what happens now
        # and, per step, a title, a large value and a grey line), the tab's own box with the stage's row, the readings.
        page = self.__dict__.get('rte_page_frame')
        panel = ttk.Frame(page if page is not None else self.ppms_plot_frame)
        panel.grid(row=3, column=0, sticky='ew')
        panel.grid_remove()
        scan = ttk.LabelFrame(panel, text='Scan', padding=4)
        scan.grid(row=0, column=0, sticky='nsew', padx=(0, 6))
        scan.columnconfigure(2, weight=1)
        safety = ttk.Checkbutton(scan, text='Safety confirmed: polarity, cooling, wiring, limits, sample; exclusive rack control', variable=self.ppms_control_safety_var, command=self._update_ppms_control_ui)
        safety.grid(row=0, column=0, columnspan=3, sticky='w')
        button = ttk.Button(scan, text='Start scan', width=11, command=self._rte_auto_button_pressed)
        button.grid(row=1, column=0, sticky='w', pady=(4, 0))
        progress = ttk.Progressbar(scan, mode='determinate', maximum=100, length=110)
        progress.grid(row=1, column=1, padx=(10, 6), pady=(4, 0))
        now = tk.StringVar(value=RTE_AUTO_START_TEXT)
        now_label = ttk.Label(scan, width=1, wraplength=0)
        now_label.grid(row=1, column=2, sticky='ew', pady=(4, 0))
        show_trimmed(now_label, now)
        status = ttk.LabelFrame(scan, text='Workflow status', padding=6)
        status.grid(row=2, column=0, columnspan=3, sticky='ew', pady=(4, 0))
        family = tkfont.nametofont('TkDefaultFont', root=self.root).actual('family') if isinstance(status, tk.Widget) else 'TkDefaultFont'      # in a tuple the named font's name would be read as a family
        values, details, value_labels = [tk.StringVar(value='') for _step in steps], [tk.StringVar(value='') for _step in steps], []
        for column, name in enumerate(steps):
            padx = (0 if column == 0 else step_gap, 0)
            ttk.Label(status, text=f'{column + 1}  {name}').grid(row=0, column=column, sticky='w', padx=padx)
            value = ttk.Label(status, textvariable=values[column], font=(family, 15, 'bold'), width=value_chars, anchor='w')
            value.grid(row=1, column=column, sticky='w', padx=padx)
            detail = ttk.Label(status, foreground=RTE_AUTO_GREY, width=1, wraplength=0, anchor='w')
            detail.grid(row=2, column=column, sticky='ew', padx=padx)
            show_trimmed(detail, details[column])
            status.columnconfigure(column, weight=1, uniform='steps')
            value_labels.append(value)
        right = ttk.Frame(panel)
        right.grid(row=0, column=1, sticky='nsew')
        right.columnconfigure(1, weight=1)
        right.rowconfigure(0, weight=1)
        side = ttk.LabelFrame(right, text=title, padding=4)
        side.grid(row=0, column=0, sticky='nsew')
        side.columnconfigure(0, weight=1)
        stage = ttk.Frame(side)
        stage.grid(row=0, column=0, sticky='w')
        ttk.Label(stage, text='Stage °').grid(row=0, column=0, sticky='e', padx=(2, 3))
        entry = ttk.Entry(stage, textvariable=self.rte_stage_target, width=9)
        entry.grid(row=0, column=1, sticky='ew')
        move = ttk.Button(stage, text='Move stage', width=11, style='Inline.TButton', command=self._rte_stage_move)
        move.grid(row=0, column=2, padx=2, sticky='ew')
        stage_stop = ttk.Button(stage, text='Stop stage', width=11, style='Inline.TButton', command=self._rte_stage_stop)
        stage_stop.grid(row=0, column=3, padx=2, sticky='ew')
        home = ttk.Button(stage, text='Go to 0°', width=11, style='Inline.TButton', command=self._rte_stage_go_to_zero)
        home.grid(row=0, column=4, padx=2, sticky='w')
        for widget in (safety, entry, move, home):
            self.rte_edit_widgets.append((widget, 'normal'))
        boxes = ttk.Frame(side)
        boxes.grid(row=1, column=0, sticky='w', pady=(4, 0))
        self._rte_build_readings(right).grid(row=0, column=1, sticky='nsew', padx=(6, 0))
        if isinstance(panel, tk.Widget):
            right.bind('<Configure>', lambda event: right.columnconfigure(1, minsize=max(1, min(self._rte_readings_room()[0], event.width - side.winfo_reqwidth()))))
            panel.columnconfigure(0, weight=3)      # the steps' lines need the spare width more than the readings
            panel.columnconfigure(1, weight=1)
            zero_px = tkfont.nametofont('TkDefaultFont', root=self.root).measure('0')
            self._arrange_pair_by_width(panel, scan, right, gap=6, stack_gap=4, left_width=lambda: self._pair_inset(scan) + max(safety.winfo_reqwidth(), status.winfo_reqwidth(), len(steps) * (detail_chars * zero_px + step_gap)),
                                        right_width=lambda: side.winfo_reqwidth() + self._rte_readings_room()[0])
        return dict(panel=panel, side=side, boxes=boxes, button=button, bar=progress, now=now, status=status, values=values, details=details, value_labels=value_labels, stage_stop=stage_stop)
    def _rte_tighten_settings(self):
        # The Settings box no wider than its boxes need, so that the readings stand beside it: Apply <supply> over two columns
        # (alone in its own it widened Compliance V's), the red buttons as wide as their longest text.
        if not isinstance(self.rte_settings_side, tk.Widget):
            return
        self.rte_apply_button.grid_configure(columnspan=2)
        text_px = tkfont.nametofont('TkDefaultFont', root=self.root).measure('KEPCO Zero / OFF') + 12
        for button in self.rte_off_buttons:
            button.master.configure(width=text_px)
    def _rte_auto_show_controls(self):
        state = self.__dict__
        panel, controls = state.get('rte_auto_panel'), state.get('rte_controls')
        if panel is None or controls is None:
            return
        panels = {RTE_AUTO_TABS[0]: panel, **{tab: own.panel for tab, own in (state.get('rte_asw_tabs') or {}).items()}}
        shown = state.get('rte_measurement') if state.get('rte_measurement') in panels else ''
        if state.get('rte_auto_controls_shown') == shown:
            return
        self.rte_auto_controls_shown = shown
        (controls.grid_remove if shown else controls.grid)()
        for tab, other in panels.items():
            (other.grid if tab == shown else other.grid_remove)()
    def _rte_readings_variables(self):
        lockins = self.__dict__.get('rte_lockin_readings')
        if lockins is None:
            lockins = self.rte_lockin_readings = {key: tk.StringVar(value=rte_lockin_reading_text(PPMS_SR830_LABELS[key], self.ppms_sr830_range_vars[key].get(), None)) for key in PPMS_SR830_KEYS}
            self.rte_lockin_lock = {key: None for key in PPMS_SR830_KEYS}
            self.rte_readings_boxes, self.rte_zurich_reading = [], tk.StringVar(value='')
            for key in PPMS_SR830_KEYS:
                if callable(getattr(self.ppms_sr830_range_vars[key], 'trace_add', None)):
                    self.ppms_sr830_range_vars[key].trace_add('write', lambda *_, k=key: self._rte_lockin_reading(k))
            def zurich(*_):
                self.rte_zurich_reading.set(f'Zurich: {self.zurich_range_var.get()}')
            zurich()
            if callable(getattr(self.zurich_range_var, 'trace_add', None)):
                self.zurich_range_var.trace_add('write', zurich)
        return [('magnet', self.rte_drive_live), ('temperature', self.rte_magnet_temperature), ('field', self.rte_field_live), ('current', self.ppms_current_live_var),
                ('stage', self.rte_stage_live.variable), *((key, lockins[key]) for key in PPMS_SR830_KEYS), ('zurich', self.rte_zurich_reading)]
    def _rte_lockin_reading(self, key):
        lockins = self.__dict__.get('rte_lockin_readings')
        if lockins and key in lockins:
            lockins[key].set(rte_lockin_reading_text(PPMS_SR830_LABELS[key], self.ppms_sr830_range_vars[key].get(), self.rte_lockin_lock.get(key), getattr(self.ppms_instrument_controllers.get(key), 'identity', '')))
    def _set_connection_indicator(self, key, connected, *, fault=False):
        super()._set_connection_indicator(key, connected, fault=fault)
        if key.startswith('ppms_ref_') and key[9:] in (self.__dict__.get('rte_lockin_lock') or {}):       # the SR830's reference lamp, also said in the readings
            self.rte_lockin_lock[key[9:]] = 'OVERLOAD' if fault else 'locked' if connected else 'NOT locked'
            self._rte_lockin_reading(key[9:])
        elif key.startswith('ppms_') and key[5:] in (self.__dict__.get('rte_lockin_readings') or {}):        # connected or disconnected: the serial number comes or goes
            self._rte_lockin_reading(key[5:])
    def _rte_readings_room(self):
        # The width of the readings box with its gap: for every line but a lock-in's serial number, and for that too.
        if not isinstance(self.__dict__.get('rte_settings_side'), tk.Widget):
            return 0, 0
        font = tkfont.nametofont('TkDefaultFont', root=self.root)
        line = rte_lockin_reading_text(PPMS_SR830_LABELS['830_a'], 'Autorange ON', 'NOT locked')
        magnet = font.measure('LS643: not connected') + rte_temperature_chars(font) * font.measure('0') + 6
        return tuple(max(magnet, font.measure(text)) + RTE_READINGS_MARGIN_PX for text in (line, line + ', s/n 41403'))
    def _rte_build_readings(self, parent):
        # Every reading on its own row; the supply's temperature right of its current (user, 2026-12-20: "one row pls."), in its full width.
        box = ttk.LabelFrame(parent, text=RTE_READINGS_TITLE, padding=(4, 2))
        box.columnconfigure(0, weight=1)
        chars = rte_temperature_chars(tkfont.nametofont('TkDefaultFont', root=self.root)) if isinstance(box, tk.Widget) else LAKESHORE_TEMPERATURE_LABEL_CHARS
        labels = {}
        for index, (key, variable) in enumerate(self._rte_readings_variables()):
            beside = key == 'temperature'
            label = ttk.Label(box, width=chars if beside else 1, wraplength=0)
            show_trimmed(label, variable)
            label.grid(row=max(index - 1, 0), column=int(beside), columnspan=1 if index < 2 else 2, sticky='ew', padx=(0, 6))
            labels[key] = label
        self.rte_readings_boxes.append((box, labels))
        return box
    def _rte_readings_take_over(self):
        # The same lines elsewhere in the window are taken out ("delete these status in other positions"): the instruments box's
        # magnet, field and temperature lines, the 6221 line, the stage line, the lock-ins' range.  Code that places them again
        # (the instruments box's arranger) finds them deaf to it.
        if not isinstance(self.__dict__.get('rte_page_frame'), tk.Widget) or not self.__dict__.get('rte_readings_boxes'):
            return
        names = {str(variable) for _key, variable in self._rte_readings_variables()} | {str(self.ppms_sr830_range_vars[key]) for key in PPMS_SR830_KEYS}
        names.add(str(self.zurich_range_var))
        own = [box for box, _labels in self.rte_readings_boxes]
        def walk(widget):
            for child in widget.winfo_children():
                if child in own:
                    continue
                try:
                    bound = str(child.cget('textvariable')) if child.winfo_class() in ('TLabel', 'Label') else ''
                except tk.TclError:
                    bound = ''
                if bound in names:
                    child.grid_forget()
                    child.grid = child.grid_configure = lambda *args, **options: None
                walk(child)
        walk(self.root.winfo_toplevel())
    def _rte_auto_button_pressed(self):
        if self.ppms_field_scan_running:
            self.stop_ppms_field_scan()
        elif self.__dict__.get('rte_auto'):
            self.ppms_field_scan_stop_event.set()       # a scan being started (its stage check) does not begin
            if not self.ppms_environment_busy:          # between two scans, nothing running: ended here (review, 2026-12-19)
                self._rte_auto_end(f"ended: Stop, an OFF button or Stop stage was pressed after scan {self._rte_auto_scan_number(self.rte_auto)} of {self.rte_auto.get('count', RTE_AUTO_SCAN_COUNT)}")
                return
        else:
            self._rte_start_pressed()
            return
        self._rte_auto_buttons(True)
    def _rte_auto_buttons(self, busy):
        state = self.__dict__
        stage = self.rte_controllers.get('newmark')
        workflows = tuple((state.get('rte_asw_tabs') or {}).values())
        for button, stage_stop in ((state.get('rte_auto_button'), state.get('rte_auto_stage_stop_button')), *((own.button, own.stage_stop_button) for own in workflows)):
            if button is None:
                continue
            if state.get('rte_auto') or (self.ppms_field_scan_running and state.get('rte_measurement') in (*RTE_AUTO_TABS, *RTE_ASW_TABS)):
                button.configure(text='Stop', state='disabled' if self.ppms_field_scan_stop_event.is_set() or self.rte_closed else 'normal')
            else:
                button.configure(text='Start scan', state='normal' if not busy and self.ppms_control_safety_var.get() else 'disabled')
            stage_stop.configure(state='normal' if stage is not None and stage.connected and not self.rte_closed else 'disabled')
        free = not busy and not state.get('rte_auto') and not self.ppms_field_scan_running and not self.rte_closed
        for own in workflows:
            own.load_button.configure(state='normal' if free else 'disabled')
            ready = free and own.kept and self.ppms_control_safety_var.get()
            own.repeat_button.configure(state='normal' if ready and 'zero_field_g' in own.kept else 'disabled')
            own.sse_button.configure(state='normal' if ready else 'disabled')
    def _rte_auto_plots_shown(self) -> bool:
        # The tab's own scans only (the program offers no other there; the window-free tests put other scans on the start-up tab).
        tab = self.__dict__.get('rte_measurement')
        return tab in RTE_AUTO_TABS and self.ppms_simple_mode.get() in RTE_MEASUREMENTS.get(tab, ())
    def _rte_auto_layout(self) -> bool:
        return self._rte_workflow_plots(self.__dict__.get('rte_auto_plot_frame'), self._rte_auto_plots_shown(), self._rte_auto_redraw)
    def _rte_workflow_plots(self, frame, shown, redraw) -> bool:
        # A workflow's plots in the place of the page's own, or not; True when shown.
        if frame is None:
            return False
        if not shown:
            frame.grid_remove()
            return False
        for other in (*(self.__dict__.get('ppms_harmonic_plot_frames') or {}).values(), self.__dict__.get('rte_time_frame')):
            if other is not None:
                other.grid_remove()
        for row in range(len(PPMS_HARMONIC_ORDERS) + 3):
            self.ppms_plot_frame.rowconfigure(row, weight=0, minsize=0, uniform='')
        frame.grid(row=0, column=0, columnspan=3, sticky='nsew')
        self.ppms_plot_frame.rowconfigure(0, weight=1)
        self.rte_time_row_on = False
        redraw()
        return True
    @staticmethod
    def _rte_auto_number(variable):
        try:
            value = float(variable.get())
        except (AttributeError, ValueError, tk.TclError):
            return None
        return value if math.isfinite(value) else None
    def _rte_auto_point(self, progress, row):
        auto, data = self.__dict__.get('rte_auto'), self.__dict__.get('rte_auto_data')
        if not auto:
            return
        if auto.get('kind') == 'switch':
            self._rte_asw_point(auto, progress, row)
            return
        self._rte_auto_show(point=(progress, row))
        if data is None:
            return
        prefix = f"sr830_{self._ppms_sr830_address(self.ppms_instrument_controllers['830_a'].resource_name)}_"
        if auto['step'] == 1:       # the pre-scan: against the stage's own angle, the maximum is not known yet
            stage, value = row.get('stage_angle_deg'), row.get(prefix + 'y_v')
            if all(isinstance(number, (int, float)) and math.isfinite(number) for number in (stage, value)):
                data['pre2' if auto.get('pass') == 2 else 'pre'].append((stage, value))
                self._rte_auto_redraw()
            return
        if not auto.get('fit'):
            return
        stage, value, current, field = row.get('stage_angle_deg'), row.get(prefix + ('y_v' if auto['step'] == 2 else 'x_v')), row.get('6221_current_rms_ma'), row.get('measured_field_g')
        if not all(isinstance(number, (int, float)) and math.isfinite(number) for number in (stage, value, current, field)) or not current:
            return
        point = (rte_auto_alpha(stage, auto['fit']['angle_deg']), value, current, abs(field), stage)     # α' for the maximum's shift; the stage angle for the plots and the fit
        if auto['step'] == 2:
            sweeps, index = data['v2w'], row.get('outer_field_index')
            again = auto.get('rescan') or ()
            if again and isinstance(index, int) and 1 <= index <= len(again):
                index = again[index - 1][0]         # a field scanned again: its first point replaces the bad sweep
                fresh = index not in auto.setdefault('rescan_seen', set())
                if fresh:
                    auto['rescan_seen'].add(index)
                    sweeps[index] = []
            else:
                fresh = index not in sweeps
            data['measuring'] = index
            sweeps.setdefault(index, []).append(point)
            if fresh and len(sweeps) > 1:
                self._rte_auto_fit_fields(but_last=True)
        else:
            data['v1w'].append(point)
        self._rte_auto_redraw()
    def _rte_auto_fit_fields(self, but_last=False):
        data = self.__dict__.get('rte_auto_data')
        if data is None:
            return
        fits, sweeps = [], [(index, points) for index, points in data['v2w'].items() if not (but_last and index == data.get('measuring'))]
        data['shift_deg'] = rte_auto_shift([points for _index, points in sweeps])      # reported only: the fit's angle is the decks'
        alpha0 = self._rte_auto_alpha0()
        for index, points in sweeps:
            try:
                fit = rte_auto_field_fit([rte_auto_fit_alpha(p[4], alpha0) for p in points], [p[1] / (p[2] * 1e-3) for p in points])
            except ValueError:
                continue
            fits.append(dict(fit, field_index=index, field_oe=sum(p[3] for p in points) / len(points), current_ma=sum(p[2] for p in points) / len(points)))
        data['fits'] = fits
    def _rte_auto_find_rescan(self, auto):
        # A sweep with a bad point is scanned again at its field (user, 2026-12-21, with a 7 kOe sweep with a -0.8 µV dip:
        # "if appears this bad point, it will rescan at the same field"): after the field sequence, one more Angle+Field scan
        # at those fields, up to RTE_AUTO_RESCANS times; its sweeps replace the bad ones.
        data = self.rte_auto_data
        plan = rte_outer_list_plan(auto['fields'])
        bad = []
        for index, points in data['v2w'].items():
            found = rte_auto_bad_points([p[4] for p in points], [p[1] for p in points])
            if found and isinstance(index, int) and 1 <= index <= len(plan):
                bad.append((index, plan[index - 1]))
                stage, off = found[0]
                self.thread_log(f'Auto-SHHV: a bad point in the sweep at {plan[index - 1]:g} G (field {index}): stage {stage:g}°, {off * 1e6:+.3g} µV off the fit'
                                + (f' (and {len(found) - 1} more)' if len(found) > 1 else ''))
        done = auto.get('rescans', 0)
        if bad and done < RTE_AUTO_RESCANS:
            auto['rescans'], auto['rescan_next'] = done + 1, tuple(bad)
            data.setdefault('rescanned', []).extend(value for _index, value in bad)
            self.thread_log(f"Auto-SHHV: scanned again ({done + 1} of at most {RTE_AUTO_RESCANS}) at {', '.join(f'{value:g}' for _index, value in bad)} G")
        elif bad:
            self.thread_log(f'Auto-SHHV: still a bad point after {RTE_AUTO_RESCANS} scans again; the sweep is kept: check it')
    def _rte_auto_fit_rphe(self):
        data = self.__dict__.get('rte_auto_data')
        if data is None:
            return
        try:
            before, resistances = self._rte_auto_alpha0(), [p[1] / (p[2] * 1e-3) for p in data['v1w']]
            data['phe_deg'] = rte_auto_phe_direction([p[4] for p in data['v1w']], resistances)
            if self._rte_auto_alpha0() != before:       # an empty box: the 1ω scan names the cross, so the sweeps are fitted again
                self._rte_auto_fit_fields()
                self.thread_log(f'Auto-SHHV: the 1ω scan gives Fit α0 = {self._rte_auto_alpha0():g}° (was {before:g}° from the pre-scan); the field sweeps are fitted again')
            alphas = [rte_auto_fit_alpha(p[4], self._rte_auto_alpha0()) for p in data['v1w']]
            data['rphe_ohm'], data['rphe_share'] = rte_auto_rphe(alphas, resistances), rte_auto_rphe_share(alphas, resistances)
        except ValueError as error:
            self.thread_log(f'Auto-SHHV: R_PHE not found from the 1ω scan ({error})')
    def _rte_auto_pick_sample(self, name):
        values = RTE_AUTO_SAMPLES.get(name)
        if values is None:
            return
        for key, variable in (('R_AHE_ohm', self.rte_auto_rahe), ('mu0Hk_oe', self.rte_auto_hk), ('Py_mu0Ms_T', self.rte_auto_ms), ('Py_nm', self.rte_auto_py), *((key, self.rte_auto_stack[key]) for key in ('py_rho', 'source_nm', 'source_rho', 'width_um'))):
            variable.set(values[key])
    def _rte_auto_alpha0(self):
        value = self._rte_auto_number(self.__dict__.get('rte_auto_alpha0'))
        if value is not None:
            return value
        found = self._rte_auto_found_alpha0()       # an empty box: the pre-scan's, at the nearest direction a cross can have
        return float(RTE_AUTO_ALPHA0_DEG) if found is None else found
    def _rte_auto_maximum_deg(self):
        return (self.__dict__.get('rte_auto_data') or {}).get('maximum_deg')
    def _rte_auto_found_alpha0(self):
        maximum = self._rte_auto_maximum_deg()
        return None if maximum is None else rte_auto_best_alpha0(maximum, self.rte_auto_data.get('phe_deg'))
    def _rte_auto_alpha0_source(self) -> str:
        return 'pre-scan' if (self.__dict__.get('rte_auto_data') or {}).get('phe_deg') is None else 'pre-scan and 1w scan'
    def _rte_auto_alpha0_warning(self) -> str:
        data = self.__dict__.get('rte_auto_data') or {}
        return rte_auto_alpha0_warning(self._rte_auto_alpha0(), self._rte_auto_maximum_deg(), data.get('rphe_share'), self._rte_auto_found_alpha0())
    def _rte_auto_alpha0_note(self) -> str:
        warning, found = self._rte_auto_alpha0_warning(), self._rte_auto_found_alpha0()
        if warning:
            return warning
        if found is None or self._rte_auto_number(self.__dict__.get('rte_auto_alpha0')) is not None:
            return ''
        return f"Fit α0 = {found:g}° (chosen from the {self._rte_auto_alpha0_source().replace('1w', '1ω')})"
    def _rte_auto_refit(self):       # a new α0 typed: the sweeps so far are fitted again (a sweep still being measured is left out)
        data, auto = self.__dict__.get('rte_auto_data'), self.__dict__.get('rte_auto') or {}
        if data:
            if data.get('v2w'):
                self._rte_auto_fit_fields(but_last=auto.get('step') == 2)
            if data.get('v1w') and data.get('rphe_ohm') is not None:
                self._rte_auto_fit_rphe()
        self._rte_auto_redraw()
    def _rte_auto_stack_numbers(self):
        return {name: self._rte_auto_number(variable) for name, variable in (self.__dict__.get('rte_auto_stack') or {}).items()}
    def _rte_auto_lines(self):
        data = self.__dict__.get('rte_auto_data') or {}
        fits = data.get('fits') or []
        current = sum(fit['current_ma'] for fit in fits) / len(fits) if fits else None
        return rte_auto_lines(fits, self._rte_auto_number(self.__dict__.get('rte_auto_rahe')), self._rte_auto_number(self.__dict__.get('rte_auto_hk')), data.get('rphe_ohm'), current,
                              self._rte_auto_number(self.__dict__.get('rte_auto_ms')), self._rte_auto_number(self.__dict__.get('rte_auto_py')), **self._rte_auto_stack_numbers())
    def _rte_auto_stage_range(self):        # the field sweeps' and the 1ω scan's, from the pre-scans on
        return (self.__dict__.get('rte_auto_data') or {}).get('stage_range') or tuple(sorted(float(v) for v in RTE_AUTO_PRE_RANGE))
    def _rte_page_plots_hidden(self) -> bool:
        state = self.__dict__
        return (state.get('rte_auto_plot_frame') is not None and self._rte_auto_plots_shown()
                or state.get('rte_measurement') in (state.get('rte_asw_tabs') or ()))
    def _rte_auto_request_redraw(self):     # once for a resized window (six canvases) or a chosen sample (eight boxes)
        if self.__dict__.get('rte_auto_redraw_queued'):
            return
        self.rte_auto_redraw_queued = True
        def run():
            self.rte_auto_redraw_queued = False
            if not self.closing and not self.rte_closed:
                self._rte_auto_redraw()
        self.root.after_idle(run)
    def _rte_auto_redraw(self):
        canvases, data = self.__dict__.get('rte_auto_canvases'), self.__dict__.get('rte_auto_data') or {}
        frame = self.__dict__.get('rte_auto_plot_frame')
        if not canvases or not self._rte_auto_plots_shown():
            return
        series, colors = {}, {}
        for number, (index, points) in enumerate((data.get('v2w') or {}).items()):
            name = f'#{index} {sum(p[3] for p in points) / len(points):.0f} Oe'
            # Against the stage's own angle (user, 2026-12-20: "for the x-axis, all use raw stage angle in the program").
            series[name], colors[name] = [(p[4], p[1]) for p in points], round(sum(p[3] for p in points) / len(points), -2)
        # The fields in the decks' colours with their colour bar (user, 2026-12-19, with the deck's figure: "you can use the colour series like this plot in the program. also add the colourbar.").
        base = PPMS_METER_COLORS['830_a']
        field_colors = rte_auto_field_colors(colors.values())
        colors = {name: field_colors[field] for name, field in colors.items()}
        rte_auto_draw_colorbar(self.__dict__.get('rte_auto_colorbar'), field_colors)
        first = {'1ω': [(p[4], p[1]) for p in data.get('v1w') or ()]}
        centred, pre = ('Stage angle (°)', self._rte_auto_stage_range()), data.get('pre') or ()
        again = data.get('pre2') or ()
        if again and not series:    # the second pre-scan, over the range the first one gave: it replaces the first one's curve
            series, colors, first_axis = {RTE_AUTO_PRE_NAME: list(again)}, {RTE_AUTO_PRE_NAME: base}, (f'Stage angle (°), second pre-scan at {RTE_AUTO_PRE_FIELD_G} G', (min(p[0] for p in again), max(p[0] for p in again)))
        elif pre and not series:    # until the next scan's first point replaces it
            series, colors, first_axis = {RTE_AUTO_PRE_NAME: list(pre)}, {RTE_AUTO_PRE_NAME: base}, (f'Stage angle (°), pre-scan at {RTE_AUTO_PRE_FIELD_G} G', tuple(sorted(float(v) for v in RTE_AUTO_PRE_RANGE)))
        else:
            first_axis = centred
        for canvas, drawn, label, shades, (x_label, x_range) in ((canvases[0], series, 'Y voltage', colors, first_axis), (canvases[1], first, 'X voltage', {name: base for name in first}, centred)):
            self._draw_nonlocal_series(canvas, drawn, x_label, label, 'Waiting for the Auto-SHHV scans', markers=True, marker_radius=1.5,
                                       auto_voltage_unit=True, show_legend=False, series_colors=shades, angle_x_range=x_range)
        lines = self._rte_auto_lines()
        said = []
        if lines['H_DL_oe'] is not None:
            said.append(f"H_DL = {lines['H_DL_oe']:+.2f} ± {lines['H_DL_se_oe']:.2f} Oe" + (f", ξ_DL = {lines['xi_DL']:+.3f} ± {lines['xi_DL_se']:.3f}" if lines['xi_DL'] is not None else ''))
        if lines['H_FL_plus_Oe_oe'] is not None:
            said.append(f"H_FL + H_Oe = {lines['H_FL_plus_Oe_oe']:+.3f} ± {lines['H_FL_plus_Oe_se_oe']:.3f} Oe")
        if data.get('rphe_ohm'):
            said.append(f"R_PHE = {data['rphe_ohm'] * 1e3:.4g} mΩ")
        self.rte_auto_result.set('; '.join(said))
        warning = self._rte_auto_alpha0_warning()
        if self.__dict__.get('rte_auto_alpha0_said') is not None:
            self.rte_auto_alpha0_said.set(self._rte_auto_alpha0_note())
            if self.__dict__.get('rte_auto_alpha0_label') is not None:
                self.rte_auto_alpha0_label.configure(foreground='#c00000' if warning else '')
        check = ' (check Fit α0)' if warning else ''
        shown = self.__dict__.get('rte_auto_result_canvas')
        if shown is not None:
            shown.delete('all')
            rte_draw_subscript_text(shown, 2, int(shown.cget('height')) * 0.4, '; '.join(said), anchor='w')
        by_field = lambda points: [(x, y * 1e3, keep, field_colors.get(round(fit['field_oe'], -2))) for (x, y, keep), fit in zip(points, [fit for fit in data.get('fits') or () if fit['field_oe'] > 0.0])]
        rte_auto_draw_line_plot(canvases[2], by_field(lines['dl_points']), lines['dl_line'] and tuple(1e3 * value for value in lines['dl_line']),
                                '1/(μ0H_k + μ0H) (1/T)', 'A (10⁻³)', said[0] + check if lines['H_DL_oe'] is not None else '', self._draw_plot_grid, y_span=RTE_AUTO_DL_Y_SPAN, y_tick=RTE_AUTO_DL_Y_TICK)
        rte_auto_draw_line_plot(canvases[3], by_field(lines['fl_points']), lines['fl_line'] and tuple(1e3 * value for value in lines['fl_line']),
                                '1/μ0H (1/T)', 'B (10⁻³)',
                                f"H_FL + H_Oe = {lines['H_FL_plus_Oe_oe']:+.3f} ± {lines['H_FL_plus_Oe_se_oe']:.3f} Oe{check}" if lines['H_FL_plus_Oe_oe'] is not None else 'H_FL + H_Oe after the 1ω scan (R_PHE)' if lines['fl_line'] else '', self._draw_plot_grid)
        self._rte_auto_draw_fit(field_colors)
    def _rte_auto_shown_fit(self):
        fits = (self.__dict__.get('rte_auto_data') or {}).get('fits') or []
        chosen = [fit for fit in fits if fit['field_index'] == self.__dict__.get('rte_auto_fit_shown')]
        return chosen[0] if chosen else fits[-1] if fits else None
    def _rte_auto_next_fit(self):       # a click on the fit's plot: the next field, after the last one the latest again
        order = [fit['field_index'] for fit in (self.__dict__.get('rte_auto_data') or {}).get('fits') or []]
        if not order:
            return
        shown = self.__dict__.get('rte_auto_fit_shown')
        self.rte_auto_fit_shown = order[0] if shown not in order else order[order.index(shown) + 1] if shown != order[-1] else None
        self._rte_auto_redraw()
    def _rte_auto_draw_fit(self, field_colors):
        canvases = self.__dict__.get('rte_auto_fit_canvases')
        if not canvases:
            return
        fit, alpha0 = self._rte_auto_shown_fit(), self._rte_auto_alpha0()
        points = [] if fit is None else [(p[4], p[1]) for p in self.rte_auto_data['v2w'].get(fit['field_index'], ())]
        latest = fit is not None and self.__dict__.get('rte_auto_fit_shown') != fit['field_index']
        rte_auto_draw_fit_plot(canvases[0], points, fit, None if fit is None else field_colors.get(round(fit['field_oe'], -2)), latest, self._draw_plot_grid, self._rte_auto_alpha0_warning(), alpha0, self._rte_auto_stage_range())
        rte_auto_draw_terms(canvases[1], fit)
    def _rte_auto_save_fit(self, folder):
        data = self.__dict__.get('rte_auto_data') or {}
        lines = self._rte_auto_lines()
        pre_scan = data.get('maximum_deg')
        summary = dict(model="R_2w = A cos a + B cos 2a cos a + C cos 2a + D sin 2a + offset; a = -(stage angle) - alpha0 (the SHHV decks' fit, shv_field_series.py); the plots are against the stage angle",
                       alpha0_deg=self._rte_auto_alpha0(), alpha0_warning=self._rte_auto_alpha0_warning() or None, alpha0_from=self._rte_auto_alpha0_source() if self._rte_auto_number(self.__dict__.get('rte_auto_alpha0')) is None else 'box', sample=getattr(self.__dict__.get('rte_auto_sample'), 'get', lambda: None)(),
                       maximum_stage_deg=None if pre_scan is None else pre_scan - data.get('shift_deg', 0.0), pre_scan_maximum_stage_deg=pre_scan, maximum_shift_deg=data.get('shift_deg', 0.0), R_AHE_ohm=self._rte_auto_number(self.__dict__.get('rte_auto_rahe')), mu0Hk_oe=self._rte_auto_number(self.__dict__.get('rte_auto_hk')),
                       rescanned_fields_g=data.get('rescanned') or [], R_PHE_ohm=data.get('rphe_ohm'), fields=data.get('fits') or [], line_min_field_oe=RTE_AUTO_LINE_MIN_FIELD_OE, Py_mu0Ms_T=self._rte_auto_number(self.__dict__.get('rte_auto_ms')), Py_thickness_nm=self._rte_auto_number(self.__dict__.get('rte_auto_py')),
                       Jc_inputs=dict(self._rte_auto_stack_numbers(), units='py_rho and source_rho in uOhm cm, source_nm in nm, width_um in um', current='peak, sqrt(2) x rms'),
                       **{key: lines[key] for key in ('dl_line', 'fl_line', 'H_DL_oe', 'H_DL_se_oe', 'xi_DL', 'xi_DL_se', 'H_FL_plus_Oe_oe', 'H_FL_plus_Oe_se_oe')})
        path = Path(folder) / time.strftime('AutoSHHV_fit_%Y%m%d_%H%M%S.json')
        try:
            path.write_text(json.dumps(summary, indent=1), encoding='utf-8')
        except OSError as error:
            self.thread_log(f'Auto-SHHV: the fit could not be saved ({error})')
            return
        self.thread_log(f"Auto-SHHV fit saved in {path}: {self.rte_auto_result.get() or 'no line yet'}")
    def _rte_start_pressed(self):
        if self.__dict__.get('rte_measurement') in RTE_AUTO_TABS:
            self._rte_auto_start()
        elif self.__dict__.get('rte_measurement') in RTE_ASW_TABS:
            self._rte_asw_start()
        else:
            self.start_ppms_field_scan()
    def _rte_auto_launching(self) -> bool:
        return bool((self.__dict__.get('rte_auto') or {}).get('launching'))
    def _rte_auto_run_name(self) -> str:
        auto = self.__dict__.get('rte_auto') or {}
        if not auto.get('launching'):
            return ''
        return self._rte_asw_run_name(auto) if auto.get('kind') == 'switch' else RTE_AUTO_RUN_NAMES.get(auto.get('step'), '')
    def _rte_auto_hold_field(self) -> bool:
        # On the scan's worker, at a scan's end: nothing stopped it and the next scan starts at the field this one ended at.
        # After the pre-scan: the field sequence starts at its field.  After the field sequence: it ended at the 1ω scan's
        # field (user, 2026-12-19: "from step 2 to 3, the field can maintain at 1000Oe. no need to set it back to zero.").
        # After the first pre-scan: the second pre-scan is at the same field.
        auto = self.__dict__.get('rte_auto')
        wanted = bool(auto) and auto.get('kind') != 'switch' and (auto['step'] == 1 and auto.get('pass') == 1 or bool(auto.get({1: 'hold_field', 2: 'hold_field_1w'}.get(auto['step']))))
        return bool(wanted and not self._rte_auto_stop_pressed() and not self.closing and not self.rte_closed)
    def _rte_auto_zero_held(self, auto=None):
        # The supply left at a scan's last field for a next scan that does not come (or waits on a question): to 0 A, as the red button.
        auto = auto or self.__dict__.get('rte_auto')
        if not auto or not auto.get('field_held'):
            return
        auto['field_held'] = False
        if self.closing or self.rte_closed:         # closing zeroes the supply itself
            return
        self.thread_log('Auto-SHHV: the magnet supply was held at the field for the next scan; it is ramped to zero now')
        self._rte_zero()
    def _rte_auto_folder(self) -> str:
        return (self.__dict__.get('rte_auto') or {}).get('folder', '') if self._rte_auto_launching() else ''
    def _ask_scan_start(self, title, question, expected, warning='', **options) -> bool:
        if self._rte_auto_launching():
            return True
        return super()._ask_scan_start(title, question, expected, warning, **options)
    def _rte_auto_boxes(self):
        return (*self.ppms_simple_range[:2], self.rte_outer_ranges[RTE_AUTO_SCAN][0], self.ppms_transport_current_var, self._ppms_harmonic_var('830_a'))
    def _rte_auto_run_settings(self) -> dict:
        auto = self.__dict__.get('rte_auto')
        if not auto or not self._rte_auto_launching():
            return {}
        if auto.get('kind') == 'switch':
            return self._rte_asw_run_settings(auto)
        details = dict(step=auto['step'], steps=len(RTE_AUTO_STEPS), name=RTE_AUTO_STEPS[auto['step'] - 1])
        if auto['step'] == 2 and auto.get('rescan'):
            details['rescan_of'] = [dict(field_index=index, field_g=value) for index, value in auto['rescan']]       # outer_field_index of this run -> the field sequence's
        if auto['step'] == 1:
            details['pre_scan'] = auto.get('pass', 1)       # 1: stage 0° to -360°; 2: again, about the maximum the first gave
        if auto.get('fit'):
            details.update(maximum_fit_deg=auto['fit']['angle_deg'], centre_deg=auto['range'][2], fit=auto['fit'], pre_scan_folder=auto.get('pre_scan_folder', ''))
        return {'auto_shhv': details}
    def _rte_auto_show(self, ended='', point=None):
        auto = self.__dict__.get('rte_auto')
        if self.__dict__.get('rte_auto_value_vars') is None or (point is not None and not auto):
            return
        if auto and ended == 'completed':
            self.rte_auto_parts = rte_auto_status(len(RTE_AUTO_SHOWN) + 1, auto.get('range'), auto['fields_count'], one_w_ma=auto['current_1w'])
        elif auto and not ended:
            done, total, field = 0, self.__dict__.get('ppms_field_scan_total') or 0, None
            if point is not None:
                done, field = point[0], point[1].get('outer_field_index')
                again = auto.get('rescan') or ()
                if auto['step'] == 2 and again and isinstance(field, int) and 1 <= field <= len(again):
                    field = f'{again[field - 1][0]} again'
            share = auto['share'] = (done / total if total else 0.0) if point is not None else auto.get('share', 0.0)      # between two scans: the last one's share, not 0 %
            pre_pass = 2 if auto.get('pass') == 2 else 1
            self.rte_auto_parts = rte_auto_status(auto['step'], auto.get('range'), auto['fields_count'], share, field, pre_pass, auto['current_1w'])
        said = self.__dict__.get('rte_auto_parts') or rte_auto_status(0, None, 0)
        self.rte_auto_now.set(f'Workflow {ended}' if ended and ended != 'completed' else 'Finished: the four scans and the fit are saved' if ended else said['now'])
        self.rte_auto_whole.set(said['whole_text'] + (', ended' if ended and ended != 'completed' else ''))
        self.rte_auto_centre.set(said['centre'])
        self.rte_auto_bar.configure(value=100 * said['whole'])
        for index, label in enumerate(self.rte_auto_value_labels):
            self.rte_auto_value_vars[index].set(said['values'][index])
            self.rte_auto_detail_vars[index].set(said['details'][index])
            label.configure(foreground=RTE_AUTO_STATE_COLOURS[said['states'][index]])
    @staticmethod
    def _rte_auto_scan_number(auto) -> int:
        # The scan's number among the four, in the end messages (1 pre-scan, 2 pre-scan again, 3 field sequence, 4 1ω); the
        # status box shows the two pre-scans as one step.  The run files keep the workflow's own step (1, 1, 2, 3) with
        # auto_shhv.pre_scan 1 / 2.
        step = (auto or {}).get('step') or 0
        if (auto or {}).get('kind') == 'switch':
            return step
        return (2 if auto.get('pass') == 2 else 1) if step == 1 else step + 1 if step else 0
    def _rte_auto_stop_pressed(self) -> bool:
        return self.ppms_field_scan_stop_event.is_set() or self.rte_stage_stop_event.is_set()
    def _rte_auto_start(self):
        try:
            self._require_ppms_control_ready()
            if self.ppms_field_scan_running or self.__dict__.get('rte_auto'):
                raise RuntimeError('A scan is running')
            if self.ppms_simple_mode.get() != RTE_AUTO_SCAN:
                self.ppms_simple_mode.set(RTE_AUTO_SCAN)
                self._rte_mode_changed()
            step = abs(float(self.ppms_simple_range[2].get()))
            if not math.isfinite(step) or not 0 < step <= RTE_AUTO_MAX_STEP_DEG:
                raise ValueError(f'Auto-SHHV: the step must be above 0° and at most {RTE_AUTO_MAX_STEP_DEG:g}° (the 2ω maximum is found from the pre-scan)')
            fields_text = self.rte_outer_ranges[RTE_AUTO_SCAN][0].get()
            fields = rte_outer_list_plan(fields_text)
            current_text, current_1w = (str(variable.get()).strip() for variable in (self.rte_auto_i2w, self.rte_auto_i1w))
            for name, text in (('I_2ω', current_text), ('I_1ω', current_1w)):
                try:
                    value = float(text)
                except ValueError:
                    value = float('nan')
                if not (math.isfinite(value) and value > 0.0):
                    raise ValueError(f'Auto-SHHV: {name} must be a current above 0 mA ("{text}" typed)')
                if math.sqrt(2.0) * value * 1e-3 > K6221_MAX_ABS_CURRENT_A:      # review, 2026-12-22: refused here, not hours later when its scan starts
                    raise ValueError(f'Auto-SHHV: {name} = {value:g} mA RMS is above the 6221 limit ({K6221_MAX_ABS_CURRENT_A * 1000 / math.sqrt(2.0):.1f} mA RMS, ±{K6221_MAX_ABS_CURRENT_A * 1000:g} mA peak)')
            if '830_a' not in self._ppms_selected_lockins()[0]:
                raise ValueError('Auto-SHHV finds the 2ω maximum from the Y of SR830-1: connect it and tick its Measure box')
            loops, trips = max(1, int(float(self.ppms_field_scan_loop_var.get()))), 2 if self.rte_round_trip.get() else 1
            per_point = float(self.ppms_field_scan_stable_var.get()) + float(self.ppms_acquisition_time_var.get())
            sweeps = (len(fields) + 3) * loops * trips      # the pre-scan twice, the fields, the 1ω scan
            least_s = sweeps * ((360.0 / step + 1) * per_point + 360.0 / NEWMARK_SPEED_DEG_S)
        except Exception as error:
            messagebox.showerror('Auto-SHHV', str(error), parent=self.root)
            return
        least_text = self._format_scan_duration(least_s)
        question = ('Auto-SHHV runs four Angle+Field scans one after another, with no further question:\n\n'
                    f'1. 2ω pre-scan at {RTE_AUTO_PRE_FIELD_G} G, stage {RTE_AUTO_PRE_RANGE[0]}° to {RTE_AUTO_PRE_RANGE[1]}° in {step:g}° steps, {current_text} mA RMS. '
                    'The stage angle of the 2ω maximum is taken from it (SR830-1 Y, fit of A cos α + B cos 2α cos α + C cos 2α + D sin 2α + offset; the maximum of A cos α). The pre-scan is then run once more over 360° with that maximum in the middle, and gives the maximum again, more precisely; the field sweeps give it once more for the fit.\n'
                    f'2. 2ω at the fields {rte_outer_values_text(fields, 80)}, {current_text} mA RMS, over 360° with that maximum in the middle.\n'
                    f'3. 1ω at {RTE_AUTO_1W_FIELD_G} G, {current_1w} mA RMS, over the same stage range.\n\n'
                    'Step, Loops, Round trip, Settle s and Acquire s are the start values of this tab (its boxes are not shown). Each scan is saved as a run of its own '
                    '(SHHV_<date>_<time>, the 1ω scan PHE_<date>_<time>), all four and the fit in one new folder AutoSHHV_<date>_<time> inside the folder chosen next, and ends as every scan does: the 6221 and then the magnet supply are zeroed, the stage stays. '
                    + (f'Between the two pre-scans the {self._rte_supply().label} stays at its {RTE_AUTO_PRE_FIELD_G} G current (the 6221 is zeroed). ' if self._rte_supply().lakeshore else '')        # review, 2026-12-19: said whatever the list
                    + (f'Likewise after the second pre-scan the {self._rte_supply().label} stays at its {RTE_AUTO_PRE_FIELD_G} G current, as the field sequence starts at that field (the 6221 is zeroed). '
                       if abs(float(fields[0]) - float(RTE_AUTO_PRE_FIELD_G)) < 1e-9 and self._rte_supply().lakeshore else '')
                    + (f'Likewise after the field sequence the {self._rte_supply().label} stays at its {RTE_AUTO_1W_FIELD_G} G current, '
                       'as the 1ω scan is at that field (the 6221 is zeroed). ' if abs(float(fields[-1]) - float(RTE_AUTO_1W_FIELD_G)) < 1e-9 and self._rte_supply().lakeshore else '') +
                    f'A field whose sweep has a bad point (more than {RTE_AUTO_SPIKE_SIGMAS:g} times the noise and {RTE_AUTO_SPIKE_MIN_V * 1e9:g} nV off its fit) is scanned again after the field sequence, at most {RTE_AUTO_RESCANS} times, in a run of its own; the new sweep replaces the bad one. '
                    'A scan that is stopped, fails, or leaves an output not confirmed at zero ends the workflow, and so does a pre-scan without a clear maximum.\n\n'
                    f'The Newmark stage turns the SAMPLE HOLDER with its wires attached, at {NEWMARK_SPEED_DEG_S:g}°/s, to angles anywhere between '
                    f'-{NEWMARK_CABLE_LIMIT_DEG:g}° and +{NEWMARK_CABLE_LIMIT_DEG:g}° of the stage zero (absolute moves). Can the wires follow?\n\nStart the workflow?')
        warning = (f'Auto-SHHV runs four scans one after another with no further question. The stage turns the SAMPLE HOLDER with its wires attached to angles anywhere between '
                   f'-{NEWMARK_CABLE_LIMIT_DEG:g}° and +{NEWMARK_CABLE_LIMIT_DEG:g}° of the stage zero, the positive side included: can the wires follow?')
        if not self._ask_scan_start('Auto-SHHV', question, f'at least {least_text}', warning, parent=self.root):
            return
        folder = filedialog.askdirectory(parent=self.root, title='Auto-SHHV: folder to make the AutoSHHV_<date>_<time> folder in')
        if not folder:
            return
        # One folder for the workflow (user, 2026-12-19: "make all output of autoSHHV into one AutoSHHV file folder like SHHV pls."):
        # AutoSHHV_<date>_<time> in the chosen folder, holding the three runs' own folders and the fit.
        name = time.strftime('AutoSHHV_%Y%m%d_%H%M%S')
        try:
            folder = next(path for path in (Path(folder) / (name if number == 1 else f'{name}_{number}') for number in range(1, 100)) if not path.exists())
            folder.mkdir(parents=True)
        except (OSError, StopIteration) as error:
            self._rte_dialog('Auto-SHHV: folder', f'Could not create the folder {name} for the workflow; nothing was started: {error!r}')
            return
        folder = str(folder)
        self.thread_log(f'Auto-SHHV: the four runs and the fit are saved in {folder}')
        self.rte_auto_fit_shown = None
        self.rte_auto = dict(hold_field=abs(float(fields[0]) - float(RTE_AUTO_PRE_FIELD_G)) < 1e-9, hold_field_1w=abs(float(fields[-1]) - float(RTE_AUTO_1W_FIELD_G)) < 1e-9, field_held=False, step=0, folder=folder, step_deg=step, fields=fields_text, fields_count=len(fields), current=current_text, current_1w=current_1w,
                             saved=[variable.get() for variable in self._rte_auto_boxes()], launching=False)
        self.rte_auto_data = dict(pre=[], pre2=[], v2w={}, v1w=[], fits=[], rphe_ohm=None)
        self._rte_auto_redraw()
        self.thread_log(f'Auto-SHHV started: 2ω pre-scan at {RTE_AUTO_PRE_FIELD_G} G, then 2ω at {len(fields)} field(s) and 1ω at {RTE_AUTO_1W_FIELD_G} G / {current_1w} mA centred on the 2ω maximum; runs in {folder}')
        self._rte_auto_next()
    def _rte_auto_next(self):
        auto = self.__dict__.get('rte_auto')
        if not auto:
            return
        if self.closing or self.rte_closed or self.__dict__.get('rte_measurement') not in RTE_AUTO_TABS or self.ppms_simple_mode.get() != RTE_AUTO_SCAN:
            self._rte_auto_end('ended: the Auto-SHHV tab or its Angle+Field scan was left')
            return
        if auto['step'] and self._rte_auto_stop_pressed():
            self._rte_auto_end(f"ended: Stop, an OFF button or Stop stage was pressed after scan {self._rte_auto_scan_number(auto)} of {RTE_AUTO_SCAN_COUNT}")
            return
        # The pre-scan is run twice (user, 2026-12-19: "add one more scan in new stage angle in the program to locate it more
        # precisely."; "e.g. for scan from 0 to -360, calculate result to -90 to 270, then scan from -90 to 270 to get a new 2w
        # maximum then start field scan from that new range pls."): step 1 again, over the range its first scan gave.
        again = bool(auto.pop('again', False))
        rescan = auto.pop('rescan_next', None)
        auto['rescan'] = rescan
        auto['rescan_seen'] = set()
        auto['step'] += 0 if again or rescan else 1
        auto['pass'] = 2 if again else 1
        step = auto['step']
        start, stop = RTE_AUTO_PRE_RANGE if step == 1 and not again else (f'{auto["range"][0]:g}', f'{auto["range"][1]:g}')
        fields, current, harmonic = ((RTE_AUTO_PRE_FIELD_G, auto['current'], '2'), (auto['fields'], auto['current'], '2'), (RTE_AUTO_1W_FIELD_G, auto['current_1w'], '1'))[step - 1]
        if rescan:
            fields = ', '.join(f'{value:g}' for _index, value in rescan)
        if step == 2:       # held for the 1ω scan only after the pass that ends at its field
            auto['hold_field_1w'] = abs(float(rte_outer_list_plan(fields)[-1]) - float(RTE_AUTO_1W_FIELD_G)) < 1e-9
        for variable, value in zip(self._rte_auto_boxes(), (start, stop, fields, current, harmonic)):
            variable.set(value)
        auto['share'] = 0.0
        self._rte_auto_show()
        auto['launching'] = True
        try:
            self.start_ppms_field_scan()
        except Exception as error:
            auto['launching'] = False
            self._rte_auto_end(f'ended: scan {self._rte_auto_scan_number(auto)} of {RTE_AUTO_SCAN_COUNT} was not started ({error})')
            raise
        finally:
            auto['launching'] = False
        self._rte_auto_watch(step)
    def _rte_auto_watch(self, step):
        auto = self.__dict__.get('rte_auto')
        if auto and auto['step'] == step and self.ppms_field_scan_running:
            auto['field_held'] = False       # the scan has the supply now, and zeroes it at its end
        if not auto or auto['step'] != step or self.ppms_field_scan_running:
            return
        if self.__dict__.get('rte_stage_prompt_open', False):
            self._rte_auto_zero_held(auto)      # a question about the stage waits for an answer: not at field (its stop mark then ends the workflow)
        if self.ppms_environment_busy or self.__dict__.get('rte_stage_prompt_open', False):
            self.root.after(RTE_AUTO_WATCH_MS, lambda: self._rte_auto_watch(step))
            return
        self._rte_auto_end(f"ended: scan {self._rte_auto_scan_number(auto)} of {auto.get('count', RTE_AUTO_SCAN_COUNT)} was not started")
    def _rte_auto_scan_ended(self, outcome, results):
        auto = self.__dict__.get('rte_auto')
        if not auto:
            return
        step = auto['step']
        auto['field_held'] = (results or {}).get('kepco') == RTE_AUTO_FIELD_HELD        # every end of the workflow from here zeroes it (_rte_auto_end)
        if self._rte_auto_stop_pressed():
            self._rte_auto_end(f'ended: Stop, an OFF button or Stop stage was pressed in scan {self._rte_auto_scan_number(auto)} of ' + str(auto.get('count', RTE_AUTO_SCAN_COUNT)))
            return
        if outcome != 'completed' or not results or 'FAILED' in ' '.join(map(str, results.values())):
            self._rte_auto_end(f"ended: scan {self._rte_auto_scan_number(auto)} of {auto.get('count', RTE_AUTO_SCAN_COUNT)} {outcome}" + ('' if outcome != 'completed' else ', an output was not confirmed at zero'))
            return
        if auto.get('kind') == 'switch':
            self._rte_asw_scan_ended(auto)
            return
        if step == 1:
            try:
                key = f"sr830_{self._ppms_sr830_address(self.ppms_instrument_controllers['830_a'].resource_name)}_y_v"       # 2ω is in Y (B23B, 2026-12-18: Y 1.3-1.95 µV, X 0.1 µV)
                rows = self.ppms_field_scan_rows
                fit = rte_auto_maximum([row.get('stage_angle_deg') if isinstance(row.get('stage_angle_deg'), (int, float)) else row.get('stage_target_deg') for row in rows], [row.get(key) for row in rows])
                second = auto.get('pass') == 2
                if second:
                    fit = dict(fit, first_scan_angle_deg=auto['fit']['angle_deg'])
                auto.update(fit=fit, range=rte_auto_range(fit['angle_deg'], auto['step_deg']), again=not second, **{'second_pre_scan_folder' if second else 'pre_scan_folder': str(self.__dict__.get('rte_run_folder') or '')})
            except Exception as error:
                self._rte_auto_end(f"ended: no 2ω maximum from the {'second ' if auto.get('pass') == 2 else ''}pre-scan ({error})", dialog=True)
                return
            low, high, centre = auto['range']
            self.thread_log(f"Auto-SHHV: {'second pre-scan, ' if second else ''}2ω maximum at stage {fit['angle_deg']:.2f}° (amplitude {fit['amplitude_v'] * 1e6:.4g} µV, residual {fit['residual_rms_v'] * 1e6:.3g} µV rms, {fit['points']} points); "
                            f'the next scans run from {low:g}° to {high:g}°, centred on {centre:g}°'
                            + (f"; the first pre-scan gave {fit['first_scan_angle_deg']:.2f}°" + (' (MORE THAN 45° AWAY: check the two pre-scans)' if abs((fit['angle_deg'] - fit['first_scan_angle_deg'] + 180.0) % 360.0 - 180.0) > RTE_AUTO_SHIFT_MAX_DEG else '') if second else ''))
        try:
            if step == 1:
                self.rte_auto_data['maximum_deg'], self.rte_auto_data['stage_range'] = auto['fit']['angle_deg'], tuple(auto['range'][:2])
                if self._rte_auto_alpha0_warning():
                    self.thread_log(f'Auto-SHHV: {self._rte_auto_alpha0_warning()}')
            if step == 2:
                self._rte_auto_fit_fields()
                self._rte_auto_find_rescan(auto)
                self.thread_log(f"Auto-SHHV: the field sweeps put the 2ω maximum {self.rte_auto_data.get('shift_deg', 0.0):+.2f}° of α' from the pre-scan's; the fit counts α = -stage - α0 with α0 = {self._rte_auto_alpha0():g}° (the decks' fit)")
            if step >= len(RTE_AUTO_STEPS):
                self._rte_auto_fit_rphe()
                self._rte_auto_redraw()
                if self._rte_auto_alpha0_warning():
                    self.thread_log(f'Auto-SHHV: {self._rte_auto_alpha0_warning()}')
                self._rte_auto_save_fit(auto['folder'])
            else:
                self._rte_auto_redraw()
                self._rte_auto_show()
        except Exception as error:      # review, 2026-12-19: the workflow must end, or the tab stays locked on a dead Stop button
            self.thread_log(f'Auto-SHHV: error after scan {step} ({error!r})')
            self._rte_auto_end(f'ended: an error after scan {self._rte_auto_scan_number(auto)} of {RTE_AUTO_SCAN_COUNT} ({error}); the scans run so far are saved')
            return
        if step >= len(RTE_AUTO_STEPS):
            self._rte_auto_end('completed')
            return
        self.root.after(RTE_AUTO_GAP_MS, self._rte_auto_next)
    def _rte_auto_end(self, text, dialog=False):
        auto = self.__dict__.get('rte_auto')
        if not auto:
            return
        if auto.get('kind') == 'switch':
            self._rte_asw_end(text, dialog)
            return
        try:
            self._rte_auto_zero_held(auto)      # first, whatever the rest does
            self._rte_auto_show(text)
        finally:
            self.rte_auto = None
        if self.__dict__.get('rte_measurement') in RTE_AUTO_TABS and self.ppms_simple_mode.get() == RTE_AUTO_SCAN:
            for variable, value in zip(self._rte_auto_boxes(), auto['saved']):
                variable.set(value)
            if text == 'completed' and not self.closing and not self.rte_closed:
                self._ppms_apply_selected_harmonic('830_a')     # SR830-1 back on the harmonic its box shows (the 1ω scan left it on 1)
        self.thread_log(f'Auto-SHHV {text}')
        self._update_ppms_control_ui()
        if dialog and not self.closing and not self.rte_closed:
            self._rte_dialog('Auto-SHHV', f'The workflow {text}.\n\nThe pre-scan is saved; the other scans were not run.')
    # ---- Auto-Switch-IP-FF and Auto-Switch-OOP-FF (see RTE_ASW_FLOWS below) ------------------------------------------------
    def _rte_asw(self, tab=None):
        # A tab's own controls, plots, results and kept results: of the workflow that runs, else of the tab shown.
        return (self.__dict__.get('rte_asw_tabs') or {}).get(tab or (self.__dict__.get('rte_auto') or {}).get('tab') or self.__dict__.get('rte_measurement'))
    def _rte_asw_build(self):
        self.rte_asw_tabs = {}
        for tab in RTE_ASW_TABS:
            self.rte_asw_tabs[tab] = self._rte_asw_build_tab(tab, RTE_ASW_FLOWS[tab])
            self._rte_asw_show(tab=tab)
        self._rte_auto_show_controls()
    def _rte_asw_build_tab(self, tab, flow):
        made = self._rte_workflow_controls(tab, flow['shown'], step_gap=12, value_chars=7, detail_chars=flow['detail_chars'])
        own = RteAswTab()
        own.tab, own.flow, own.data, own.kept = tab, flow, None, None
        own.panel, own.button, own.bar, own.now, own.stage_stop_button = (made[name] for name in ('panel', 'button', 'bar', 'now', 'stage_stop'))
        own.value_vars, own.detail_vars, own.value_labels, top = made['values'], made['details'], made['value_labels'], made['boxes']
        point = ttk.Label(made['status'], width=1, wraplength=0)
        point.grid(row=3, column=0, columnspan=len(flow['shown']), sticky='ew', pady=(4, 0))
        show_trimmed(point, self.ppms_field_scan_status_var)
        own.boxes = {key: tk.StringVar(value=value) for key, value in flow['defaults'].items()}
        for index, (key, text, unit) in enumerate(flow['boxes']):
            row, column = divmod(index, 3)
            rte_subscript_label(top, text).grid(row=row, column=3 * column, padx=(8 if column else 2, 2), pady=1, sticky='e')
            ttk.Entry(top, textvariable=own.boxes[key], width=11 if key in ('pulses', 'assist') else 7).grid(row=row, column=3 * column + 1, sticky='w')
            ttk.Label(top, text=unit).grid(row=row, column=3 * column + 2, columnspan=6 if key == 'assist' else 1, padx=(2, 0), sticky='w')
        again = ttk.Frame(made['side'])
        again.grid(row=2, column=0, sticky='w', pady=(4, 0))
        own.repeat_button = ttk.Button(again, text='Repeat switch', width=14, style='Inline.TButton', command=lambda: self._rte_asw_start(repeat='switch'))
        own.load_button = ttk.Button(again, text=f"Load {flow['found']}", width=14, style='Inline.TButton', command=self._rte_asw_load)
        # Which of the two pulse scans run, in Start scan and in Repeat switch (user, 2026-12-23: "split switch to switch-4 and
        # switch-5 two selections pls."); neither: the scans before them only.
        own.switch_vars = {step: tk.BooleanVar(value=True) for step in rte_asw_switch_steps(flow)}
        # The line above it (user, 2026-12-24: "add a line on the top of repeat switch: repeat SSE, give SSE-2 and SSE-3 two
        # selections pls."): its ticks are for Repeat SSE only, as Start scan needs both sweeps to tell H ∥ I from H ⊥ I.
        # AHE-2 and Repeat AHE in the same place of the out-of-plane tabs (user, 2026-12-28: "change this to AHE-2 pls."; before, the tick
        # OOP/IP-1 there left the angle scan out: Start scan now always runs it).
        own.sse_vars, sweep = {step: tk.BooleanVar(value=True) for step in rte_asw_sse_steps(flow)}, rte_asw_sweep_name(flow)
        own.sse_button = ttk.Button(again, text=f'Repeat {sweep}', width=14, style='Inline.TButton', command=lambda: self._rte_asw_start(repeat='sse'))
        for row, (name, variables, buttons) in enumerate(((sweep, own.sse_vars, (own.sse_button,)), ('Switch', own.switch_vars, (own.repeat_button, own.load_button)))):
            ticks = [ttk.Checkbutton(again, text=f'{name}-{step}', variable=variable) for step, variable in variables.items()]
            for column, button in enumerate((*ticks, *buttons)):
                button.grid(row=row, column=column, padx=2, pady=(0, 2 * (name == sweep)), sticky='w')
        own.kept_text = tk.StringVar(value=rte_asw_kept_line(flow, None))
        kept = ttk.Label(made['side'], width=1, wraplength=0, foreground=RTE_AUTO_GREY)
        kept.grid(row=3, column=0, sticky='ew', padx=2)
        show_trimmed(kept, own.kept_text)
        if isinstance(own.boxes['max_ma'], tk.Variable):
            own.boxes['max_ma'].trace_add('write', lambda *_: self._rte_asw_max_typed(own))
        frame = ttk.Frame(self.ppms_plot_frame)
        own.canvases, titles = [], (*flow['plot_titles'], 'Results')
        columns = 3 if len(titles) > 4 else 2
        for index, title in enumerate(titles):
            box = ttk.LabelFrame(frame, text=title, padding=2)
            if isinstance(box, tk.Widget):
                box.configure(labelwidget=rte_subscript_label(box, title, 'TLabelframe.Label', level=True))
            box.grid(row=index // columns, column=index % columns, sticky='nsew')
            box.rowconfigure(0, weight=1)
            box.columnconfigure(0, weight=1)
            canvas = tk.Canvas(box, height=PPMS_PLOT_ROW_MIN_HEIGHT_PX, width=300, background='white', highlightthickness=0)
            canvas.ppms_compact_plot = True
            canvas.grid(row=0, column=0, sticky='nsew')
            canvas.bind('<Configure>', lambda event, number=index + 1: self._rte_asw_redraw(number))
            own.canvases.append(canvas)
        for row in (0, 1):
            frame.rowconfigure(row, weight=1, uniform='rte_asw_plots')
        for column in range(columns):
            frame.columnconfigure(column, weight=1, uniform='rte_asw_plots')
        own.plot_frame = frame
        return own
    @staticmethod
    def _rte_asw_max_typed(own):
        # User, 2026-12-23: "add a max pulse input in auto-switch-IP-FF".  It fills Pulses ± (in the loop's steps, up to it) and
        # Loop ±, which can still be typed; no pulse above it is accepted at Start.
        pulses = rte_asw_pulses_to(*(own.boxes[key].get() for key in ('max_ma', 'loop_step')))
        if pulses:
            own.boxes['pulses'].set(', '.join(f'{value:g}' for value in pulses))
            own.boxes['loop_max'].set(f'{pulses[-1]:g}')
    def _rte_asw_layout(self) -> bool:
        shown = self.__dict__.get('rte_measurement')
        return any([self._rte_workflow_plots(own.plot_frame, tab == shown, self._rte_asw_redraw) for tab, own in (self.__dict__.get('rte_asw_tabs') or {}).items()])
    def _rte_asw_redraw(self, only=None):
        own = (self.__dict__.get('rte_asw_tabs') or {}).get(self.__dict__.get('rte_measurement'))
        for number, canvas in enumerate(own.canvases if own else (), 1):
            if only is None or number == only:
                rte_asw_draw(canvas, own.flow, number, own.data or {}, self._draw_plot_grid)
    def _rte_asw_plan(self, own) -> dict:
        tab, flow = own.tab, own.flow
        texts = {key: str(variable.get()).strip() for key, variable in own.boxes.items()}
        numbers = {}
        for key, text, unit in flow['boxes']:
            if key in ('pulses', 'assist'):
                continue
            name = f"{text.rstrip(':')} ({unit})"
            try:
                value = float(texts[key])
            except ValueError:
                value = float('nan')
            if key == 'stage':
                if not abs(value) <= NEWMARK_CABLE_LIMIT_DEG:       # not a number: refused too
                    raise ValueError(f'{tab}: {name} must be a stage angle within ±{NEWMARK_CABLE_LIMIT_DEG:g}° of the stage zero ("{texts[key]}" typed)')
            elif not (math.isfinite(value) and value > 0.0):
                raise ValueError(f'{tab}: {name} must be a number above 0 ("{texts[key]}" typed)')
            if key == 'delay_s' and value > RTE_ASW_MAX_DELAY_S:
                raise ValueError(f'{tab}: {name} must be at most {RTE_ASW_MAX_DELAY_S:g} s ({value:g} typed): it is waited before every read')
            if unit == 'mA' and key.startswith('i_') and math.sqrt(2.0) * value * 1e-3 > K6221_MAX_ABS_CURRENT_A:
                raise ValueError(f'{tab}: {name} = {value:g} mA RMS is above the 6221 limit ({K6221_MAX_ABS_CURRENT_A * 1000 / math.sqrt(2.0):.1f} mA RMS)')
            numbers[key] = value
        pulses = rte_pulse_list(texts['pulses'], 'Pulses ±', 'pulse amplitudes', 'mA', flow['defaults']['pulses'])
        if min(pulses) <= 0.0:
            raise ValueError(f'{tab}: Pulses ± takes amplitudes above 0 mA (each is sent as + and then -); {min(pulses):g} mA is not')
        if len(pulses) > RTE_ASW_MAX_PULSES:
            raise ValueError(f'{tab}: at most {RTE_ASW_MAX_PULSES} pulse amplitudes ({len(pulses)} typed)')
        assist = rte_pulse_list(texts['assist'], 'Assist field', 'fields', 'G', flow['defaults']['assist']) if 'assist' in texts else ()
        if len(assist) > RTE_ASW_MAX_ASSIST:
            raise ValueError(f'{tab}: at most {RTE_ASW_MAX_ASSIST} assist fields ({len(assist)} typed)')
        reach = max(map(abs, assist), default=-RTE_ASW_MAX_ZERO_G) + RTE_ASW_MAX_ZERO_G      # the real zero field, not known yet, is added to them
        if reach > RTE_OUTER_FIELD_MAX_G:
            raise ValueError(f'{tab}: Assist field must stay within ±{RTE_OUTER_FIELD_MAX_G - RTE_ASW_MAX_ZERO_G:g} G')
        if numbers['loop_step'] > numbers['loop_max']:
            raise ValueError(f'{tab}: the loop step must not be larger than Loop ±')
        for value in (*pulses, numbers['loop_max']):
            Keithley6221Controller._validate(value * 1e-3, numbers['pulse_us'] * 1e-6, float(self.ppms_transport_compliance_var.get()), 1)
        for name, value in (('Pulses ±', max(pulses)), ('Loop ±', numbers['loop_max'])):
            if value > numbers['max_ma']:
                raise ValueError(f"{tab}: {name} goes to {value:g} mA, above Max pulse ({numbers['max_ma']:g} mA)")
        loop = [value for _loop, _point, value in rte_scan_plan(SWITCH_LOOP_SCAN_MODE, numbers['loop_max'], -numbers['loop_max'], numbers['loop_step'], 1, True)]
        if numbers['preset_g'] > RTE_OUTER_FIELD_MAX_G:
            raise ValueError(f"{tab}: Field ± must stay within {RTE_OUTER_FIELD_MAX_G:g} G; {numbers['preset_g']:g} G is outside")
        twice = [key for key in self._ppms_selected_lockins()[0] if key in PPMS_SR830_KEYS and key != '830_a' and len(self._rte_harmonic_orders(key)) > 1]
        if twice:       # each harmonic is a pass over the whole scan, its pulses included
            raise ValueError(f'{tab}: choose one harmonic for the other SR830: every scan, and every pulse, would be run once for each of its harmonics')
        supply = self._rte_supply()
        for value in (numbers['preset_g'], -numbers['preset_g'], reach, -reach, *([float(flow['angle_field_g'])] if 'angle_field_g' in flow else ())):
            self._field_setting_inputs(value, self.rte_field_tolerance.get(), supply)
        return dict(numbers, pulses=pulses, assist=assist, find_normal='normal' in flow['roles'], switch=tuple(step for step, variable in own.switch_vars.items() if variable.get()), loop_points=len(loop), loop_pulses=sum(abs(value) > 1e-9 for value in loop), texts=texts, compliance_v=float(self.ppms_transport_compliance_var.get()), tolerance_g=float(self.rte_field_tolerance.get()), frequency_hz=float(self.ppms_transport_frequency_var.get()))
    @staticmethod
    def _rte_asw_keep(own, kept):
        own.kept = kept
        own.kept_text.set(rte_asw_kept_line(own.flow, kept))
    def _rte_asw_forget(self, why):
        # Another stage zero or other pads: a pulse at the kept angle, or its share of the kept ΔV, would be wrong.
        dropped = [own for own in (self.__dict__.get('rte_asw_tabs') or {}).values() if own.kept]
        for own in dropped:
            self._rte_asw_keep(own, None)
            self.thread_log(f"{own.tab}: {why}: the kept {own.flow['found']} results are dropped (Load {own.flow['found']} takes them back from the summary)")
        if dropped:
            self._update_ppms_control_ui()
    def _rte_asw_load(self):
        # User, 2026-12-23: "when do step 1 and 2, the data can be saved, then I can repeat step 3 to find the best condition for
        # switching."  The program keeps them itself while it is open; this takes them back from an earlier run's summary.
        own = self._rte_asw()
        if own is None or self.ppms_field_scan_running or self.__dict__.get('rte_auto'):
            return
        flow = own.flow
        path = filedialog.askopenfilename(parent=self.root, title=f"{own.tab}: the summary of an earlier run (its {flow['found']} results)", filetypes=[(f'{own.tab} summary', f"{flow['folder'].split('-')[0]}{'' if 'assist' in own.boxes else '*'}_summary_*.json"), ('JSON', '*.json')])
        if not path:
            return
        try:
            kept = rte_asw_kept_from(own.tab, flow, json.loads(Path(path).read_text(encoding='utf-8')), Path(path).parent)
        except (OSError, ValueError, TypeError, AttributeError, KeyError) as error:
            messagebox.showerror(own.tab, f'{Path(path).name} cannot be used: {error}', parent=self.root)
            return
        self._rte_asw_keep(own, kept)
        if 'stage' in own.boxes:
            own.boxes['stage'].set(f"{kept['angles']['stage_deg']:g}")
        own.data = rte_asw_new_data(flow, {key: kept[key] for key in flow['currents']}, kept)
        self._rte_asw_redraw()
        self.thread_log(f'{own.tab}: {own.kept_text.get()}, loaded from {path}')
        self._update_ppms_control_ui()
    def _rte_asw_new_folder(self, own):
        first = own.flow['folder']
        folder = filedialog.askdirectory(parent=self.root, title=f'{own.tab}: folder to make the {first}_<date>_<time> folder in')
        if not folder:
            return None
        name = time.strftime(f'{first}_%Y%m%d_%H%M%S')
        try:
            folder = next(path for path in (Path(folder) / (name if number == 1 else f'{name}_{number}') for number in range(1, 100)) if not path.exists())
            folder.mkdir(parents=True)
        except (OSError, StopIteration) as error:
            self._rte_dialog(f'{own.tab}: folder', f'Could not create the folder {name} for the workflow; nothing was started: {error!r}')
            return None
        return folder
    def _rte_asw_start(self, repeat=''):
        # repeat: 'switch', the ticked ones of the two pulse scans only, from the kept results of the scans before them; 'sse', the
        # ticked ones of the two SSE sweeps only, at the kept PHE's angles, or the AHE at the kept angle: no pulse.
        own = self._rte_asw(self.__dict__.get('rte_measurement'))
        tab, flow, found = own.tab, own.flow, own.flow['found']
        kept = own.kept if repeat else None
        pulsed, looped = rte_asw_switch_steps(flow)
        try:
            self._require_ppms_control_ready()
            if self.ppms_field_scan_running or self.__dict__.get('rte_auto'):
                raise RuntimeError('A scan is running')
            supply, stage = self._rte_supply(), self.rte_controllers['newmark']
            for connected, name in ((supply.connected, supply.label), (self.rte_controllers['gauss'].connected, 'LS475'), (stage.connected, stage.label)):
                if not connected:
                    raise ValueError(f'{tab}: connect the {name} first')
            if '830_a' not in self._ppms_selected_lockins()[0]:
                raise ValueError(f"{tab} reads SR830-1 ({flow['reads']}): connect it and tick its Measure box")
            plan = self._rte_asw_plan(own)
            if supply.lakeshore and supply.lakeshore_controller.arm_problem:        # before the stage turns, not after
                raise ValueError(f'{tab}: the {supply.label} is not armed: {supply.lakeshore_controller.arm_problem}')
            for role, limits in flow['ranges'].items():
                if role not in RTE_ASW_ANGLE_ROLES and max(abs(float(value)) for value in limits[:2]) > supply.max_current_a():
                    raise ValueError(f"{tab}: the {flow['shown'][flow['roles'].index(role)]} scan goes to {limits[1]} A, more than the {supply.label}'s ±{supply.max_current_a():g} A")
            if repeat == 'sse':
                plan = self._rte_asw_sse_plan(own, plan)
            elif repeat:
                if not plan['switch']:
                    raise ValueError(f'{tab}: tick Switch-{pulsed}, Switch-{looped} or both: Repeat switch runs the ticked ones')
                if not kept or 'zero_field_g' not in kept:
                    raise ValueError(f"{tab}: no {found.replace('/', ' and ')} results are kept: run Start scan once, or load an earlier run with Load {found}")
                key = flow['read_current']
                if abs(plan[key] - kept[key]) > 1e-9:
                    raise ValueError(f"{tab}: the kept ΔV was measured with {kept[key]:g} mA RMS, and {flow['read_current_name']} is {plan[key]:g} mA: the switched part would be wrong. Type {kept[key]:g} in {flow['read_current_name']}, or run Start scan with the new current")
                if kept.get('frequency_hz') is not None and abs(plan['frequency_hz'] - kept['frequency_hz']) > 1e-6:
                    raise ValueError(f"{tab}: the kept ΔV was measured at {kept['frequency_hz']:g} Hz, and Frequency Hz is {plan['frequency_hz']:g}: set it back, or run Start scan at the new one")
                if 'stage' in plan and abs(plan['stage'] - kept['angles']['stage_deg']) > 1e-9:
                    raise ValueError(f"{tab}: the kept ΔV and real zero field were measured with the stage at {kept['angles']['stage_deg']:g}°, and the box says {plan['stage']:g}°: set it back, or run Start scan at the new angle")
                currents = {key: kept[key] for key in flow['currents']}
                plan = dict(plan, **currents, find_normal=bool(kept.get('normal')), texts=dict(plan['texts'], **{key: f'{value:g}' for key, value in currents.items()}))
            scans = plan['sse'] if repeat == 'sse' else (() if repeat else tuple(range(1, pulsed))) + plan['switch']
            seconds = [value if step in scans else 0.0 for step, value in enumerate(rte_asw_seconds(flow, plan), 1)]
        except Exception as error:
            messagebox.showerror(tab, str(error), parent=self.root)
            return
        pulses = ', '.join(f'{value:g}' for value in plan['pulses'])
        largest = max([0.0, *(plan['pulses'] if pulsed in scans else ()), *([plan['loop_max']] if looped in scans else ())])
        named = ' and '.join(f'Switch-{step}' for step in plan['switch'])
        assist, each = plan['assist'], len(plan['assist']) or 1
        fields = rte_asw_fields_text(assist)
        count = each * ((2 * len(plan['pulses']) if pulsed in scans else 0) + (plan['loop_pulses'] if looped in scans else 0))
        how_many = f"{count} pulses in all" + (f", with the field set to ±{plan['preset_g']:g} G{' out of the plane' * bool(assist)} between them" if pulsed in scans else '') + f"; read {plan['delay_s']:g} s after each (at least {SWITCH_READ_SETTLE_TAUS:g} lock-in time constants) with {plan[flow['read_current']]:g} mA RMS"
        place, wide = flow['pulse_place'], f"±{plan['tolerance_g']:g} G"
        said = {pulsed: f"{pulsed}. Switch {place}: for each pulse amplitude {pulses} mA, in this order: ±{plan['preset_g']:g} G (its sign alternates, + first), read; +pulse, read; -pulse, read. All pulses are sent and all reads made at the real zero field.\n",
                looped: f"{looped}. Switch loop {place} and the real zero field: pulses from +{plan['loop_max']:g} mA to -{plan['loop_max']:g} mA and back in {plan['loop_step']:g} mA steps, each read.\n"}
        if assist:
            said = {pulsed: f"{pulsed}. Switch in the assist fields {fields} G from the real zero field, one after another: for each pulse amplitude {pulses} mA, in this order: ±{plan['preset_g']:g} G with the stage at the AHE's angle (its sign alternates, + first), read; the stage 90° further, so that the field is in the plane, +pulse in the assist field, read; -pulse in the assist field, read. All reads are made at the real zero field, the assist field off.\n",
                    looped: f"{looped}. Switch loop {place}, one in each assist field ({fields} G from the real zero field): pulses from +{plan['loop_max']:g} mA to -{plan['loop_max']:g} mA and back in {plan['loop_step']:g} mA steps, each read in the field.\n"}
        where = f'{place}, in the assist fields {fields} G from the real zero field' if assist else f'{place} and the real zero field'
        switching = ''.join(said[step] for step in plan['switch']) + (f"\nOne pulse of {plan['pulse_us']:g} µs per write, 6221 compliance {plan['compliance_v']:g} V, {plan[flow['read_current']]:g} mA RMS at {plan['frequency_hz']:g} Hz for the reads; " if plan['switch'] else f'\nNo pulse is sent: neither Switch-{pulsed} nor Switch-{looped} is ticked; ')
        first_scans, turns, no_pulse, prefixes = self._rte_asw_said_first(flow, plan, supply)
        quarters = f"{len(plan['pulses']) * each} times there and back" if pulsed in scans else 'once'
        turns += f', and for the pulses to 90° from there ({quarters}),' * bool(assist and plan['switch'])
        full = (f'{tab} runs {len(scans)} scans one after another, with no further question:\n\n' + first_scans + switching
                    + f"each field within {wide} on the LS475 (Set field's Tol. box). Each scan is saved as a run of its own ({prefixes}), all in one new folder {flow['folder']}_<date>_<time> inside the folder chosen next, "
                    f'with a summary, and ends as every scan does: the 6221 and then the {supply.label} are zeroed. A scan that is stopped, fails, or leaves an output not confirmed at zero ends the workflow; so does {no_pulse}: no pulse is sent then.\n\n'
                    f'The Newmark stage turns the SAMPLE HOLDER with its wires attached, at {NEWMARK_SPEED_DEG_S:g}°/s, {turns} of the stage zero. Can the wires follow?\n\nStart the workflow?')
        full_warning = (f"{tab} runs {len(scans)} scan{'s' * (len(scans) > 1)}{' one after another' * (len(scans) > 1)} with no further question. " + (f"The AHE scan takes the {supply.label} to ±{flow['ranges']['ahe'][1]} A. " if 'ahe' in flow['roles'] else '') + (f"{named} send{'s' if len(plan['switch']) == 1 else ''} 6221 PULSES up to ±{largest:g} mA, {plan['pulse_us']:g} µs, compliance {plan['compliance_v']:g} V, into the sample {where} ({wide}), {how_many}: can it take them? " if named else '')
                   + f'The stage turns the SAMPLE HOLDER with its wires attached {turns} of the stage zero: can the wires follow?')
        again = again_warning = ''
        if repeat == 'sse':
            sweep, limits = rte_asw_sweep_name(flow), flow['ranges'][flow['roles'][scans[0] - 1]]
            named = ' and '.join(f'{sweep}-{step}' for step in scans)
            stages = ' and then '.join(f"{kept['angles'].get(flow['roles'][step - 1] + '_deg', kept['angles'].get('stage_deg')):g}°" for step in scans)
            again = again_warning = (f"Repeat {sweep} runs {named} with no further question, {supply.label} {limits[0]} A to {limits[1]} A and back, read with {plan[flow['read_current']]:g} mA RMS; no pulse is sent. "
                                     f"The stage turns the SAMPLE HOLDER with its wires attached to {stages} of the stage zero: can the wires follow? Are the sample, its wiring and the stage zero the same as in {kept['name']}?")
        elif repeat:
            angle = rte_asw_pulse_angle(kept['angles'])
            at = f"{flow['angle_name']} {angle:g}°"
            pulse_at, turned = f"{at} and {kept['zero_field_g']:g} G", f'{angle:g}°'
            if assist:
                in_plane = rte_asw_switch_angle(flow, kept['angles'])
                pulse_at, turned = f'stage {in_plane:g}°, the field in the plane, in the assist fields {fields} G from the real zero field', f'{in_plane:g}°' + f' and {angle:g}° ({quarters})' * (pulsed in scans)
            again = (f"Repeat switch runs {named} again, with no further question, from the {found.replace('/', ' and ')} results of {kept['name']}: {at}, real zero field {kept['zero_field_g']:g} G, ΔV {kept['delta_v'] * 1e6:+.3f} µV. "
                 'They hold only while the sample, its wiring and the stage zero are the same as then.\n\n' + switching
                 + f'each field within {wide}. The runs and a new summary are saved in {kept["folder"]}. As every scan does, each ends with the 6221 and then the {supply.label} zeroed; a scan that is stopped, fails, or leaves an output not confirmed at zero ends the workflow.\n\n'
                 f"The Newmark stage turns the SAMPLE HOLDER with its wires attached, at {NEWMARK_SPEED_DEG_S:g}°/s, to {turned} of the stage zero. Can the wires follow?\n\nStart?")
            again_warning = (f"Repeat switch runs {named} with no further question. The stage turns the SAMPLE HOLDER with its wires attached to {turned} of the stage zero: can the wires follow? PULSES up to ±{largest:g} mA, {plan['pulse_us']:g} µs, compliance {plan['compliance_v']:g} V, into the sample at {pulse_at} ({wide}), {how_many}: can it take them? "
                         'Are the sample, its wiring and the stage zero the same as in that run?')
        if not self._ask_scan_start(tab, again if repeat else full, f'at least {self._format_scan_duration(sum(seconds))}', again_warning if repeat else full_warning, parent=self.root):
            return
        folder = Path(kept['folder']) if repeat and Path(kept['folder']).is_dir() else self._rte_asw_new_folder(own)
        if folder is None:
            return
        if repeat:
            kept['folder'] = str(folder)
        stamp = time.strftime('%Y%m%d_%H%M%S') if repeat else folder.name.replace(f"{flow['folder']}_", '', 1)
        summary = next(path for path in (folder / f"{flow['folder']}_summary_{stamp}{'' if number == 1 else f'_{number}'}.json" for number in range(1, 1000)) if not path.exists())     # never over another run's
        self.rte_auto = dict(kind='switch', tab=tab, flow=flow, count=len(flow['roles']), scans=scans, step=scans[0] - 1, folder=str(folder), plan=plan, seconds=seconds, share=0.0, launching=False,
                             saved=(self.ppms_simple_mode.get(), self._rte_tab_snapshot()), summary=str(summary))
        own.data = rte_asw_new_data(flow, plan, kept)
        if repeat == 'sse':
            own.data.update({flow['roles'][step - 1]: [] for step in scans}, angles={key: value for key, value in kept['angles'].items() if key not in ('parallel_deg', 'perpendicular_deg')}, sweeps=None, earlier=[])
            self.rte_auto.update(angles=dict(own.data['angles']), repeat_of=kept['name'])
        elif repeat:
            zero = kept['zero_field_g']
            self.rte_auto.update(angles=dict(kept['angles']), zero_field_g=zero, delta_v=kept['delta_v'], states=rte_asw_states(plan, rte_asw_pulse_angle(kept['angles']), zero, rte_asw_switch_angle(flow, kept['angles'])), repeat_of=kept['name'])
        else:
            self._rte_asw_keep(own, None)
        self._rte_asw_redraw()
        self.thread_log(f"{tab}, Repeat {rte_asw_sweep_name(flow)}: {named} at the kept {'angle' if 'stage' in plan else 'PHE angles'} of {kept['name']}; runs in {folder}" if repeat == 'sse' else (f"{tab}, Repeat switch: from the {found.replace('/', ' and ')} of {kept['name']}, " if repeat else f"{tab} started: {flow['first_scans']}, ")
                        + ', '.join({pulsed: f"Switch ({pulses} mA after ±{plan['preset_g']:g} G)", looped: f"Switch loop (±{plan['loop_max']:g} mA)"}[step] for step in plan['switch']) + f' in the assist fields {fields} G from the real zero field' * bool(assist and plan['switch']) + f'; runs in {folder}')
        self._rte_asw_next()
    @staticmethod
    def _rte_asw_sse_plan(own, plan) -> dict:
        # Repeat SSE's plan: no pulse; a sweep that is not taken again must have been read as the new one will be.
        tab, roles, kept, steps = own.tab, own.flow['roles'], own.kept, tuple(step for step, variable in own.sse_vars.items() if variable.get())
        if 'ahe' in roles:      # one sweep, taken anew at the kept angle: any read current
            if not kept:
                raise ValueError(f'{tab}: no angle is kept: run Start scan once, or load an earlier run with Load AHE')
            if not steps:
                raise ValueError(f'{tab}: tick AHE-2: Repeat AHE runs it')
            if abs(plan['stage'] - kept['angles']['stage_deg']) > 1e-9:
                raise ValueError(f"{tab}: the kept angle is stage {kept['angles']['stage_deg']:g}°, and the H ⊥ film box says {plan['stage']:g}°: set it back, or run Start scan")
            return dict(plan, sse=steps, switch=(), find_normal=bool(kept.get('normal')))
        if not kept:
            raise ValueError(f'{tab}: no PHE is kept, so the two angles are not known: run Start scan once, or load an earlier run with Load PHE/SSE')
        if not steps:
            raise ValueError(f"{tab}: tick {' or '.join(f'SSE-{step}' for step in own.sse_vars)}, or both: Repeat SSE runs the ticked ones")
        for step in own.sse_vars:
            if step in steps:
                continue
            if not kept[roles[step - 1]]:
                raise ValueError(f'{tab}: tick SSE-{step} too: it is not measured yet, and both sweeps are needed to tell H ∥ I from H ⊥ I')
            if kept.get('frequency_hz') is None:
                raise ValueError(f'{tab}: tick SSE-{step} too: the frequency of the kept one is not known')
            for key, name, unit in (('i_2w', 'I_2ω', 'mA RMS'), ('frequency_hz', 'Frequency Hz', 'Hz')):
                if abs(plan[key] - kept[key]) > 1e-6:
                    raise ValueError(f'{tab}: the kept SSE-{step} was measured with {kept[key]:g} {unit}, and {name} is {plan[key]:g}: set it back, or tick SSE-{step} too')
        return dict(plan, sse=steps, switch=(), i_phe=kept['i_phe'], texts=dict(plan['texts'], i_phe=f"{kept['i_phe']:g}"))
    @staticmethod
    def _rte_asw_said_first(flow, plan, supply):
        # The question's words for the scans before the pulses, where the stage turns, what keeps the pulses back, the runs' names.
        low, high, _step = flow['ranges'][flow['roles'][1]]
        if 'ahe' in flow['roles']:
            turned = flow['ranges']['normal']
            place = f'the H ⊥ film angle found (the one nearest to {plan["stage"]:g}°, on the same side of the film)'
            return (f"1. OOP/IP angle: 1ω at {flow['angle_field_g']} G, {plan['i_ahe']:g} mA RMS, stage {turned[0]}° to {turned[1]}° in {turned[2]}° steps. The stage angles where the field is out of the plane (H ⊥ film) and in the plane are taken from its two levels.\n"
                    f"2. AHE: the stage at {place} (the field out of the plane), 1ω, {plan['i_ahe']:g} mA RMS, {supply.label} {low} A to {high} A and back. The real zero field (the centre of the loop) and ΔV there (between its two branches) are taken from it.\n",
                    f"from {turned[0]}° to {turned[1]}° and then to {place}", 'an angle scan that does not show the H ⊥ film angle, or an AHE sweep that is not an open loop, closed at its ends, with its centre near zero', 'OOP-PHE_, AHE_, Switch-OOP_')
        return (f"1. PHE: 1ω at {flow['angle_field_g']} G, {plan['i_phe']:g} mA RMS, stage 0° to -360°. The two angles where the field is along and across the current are taken from it (SR830-1 X, its sin 2α part).\n"
                    f"2. SSE at angle 1: 2ω, {plan['i_2w']:g} mA RMS, the stage at the first angle, {supply.label} {low} A to {high} A and back.\n"
                    '3. SSE at angle 2: the same with the stage 90° further. The two sweeps show which angle is H ∥ I (its loop is odd about its centre, that of H ⊥ I even); the real zero field (the centre of the H ∥ I loop) and ΔV there (between its two branches) are taken from it.\n',
                f'between +{RTE_ASW_FIRST_HIGHEST_DEG:g}° and -360°', 'a PHE without a clear sin 2α, sweeps that do not show which angle is H ∥ I, or a loop whose centre is not found', 'PHE_, SSE_<stage angle>deg_, Switch-IP_')
    def _rte_asw_next(self, expected=None):
        auto = self.__dict__.get('rte_auto')
        if not auto or auto.get('kind') != 'switch' or (expected is not None and auto is not expected):
            return
        if self.closing or self.rte_closed or self.__dict__.get('rte_measurement') != auto['tab']:
            self._rte_asw_end(f"ended: the {auto['tab']} tab was left")
            return
        if auto['step'] >= auto['scans'][0] and self._rte_auto_stop_pressed():
            self._rte_asw_end(f"ended: Stop, an OFF button or Stop stage was pressed after scan {auto['step']} of {auto['count']}")
            return
        auto['step'] = next(step for step in auto['scans'] if step > auto['step'])
        auto['share'] = 0.0
        self._rte_asw_show()
        role = rte_asw_role(auto)
        if role in ('first', 'second', 'ahe', 'loop'):      # these scans do not turn the stage: it is turned first (or is there already), and its angle checked
            target = auto['angles'][{'first': 'first_deg', 'second': 'second_deg'}[role]] if role in ('first', 'second') else (rte_asw_switch_angle(auto['flow'], auto['angles']) if role == 'loop' else rte_asw_pulse_angle(auto['angles']))
            self._rte_stage_move(target)
            self._rte_asw_stage_reached(auto, target)
            return
        self._rte_asw_launch(auto)
    def _rte_asw_stage_reached(self, auto, target):
        if self.__dict__.get('rte_auto') is not auto:
            return
        if self.ppms_environment_busy or self.__dict__.get('rte_stage_prompt_open', False):
            self.root.after(RTE_AUTO_WATCH_MS, lambda: self._rte_asw_stage_reached(auto, target))
            return
        if self._rte_auto_stop_pressed():
            self._rte_asw_end(f"ended: Stop, an OFF button or Stop stage was pressed before scan {auto['step']} of {auto['count']}")
            return
        stage = self.rte_controllers['newmark']
        angle = (stage.__dict__.get('last_state') or {}).get('angle_deg')
        if stage.motion_may_run or not isinstance(angle, (int, float)) or not abs(angle - target) <= RTE_ASW_STAGE_TOLERANCE_DEG:
            self._rte_asw_end(f"ended: the stage did not reach {target:g}° for scan {auto['step']} of {auto['count']}" + (f' (it reads {angle:g}°)' if isinstance(angle, (int, float)) else ''))
            return
        self._rte_asw_launch(auto)
    def _rte_switch_read_wait(self, stable, time_constant_s) -> float:
        least = SWITCH_READ_SETTLE_TAUS * time_constant_s
        return max(stable, least) if (self.__dict__.get('rte_auto') or {}).get('kind') == 'switch' else stable + least
    def _rte_asw_set_scan(self, auto):
        role, plan, flow = rte_asw_role(auto), auto['plan'], auto['flow']
        scan, pulsing = flow['scans'][auto['step'] - 1], role in ('states', 'loop')
        self.ppms_simple_mode.set(scan['mode'])
        self._rte_mode_changed()
        zero = f"{auto['zero_field_g']:g}" if pulsing else ''
        limits = flow['ranges'].get(role) or ((f"{plan['loop_max']:g}", f"{-plan['loop_max']:g}", f"{plan['loop_step']:g}") if role == 'loop' else ())
        for variable, value in zip(self.ppms_simple_range, limits):
            variable.set(value)
        self.ppms_field_scan_loop_var.set('1')
        self.rte_round_trip.set(role in ('first', 'second', 'ahe', 'loop'))
        self.ppms_field_scan_stable_var.set(f"{plan['delay_s']:g}" if pulsing else scan['settle_s'])
        self.ppms_acquisition_time_var.set(scan['acquire_s'])
        self.ppms_transport_current_var.set(f"{plan['i_phe' if role == 'phe' else flow['read_current']]:g}")
        self._ppms_harmonic_var('830_a').set(scan['harmonic'])
        if role in RTE_ASW_ANGLE_ROLES:
            self.rte_outer_ranges[scan['mode']][0].set(flow['angle_field_g'])
        if role == 'loop':
            self.rte_outer_ranges[scan['mode']][0].set(', '.join(f'{field:g}' for field in rte_asw_assist_targets(plan, auto['zero_field_g'])) or zero)
        if role == 'states':
            self.rte_states_read_field_g.set(zero)
        if pulsing:
            self.rte_pulse_width_us.set(f"{plan['pulse_us']:g}")
            self.rte_pulse_count.set('1')
    def _rte_asw_launch(self, auto):
        step = auto['step']
        try:
            self._rte_asw_set_scan(auto)
            auto['launching'] = True
            self.start_ppms_field_scan()
        except Exception as error:
            auto['launching'] = False
            self._rte_asw_end(f"ended: scan {step} of {auto['count']} was not started ({error})")
            raise
        finally:
            auto['launching'] = False
        self._rte_auto_watch(step)
    def _rte_asw_states(self):
        # The Switch scan's states while the workflow starts it (else None: the table's).  Not written into the table, which has 12 rows.
        auto = self.__dict__.get('rte_auto') or {}
        return auto.get('states') if auto.get('kind') == 'switch' and auto.get('launching') and rte_asw_role(auto) == 'states' else None
    @staticmethod
    def _rte_asw_run_name(auto) -> str:
        role, name = rte_asw_role(auto), auto['flow']['run_names'][auto['step'] - 1]
        return f"{name}_{round(auto['angles'][f'{role}_deg'])}deg" if role in ('first', 'second') else name
    @staticmethod
    def _rte_asw_run_settings(auto) -> dict:
        details = dict(step=auto['step'], steps=auto['count'], name=auto['flow']['shown'][auto['step'] - 1], typed=dict(auto['plan']['texts']))
        for key in ('angles', 'zero_field_g', 'delta_v', 'repeat_of'):
            if auto.get(key) is not None:
                details[key] = auto[key]
        if auto['plan']['assist'] and auto.get('angles'):
            details.update(assist_fields_g=list(auto['plan']['assist']), assist_targets_g=list(rte_asw_assist_targets(auto['plan'], auto['zero_field_g'])) if 'zero_field_g' in auto else None, switch_stage_deg=rte_asw_switch_angle(auto['flow'], auto['angles']))
        return {auto['flow']['setting']: details}
    def _rte_asw_point(self, auto, progress, row):
        total = self.__dict__.get('ppms_field_scan_total') or 0
        auto['share'] = progress / total if total else 0.0
        self._rte_asw_show()
        data, prefix = self._rte_asw(auto['tab']).data, f"sr830_{self._ppms_sr830_address(self.ppms_instrument_controllers['830_a'].resource_name)}_"
        role = rte_asw_role(auto)
        reached = row.get('pulse_in_compliance') if role in ('states', 'loop') else None
        if data is not None and reached in (True, 'unknown'):
            data['compliance' if reached is True else 'compliance_unread'].append(row.get('pulse_current_ma'))
        x, y = row.get({'phe': 'stage_angle_deg', 'normal': 'stage_angle_deg', 'states': 'pulse_current_ma', 'loop': 'pulse_current_ma'}.get(role, 'measured_field_g')), row.get(prefix + ('x_v' if role == 'phe' else auto['flow']['read_column']))
        if data is None or not all(isinstance(value, (int, float)) and math.isfinite(value) for value in (x, y)):
            return
        if role == 'states':
            data['reads'].append(dict(state=row.get('state'), pulse_ma=x, preset_g=row.get('write_target_field_g'), field_g=row.get('measured_field_g'), v=y))
        elif role == 'loop' and auto['plan']['assist']:
            step = row.get('outer_field_index')      # a field may be typed twice
            if not data['loops'] or data['loops'][-1]['step'] != step:
                data['loops'].append(dict(step=step, assist_field_g=auto['plan']['assist'][step - 1], target_field_g=row.get('outer_target_field_g'), points=[]))
            data['loops'][-1]['points'].append((x, y))
        else:
            data[role].append((x, y))
        self._rte_asw_redraw(auto['step'])
    def _rte_asw_scan_ended(self, auto):
        step, role, own, tab = auto['step'], rte_asw_role(auto), self._rte_asw(auto['tab']), auto['tab']
        data = own.data
        runs, found = data['runs'], step < rte_asw_switch_steps(auto['flow'])[0]
        runs.extend([''] * (step - len(runs) if found else 1))
        runs[step - 1 if found else -1] = str(self.__dict__.get('rte_run_folder') or '')      # Repeat SSE: in the place of the sweep before
        try:
            if role == 'phe':
                current = auto['plan']['i_phe'] * 1e-3
                auto['angles'] = data['angles'] = rte_asw_angles([p[0] for p in data['phe']], [p[1] / current for p in data['phe']])
                self.thread_log(f"{tab}: the field is along or across the current at stage {auto['angles']['first_deg']:g}° and {auto['angles']['second_deg']:g}° (PHE, sin 2α amplitude {auto['angles']['amplitude_ohm'] * 1e3:.3g} mΩ); the two SSE sweeps show which is which")
            elif role == 'normal':
                angles = auto['angles'] = data['angles'] = rte_asw_normal_angles(rte_asw_normal(data['normal'], float(auto['flow']['angle_field_g'])), auto['plan']['stage'])
                own.boxes['stage'].set(f"{angles['stage_deg']:g}")      # Repeat switch compares the box with the kept angle
                self.thread_log(f"{tab}: the field is out of the plane (H ⊥ film) at stage {' and '.join(f'{angle:g}°' for angle in angles['out_of_plane_deg'])}, in the plane at {' and '.join(f'{angle:g}°' for angle in angles['in_plane_deg'])} (fit error {angles['error_deg']:.1f}°, H_k {angles['anisotropy_field_g']:.0f} G); the AHE{' and the pulses follow' if not auto['plan']['assist'] else ' follows'} at {angles['stage_deg']:g}° ({angles['typed_deg']:g}° was typed)")
            if role in ('phe', 'normal', 'first', 'second') and 'zero_field_g' not in (own.kept or {}):
                self._rte_asw_keep(own, self._rte_asw_kept_now(auto, own))      # before the sweeps show ΔV: Repeat SSE or Repeat AHE can follow
            if role in ('first', 'second') and not any(later in rte_asw_sse_steps(auto['flow']) for later in auto['scans'] if later > step):
                found = data['sweeps'] = rte_asw_both_sweeps(data['first'], data['second'])
                both = auto['angles']['first_deg'], auto['angles']['second_deg']
                auto['angles'] = data['angles'] = dict(auto['angles'], parallel_deg=both[found['parallel_scan'] - 1], perpendicular_deg=both[2 - found['parallel_scan']])
                self._rte_asw_found(auto, own, found['parallel'])
                self.thread_log(f"{tab}: H ∥ I is stage {auto['angles']['parallel_deg']:g}° (SSE angle {found['parallel_scan']}: the odd loop); real zero field {found['parallel']['zero_field_g']:.1f} G, ΔV there {found['parallel']['delta_v'] * 1e6:+.3f} µV; H ⊥ I: {found['perpendicular']['text']}" + '; the pulses follow at H ∥ I' * bool(auto['plan']['switch']))
            elif role == 'ahe':
                data['sweeps'] = dict(ahe=rte_asw_ahe(data['ahe']))
                self._rte_asw_found(auto, own, data['sweeps']['ahe'])
                self.thread_log(f"{tab}: AHE loop at stage {auto['angles']['stage_deg']:g}°: real zero field {data['sweeps']['ahe']['zero_field_g']:.1f} G, ΔV there {data['sweeps']['ahe']['delta_v'] * 1e6:+.3f} µV; the pulses follow at " + (f"stage {rte_asw_switch_angle(auto['flow'], auto['angles']):g}°, the field in the plane" if auto['plan']['assist'] else 'the same angle'))
            elif role == 'states':
                assisted = bool(auto['plan']['assist'])
                data['ratios'] = rte_asw_ratios(data['reads'], auto['delta_v'], auto['plan'])
                self.thread_log(f'{tab}: switched part of ΔV: ' + (', '.join((f"{entry['assist_field_g']:+g} G " if assisted else '') + f"±{entry['pulse_ma']:g} mA {rte_asw_signed(entry['percent']) if assisted else format(entry['percent'], '.0f') + ' %'}" for entry in data['ratios']) or 'none'))
            elif role == 'loop':
                for entry in data['loops']:
                    entry['opening_percent'] = rte_asw_loop_opening(entry['points'], auto['delta_v'], signed=True)
                data['loop_opening'] = rte_asw_loop_opening(data['loop'], auto['delta_v'])
            if data.get('sweeps') or role == 'normal':
                self._rte_asw_save(auto)
            self._rte_asw_redraw()
            self._rte_asw_show()
        except Exception as error:      # the workflow must end, or the tab stays locked
            self.thread_log(f'{tab}: after scan {step}: {error!r}')
            unchanged = '; the results kept before are not changed' * ('sse' in auto['plan'] and 'zero_field_g' in (own.kept or {}))
            self._rte_asw_end(f"ended after scan {step} of {auto['count']}: {error}{unchanged}", dialog=True)
            self._rte_asw_save(auto)
            self._rte_asw_redraw()
            return
        if step >= auto['scans'][-1]:
            self._rte_asw_end('completed')
            return
        self.root.after(RTE_AUTO_GAP_MS, lambda: self._rte_asw_next(auto))
    def _rte_asw_found(self, auto, own, along):
        # The real zero field and ΔV are known: the pulse scans' states, and what Repeat switch needs.
        plan = auto['plan']
        auto['zero_field_g'], auto['delta_v'] = round(along['zero_field_g'], 1), along['delta_v']
        auto['states'] = rte_asw_states(plan, rte_asw_pulse_angle(auto['angles']), auto['zero_field_g'], rte_asw_switch_angle(auto['flow'], auto['angles']))
        self._rte_asw_keep(own, dict(self._rte_asw_kept_now(auto, own), zero_field_g=auto['zero_field_g'], delta_v=auto['delta_v']))
    @staticmethod
    def _rte_asw_kept_now(auto, own) -> dict:
        plan = auto['plan']
        return dict({key: list(value) if isinstance(value, list) else value for key, value in ((key, own.data.get(key)) for key in rte_asw_kept_data(own.flow))}, **{key: plan[key] for key in own.flow['currents']}, runs=list(own.data['runs']),
                    frequency_hz=plan['frequency_hz'], folder=auto['folder'], name=Path(auto['folder']).name, results=[])
    def _rte_asw_save(self, auto):
        data, flow, plan = self._rte_asw(auto['tab']).data, auto['flow'], auto['plan']
        taken = ({'phe_field_g': flow['angle_field_g'], 'sse_range_a': flow['ranges']['first']}, {'phe_points': data['phe'], 'sse_angle_1_points': data['first'], 'sse_angle_2_points': data['second']}) if 'phe' in data else ({'angle_scan_field_g': flow['angle_field_g'], 'angle_scan_range_deg': flow['ranges']['normal'], 'angle_scan_taken': plan['find_normal'], 'ahe_range_a': flow['ranges']['ahe']}, {'oop_ip_points': data['normal'], 'ahe_points': data['ahe']})
        summary = dict(program=f"Transport_RT, {auto['tab']}", settings=dict(plan['texts'], frequency_hz=plan['frequency_hz'], **taken[0]), scans_done=auto['step'], switch_scans_chosen=list(plan['switch']), runs=data['runs'], angles=data.get('angles'),
                       real_zero_field_g=auto.get('zero_field_g'), delta_v_at_real_zero_field_v=auto.get('delta_v'), sweeps=data.get('sweeps'), switch_reads=data['reads'], switch_ratios=data.get('ratios'),
                       switch_ratio='|V(+pulse) - V(-pulse)| / |delta V|, both pulses after one field preset', pulses_in_compliance_ma=data['compliance'], pulses_compliance_not_read_ma=data['compliance_unread'], loop=data['loop'], loop_opening_percent=data.get('loop_opening'),
                       repeat_of=auto.get('repeat_of'), **taken[1])
        if plan['assist']:
            del summary['loop'], summary['loop_opening_percent']
            summary.update(assist_fields_g=list(plan['assist']), assist_fields_from='the real zero field', assist_targets_g=list(rte_asw_assist_targets(plan, auto['zero_field_g'])) if 'zero_field_g' in auto else None, switch_stage_deg=rte_asw_switch_angle(flow, data['angles']) if data.get('angles') else None, loops=data['loops'],
                           switch_ratio='(V(+pulse) - V(-pulse)) / |delta V|, both pulses in the assist field after one field preset out of the plane, read at the real zero field; loops: the same of the reads at 0 mA')
        try:
            Path(auto['summary']).write_text(json.dumps(summary, indent=1, ensure_ascii=False), encoding='utf-8')
        except OSError as error:
            self.thread_log(f"{auto['tab']}: the summary could not be saved ({error})")
    def _rte_asw_show(self, ended='', tab=None):
        own = self._rte_asw(tab)
        if own is None:
            return
        auto = self.__dict__.get('rte_auto') or {}
        auto = auto if auto.get('tab') == own.tab else {}
        said = rte_asw_status(own.flow, len(own.flow['roles']) + 1 if ended == 'completed' else auto.get('step', 0), auto.get('share', 0.0), auto)
        own.now.set(f"Finished: {len(auto['scans'])} scan{'s' * (len(auto['scans']) > 1)} and the summary saved" if ended == 'completed' else f'Workflow {ended}' if ended else said['now'])
        own.bar.configure(value=100 * said['whole'])
        for index, label in enumerate(own.value_labels):
            own.value_vars[index].set(said['values'][index])
            own.detail_vars[index].set(said['details'][index])
            label.configure(foreground=RTE_AUTO_STATE_COLOURS[said['states'][index]])
    def _rte_asw_end(self, text, dialog=False):
        auto = self.__dict__.get('rte_auto')
        if not auto:
            return
        own = self._rte_asw(auto['tab'])
        try:
            self._rte_asw_show(text)
            line = rte_asw_result_line(own.data)
            if line and own.kept:
                own.kept['results'].append(line)
        finally:
            self.rte_auto = None
        if self.closing or self.rte_closed:
            return
        if self.__dict__.get('rte_measurement') == auto['tab']:
            mode, boxes = auto['saved']
            self.ppms_simple_mode.set(mode)
            self._rte_mode_changed()
            self._rte_tab_restore(boxes)
            self._rte_show_state_rows()
            if text == 'completed':
                self._ppms_apply_selected_harmonic('830_a')     # SR830-1 back on the harmonic its box shows
        self.thread_log(f"{auto['tab']} {text}")
        self._update_ppms_control_ui()
        if dialog:
            self._rte_dialog(auto['tab'], f'The workflow {text}.\n\nThe scans run so far are saved in {auto["folder"]}.')
    def _rte_apply_pulse(self):
"""),
    # The Auto-Switch tabs' kept angle is counted from the stage zero.
    ("        def zero():\n            stage.set_zero()\n", "        self._rte_asw_forget('the stage zero is set anew')\n        def zero():\n            stage.set_zero()\n"),
    # ---- The stage and the field at the same time (user, 2026-12-23: "Enable parallel execution wherever possible to improve
    # measurement efficiency, such as adjusting the rotation angle and ramping the magnetic field simultaneously.") ----
    # At the first point of an angle sweep at a new field and at the first field of a Field+Angle sweep at a new angle both
    # change: they run together there.  The stage stays on the scan's thread (its driver answers no other), the field is set on
    # one beside it.  Stop and Stop stage stop both, and a failure of one stops the other; the scan goes on when both have ended.
    # Not in the Switch scan's states: a field on its way while the sample turns would be another magnetic history.
    ("    def _rte_scan_reach_field(self, supply, target_g, limit, step_index, steps):\n        gauss = self.rte_controllers['gauss']\n",
     """    def _rte_stage_and_field(self, angle_deg, set_field):
        failed, field = threading.Event(), {}
        stop = RteAnyEvent(self.ppms_field_scan_stop_event, self.rte_stage_stop_event, failed)
        def run():
            try:
                field['reached'] = set_field(stop)
            except BaseException as error:
                field['error'] = error
                failed.set()
        thread = threading.Thread(target=run, name='rte-field', daemon=True)
        thread.start()
        stage = stage_error = None
        try:
            stage = self._rte_scan_move_stage(angle_deg, stop)
        except BaseException as error:
            stage_error = error
            failed.set()
        thread.join()       # never two threads at the supply: the scan's end zeroes it
        errors = {part: error for part, error in (('stage', stage_error), ('field', field.get('error'))) if error is not None}
        real = {part: error for part, error in errors.items() if not isinstance(error, PPMSScanCancelled)}      # the other one was only stopped by it
        if errors:
            error = next(iter((real or errors).values()))
            error.rte_failed_parts = tuple(real)
            if len(real) == 2:      # one message for both; the stage's error, which says how its stop ended
                unasked = isinstance(error, NewmarkStopRequested) and not (self.ppms_field_scan_stop_event.is_set() or self.rte_stage_stop_event.is_set())
                said = "the stage, stopped for it, could not be confirmed stopped (STOP, then ABORT): CHECK THE STAGE (switch the NSC-A1's 24 V off if it still turns)" if unasked else str(error)
                error.args = (f"{field['error']}; {said}",)
            for part, other in errors.items():
                if other is not error:
                    self.thread_log(f"{self.ppms_page_name} scan: the {part}, beside it: {other}")
            raise error
        return stage, field['reached']
    def _rte_supply_until(self, stop):
        supply = self._rte_supply()
        supply.stop_event = stop
        return supply
    def _rte_settle_and_read_field(self, seconds):
        # The lock-ins' settling with the LS475's reading in its last moments, not after it (0.15 s of every point).
        early = min(self.__dict__.get('rte_field_read_s', 0.0), 0.5 * seconds, 0.5)
        early = early if early > 0.02 else 0.0
        began = time.monotonic()
        self._rte_wait(seconds - early)
        asked = time.monotonic()
        field = self._rte_read_field()
        self.rte_field_read_s = time.monotonic() - asked
        if early and seconds > time.monotonic() - began:
            self._rte_wait(seconds - (time.monotonic() - began))
        return field
    def _rte_scan_reach_field(self, supply, target_g, limit, step_index, steps, stop=None, follow=False):
        gauss = self.rte_controllers['gauss']
"""),
    ("tolerance, limit, self.ppms_field_scan_stop_event, closing=lambda: self.closing or self.rte_closed, progress=progress)",
     "tolerance, limit, stop or self.ppms_field_scan_stop_event, closing=lambda: self.closing or self.rte_closed, progress=progress)"),
    ("    def _rte_scan_move_stage(self, target):\n", "    def _rte_scan_move_stage(self, target, stop=None):\n"),
    ("stage.move_to_deg(target, _EitherEvent(self.ppms_field_scan_stop_event, self.rte_stage_stop_event), on_progress=self._rte_stage_progress)",
     "stage.move_to_deg(target, stop or _EitherEvent(self.ppms_field_scan_stop_event, self.rte_stage_stop_event), on_progress=self._rte_stage_progress)"),
    # Field+Angle: the new angle and the sweep's first field.
    ("""                    try:
                        self._rte_wait(0)
                        stage_state = self._rte_scan_move_stage(step_value)
                    except PPMSScanCancelled:
                        raise
                    except Exception:
                        stage_failure = True
                        raise
""", """                    try:
                        self._rte_wait(0)
                        first = index == 1 and not settings.get('continue_source')
                        stage_state, swept = self._rte_stage_and_field(step_value, lambda stop: (lambda own: own.start(target, limit) if first else own.step(target))(self._rte_supply_until(stop)))
                    except PPMSScanCancelled:
                        raise
                    except Exception as error:
                        stage_failure, field_failure = (part in getattr(error, 'rte_failed_parts', ('stage',)) for part in ('stage', 'field'))
                        raise
"""),
    ("""                        if index == 1 and not settings.get('continue_source'):
                            reading = supply.start(target, limit)
                        else:
                            reading = supply.step(target)
""", """                        if field_angle and new_step:
                            reading = swept
                        elif index == 1 and not settings.get('continue_source'):
                            reading = supply.start(target, limit)
                        else:
                            reading = supply.step(target)
"""),
    # The angle scans: the new field (found on the LS475, or the held supply current of the first point) and the sweep's first angle.
    ("""                elif angle:
                    if mode in RTE_ANGLE_FIELD_MODES and new_step:
                        try:
                            self._rte_wait(0)
                            reached = self._rte_scan_reach_field(supply, step_value, limit, step_index, len(outer))
                            self._rte_log('field_programmed', index=progress, step_index=step_index,
                                          steps=len(outer), target_field_g=step_value,
                                          tolerance_g=self.rte_scan_field_tolerance_g,
                                          current_a=float(reached['current_a']), field_g=float(reached['field_g']),
                                          corrections=reached.get('step'), g_per_a=reached.get('g_per_a'),
                                          voltage_limit_v=limit,
                                          **self._rte_magnet_log(supply, supply.lakeshore_controller.reading
                                                                 if supply.lakeshore else None))
                        except PPMSScanCancelled:
                            raise
                        except Exception:
                            field_failure = True
                            raise
                        self._rte_log_check()
""", """                elif angle:
                    turned = False
                    if mode in RTE_ANGLE_FIELD_MODES and new_step:
                        try:
                            self._rte_wait(0)
                            stage_state, reached = self._rte_stage_and_field(target, lambda stop: self._rte_scan_reach_field(self._rte_supply_until(stop), step_value, limit, step_index, len(outer), stop, follow=True))
                            turned = True
                            self._rte_log('field_programmed', index=progress, step_index=step_index,
                                          steps=len(outer), target_field_g=step_value,
                                          tolerance_g=self.rte_scan_field_tolerance_g,
                                          current_a=float(reached['current_a']), field_g=float(reached['field_g']),
                                          corrections=reached.get('step'), g_per_a=reached.get('g_per_a'),
                                          voltage_limit_v=limit,
                                          **self._rte_magnet_log(supply, supply.lakeshore_controller.reading
                                                                 if supply.lakeshore else None))
                        except PPMSScanCancelled:
                            raise
                        except Exception as error:
                            stage_failure, field_failure = (part in getattr(error, 'rte_failed_parts', ('field',)) for part in ('stage', 'field'))
                            raise
                        self._rte_log_check()
"""),
    ("""                    if mode not in RTE_FIELD_OUTER_MODES and index == 1 and not settings.get('continue_source'):
                        try:
                            self._rte_wait(0)
                            reading = supply.start(field_current, limit)
                            self._rte_log('field_programmed', index=progress, current_a=field_current, voltage_limit_v=limit, held=True, **self._rte_magnet_log(supply, reading))
                            self._rte_show_programmed(supply, field_current, reading, held=True)
                            self._rte_settle_field()
                        except PPMSScanCancelled:
                            raise
                        except Exception:
                            field_failure = True
                            raise
                        self._rte_log_check()
                    try:
                        self._rte_wait(0)
                        stage_state = self._rte_scan_move_stage(target)
""", """                    if mode not in RTE_FIELD_OUTER_MODES and index == 1 and not settings.get('continue_source'):
                        try:
                            self._rte_wait(0)
                            stage_state, reading = self._rte_stage_and_field(target, lambda stop: self._rte_supply_until(stop).start(field_current, limit))
                            turned = True
                            self._rte_log('field_programmed', index=progress, current_a=field_current, voltage_limit_v=limit, held=True, **self._rte_magnet_log(supply, reading))
                            self._rte_show_programmed(supply, field_current, reading, held=True)
                            self._rte_settle_field()
                        except PPMSScanCancelled:
                            raise
                        except Exception as error:
                            stage_failure, field_failure = (part in getattr(error, 'rte_failed_parts', ('field',)) for part in ('stage', 'field'))
                            raise
                        self._rte_log_check()
                    try:
                        self._rte_wait(0)
                        if not turned:
                            stage_state = self._rte_scan_move_stage(target)
                        elif self.rte_stage_stop_event.is_set():        # pressed after both had arrived
                            raise PPMSScanCancelled(f'{self.ppms_page_name} stopped before the first angle was measured')
"""),
    ("""                self._rte_wait(settle_s)
                try:
                    before = self._rte_read_field()
                except Exception:
""", """                try:
                    before = self._rte_settle_and_read_field(settle_s)
                except Exception:
"""),
    # Each field of a scan was found with the probe steps of 0.02, 0.1 and 0.5 A and steps growing from 0.5 A, so 8 to 13
    # corrections and 40 to 67 s per field (run logs, 2026-12-23), though the field before it had measured the same G per A.
    # It is taken over now, when the magnet is still where that field left it: the same current and the same reading.  The first
    # step is then up to a tenth of the supply's maximum, as the steps grew to before, and the field's answer to it is checked as
    # to any other.  A G per A that no step has confirmed yet (a field a few G from the one before it) gives 0.5 A steps at first:
    # it may be wrong by half (review, 2026-12-23).  Anything else starts with the probe steps, and so do the Switch scans' fields:
    # there the way to a field is part of what is measured.
    ("        self.probes = 0\n", "        self.probes = 0\n        self.known: dict | None = None\n"),
    ("            self.span_g = max(self.span_g, abs(field))\n", "            self.span_g = max(self.span_g, abs(field))\n            self._take_known(current, field)\n"),
    ("    def _jump_g(self, field: float) -> float:\n", """    def _take_known(self, current: float, field: float) -> None:
        known = self.known
        if known and abs(known['g_per_a']) >= MAGNET_FIELD_SET_MIN_G_PER_A and abs(current - known['current_a']) < 0.01 and abs(field - known['field_g']) <= self._jump_g(known['field_g']):
            self.slope_g_per_a = known['g_per_a']
            if known['confirmed']:
                self.step_limit_a = self.step_limit_max_a
    def _jump_g(self, field: float) -> float:
"""),
    ("step=pid.steps, g_per_a=pid.slope_g_per_a,\n", "step=pid.steps, g_per_a=pid.slope_g_per_a, confirmed=pid.confirmed,\n"),
    ("voltage_limit_v, stop_event, closing=None, progress=None, hold: bool=False) -> dict[str, object]:\n    pid = MagnetFieldPID(target_g, tolerance_g, supply.max_current_a(), supply=supply.label)\n",
     "voltage_limit_v, stop_event, closing=None, progress=None, hold: bool=False, known=None) -> dict[str, object]:\n    pid = MagnetFieldPID(target_g, tolerance_g, supply.max_current_a(), supply=supply.label)\n    pid.known = known\n"),
    ("            return run_magnet_field_set(supply, gauss, target_g, tolerance, limit, stop or self.ppms_field_scan_stop_event, closing=lambda: self.closing or self.rte_closed, progress=progress)\n",
     """            known = self.__dict__.pop('rte_field_known', None)      # a field that fails leaves none
            known = known if known and known['supply'] == supply.name else None
            reached = run_magnet_field_set(supply, gauss, target_g, tolerance, limit, stop or self.ppms_field_scan_stop_event, closing=lambda: self.closing or self.rte_closed, progress=progress,
                                           known=known if follow else None)
            if reached.get('g_per_a'):
                confirmed = bool(reached.get('confirmed') or known and known['confirmed'] and known['g_per_a'] == reached['g_per_a'])
                self.rte_field_known = dict(supply=supply.name, g_per_a=reached['g_per_a'], confirmed=confirmed, current_a=reached['current_a'], field_g=reached['field_g'])
            return reached
"""),
)

# ---- The magnet supply's temperature state (see "The LS643's temperature state" in SOURCE_REPLACE) ------------------
LAKESHORE_TEMPERATURE_HIGH_BIT = 2      # ERST? operational errors: "temperature high"
LAKESHORE_TEMPERATURE_FAULT_BIT = 4     # ERST? hardware errors: "temperature fault"
LAKESHORE_TEMPERATURE_HIGH_C = 40       # the 643 and 648 manuals: "Cold plate temperature is over 40 °C"
LAKESHORE_TEMPERATURE_FAULT_C = 45      # ... "over 45 °C"
LAKESHORE_TEMPERATURE_LABEL_CHARS = 18  # "LS643 temp < 40 °C"


def lakeshore_temperature_status(reading, label: str) -> tuple[str, str]:
    """The line and its level ("unknown", "ok", "high" or "fault") from a supply reading's two ERST? numbers."""
    if not reading:
        return f"{label} temp --", "unknown"
    if int(reading.get("hardware_errors", 0)) >> LAKESHORE_TEMPERATURE_FAULT_BIT & 1:
        return f"{label} temp > {LAKESHORE_TEMPERATURE_FAULT_C} °C", "fault"
    if int(reading.get("operational_errors", 0)) >> LAKESHORE_TEMPERATURE_HIGH_BIT & 1:
        return f"{label} temp > {LAKESHORE_TEMPERATURE_HIGH_C} °C", "high"
    return f"{label} temp < {LAKESHORE_TEMPERATURE_HIGH_C} °C", "ok"


def lakeshore_temperature_warning(label: str, level: str) -> str:
    if level == "fault":
        return (f"WARNING: {label} temperature fault, its cold plate is above {LAKESHORE_TEMPERATURE_FAULT_C} °C: it sets its "
                "output to 0 A and turns itself off within 10 s. Check the cooling water.")
    return (f"WARNING: {label} temperature high, its cold plate is above {LAKESHORE_TEMPERATURE_HIGH_C} °C: it has set its "
            f"output to 0 A and takes no setpoint until it is below {LAKESHORE_TEMPERATURE_HIGH_C} °C. Check the cooling water.")


def lakeshore_temperature_show(variable, labels, controller, chosen: bool) -> str:
    """Write the line (empty when another supply is chosen), red when a temperature bit is set; returns the level."""
    if controller is None or not chosen:
        text, level = "", "off"
    else:
        text, level = lakeshore_temperature_status(controller.reading if controller.connected else None, controller.short_label)
    variable.set(text)
    for label in labels:
        try:
            label.configure(foreground=THEME_COLORS["danger"] if level in ("high", "fault") else "")
        except Exception:
            pass
    return level


# SSE's geometry buttons (see the SOURCE_REPLACE block "SSE's stage row"): the text on the button and the tag in the file name.
RTE_GEOMETRY_TABS = ("SSE",)
RTE_MATRIX_TABS = ("Auto-SHHV",)
RTE_RUN_NAMES = {"Auto-SHHV": "SHHV"}
RTE_AUTO_FIELD_HELD = "held at the field for the next scan"
RTE_READINGS_TITLE = "Instrument readings"


class RteAnyEvent:
    """Several stop events as one, for the stage's move and for the field beside it."""
    def __init__(self, *events):
        self.events = events

    def is_set(self) -> bool:
        return any(event.is_set() for event in self.events)

    def wait(self, seconds=None) -> bool:
        end = math.inf if seconds is None else time.monotonic() + seconds
        while not self.is_set():
            left = end - time.monotonic()
            if left <= 0.0:
                return False
            self.events[0].wait(min(left, 0.05))
        return True


RTE_STATES_SHIFT = 20                # columns: the scan's rows right of the states' table
RTE_READINGS_MARGIN_PX = 24          # round the longest line: the box's border and padding, its gap to the box on the left


def rte_temperature_chars(font) -> int:
    return math.ceil(font.measure(f"LS643 temp < {LAKESHORE_TEMPERATURE_HIGH_C} °C") / font.measure("0"))


def rte_lockin_reading_text(label, range_text, lock, identity="") -> str:
    """ "SR830-1: Autorange ON, ref locked, s/n 41403": the lock-in's range line, what its reference lamp says (None: not read
    yet) and, while it is connected, the serial number of the *IDN? answer read at Connect (user, 2026-12-20: "can you add the
    serials number of SR830 in its status?"); last, so that a narrow line loses it first."""
    serial = re.search(r"s/n\s*(\w+)", str(identity), re.IGNORECASE)
    return f"{label}: {range_text}, ref {lock or '--'}" + (f", s/n {serial.group(1)}" if serial else "")


RTE_AUTO_RUN_NAMES = {3: "PHE"}       # the workflow's 1ω scan (user, 2026-12-19: "the 1w scan should be named as PHE_...")
RTE_GEOMETRY_BUTTONS = (("H ∥ I", "H∥I"), ("H ⊥ I", "H⊥I"))


# ---- Auto-SHHV's workflow (user, 2026-12-19, by the data session: "first scan 2w at 7000Oe from 0 to -360degree, then
# calculate the max 2w corresponding angle. then scan a new angle to set the max at the middle of the scan. the angle
# range is from -360 to 360degree. scan a 2w field sequence at1.5mA then 1w at 1000Oe/0.5mA. ... the Auto-SHHV is
# existing just change the workflow. only a start button and can show the process of workflow pls.").
# Start scan on that tab runs three Angle+Field scans, each an ordinary scan with its own run folder:
#   1. the pre-scan at 7000 G, stage 0° to -360°, 2nd harmonic, the tab's read current (1.5 mA at start-up);
#   2. the tab's Outer field G list (7000 ... 1000 at start-up), 2nd harmonic, same current, from centre - 180° to
#      centre + 180°, where centre is the stage angle of the pre-scan's 2ω maximum (so both ends are at the minimum);
#   3. 1000 G, 0.5 mA, 1st harmonic, same stage range.
# The reason (data session, B23B-0C runs of 2026-12-18): V_2ω at stage -360° reads 65-250 nV above 0°, a kink where
# the scan's ends meet; at the 2ω minimum it does not change the fitted terms, 90° away it adds to the damping-like one.
# The maximum is that of the A cos α term of the decks' equation (A, B, C, D, offset, α0 free) fitted to SR830-1's Y (user, 2026-12-20;
# not the curve's own top: centred there, 29° off on 12→10, a drift between the scan's ends leaks into B and C; the 2ω
# signal is in Y: B23B 2026-12-18, Y 1.3-1.95 µV against X 0.1 µV),
# to 0.1°, not to the step (user, 2026-12-19: "not restrict to multiples of 5-degree"); the centre is taken in -180° ... 180° so the range stays inside the stage's ±360°; the scans
# start at the low end (centre - 180°), the nearer one after a pre-scan that ends at -360°.
RTE_AUTO_TABS = ("Auto-SHHV",)
RTE_AUTO_SCAN = "Angle+Field"
RTE_AUTO_PRE_FIELD_G = "7000"
RTE_AUTO_PRE_RANGE = ("0", "-360")
RTE_AUTO_1W_FIELD_G = "1000"
RTE_AUTO_1W_CURRENT_MA = "0.5"
RTE_AUTO_2W_CURRENT_MA = "1.5"
RTE_AUTO_STEPS = ("2ω pre-scan", "2ω field sequence", "1ω scan")      # the workflow's steps, as the run files name them
RTE_AUTO_SHOWN = ("2ω pre-scan ×2", "2ω field sequence", "1ω scan")     # the status box: the two pre-scans in one step (user, 2026-12-19: "merge pre-scan 1 & 2 to one step pls.")
RTE_AUTO_SCAN_COUNT = 4      # the scans the workflow runs: two pre-scans, the field sequence, the 1ω scan
RTE_AUTO_PRE_NAME = "pre-scan"
# A bad point (user, 2026-12-21): off the sweep's fit (Fourier series to 4α) by more than 15 times its noise (1.4826 × median |residual|)
# and 200 nV.  Of 708 saved 2ω sweeps (B23B, B26B, SRO16, up to 2026-12-21) 5 have one, each a single point 0.3-1.5 µV off;
# the rest stay below 11 times the noise.
RTE_AUTO_SPIKE_SIGMAS = 15.0
RTE_AUTO_SPIKE_MIN_V = 2e-7
RTE_AUTO_RESCANS = 2         # scans again of the bad fields, at most
RTE_AUTO_MAX_STEP_DEG = 30.0
RTE_AUTO_MIN_POINTS = 12
RTE_AUTO_MIN_SPAN_DEG = 300.0
RTE_AUTO_MIN_AMPLITUDE_V = 1e-8    # 10 nV: the readings' noise is 10-40 nV (data session, 2026-12-19)
RTE_AUTO_GAP_MS = 200           # between a scan's end and the next scan's start
RTE_AUTO_WATCH_MS = 300



def rte_auto_model_row(alpha_deg) -> tuple:
    """The SHHV equation's terms at α: A, B, C, D and the offset."""
    a = math.radians(alpha_deg)
    return math.cos(a), 2.0 * math.cos(a) ** 3 - math.cos(a), math.cos(2.0 * a), math.sin(2.0 * a), 1.0


def rte_auto_maximum(angles_deg, values) -> dict:
    """The stage angle where the A cos α term of the fitted SHHV equation is largest (user, 2026-12-20: "use the real fit
    equation", then with the deck's figure, A's maximum at 180° and the curve's own top near 135°: "like this left-button
    plot shift method"; it was a plain cosine's).  V = A cos α + B cos 2α cos α + C cos 2α + D sin 2α + offset with α = -stage - α0, and α0 fitted
    too (the decks' way, the smallest residual): the typed Fit α0 may still be another pad pair's when the scan starts."""
    points = [(float(angle), float(value)) for angle, value in zip(angles_deg, values)
              if isinstance(angle, (int, float)) and isinstance(value, (int, float)) and math.isfinite(angle) and math.isfinite(value)]
    if len(points) < RTE_AUTO_MIN_POINTS or max(a for a, _ in points) - min(a for a, _ in points) < RTE_AUTO_MIN_SPAN_DEG:
        raise ValueError(f"{len(points)} readings of SR830-1 with a stage angle; at least {RTE_AUTO_MIN_POINTS} over {RTE_AUTO_MIN_SPAN_DEG:g}° are needed")

    def fitted(alpha0):
        basis = [rte_auto_model_row(-angle - alpha0) for angle, _ in points]
        found = rte_auto_least_squares(basis, [value for _, value in points])
        return sum((value - sum(c * b for c, b in zip(found, row))) ** 2 for row, (_, value) in zip(basis, points)), alpha0, found
    best = min((fitted(float(alpha0)) for alpha0 in range(-90, 90, 3)), key=lambda item: item[0])
    for step in (0.5, 0.05):
        best = min((fitted(best[1] + n * step) for n in range(-6 if step == 0.5 else -10, 7 if step == 0.5 else 11)), key=lambda item: item[0])
    squares, alpha0, found = best
    amplitude, residual = abs(found[0]), math.sqrt(squares / len(points))
    if not amplitude > max(2.0 * residual, RTE_AUTO_MIN_AMPLITUDE_V):
        raise ValueError(f"the A cos α term, {amplitude * 1e6:.3g} µV, is not above twice what the fit leaves ({residual * 1e6:.3g} µV rms) and {RTE_AUTO_MIN_AMPLITUDE_V * 1e9:g} nV")
    top = -alpha0 - (180.0 if found[0] < 0.0 else 0.0)      # the stage angle where A cos α is largest
    return dict(angle_deg=(top + 180.0) % 360.0 - 180.0, amplitude_v=amplitude, offset_v=found[4], residual_rms_v=residual, points=len(points))


def rte_auto_range(maximum_deg: float, step_deg: float) -> tuple[float, float, float]:
    """(first, last, centre) stage angles of a 360° scan with the maximum (to 0.1°, whatever the step) in the middle; inside ±360°."""
    centre = round((float(maximum_deg) + 180.0) % 360.0 - 180.0, 1)
    centre = -180.0 if centre >= 180.0 else centre + 0.0      # no -0
    return round(centre - 180.0, 1), round(centre + 180.0, 1), centre


RTE_AUTO_SHIFT_MAX_DEG = 45.0


def rte_auto_shift(sweeps) -> float:
    """How far (° of α') the 2ω maximum of the highest field's sweep is from 180°, where the pre-scan put it (user,
    2026-12-19: "seems also has a little shift, you can fit for the 2w maximum angle"; then, with the 7 kOe curve's
    maximum still a few degrees off: "make sure 2w maximum is located at 180 degree in the new alpha'").  The decks'
    axis has the HIGH-FIELD 2ω maximum at 180°, so the highest field of 995 Oe or more that gives a maximum decides
    alone (not all fields joined, as before).  Its maximum is the A cos α term's, as the pre-scan's
    (2026-12-20); it is only reported, A and B do not use it.  0 where no sweep gives one, and where it is more than 45° away (the pre-scan's is then kept)."""
    fields = sorted(((sum(p[3] for p in points) / len(points), points) for points in sweeps if points), key=lambda item: -item[0])
    for field, points in fields:
        if field < RTE_AUTO_LINE_MIN_FIELD_OE:
            break
        try:
            found = rte_auto_maximum([p[0] for p in points], [p[1] for p in points])
        except ValueError:
            continue
        shift = (found["angle_deg"] % 360.0) - 180.0
        return shift if abs(shift) <= RTE_AUTO_SHIFT_MAX_DEG else 0.0
    return 0.0


# ---- Auto-SHHV's plots and fit (user, 2026-12-19: "so there're four plotting to show: V2w vs alpha, Vw vs alpha, two
# fitting plots"; asked which: A against 1/(H + H_k) and B against 1/H, a point after each field; by the data session:
# "when finish scan, direct fit and plot the R2w_FL & R2w_DL, add a input of parameters, default using the B26B
# parameters."; "for this fitting, no need to know current direction"; "the parameter boxes should only input R_AHE,
# u_0Hk. no ξ_DL. the ξ_DL is the output by the program.").
# The analysis scripts' fit (1-Transport-RT/process/scripts/shv_field_series.py), with the angle counted from the
# pre-scan's 2ω maximum instead of the current's direction:
#   α' = 180° - (stage angle - stage angle of the 2ω maximum)        (the maximum at 180°, the decks' axis)
#   R_2ω(α') = V_2ω,Y / I_rms = A cos α' + B cos 2α' cos α' + C cos 2α' + D sin 2α' + offset, at each field
#   damping-like: A / R_AHE against 1/(μ0H_k + μ0H) (1/T), line with a free intercept, fields >= 995 Oe;
#                 H_DL = 2 x slope; ξ_DL = (2e/ħ) μ0M_s t_Py H_DL / J_c (user, 2026-12-19: "make the magnetisation and
#                 thickness of the Py layer also as input pls. also set a default values."), with J_c the peak current
#                 density in the SRO: √2 I_rms x SRO's share of the sheet conductance / (bar width x SRO thickness).
#                 With μ0M_s 0.99 T and SRO 14.1 nm it is the analysis's 0.2406 per Oe at 1.5 mA; with the defaults (1 T, 14.1 nm) 0.2430.
#   field-like:   B / R_PHE against 1/μ0H, line through the origin, same fields; H_FL + H_Oe = slope;
#                 R_PHE = the sin 2α' amplitude of R_ω = V_ω,X / I_rms (Fourier series to the 4th order) of the 1ω scan.
RTE_AUTO_LINE_MIN_FIELD_OE = 990.0      # the 1000 G step reads 999 Oe and belongs to the line (the decks' FIT_FLOOR=990)
# Since 2026-12-20 the fit is the SHHV decks' (user, by the data session: "make the Auto-SHHV fit in Transport_RT use the same
# fit as the SHHV decks"): α = -stage - α0, α0 typed (90° - the current's direction: on B23B-0C 0 for 11→13, 180 for 13→11, 90 for 12→10, -90 for 10→12),
# not the 2ω maximum (on B23B-0C 2026-12-19 that was 9.5° off and gave H_DL +0.115 Oe for the decks' -0.03 ± 0.20);
# standard errors per field from s² inv(XᵀX); the line's slope error from max(residual variance, mean of the points'
# errors²) inv(XᵀX), as shhv_cross_slide.py.  The 2ω maximum still places the scan range and the plots' α'.
RTE_AUTO_ALPHA0_DEG = "0"
# How far each cross is turned (counter-clockwise), by the angle in its name; 30 is turned like 15 (confirmed by the user).  Fit α0 is
# then 0, 90, 180 or -90 - the turn, for any device (user, 2026-12-20: "it only has these angles"; and "no need to add the Cross, I+...
# inputs here": the Cross and pad boxes of that day are gone, the 2ω maximum and the 1ω scan tell the direction).
RTE_AUTO_CROSS_TURNS = {"0": 0.0, "15": 15.0, "30": 30.0, "45": -45.0}


# The samples' numbers (AI-Memory/60-Knowledge 40-Results AHE notes, PPMS2 AHE fits of 2026-12-08); the stack is the same on
# all three (SRO 14.1 nm / 250 µΩ·cm, Py 6 nm / 70 µΩ·cm, 10 µm bar; μ0M_s 1 T, the user's 2026-12-19 choice, "Py default u0Ms use
# 1 T pls"; BFO carries no current).  The page starts on B23B (user, 2026-12-20: "default parameters use B23B's pls.").
RTE_AUTO_STACK_DEFAULTS = dict(Py_mu0Ms_T="1", Py_nm="6", py_rho="70", source_nm="14.1", source_rho="250", width_um="10")
RTE_AUTO_SAMPLES = {"B23B": dict(RTE_AUTO_STACK_DEFAULTS, R_AHE_ohm="1.105", mu0Hk_oe="7371"),
                    "B26A": dict(RTE_AUTO_STACK_DEFAULTS, R_AHE_ohm="1.554", mu0Hk_oe="6190"),
                    "B26B": dict(RTE_AUTO_STACK_DEFAULTS, R_AHE_ohm="1.608", mu0Hk_oe="7102")}
RTE_AUTO_SAMPLE = "B23B"
RTE_AUTO_FIT_MIN_POINTS = 12
RTE_AUTO_PLOT_TITLES = ("V_2ω (SR830-1 Y) vs stage angle", "V_ω (SR830-1 X) vs stage angle", "Damping-like: R_2ω(DL+ANE) / R_AHE vs 1/(μ0H_k + μ0H)", "Field-like: R_2ω(FL+Oe) / R_PHE vs 1/μ0H")


# The left column (user, 2026-12-20: "add one more column to show the 2w single curve fitting results pls. on the right";
# "right button area show the A,B,C,D definition").  The terms, colours and dashes of the decks' figure; what each stands for as in
# the analysis script's header (shv_field_series.py); C since 2026-12-20 (user: "C is a unconventional torque part"): H_DL^z is the
# damping-like field of spins along z, which tilts m in the plane (Gong et al. 2026, Eq. 2).  A C that does not grow as 1/H is no torque.
RTE_AUTO_FIT_TITLES = ("Single-field fit: V_2ω vs stage angle", "Fit terms")
RTE_AUTO_TERMS = (("A", "cos α", "#1f5fa8", (), "A = R_AHE H_DL / 2(H_k + H) + R_ANE: damping-like, ANE"),
                  ("B", "cos 2α cos α", "#2e9a5b", (), "B = R_PHE (H_FL + H_Oe) / H: field-like, Oersted"),
                  ("C", "cos 2α", "#a8840b", (8, 4), "C = R_PHE H_DLᶻ / H: unconventional torque (spins along z)"),
                  ("D", "sin 2α", "#7e4fa8", (2, 3), "D: thermal, constant with H"))


def rte_auto_least_squares(basis, values) -> list[float]:
    """Coefficients of the least-squares sum of the basis columns (rows of ``basis``) for ``values``."""
    count = len(basis[0])
    scale = max((abs(value) for value in values), default=0.0) or 1.0
    matrix = [[sum(row[i] * row[j] for row in basis) for j in range(count)] + [sum(row[i] * value / scale for row, value in zip(basis, values))] for i in range(count)]
    for column in range(count):
        pivot = max(range(column, count), key=lambda row: abs(matrix[row][column]))
        if abs(matrix[pivot][column]) < 1e-9:
            raise ValueError("the angles do not determine the fit")
        matrix[column], matrix[pivot] = matrix[pivot], matrix[column]
        for row in range(count):
            if row != column:
                factor = matrix[row][column] / matrix[column][column]
                matrix[row] = [a - factor * b for a, b in zip(matrix[row], matrix[column])]
    return [matrix[i][count] / matrix[i][i] * scale for i in range(count)]


def rte_auto_alpha(stage_deg: float, maximum_deg: float) -> float:
    return 180.0 - (float(stage_deg) - float(maximum_deg))


def rte_auto_fit_alpha(stage_deg: float, alpha0_deg: float) -> float:
    return -float(stage_deg) - float(alpha0_deg)


def rte_auto_inverse(matrix) -> list:
    """The inverse of a small square matrix (Gauss-Jordan with pivoting)."""
    count = len(matrix)
    rows = [list(map(float, row)) + [float(i == j) for j in range(count)] for i, row in enumerate(matrix)]
    for column in range(count):
        pivot = max(range(column, count), key=lambda row: abs(rows[row][column]))
        if abs(rows[pivot][column]) < 1e-12:
            raise ValueError("the angles do not determine the fit")
        rows[column], rows[pivot] = rows[pivot], rows[column]
        lead = rows[column][column]
        rows[column] = [value / lead for value in rows[column]]
        for row in range(count):
            if row != column:
                factor = rows[row][column]
                rows[row] = [a - factor * b for a, b in zip(rows[row], rows[column])]
    return [row[count:] for row in rows]


def rte_auto_field_fit(alphas_deg, resistances) -> dict:
    """A, B, C, D and the offset of R_2ω(α') at one field (ohm)."""
    if len(alphas_deg) < RTE_AUTO_FIT_MIN_POINTS:
        raise ValueError(f"{len(alphas_deg)} points; {RTE_AUTO_FIT_MIN_POINTS} are needed")
    basis = []
    for alpha in alphas_deg:
        a = math.radians(alpha)
        basis.append((math.cos(a), 2.0 * math.cos(a) ** 3 - math.cos(a), math.cos(2.0 * a), math.sin(2.0 * a), 1.0))
    found = rte_auto_least_squares(basis, resistances)
    squares = sum((value - sum(c * b for c, b in zip(found, row))) ** 2 for row, value in zip(basis, resistances))
    inverse = rte_auto_inverse([[sum(row[i] * row[j] for row in basis) for j in range(5)] for i in range(5)])
    errors = [math.sqrt(max(squares / (len(resistances) - 5) * inverse[i][i], 0.0)) for i in range(5)]
    return dict(zip(("A", "B", "C", "D", "offset"), found), **dict(zip(("A_se", "B_se", "C_se", "D_se", "offset_se"), errors)), residual=math.sqrt(squares / len(resistances)), points=len(resistances))


RTE_AUTO_ALPHA0_OFF_DEG = 25.0       # between the typed α0 and the pre-scan's: the scans scatter by about 12°, the pads are 45° apart


def rte_auto_bad_points(stages_deg, values) -> list:
    """The bad points of one sweep, (stage angle, V off the fit) the worst first; [] for a sweep too short to tell."""
    if len(values) < 2 * RTE_AUTO_FIT_MIN_POINTS:
        return []
    basis = [(1.0, *(f(order * math.radians(stage)) for order in range(1, 5) for f in (math.cos, math.sin))) for stage in stages_deg]
    try:
        found = rte_auto_least_squares(basis, values)
    except ValueError:
        return []
    left = [value - sum(c * b for c, b in zip(found, row)) for row, value in zip(basis, values)]
    noise = 1.4826 * statistics.median(abs(value) for value in left)
    limit = max(RTE_AUTO_SPIKE_SIGMAS * noise, RTE_AUTO_SPIKE_MIN_V)
    return sorted(((stage, off) for stage, off in zip(stages_deg, left) if abs(off) > limit), key=lambda item: -abs(item[1]))


def rte_auto_rphe_share(alphas_deg, resistances) -> float:
    """The sin 2α part of R_ω's whole 2α signal, 0 ... 1: 1 for the right α0 (and for one 90° or 180° off)."""
    basis = [(1.0, *(f(order * math.radians(alpha)) for order in range(1, 5) for f in (math.cos, math.sin))) for alpha in alphas_deg]
    found = rte_auto_least_squares(basis, resistances)
    whole = math.hypot(found[3], found[4])
    return abs(found[4]) / whole if whole > 0.0 else 1.0


def rte_auto_nearest_alpha0(maximum_deg, cross="") -> float:
    """α0 from the stage angle of the pre-scan's A cos α maximum (there α = 180°), at the nearest of the four directions
    of this cross, or of the multiples of 45° while no cross is chosen."""
    turn, step = (RTE_AUTO_CROSS_TURNS[cross], 90.0) if cross in RTE_AUTO_CROSS_TURNS else (0.0, 45.0)
    near = step * round((-maximum_deg - 180.0 + turn) / step) - turn
    return 180.0 - (180.0 - near) % 360.0


def rte_auto_phe_direction(stages_deg, resistances):
    """The cross's angle from the 1ω scan: the α0 (modulo 90°) at which R_ω's 2α part is a pure sin 2α; None when that part is
    not above twice what the fit leaves.  Within 6° of the pads' on all 48 runs of A3, B23B, B26A and B26B up to 2026-12-20."""
    basis = [(1.0, *(f(order * math.radians(-stage)) for order in range(1, 5) for f in (math.cos, math.sin))) for stage in stages_deg]
    found = rte_auto_least_squares(basis, resistances)
    left = math.sqrt(sum((value - sum(c * b for c, b in zip(found, row))) ** 2 for row, value in zip(basis, resistances)) / len(resistances))
    if not math.hypot(found[3], found[4]) > 2.0 * left:
        return None
    return math.degrees(math.atan2(-found[3], found[4])) / 2.0 % 90.0


def rte_auto_best_alpha0(maximum_deg, phe_deg=None) -> float:
    """The best of the pads table's α0 (user, 2026-12-20: "it only has these angles, can you choose the best to fit?"): the 1ω scan
    says which cross and the 2ω maximum which of its four directions.  Before the 1ω scan, the maximum alone (it scatters by
    up to 20°, too much for crosses 15° apart)."""
    if phe_deg is None:
        return rte_auto_nearest_alpha0(maximum_deg)
    off = lambda name: abs((-RTE_AUTO_CROSS_TURNS[name] - phe_deg + 45.0) % 90.0 - 45.0)
    return rte_auto_nearest_alpha0(maximum_deg, min(RTE_AUTO_CROSS_TURNS, key=off))


def rte_auto_alpha0_warning(alpha0_deg, maximum_deg, rphe_share=None, near=None) -> str:
    """What to say when the typed α0 does not suit the pads, else "".  The A cos α maximum of the pre-scan is at
    α = 180° (A < 0, as on 23 of 24 B23B / B26B runs), so it gives α0 = -stage - 180°; and R_ω must be a sin 2α.  It only
    warns: one B26B-45D run has its maximum at the wrong multiple of 45° (data session, 2026-12-20)."""
    wrap = lambda angle: (angle + 180.0) % 360.0 - 180.0
    if maximum_deg is not None:
        found = wrap(-maximum_deg - 180.0)
        if abs(wrap(alpha0_deg - found)) > RTE_AUTO_ALPHA0_OFF_DEG:
            near = rte_auto_nearest_alpha0(maximum_deg) if near is None else near
            return f"CHECK Fit α0 = {alpha0_deg:g}°: the pre-scan gives {found:.0f}°, so probably {near:g}°"
    if rphe_share is not None and rphe_share < math.cos(math.radians(2.0 * RTE_AUTO_ALPHA0_OFF_DEG)):
        return f"CHECK Fit α0 = {alpha0_deg:g}°: only {100.0 * rphe_share:.0f} % of the 1ω 2α signal is sin 2α"
    return ""


def rte_auto_rphe(alphas_deg, resistances) -> float:
    """|sin 2α'| amplitude of R_ω (ohm), from its Fourier series to the 4th order."""
    if len(alphas_deg) < RTE_AUTO_FIT_MIN_POINTS:
        raise ValueError(f"{len(alphas_deg)} points; {RTE_AUTO_FIT_MIN_POINTS} are needed")
    basis = [(1.0, *(f(order * math.radians(alpha)) for order in range(1, 5) for f in (math.cos, math.sin))) for alpha in alphas_deg]
    return abs(rte_auto_least_squares(basis, resistances)[4])


def rte_auto_xi_per_oe(ms_t, py_nm, current_ma, py_rho=70.0, source_nm=14.1, source_rho=250.0, width_um=10.0) -> float | None:
    """ξ_DL per Oe of H_DL: (2e/ħ) μ0M_s t_Py / J_c; None where a number is missing or not positive."""
    if not all(isinstance(value, (int, float)) and math.isfinite(value) and value > 0.0 for value in (ms_t, py_nm, current_ma, py_rho, source_nm, source_rho, width_um)):
        return None
    source = source_nm / source_rho
    share = source / (source + py_nm / py_rho)
    density = share * math.sqrt(2.0) * current_ma * 1e-3 / (width_um * 1e-6 * source_nm * 1e-9)
    return 2.0 * 1.602176634e-19 / 1.054571817e-34 * ms_t * py_nm * 1e-9 * (1e3 / (4.0 * math.pi)) / density


def rte_auto_lines(fits, rahe_ohm, hk_oe, rphe_ohm, current_ma, ms_t=None, py_nm=None, **stack) -> dict:
    """The two lines from the fields' fits (dicts with field_oe, A, B): points (x in 1/T, y, used in the line), the
    line (slope, intercept) and H_DL, ξ_DL, H_FL + H_Oe, where they can be had."""
    found = dict(dl_points=[], fl_points=[], dl_line=None, fl_line=None, H_DL_oe=None, H_DL_se_oe=None, xi_DL=None, xi_DL_se=None, H_FL_plus_Oe_oe=None, H_FL_plus_Oe_se_oe=None)
    fits = [fit for fit in fits if fit["field_oe"] > 0.0]
    if rahe_ohm and rahe_ohm > 0.0 and hk_oe is not None and hk_oe >= 0.0:
        found["dl_points"] = [(1.0 / ((hk_oe + fit["field_oe"]) * 1e-4), fit["A"] / rahe_ohm, fit["field_oe"] >= RTE_AUTO_LINE_MIN_FIELD_OE) for fit in fits]
        used = [(x, y, fit.get("A_se", 0.0) / rahe_ohm) for (x, y, keep), fit in zip(found["dl_points"], fits) if keep]
        if len(used) >= 2 and max(x for x, _y, _e in used) > min(x for x, _y, _e in used):
            intercept, slope = rte_auto_least_squares([(1.0, x) for x, _y, _e in used], [y for _x, y, _e in used])
            spread = sum((y - slope * x - intercept) ** 2 for x, y, _e in used) / (len(used) - 2) if len(used) > 2 else 0.0
            sxx = sum(x * x for x, _y, _e in used) - sum(x for x, _y, _e in used) ** 2 / len(used)
            error = 2.0 * 1e4 * math.sqrt(max(spread, sum(e * e for _x, _y, e in used) / len(used)) / sxx)
            found.update(dl_line=(slope, intercept), H_DL_oe=2.0 * slope * 1e4, H_DL_se_oe=error)
            per_oe = rte_auto_xi_per_oe(ms_t, py_nm, current_ma, **stack)
            if per_oe is not None:
                found.update(xi_DL=per_oe * found["H_DL_oe"], xi_DL_se=per_oe * error)
    scale = rphe_ohm if rphe_ohm and rphe_ohm > 0.0 else None
    found["fl_points"] = [(1.0 / (fit["field_oe"] * 1e-4), fit["B"] / (scale or 1.0), fit["field_oe"] >= RTE_AUTO_LINE_MIN_FIELD_OE) for fit in fits]
    used = [(x, y, fit.get("B_se", 0.0) / (scale or 1.0)) for (x, y, keep), fit in zip(found["fl_points"], fits) if keep]
    if used:        # through zero, from the first field on (user, 2026-12-19: "also fit for field-like, should cross zero point")
        sxx = sum(x * x for x, _y, _e in used)
        slope = sum(x * y for x, y, _e in used) / sxx
        spread = sum((y - slope * x) ** 2 for x, y, _e in used) / (len(used) - 1) if len(used) > 1 else 0.0
        error = 1e4 * math.sqrt(max(spread, sum(e * e for _x, _y, e in used) / len(used)) / sxx)
        found.update(fl_line=(slope, 0.0), H_FL_plus_Oe_oe=slope * 1e4 if scale else None, H_FL_plus_Oe_se_oe=error if scale else None)
    return found


RTE_SUBSCRIPT_PARTS = re.compile(r"_([0-9A-Za-zω]+)|(?<=μ)(0)")
RTE_SUBSCRIPT_SIZE = 0.78       # of the text's font size
RTE_SUBSCRIPT_DROP = 0.28       # of its line height


def rte_subscript_parts(text: str) -> list:
    """The text in pieces (piece, lowered): what follows an underscore up to the next sign or space is a subscript
    (V_2ω, R_AHE, H_k) and so is the 0 of μ0; the underscore itself is not shown."""
    parts, at = [], 0
    for found in RTE_SUBSCRIPT_PARTS.finditer(text):
        if found.start() > at:
            parts.append((text[at:found.start()], False))
        parts.append((found.group(1) or found.group(2), True))
        at = found.end()
    if at < len(text):
        parts.append((text[at:], False))
    return parts


def rte_draw_subscript_text(canvas, x, y, text, anchor="center", font="TkDefaultFont", **options):
    """Draw the text on one line at (x, y) ("w", "center" or "e") with real subscripts: smaller and lower.  A stand-in
    canvas, or a text with no subscript, gets one plain create_text."""
    parts = rte_subscript_parts(str(text))
    if not isinstance(canvas, tk.Widget) or not any(lowered for _piece, lowered in parts):
        canvas.create_text(x, y, text=text, anchor=anchor, **({"font": font} if isinstance(canvas, tk.Widget) else {}), **options)
        return
    fonts = canvas.__dict__.setdefault("_rte_subscript_fonts", {})     # kept: Tk drops a font with its object
    if str(font) not in fonts:
        base, small = tkfont.Font(root=canvas, font=font), tkfont.Font(root=canvas, font=font)
        small.configure(size=int(round(base.actual("size") * RTE_SUBSCRIPT_SIZE)) or base.actual("size"))
        fonts[str(font)] = (base, small)
    base, small = fonts[str(font)]
    widths = [(small if lowered else base).measure(piece) for piece, lowered in parts]
    at = x - (sum(widths) / 2 if anchor == "center" else sum(widths) if anchor == "e" else 0)
    drop = round(base.metrics("linespace") * RTE_SUBSCRIPT_DROP)
    for (piece, lowered), width in zip(parts, widths):
        canvas.create_text(at, y + (drop if lowered else 0), text=piece, anchor="w", font=small if lowered else base, **options)
        at += width


def rte_subscript_label(parent, text, style="TLabel", level=False):
    """A label that shows the text with real subscripts (a small canvas in the style's font and colours); an ordinary
    label when the text has none or the parent is a window-free stand-in.  level: one height for every text, with or
    without subscripts, so that the frames of boxes side by side are in line (user, 2026-12-20: "align here pls.")."""
    if not isinstance(parent, tk.Widget) or not level and not any(lowered for _piece, lowered in rte_subscript_parts(text)):
        return ttk.Label(parent, text=text)
    looks = ttk.Style(parent)
    font = looks.lookup(style, "font") or "TkDefaultFont"
    canvas = tk.Canvas(parent, highlightthickness=0, borderwidth=0, background=str(looks.lookup(style, "background") or looks.lookup("TFrame", "background") or parent.winfo_toplevel().cget("background")))
    if level:       # the height of a text with a subscript
        rte_draw_subscript_text(canvas, 0, 0, "X_2", anchor="w", font=font)
        _left, top, _right, bottom = canvas.bbox("all")
        canvas.delete("all")
    rte_draw_subscript_text(canvas, 0, 0, text, anchor="w", font=font, fill=str(looks.lookup(style, "foreground") or "black"))
    box = canvas.bbox("all")
    if not level:
        top, bottom = box[1], box[3]
    canvas.move("all", 1 - box[0], 1 - top)
    canvas.configure(width=box[2] - box[0] + 2, height=bottom - top + 2)
    return canvas


# matplotlib's turbo at 0, 1/32, ... 1; the decks' field colours are turbo(0.08 + 0.84 k / (n - 1)) for the k-th of n
# fields rounded to 100 Oe, the lowest first (1-Transport-RT/process/scripts/shhv_wide_slide.py, shhv_v2w_angle.py).
RTE_AUTO_TURBO = ("#30123b", "#392a73", "#4040a2", "#4456c7", "#466be3", "#4680f6", "#4294ff", "#37a8fa", "#28bceb", "#1ccdd8", "#18ddc2", "#1fe9af", "#32f298", "#4ef97d", "#6dfe62", "#8bff4b", "#a4fc3c",
                  "#b9f635", "#cdec34", "#dfdf37", "#eecf3a", "#f8be39", "#fdac34", "#fe962b", "#fb7e21", "#f46617", "#eb500e", "#df3f08", "#d02f05", "#be2102", "#a91601", "#920b01", "#7a0403")
RTE_AUTO_COLORBAR_WIDTH = 62


def rte_auto_turbo(fraction: float) -> str:
    at = min(max(float(fraction), 0.0), 1.0) * (len(RTE_AUTO_TURBO) - 1)
    low = min(int(at), len(RTE_AUTO_TURBO) - 2)
    a, b = (tuple(int(RTE_AUTO_TURBO[index][n:n + 2], 16) for n in (1, 3, 5)) for index in (low, low + 1))
    return "#" + "".join(f"{round(x + (y - x) * (at - low)):02x}" for x, y in zip(a, b))


def rte_auto_field_colors(fields_oe) -> dict:
    """{field rounded to 100 Oe: colour}, the lowest field first (dark blue) and the highest last (dark red)."""
    fields = sorted({round(float(field), -2) for field in fields_oe})
    return {field: rte_auto_turbo(0.08 + 0.84 * index / max(len(fields) - 1, 1)) for index, field in enumerate(fields)}


def rte_auto_draw_colorbar(canvas, field_colors) -> None:
    """The fields' colours as a bar of equal steps, the highest field on top, each step with its field in kOe (at most
    about eight written); empty before the field sequence."""
    if not callable(getattr(canvas, "create_rectangle", None)) or not callable(getattr(canvas, "delete", None)):
        return
    canvas.delete("all")
    height, fields = canvas.winfo_height(), sorted(field_colors)
    if height <= 60 or not fields:
        return
    top, bottom, left, bar = 14, 44, 2, 12       # the plot's own top and bottom
    step = (height - top - bottom) / len(fields)
    every = max(1, math.ceil(len(fields) / 8))
    for index, field in enumerate(fields):
        y = height - bottom - (index + 1) * step
        canvas.create_rectangle(left, y, left + bar, y + step, fill=field_colors[field], outline="")
        if (len(fields) - 1 - index) % every == 0:
            canvas.create_line(left + bar, y + step / 2, left + bar + 3, y + step / 2, fill="#222222")
            canvas.create_text(left + bar + 5, y + step / 2, text=f"{field / 1000.0:g}", anchor="w", fill="#222222")
    canvas.create_rectangle(left, top, left + bar, height - bottom, outline="#222222")
    canvas.create_text(left, height - bottom + 12, text="H (kOe)", anchor="w", fill="#222222")


RTE_AUTO_DL_Y_SPAN = 0.05       # of A (10⁻³): the damping-like plot's fixed y-range (user, 2026-12-19: "y-range fix at 0.05 pls for damping-like")
RTE_AUTO_DL_Y_TICK = 0.01


def rte_auto_fixed_y(low: float, high: float, span: float, tick: float):
    """A y-axis exactly ``span`` high with ticks every ``tick`` that holds low ... high, about their middle:
    (minimum, maximum, ticks, tick), starting on a tick where such an axis holds both; None when they are further apart
    than the span (the axis then follows the data)."""
    if not (math.isfinite(low) and math.isfinite(high)) or high - low > span:
        return None
    steps = round(span / tick)
    first = round(((low + high) / 2 - span / 2) / tick)
    first = min(first, math.floor(low / tick + 1e-9))               # the lowest value is on the axis
    first = max(first, math.ceil(high / tick - 1e-9) - steps)       # ... and the highest
    if first * tick > low + 1e-9 * tick or (first + steps) * tick < high - 1e-9 * tick:     # no such axis on the ticks: about the middle, the ticks inside
        bottom = (low + high) / 2 - span / 2
        return bottom, bottom + span, [round(index * tick, 10) for index in range(math.ceil(bottom / tick - 1e-9), math.floor((bottom + span) / tick + 1e-9) + 1)], tick
    ticks = [round((first + index) * tick, 10) for index in range(steps + 1)]
    return ticks[0], ticks[-1], ticks, tick


def rte_auto_draw_line_plot(canvas, points, line, x_label, y_label, text, grid, y_span=None, y_tick=None) -> None:
    """Points (x, y, used: filled; else hollow), the fitted line (slope, intercept) and its result on a canvas."""
    if not callable(getattr(canvas, "create_line", None)) or not callable(getattr(canvas, "delete", None)):
        return
    canvas.delete("all")
    width, height = canvas.winfo_width(), canvas.winfo_height()
    if width <= 1 or height <= 1:
        return
    left, right, top, bottom = 86, 24, 14, 44
    plot_width, plot_height = max(1, width - left - right), max(1, height - top - bottom)
    grid(canvas, left, top, plot_width, plot_height)
    canvas.create_rectangle(left, top, left + plot_width, top + plot_height, outline="#444444")
    rte_draw_subscript_text(canvas, left + plot_width / 2, height - 12, x_label)
    canvas.create_text(16, top + plot_height / 2, text=y_label, angle=90)
    points = [(float(x), float(y), keep, (more or (None,))[0] or "#1976a3") for x, y, keep, *more in points if math.isfinite(x) and math.isfinite(y)]
    if not points:
        canvas.create_text(left + plot_width / 2, top + plot_height / 2, text="Waiting for a field's sweep", fill="#666666")
        return
    x_min, x_max, x_ticks, x_step = nice_linear_ticks(0.0 if line and line[1] == 0.0 else min(p[0] for p in points), max(p[0] for p in points))
    ys = [p[1] for p in points] + ([line[0] * x + line[1] for x in (x_min, x_max)] if line else [])
    y_min, y_max, y_ticks, y_step = (y_span and rte_auto_fixed_y(min(ys), max(ys), y_span, y_tick or y_span / 5)) or nice_linear_ticks(min(ys), max(ys))
    to_x = lambda x: left + (x - x_min) / (x_max - x_min) * plot_width
    to_y = lambda y: top + (y_max - y) / (y_max - y_min) * plot_height
    for index, value in enumerate(x_ticks):
        canvas.create_line(to_x(value), top + plot_height, to_x(value), top + plot_height + 4)
        canvas.create_text(to_x(value), top + plot_height + 15, text=format_nice_tick(value, x_step), anchor="w" if index == 0 else "e" if index == len(x_ticks) - 1 else "center")
    for value in y_ticks:
        canvas.create_line(left - 4, to_y(value), left, to_y(value))
        canvas.create_text(left - 7, to_y(value), text=format_nice_tick(value, y_step), anchor="e")
    if line:
        canvas.create_line(to_x(x_min), to_y(line[0] * x_min + line[1]), to_x(x_max), to_y(line[0] * x_max + line[1]), fill="#d32f2f", width=2)
    for x, y, keep, color in points:
        canvas.create_oval(to_x(x) - 4, to_y(y) - 4, to_x(x) + 4, to_y(y) + 4, fill=color if keep else "white", outline=color)
    if text:
        rte_draw_subscript_text(canvas, left + 8, top + 10, text, anchor="w", fill="#d32f2f")


def rte_auto_draw_fit_plot(canvas, points, fit, color, latest, grid, warning="", alpha0=0.0, stage_range=(-360.0, 0.0)) -> None:
    """One field's V_2ω points (stage angle, V), the whole fit in black and its four terms, without the offset."""
    if not callable(getattr(canvas, "create_line", None)) or not callable(getattr(canvas, "delete", None)):
        return
    canvas.delete("all")
    width, height = canvas.winfo_width(), canvas.winfo_height()
    if width <= 1 or height <= 1:
        return
    left, right, top, bottom = 70, 20, 32, 44
    plot_width, plot_height = max(1, width - left - right), max(1, height - top - bottom)
    grid(canvas, left, top, plot_width, plot_height)
    canvas.create_rectangle(left, top, left + plot_width, top + plot_height, outline="#444444")
    canvas.create_text(left + plot_width / 2, height - 12, text="Stage angle (°)")
    stages = [stage for stage, _value in points]
    x_min, x_max, x_ticks, x_step = angle_axis_ticks(min([*stage_range, *stages]), max([*stage_range, *stages]))
    to_x = lambda stage: left + (stage - x_min) / (x_max - x_min) * plot_width
    for value in x_ticks:
        canvas.create_line(to_x(value), top + plot_height, to_x(value), top + plot_height + 4)
        canvas.create_text(to_x(value), top + plot_height + 15, text=format_nice_tick(value, x_step))
    if fit is None or not points:
        canvas.create_text(left + plot_width / 2, top + plot_height / 2, text="Waiting for a field's sweep", fill="#666666")
        return
    volts = fit["current_ma"] * 1e-3        # V per ohm: the fit is of V / I_rms
    drawn = [x_min + (x_max - x_min) * n / 120.0 for n in range(121)]
    rows = [rte_auto_model_row(rte_auto_fit_alpha(stage, alpha0)) for stage in drawn]
    terms = [[fit[name] * volts * row[index] for row in rows] for index, (name, *_rest) in enumerate(RTE_AUTO_TERMS)]
    whole = [sum(values) for values in zip(*terms)]
    shown = [(stage, value - fit["offset"] * volts) for stage, value in points]
    every = [value for _stage, value in shown] + whole + [value for term in terms for value in term]
    unit, factor = ("µV", 1e6) if max(abs(value) for value in every) >= 1e-6 else ("nV", 1e9)
    y_min, y_max, y_ticks, y_step = nice_linear_ticks(min(every) * factor, max(every) * factor)
    to_y = lambda value: top + (y_max - value * factor) / (y_max - y_min) * plot_height
    rte_draw_subscript_text(canvas, left, 14, f"{fit['field_oe']:.0f} Oe{' (latest)' if latest else ''}, rms {fit['residual'] * volts * 1e9:.0f} nV; click: next field", anchor="w")
    canvas.create_text(14, top + plot_height / 2, text=f"Y - offset ({unit})", angle=90)
    for value in y_ticks:
        canvas.create_line(left - 4, to_y(value / factor), left, to_y(value / factor))
        canvas.create_text(left - 7, to_y(value / factor), text=format_nice_tick(value, y_step), anchor="e")
    for (_name, _shape, shade, dash, _means), term in zip(RTE_AUTO_TERMS, terms):
        canvas.create_line(*(at for stage, value in zip(drawn, term) for at in (to_x(stage), to_y(value))), fill=shade, width=2, **({"dash": dash} if dash else {}))
    for stage, value in shown:
        canvas.create_oval(to_x(stage) - 3, to_y(value) - 3, to_x(stage) + 3, to_y(value) + 3, outline=color or "#1976a3")
    canvas.create_line(*(at for stage, value in zip(drawn, whole) for at in (to_x(stage), to_y(value))), fill="#000000", width=2)
    if warning:     # where the bad fit is seen (user, 2026-12-20, with such a plot: "fix it")
        canvas.create_text(left + plot_width / 2, top + 6, text=warning, fill="#c00000", width=plot_width - 12, anchor="n", justify="center")


def rte_auto_draw_terms(canvas, fit) -> None:
    """What A, B, C and D are, each with its colour in the plot above and the shown field's value (µΩ)."""
    if not callable(getattr(canvas, "create_line", None)) or not callable(getattr(canvas, "delete", None)):
        return
    canvas.delete("all")
    height = canvas.winfo_height()
    if canvas.winfo_width() <= 1 or height <= 1:
        return
    step = min(24.0, (height - 6) / 9.0)
    # One row (user, 2026-12-20: "one-row for this formula"); a narrow column leaves out V_2ω / I, a low one what the terms mean.
    explained = step >= 14
    rows = 1.85 if explained else 1.0
    step = step if explained else min(20.0, (height - 6) / 5.0)
    rte_draw_subscript_text(canvas, 10, step * 0.7, "R_2ω = " + ("V_2ω / I = " if canvas.winfo_width() >= 560 else "") + "A cos α + B cos 2α cos α + C cos 2α + D sin 2α + offset", anchor="w")
    for index, (name, shape, shade, dash, means) in enumerate(RTE_AUTO_TERMS):
        y = step * (1.9 + rows * index)
        canvas.create_line(10, y, 38, y, fill=shade, width=2, **({"dash": dash} if dash else {}))
        value = "" if fit is None else f"   {name} = {fit[name] * 1e6:+.1f} ± {fit[name + '_se'] * 1e6:.1f} µΩ"
        canvas.create_text(46, y, text=f"{name} {shape}{value}", anchor="w", fill=shade)
        if explained:
            rte_draw_subscript_text(canvas, 14, y + step * 0.85, means, anchor="w", fill="#444444")


RTE_AUTO_STATE_COLOURS = {"done": "#2e7d32", "running": "#1565c0", "waiting": "#5f6670"}
RTE_AUTO_GREY = "#5f6670"
RTE_AUTO_DETAIL_CHARS = 38      # "1000 G, 0.5 mA, 360° about the maximum"
RTE_AUTO_START_TEXT = "Connect, tick the safety box, then Start scan"


def rte_auto_status(step: int, stage_range, fields_count: int, fraction: float = 0.0, field=None, pre_pass: int = 1, one_w_ma=RTE_AUTO_1W_CURRENT_MA) -> dict:
    """The status box, as MS-fourState's: per step a large value ("waiting", the share done, "done"), a grey line with
    what the step is, and its state; the share of the whole workflow (a sweep at each field counts the same: 2 pre-scans + the fields + 1), the stage
    angle of the 2ω maximum, and one line that says what happens now.  ``step`` 0 is before the start, 4 after the last
    scan.  Step 1 is the two pre-scans in one entry (user, 2026-12-19: "merge pre-scan 1 & 2 to one step pls."):
    ``pre_pass`` says which of the two runs, ``fraction`` is that scan's share, the entry shows the two together."""
    fraction = min(1.0, max(0.0, float(fraction)))
    count = len(RTE_AUTO_SHOWN)
    if step == 1:
        fraction = (min(2, max(1, int(pre_pass))) - 1 + fraction) / 2.0
    sweeps = (2, max(1, fields_count), 1)
    whole = (sum(sweeps[:step - 1]) + sweeps[step - 1] * fraction) / sum(sweeps) if 1 <= step <= count else float(step > count)
    states = tuple("running" if number == step else "done" if number < step else "waiting" for number in range(1, count + 1))
    turn = f"stage {stage_range[0]:g}° to {stage_range[1]:g}°" if stage_range else "360° about the maximum"
    at = f"field {str(field).removesuffix(' again')} of {fields_count}{' again' if str(field).endswith(' again') else ''}" if step == 2 and field not in (None, "") else f"{fields_count} field(s)" if fields_count else "the field list"
    second = step > 1 or (step == 1 and pre_pass == 2)
    pre = (f"scan 2 of 2: {turn}" if second and stage_range else f"scan 1 of 2: {RTE_AUTO_PRE_FIELD_G} G, {RTE_AUTO_PRE_RANGE[0]}° to {RTE_AUTO_PRE_RANGE[1]}°" if step == 1
           else f"{RTE_AUTO_PRE_FIELD_G} G, {RTE_AUTO_PRE_RANGE[0]}° to {RTE_AUTO_PRE_RANGE[1]}°, then re-centred")
    details = (pre, f"{at}, {turn}", f"{RTE_AUTO_1W_FIELD_G} G, {one_w_ma} mA, {turn}")
    if 1 <= step <= count:
        now = (f"Step {step}/{count}, {RTE_AUTO_SHOWN[step - 1]}" + (f", scan {2 if second else 1} of 2" if step == 1 else "") + f": {100 * fraction:.0f} %"
               + (f", {at}" if step == 2 and field not in (None, "") else ""))
    else:
        now = RTE_AUTO_START_TEXT if step < 1 else "Finished"
    return dict(states=states, values=tuple(f"{100 * fraction:.0f} %" if state == "running" else state for state in states), details=details, whole=whole,
                whole_text=f"{100 * whole:.0f} %" if step else "not started", centre=f"stage {stage_range[2]:g}°" if stage_range else "--", now=now)


# ---- Auto-Switch-IP-FF (user, 2026-12-23: "add an Auto-switch-IP module between switch-IP and NLH. First it will scan PHE from 0
# to -360 to find out the angle which H || I. then at the H || I angle do the SSE scan. then H perpendicular to I angle do SSE
# scan. get the real zero field point and delta-V at the real zero field point. Finally at the real zero field point use
# switch-IP function to gradually increase the pulse current, let's say +500G, +-2mA, -500G, +-4mA,+500G, +-6mA to see how the
# voltage evolves"; "show the PHE, two SSE, and two Switch: one is pulse field to see the switch ratio and the other is direct
# switch loop plot pls. five figure pls.").  Five ordinary scans with one question and one folder; their settings are the PHE,
# SSE and Switch-IP tabs' start values.
# Named Auto-Switch-IP-FF the same day (user: "rename it as Auto-Switch-IP-FF. FF means field-free pls."): the pulses are sent
# with no field but the one that makes the sample's own zero.
# Auto-Switch-OOP-FF (user, later the same day: "also add a similar module named Auto-switch-OOP-FF, it use AHE to read out."): the
# AHE loop with the field out of the plane in place of the PHE and the two SSE sweeps, and the same two pulse scans, read by the
# AHE (SR830-1 X, 1st harmonic).  Its values are the AHE and Switch-OOP tabs': -3 to 3 A in 0.1 A at 0.5 mA,
# +/-600 G, the stage at -360 deg.
# Its first scan (user, 2026-12-28: "add the scan and find full OOP, IP direction step to auto-switch-OOP-FF") is rte_asw_normal's.
# One entry a tab.  roles: what each scan is (phe, first, second or normal, ahe, then the two pulse scans states and loop); ranges: the
# scans' Start, End, Step; currents: the read currents, and read_current the one V of the pulse scans is read with; found: the
# scans before the pulses, whose results are kept for Repeat switch.
# Delay (user, 2026-12-24: "also add a delay time with default 10s, which is delay after pulse applied. After the delay time then to
# read the SSE voltage."): from the pulse (or the field preset, where none is sent) to the read, at least the lock-ins' 5 time constants.
RTE_ASW_PULSE_BOXES = (("preset_g", "Field ±:", "G"), ("max_ma", "Max pulse:", "mA"), ("pulses", "Pulses ±:", "mA"), ("pulse_us", "Pulse:", "µs"), ("loop_max", "Loop ±:", "mA"), ("loop_step", "Loop step:", "mA"), ("delay_s", "Delay:", "s"))
# Every Auto-Switch tab starts with these (user, 2026-12-28, with a figure of the box: "default use this for all switch pls."; before,
# 500 G and 50 us on the IP tab, pulses to 16 mA and 1000 us on the OOP ones).
RTE_ASW_PULSE_DEFAULTS = dict(preset_g="600", max_ma="6", pulses="2, 4, 6", pulse_us="30", loop_max="6", loop_step="2", delay_s="10")
RTE_ASW_OOP_FF = dict(
    roles=("normal", "ahe", "states", "loop"), shown=("OOP/IP angle", "AHE", "Switch", "Switch loop"), run_names=("OOP-PHE", "AHE", "Switch-OOP", "Switch-OOP"),
    scans=(dict(mode="Angle+Field", harmonic="1", settle_s="0.5", acquire_s="2"), dict(mode="Field", harmonic="1", settle_s="0.5", acquire_s="2"), dict(mode="Switch", harmonic="1", acquire_s="10"), dict(mode="Switch-loop", harmonic="1", acquire_s="10")),
    angle_field_g="1000", ranges=dict(normal=("0", "-360", "5"), ahe=("-3", "3", "0.1")), turns_deg=(360.0, 0.0, 0.0, 0.0),
    currents=("i_ahe",), read_current="i_ahe", read_current_name="I_AHE", read_column="x_v", reads="X, V_ω",
    boxes=(("i_ahe", "I_AHE:", "mA"), ("stage", "H ⊥ film:", "°"), *RTE_ASW_PULSE_BOXES),
    defaults=dict(i_ahe="0.5", stage="-360", **RTE_ASW_PULSE_DEFAULTS),
    found="AHE", first_scans="OOP/IP angle, AHE", folder="AutoSwitchOOP-FF", setting="auto_switch_oop_ff", loop_name="AHE loop", angle_name="H ⊥ film at stage", pulse_place="at the AHE's stage angle", detail_chars=26,
    plot_titles=("1  OOP/IP angle: V_ω (SR830-1 X) vs stage angle", "2  AHE: V_ω (SR830-1 X) vs field", "3  Switch: V_ω after each field and pulse", "4  Switch loop: V_ω vs pulse current"))
# Auto-Switch-OOP (user, 2026-12-28: "add a new module named Auto-Switch-OOP which is the same as FF. but when do step3 & 4 switch it
# should be switched to the full in-plane angle and add a input asisted field sequence."): the pulses with the field in the plane, in each
# assist field of the list.  As the Switch-OOP tab's own states do it (-360 deg +/-600 G, -270 deg 100 G +/-17 mA, read at Zero G): the preset
# must be out of the plane to set M, so Switch-3 turns the stage for each amplitude, +90 deg from the AHE's angle for the pulses, and reads
# with the assist field off, at the real zero field, where the AHE's dV is.  Switch-4 is one Switch-loop an assist field, as the
# Switch-loop scan does it: pulsed and read in the field.
# The assist fields are counted from the real zero field (user, the same day: "add the real zero field to the assist fields automatically
# pls"): 100, -100 with a real zero of -50.7 G is set as 49.3 and -150.7 G on the LS475; 0 is field-free.
RTE_ASW_OOP = dict(
    RTE_ASW_OOP_FF, boxes=(*RTE_ASW_OOP_FF["boxes"], ("assist", "Assist field:", "G, from the real zero field")), defaults=dict(RTE_ASW_OOP_FF["defaults"], assist="100, -100"),
    folder="AutoSwitchOOP", setting="auto_switch_oop", pulse_place="with the field in the plane, the stage 90° from the AHE's angle",
    plot_titles=(*RTE_ASW_OOP_FF["plot_titles"][:2], "3  Switch: V_ω at the real zero after each field and pulse", "4  Switch loop: V_ω vs pulse current in each assist field"))
RTE_ASW_FLOWS = {
    "Auto-Switch-IP-FF": dict(
        roles=("phe", "first", "second", "states", "loop"), shown=("PHE", "SSE, angle 1", "SSE, angle 2", "Switch", "Switch loop"),
        run_names=("PHE", "SSE", "SSE", "Switch-IP", "Switch-IP"),       # the SSE runs with their stage angle: SSE_-89deg_<date>_<time>
        scans=(dict(mode="Angle+Field", harmonic="1", settle_s="0.5", acquire_s="2"), dict(mode="Field", harmonic="2", settle_s="0.5", acquire_s="2"), dict(mode="Field", harmonic="2", settle_s="0.5", acquire_s="2"),
               dict(mode="Switch", harmonic="2", acquire_s="10"), dict(mode="Switch-loop", harmonic="2", acquire_s="10")),
        angle_field_g="1000", ranges=dict(phe=("0", "-360", "5"), first=("-2", "2", "0.05"), second=("-2", "2", "0.05")), turns_deg=(360.0, 180.0, 90.0, 90.0, 0.0),
        currents=("i_phe", "i_2w"), read_current="i_2w", read_current_name="I_2ω", read_column="y_v", reads="X for the PHE, Y for V_2ω",
        boxes=(("i_phe", "I_PHE:", "mA"), ("i_2w", "I_2ω:", "mA"), *RTE_ASW_PULSE_BOXES),
        defaults=dict(i_phe="0.5", i_2w="1.5", **RTE_ASW_PULSE_DEFAULTS),
        found="PHE/SSE", first_scans="PHE, SSE at two angles", folder="AutoSwitchIP-FF", setting="auto_switch_ip_ff", loop_name="H ∥ I loop", angle_name="H ∥ I at stage", pulse_place="at the H ∥ I angle", detail_chars=19,
        plot_titles=("1  PHE: V_ω (SR830-1 X) vs stage angle", "2  SSE at angle 1: V_2ω (SR830-1 Y) vs field", "3  SSE at angle 2: V_2ω (SR830-1 Y) vs field",
                     "4  Switch: V_2ω after each field and pulse", "5  Switch loop: V_2ω vs pulse current")),
    "Auto-Switch-OOP-FF": RTE_ASW_OOP_FF,
    "Auto-Switch-OOP": RTE_ASW_OOP,
}
RTE_ASW_TABS = tuple(RTE_ASW_FLOWS)
RTE_ASW_MAX_ASSIST = 10
RTE_ASW_FIELD_S = 8.0       # finding one field takes at least about this long (for the expected time)
RTE_ASW_ASSIST_COLOURS = ("#c0392b", "#1f5fa6", "#e08a00", "#2e8b57", "#7d3c98", "#16a2b8", "#8b5a2b", "#d81b8c", "#556b2f", "#222222")
RTE_ASW_ANGLE_ROLES = ("phe", "normal")       # the scans over the stage angle
RTE_ASW_MAX_PULSES = 20
RTE_ASW_MAX_DELAY_S = 3600.0
RTE_ASW_STAGE_TOLERANCE_DEG = 0.1
# Which of the two angles is H ∥ I is judged from the two SSE sweeps (user, 2026-12-23: "some times you cannot distinguish the H || I
# and H |- I, so you can judge it after the two angle SSE results come out."): the loop of H ∥ I is odd about its centre, that of
# H ⊥ I even.  Mismatch odd / even: 0.06-0.27 with H ∥ I, 1.3-8.7 with H ⊥ I on the seven crosses swept at both angles (B23A, B26B),
# 11 times or more apart on each.  H ∥ I is the sweep whose even mismatch exceeds its odd one by more (review, 2026-12-23: right in
# every trial with 40-80 nV of noise added); it must also be odd by this factor, and be ahead of the other sweep by more than its
# own odd mismatch, else it is not clear and no pulse is sent.
RTE_ASW_MIN_ODD_FACTOR = 1.5
# The first angle is taken in (-175°, 5°], so the second, 90° further, is in (-265°, -85°]: B26B 0B's -89° and -179°, as measured by hand on 2026-12-05.
RTE_ASW_FIRST_HIGHEST_DEG = 5.0
RTE_ASW_MAX_ZERO_G = 150.0       # a loop centre further out is not believed (saved sweeps: -8 to -102 G)
RTE_ASW_BLUE = "#1f5fa6"
RTE_ASW_RED = "#c0392b"
RTE_ASW_GREY = "#7f8c8d"


class RteAswTab:
    """What one Auto-Switch tab has of its own: its boxes, buttons, plots, results (data) and kept results."""


def rte_asw_switch_steps(flow) -> tuple:
    """The numbers of the two pulse scans, Switch-4 and Switch-5 or Switch-3 and Switch-4."""
    return tuple(number for number, role in enumerate(flow["roles"], 1) if role in ("states", "loop"))


def rte_asw_sse_steps(flow) -> tuple:
    """The numbers of the field sweeps before the pulses: the two SSE sweeps, SSE-2 and SSE-3, or the AHE, AHE-2."""
    return tuple(number for number, role in enumerate(flow["roles"], 1) if role in ("first", "second", "ahe"))


def rte_asw_sweep_name(flow) -> str:
    return "AHE" if "ahe" in flow["roles"] else "SSE"


def rte_asw_role(auto) -> str:
    return auto["flow"]["roles"][auto["step"] - 1]


def rte_asw_pulse_angle(angles) -> float:
    return angles["stage_deg"] if "stage_deg" in angles else angles["parallel_deg"]


def rte_asw_switch_angle(flow, angles) -> float:
    """The stage angle the pulses are sent at: the AHE's (or H ∥ I), or with assist fields the in-plane one +90° from it, always the same
    side of the current; a turn less where the cable does not allow it."""
    angle = rte_asw_pulse_angle(angles)
    if "assist" not in flow["defaults"]:
        return angle
    return round(angle + 90.0 - 360.0 * (angle + 90.0 > NEWMARK_CABLE_LIMIT_DEG), 1)


def rte_asw_assist_targets(plan, zero_g) -> tuple:
    """The assist fields as LS475 readings: the typed ones are counted from the real zero field."""
    return tuple(round(field + zero_g, 1) for field in plan["assist"])


def rte_asw_signed(percent) -> str:
    return f"{round(percent):+d} %"       # never -0 %


def rte_asw_fields_text(fields) -> str:
    return ", ".join(f"{field:+g}" for field in fields)


def rte_asw_read_loop(data) -> dict:
    """The loop the switching is compared with: H ∥ I of the SSE sweeps, or the AHE's; {} before it is measured."""
    sweeps = data.get("sweeps") or {}
    return sweeps.get("parallel") or sweeps.get("ahe") or {}


def rte_asw_angles(stages_deg, resistances) -> dict:
    """The two stage angles, 90° apart, at which the field is along and across the current, from the 1ω scan: the zeros of
    R_PHE sin 2α, α = -stage - α0.  Which is which needs the sign of R_PHE, so it is judged from the sweeps (rte_asw_both_sweeps);
    the first angle is H ∥ I when R_PHE is negative, as in the PHE runs of B23B and B26B up to 2026-12-20."""
    if len(stages_deg) < RTE_AUTO_MIN_POINTS or max(stages_deg) - min(stages_deg) < RTE_AUTO_MIN_SPAN_DEG:
        raise ValueError(f"the PHE scan has {len(stages_deg)} points; {RTE_AUTO_MIN_POINTS} over {RTE_AUTO_MIN_SPAN_DEG:g}° are needed")
    basis = [(1.0, *(f(order * math.radians(-stage)) for order in range(1, 5) for f in (math.cos, math.sin))) for stage in stages_deg]
    found = rte_auto_least_squares(basis, resistances)
    left = math.sqrt(sum((value - sum(c * b for c, b in zip(found, row))) ** 2 for row, value in zip(basis, resistances)) / len(resistances))
    amplitude = math.hypot(found[3], found[4])
    if not amplitude > 2.0 * left:
        raise ValueError("the PHE scan has no clear sin 2α, so the two angles are not known")
    alpha0 = math.degrees(math.atan2(found[3], -found[4])) / 2.0
    first = round(RTE_ASW_FIRST_HIGHEST_DEG - (RTE_ASW_FIRST_HIGHEST_DEG + alpha0) % 180.0, 1)
    return dict(first_deg=first, second_deg=round(first - 90.0, 1), amplitude_ohm=amplitude, residual_ohm=left, fit=found)


# The first scan of Auto-Switch-OOP-FF (user, 2026-12-28: "add the scan and find full OOP, IP direction step to auto-switch-OOP-FF"),
# as the run they had made by hand (#93-OOP-PHE: 1000 G, 0 to -360 deg in 5 deg, 0.5 mA, 1w).  V_w is a square wave of the stage
# angle.  Its jumps are not the in-plane angle: M turns over only after the field has passed the plane, both times late in the
# sweep's direction.  The plateaus show the normal: M tilts a little towards the field, evenly about it.
RTE_ASW_NORMAL_CUTS_DEG = (30.0, 10.0)       # points nearer to the plane than this are left out: first widely (the lag is not known yet)
RTE_ASW_NORMAL_MAX_ERROR_DEG = 5.0       # with 10, model films with hardly curved levels passed up to 50 deg wrong
RTE_ASW_NORMAL_MAX_LAG_DEG = 60.0
RTE_ASW_NORMAL_MAX_BAD = 4       # single bad readings left out, at most


def rte_asw_tilt(away, ratio) -> float:
    """The angle of M from its easy direction (the film's normal), radians, for a field ``away`` radians from that direction and
    ``ratio`` = H / H_k: the least of -ratio cos(away - tilt) + sin² tilt / 2, between 0 and ``away``."""
    low, high = min(0.0, away), max(0.0, away)
    tilt = ratio * math.sin(away) / (1.0 + ratio)
    for _ in range(12):
        slope = ratio * math.cos(tilt - away) + math.cos(2.0 * tilt)
        moved = tilt - (ratio * math.sin(tilt - away) + 0.5 * math.sin(2.0 * tilt)) / slope if slope > 1e-6 else (low + high) / 2.0
        moved = min(max(moved, low), high)
        if abs(moved - tilt) < 1e-10:
            break
        tilt = moved
    return tilt


def rte_asw_normal_row(stage, share, upper, normal, ratio) -> tuple:
    """The fit's terms at one point: offset, M along the normal (AHE), the parts M's tilt adds (the second: the planar Hall effect), and a
    drift in time (``share``: -1 to 1), straight and curved."""
    tilt = rte_asw_tilt(math.radians((stage - normal - (0.0 if upper else 180.0) + 180.0) % 360.0 - 180.0), ratio)
    return 1.0, (1.0 if upper else -1.0) * math.cos(tilt), 10.0 * math.sin(tilt) * math.cos(tilt), 10.0 * math.sin(tilt) ** 2, share, share * share


def rte_asw_spikes(values, upper) -> set:
    """The numbers of single readings far off the line between their neighbours on the same level."""
    bad, ordered = set(), sorted(values)
    apart = ordered[-1 - len(ordered) // 10] - ordered[len(ordered) // 10]
    while len(bad) <= RTE_ASW_NORMAL_MAX_BAD:
        off = {}
        for side in (True, False):
            kept = [n for n in range(len(values)) if upper[n] is side and n not in bad]
            for before, n, after in zip(kept, kept[1:], kept[2:]):
                if after - before <= 4:
                    off[n] = abs(values[n] - values[before] - (values[after] - values[before]) * (n - before) / (after - before))
        inside = {n: size for n, size in off.items() if all(upper[m] is upper[n] for m in range(max(0, n - 3), min(len(upper), n + 4)))}        # beside a jump M turns over in part
        worst = max(inside, key=inside.get, default=None)
        if worst is None or inside[worst] <= max(1e-3 * apart, 8.0 * 1.4826 * sorted(inside.values())[len(inside) // 2]):
            break
        bad.add(worst)
    return bad


def rte_asw_normal(points, field_g) -> dict:
    """The stage angle of the film's normal (H ⊥ film, OOP; the high plateau's) from V_ω of a whole turn, with its standard error and
    H_k.  ValueError where the turn is not two flat levels half a turn apart, or they do not show the normal."""
    stages, values = [float(stage) for stage, _value in points], [float(value) for _stage, value in points]
    if len(points) < 2 * RTE_AUTO_MIN_POINTS or max(stages) - min(stages) < RTE_AUTO_MIN_SPAN_DEG:
        raise ValueError(f"the angle scan has {len(points)} points; {2 * RTE_AUTO_MIN_POINTS} over {RTE_AUTO_MIN_SPAN_DEG:g}° are needed")
    count, ordered = len(points), sorted(values)
    middle = (ordered[count // 10] + ordered[-1 - count // 10]) / 2.0
    upper = [sorted(values[max(0, n - 1):n + 2])[1] > middle if 0 < n < count - 1 else values[n] > middle for n in range(count)]        # one bad reading is no jump
    levels = [sorted(value for value, high in zip(values, upper) if high is side) for side in (True, False)]
    top, bottom = (level[len(level) // 2] if level else middle for level in levels)
    jumps = [n for n in range(1, count) if upper[n] != upper[n - 1]]
    at = [(stages[n] + stages[n - 1]) / 2.0 for n in jumps]
    between = sum(min(abs(value - top), abs(value - bottom)) > 0.25 * (top - bottom) for value in values)
    ends = [abs(at[0] - stages[0]), abs(stages[-1] - at[-1])] if at else [360.0]        # one jump only where the scan starts just after the plane
    if len(jumps) not in (1, 2, 3) or any(abs(abs(b - a) - 180.0) > 25.0 for a, b in zip(at, at[1:])) or max(ends) > 180.0 + RTE_ASW_NORMAL_MAX_LAG_DEG or between > 0.1 * count:
        raise ValueError("the angle scan does not show two flat levels with a jump every half turn, so the film's normal is not known"
                         + (f" (jumps near {', '.join(f'{angle:.0f}°' for angle in at)})" if 0 < len(jumps) < 6 else ""))
    turn = [math.radians(stage + (0.0 if high else 180.0)) for stage, high in zip(stages, upper)]
    normal, ratio = math.degrees(math.atan2(sum(map(math.sin, turn)), sum(map(math.cos, turn)))), 0.12
    share = [2.0 * n / (count - 1) - 1.0 for n in range(count)]
    beside = {n + side for n in jumps for side in (-1, 0, 1)}        # M may be turned over in part there
    away = lambda n, normal: abs((stages[n] - normal - (0.0 if upper[n] else 180.0) + 180.0) % 360.0 - 180.0)

    def left(used, normal, log_ratio):
        rows = [rte_asw_normal_row(stages[n], share[n], upper[n], normal, math.exp(log_ratio)) for n in used]
        fit = rte_auto_least_squares(rows, [values[n] for n in used])
        return [values[n] - sum(c * b for c, b in zip(fit, row)) for n, row in zip(used, rows)], fit

    cost = lambda used, normal, log_ratio: sum(value * value for value in left(used, normal, log_ratio)[0])
    lowest, highest = math.log(0.005), math.log(0.8)
    bad = rte_asw_spikes(values, upper)
    if len(bad) > RTE_ASW_NORMAL_MAX_BAD:
        raise ValueError(f"{len(bad)} readings of the angle scan are far off its two levels")
    for cut in RTE_ASW_NORMAL_CUTS_DEG:
        for _ in range(6):
            used = [n for n in range(count) if n not in beside and n not in bad and away(n, normal) <= 90.0 - cut]
            if len(used) < RTE_AUTO_MIN_POINTS:
                raise ValueError("the angle scan has too few points on its two levels")
            before, best = normal, None
            for start in (math.log(ratio), math.log(0.05), math.log(0.3)):
                here, steps = [normal, start], [4.0, 0.5]
                least = cost(used, *here)
                while steps[0] > 0.01:
                    tries = [(here[0] + a * steps[0], min(max(here[1] + b * steps[1], lowest), highest)) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))]
                    found, trial = min((cost(used, *trial), trial) for trial in tries)
                    if found < least:
                        least, here = found, list(trial)
                    else:
                        steps = [step / 2.0 for step in steps]
                if best is None or least < best[0]:
                    best = least, here
            normal, ratio = best[1][0], math.exp(best[1][1])
            if abs(normal - before) < 0.05:
                break
    residuals, fit = left(used, normal, math.log(ratio))
    rms = math.sqrt(sum(value * value for value in residuals) / max(1, len(used) - 8))
    slopes = []
    for by in ((0.5, 0.0), (0.0, 0.05)):
        ahead, behind = (left(used, normal + sign * by[0], math.log(ratio) + sign * by[1])[0] for sign in (1, -1))
        slopes.append([(a - b) / (2.0 * sum(by)) for a, b in zip(ahead, behind)])
    (a, b), (_b, c) = [[sum(x * y for x, y in zip(one, other)) for other in slopes] for one in slopes]
    error = rms * math.sqrt(c / (a * c - b * b)) if a * c > b * b * (1.0 + 1e-9) else float("inf")
    if not error <= RTE_ASW_NORMAL_MAX_ERROR_DEG:
        raise ValueError(f"the two levels of the angle scan are too flat, or too noisy, to show the film's normal (its error would be {error:.0f}°)")
    way = 1.0 if stages[-1] > stages[0] else -1.0
    lags = [way * ((angle - normal + 90.0) % 180.0 - 90.0) + 90.0 for angle in at]        # how far after the plane M turned over
    lags = [lag - 180.0 if lag > 120.0 else lag for lag in lags]
    step = max(abs(b - a) for a, b in zip(stages, stages[1:]))
    if not all(-step - RTE_ASW_NORMAL_MAX_ERROR_DEG <= lag <= RTE_ASW_NORMAL_MAX_LAG_DEG for lag in lags):
        raise ValueError(f"the jumps of the angle scan do not fit the film's normal its levels show (stage {normal:.0f}°)")
    return dict(normal_deg=normal, error_deg=error, anisotropy_field_g=float(field_g) / ratio, residual_v=rms, lag_deg=sum(lags) / len(lags), fit=fit, step_v=top - bottom, middle_v=middle, field_g=float(field_g))


def rte_asw_normal_angles(found, typed) -> dict:
    """What the workflow uses and shows: the stage angle with the field out of the plane on the typed angle's side of the film (the other
    side would turn the AHE's sign), the nearest one the cable allows; and the angles with the field out of and in the plane."""
    normal = found["normal_deg"]
    sides = [round(normal + 180.0 * n, 1) for n in range(-5, 6)]
    stage = min((angle for angle in sides if abs(angle) <= NEWMARK_CABLE_LIMIT_DEG and abs((angle - typed + 180.0) % 360.0 - 180.0) <= 90.0), key=lambda angle: abs(angle - typed))
    within = lambda angles: [angle for angle in sorted(angles, reverse=True) if -360.0 <= angle <= 0.0]
    return dict(found, stage_deg=stage, typed_deg=typed, out_of_plane_deg=within(sides), in_plane_deg=within(round(angle + 90.0, 1) for angle in sides))


def rte_asw_normal_curve(points, found) -> list:
    """The fit of rte_asw_normal between the scan's points, in pieces: one a level."""
    pieces, side = [], None
    for n, (stage, value) in enumerate(points):
        upper = value > found["middle_v"]
        if upper is not side:
            pieces.append([])
        side = upper
        row = rte_asw_normal_row(stage, 2.0 * n / max(1, len(points) - 1) - 1.0, upper, found["normal_deg"], found["field_g"] / found["anisotropy_field_g"])
        pieces[-1].append((stage, sum(c * b for c, b in zip(found["fit"], row))))
    return pieces


def rte_asw_branches(points):
    """The field-down and the field-up branch of a there-and-back sweep, each sorted by field."""
    if len(points) < 20:
        raise ValueError(f"the sweep has only {len(points)} points")
    fields = [field for field, _value in points]
    turn = min((fields.index(min(fields)), fields.index(max(fields))), key=lambda index: abs(index - (len(fields) - 1) / 2.0))
    first, second = points[:turn + 1], points[turn:]
    if min(len(first), len(second)) < 10:
        raise ValueError("the sweep does not go there and back")
    down, up = (first, second) if first[0][0] > first[-1][0] else (second, first)
    return sorted(down), sorted(up)


def rte_asw_at(branch, field) -> float:
    """The branch's value at the field, between its neighbouring points."""
    for (x0, y0), (x1, y1) in zip(branch, branch[1:]):
        if x0 <= field <= x1:
            return y0 if x1 == x0 else y0 + (y1 - y0) * (field - x0) / (x1 - x0)
    raise ValueError(f"{field:.0f} G is outside the sweep")


def rte_asw_half_level(branch) -> float:
    """Where the branch crosses the middle between its extremes (H ∥ I: M turns over), as the analysis script does."""
    values = [value for _field, value in branch]
    first, last = sorted((values.index(max(values)), values.index(min(values))))
    level = (max(values) + min(values)) / 2.0
    found = [x0 + (level - y0) * (x1 - x0) / (y1 - y0) for (x0, y0), (x1, y1) in zip(branch[first:last + 1], branch[first + 1:last + 1]) if (y0 - level) * (y1 - level) <= 0.0 and y1 != y0]
    if not found:
        raise ValueError("a branch of the sweep has no crossing")
    return sum(found) / len(found)


def rte_asw_dip(branch) -> float:
    """Where the branch is furthest from its median (H ⊥ I: a dip), the top of the parabola through the three points there."""
    values = [value for _field, value in branch]
    middle = sorted(values)[len(values) // 2]
    k = max(range(1, len(values) - 1), key=lambda index: abs(values[index] - middle))
    (x0, y0), (x1, y1), (x2, y2) = branch[k - 1:k + 2]
    a = x2 * (y1 - y0) + x1 * (y0 - y2) + x0 * (y2 - y1)
    b = x2 * x2 * (y0 - y1) + x1 * x1 * (y2 - y0) + x0 * x0 * (y1 - y2)
    return min(max(-b / (2.0 * a), x0), x2) if a else x1


def rte_asw_mismatch(down, up, odd) -> float:
    """How badly the down branch is the up branch seen in reverse about a centre, odd (H ∥ I) or even (H ⊥ I); the best centre's."""
    low, high = max(down[0][0], up[0][0]), min(down[-1][0], up[-1][0])
    best = float("inf")
    for number in range(-37, 38):
        centre = (low + high) / 2.0 + 0.005 * number * (high - low)
        reach = min(high - centre, centre - low)
        steps = [reach * (n / 40.0 - 1.0) for n in range(81)]
        pairs = [(rte_asw_at(down, min(max(centre + h, low), high)), rte_asw_at(up, min(max(centre - h, low), high))) for h in steps]
        sums = [a + b if odd else a - b for a, b in pairs]
        offset = sum(sums) / len(sums)      # an even curve's too: a drift between the branches is not an odd loop (review, 2026-12-23)
        best = min(best, sum((value - offset) ** 2 for value in sums) / len(sums))
    return math.sqrt(best) / 2.0


def rte_asw_sweep(points, along) -> dict:
    """The real zero field (the mean of the two branches' crossings, H ∥ I, or dips, H ⊥ I) and ΔV there: down minus up."""
    down, up = rte_asw_branches(points)
    ends = [(rte_asw_half_level if along else rte_asw_dip)(branch) for branch in (down, up)]
    zero = sum(ends) / 2.0
    if abs(zero) > RTE_ASW_MAX_ZERO_G:
        raise ValueError(f"the centre of the sweep, {zero:.0f} G, is further than {RTE_ASW_MAX_ZERO_G:g} G from zero: not believed")
    levels = (rte_asw_at(down, zero), rte_asw_at(up, zero))
    return dict(zero_field_g=zero, branch_fields_g=ends, levels_v=levels, delta_v=levels[0] - levels[1], text=f"zero field {zero:.1f} G, ΔV {(levels[0] - levels[1]) * 1e6:+.3f} µV")


def rte_asw_both_sweeps(first, second) -> dict:
    """Which of the two sweeps is the H ∥ I one ("parallel_scan", 1 or 2), and both sweeps' zero field and ΔV."""
    shapes = [[rte_asw_mismatch(*rte_asw_branches(points), odd) for odd in (True, False)] for points in (first, second)]
    leads = [even - odd for odd, even in shapes]
    number = 1 if leads[0] > leads[1] else 2
    odd, even = shapes[number - 1]
    if not (even > RTE_ASW_MIN_ODD_FACTOR * odd and abs(leads[0] - leads[1]) > odd):
        raise ValueError("the two SSE sweeps do not show which angle is H ∥ I (odd / even mismatch " + " and ".join(f"{a * 1e9:.0f}/{b * 1e9:.0f} nV" for a, b in shapes) + ")")
    along, across = (first, second) if number == 1 else (second, first)
    found = rte_asw_sweep(along, True)
    if not abs(found["delta_v"]) > max(RTE_ASW_MIN_DELTA_V, 2.0 * odd):
        raise ValueError(f"the H ∥ I loop is not open at its centre (ΔV {found['delta_v'] * 1e9:+.0f} nV), so there is no ΔV to compare the switching with")
    try:
        other = rte_asw_sweep(across, False)        # for information
    except ValueError as error:
        other = dict(text=str(error))
    return dict(parallel=found, perpendicular=other, parallel_scan=number, mismatch_odd_even_v=shapes)


def rte_asw_ahe(points) -> dict:
    """The AHE loop's real zero field and ΔV there.  ValueError, and no pulse is sent, where the sweep is not an open loop, odd about
    its centre and closed at its ends (a drift, or a field too small to turn M over, opens the ends).  Checked on the AHE runs of
    B24B (2026-11-28 and 29): zero fields -51 to -79 G, ends apart by under 1 % of ΔV.  Review, 2026-12-23: one bad reading of the
    loop's height moved the zero field by up to 200 G, so each reading is the median of three neighbours (a loop's steps stay where
    they are; not for the SSE sweeps, whose real peaks are one or two points wide), noise alone passed now and then, and a gaussmeter
    at the end of its range moved the zero field."""
    points = list(points)
    fields, values = [field for field, _value in points], [value for _field, value in points]
    points = [(field, sorted(values[n - 1:n + 2])[1] if 0 < n < len(points) - 1 else values[n]) for n, field in enumerate(fields)]
    down, up = rte_asw_branches(points)
    steps, bends = sorted(abs(b - a) for a, b in zip(fields, fields[1:])), sorted(abs(a - 2.0 * b + c) for a, b, c in zip(values, values[1:], values[2:]))
    for end in (min(fields), max(fields)):
        if sum(abs(field - end) < 0.2 * steps[len(steps) // 2] for field in fields) > 3:       # the turn, or the start and the end: up to 3
            raise ValueError(f"the LS475 reads {end:.0f} G at several currents in a row: is its range large enough for this sweep?")
    noise = 1.4826 * bends[len(bends) // 2] / math.sqrt(6.0)
    odd, even = (rte_asw_mismatch(down, up, kind) for kind in (True, False))
    found = rte_asw_sweep(points, True)
    apart = max(abs(rte_asw_at(down, field) - rte_asw_at(up, field)) for field in (max(down[0][0], up[0][0]), min(down[-1][0], up[-1][0])))
    if not (even > RTE_ASW_MIN_ODD_FACTOR * odd and abs(found["delta_v"]) > max(RTE_ASW_MIN_DELTA_V, 2.0 * odd, RTE_ASW_MIN_NOISE_FACTOR * noise)):
        raise ValueError(f"the AHE sweep is not an open loop (ΔV {found['delta_v'] * 1e6:+.3f} µV at its centre, odd / even mismatch {odd * 1e6:.3f}/{even * 1e6:.3f} µV), so there is no ΔV to compare the switching with")
    if not abs(found["delta_v"]) > RTE_ASW_MIN_CLOSED_FACTOR * apart:
        raise ValueError(f"the AHE loop is not closed at its ends (its branches are {apart * 1e6:.3f} µV apart there, ΔV {found['delta_v'] * 1e6:+.3f} µV): a drift, or the field does not turn all of M over")
    return dict(found, mismatch_odd_even_v=(odd, even), ends_apart_v=apart, noise_v=noise)


RTE_ASW_MIN_CLOSED_FACTOR = 5.0
RTE_ASW_MIN_NOISE_FACTOR = 5.0
RTE_ASW_MIN_DELTA_V = 5e-8      # 50 nV: the readings' noise is 10-40 nV


def rte_asw_states(plan, angle_deg, zero_g, pulse_angle_deg) -> tuple:
    """The Switch scan's states: for each amplitude the field preset (+, -, + ...; no pulse), then +pulse and -pulse at the real zero
    field, or, once for each assist field, in it, at the pulses' own stage angle.  Every state is read at the real zero field."""
    states = []
    for assist, number, pulse in ((assist, number, pulse) for assist in rte_asw_assist_targets(plan, zero_g) or (zero_g,) for number, pulse in enumerate(plan["pulses"])):
        for angle, field, current in ((angle_deg, plan["preset_g"] * (-1 if number % 2 else 1), 0.0), (pulse_angle_deg, assist, pulse), (pulse_angle_deg, assist, -pulse)):
            states.append(dict(state=len(states) + 1, angle_deg=float(angle), field_g=float(field), pulse_ma=float(current), width_s=plan["pulse_us"] * 1e-6))
    return tuple(states)


def rte_asw_ratios(reads, delta_v, plan=None) -> list:
    """|V(+pulse) - V(-pulse)| as a part of |ΔV| for each amplitude (its three states: preset, +, -).  In an assist field with its sign,
    which turns over with the field's where the current switches M."""
    assist = (plan or {}).get("assist") or ()
    found, by_state = [], {read["state"]: read for read in reads}       # by the state's number: a read left out shifts no other
    for start in range(0, max(by_state, default=0), 3):
        plus, minus = by_state.get(start + 2), by_state.get(start + 3)
        if plus is None or minus is None:
            continue
        change = plus["v"] - minus["v"]
        found.append(dict(state=start + 1, pulse_ma=plus["pulse_ma"], change_v=change, percent=100.0 * (change / abs(delta_v) if assist else abs(change / delta_v)), **(dict(assist_field_g=assist[start // (3 * len(plan["pulses"]))], target_field_g=plus["preset_g"]) if assist else {})))
    return found


def rte_asw_pulses_to(largest, step):
    # The pulse amplitudes of a typed Max pulse: the loop's step, twice it ... and the largest itself; None while no number is typed.
    try:
        largest, step = float(largest), float(step)
    except (TypeError, ValueError):
        return None
    if not (math.isfinite(largest) and math.isfinite(step) and largest > 0.0 and step > 0.0) or largest / step > 1000.0:
        return None
    return [step * number for number in range(1, math.ceil(largest / step - 1e-9))] + [largest]


# What the pulse scans need of the scans before them, and what their plots show: kept for Repeat switch.
def rte_asw_kept_data(flow) -> tuple:
    return (*(role for role in flow["roles"] if role not in ("states", "loop")), "angles", "sweeps")


def rte_asw_new_data(flow, plan, kept=None) -> dict:
    data = dict({role: [] for role in flow["roles"] if role != "states"}, reads=[], loops=[], compliance=[], compliance_unread=[], runs=[], plan=plan)
    if kept:
        data.update({key: kept[key] for key in rte_asw_kept_data(flow)}, runs=list(kept["runs"]), earlier=list(kept["results"]))
    return data


def rte_asw_kept_line(flow, kept) -> str:
    if not kept:
        return f"No {flow['found']} results kept: run Start scan, or load a run"
    if "zero_field_g" not in kept and "stage_deg" in kept["angles"]:
        return f"Kept: stage {kept['angles']['stage_deg']:g}°, no ΔV yet ({kept['name']})"
    if "zero_field_g" not in kept:
        return f"Kept: PHE angles {kept['angles']['first_deg']:g}° and {kept['angles']['second_deg']:g}°, no ΔV yet ({kept['name']})"
    return f"Kept: {'stage' if 'stage_deg' in kept['angles'] else 'H ∥ I'} {rte_asw_pulse_angle(kept['angles']):g}°, zero {kept['zero_field_g']:g} G, ΔV {kept['delta_v'] * 1e6:+.3f} µV ({kept['name']})"


def rte_asw_kept_from(tab, flow, summary, folder) -> dict:
    """The kept results of a saved summary; ValueError where it has none that a pulse may follow."""
    number = lambda value: isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)
    if not isinstance(summary, dict) or not str(summary.get("program", "")).endswith(tab):
        raise ValueError(f"this is not a summary of {tab}")
    angles, sweeps, zero, delta_v = summary.get("angles"), summary.get("sweeps"), summary.get("real_zero_field_g"), summary.get("delta_v_at_real_zero_field_v")
    ahe = "ahe" in flow["roles"]
    along = sweeps.get("ahe" if ahe else "parallel") if isinstance(sweeps, dict) else None
    if not (isinstance(angles, dict) and all(number(angles.get(key)) for key in (("stage_deg",) if ahe else ("first_deg", "second_deg", "parallel_deg", "perpendicular_deg"))) and isinstance(along, dict) and all(number(along.get(key)) for key in ("zero_field_g", "delta_v"))
            and len(along.get("levels_v") or ()) == 2 and all(number(value) for value in along["levels_v"]) and (ahe or sweeps.get("parallel_scan") in (1, 2) and isinstance(sweeps.get("perpendicular"), dict)) and number(zero) and number(delta_v) and delta_v):
        raise ValueError("it has no real zero field and ΔV: its AHE scan was not finished, or did not show them" if ahe else "it has no H ∥ I angle, real zero field and ΔV: its PHE and SSE sweeps were not finished, or did not show them")
    angle = rte_asw_pulse_angle(angles)
    if not -NEWMARK_CABLE_LIMIT_DEG <= angle <= (NEWMARK_CABLE_LIMIT_DEG if ahe else RTE_ASW_FIRST_HIGHEST_DEG) or abs(zero) > RTE_ASW_MAX_ZERO_G:
        raise ValueError(f"its {'stage' if ahe else 'H ∥ I'} angle ({angle:g}°) or real zero field ({zero:g} G) is outside what this workflow can find")
    points = lambda key: [(point[0], point[1]) for point in summary.get(key) or [] if len(point) == 2 and all(number(value) for value in point)]
    typed = summary.get("settings") or {}
    currents = {key: float(typed.get(key, "nan")) for key in flow["currents"]}
    if not all(math.isfinite(value) and value > 0.0 for value in currents.values()):
        raise ValueError("the read currents of its scans are missing")
    first = rte_asw_switch_steps(flow)[0] - 1        # how many runs come before the pulses
    runs = [""] * (ahe and "oop_ip_points" not in summary) + list(summary.get("runs") or [])        # before 2026-12-28 the AHE was the first scan
    return dict(currents, **{role: points(RTE_ASW_POINTS[role]) for role in flow["roles"][:first]}, frequency_hz=float(typed["frequency_hz"]) if "frequency_hz" in typed else None, angles=angles, sweeps=sweeps, zero_field_g=zero, delta_v=delta_v,
                runs=runs[:first], folder=str(folder), name=Path(folder).name, results=[])


RTE_ASW_POINTS = dict(phe="phe_points", first="sse_angle_1_points", second="sse_angle_2_points", normal="oop_ip_points", ahe="ahe_points")      # their names in the summary


def rte_asw_by_field(plan, ratios) -> list:
    """The switched parts of each assist field: (field, its entries), in the order typed (a field may be typed twice)."""
    size, found = 3 * len(plan["pulses"]), {}
    for entry in ratios:
        found.setdefault((entry["state"] - 1) // size, []).append(entry)
    return [(entries[0]["assist_field_g"], entries) for _number, entries in sorted(found.items())]


def rte_asw_result_line(data) -> str:
    """One line for a switching run: its conditions and switched parts, to compare it with the next ones."""
    ratios, plan, opening = data.get("ratios") or [], data.get("plan") or {}, data.get("loop_opening")
    if plan.get("assist"):      # the largest of each field only: a line has no room for all
        said = [f"{field:+g} G {rte_asw_signed(best['percent'])} at {best['pulse_ma']:g} mA" for field, entries in rte_asw_by_field(plan, ratios) for best in [max(entries, key=lambda entry: abs(entry["percent"]))]]
        said += [f"loop {entry['assist_field_g']:+g} G {rte_asw_signed(entry['opening_percent'])}" for entry in data.get("loops") or [] if entry.get("opening_percent") is not None]
        return f"{plan['pulse_us']:g} µs, delay {plan['delay_s']:g} s: " + ", ".join(said) if said else ""
    said = [", ".join(f"{entry['pulse_ma']:g} mA {entry['percent']:.0f} %" for entry in ratios)] * bool(ratios) + ([f"loop ±{plan['loop_max']:g} mA {opening:.0f} %"] if opening is not None else [])
    return (f"±{plan['preset_g']:g} G, " if ratios else "") + f"{plan['pulse_us']:g} µs, delay {plan['delay_s']:g} s: " + "; ".join(said) if said else ""


def rte_asw_loop_opening(loop, delta_v, signed=False):
    """The switch loop's opening at 0 mA as a part of |ΔV| in %; None when it has no two reads at 0 mA.  ``signed``: + where V is higher
    after the + pulses."""
    at_zero = [value for pulse, value in loop if abs(pulse) < 1e-9]
    if len(at_zero) < 2:
        return None
    opening = 100.0 * (at_zero[0] - at_zero[-1]) / abs(delta_v)
    return opening if signed else abs(opening)


def rte_asw_seconds(flow, plan) -> list:
    """The least time of each scan: its points' settle and read, the field's steadying in a Field scan, and the stage's turning."""
    each, turns = len(plan["assist"]) or 1, list(flow["turns_deg"])
    points = dict(states=3 * len(plan["pulses"]) * each, loop=plan["loop_points"] * each)
    if plan["assist"]:      # each state leaves the real zero field and comes back to it; the stage turns to the pulses' angle and back
        turns[flow["roles"].index("states")] = 180.0 * len(plan["pulses"]) * each + 2.0 * points["states"] * RTE_ASW_FIELD_S * NEWMARK_SPEED_DEG_S
    for role, limits in flow["ranges"].items():
        start, end, step = map(float, limits)
        points[role] = (1 if role in RTE_ASW_ANGLE_ROLES else 2) * abs(end - start) / step + 1
    field_s = STFMR_FIELD_SETTLE_REQUIRED_SAMPLES * RTE_FIELD_SETTLE_POLL_S     # each step of a Field scan waits for steady LS475 readings
    return [points[role] * ((plan["delay_s"] if role in ("states", "loop") else float(scan["settle_s"])) + float(scan["acquire_s"]) + (field_s if scan["mode"] == "Field" else 0.0)) + turn / NEWMARK_SPEED_DEG_S for role, scan, turn in zip(flow["roles"], flow["scans"], turns)]


def rte_asw_status(flow, step: int, fraction: float, auto) -> dict:
    """The status box: each scan's state, large value and grey line; the workflow's share (by the scans' times); what happens now."""
    count, fraction = len(flow["shown"]), min(1.0, max(0.0, float(fraction)))
    seconds = auto.get("seconds") or [1.0] * count
    whole = (sum(seconds[:step - 1]) + seconds[step - 1] * fraction) / sum(seconds) if 1 <= step <= count else float(step > count)
    states = tuple("running" if number == step else "done" if number < step else "waiting" for number in range(1, count + 1))
    plan, angles = auto.get("plan") or {}, auto.get("angles") or {}
    which = {angles.get("parallel_deg"): " (H ∥ I)", angles.get("perpendicular_deg"): " (H ⊥ I)"} if "parallel_deg" in angles else {}
    at = lambda key: f"stage {angles[key]:g}°{which.get(angles[key], '')}" if key in angles else "angle from the PHE"
    span = lambda role, unit: f"{flow['ranges'][role][0]}{unit} to {flow['ranges'][role][1]}{unit}"
    zero = f"at {auto['zero_field_g']:g} G" if auto.get("zero_field_g") is not None else "at the real zero"
    said = dict(states=f"±{', '.join(f'{value:g}' for value in plan['pulses'])} mA {zero}" if plan else "pulses at the real zero", loop=f"±{plan['loop_max']:g} mA {zero}" if plan else "pulses at the real zero")
    if "assist" in flow["defaults"]:
        where = f"{rte_asw_fields_text(plan['assist'])} G" if plan else "in the assist fields"
        said = dict(states=where + (f", ±{max(plan['pulses']):g} mA" if plan else ""), loop=where + (f", ±{plan['loop_max']:g} mA" if plan else ""))
    if "phe" in flow["roles"]:
        said.update(phe=f"{flow['angle_field_g']} G, {span('phe', '°')}", first=at("first_deg"), second=at("second_deg"))
    else:
        said.update(normal=f"{flow['angle_field_g']} G, {span('normal', '°')}", ahe=span("ahe", " A") + (f", stage {angles['stage_deg']:g}°" if angles else ""))
    details = tuple(said[role] for role in flow["roles"])
    now = f"Scan {step}/{count}, {flow['shown'][step - 1]}: {100 * fraction:.0f} %; whole workflow {100 * whole:.0f} %" if 1 <= step <= count else RTE_AUTO_START_TEXT if step < 1 else "Finished"
    left_out = [number for number in rte_asw_switch_steps(flow) if number not in plan.get("switch", rte_asw_switch_steps(flow))] + [1] * (flow["roles"][0] == "normal" and not plan.get("find_normal", True))
    return dict(states=states, values=tuple("not run" if number in left_out else "kept" if number < rte_asw_switch_steps(flow)[0] and number not in auto.get("scans", (number,)) else f"{100 * fraction:.0f} %" if state == "running" else state for number, state in enumerate(states, 1)), details=details, whole=whole, now=now)


def rte_asw_draw(canvas, flow, number, data, grid) -> None:
    """Plot ``number`` of the tab (its scans in their order, then the results' text) from the workflow's data."""
    role, y_name, loop_text = (*flow["roles"], "results")[number - 1], "XY"[flow["read_column"] == "y_v"], f"ΔV of the {flow['loop_name']}"
    angles, sweeps = data.get("angles") or {}, data.get("sweeps") or {}
    judged = {sweeps.get("parallel_scan"): "parallel", 3 - sweeps["parallel_scan"]: "perpendicular"} if "parallel_scan" in sweeps else {}
    left_out = {} if number in (data.get("plan") or {}).get("switch", rte_asw_switch_steps(flow)) else dict(empty=f"Switch-{number} was not run")
    if role == "phe":
        points, fit, curve = data.get("phe") or [], angles.get("fit"), []
        current = (data.get("plan") or {}).get("i_phe", 0.0) * 1e-3
        if fit:
            for n in range(121):
                stage = -3.0 * n
                curve.append((stage, current * (fit[0] + sum(fit[2 * order - 1] * math.cos(order * math.radians(-stage)) + fit[2 * order] * math.sin(order * math.radians(-stage)) for order in range(1, 5)))))
        named = (("parallel_deg", "H ∥ I", RTE_ASW_RED), ("perpendicular_deg", "H ⊥ I", RTE_ASW_BLUE)) if "parallel_deg" in angles else (("first_deg", "angle 1", "#222222"), ("second_deg", "angle 2", "#777777"))
        marks = [(angles[key], colour) for key, _name, colour in named] if angles else []
        header = [(f"{name} at {angles[key]:g}°", colour) for key, name, colour in named] if angles else []
        rte_asw_draw_plot(canvas, [dict(points=curve, color="#222222", line=True), dict(points=points, color=RTE_ASW_GREY, marker="o", hollow=True)], "Stage angle (°)", "X", grid, header, x_range=(-360.0, 0.0), angle=True, marks=marks)
    elif role == "normal":
        curve, header, marks = [], [], []
        if "normal_deg" in angles:
            curve = rte_asw_normal_curve(data.get("normal") or [], angles)
            header = [(f"{name} at {', '.join(f'{angle:g}°' for angle in angles[key])}", colour) for key, name, colour in (("out_of_plane_deg", "OOP (H ⊥ film)", RTE_ASW_RED), ("in_plane_deg", "IP", RTE_ASW_BLUE))]
            marks = [(angle, colour) for key, colour in (("out_of_plane_deg", RTE_ASW_RED), ("in_plane_deg", RTE_ASW_BLUE)) for angle in angles[key]]
        rte_asw_draw_plot(canvas, [*(dict(points=piece, color="#222222", line=True) for piece in curve), dict(points=data.get("normal") or [], color=RTE_ASW_GREY, marker="o", hollow=True)], "Stage angle (°)", y_name, grid, header, x_range=(-360.0, 0.0), angle=True, marks=marks,
                          **({} if (data.get("plan") or {}).get("find_normal", True) else dict(empty="No angle scan was run: the angle as typed")))
    elif role in ("first", "second", "ahe"):
        name = "ahe" if role == "ahe" else judged.get(number - 1, "")
        points, found = data.get(role) or [], sweeps.get(name) or {}
        try:
            down, up = rte_asw_branches(points)
        except ValueError:
            down, up = points, []
        header = [(f"H {'∥' if name == 'parallel' else '⊥'} I", "#c00000")] if name in ("parallel", "perpendicular") else []
        header += [("field down", RTE_ASW_BLUE), ("field up", RTE_ASW_RED)] if up else []
        if "zero_field_g" in found:
            header.append((f"zero field {found['zero_field_g']:.1f} G, ΔV = {found['delta_v'] * 1e6:+.2f} µV", "#222222"))
        rte_asw_draw_plot(canvas, [dict(points=down, color=RTE_ASW_BLUE, line=True, marker="o"), dict(points=up, color=RTE_ASW_RED, line=True, marker="o")], "Field (G)", y_name, grid, header,
                          marks=[(found["zero_field_g"], "#222222")] if "zero_field_g" in found else (), bar=(found["zero_field_g"], *found["levels_v"]) if "zero_field_g" in found else None)
    elif role == "loop" and "assist" in flow["defaults"]:
        loops, series, levels, plan = data.get("loops") or [], [], rte_asw_read_loop(data).get("levels_v") or (), data.get("plan") or {}
        header = [("● + to -  ○ - to +", RTE_ASW_GREY)] if loops else []
        for entry, colour in zip(loops, RTE_ASW_ASSIST_COLOURS):
            loop, opening = entry["points"], entry.get("opening_percent")
            lowest = min(range(len(loop)), key=lambda index: loop[index][0])
            series += [dict(points=loop, color=colour, line=True), dict(points=loop[lowest + 1:], color=colour, marker="o", hollow=True, size=4), dict(points=loop[:lowest + 1], color=colour, marker="o", size=4)]
            header.append((f"{entry['assist_field_g']:+g} G" + (f": {rte_asw_signed(opening)}" if opening is not None else ""), colour))
        reach = plan.get("loop_max", 6.0)
        rte_asw_draw_plot(canvas, series, "Pulse current (mA)", y_name, grid, header, x_range=(-1.08 * reach, 1.08 * reach), levels=levels if loops else (), levels_text=loop_text, **left_out)
    elif role == "states":
        plan, assisted = data.get("plan") or {}, "assist" in flow["defaults"]
        each = 3 * len(plan.get("pulses") or (1,))
        fields = plan.get("assist") or ()
        blocks = [(number * each + 0.5, (number + 1) * each + 0.5, f"{field:+g} G") for number, field in enumerate(fields)]
        reads, levels, preset = data.get("reads") or [], rte_asw_read_loop(data).get("levels_v") or (), (data.get("plan") or {}).get("preset_g", 500.0)
        series = [dict(points=[(read["state"], read["v"]) for read in reads], color="#9aa3ad", line=True)]
        for read in reads:
            n = read["state"]
            pulse, up = read["pulse_ma"], (read["preset_g"] or 0.0) > 0.0
            series.append(dict(points=[(n, read["v"])], color=RTE_ASW_GREY if not pulse else RTE_ASW_RED if pulse > 0 else RTE_ASW_BLUE, marker=("^" if up else "v") if not pulse else "o", hollow=not pulse, size=6))
        count = max(each * max(1, len(fields)), len(reads))
        notes = [(entry["state"] + 1, f"±{entry['pulse_ma']:g} mA: {rte_asw_signed(entry['percent']) if assisted else format(entry['percent'], '.0f') + ' %'}") for entry in rte_asw_ratios(reads, rte_asw_read_loop(data).get("delta_v") or float("inf"), plan)] if levels else []
        rte_asw_draw_plot(canvas, series, "Read number", y_name, grid, [(f"△ +{preset:g} G  ▽ -{preset:g} G", RTE_ASW_GREY), ("● +pulse", RTE_ASW_RED), ("● -pulse", RTE_ASW_BLUE)] if reads else [],
                          x_range=(0.5, count + 0.5), whole_numbers=True, marks=[(3 * n + 0.5, "#b0b0b0") for n in range(1, count // 3)], levels=levels if reads else (), levels_text=loop_text, notes=notes, blocks=blocks if reads else (), **left_out)
    elif role == "loop":
        loop, levels = data.get("loop") or [], rte_asw_read_loop(data).get("levels_v") or ()
        lowest = min(range(len(loop)), key=lambda index: loop[index][0]) if loop else 0
        reach = (data.get("plan") or {}).get("loop_max", 6.0)
        header = [("+ to -", RTE_ASW_BLUE), ("- to +", RTE_ASW_RED)] if loop else []
        if data.get("loop_opening") is not None:
            header.append((f"open at 0 mA: {data['loop_opening']:.0f} % of ΔV", "#222222"))
        rte_asw_draw_plot(canvas, [dict(points=loop[:lowest + 1], color=RTE_ASW_BLUE, line=True, marker="o", size=4), dict(points=loop[lowest:] if len(loop) > lowest + 1 else [], color=RTE_ASW_RED, line=True, marker="o", size=4)],
                          "Pulse current (mA)", y_name, grid, header, x_range=(-1.08 * reach, 1.08 * reach), levels=levels if loop else (), levels_text=loop_text, **left_out)
    else:
        rte_asw_draw_results(canvas, flow, data)


def rte_asw_result_lines(flow, data) -> list:
    """The results' lines: (text, colour)."""
    angles, sweeps, lines = data.get("angles") or {}, data.get("sweeps") or {}, []
    if "parallel_deg" in angles:
        lines += [(f"H ∥ I: stage {angles['parallel_deg']:g}° (odd loop, SSE angle {sweeps.get('parallel_scan', '?')})", "#222222"), (f"H ⊥ I: stage {angles['perpendicular_deg']:g}°", "#222222")]
    elif "stage_deg" in angles:
        if "normal_deg" in angles:
            lines += [(f"Field out of the plane (OOP): stage {' and '.join(f'{angle:g}°' for angle in angles['out_of_plane_deg'])}", "#222222"), (f"Field in the plane (IP): stage {' and '.join(f'{angle:g}°' for angle in angles['in_plane_deg'])}", "#222222"), (f"    fit error {angles['error_deg']:.1f}°, about ±2° in all; anisotropy field {angles['anisotropy_field_g'] / 1000:.1f} kG", "#666666")]
        assisted = "assist" in flow["defaults"]
        lines.append((f"AHE: stage {angles['stage_deg']:g}°; pulses: stage {rte_asw_switch_angle(flow, angles):g}°, field in the plane" if assisted else f"AHE and pulses: stage {angles['stage_deg']:g}°", "#222222"))
    elif angles:
        lines += [(f"From the PHE: angle 1 {angles['first_deg']:g}°, angle 2 {angles['second_deg']:g}°", "#222222"), ("Which one is H ∥ I: after the two SSE sweeps", "#666666")]
    if "parallel" in sweeps:
        lines.append((f"Real zero field (H ∥ I): {sweeps['parallel']['zero_field_g']:.1f} G", "#222222"))
        lines.append((f"ΔV there (H ∥ I): {sweeps['parallel']['delta_v'] * 1e6:+.3f} µV", "#222222"))
    if "ahe" in sweeps:
        lines += [(f"Real zero field: {sweeps['ahe']['zero_field_g']:.1f} G", "#222222"), (f"ΔV there: {sweeps['ahe']['delta_v'] * 1e6:+.3f} µV", "#222222")]
    if "perpendicular" in sweeps:
        lines.append((f"H ⊥ I: {sweeps['perpendicular']['text']}", "#222222"))
    ratios = data.get("ratios") or []
    if ratios and "assist_field_g" in ratios[0]:
        by_field = rte_asw_by_field(data["plan"], ratios)
        lines.append((f"Switched, (V(+) - V(-)) / |ΔV|, in {', '.join(f'{field:+g} G' for field, _entries in by_field)} from the real zero:", "#222222"))
        for number, pulse in enumerate(data["plan"]["pulses"]):
            parts = [next((rte_asw_signed(entry["percent"]) for entry in entries if (entry["state"] - 1) // 3 % len(data["plan"]["pulses"]) == number), "-") for _field, entries in by_field]
            lines += [(f"    ±{pulse:g} mA: {', '.join(parts)}", "#222222")] * any(part != "-" for part in parts)
    elif ratios:
        lines.append(("Switched, |V(+) - V(-)| / |ΔV|:", "#222222"))
        lines += [(f"    ±{entry['pulse_ma']:g} mA: {entry['percent']:.0f} %  ({entry['change_v'] * 1e6:+.3f} µV)", "#222222") for entry in ratios]
    if data.get("loop_opening") is not None:
        lines.append((f"Switch loop open at 0 mA: {data['loop_opening']:.0f} % of ΔV", "#222222"))
    openings = [f"{entry['assist_field_g']:+g} G {rte_asw_signed(entry['opening_percent'])}" for entry in data.get("loops") or [] if entry.get("opening_percent") is not None]
    if openings:
        lines.append((f"Switch loop at 0 mA, part of |ΔV|: {', '.join(openings)}", "#222222"))
    if data.get("earlier"):
        lines += [(f"Earlier, same {flow['found']}:", "#666666")] + [(f"    {line}", "#666666") for line in data["earlier"][:-7:-1]]       # the last six
    if data.get("compliance"):
        lines.insert(0, ("6221 COMPLIANCE REACHED, pulses smaller than set: " + ", ".join(f"{pulse:+g}" for pulse in data["compliance"]) + " mA", "#c00000"))
    if data.get("compliance_unread"):
        lines.append((f"6221 compliance could not be read for {len(data['compliance_unread'])} pulse(s)", "#c00000"))
    return lines


def rte_asw_draw_results(canvas, flow, data) -> None:
    if not callable(getattr(canvas, "create_text", None)) or not callable(getattr(canvas, "delete", None)):
        return
    canvas.delete("all")
    lines = rte_asw_result_lines(flow, data) or [("The angles, the real zero field, ΔV and the switched part come here", "#666666")]
    height = canvas.winfo_height()
    spacing = min(22, max(12, (height - 16) // len(lines))) if isinstance(height, int) and height > 1 else 22
    for number, (text, colour) in enumerate(lines):
        canvas.create_text(12, 16 + number * spacing, text=text, fill=colour, anchor="w")


def rte_asw_draw_plot(canvas, series, x_label, y_name, grid, header=(), x_range=None, angle=False, whole_numbers=False, marks=(), levels=(), levels_text="", bar=None, notes=(), empty="Waiting for this scan", blocks=()) -> None:
    """One plot.  ``series``: dicts of points (x, volts), color, line, marker ("o", "^" or "v"), hollow and size.  ``marks``: dashed
    vertical lines (x, colour); ``levels``: dashed horizontal ones (volts), drawn only inside the points' own range,
    with ``levels_text`` in the header (their distance as a number while neither is inside); ``bar``: (x, volts, volts), ΔV; ``notes``: (x, text)
    and ``header``: (text, colour), all above the frame, off the data; ``blocks``: (x, x, text), named parts of the x axis."""
    if not callable(getattr(canvas, "create_line", None)) or not callable(getattr(canvas, "delete", None)):
        return
    canvas.delete("all")
    width, height = canvas.winfo_width(), canvas.winfo_height()
    if width <= 1 or height <= 1:
        return
    left, right, top, bottom = 78, 18, 28 + 16 * bool(notes) + 16 * bool(blocks), 44
    plot_width, plot_height = max(1, width - left - right), max(1, height - top - bottom)
    grid(canvas, left, top, plot_width, plot_height)
    canvas.create_rectangle(left, top, left + plot_width, top + plot_height, outline="#444444")
    canvas.create_text(left + plot_width / 2, height - 12, text=x_label)
    every = [point for entry in series for point in entry["points"]]
    xs = [x for x, _y in every] + list(x_range or ())
    if not xs:
        canvas.create_text(left + plot_width / 2, top + plot_height / 2, text=empty, fill="#666666")
        return
    if angle:
        x_min, x_max, x_ticks, x_step = angle_axis_ticks(min(xs), max(xs))
    elif whole_numbers:
        step = max(1, math.ceil((max(xs) - min(xs)) * 22 / plot_width))
        x_min, x_max, x_ticks, x_step = min(xs), max(xs), list(range(1, int(max(xs)) + 1, step)), 1.0
    else:
        x_min, x_max, x_ticks, x_step = nice_linear_ticks(min(xs), max(xs), max(2, min(6, int(plot_width / 80))), expand_limits=not x_range)
    to_x = lambda x: left + (x - x_min) / ((x_max - x_min) or 1.0) * plot_width
    for value in x_ticks:
        canvas.create_line(to_x(value), top + plot_height, to_x(value), top + plot_height + 4)
        canvas.create_text(to_x(value), top + plot_height + 15, text=format_nice_tick(value, x_step))
    if not every:
        canvas.create_text(left + plot_width / 2, top + plot_height / 2, text=empty, fill="#666666")
        return
    values = [y for _x, y in every]
    unit, factor = ("mV", 1e3) if max(map(abs, values)) >= 1e-3 else ("µV", 1e6)
    spare = 0.06 * (max(values) - min(values)) if levels_text else 0.0       # keeps the pulse plots' large markers off the frame
    y_min, y_max, y_ticks, y_step = nice_linear_ticks((min(values) - spare) * factor, (max(values) + spare) * factor, max(1, min(4, int(plot_height / 24))))
    to_y = lambda value: top + (y_max - value * factor) / ((y_max - y_min) or 1.0) * plot_height
    canvas.create_text(14, top + plot_height / 2, text=f"{y_name} ({unit})", angle=90)
    for value in y_ticks:
        canvas.create_line(left - 4, to_y(value / factor), left, to_y(value / factor))
        canvas.create_text(left - 7, to_y(value / factor), text=format_nice_tick(value, y_step), anchor="e")
    for x, colour in marks:
        canvas.create_line(to_x(x), top, to_x(x), top + plot_height, fill=colour, dash=(4, 3))
    inside = [value for value in levels if y_min <= value * factor <= y_max]
    if levels:
        header = [*header, (f"- - {levels_text}" if inside else f"{levels_text}: {abs(levels[0] - levels[1]) * 1e6:.2f} µV", "#555555")]
    for value in inside:
        canvas.create_line(left, to_y(value), left + plot_width, to_y(value), fill="#555555", dash=(6, 4))
    for entry in series:
        spots = [(to_x(x), to_y(y)) for x, y in entry["points"]]
        if entry.get("line") and len(spots) > 1:
            canvas.create_line(*(at for spot in spots for at in spot), fill=entry["color"], width=1)
        size = entry.get("size", 2)
        style = dict(outline=entry["color"], fill="white" if entry.get("hollow") else entry["color"])
        for x, y in spots if entry.get("marker") else ():
            if entry["marker"] == "o":
                canvas.create_oval(x - size, y - size, x + size, y + size, **style)
            else:
                tip = -size if entry["marker"] == "^" else size
                canvas.create_polygon(x, y + tip, x - size, y - tip, x + size, y - tip, width=2, **style)
    if bar:
        canvas.create_line(to_x(bar[0]), to_y(bar[1]), to_x(bar[0]), to_y(bar[2]), fill="#e08a00", width=4)
    at = left
    for text, colour in header:
        box = canvas.bbox(canvas.create_text(at, 13, text=text, fill=colour, anchor="w"))
        at = box[2] + 12 if isinstance(box, tuple) else at + 7 * len(text) + 12
    # The longest wording that fits: with its unit, without it, the share alone, nothing (the results' text has them all).
    wordings = (lambda text: text, lambda text: text.replace(" mA", ""), lambda text: text.split(": ")[-1], lambda text: text.split(": ")[-1].replace(" %", ""))
    fits = [word for word in wordings if not any(9 * len(word(text)) > to_x(after) - to_x(x) for (x, text), (after, _next) in zip(notes, notes[1:]))]
    for start, end, text in blocks:
        canvas.create_text((to_x(start) + to_x(end)) / 2.0, 31, text=text + " (% of ΔV)" * (bool(notes) and fits[:1] == [wordings[-1]]), fill="#222222")
        if start > x_min:
            canvas.create_line(to_x(start), 24, to_x(start), top + plot_height, fill="#444444")
    for x, text in notes if fits else ():
        canvas.create_text(to_x(x), 32 + 15 * bool(blocks), text=fits[0](text), fill="#222222")




class RteStageLine:
    """The stage line under the stage buttons: set() and get() as the StringVar's, which it shows, without the
    "(N steps/°)"."""

    def __init__(self, variable):
        self.variable, self.text = variable, variable.get()

    def get(self):
        return self.text

    def __str__(self):
        return str(self.variable)

    def set(self, text):
        self.text = str(text)
        self.variable.set(re.sub(r" \([0-9.]+ steps/°\)", "", self.text))


# The Keithley 3706A switch mainframe with a Model 3730 6x16 matrix card (see the SOURCE_REPLACE block "The Keithley
# 3706A").  Factory GPIB address 16 (gpib.address in the Reference Manual), free beside this program's other defaults.
# Crosspoint specifiers are slot, row, two-digit column (5104 = slot 5, row 1, column 4); the card's backplane relays
# are <slot>911 to <slot>916 and are never asked for.  The pads of slot 5 are 5104 ... 5416.
K3706_DEFAULT_RESOURCE = "GPIB0::16::INSTR"
# The card's slot is found at Connect (user's photo, 2026-12-06: the 3730 is in slot 5); 1 until then.
K3706_SLOTS = range(1, 7)
K3706_CARD = "3730"
K3706_COLUMNS = 16
K3706_LINES = (("I+", 1), ("I-", 2), ("V+", 3), ("V-", 4))
# What the four pad boxes start with, in the order of K3706_LINES (user, 2026-12-29: "default use 11-14"): the assignment their runs on pads
# 11 to 14 have, 11I+_12V-_13I-_14V+.  Only typed values: nothing is closed before Apply pads.
K3706_DEFAULT_PADS = ("11", "13", "14", "12")
K3706_PAD_COLUMNS = ("pad_i_plus", "pad_i_minus", "pad_v_plus", "pad_v_minus")


class Keithley3706Matrix(SafeVisaIdentityController):
    def __init__(self, logger):
        super().__init__(logger, "3706A matrix", "3706", owner_scope="SHHV")
        self.card, self.slot = "", 1

    def _ask(self, expression):
        return str(self.instrument.query(f"print({expression})")).strip()

    def _errors(self):
        found = []
        for _ in range(32):
            reply = self._ask("errorqueue.next()")
            try:
                code = int(float(reply.split()[0]))
            except (ValueError, IndexError):
                found.append(reply)
                continue
            if code == 0:
                break
            found.append(" ".join(reply.split()))
        return found

    def _need(self):
        if self.instrument is None:
            raise RuntimeError(f"{self.label} is not connected")

    def _clear(self):
        # A device clear empties the input buffer, the output queue and the command queue and leaves the settings
        # (Reference Manual, "SDC"): after a timeout the late reply must not be read as the next one's.
        try:
            self.instrument.clear()
        except BaseException:
            pass

    def _backplane(self):
        # Analog backplane relays a previous user tied to this card's channels (channel.setbackplane, kept by a saved
        # setup): channel.exclusiveclose would close them with the crosspoints.
        return sorted(set(re.findall(r"(?<!\d)\d{4}(?!\d)", self._ask(f'channel.getbackplane("slot{self.slot}")'))))

    def connect(self, resource_name):
        identity = super().connect(resource_name)
        with self.lock:
            try:
                self._clear()
                # Replies only when asked: prompts ("TSP>") and unasked error messages would be read as answers.
                self.instrument.write("localnode.prompts = 0")
                self.instrument.write("localnode.showerrors = 0")
                stale = self._errors()
                cards = {slot: self._ask(f"slot[{slot}].idn") for slot in K3706_SLOTS}
                found = [slot for slot, text in cards.items() if text.startswith(K3706_CARD)]
                if len(found) != 1:
                    raise RuntimeError(f"{'no' if not found else 'more than one'} Model {K3706_CARD} matrix card in its slots ("
                                       + "; ".join(f"slot {slot}: {text}" for slot, text in cards.items()) + ")")
                self.slot, card = found[0], cards[found[0]]
                tied = self._backplane()
            except BaseException as error:
                try:
                    self.disconnect()
                except BaseException:
                    pass
                raise RuntimeError(f"{self.label}: {error}; nothing was switched") from error
            self.card = f"{card} in slot {self.slot}"
        if stale:
            self.logger(f"{self.owner_scope} {self.label}: entries found in its error queue at Connect (read): {'; '.join(stale)}")
        if tied:
            self.logger(f"{self.owner_scope} {self.label}: backplane relays {', '.join(tied)} are tied to its channels (channel.setbackplane): the pads cannot be changed until that is cleared at the mainframe")
        return identity

    def disconnect(self):
        # Nothing is sent: the base class's SYST:LOC is not a TSP command, and the latching relays stay as they are.
        with self.lock:
            instrument, manager, resource_name = self.instrument, self.resource_manager, self.resource_name
            if instrument is None and manager is None:
                return
            if instrument is not None:
                try:
                    instrument.close()
                except BaseException:
                    pass
            release_shared_visa_manager(manager)
            self.instrument, self.resource_manager, self.resource_name, self.identity = None, None, "", ""
            release_instrument_lease(resource_name, self)
            self.logger(f"{self.owner_scope} {self.label} disconnected (relays left as they are)")

    @staticmethod
    def check(pads):
        checked = {}
        for name, _row in K3706_LINES:
            text = str(pads.get(name, "") if pads.get(name) is not None else "").strip()
            if not text:
                checked[name] = None
                continue
            if not text.isdigit() or not 1 <= int(text) <= K3706_COLUMNS:
                raise ValueError(f'Pad {name}: "{text}" is not a pad number from 1 to {K3706_COLUMNS}')
            checked[name] = int(text)
        if checked["I+"] is not None and checked["I+"] == checked["I-"]:
            raise ValueError(f'I+ and I- are both on pad {checked["I+"]}: the current would not pass the sample')
        return checked

    def closed(self):
        with self.lock:
            self._need()
            try:
                reply = self._ask(f'channel.getclose("slot{self.slot}")')
                errors = self._errors()
            except BaseException:
                self._clear()
                raise
        if errors:
            raise RuntimeError(f"{self.label}: reading the closed channels failed: {'; '.join(errors)}")
        return sorted(set(re.findall(r"(?<!\d)\d{4}(?!\d)", reply)))

    def pads(self):
        rows = {row: name for name, row in K3706_LINES}
        found, extra = {name: [] for name, _row in K3706_LINES}, []
        for specifier in self.closed():
            row, column = int(specifier[1]), int(specifier[2:])
            if specifier[0] == str(self.slot) and row in rows and 1 <= column <= K3706_COLUMNS:
                found[rows[row]].append(column)
            else:
                extra.append(specifier)
        return found, extra

    def apply(self, pads):
        pads = self.check(pads)
        wanted = sorted(f"{self.slot}{row}{pads[name]:02d}" for name, row in K3706_LINES if pads[name] is not None)
        with self.lock:
            self._need()
            try:
                stale = self._errors()
                tied = self._backplane()
                if tied:
                    raise RuntimeError(f"{self.label}: backplane relays {', '.join(tied)} are tied to its channels (channel.setbackplane, from an earlier setup), so a change of pads "
                                       "would close them too. Nothing was switched. Clear it at the mainframe (reset the channels of the card's slot), then connect again.")
                self.instrument.write("channel.connectrule = channel.BREAK_BEFORE_MAKE")
                self.instrument.write(f'channel.exclusiveclose("{",".join(wanted)}")')
                errors = self._errors()
                closed = self.closed()
            except RuntimeError:
                raise
            except BaseException:
                self._clear()
                raise
        if stale:
            self.logger(f"{self.owner_scope} {self.label}: entries found in its error queue before the pads were changed: {'; '.join(stale)}")
        if closed != wanted:
            raise RuntimeError(f"{self.label}: the pads are not as asked. Asked for {', '.join(wanted) or 'all open'}; the 3706A reports closed: {', '.join(closed) or 'none'}"
                               + (f"; its errors: {'; '.join(errors)}" if errors else "") + ". Keep every source off until this is cleared.")
        if errors:
            self.logger(f"{self.owner_scope} {self.label}: the pads are as asked ({', '.join(closed) or 'all open'}), and the 3706A also reported: {'; '.join(errors)}")
        return wanted


MAIN_WINDOW_TITLE = "Transport_RT_NH"
# Its own icon (Other-files/assets): the main program's picture in another colour, with the name on it.
APPLICATION_ICON_BASENAME = "Transport_RT"
# The measurements of this program, in tab order, each with the scans it offers (user, 2026-11-27: "split SHHV
# and Switch to two modes. also add modes named NLH, AHE, PHE. In the order: PHE, AHE, NLH, SHHV, Switch";
# then "rename the switch to switch-OOP": the Switch tab, whose scans keep their names).
# SSE (user, 2026-12-02: "add a SSE module between AHE and NLH in the RT. the default is -1A to +1A 0.02 A step,
# SR830-1 harmonic 2, 1.5 mA. Other remains the same pls."): the field scans, as AHE has them.  Later that day:
# "put the module between Switch-OOP and Switch-IP pls.", so that is its place in the row of tabs.
# The order since 2026-12-02 (user: "rearrange the module in this order pls: PHE, SHHV, SSE, Switch-IP, NLH, AHE,
# Switch-OOP."); the program still starts on SHHV.
# They are tabs of one page: the instruments stay connected when the measurement changes.
# Auto-SHHV (user, 2026-12-06: "add a new module named Auto-SHHV which make the 3706A rows always visible. the other
# remains the same like SHHV"): the tab after SHHV, with SHHV's scans and start-up values, and the 3706A matrix rows
# shown whatever the window's width (RTE_MATRIX_TABS).  Its runs are named as SHHV's (RTE_RUN_NAMES), so the files
# are SHHV_... as before and the analysis scripts read them; the rows' measurement column says Auto-SHHV.
# The order since 2026-12-28 (user: "put Auto-SHHV, Auto-Switch-IP-FF, Auto-Switch-OOP, Auto-Switch-OOP-FF in this order together on
# the left of log pls."): the four workflows after the single measurements.
RTE_MEASUREMENTS = {
    "PHE": ("Angle+Field", "Angle+Current"),
    "SHHV": ("Angle+Field", "Single-Angle", "Angle+Current"),
    "SSE": ("Field", "Field+Angle", "Field+Current"),
    "Switch-IP": ("Switch", "Switch-loop", "Switch2"),
    "NLH": ("Current",),
    "AHE": ("Field", "Field+Angle", "Field+Current"),
    "Switch-OOP": ("Switch", "Switch-loop", "Switch2"),
    "Auto-SHHV": ("Angle+Field", "Single-Angle", "Angle+Current"),
    "Auto-Switch-IP-FF": ("Angle+Field", "Field", "Switch", "Switch-loop"),
    "Auto-Switch-OOP": ("Field", "Switch", "Switch-loop"),
    "Auto-Switch-OOP-FF": ("Field", "Switch", "Switch-loop"),
}
# The program starts on Auto-SHHV since 2026-12-19 (user: "when open the Tranport-RT program, default to auto-SHHV module
# pls."); before, on SHHV.  Both have the page's start-up settings (2nd harmonic, Angle+Field).
RTE_DEFAULT_MEASUREMENT = "Auto-SHHV"
# What the Switch-OOP tab starts with (user's figure, 2026-11-27: "default settings use fig in switch mode in RT"):
# Switch-loop from 22 to -22 mA in 2 mA steps and back, at 200 G, 1000 us pulses, a 0.5 mA RMS read current
# and SR830-1 on the 1st harmonic.  Loops 1, Settle s 30, Acquire s 30, Round trip, Pulses 1 and Compliance V
# 100 were the Switch-loop scan's already.  The safety tick stays the user's to make.
# Since 2026-11-28 (user's figure: "default use this settings in RT-Switch-OOP"): Switch-loop from 24 to -24 mA in
# 2 mA, Settle s 10, Acquire s 10 and an outer field of 500 G; Loops 1 and Round trip as before.  These are this
# tab's Switch-loop scan's (ranges, settle_s, acquire_s: per scan; loop_field_g: the Switch-loop Outer field G box),
# by the typed-value rule below.  The request names Switch-OOP, so Switch-IP keeps Settle s 30, Acquire s 30 and
# 200 G, and the Switch and Switch2 scans keep theirs.
# The scan a measurement opens on the first time, and the read current and SR830-1 harmonic shown while it is
# chosen: these two boxes follow the measurement only while they still hold what the program put there, so a
# typed value stays (the rule of Acquire s); the other measurements show 1.5 mA and harmonic 2 as before.
# PHE (user's figure, 2026-11-27: "default setting as the figure for PHE module"): Angle+Field 0 to -360 in 5,
# 0.5 s settle, 5 s acquire, 1.5 mA were the scan's already; its own are one outer field of 200 G (angle_field_g:
# the Angle+Field list box, by the same typed-value rule; SHHV shows the list 200 to 1000 G) and SR830-1 on the
# 1st harmonic.  Since 2026-11-28 (user's figure: "PHE default use these parameters pls."): outer field 1000 G and
# Acquire s 2 on Angle+Field (acquire_s: what a scan's Acquire s shows in this tab); Angle+Current keeps 5 s.
# The read current is each tab's own since 2026-11-29 (user: "SHHV use the different default current as 1.5mA pls.
# when I switch from PHE to SHHV, it should change correspondingly."): a tab shows its start-up current (current_ma,
# 1.5 mA where a tab names none: SHHV, NLH) or what its box held when the tab was left, so
# a current typed in PHE does not come along to SHHV, and is there again back in PHE.  The other boxes keep the
# typed-value rule above.
# So was the Angle+Field scan's Outer field G list on 2026-12-01 (user's figure of a list typed in one tab: "do not
# use the same outer field sequence for PHE and SHHV module pls. usually I need to use the different one.").
# Later that day every box became the tab's own (user: "make the all boxes in the RT program separate too pls"), which
# replaces the typed-value rule between tabs: a tab opens with its start-up values the first time, whatever was typed
# in another tab, and comes back with what its boxes held when it was left (rte_measurement_boxes: the scan it was
# on and a copy of the boxes below).  The start-up values of a tab are the page's (the copy taken when the program
# has opened on RTE_DEFAULT_MEASUREMENT, rte_tab_start) with that tab's RTE_MEASUREMENT_START on top, so a tab shows
# what a newly started program shows on it.  Inside a tab the rule is unchanged: choosing a scan puts its range back,
# and Settle s / Acquire s follow the scan only while they hold what the program put there.
# The tab's boxes are those of the Scan box and the measurement values of the Settings box: range, Loops / Cycles,
# Settle s, Acquire s, Round trip, the pulse lists, the Avtech width and count, every scan's outer boxes, the states
# table, 6221 mA RMS, Frequency Hz, Pulse mA / us / Pulses, the four harmonics and the four Measure ticks.
# Not a tab's (one for the program, as before): the instrument rows and addresses (with the Zurich's reference and
# TC), the supply choice, Set field, Magnet current A, Voltage limit V / Rate A/s, Compliance V and Stage.  They
# belong to the magnet, the stage and the sample, and a limit typed to protect the magnet or the sample must not go
# back to its start-up value (100 V of compliance) in the next tab.  Nor are the safety tick and the file name and
# folder a tab's (a typed name is kept in every tab: test_a_typed_file_name_is_kept_in_every_measurement).
# A box that cannot be read when its tab is left (Loops cleared: it is a whole number) comes back with its start-up
# value; the tab change itself must not fail on it.
# A harmonic box that a tab change alters is applied as choosing in it is (SR830-1 was already; now SR830-2, -3 and
# the Zurich too, when the tabs hold different harmonics): the SR830s in one job (_rte_apply_tab_harmonics), since
# the page is busy from the first write on and a second job would be refused.  Nothing else is sent to an
# instrument by a tab change.
RTE_TAB_BOXES = ("ppms_field_scan_loop_var", "ppms_field_scan_stable_var", "ppms_acquisition_time_var", "rte_round_trip", "rte_switch_pulses_var",
                 "rte_switch2_pulses_var", "rte_avtech_width_ns", "rte_avtech_count", "rte_states_count", "rte_states_read_field_g", "ppms_transport_current_var",
                 "ppms_transport_frequency_var", "rte_pulse_current_ma", "rte_pulse_width_us", "rte_pulse_count",
                 "ppms_transport_harmonic_a_var", "ppms_transport_harmonic_b_var", "ppms_transport_harmonic_c_var", "zurich_harmonic")
RTE_TAB_BOX_GROUPS = ("ppms_simple_range", "rte_outer_ranges", "rte_state_vars", "ppms_lockin_selection")
# What the program put in a box, which the rules inside a tab compare with: kept and brought back with the boxes.
RTE_TAB_SHOWN = ("rte_measurement_shown", "rte_acquisition_default_shown", "rte_settle_default_shown")
# Figure with the Settings box, 2026-11-29 ("default use these settings for PHE in RT"): read current 0.5 mA RMS (was
# 1.5); the rest of the figure was the tab's already, and the safety tick is the user's to make.
# Switch-IP (user, 2026-11-27: "add a Switch-IP module which use 14mA to -14mA step 2mA as default and SR830-1
# use harmonic 2 pls. pulse width default 30us. the other settings are the same as Switch-OOP"): the tab after
# Switch-OOP, with its scans, Switch-loop, 200 G and 0.5 mA; its own are the loop 14 to -14 mA in 2 mA
# (ranges: what a scan's Start, End, Step show in this tab), 30 us pulses (pulse_width_us: the one
# Pulse us box, 1000 in the other tabs) and SR830-1 on the 2nd harmonic.  Typed values stay, as above.
# AHE (user's figure, 2026-11-27: "default setting as the figure for AHE module"): the Field scan from -3 to
# 3 A in 0.1 A and back, a 0.5 mA RMS read current, SR830-1 on the 1st harmonic; Settle s 0.5, Acquire s 2 and
# Round trip were the Field scan's already.  The figure shows the Field scan, so Field+Angle and Field+Current
# keep the -1 to 1 A in 0.02 A of 2026-11-22.
# SSE (user, 2026-12-02): the Field scan from -1 to 1 A in 0.02 A, a 1.5 mA RMS read current and SR830-1 on the 2nd
# harmonic, written out here so that they stay the tab's whatever the page's own start values become; everything
# else (Settle s 0.5, Acquire s 2, Round trip, the other two field scans) is the page's.
# Later on 2026-12-02 (user's figure of the Scan box: "default use the settings for SSE module in RT in the figure
# pls."): the Field scan from -2 to 2 A in 0.05 A; the figure's Loops 1, Settle s 0.5, Acquire s 2 and Round trip
# were the Field scan's already, and the figure shows the Scan box only, so 1.5 mA and harmonic 2 stay.
# Switch-OOP since 2026-11-28 (user's figure of the Switch scan: "Switch-OOP default use the figure's settings"): the
# tab opens on the Switch scan, whose states are -360 deg / 1000 G / 0 mA, -270 deg / 200 G / -10 mA, -270 deg /
# 200 G / 10 mA and -360 deg / -1000 G / 0 mA, 50 us each (states: what the table shows in this tab; a cell follows
# the tab only while it holds what the program put there, and the other tabs show SWITCH_DEFAULT_STATES).  Settle s
# 10, Acquire s 10, Cycles 1 and Pulses 1 were the scan's already.  The tab's Switch-loop values stay as they were.
# Later on 2026-11-28 (user's figure of the table: "switching default use this settings."): the same angles with
# 600 G / 0 mA, 100 G / -17 mA, 100 G / 17 mA and -600 G / 0 mA, 1000 us each.  The angles are Switch-OOP's and the
# 1000 us is not Switch-IP's 30 us, so the figure is read as Switch-OOP's; Switch-IP keeps SWITCH_DEFAULT_STATES.
# Switch-IP's read current is 1.5 mA RMS since 2026-12-02 (user: "switch-IP default 6221 1.5mA RMS for readout pls.").
# Switch-IP's Switch-loop since 2026-12-02 (user's figure of the Scan box: "default use the setting in figure for
# Switch-IP switch-loop"): 12 to -12 mA in 2 mA and back (Round trip was the scan's already), Loops 3 (loops: what a
# scan's Loops box shows in this tab when the scan is chosen; the other tabs and scans keep what Loops held), Settle s
# 10, Acquire s 10, Outer field 0 G, Pulse us 50 (the tab's one Pulse us box: the Switch states' widths follow it in
# this tab, as they followed 30 us), Pulses 1 as before.
# SHHV's Angle+Field since 2026-12-03 (user's figure of the Scan box: "default use this parameters in the SHHV in RT"):
# 0 to -360 in 5, Loops 1 and Settle s 0.5 were the scan's already; Acquire s 2 is new (was 5).
# PHE's Outer field G: 1000 G alone since 2026-12-06 evening (user: "default use 1k Oe for PHE"; was "1000, 200").
# Before that, since 2026-12-04 (user's figure of the Scan box: "PHE default use this settings pls."): 200, 1000
# (was 1000); the rest of the figure was PHE's already.
# SHHV's scans since 2026-12-04 (user's figure of the Scan box: "use settle 1s acquire 3s for all SHHV scan's default
# settings pls."): Settle s 1 and Acquire s 3 in Angle+Field, Angle+W-Field and Angle+Current (were 0.5 and 2, 2, 5).
# Switch-IP's Switch scan since 2026-12-05 (user's figure of the Scan box: "use these settings for switch-IP"): the tab
# opens on Switch (was Switch-loop), Zero G -68 (read_field_g: the Zero G box, by the typed-value rule) and four states
# at -90 deg, 50 us: 500 G / 0 mA, -68 G / -6 mA, -68 G / 6 mA, -500 G / 0 mA.  Settle s 10, Acquire s 10, Cycles 1,
# Pulses 1 were the scan's already; the tab's Switch-loop values stay.
# Switch-OOP since 2026-12-28 (user's figure of the Scan box: "use this parameter for default in switch-OOP"): the tab opens on Switch-loop
# (was Switch), 8 to -8 mA in 1 mA and back (was 24 to -24 in 2), Outer field 0 G (was 500), Pulse us 30 (was 1000); Loops 1, Settle s 10,
# Acquire s 10, Pulses 1 were its already.  The Switch scan's states keep the user's own figure, 1000 us each.
RTE_MEASUREMENT_START = {
    "SHHV": dict(settle_s={scan: "1" for scan in ("Angle+Field", "Single-Angle", "Angle+Current")}, acquire_s={scan: "3" for scan in ("Angle+Field", "Single-Angle", "Angle+Current")}),
    "Auto-SHHV": dict(settle_s={scan: "1" for scan in ("Angle+Field", "Single-Angle", "Angle+Current")}, acquire_s={scan: "3" for scan in ("Angle+Field", "Single-Angle", "Angle+Current")}),
    "PHE": dict(scan="Angle+Field", current_ma="0.5", harmonic_a="1", angle_field_g="1000", acquire_s={"Angle+Field": "2"}),
    "AHE": dict(scan="Field", current_ma="0.5", harmonic_a="1", ranges={"Field": ("-3", "3", "0.1")}),
    "SSE": dict(scan="Field", current_ma="1.5", harmonic_a="2", ranges={"Field": ("-2", "2", "0.05")}),
    "Switch-OOP": dict(scan="Switch-loop", current_ma="0.5", harmonic_a="1", ranges={"Switch-loop": ("8", "-8", "1")}, pulse_width_us="30",
                       settle_s={"Switch-loop": "10"}, acquire_s={"Switch-loop": "10"}, loop_field_g="0",
                       states=(("-360", "600", "0", "1000"), ("-270", "100", "-17", "1000"), ("-270", "100", "17", "1000"), ("-360", "-600", "0", "1000"))),
    "Switch-IP": dict(scan="Switch", current_ma="1.5", harmonic_a="2", ranges={"Switch-loop": ("12", "-12", "2")}, pulse_width_us="50",
                      loops={"Switch-loop": "3"}, settle_s={"Switch-loop": "10"}, acquire_s={"Switch-loop": "10"}, loop_field_g="0", read_field_g="-68",
                      states=(("-90", "500", "0", "50"), ("-90", "-68", "-6", "50"), ("-90", "-68", "6", "50"), ("-90", "-500", "0", "50"))),
    "Auto-Switch-OOP-FF": dict(scan="Field", current_ma="0.5", harmonic_a="1", ranges={"Field": ("-3", "3", "0.1")}),
    "Auto-Switch-OOP": dict(scan="Field", current_ma="0.5", harmonic_a="1", ranges={"Field": ("-3", "3", "0.1")}),
    "Auto-Switch-IP-FF": dict(scan="Angle+Field", current_ma="0.5", harmonic_a="1", angle_field_g="1000", acquire_s={"Angle+Field": "2"}),
}
SWITCH_LOOP_DEFAULT_RANGE = ("22", "-22", "2")
SWITCH_LOOP_DEFAULT_FIELDS_G = "200"
# The live lines' width, in characters, beside the instrument rows of a wide window (32 beside the rack, where a
# long line wraps): "Field 1/1 +200 G, step 6: I -1.136 A, B +198.667 G" on one line.
RTE_LIVE_WIDE_CHARS = 48
# The LS475's line beside the instrument rows is this wide, with Field G / ± / Set field right of it on its row
# (user, 2026-12-06: "put the field G on the right of LS475 not connected row in all module in RT pls."); the supply's
# line spans both.  A narrow window keeps Field G under the two lines.
RTE_LIVE_FIELD_CHARS = 26
# The Pulse us box is one box for the Switch scans and Apply pulse, on every tab.
SWITCH_DEFAULT_PULSE_WIDTH_US = 1000.0
# The states of the Switch scan (see "The Switch scan runs states" above).  The table opens with four; a row past
# them is empty until it is typed.  The numbers are those of the question's picture the user chose (0 and 90 degrees,
# 500 G, +/-20 mA, 1000 us: the field, pulse and width of the Switch scan in their figure of the same day), and the
# width follows the tab's Pulse us start value (30 us on Switch-IP) while it still holds what the program put there.
SWITCH_STATES_MAX = 12
SWITCH_STATE_COLUMNS = ("Angle \u00b0", "Field G", "Pulse mA", "Pulse \u00b5s")
SWITCH_DEFAULT_STATES = (("0", "500", "20", "1000"), ("0", "500", "-20", "1000"), ("90", "500", "20", "1000"), ("90", "500", "-20", "1000"))
# The field every state is read at, and the stage turns at (user's choice: "At 0 G, as MS-fourState").  Since 2026-12-02
# it is the start value of the Switch scan's "Zero G" box (user: "the readback zero field may not be the real zero
# field to my sample. can you add a input to define my own zero field like -62G? so after you set each state then return
# to -62G to read the state." / "in the switch-OOP and IP"), each Switch tab's own.
SWITCH_STATE_READ_FIELD_G = 0.0
# Settle s and Acquire s of the Switch scan, on every tab (user, 2026-11-28: "settle 10s aqcuire 10s default"); the
# Switch-loop and Switch2 scans keep theirs.  A typed value stays, as for the other scans.
SWITCH_STATES_SETTLE_S = 10.0
SWITCH_STATES_ACQUIRE_S = 10.0


def rte_pulse_axis(mode):
    return 'avtech' if mode == SWITCH2_SCAN_MODE else 'state' if mode == SWITCH_SCAN_MODE else 'pulse'


# The State axis of the Switch scan with its cycles side by side: a mark at every state of every cycle, labelled
# with the state's number (1 2 3 4 1 2 3 4 ...).  Where the numbers would run into each other every second, third
# ... state of a cycle is labelled, counted from state 1 again in each cycle; past that, state 1 of every n-th
# cycle; marks closer than 4 px are left out with their numbers.
def rte_state_cycle_ticks(states, x_min, x_max, plot_width):
    spacing = plot_width / max(x_max - x_min, 1e-9)
    every, ticks = max(1, math.ceil((22 if states >= 10 else 15) / spacing)), []
    for position in range(max(1, math.ceil(x_min)), math.floor(x_max) + 1):
        cycle, state = divmod(position - 1, states)
        shown = state % every == 0 and (state == 0 or states - state >= every) if every <= states else state == 0 and cycle % math.ceil(every / states) == 0
        if shown or spacing >= 4:
            ticks.append((position, str(state + 1) if shown else ''))
    return ticks


def rte_switch_states(rows, count):
    # The first `count` rows of the table as states: number, stage angle (None: an empty box), field, pulse
    # current and pulse width.  The angles are typed for every state or for none.
    try:
        shown = int(str(count).strip())
    except ValueError:
        shown = 0
    if not 1 <= shown <= min(SWITCH_STATES_MAX, len(rows)):
        raise ValueError(f'States: type how many states the scan has, a whole number from 1 to {SWITCH_STATES_MAX}')
    states = []
    for number, texts in enumerate(rows[:shown], 1):
        values = []
        for title, text in zip(SWITCH_STATE_COLUMNS, texts):
            text = str(text).strip()
            if not text and title == SWITCH_STATE_COLUMNS[0]:
                values.append(None)
                continue
            try:
                value = float(text)
            except ValueError:
                raise ValueError(f'State {number}, {title}: ' + (f'"{text}" is not a number' if text else 'type a number')) from None
            if not math.isfinite(value):
                raise ValueError(f'State {number}, {title}: "{text}" is not a finite number')
            values.append(value + 0.0)
        angle, field, pulse_ma, width_us = values
        if abs(field) > RTE_OUTER_FIELD_MAX_G:
            raise ValueError(f'State {number}: fields must stay within +/-{RTE_OUTER_FIELD_MAX_G:g} G ({RTE_OUTER_FIELD_MAX_G:g} Oe); {field:g} G is outside')
        if angle is not None and abs(angle) > NEWMARK_CABLE_LIMIT_DEG:
            raise ValueError(f'State {number}: stage angles must stay within +/-{NEWMARK_CABLE_LIMIT_DEG:g}\u00b0 of the stage zero (the sample wires); {angle:g}\u00b0 is outside')
        states.append(dict(state=number, angle_deg=angle, field_g=field, pulse_ma=pulse_ma, width_s=width_us / 1e6))
    without = [state['state'] for state in states if state['angle_deg'] is None]
    if without and len(without) != len(states):
        raise ValueError(f'Angle \u00b0: state {without[0]} has no angle. Type the stage angle of every state, or empty every Angle \u00b0 box so that the stage is not moved')
    return tuple(states)


class SHHVScanRecorder(ScanRunRecorder):
    # A run of this program: <parent>/<stem>/ with <stem>.csv and <stem>.log (the package's recorder), and every
    # other file of the run as <stem>_<part>.<extension>.  A blank name is <page>_<date>_<time>.
    def __init__(self, parent: Path, stem: str, page: str = "SHHV") -> None:
        super().__init__(parent, page, stem)

    @property
    def stem(self) -> str:
        return self.directory.name

    def part_path(self, part: str, extension: str) -> Path:
        return self.directory / f"{self.stem}_{part}.{extension}"

    def append_part_rows(self, part: str, header, rows) -> Path:
        # Rows onto <stem>_<part>.csv, as append_row writes the live CSV: under the lock, UTF-8 with a BOM, flushed
        # and synced before it returns; the header when the file is new.
        with self.lock:
            if self.closed:
                raise RuntimeError(f"The {self.label} run is closed")
            path = self.part_path(part, "csv")
            new = not path.exists()
            with path.open("a", newline="", encoding="utf-8-sig") as handle:
                writer = csv.writer(handle)
                if new:
                    writer.writerow(header)
                writer.writerows(rows)
                self._sync(handle)
            return path


class CombinedControlApp:
    def build_ui(self) -> None:
        self.root.rowconfigure(1, weight=1)
        self.root.columnconfigure(0, weight=1)
        self._configure_ui_styles()
        notebook_pad = self._ui_px(3, 2)
        # One connection panel above every tab, as in Transport_PPMS2_Magnon (user, 2026-12-08: "update the RT program to
        # share a single connection module like PPMS2-magnon"): the page builds its Measurement instruments box here.
        self.rte_connection_area = ttk.Frame(self.root, padding=(notebook_pad + 6, notebook_pad + 4, notebook_pad + 6, 0))
        self.rte_connection_area.grid(row=0, column=0, sticky="ew")
        self.rte_connection_area.columnconfigure(0, weight=1)
        self.notebook = ttk.Notebook(self.root, padding=(notebook_pad, notebook_pad, notebook_pad, 0))
        self.notebook.grid(row=1, column=0, sticky="nsew")
        # One page for every measurement: its tab is the chosen measurement's, the other measurements' tabs are
        # empty frames, and choosing one of them moves the page there (_rte_measurement_tab_changed).
        self.rte_panel_tab = ttk.Frame(self.notebook)
        self.rte_measurement_spare_tabs = []
        for name in RTE_MEASUREMENTS:
            if name == RTE_DEFAULT_MEASUREMENT:
                self.notebook.add(self.rte_panel_tab, text=name)
            else:
                self.rte_measurement_spare_tabs.append(ttk.Frame(self.notebook))
                self.notebook.add(self.rte_measurement_spare_tabs[-1], text=name)
        self.log_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.log_tab, text="Log")
        self.log_tab.rowconfigure(0, weight=1)
        self.log_tab.columnconfigure(0, weight=1)
        self.rte_panel = RTEPanel(self, self.rte_panel_tab)
        self.notebook.select(self.rte_panel_tab)
        self.notebook.bind("<<NotebookTabChanged>>", self._rte_measurement_tab_changed, add="+")
        self.led_log_frame = ttk.LabelFrame(self.log_tab, text="Program communication log", padding=5)
        self.led_log_frame.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
        self.led_log_frame.rowconfigure(0, weight=1)
        self.led_log_frame.columnconfigure(0, weight=1)
        self.log_text = tk.Text(self.led_log_frame, height=5, wrap="none", state="disabled", font=(self.mono_font_family, self.ui_small_font_size), background="#fbfcfd", relief="flat", padx=5, pady=4)
        self.log_text.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(self.led_log_frame, command=self.log_text.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        xscrollbar = ttk.Scrollbar(self.led_log_frame, orient="horizontal", command=self.log_text.xview)
        xscrollbar.grid(row=1, column=0, sticky="ew")
        self.log_text.configure(yscrollcommand=scrollbar.set, xscrollcommand=xscrollbar.set)
        self.log_display_paused = False
        self.log_pending_lines = []
        log_tools = ttk.Frame(self.led_log_frame)
        log_tools.grid(row=2, column=0, columnspan=2, sticky="ew")
        self.log_pause_button = ttk.Button(log_tools, text="Pause refresh", command=self.toggle_log_refresh)
        self.log_pause_button.pack(side="left")
        ttk.Button(log_tools, text="Copy shown log", command=self.copy_displayed_log).pack(side="left", padx=5)
        ttk.Button(log_tools, text="Save full log", command=self.save_communication_log).pack(side="left")
        ttk.Label(log_tools, text="Pausing only freezes the display; logging continues and catches up on resume.").pack(side="left", padx=8)

    def _rte_measurement_tab_changed(self, _event=None) -> None:
        try:
            shown = self.notebook.nametowidget(self.notebook.select())
        except (tk.TclError, KeyError):
            return
        if shown not in self.rte_measurement_spare_tabs:
            return
        names = tuple(RTE_MEASUREMENTS)
        wanted = self.notebook.index(shown)
        held = self.notebook.index(self.rte_panel_tab)
        if wanted >= len(names):
            return
        if self.rte_panel.rte_set_measurement(names[wanted]):
            # The page takes the chosen tab's place and the empty frame the page's old place.
            self.notebook.insert(wanted, self.rte_panel_tab)
            self.notebook.insert(held, shown)
            for index, name in enumerate(names):
                self.notebook.tab(index, text=name)
            self.append_log(f"Measurement: {names[wanted]} (scans: {', '.join(RTE_MEASUREMENTS[names[wanted]])})")
        else:
            self.rte_panel._rte_dialog(
                "Measurement", f"The measurement stays {names[held]} while a scan runs or the page is busy. "
                f"Stop the scan, or wait, then choose {names[wanted]}.", show=messagebox.showinfo)
        self.notebook.select(self.rte_panel_tab)

    def _redraw_active_tab(self) -> None:
        # The main program redraws other pages' plots here, never this page's.
        return

    def safe_close_hardware(self) -> None:
        try:
            self.safe_close_ppms()
        except BaseException as error:
            try:
                self.append_log(f"SHHV safe close incomplete: {error}")
            except BaseException:
                pass

    def request_close(self) -> None:
        if self.closing:
            return
        confirmed = messagebox.askyesno(
            "Close the SHHV & Switch program",
            "Exit the SHHV & Switch control program?\n\n"
            "The program will stop a running scan and the stage, switch the 6221 (and the Avtech) off, zero the "
            "magnet supply and disconnect the instruments. The stage stays where it is.\n\n"
            "After exiting, still confirm every instrument output and power supply is in a safe state.",
            icon="warning",
            parent=self.root,
        )
        if not confirmed:
            return
        self.closing = True
        panel = self.__dict__.get("rte_panel")
        for owner in (self, panel):
            if owner is None:
                continue
            for name in ("ppms_field_scan_stop_event", "rte_stage_stop_event"):
                event = owner.__dict__.get(name)
                if event is not None:
                    event.set()

        def finish_window_close() -> None:
            try:
                self.root.destroy()
            except tk.TclError:
                pass

        def close_everything() -> None:
            try:
                self.safe_close_hardware()
            finally:
                self.file_executor.shutdown(wait=False, cancel_futures=False)
                self.executor.shutdown(wait=False, cancel_futures=True)
                self.post_ui(finish_window_close)
        threading.Thread(target=close_everything, name="rt-safe-shutdown", daemon=True).start()


def run() -> None:
    """The installed command (pyproject.toml: transport-rt)."""
    main()


def main() -> None:
    root = tk.Tk()
    app = CombinedControlApp(root)
    root.after_idle(lambda: maximize_main_window(root))
    try:
        root.mainloop()
    finally:
        app.safe_close_hardware()
        app.executor.shutdown(wait=False, cancel_futures=True)
