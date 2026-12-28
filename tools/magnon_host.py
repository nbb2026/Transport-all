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
APP_NAME = "the Magnon pages of Transport_PPMS_Magnon"
# This program's own version (user, 2026-11-27: "name PPMS, RT, MOKE, FMR exe all as v1.0"), not the
# main program's.  It is in the .exe's properties and in every results file, and it names the release
# ("Transport_RT v1.0"): raise it here, and in pyproject.toml, and push the tag rt-v<version>, to start a new release.
APP_VERSION = "1.0"
OUTPUT = "transport/magnon/app.py"
GLUE_FILES = ("ppms_package_glue.py",)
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
PRUNE_ROOTS = ("attach",)
# Names the transport package already has: imported, not copied.
PACKAGE_IMPORTS = {
    # One table of who holds which instrument address for the whole program: an instrument connected in the PPMS
    # tab cannot be connected a second time in the Magnon tabs, and the other way round.
    "transport.ppms.controllers.visa": ("acquire_instrument_lease", "release_instrument_lease"),
    # The PPMS tab's own field and rotator code: these tabs use it, they do not copy it.
    "transport.ppms.controllers.environment": ("PPMS_QDINSTRUMENT_BACKEND",),
    "transport.ppms.engine.errors": ("PPMSScanCancelled",),
    "transport.ppms.engine.motor": ("PPMSMotorDebug",),
    "transport.ppms.engine.runner": ("ppms_field_is_ready",),
    "transport.ppms.engine.field_lifecycle": ("finalize_ppms_field_persistent", "is_ppms_field_fault", "is_ppms_field_persistent"),
    # The connection panel's cell name width, so that the 3706A and Avtech cells line up with the PPMS tab's.
    "transport.ppms.ui.panel": ("PPMS_CELL_LABEL_CHARS", "PPMS_CELL_ENTRY_CHARS", "PPMS_CELL_STATUS_CHARS", "ppms_short_status"),
    # (the protocol constants and ppms_scan_axis are named in ppms_package_glue.py, whose table is read after this one)
}
# Lines after the imports.  _PROGRAM_FILE stands for the main program's
# __file__ everywhere in the generated module: the entry script's place (the
# repository root, or the unpacked folder of the .exe), where the assets,
# DLLs kept beside the program and the helium history are looked for.
EXTRA_IMPORTS = (
    '_PROGRAM_FILE = str(Path(__MODULE_FILE__).resolve().parents[2] / "Transport_PPMS_Magnon.py")',
    '# Installed with pip, the package is in site-packages: the folder the program is started in stands in.',
    'if not getattr(sys, "frozen", False) and {"site-packages", "dist-packages"} & set(Path(_PROGRAM_FILE).parts):',
    '    _PROGRAM_FILE = str(Path.cwd() / "Transport_PPMS_Magnon.py")',
)
# Literal text of the generated module to replace.  Its own taskbar identity,
# so it does not group under the main program's button when both are open.
REPLACE = {
    "'NH.ProfChen.MagnetoElectroOpticalMicrowaveTransport'": "'NH.ProfChen.TransportPPMSMagnon'",
    # Files are named after the program or the measurement that made them (see "How a run is saved" below).
    '"Transport_log_%Y%m%d_%H%M%S.txt"': '"Transport_PPMS_Magnon_log_%Y%m%d_%H%M%S.txt"',
    "f'{self.ppms_page_name} run folder'": "f'{self._rte_run_name()}: run folder'",
    "f'{self.ppms_page_name} run log'": "f'{self._rte_run_name()}: run log'",
    # Words of the room-temperature rack that would mislead here: the field is the PPMS magnet (Oe), the angle its rotator.
    "LS475 field: {row['measured_field_g']:+.7g} G": "PPMS field: {row['measured_field_g']:+.7g} Oe",
    "LS475 field: {value:+.7g} G": "PPMS field: {value:+.7g} Oe",
    "'LS475 field: -- G'": "'PPMS field: -- Oe'",
    "the LS475 field did not settle": "the PPMS field did not settle",
    "the LS475 field changed by {drift_g:+.6g} G": "the PPMS field changed by {drift_g:+.6g} Oe",
    "'Magnet current A'": "'Field Oe'",
    "{field_current:+g} A held": "{field_current:+g} Oe held",
    "f'{name} A'": "f'{name} Oe'",
    "'Field: KEPCO A; readback: signed LS475 G'": "'Field: PPMS Oe'",
    "'Angle: Stage °; field: KEPCO current A'": "'Angle: rotator °; field: PPMS Oe'",
    "'Field+Angle: KEPCO A; outer: stage °'": "'Field+Angle: PPMS Oe; outer: rotator °'",
    "'Field+Current: KEPCO A; outer: 6221 mA'": "'Field+Current: PPMS Oe; outer: 6221 mA'",
    "{supply.label} currents from {plan[0][2]:+g} A": "{supply.label} fields from {plan[0][2]:+g} Oe",
    "ramps at {ramp_rate:g} A/s": "ramps at {ramp_rate:g} Oe/s",
    "'Connect LS475 for measured-field recording'": "'Connect the PPMS in the PPMS tab first: its field is recorded'",
    '(the "Motor" row of the measurement instruments) for {kind}': "(connect the PPMS in the PPMS tab, with the QDInstrument backend) for {kind}",
    "Stage: {row['stage_angle_deg']:+.3f}° ({row['stage_steps_per_degree']} steps/°)": "Rotator: {row['stage_angle_deg']:+.3f}°",
    "° of the stage zero (the sample wires)": "°",
    "+/-{RTE_OUTER_FIELD_MAX_G:g} G ({RTE_OUTER_FIELD_MAX_G:g} Oe); {value:g} G is outside": "+/-{RTE_OUTER_FIELD_MAX_G:g} Oe; {value:g} Oe is outside",
    "sweep current must stay within +/-{max_current_a:g} A": "sweep field must stay within +/-{max_current_a:g} Oe",
    "Stop stage: STOP (then ABORT) sent, but the stage could not be confirmed stopped: ": "Stop: the rotator could not be confirmed still (it has no stop command; a step under way ends by itself): ",
    "CHECK THE STAGE (switch the NSC-A1's 24 V off if it still turns)": "CHECK THE ROTATOR in MultiVu",
    # The rotator's travel is -10 to 370 degrees, not the same both ways as the stage's cable limit was.
    "abs(v) > NEWMARK_CABLE_LIMIT_DEG": "not MAGNON_ROTATOR_MIN_DEG <= v <= MAGNON_ROTATOR_MAX_DEG",
    "abs(value) > NEWMARK_CABLE_LIMIT_DEG": "not MAGNON_ROTATOR_MIN_DEG <= value <= MAGNON_ROTATOR_MAX_DEG",
    "abs(target) > NEWMARK_CABLE_LIMIT_DEG": "not MAGNON_ROTATOR_MIN_DEG <= target <= MAGNON_ROTATOR_MAX_DEG",
    "abs(angle) > NEWMARK_CABLE_LIMIT_DEG": "not MAGNON_ROTATOR_MIN_DEG <= angle <= MAGNON_ROTATOR_MAX_DEG",
    "within +/-{NEWMARK_CABLE_LIMIT_DEG:g}": "within {MAGNON_ROTATOR_MIN_DEG:g} to {MAGNON_ROTATOR_MAX_DEG:g}",
    "must be within ±{NEWMARK_CABLE_LIMIT_DEG:g}°": "must be within {MAGNON_ROTATOR_MIN_DEG:g} to {MAGNON_ROTATOR_MAX_DEG:g}°",
    "'Safety confirmed: polarity, cooling, wiring, limits, sample; exclusive rack control'": "'Safety confirmed: wiring, limits, sample; these scans set the PPMS field and turn its rotator'",
}

# Changes to the main program's text made before the extraction (old text, new text; each old text occurs once).
# The main program is not changed for this program's measurement tabs (user, 2026-11-27: "no need to main"), so
# what its SHHV & Switch page needs for them is put in here: the three settings below it reads
# (RTE_MEASUREMENTS, RTE_DEFAULT_MEASUREMENT, RTE_SCAN_BOX_FIRST; the values further down replace them),
# rte_set_measurement, the Scan box before the Settings box, and the measurement in the saved rows and settings.
SOURCE_REPLACE = (
    # The start check of a field-list scan: a scan may start at any field, ramping or not (user's figure, 2026-12-21: "fix
    # this pls." at +20000.18 Oe StablePersistent after a stopped scan, then "make it can scan at any field"); it sets its
    # own fields first.  Only a field fault the PPMS reports (quench ...) still refuses the start.
    ("                    last = supply.lakeshore_controller.reading or {}\n",
     "                    last = getattr(supply.lakeshore_controller, 'start_reading', lambda: supply.lakeshore_controller.reading)() or {}\n"),
    ("is not at its setpoint (still ramping, or a ramp was stopped): wait for it, or Apply its current or ramp it to 0 A, then start",
     "reports the field status {last.get(\"field_status\")!r}, a fault: check MultiVu, then start"),
    # The measurement tabs' scans set each SR830's X and Y expand to x1 (user, 2026-12-07: "the lock-in 830, pls set the
    # expand to 1* not 10* and 100* in X and Y pls!"), as the PPMS tab's (transport/ppms/engine/runner.py).
    ("            self._ppms_read_sr830_time_constant_for_scan(key, address)\n",
     "            self._ppms_sr830_expand_x1(key, address)\n            self._ppms_read_sr830_time_constant_for_scan(key, address)\n"),
    # The shared Zurich (2026-12-07) is the PPMS tab's to disconnect at the close, as the shared 6221, 2400 and SR830s.
    ("            self.zurich_executor.submit(self.zurich_controller.disconnect_mfli)\n            self.zurich_executor.shutdown(wait=False)\n        self.ppms_executor.submit(cleanup)\n",
     "            if not self.__dict__.get('magnon_zurich_shared'):\n                self.zurich_executor.submit(self.zurich_controller.disconnect_mfli)\n            self.zurich_executor.shutdown(wait=False)\n        self.ppms_executor.submit(cleanup)\n"),
    ("RTE_TAB_TITLE = 'SHHV & Switch'\n",
     (
         "RTE_TAB_TITLE = 'SHHV & Switch'\n"
         'RTE_MEASUREMENTS = {}\n'
         'RTE_MEASUREMENT_START = {}\n'
         'RTE_TAB_BOXES = RTE_TAB_BOX_GROUPS = RTE_TAB_SHOWN = RTE_GEOMETRY_TABS = RTE_GEOMETRY_BUTTONS = ()\n'
         'class RteStageLine:\n'
         '    pass\n'
         "RTE_DEFAULT_MEASUREMENT = ''\n"
         'RTE_SCAN_BOX_FIRST = False\n'
         "RTE_PLOT_TITLE_TAIL = 'X, Y, phase vs measured field / excitation current / sample angle / pulse current'\n"
     )),
    ("        self.ppms_plot_frame.configure(text=f'{self.ppms_page_name}: X, Y, phase vs measured field / excitation current / sample angle / pulse current')\n",
     "        self.ppms_plot_frame.configure(text=f'{self.ppms_page_name}: {RTE_PLOT_TITLE_TAIL}')\n"),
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
         '        controls.columnconfigure(0 if RTE_SCAN_BOX_FIRST else 1, weight=1)\n'
         "        settings = ttk.LabelFrame(controls, text='Settings', padding=4)\n"
         "        settings.grid(row=0, column=1 if RTE_SCAN_BOX_FIRST else 0, sticky='nsew')\n"
     )),
    ((
        "        scan = ttk.LabelFrame(controls, text='Scan', padding=4)\n"
        "        scan.grid(row=0, column=1, sticky='nsew', padx=(6, 0))\n"
    ),
     (
         "        scan = ttk.LabelFrame(controls, text='Scan', padding=4)\n"
         "        scan.grid(row=0, column=0 if RTE_SCAN_BOX_FIRST else 1, sticky='nsew', padx=(0, 6) if RTE_SCAN_BOX_FIRST else (6, 0))\n"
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
     (
         '            if RTE_SCAN_BOX_FIRST:\n'
         '                self._arrange_pair_by_width(controls, scan, settings, gap=controls_gap, stack_gap=4, left_width=scan_stacked_width, right_width=settings_without_block)\n'
         '            else:\n'
         '                self._arrange_pair_by_width(controls, settings, scan, gap=controls_gap, stack_gap=4, right_width=scan_stacked_width, left_width=settings_without_block)\n'
     )),
    ((
        '                    room = self._pair_natural_width(settings) + controls_gap\n'
        '                    room = max(room, min(room + 4, controls.winfo_width() - scan_stacked_width()))\n'
        '                controls.columnconfigure(0, minsize=room)\n'
    ),
     (
         '                    room = self._pair_natural_width(settings) + (0 if RTE_SCAN_BOX_FIRST else controls_gap)\n'
         '                    room = max(room, min(room + 4, controls.winfo_width() - scan_stacked_width() - (controls_gap if RTE_SCAN_BOX_FIRST else 0)))\n'
         '                controls.columnconfigure(1 if RTE_SCAN_BOX_FIRST else 0, minsize=room)\n'
     )),
    ('    def _rte_mode_changed(self, _event=None):\n',
     (
         '    def rte_measurement_busy(self) -> bool:\n'
         '        state = self.__dict__\n'
         "        return bool(state.get('ppms_environment_busy') or state.get('ppms_field_scan_running') or state.get('rte_closed') or state.get('rte_stage_prompt_open'))\n"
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
         "            frame.configure(text=f'{name}: {RTE_PLOT_TITLE_TAIL}')\n"
         '        if was is None:\n'
         '            self.rte_tab_start = self._rte_tab_snapshot()\n'
         '            return True\n'
         '        now = {key: str(value) for key, value in self._rte_tab_values().items()}\n'
         '        altered = [key for key in PPMS_SR830_KEYS if now.get(PPMS_SR830_HARMONIC_ATTRS[key]) != before.get(PPMS_SR830_HARMONIC_ATTRS[key])]\n'
         "        zurich = now.get('zurich_harmonic') != before.get('zurich_harmonic')\n"
         "        if altered or zurich or any(now[key] != before.get(key) for key in now if key.startswith('ppms_lockin_selection/')):\n"
         '            self._rte_apply_tab_harmonics(altered, zurich)\n'
         '        else:\n'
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
         "        for key, variable, base in (('harmonic_a', state.get('ppms_transport_harmonic_a_var'), '2'), ('pulse_width_us', state.get('rte_pulse_width_us'), f'{SWITCH_DEFAULT_PULSE_WIDTH_US:g}'), ('loop_field_g', loop_fields[0], RTE_OUTER_ROWS[SWITCH_LOOP_SCAN_MODE]['defaults'][0])):\n"
         '            new, was = str(start.get(key, base)), shown.get(key, base)\n'
         '            if variable is None or new == was or str(variable.get()).strip() != was:\n'
         '                continue\n'
         '            variable.set(new)\n'
         '            shown[key] = new\n'
         "        for key, variable in (state.get('ppms_lockin_selection') or {}).items():\n"
         "            variable.set(bool((start.get('measure') or {}).get(key, key == '830_a')))\n"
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
         "        name, geometry = self.__dict__.get('rte_measurement') or self.ppms_page_name, self.__dict__.get('rte_sse_geometry')\n"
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
     "            moved = max((RTE_LIVE_WIDE_CHARS * live_zero_px(widget) + 16 if widget.winfo_class() == 'TLabel' else widget.winfo_reqwidth() for widget in live), default=0)\n"),
    ((
        '            measurement._rte_live_beside_rack = not side\n'
        '            try:\n'
    ),
     (
         '            measurement._rte_live_beside_rack = not side\n'
         '            try:\n'
         '                for widget in live:\n'
         "                    if widget.winfo_class() == 'TLabel':\n"
         '                        chars = RTE_LIVE_WIDE_CHARS if side else 32\n'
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
         "                    one_row = place == 'under params' and params.winfo_reqwidth() + lockins.winfo_reqwidth() >= stage_tall_width() + zero_cell.winfo_reqwidth() + stage_live.winfo_reqwidth() + 16\n"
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
     "        folder = filedialog.askdirectory(parent=self.root, title=f'{self._rte_run_name()}: folder to save the run in')\n"),
    ("        typed = ask_scan_file_stem(self.root, f'{self.ppms_page_name} file name')\n",
     "        typed = ask_scan_file_stem(self.root, f'{self._rte_run_name()}: file name')\n"),
    ("        stem = typed or time.strftime(f'{self.ppms_page_name}_%Y%m%d_%H%M%S')\n",
     '        run_name = self._rte_run_name()\n'),
    ('                recorder = SHHVScanRecorder(Path(folder), stem, self.ppms_page_name)\n',
     '                recorder = SHHVScanRecorder(Path(folder), typed, run_name)\n'),
    ('            self.ppms_live_csv_path, self.ppms_live_csv_fields = path, None\n', ''),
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
     "                    if (not outer_row and str(widget) in under) or widget is note_label or widget is self.__dict__.get('rte_states_frame'):\n"),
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
        self.rte_states_beside = dict(row=0, column=7, columnspan=RTE_SCAN_ROWS_LAST_COLUMN - 6, rowspan=5, sticky='nw', padx=(16, 2))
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
        for widget in (frame, *(self.__dict__.get('rte_states_read_widgets') or ())):
            widget.grid() if mode == SWITCH_SCAN_MODE else widget.grid_remove()
        combo = self.__dict__.get('rte_scan_mode_combo')
        if combo is not None:
            combo.grid(row=0, column=0, sticky='n' if mode == SWITCH_SCAN_MODE else '')
        self._rte_hide_state_parts()
        self._rte_arrange_states()
    def _rte_states_under_px(self) -> int:
        frame = self.__dict__.get('rte_states_frame')
        try:
            return frame.winfo_reqwidth() + 6 if frame is not None and frame.winfo_manager() == 'grid' else 0
        except (tk.TclError, AttributeError):
            return 0
    def _rte_states_beside_px(self) -> int:
        return 10 ** 6 if self.__dict__.get('rte_states_place') == 'beside' and self._rte_states_under_px() else 0
    def _rte_arrange_states(self, _event=None):
        state = self.__dict__
        frame, scan = state.get('rte_states_frame'), state.get('rte_states_scan_box')
        try:
            if frame is None or scan is None or frame.winfo_manager() != 'grid':
                return
            room, rows_width = scan.winfo_width() - self._pair_inset(scan), state.get('rte_scan_rows_base') or 0
            place = 'beside' if room > 1 and rows_width > 0 and room >= rows_width + frame.winfo_reqwidth() + 22 else 'under'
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
            frame.grid_configure(**(self.rte_states_beside if place == 'beside' else self.rte_states_under))
            arrange = state.get('rte_arrange_beside_rows')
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
        "        self.rte_geometry_frame = geometry\n"
        "        getattr(self, '_magnon_rotator_speed_box', lambda slot: None)(slot)\n",
    ),
    ("        live = ttk.Label(stage_box, textvariable=self.rte_stage_live, width=32)\n",
     "        self.rte_stage_live = RteStageLine(self.rte_stage_live, lambda: True)\n"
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
    # Rows say scan_mode "Angle+W-Field".  The list box keeps its width (long: not measured for it).
    # In this program the W-Field list started at 5000 to 60000 Oe in 5000 (user, 2026-12-07: "the SHHV angle+W-Field use
    # 5000, 10000, 15000, 20000, 25000, 30000, 35000, 40000, 45000, 50000, 55000, 60000 Oe").  Deleted the same day (user:
    # "70000 → 47000 → ... → 10000 Oe use this for PPMS-SHHV scan field default sequence. delete the Wfield scan mode.
    # only use this for Angle+Field scan pls."): SHHV's Angle+Field list starts as those nine fields (RTE_MEASUREMENT_START); since later that day seven (user:
    # "70000 → 38000 → 25000 → 17000 → 12000 → 9000 → 7000 Oe for PPMS"), then (user, same day)
    # "30000 → 22300 → 17200 → 13500 → 10800 → 8700 → 7000 Oe for PPMS".
    # W-Field back the same day (user: "for PPMS-magnon-SHHV, add a angle+Wfield which is 30000 → 22300 → ... → 1600 → 1000 Oe"):
    # its list starts as those 13 fields; Angle+Field keeps its own seven.  Deleted again that night with SHHV's Angle+Field
    # list as RT's 6500 → 1000 (user: "change PPMS2-magnon SHHV field series same like RT pls. delete the Wfield scan again pls.").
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
    ("for row in RTE_OUTER_ROWS.values() if row.get('listed'))), key=entry_font.measure)", "for row in RTE_OUTER_ROWS.values() if row.get('listed') and not row.get('long'))), key=entry_font.measure)"),
    ("                                if mode == 'Angle+Field' else\n", "                                if mode in RTE_ANGLE_FIELD_MODES else\n"),
    ("\n        if mode == 'Angle+Field':\n            tolerance", "\n        if mode in RTE_ANGLE_FIELD_MODES:\n            tolerance"),
    ("                    if mode == 'Angle+Field' and new_step:\n", "                    if mode in RTE_ANGLE_FIELD_MODES and new_step:\n"),
    # Transport_PPMS_Magnon: the PPMS magnet, field readback and rotator where the page had the Lake Shore supply,
    # the LS475 and the Newmark stage (see "Transport_PPMS_Magnon" at the end of this file).  The KEPCO object stays:
    # the page names it, and it is never connected (its row is not shown).
    ("            'gauss': STFMRGauss475Controller(self.thread_log),\n            'newmark': NewmarkNSCA1Controller(self.thread_log),\n"
     "            'lakeshore': LakeShoreMagnetSupplyController(self.thread_log, '643', owner_scope=self.ppms_page_name),\n",
     "            'gauss': MagnonPPMSField(self.thread_log),\n            'newmark': MagnonPPMSRotator(self.thread_log),\n"
     "            'lakeshore': MagnonPPMSMagnet(self.thread_log),\n"),
    ("                    if isinstance(controller, LakeShoreMagnetSupplyController):\n", "                    if isinstance(controller, MagnonPPMSMagnet):\n"),
    ("            def finished(future):\n                outcome, error_text, reason, where = 'completed', '', '', ''\n",
     "            def finished(future):\n                try:\n                    finished_scan(future)\n                finally:\n                    if self.ppms_field_scan_running:\n                        self.ppms_field_scan_running = False\n                        self.thread_log(f'{self.ppms_page_name} scan: its end was not shown completely (see the log); the page is free again')\n            def finished_scan(future):\n                outcome, error_text, reason, where = 'completed', '', '', ''\n"),
    # The 6221, 2400 and SR830s are the PPMS tab's (shared, 2026-12-07): this page's close leaves them to the PPMS
    # tab's close (which turns them off and disconnects them after its own scan has ended; independent review,
    # 2026-12-07: disconnecting them here broke a PPMS-tab scan's zero-field end at close).
    ("            for controller in ([stage] if stage is not None else []) + [*others, *self.ppms_instrument_controllers.values()]:\n",
     "            for controller in ([stage] if stage is not None else []) + [*others, *(controller for key, controller in self.ppms_instrument_controllers.items() if key not in MAGNON_SHARED_INSTRUMENTS)]:\n"),
    # Ported from Transport_RT on 2026-12-07 (user: "also add 3706A in it like the RT program"), unchanged.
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
            variable = tk.StringVar(value='')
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
        self.rte_matrix_rows, self.rte_matrix_rows_shown = (group,), True
        self._rte_show_matrix_rows(False)
    def _rte_show_matrix_rows(self, two_columns):
        rows = self.__dict__.get('rte_matrix_rows')
        matrix = (self.__dict__.get('rte_controllers') or {}).get('matrix')
        if rows is None or matrix is None:
            return
        shown = two_columns or matrix.connected or self.__dict__.get('rte_measurement') in RTE_MATRIX_TABS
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
            self.rte_connections['matrix'].set('Connected')
            self._rte_matrix_show_pads(result[0])
            self.thread_log(f'{self.ppms_page_name} {matrix.label}: card {matrix.card}; {self._rte_matrix_text(*result)} (as the 3706A reports, nothing switched)')
        self._rte_submit(connect_matrix, connected)
    def _rte_matrix_disconnect(self):
        def disconnected(_result):
            self.rte_connections['matrix'].set('Not connected')
            for variable in self.rte_matrix_pad_vars:
                variable.set('')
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
)

# SSE's geometry buttons (see the SOURCE_REPLACE block "SSE's stage row"): the text on the button and the tag in the file name.
# SSE is SHHV-OOP since 2026-12-21 (user: "change the name of SSE to SHHV-OOP."): its tab, its run and file names.
# SHHV is SHHV-angle and SHHV-OOP is SHHV-field since 2026-12-21 (user: "rename the SHHV to SHHV-angle, SHHV-OOP to
# SHHV-field pls."): the tabs, their run and file names and the CSV's measurement column; the page (the CSV's module
# column, window titles) stays SHHV, as the processing scripts read it.
RTE_GEOMETRY_TABS = ("SHHV-field",)
RTE_GEOMETRY_BUTTONS = (("H ∥ I", "H∥I"), ("H ⊥ I", "H⊥I"))


class RteStageLine:
    """The stage line under the stage buttons: set() and get() as the StringVar's, which it shows, without the
    "(N steps/°)" while ``plain()`` says so (SSE)."""

    def __init__(self, variable, plain):
        self.variable, self.plain, self.text = variable, plain, variable.get()

    def get(self):
        return self.text

    def __str__(self):
        return str(self.variable)

    def set(self, text):
        self.text = str(text)
        self.variable.set(re.sub(r" \([0-9.]+ steps/°\)", "", self.text) if self.plain() else self.text)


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

# The 3706A rows follow the Avtech row's rule here; no tab shows them always (Transport_RT's Auto-SHHV is not here).
RTE_MATRIX_TABS = ()


MAIN_WINDOW_TITLE = "Transport_PPMS_Magnon_NH"
# Its own icon (Other-files/assets): the main program's picture in another colour, with the name on it.
APPLICATION_ICON_BASENAME = "Transport_PPMS_Magnon"
# The measurements of this program, in tab order, each with the scans it offers (user, 2026-11-27: "split SHHV
# and Switch to two modes. also add modes named NLH, AHE, PHE. In the order: PHE, AHE, NLH, SHHV, Switch";
# then "rename the switch to switch-OOP": the Switch tab, whose scans keep their names).
# SSE (user, 2026-12-02: "add a SSE module between AHE and NLH in the RT. the default is -1A to +1A 0.02 A step,
# SR830-1 harmonic 2, 1.5 mA. Other remains the same pls."): the field scans, as AHE has them.  Later that day:
# "put the module between Switch-OOP and Switch-IP pls.", so that is its place in the row of tabs.
# The order since 2026-12-02 (user: "rearrange the module in this order pls: PHE, SHHV, SSE, Switch-IP, NLH, AHE,
# Switch-OOP."); the program still starts on SHHV.
# No PHE tab in this program since 2026-12-21 (user: "delete the PHE module pls."); SHHV is the first tab.
# IV since 2026-12-21 (user's figure of the NLH-like Current scan: "add this settings to a new module named IV", "between NLH and AHE"):
# the Current scan, as NLH has it.
# They are tabs of one page: the instruments stay connected when the measurement changes.
RTE_MEASUREMENTS = {
    "SHHV-angle": ("Angle+Field", "Single-Angle", "Angle+Current"),
    "SHHV-field": ("Field", "Field+Angle", "Field+Current"),
    "Switch-IP": ("Switch", "Switch-loop", "Switch2"),
    "NLH": ("Current",),
    "IV": ("Current",),
    "AHE": ("Field", "Field+Angle", "Field+Current"),
    "Switch-OOP": ("Switch", "Switch-loop", "Switch2"),
}
# The program starts on SHHV: the page's start-up settings (2nd harmonic, Angle+Field) are that measurement's.
RTE_DEFAULT_MEASUREMENT = "SHHV-angle"
# The Scan box on the left and the Settings box on the right (user, same request).
RTE_SCAN_BOX_FIRST = True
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
# PHE's Outer field G since 2026-12-04 (user's figure of the Scan box: "PHE default use this settings pls."): 200, 1000
# (was 1000); the rest of the figure was PHE's already.
# SHHV's scans since 2026-12-04 (user's figure of the Scan box: "use settle 1s acquire 3s for all SHHV scan's default
# settings pls."): Settle s 1 and Acquire s 3 in Angle+Field, Angle+W-Field and Angle+Current (were 0.5 and 2, 2, 5).
RTE_MEASUREMENT_START = {
    # SHHV since 2026-12-21 (user's figure of the SHHV tab: "use this for default value for PPMS-magnon-SHHV"): Outer field G
    # 20000 (was 7000 ... 1000), SR830-1 on harmonic 1 (was 2) and Measure on SR830-1 and SR830-2 only (measure: the tab's Measure ticks; a tab that names
    # none has SR830-1 alone on, as the page starts).  The rest of the figure was the tab's already; the safety tick stays the user's to make.
    "SHHV-angle": dict(angle_field_g="20000", harmonic_a="1", measure={"830_a": True, "830_b": True, "830_c": False, "zurich": False}, settle_s={scan: "1" for scan in ("Angle+Field", "Single-Angle", "Angle+Current")}, acquire_s={scan: "3" for scan in ("Angle+Field", "Single-Angle", "Angle+Current")}),
    # IV (user's figure, 2026-12-21): Current 0.01 to 1 mA RMS in 0.01, Loops 1, Settle s 0.5, Acquire s 2, no Round trip, SR830-1/-2/-3 on
    # harmonics 1/2/3 with Measure on SR830-1 and SR830-2, Zurich 1+2 off.  Field, Rate, Compliance and Stage are the program's boxes, not a tab's.
    "IV": dict(scan="Current", current_ma="1.5", harmonic_a="1", ranges={"Current": ("0.01", "1", "0.01")}, loops={"Current": "1"},
               settle_s={"Current": "0.5"}, acquire_s={"Current": "2"}, measure={"830_a": True, "830_b": True, "830_c": False, "zurich": False}),
    # AHE Field scan from -3 T to +3 T in 1500 Oe (user, 2026-12-07: "default use −3 T to +3 T, step 1500Oe").
    "AHE": dict(scan="Field", current_ma="0.5", harmonic_a="1", ranges={"Field": ("-30000", "30000", "1500")}),
    # SHHV-OOP (ex SSE) since 2026-12-21 (user's figure of the tab: "use this as default settings."): the Field scan from
    # -20000 to 20000 Oe in 500 Oe, SR830-1 on harmonic 1 (was 2), Measure on SR830-1 and SR830-2; Loops 1, Settle s 0.5,
    # Acquire s 2, Round trip, 1.5 mA and the Settings box were the tab's already.
    "SHHV-field": dict(scan="Field", current_ma="1.5", harmonic_a="1", ranges={"Field": ("-20000", "20000", "500")},
                     measure={"830_a": True, "830_b": True, "830_c": False, "zurich": False}),
    "Switch-OOP": dict(scan="Switch", current_ma="0.5", harmonic_a="1", ranges={"Switch-loop": ("24", "-24", "2")},
                       settle_s={"Switch-loop": "10"}, acquire_s={"Switch-loop": "10"}, loop_field_g="500",
                       states=(("0", "600", "0", "1000"), ("90", "100", "-17", "1000"), ("90", "100", "17", "1000"), ("0", "-600", "0", "1000"))),
    "Switch-IP": dict(scan="Switch-loop", current_ma="1.5", harmonic_a="2", ranges={"Switch-loop": ("12", "-12", "2")}, pulse_width_us="50",
                      loops={"Switch-loop": "3"}, settle_s={"Switch-loop": "10"}, acquire_s={"Switch-loop": "10"}, loop_field_g="0"),
}
SWITCH_LOOP_DEFAULT_RANGE = ("22", "-22", "2")
SWITCH_LOOP_DEFAULT_FIELDS_G = "200"
# The live lines' width, in characters, beside the instrument rows of a wide window (32 beside the rack, where a
# long line wraps): "Field 1/1 +200 G, step 6: I -1.136 A, B +198.667 G" on one line.
RTE_LIVE_WIDE_CHARS = 48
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


# ---------------------------------------------------------------------------------------------------------------
# Transport_PPMS_Magnon (user, 2026-12-05: "rename the program to Transport-PPMS-Magnon. Like RT, add these part in
# the program also. Replace the angle control with PPMS its own pls. The most left part is PPMS."; asked the same
# day which magnet sets the field: "PPMS magnet"; and the angle range: "0 to 360 in 5").
#
# The tabs PHE ... Switch-OOP of Transport_RT, on the PPMS program's window, to the right of its PPMS tab.  The
# page is Transport_RT's page (RTEPanel) with three stand-ins in place of its magnet supply, gaussmeter and stage:
#
#   MagnonPPMSMagnet   where the page had the Lake Shore supply: a "current" of x is a field of x Oe on the PPMS
#                      magnet, ramped at the Rate Oe/s box (Driven), then set Persistent at that field and confirmed
#                      before the page measures (user, 2026-12-07: "when use the PPMS magnet, after it reach the
#                      setting field, pls change from driven to persistent"; every field point of every scan);
#   MagnonPPMSField    where it had the LS475: the PPMS field readback (Oe, written in the columns named ..._g);
#   MagnonPPMSRotator  where it had the Newmark stage: the PPMS horizontal rotator, moved as the PPMS tab's own
#                      angle scans move it (steps of at most 0.9 degrees, each read back twice).
#
# All three talk through the PPMS tab's one connection (MagnonPPMSLink): nothing here opens a second one.  While
# these tabs run anything, the PPMS tab is held busy (its buttons, scans, macro and 1 s reading wait), and these
# tabs refuse to start while the PPMS tab runs a scan, a macro, a command or a rotator move.
# At a scan's end the field is ramped to 0 Oe and left Persistent, when the scan had set it (as Transport_RT zeroes
# its supply, done the way the PPMS tab zeroes after a stopped scan); a scan that never set the field leaves it.
# The rotator has no stop command: Stop ends the turning after the step under way (at most 0.9 degrees).
MAGNON_ROTATOR_STEP_DEG = 0.9
MAGNON_ROTATOR_SETTLE_S = 5.0
MAGNON_FIELD_POLL_S = 0.5
MAGNON_FIELD_HOLD_S = 1.0
MAGNON_FIELD_EXTRA_TIMEOUT_S = 180.0
# A step of a few Oe is inside the PPMS's own "at the field" window (2 Oe) before the magnet has moved: such a
# step is not taken as reached before this time has passed since the command.
MAGNON_FIELD_SMALL_STEP_OE = 4.0
MAGNON_FIELD_SMALL_STEP_WAIT_S = 3.0
# The travel of the PPMS horizontal rotator.
MAGNON_ROTATOR_MIN_DEG = -10.0
MAGNON_ROTATOR_MAX_DEG = 370.0
NEWMARK_CABLE_LIMIT_DEG = 370.0
# How long the program's close waits for a job of these tabs (the end of a scan zeroes the field: up to 1800 s).
MAGNON_CLOSE_WAIT_S = 1900.0
MAGNON_FIELD_LEFT = "left as it was"
MAGNON_LINK = None
# The instruments the PPMS tab and these tabs share: one connection each (2026-12-07).
MAGNON_SHARED_INSTRUMENTS = ("6221", "2400", "830_a", "830_b", "830_c")
# How fast the rotator turns in the time estimates: 0.9 degree steps, each confirmed by two readings 0.5 s apart.
NEWMARK_SPEED_DEG_S = 0.6
# The angle scans start as 0 to 360 in 5 (user's choice, 2026-12-05); Transport_RT's start at 0 to -360.
RTE_ANGLE_DEFAULT_RANGE = ('0', '360', '5')
# Field sweeps are typed in Oe.  Transport_RT's -1 to 1 A in 0.02 A is about -175 to 175 G on its magnet.
RTE_FIELD_DEFAULT_RANGE = ('-200', '200', '5')
RTE_KEPCO_DEFAULT_CURRENT_A = 200.0
LAKESHORE_DEFAULT_RATE_A_S = 100.0
RTE_OUTER_FIELD_MAX_G = 89900.0


def magnon_link():
    if MAGNON_LINK is None:
        raise RuntimeError("The Magnon tabs are not attached to the PPMS program")
    return MAGNON_LINK


class MagnonPPMSLink:
    def __init__(self, shell) -> None:
        self.shell = shell
        self.claimed = False

    @property
    def state(self):
        return self.shell.state

    @property
    def panel(self):
        return self.shell.ppms_panel

    @property
    def remote(self):
        return self.shell.state.ppms_environment_controller

    @property
    def connected(self) -> bool:
        return bool(self.remote.connected)

    @property
    def rotator_ready(self) -> bool:
        return self.connected and self.remote.backend == PPMS_QDINSTRUMENT_BACKEND

    @property
    def closing(self) -> bool:
        return bool(self.shell.closing or self.state.closed)

    def busy_reason(self) -> str:
        if self.claimed:
            return ""
        state, panel = self.state, self.panel
        if self.closing:
            return "The program is closing"
        if state.scan_running:
            return "A scan of the PPMS tab is running"
        if panel.macro_runner.running or getattr(panel, "_macro_scan_pending", False):
            return "A macro of the PPMS tab is running"
        if panel.motor_service.pending:
            return "The PPMS tab is moving the rotator"
        if state.environment_busy:
            return "The PPMS tab is busy with a PPMS command"
        if getattr(state, "zurich_busy", False):
            return "The PPMS tab is connecting or setting the Zurich"
        for key, status in (getattr(panel, "ppms_device_connection_vars", None) or {}).items():
            text = str(status.get())
            if key in MAGNON_SHARED_INSTRUMENTS and (text.startswith("Connecting") or text.startswith("Disconnecting")):
                return "The PPMS tab is connecting or disconnecting an instrument"
        return ""

    def claim(self, wanted: bool) -> bool:
        """True when the PPMS is these tabs' (wanted) or free again (not wanted); False when the PPMS tab holds it."""
        wanted = bool(wanted)
        if wanted == self.claimed:
            return True
        if wanted and self.busy_reason():
            return False
        if wanted:
            try:
                self.slowdown_code = int(str(self.panel.ppms_motor_speed_var.get()).strip())
            except (TypeError, ValueError, tk.TclError):
                self.slowdown_code = None
        self.claimed = wanted
        self.state.environment_busy = wanted
        if wanted:
            # The shared 6221 is these tabs' while they hold the PPMS; the PPMS tab reads it again when they let go.
            current = getattr(self.panel, 'ppms_current_live_var', None)
            if current is not None:
                current.set("In use by the measurement tab (see its 6221 line)")
        try:
            self.panel._set_ppms_environment_ui(self.connected)
        except Exception as error:
            self.shell.append_log(f"Magnon: the PPMS tab's controls were not updated: {error}")
        return True

    def safety_ticked(self) -> bool:
        return bool(self.panel.ppms_control_safety_var.get())

    def cached(self):
        return self.state.last_readback if self.connected else None

    def slowdown(self) -> int:
        code = getattr(self, "slowdown_code", None)
        if code is None or not 0 <= code <= 14:
            raise NewmarkRefused("The rotator's slow-down code in the PPMS tab must be a whole number from 0 to 14; no move was sent")
        return code

    def read(self) -> dict:
        data = self.remote.read_environment()
        # The PPMS tab's latest reading follows these tabs' reads too (its own poll waits while they hold the PPMS), so
        # the start check of the next scan never judges an old one (review, 2026-12-21).
        self.state.last_readback = {**(self.state.last_readback or {}), **dict(data)}
        self.show_live(data)
        return data

    def show_live(self, data=None, motor=None) -> None:
        # The PPMS tab's Live readings show what these tabs read while they hold the PPMS (its own once-a-second read
        # waits then) (user, 2026-12-07: "the live readings seem not get the right value when do PHE & SHHV scan").
        # Only the screen changes: nothing more is read or sent.
        snap, turn = (dict(data) if data else None), (dict(motor) if motor else None)
        def show() -> None:
            panel = self.panel
            if panel is None or self.shell.closing:
                return
            try:
                if snap is not None:
                    panel.ppms_temperature_var.set(f"{float(snap['temperature_k']):.6g} K")
                    panel.ppms_temperature_status_var.set(f"Status: {snap.get('temperature_status', '')}")
                    panel.ppms_field_var.set(f"{float(snap['field_oe']):+.7g} Oe")
                    panel.ppms_field_status_var.set(f"Status: {snap.get('field_status', '')}")
                if turn is not None:
                    panel.ppms_angle_live_var.set(f"{float(turn['angle_deg']):.4f}° / {turn.get('status', '')}")
            except (AttributeError, KeyError, TypeError, ValueError):
                pass
        self.shell.post_ui(show)


def lakeshore_live_text(reading) -> str:
    if not reading:
        return "-- Oe"
    field, target = float(reading.get("current_a", math.nan)), float(reading.get("setpoint_a", math.nan))
    def number(value):
        return f"{value:+.1f}" if math.isfinite(value) else "--"
    status = str(reading.get("field_status", "") or "")
    return f"{number(field)} Oe (set {number(target)})" + (f" {status}" if status else "")


def lakeshore_state_word(reading, arm_problem: str = "") -> str:
    if not reading:
        return "Connected"
    if reading.get("fault"):
        return "FIELD FAULT"
    return "At setpoint" if reading.get("at_setpoint") else "Ramping"


def lakeshore_scan_ramp_seconds(currents, rate_a_s) -> float:
    values = list(currents)
    return lakeshore_ramp_seconds(values, rate_a_s) + max(len(values) - 1, 0) * (MAGNON_FIELD_HOLD_S + MAGNON_FIELD_POLL_S)


class MagnonPersistStop:
    """What ends the wait for Persistent: the scan's Stop, the stand-in's own stop request or the program closing."""

    def __init__(self, magnet, stop_event) -> None:
        self.magnet, self.stop_event = magnet, stop_event

    def is_set(self) -> bool:
        return self.magnet._stopped(self.stop_event)

    def wait(self, seconds) -> bool:
        (self.magnet._stop if self.stop_event is None else self.stop_event).wait(seconds)
        return self.is_set()


class MagnonPPMSMagnet:
    label = "PPMS magnet"
    short_label = "PPMS"
    arm_problem = ""

    def __init__(self, logger) -> None:
        self.logger = logger
        self.owner_scope = "Magnon"
        self.reading = {}
        self.setpoint_a = math.nan
        self.current_a = math.nan
        self.last_ramp = {}
        # driven: these tabs set the field (their scan's end takes it to 0 Oe); held_persistent: the PPMS reported
        # Persistent at the setpoint after the field was reached.
        self.driven, self.held_persistent = False, False
        # persist_each: each field is set Persistent before it is measured; off for field sweeps (user, 2026-12-08: "in
        # the AHE scan field ..., the field no need to change to persistent during the scan. after the scan finished
        # change it into persistent is okay." then "also in the PPMS field scan related all mode": Field, Field+Angle,
        # Field+Current of every tab): there the field stays Driven and the scan's end sets it Persistent where it was sent.
        self.persist_each, self.last_rate_oe_s = True, PPMS_FIELD_STOP_ZERO_RATE_OE_S
        self._stop = threading.Event()
        self.resource_name = "the PPMS tab's connection"
        self.identity = "PPMS magnet"

    @property
    def connected(self) -> bool:
        return MAGNON_LINK is not None and MAGNON_LINK.connected

    @property
    def output_on(self) -> bool:
        return self.driven

    @property
    def effective_max_a(self) -> float:
        return PPMS_FIELD_LIMIT_OE

    def check_current(self, current_a) -> float:
        try:
            value = float(current_a)
        except (TypeError, ValueError):
            value = math.nan
        if not math.isfinite(value) or abs(value) > PPMS_FIELD_LIMIT_OE:
            raise ValueError(f"The field must be a number within ±{PPMS_FIELD_LIMIT_OE:g} Oe")
        return value + 0.0

    def check_rate(self, rate_a_s) -> float:
        try:
            rate = float(str(rate_a_s).strip())
        except (TypeError, ValueError):
            raise ValueError("Rate Oe/s must be a number") from None
        return float(validate_ppms_field_command(0.0, rate)[1])

    def request_stop(self) -> None:
        self._stop.set()

    def clear_stop_request(self) -> None:
        self._stop.clear()

    def connect(self, resource_name: str = "") -> str:
        self.read_state()
        return self.identity

    def disconnect(self, closing: bool = False) -> None:
        return None

    def safe_output_off(self) -> None:
        return None

    def _require(self):
        link = magnon_link()
        if not link.connected:
            raise RuntimeError("The PPMS is not connected: connect it in the PPMS tab first")
        return link

    def read_state(self) -> dict:
        return self._as_reading(self._require().read())

    def _as_reading(self, data) -> dict:
        field, status = float(data["field_oe"]), str(data.get("field_status", "") or "")
        target = self.setpoint_a if math.isfinite(self.setpoint_a) else field
        at_setpoint = (is_ppms_field_persistent(status) and ppms_field_is_ready(data, target) if self.driven and self.held_persistent
                       else ppms_field_is_ready(data, target, driven=self.driven))
        reading = dict(current_a=field, setpoint_a=target, voltage_v=math.nan, output_on=self.driven, field_status=status,
                       at_setpoint=bool(at_setpoint), fault=bool(is_ppms_field_fault(status)), temperature_k=data.get("temperature_k"))
        reading["ramping"] = not reading["at_setpoint"]
        self.current_a, self.reading = field, reading
        return reading

    def start_reading(self) -> dict:
        # A scan starts at any field, ramping or not (the PPMS takes a new field command at any time): only a field fault
        # in the PPMS tab's latest reading (or, before it has read, this record's) refuses it.
        data = getattr(getattr(MAGNON_LINK, "state", None), "last_readback", None) if MAGNON_LINK is not None else None
        status = str((data or self.reading or {}).get("field_status", "") or "")
        return dict(self.reading, field_status=status, at_setpoint=not is_ppms_field_fault(status))

    def read_current(self) -> float:
        return float(self.read_state()["current_a"])

    def describe(self) -> dict:
        link = MAGNON_LINK
        return dict(model="PPMS magnet", backend=str(getattr(getattr(link, "remote", None), "backend", "") or ""), unit="Oe",
                    field_limit_oe=PPMS_FIELD_LIMIT_OE, approach="Linear", mode_during_scan="Driven to each field, then Persistent there" if self.persist_each else "Driven (Persistent at the scan's end)",
                    end_of_scan="left where it is (only PPMS to 0 Oe zeroes it)")

    def _stopped(self, stop_event) -> bool:
        return self._stop.is_set() or (stop_event is not None and stop_event.is_set()) or magnon_link().closing

    def ramp_to(self, target_a, rate_a_s, stop_event=None, on_progress=None) -> dict:
        target = self.check_current(target_a)
        _target, rate = validate_ppms_field_command(target, rate_a_s)
        link, started = self._require(), time.monotonic()
        if self._stopped(stop_event):
            raise LakeShoreRampStopped(f"Stop was pressed before the PPMS field was set to {target:+g} Oe; nothing was sent", self.current_a)
        before = self.read_state()
        if before["fault"]:
            raise LakeShoreRampError(f"The PPMS reports the field status {before['field_status']!r}: {target:+g} Oe was not sent; check MultiVu")
        here = float(before["current_a"])
        self.held_persistent = False
        link.remote.set_field(target, rate, PPMS_FIELD_APPROACH_LINEAR, PPMS_FIELD_END_MODE_DRIVEN)
        self.driven, self.setpoint_a, self.last_rate_oe_s = True, target, rate
        self.logger(f"Magnon: PPMS field to {target:+g} Oe at {rate:g} Oe/s (Linear, Driven)")
        deadline, held_since = started + max(3600.0, abs(target - here) / rate + MAGNON_FIELD_EXTRA_TIMEOUT_S), None
        not_before = time.monotonic() + (MAGNON_FIELD_SMALL_STEP_WAIT_S if 0 < abs(target - here) <= MAGNON_FIELD_SMALL_STEP_OE else 0.0)
        while True:
            reading = self.read_state()
            if on_progress is not None:
                on_progress(dict(reading))
            if reading["fault"]:
                raise LakeShoreRampError(f"The PPMS reports the field status {reading['field_status']!r} on the way to {target:+g} Oe: check MultiVu")
            now = time.monotonic()
            if reading["at_setpoint"] and now >= not_before:
                held_since = now if held_since is None else held_since
                if now - held_since >= MAGNON_FIELD_HOLD_S:
                    break
            else:
                held_since = None
            if now > deadline:
                raise LakeShoreRampError(f"The PPMS field did not reach {target:+g} Oe in time: it reads {reading['current_a']:+.1f} Oe ({reading['field_status']}); check MultiVu")
            if (stop_event.wait(MAGNON_FIELD_POLL_S) if stop_event is not None else self._stop.wait(MAGNON_FIELD_POLL_S)) or self._stopped(stop_event):
                raise LakeShoreRampStopped(f"Stop was pressed while the PPMS field went to {target:+g} Oe (it read {reading['current_a']:+.1f} Oe); the PPMS goes on to its setpoint unless it is zeroed", reading["current_a"])
        if self.persist_each:
            reading = self._persist(link, target, rate, stop_event, on_progress)
        self.last_ramp = dict(seconds=time.monotonic() - started, start_oe=here, target_oe=target, rate_oe_s=rate)
        return reading

    def _persist(self, link, target, rate, stop_event, on_progress) -> dict:
        """The field reached Driven is set Persistent at the same field, and the page measures only once the PPMS
        reports Persistent there (the PPMS tab's own wait, up to 1800 s).  Stop, or the program closing, ends the
        wait as a stopped ramp: the scan's own end then takes the field to 0 Oe, Persistent."""
        self.logger(f"Magnon: PPMS field {target:+g} Oe reached; setting it Persistent")
        stop = MagnonPersistStop(self, stop_event)
        shown = self._readback(link, on_progress)
        result = finalize_ppms_field_persistent(link.remote, intended_target_oe=target, rate_oe_s=rate, approach_code=PPMS_FIELD_APPROACH_LINEAR,
                                                abort_event=stop, on_readback=shown, logger=self.logger, wait_for_stable=False)
        if not result.confirmed:
            if self._stopped(stop_event):
                raise LakeShoreRampStopped(f"Stop was pressed while the PPMS field went Persistent at {target:+g} Oe; the field is left there", self.current_a)
            raise LakeShoreRampError(f"The PPMS field {target:+g} Oe was not confirmed Persistent ({result.outcome}): {result.message or result.error or 'check MultiVu'}")
        self.held_persistent = True
        self.logger(f"Magnon: PPMS field {target:+g} Oe Persistent")
        return self.read_state()

    def _readback(self, link, on_progress=None):
        # What the Persistent / 0 Oe waits read goes to the PPMS tab's Live readings too (user, 2026-12-08: "when set
        # PPMS to 0 Oe, the live readings should also work!"): screen only.
        def shown(data):
            link.show_live(data)
            if on_progress is not None:
                on_progress(dict(self._as_reading(data)))
        return shown

    def persist_at_end(self, on_progress=None) -> dict:
        """A scan that left the field Driven (AHE) ends with it Persistent at the field it was last sent to; PPMS to 0 Oe
        or the program closing ends the wait."""
        link, target = self._require(), self.setpoint_a
        if self.read_state()["fault"]:
            self.logger(f"Magnon: scan ended; the PPMS field status is {self.reading.get('field_status')!r}: left as it is, not set Persistent")
            return None
        self.logger(f"Magnon: scan ended; setting the PPMS field {target:+g} Oe Persistent")
        shown = self._readback(link, on_progress)
        result = finalize_ppms_field_persistent(link.remote, intended_target_oe=target, rate_oe_s=self.last_rate_oe_s, approach_code=PPMS_FIELD_APPROACH_LINEAR,
                                                abort_event=MagnonPersistStop(self, None), on_readback=shown, logger=self.logger, wait_for_stable=False)
        if not result.confirmed:
            raise RuntimeError(f"{target:+g} Oe Persistent was not confirmed ({result.outcome}): {result.message or result.error or 'check MultiVu'}")
        self.held_persistent = True
        self.logger(f"Magnon: PPMS field {target:+g} Oe Persistent")
        return self.read_state()

    def zero(self, rate_a_s=None, minimum_rate_a_s=None) -> dict:
        link = self._require()
        link.remote.set_field(0.0, PPMS_FIELD_STOP_ZERO_RATE_OE_S, PPMS_FIELD_APPROACH_LINEAR, PPMS_FIELD_END_MODE_PERSISTENT)
        self.setpoint_a = 0.0
        self.logger(f"Magnon: PPMS field to 0 Oe at {PPMS_FIELD_STOP_ZERO_RATE_OE_S:g} Oe/s, then Persistent")
        result = finalize_ppms_field_persistent(link.remote, intended_target_oe=0.0, rate_oe_s=PPMS_FIELD_STOP_ZERO_RATE_OE_S, approach_code=PPMS_FIELD_APPROACH_LINEAR,
                                                on_readback=self._readback(link), logger=self.logger, already_commanded=True, wait_for_stable=False)
        if not result.confirmed:
            raise RuntimeError(f"0 Oe Persistent was not confirmed ({result.outcome}): {result.message or result.error or 'check MultiVu'}")
        self.driven, self.held_persistent = False, False
        return self.read_state()


class MagnonPPMSField:
    label = "PPMS field"

    def __init__(self, logger) -> None:
        self.logger = logger
        self.owner_scope = "Magnon"
        self.resource_name = "the PPMS tab's connection"

    @property
    def connected(self) -> bool:
        return MAGNON_LINK is not None and MAGNON_LINK.connected

    @staticmethod
    def value_in_gauss(value) -> float:
        return float(value)

    def read_field(self) -> float:
        link = magnon_link()
        if not link.connected:
            raise RuntimeError("The PPMS is not connected: connect it in the PPMS tab first")
        return float(link.read()["field_oe"])

    def connect(self, resource_name: str = "") -> str:
        self.read_field()
        return self.label

    def disconnect(self) -> None:
        return None


def newmark_angle_text(px, steps_per_degree):
    if px is None:
        return "an unread angle"
    return f"{float(px):+.3f}°"


def newmark_stage_text(state):
    text = f"Rotator: {float(state.get('angle_deg')):+.3f}°"
    status = str(state.get("status_text", "") or "")
    return text if status in ("", "AtTarget", "AtIndexSwitch") else f"{text}, {status}"


class MagnonPPMSRotator:
    label = "PPMS rotator"
    READY = ("AtTarget", "AtIndexSwitch")

    def __init__(self, logger) -> None:
        self.logger = logger
        self.owner_scope = "Magnon"
        self.in_move = False
        self.motion_may_run = False
        self.stop_aborted = None
        self.last_state = {}
        self.steps_per_degree = 1.0
        self.identity = "PPMS Horizontal Rotator"
        self.version = ""
        self.resource_name = "the PPMS tab's connection (QDInstrument)"

    @property
    def connected(self) -> bool:
        return MAGNON_LINK is not None and MAGNON_LINK.rotator_ready

    def share_stop_record(self, ownership) -> None:
        return None

    def _probe(self):
        link = magnon_link()
        if not link.rotator_ready:
            raise NewmarkStageError("The rotator needs the PPMS connected in the PPMS tab with the QDInstrument backend")
        return PPMSMotorDebug(link.remote.active)

    def read_state(self) -> dict:
        data = self._probe().read()
        angle, status = float(data["angle_deg"]), str(data.get("status", ""))
        magnon_link().show_live(motor=data)
        state = dict(px=angle, mst=status, moving=status == "Moving", status_text=status, steps_per_degree=1.0, angle_deg=angle)
        self.last_state = state
        return state

    def check_ready(self):
        state = self.read_state()
        if state["status_text"] not in self.READY:
            raise NewmarkRefused(f"The PPMS rotator reports {state['status_text']} at {state['angle_deg']:+.3f}°, so no move is sent: check MultiVu")
        return state["status_text"]

    def connect(self, resource: str = "auto") -> str:
        self.read_state()
        return self.identity

    def disconnect(self) -> None:
        return None

    def clear_limit_error(self) -> None:
        raise NewmarkStageError("The PPMS rotator has no limit error to clear from here: use MultiVu")

    def enable_driver(self) -> None:
        raise NewmarkStageError("The PPMS rotator has no driver switch here: use MultiVu")

    def set_zero(self):
        raise NewmarkStageError("The PPMS rotator's zero is set in MultiVu, not here")

    def _still(self) -> dict:
        deadline = time.monotonic() + MAGNON_ROTATOR_SETTLE_S
        while True:
            state = self.read_state()
            if not state["moving"] or time.monotonic() >= deadline:
                return state
            time.sleep(0.5)

    def stop(self) -> dict:
        state = self._still()
        self.motion_may_run = bool(state["moving"])
        return dict(stopped=not state["moving"], px=state["angle_deg"], notes=[], steps_per_degree=1.0, angle_deg=state["angle_deg"], aborted=False)

    def move_to_deg(self, target_deg, stop_event, on_progress=None) -> dict:
        target = float(target_deg)
        if not math.isfinite(target) or not MAGNON_ROTATOR_MIN_DEG <= target <= MAGNON_ROTATOR_MAX_DEG:
            raise NewmarkRefused(f"The PPMS rotator travels from {MAGNON_ROTATOR_MIN_DEG:g}° to {MAGNON_ROTATOR_MAX_DEG:g}°; {target:g}° was not sent")
        link, probe = magnon_link(), self._probe()
        slowdown = link.slowdown()
        def cancelled() -> bool:
            return stop_event.is_set() or link.closing
        state = self.read_state()
        if state["status_text"] not in self.READY:
            raise NewmarkRefused(f"The PPMS rotator reports {state['status_text']} at {state['angle_deg']:+.3f}°, so no move is sent: check MultiVu")
        if cancelled():
            raise NewmarkStopRequested(True, state["angle_deg"], steps_per_degree=1.0, before=True)
        self.in_move, moved = True, False
        try:
            for step in ppms_scan_axis(state["angle_deg"], target, MAGNON_ROTATOR_STEP_DEG)[1:]:
                if cancelled():
                    raise PPMSScanCancelled("Stop")
                moved = True
                result = probe.move_and_verify(step, slowdown, cancelled=cancelled, index_target=target)
                if on_progress is not None:
                    on_progress(result["angle_deg"], float(result["angle_deg"]))
                if abs(float(result["angle_deg"]) - target) <= 0.06:
                    break
            self.motion_may_run = False
            return self.read_state()
        except PPMSScanCancelled:
            try:
                here = self._still()
            except Exception as error:
                self.motion_may_run = True
                raise NewmarkMotionError(f"Stop was pressed during a rotator move and the angle could not be read afterwards ({error}): check MultiVu", False, None, stop_ran=True) from error
            self.motion_may_run = bool(here["moving"])
            raise NewmarkStopRequested(not here["moving"], here["angle_deg"], steps_per_degree=1.0, before=not moved) from None
        except NewmarkStageError:
            raise
        except Exception as error:
            raise NewmarkMotionError(f"The PPMS rotator move to {target:+g}° failed: {error}", False, None, stop_ran=True) from error
        finally:
            self.in_move = False


def rte_outputs_text(results, check=True, supply='KEPCO'):
    left = bool(results) and results.get("kepco") == MAGNON_FIELD_LEFT
    names = ("6221",) if left else ("6221", supply)
    if results:
        six = results.get("6221", "")
        avtech = {"Avtech": results["avtech"]} if "avtech" in results else {}
        results = {**avtech, "6221": six if six == "zeroed" else "zero FAILED", **({} if left else {supply: results.get("kepco", "")})}
        names = (*avtech, *names)
    text = scan_end_outputs_text(results, names, check=check, together=" and ".join(reversed(names)) if len(names) == 2 else "")
    return f"{text}; {supply} field {MAGNON_FIELD_LEFT}" if left else text


def rte_unconfirmed_outputs(results, supply='KEPCO') -> list[str]:
    if not results:
        return ["6221", supply]
    failed = [] if results.get("6221") == "zeroed" else ["6221"]
    if results.get("avtech", "zeroed") not in ("zeroed", "not connected"):
        failed.insert(0, "Avtech")
    if results.get("kepco") not in ("zeroed", "not connected", MAGNON_FIELD_LEFT):
        failed.append(supply)
    return failed


# The rotator angle where H is parallel to I (user, 2026-12-21, relayed: "add a function to return the H || I direction in
# the program."), from an angle scan with SR830s at 1w (X) and 2w (Y): the 1w planar Hall fit c0 + c1 cos + s1 sin + c2
# cos 2t + s2 sin 2t + drift gives two zero pairs (H || I and H perp I, mod 180); the 2w fit A cos p + B (2 cos^3 p -
# cos p) + C cos 2p + D sin 2p + R0 at p = t - candidate is better at H || I.  Without 2w only the two candidates.
# Pure Python (the program runs without numpy).  At a run's close: a Log line and an "h_parallel_i" event in the run
# log per outer field; no CSV column or log field is renamed, and nothing is sent to an instrument.
def _hpi_lstsq(columns, values):
    n = len(columns)
    normal = [[sum(a * b for a, b in zip(columns[i], columns[j])) for j in range(n)] + [sum(a * v for a, v in zip(columns[i], values))] for i in range(n)]
    for k in range(n):
        pivot = max(range(k, n), key=lambda r: abs(normal[r][k]))
        if abs(normal[pivot][k]) < 1e-300:
            return None
        normal[k], normal[pivot] = normal[pivot], normal[k]
        for r in range(n):
            if r != k:
                f = normal[r][k] / normal[k][k]
                normal[r] = [a - f * b for a, b in zip(normal[r], normal[k])]
    coefficients = [normal[k][n] / normal[k][k] for k in range(n)]
    residuals = [v - sum(c * col[i] for c, col in zip(coefficients, columns)) for i, v in enumerate(values)]
    return coefficients, residuals


def _hpi_inverse_diagonal(columns):
    n = len(columns)
    m = [[sum(a * b for a, b in zip(columns[i], columns[j])) for j in range(n)] + [1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
    for k in range(n):
        pivot = max(range(k, n), key=lambda r: abs(m[r][k]))
        m[k], m[pivot] = m[pivot], m[k]
        p = m[k][k]
        m[k] = [a / p for a in m[k]]
        for r in range(n):
            if r != k:
                f = m[r][k]
                m[r] = [a - f * b for a, b in zip(m[r], m[k])]
    return [m[i][n + i] for i in range(n)]


def _hpi_fit_2w(theta, values, axis):
    phi = [math.radians(t - axis) for t in theta]
    columns = [[math.cos(p) for p in phi], [2 * math.cos(p) ** 3 - math.cos(p) for p in phi], [math.cos(2 * p) for p in phi], [math.sin(2 * p) for p in phi], [1.0] * len(phi)]
    fit = _hpi_lstsq(columns, values)
    if fit is None:
        return None
    coefficients, residuals = fit
    rss = sum(r * r for r in residuals)
    dof = max(len(values) - len(columns), 1)
    sigma_a = math.sqrt(max(_hpi_inverse_diagonal(columns)[0], 0.0) * rss / dof)
    return dict(axis=axis % 360.0, a=coefficients[0], a_error=sigma_a, b=coefficients[1], rms=math.sqrt(rss / len(values)))


def shhv_h_parallel_i(points):
    one = [(t, r1, s) for t, r1, _r2, s in points if r1 is not None and math.isfinite(r1)]
    if len({round(t % 360.0, 3) for t, _r, _s in one}) < 9 or max(t for t, _r, _s in one) - min(t for t, _r, _s in one) < 175.0:
        return None
    theta = [t for t, _r, _s in one]
    start, span = min(s for _t, _r, s in one), (max(s for _t, _r, s in one) - min(s for _t, _r, s in one)) or 1.0
    rad = [math.radians(t) for t in theta]
    columns = [[1.0] * len(rad), [math.cos(x) for x in rad], [math.sin(x) for x in rad], [math.cos(2 * x) for x in rad], [math.sin(2 * x) for x in rad], [(s - start) / span for _t, _r, s in one]]
    fit = _hpi_lstsq(columns, [r for _t, r, _s in one])
    if fit is None:
        return None
    c2, s2 = fit[0][3], fit[0][4]
    centre = math.degrees(math.atan2(s2, c2)) / 2.0
    first = (centre + 45.0) % 180.0
    candidates = sorted((first, (first + 90.0) % 180.0))
    result = dict(points_1w=len(one), amplitude_2theta_ohm=math.hypot(c2, s2), candidates_deg=candidates)
    two = [(t, r2) for t, _r1, r2, _s in points if r2 is not None and math.isfinite(r2)]
    if len({round(t % 360.0, 3) for t, _r in two}) < 9:
        result.update(decided=False)
        return result
    theta2, values2 = [t for t, _r in two], [r for _t, r in two]
    fits = [_hpi_fit_2w(theta2, values2, axis) for axis in candidates]
    if any(f is None for f in fits):
        result.update(decided=False)
        return result
    best, other = sorted(fits, key=lambda f: f["rms"])
    grid = [(f["rms"], axis) for axis in [i * 0.5 for i in range(360)] for f in [_hpi_fit_2w(theta2, values2, axis)] if f]
    _rms, coarse = min(grid)
    free = min((f["rms"], f["axis"]) for f in (_hpi_fit_2w(theta2, values2, coarse + d * 0.01) for d in range(-50, 51)) if f)[1] % 180.0
    off = abs((free - best["axis"] + 90.0) % 180.0 - 90.0)
    warnings = []
    if other["rms"] < 1.2 * best["rms"]:
        warnings.append("the two residuals are close")
    if off > 30.0:
        warnings.append(f"the free 2w axis is {off:.0f} deg from it")
    result.update(decided=True, h_parallel_i_deg=best["axis"], h_perpendicular_i_deg=other["axis"], a_ohm=best["a"], a_error_ohm=best["a_error"],
                  rms_parallel_ohm=best["rms"], rms_perpendicular_ohm=other["rms"], free_axis_deg=free, free_axis_off_deg=off, warnings=warnings, points_2w=len(two))
    return result


def shhv_h_parallel_i_points(rows):
    groups = {}
    for row in rows:
        if row.get("scan_mode") not in RTE_ANGLE_MODES:
            continue
        try:
            angle, current = float(row["stage_angle_deg"]), float(row["6221_current_rms_ma"]) * 1e-3
            elapsed = float(row.get("elapsed_s") or 0.0)
        except (KeyError, TypeError, ValueError):
            continue
        if not (math.isfinite(angle) and math.isfinite(current) and current > 0):
            continue
        r1 = r2 = None
        for key, value in row.items():
            if key.startswith("sr830_") and key.endswith("_harmonic") and str(value).strip() in ("1", "2"):
                part = "x" if str(value).strip() == "1" else "y"
                try:
                    reading = float(row.get(f"{key[:-len('_harmonic')]}_{part}_v"))
                except (TypeError, ValueError):
                    continue
                if part == "x" and r1 is None:
                    r1 = reading / current
                elif part == "y" and r2 is None:
                    r2 = reading / current
        outer = next((f"{name} {row[key]}" for key, name in (("outer_target_field_g", "Oe"), ("outer_current_index", "current #")) if str(row.get(key) or "").strip()), "")
        groups.setdefault(outer, []).append((angle, r1, r2, elapsed))
    return groups


def shhv_h_parallel_i_text(outer, result):
    where = f" at {outer.split(' ', 1)[1]} {outer.split(' ', 1)[0]}" if outer.startswith("Oe ") else f" ({outer})" if outer else ""
    if not result.get("decided"):
        first, second = result["candidates_deg"]
        return f"H || I{where}: rotator {first:.1f}\u00b0 or {second:.1f}\u00b0 (each also +180\u00b0); no 2\u03c9 in the run, the 1\u03c9 data cannot decide"
    axis, perpendicular = result["h_parallel_i_deg"], result["h_perpendicular_i_deg"]
    text = (f"H || I{where}: rotator {axis:.1f}\u00b0 / {axis + 180:.1f}\u00b0; A = {result['a_ohm'] * 1e6:+.1f} \u00b1 {result['a_error_ohm'] * 1e6:.1f} \u00b5\u03a9 at {axis:.1f}\u00b0; "
            f"2\u03c9 residual {result['rms_parallel_ohm'] * 1e6:.1f} \u00b5\u03a9 vs {result['rms_perpendicular_ohm'] * 1e6:.1f} \u00b5\u03a9 at {perpendicular:.1f}\u00b0; "
            f"free 2\u03c9 axis {result['free_axis_deg']:.1f}\u00b0 ({result['free_axis_off_deg']:.0f}\u00b0 off)")
    return text + ("; WARNING: " + ", ".join(result["warnings"]) if result["warnings"] else "")


def shhv_h_parallel_i_report(csv_path):
    with open(csv_path, newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    report = []
    for outer, points in shhv_h_parallel_i_points(rows).items():
        result = shhv_h_parallel_i(points)
        if result is not None:
            report.append((shhv_h_parallel_i_text(outer, result), dict(outer=outer, **result)))
    return report


def magnon_h_parallel_i_kept(events, run):
    decided = [event for event in events if event.get("decided")]
    if not decided:
        return None
    def field(event):
        try:
            return abs(float(str(event.get("outer", "")).split(" ", 1)[1])) if str(event.get("outer", "")).startswith("Oe ") else 0.0
        except (IndexError, ValueError):
            return 0.0
    best = max(decided, key=field)
    return dict(axis_deg=float(best["h_parallel_i_deg"]) % 180.0, outer=best.get("outer", ""), run=run, warnings=list(best.get("warnings", ())))


def magnon_axis_near(axis_deg, here_deg):
    choices = [axis_deg % 180.0 + turn for turn in (0.0, 180.0, 360.0)]
    choices = [angle for angle in choices if MAGNON_ROTATOR_MIN_DEG <= angle <= MAGNON_ROTATOR_MAX_DEG]
    return min(choices, key=lambda angle: abs(angle - here_deg))


class MagnonPanel(RTEPanel):
    ppms_page_name = 'SHHV'

    # While these tabs run a job or a scan the PPMS tab is held busy; both flags are set and cleared on the Tk thread.
    @property
    def ppms_environment_busy(self):
        return self.__dict__.get('ppms_environment_busy', False)

    @ppms_environment_busy.setter
    def ppms_environment_busy(self, value):
        self.__dict__['ppms_environment_busy'] = value
        self._magnon_claim()

    @property
    def ppms_field_scan_running(self):
        return self.__dict__.get('ppms_field_scan_running', False)

    @ppms_field_scan_running.setter
    def ppms_field_scan_running(self, value):
        self.__dict__['ppms_field_scan_running'] = value
        self._magnon_claim()

    def _magnon_rotator_speed_box(self, slot):
        # The rotator's speed beside the stage buttons of every tab (user, 2026-12-07: "add the speed setting of rotator
        # here, apply the value when do PHE, SHHV angle scan"): the PPMS tab's own "Decel 0–14" box under another name
        # (one value, MultiVu's MOVE slow-down code, 0 fastest, 14 slowest), read when a scan or a move here starts.
        speed = getattr(self._magnon_connection_panel(), 'ppms_motor_speed_var', None)
        if speed is None:
            return
        box = ttk.Frame(slot)
        box.grid(row=0, column=1, sticky='w', padx=(6, 0))
        ttk.Label(box, text='Speed').grid(row=0, column=0, padx=(0, 3))
        entry = ttk.Entry(box, textvariable=speed, width=4)
        entry.grid(row=0, column=1)
        ttk.Label(box, text='(0 fast, 14 slow)').grid(row=0, column=2, padx=(3, 0))
        self.magnon_rotator_speed_entry = entry
        self.rte_edit_widgets.append((entry, 'normal'))

    def _magnon_claim(self):
        if MAGNON_LINK is None:
            return
        wanted = bool(self.__dict__.get('ppms_environment_busy') or self.__dict__.get('ppms_field_scan_running'))
        if not MAGNON_LINK.claim(wanted):
            # The PPMS tab took the PPMS between the check and here: nothing of these tabs may run beside it.
            self.__dict__['ppms_environment_busy'] = self.__dict__['ppms_field_scan_running'] = False
            raise RuntimeError(f'{MAGNON_LINK.busy_reason() or "The PPMS tab is busy"}: nothing was started here')

    def _magnon_scan_fields(self, names):
        """The largest |field| (Oe) the scan about to start will ask for, from the start routine's own plan."""
        mode, plan, outer = names.get('mode'), names.get('plan') or (), names.get('outer') or ()
        values = []
        if mode in RTE_FIELD_SWEEP_MODES:
            values += [value for _loop, _point, value in plan]
        elif mode in RTE_ANGLE_FIELD_MODES:
            values += list(outer)
        elif mode in ('Angle', 'Angle+Current') and names.get('field_current') is not None:
            values.append(names['field_current'])
        elif mode in SWITCH_MODES:
            pulse = names.get('pulse') or {}
            values += list(outer) + [state[1] for state in pulse.get('states') or () if len(state) > 1]
        values = [abs(float(value)) for value in values if isinstance(value, (int, float)) and math.isfinite(value)]
        return max(values) if values else None

    def _ask_scan_start(self, title, question, expected, warning='', **options) -> bool:
        mode = self.ppms_simple_mode.get()
        if mode != 'Current':
            largest = None
            try:
                largest = self._magnon_scan_fields(sys._getframe(1).f_locals)
            except Exception:
                largest = None
            data = magnon_link().cached()
            now = ''
            if isinstance(data, dict):
                try:
                    now = f" The PPMS field now: {float(data['field_oe']):+.1f} Oe ({data.get('field_status', '')})."
                except (KeyError, TypeError, ValueError):
                    now = ''
            rate = str(self.rte_magnet_rate.get()).strip()
            note = (f"This scan sets the PPMS field" + (f", up to {largest:g} Oe ({largest / 1e4:g} T)," if largest is not None else '')
                    + f" at {rate} Oe/s (Driven), " + ("keeps it Driven while it measures and sets it Persistent at its end" if mode in RTE_FIELD_SWEEP_MODES else "sets each field Persistent before it is measured")
                    + ", and leaves the field where it ends (only PPMS to 0 Oe zeroes it): the ramps and the"
                    + f" Persistent switches are not all in the time below.{now}")
            if mode in RTE_STAGE_MODES or mode == SWITCH_SCAN_MODE:
                note += ' It turns the PPMS rotator.'
            warning = f'{warning}\n\n{note}' if warning else note
        return super()._ask_scan_start(title, question, expected, warning=warning, **options)

    def _rte_set_field(self):
        messagebox.showinfo(self.ppms_page_name, 'Set the field in the PPMS tab: these tabs set it only in their scans.', parent=self.root)

    def _rte_apply_drive(self):
        self._rte_set_field()

    def _rte_zero(self):
        """The red "PPMS to 0 Oe" button, the only thing that takes the field to 0 Oe (user, 2026-12-07).  While a scan
        or a job of these tabs runs it stops it, and the field goes to 0 Oe, Persistent, once it has ended: at the scan's
        own end when that is still to come, otherwise as soon as these tabs are free again."""
        if self.rte_closed or self.closing:
            return
        magnet = self.rte_controllers['lakeshore']
        if self.ppms_field_scan_running or self.ppms_environment_busy:
            self.__dict__['magnon_stop_leaves_field'] = False      # even after Stop: this button asks for 0 Oe
            self.__dict__['magnon_zero_wanted'] = True
            self.ppms_field_scan_stop_event.set()
            self.rte_stage_stop_event.set()
            magnet.request_stop()
            self.rte_drive_live.set('Stop requested; the field goes to 0 Oe, Persistent, when the scan has ended')
            self._magnon_zero_when_free()
            return
        self.__dict__['magnon_zero_wanted'] = False
        title, link = f'{self.ppms_page_name}: PPMS to 0 Oe', magnon_link()
        if self._magnon_refused(title):
            return
        if not link.connected:
            messagebox.showerror(title, 'The PPMS is not connected: connect it in the PPMS tab first.', parent=self.root)
            return
        if not link.safety_ticked():
            messagebox.showerror(title, 'Tick the safety confirmation of the PPMS tab first: this ramps the PPMS field.', parent=self.root)
            return
        data, now = link.cached(), 'its present field'
        if isinstance(data, dict):
            try:
                now = f"{float(data['field_oe']):+.1f} Oe ({data.get('field_status', '')})"
            except (KeyError, TypeError, ValueError):
                pass
        if not magnet.driven and not messagebox.askyesno(title, f'The field was not set by these tabs. Ramp the PPMS from {now} to 0 Oe at {PPMS_FIELD_STOP_ZERO_RATE_OE_S:g} Oe/s and set it Persistent?', icon='warning', parent=self.root):
            return
        self.ppms_field_scan_stop_event.clear()
        magnet.clear_stop_request()
        self.rte_drive_live.set('PPMS field: going to 0 Oe')
        self._rte_submit(magnet.zero, lambda _reading: self.rte_drive_live.set('PPMS field: 0 Oe, Persistent'),
                         failed=lambda error: self.rte_drive_live.set(f'PPMS 0 Oe NOT confirmed: {short_status_error(error, 60)}'))

    def _ppms_sr830_expand_x1(self, key, address):
        for channel, name in ((1, 'X'), (2, 'Y')):
            offset, expand = self._ppms_query_numbers(key, f'OEXP? {channel}', 2)
            if int(round(expand)) != 0:
                self._ppms_write_sr830_checked(key, f'OEXP {channel},{offset:.2f},0')
                expand = self._ppms_query_numbers(key, f'OEXP? {channel}', 2)[1]
                if int(round(expand)) != 0:
                    raise RuntimeError(f'SR830 #{address} {name} expand readback mismatch: requested x1, read code {int(round(expand))}')

    def _magnon_zero_when_free(self):
        # A press during a scan or job that its end did not act on (no field set by the scan, or pressed after its end's
        # field step): the 0 Oe follows here once these tabs are free, without the idle button's question.
        if self.rte_closed or self.closing or not self.__dict__.get('magnon_zero_wanted'):
            return
        if self.ppms_field_scan_running or self.ppms_environment_busy:
            self.root.after(500, self._magnon_zero_when_free)
            return
        self.__dict__['magnon_zero_wanted'] = False
        title, link, magnet = f'{self.ppms_page_name}: PPMS to 0 Oe', magnon_link(), self.rte_controllers['lakeshore']
        problem = (link.busy_reason() or ('The PPMS is not connected: connect it in the PPMS tab first.' if not link.connected else '')
                   or ('' if link.safety_ticked() else 'Tick the safety confirmation of the PPMS tab first: this ramps the PPMS field.'))
        if problem:
            self.rte_drive_live.set('PPMS 0 Oe NOT sent: press PPMS to 0 Oe again')
            messagebox.showerror(title, f'{problem}\n\nThe field was NOT taken to 0 Oe.', parent=self.root)
            return
        self.ppms_field_scan_stop_event.clear()
        magnet.clear_stop_request()
        self.rte_drive_live.set('PPMS field: going to 0 Oe')
        self._rte_submit(magnet.zero, lambda _reading: self.rte_drive_live.set('PPMS field: 0 Oe, Persistent'),
                         failed=lambda error: self.rte_drive_live.set(f'PPMS 0 Oe NOT confirmed: {short_status_error(error, 60)}'))

    def ppms_sources_off(self):
        # This page's I off also stops a scan of the PPMS tab, which uses the same 6221 (see guard_ppms_tab).
        super().ppms_sources_off()
        ppms = getattr(MAGNON_LINK, 'panel', None) if MAGNON_LINK is not None else None
        if ppms is not None and (MAGNON_LINK.state.scan_running or getattr(getattr(ppms, 'macro_runner', None), 'running', False)):
            try:
                stop_macro = getattr(ppms.macro_runner, 'stop', None)
                if stop_macro is not None:
                    stop_macro()
                ppms.ppms_sources_off()
            except Exception as error:
                self.thread_log(f'{self.ppms_page_name} I off: the PPMS tab\'s scan was not stopped: {error}')

    def safe_close_ppms(self):
        # The timers are cancelled here, where a window that is already gone is not an error, so that the close below
        # always reaches the part that switches the 6221 off.
        for name in ('ppms_poll_after_id', 'zurich_after_id', 'rte_live_time_after'):
            timer = self.__dict__.get(name)
            if timer is not None:
                try:
                    self.root.after_cancel(timer)
                except Exception:
                    pass
                self.__dict__[name] = None
        super().safe_close_ppms()

    def post_ui(self, callback):
        self.parent_app.post_ui(callback)

    def append_log(self, message):
        self.parent_app.append_log(message)

    def _magnon_refused(self, title) -> bool:
        reason = magnon_link().busy_reason()
        if reason:
            messagebox.showinfo(title, f'{reason}. Wait for it to end, or stop it there, then try again here.', parent=self.root)
        return bool(reason)

    def _rte_submit(self, operation, done=None, then=None, stage_fix=None, failed=None):
        if self.rte_closed or self.closing or self.ppms_environment_busy or self.ppms_field_scan_running:
            return
        if self._magnon_refused(self.ppms_page_name):
            return
        super()._rte_submit(operation, done, then=then, stage_fix=stage_fix, failed=failed)

    def _rte_close_recorder(self, outcome, **details):
        recorder = self.__dict__.get('rte_recorder')
        if recorder is not None and not recorder.closed and recorder.rows_written:
            try:
                found = []
                for text, event in shhv_h_parallel_i_report(recorder.csv_path):
                    self.thread_log(f'{self.ppms_page_name}: {text}')
                    recorder.event('h_parallel_i', **event)
                    found.append(event)
                kept = magnon_h_parallel_i_kept(found, recorder.directory.name)
                if kept is not None:
                    self.magnon_h_parallel_i = kept
            except Exception as error:
                self.thread_log(f'{self.ppms_page_name}: H || I not found ({error})')
        super()._rte_close_recorder(outcome, **details)

    # SHHV-OOP's H || I / H perp I buttons (user, 2026-12-21: "When I click H || I, use the value calculate from SHHV module."):
    # besides the file-name tag, a click puts the rotator angle of the last decided H || I (the SHHV angle scan's, at its
    # highest field) in the Stage box, the one of the two (X, X + 180) nearest the rotator; H perp I is X + 90.  The rotator
    # turns only when Move stage is pressed.  Without a decided H || I in this session the box is left and the Log says so.
    def _rte_pick_geometry(self, tag):
        super()._rte_pick_geometry(tag)
        if self.rte_sse_geometry.get() != tag:
            return
        kept = self.__dict__.get('magnon_h_parallel_i')
        if not kept:
            self.thread_log(f'{self._rte_run_name()}: no H || I found yet in this session (run an SHHV angle scan with SR830s at 1\u03c9 and 2\u03c9); the Stage box is left as it is')
            return
        last = getattr(getattr(MAGNON_LINK, 'state', None), 'last_readback', None) or {}
        try:
            here = float(last['angle_deg'] if last.get('angle_deg') is not None else str(self.rte_stage_target.get()).strip())
        except (TypeError, ValueError):
            here = 0.0
        perpendicular = tag == 'H\u22a5I'
        target = magnon_axis_near(kept['axis_deg'] + (90.0 if perpendicular else 0.0), here)
        self.rte_stage_target.set(f'{target:.1f}')
        name = 'H \u22a5 I' if perpendicular else 'H || I'
        self.thread_log(f"{self._rte_run_name()}: Stage box {target:.1f}\u00b0 ({name}; H || I at {kept['axis_deg']:.1f}\u00b0 from {kept['run']}, {kept['outer']}); press Move stage to turn the rotator")

    def start_ppms_field_scan(self):
        if self.rte_closed or self.closing or self.ppms_environment_busy or self.ppms_field_scan_running:
            return
        # A scan's end never moves the PPMS field (user, 2026-12-07: "only the "PPMS to 0 Oe" button will takes field to 0
        # Oe pls!"): pressing that button during the scan is what makes its end take the field to 0 Oe.
        self.__dict__['magnon_stop_leaves_field'] = True
        self.__dict__['magnon_zero_wanted'] = False
        link, title = magnon_link(), f'{self.ppms_page_name} scan'
        if self._magnon_refused(title):
            return
        # "Set by these tabs" is per scan: a field the PPMS tab set since is not this scan's to zero.
        self.rte_controllers['lakeshore'].driven = False
        self.rte_controllers['lakeshore'].persist_each = self.ppms_simple_mode.get() not in RTE_FIELD_SWEEP_MODES
        problem = ('' if link.connected else 'The PPMS is not connected: connect it in the PPMS tab first. These scans read its field, and set its field and rotator.')
        if not problem and self.ppms_simple_mode.get() != 'Current' and not link.safety_ticked():
            problem = "Tick the safety confirmation of the PPMS tab first: this scan sets the PPMS field" + (' and turns its rotator.' if self.ppms_simple_mode.get() in RTE_STAGE_MODES else '.')
        if not problem and (self.ppms_simple_mode.get() in RTE_STAGE_MODES or self.ppms_simple_mode.get() == SWITCH_SCAN_MODE):
            decel = str(link.panel.ppms_motor_speed_var.get()).strip()
            if link.rotator_ready and not (decel.isdigit() and 0 <= int(decel) <= 14):
                problem = f"The rotator's Decel code in the PPMS tab must be a whole number from 0 to 14 (it reads {decel!r})."
        if problem:
            messagebox.showerror(title, problem, parent=self.root)
            return
        super().start_ppms_field_scan()

    def _rte_stage_move(self, target=None):
        link = magnon_link()
        if link.connected and not link.safety_ticked():
            messagebox.showerror(f'{self.ppms_page_name} rotator', 'Tick the safety confirmation of the PPMS tab first: this turns the PPMS rotator.', parent=self.root)
            return
        super()._rte_stage_move(target)

    def _field_setting_inputs(self, target_text, tolerance_text, supply):
        target = self.rte_controllers['lakeshore'].check_current(target_text)
        try:
            tolerance = float(str(tolerance_text).strip())
        except (TypeError, ValueError):
            tolerance = math.nan
        if not math.isfinite(tolerance) or tolerance <= 0:
            tolerance = 2.0
        return target, tolerance

    def _rte_scan_reach_field(self, supply, target_g, limit, step_index, steps):
        target = float(target_g)
        def progress(reading):
            text = f"Field {step_index}/{steps} {target:+g} Oe: {lakeshore_live_text(reading)}"
            self.post_ui(lambda: None if self.rte_closed or self.closing else self.rte_drive_live.set(text))
            self.post_ui(lambda: None if self.rte_closed or self.closing else self.rte_field_live.set(f"PPMS field: {float(reading['current_a']):+.1f} Oe"))
        supply.on_progress = progress
        reading = supply.step(target)
        return dict(current_a=target, field_g=float(reading['current_a']), scatter_g=0.0, target_g=target, tolerance_g=self.rte_scan_field_tolerance_g,
                    step=0, g_per_a=None, reached=True, holding=False, next_current_a=None)

    # Stop turns off only the 6221: the PPMS field and the rotator stay as they are (user, 2026-12-07: "In the PPMS-SHHV,
    # when I click stop, only turn off 6221. the angle and the field no need to change pls."; then "only the "PPMS to 0
    # Oe" button will takes field to 0 Oe pls!", for every tab and every end).  A ramp under way when Stop is pressed
    # still ends at the field it was sent to (in Driven).
    def stop_ppms_field_scan(self):
        if self.ppms_field_scan_running:
            super().stop_ppms_field_scan()
            avtech = 'Avtech off, ' if self.__dict__.get('ppms_active_scan_mode') == SWITCH2_SCAN_MODE else ''
            field = 'then the PPMS field to 0 Oe' if self.__dict__.get('magnon_zero_wanted') else 'PPMS field and rotator left as they are'
            self.ppms_field_scan_status_var.set(f'Stopping; completed CSV points kept; {avtech}6221 zeroed next; {field}')
            return
        super().stop_ppms_field_scan()

    # The rotator speed in the run log (user, 2026-12-07: "log the rotator speed setting in the PPMS-Magnon program"):
    # the MOVE slow-down code these scans send (taken from the PPMS tab's Speed/Decel box when the scan claims the PPMS).
    def _rte_run_settings(self, mode, *args, **kwargs):
        settings = super()._rte_run_settings(mode, *args, **kwargs)
        if mode in RTE_STAGE_MODES or mode == SWITCH_SCAN_MODE:
            link = magnon_link()
            code = getattr(link, 'slowdown_code', None) if link.claimed else None
            if code is None:
                try:
                    code = int(str(link.panel.ppms_motor_speed_var.get()).strip())
                except Exception:
                    code = None
            settings['rotator'] = dict(slowdown_code=code, meaning='PPMS MOVE slow-down code: 0 fastest, 14 slowest', step_deg=MAGNON_ROTATOR_STEP_DEG)
            self.thread_log(f'{self.ppms_page_name} scan: PPMS rotator speed (slow-down code) {code}')
        return settings

    def _rte_zero_outputs_after_scan(self):
        supply, magnet = self._rte_supply(), self.rte_controllers['lakeshore']
        # The flag is read when the field step is reached, so "PPMS to 0 Oe" pressed while the 6221 goes off still counts.
        # Whatever the end (completed, stopped, failed, the window closing) the field is left unless that button was pressed.
        drove, persisted, unconfirmed = bool(magnet.driven), None, ''
        def field_zero():
            nonlocal drove, persisted, unconfirmed
            drove = (drove and not self.__dict__.get('magnon_stop_leaves_field')) or bool(self.__dict__.get('magnon_zero_wanted'))
            if not supply.connected:
                return 'not connected'
            if drove:
                self.__dict__['magnon_zero_wanted'] = False        # the end does it: nothing left for _magnon_zero_when_free
                supply.zero()
            elif not magnet.persist_each and magnet.driven and not magnet.held_persistent and math.isfinite(magnet.setpoint_a):
                # A field sweep kept the field Driven: completed or stopped, it is set Persistent where it was sent (not
                # moved); a field fault (quench) is left as it is.  Not confirmed: its own warning, the field "left".
                try:
                    done = magnet.persist_at_end(self._rte_magnet_progress)
                except Exception as error:
                    unconfirmed = str(error)
                    return None
                persisted = magnet.setpoint_a if done is not None else None
        steps = [('6221', self._rte_zero_6221_after_scan), ('kepco', field_zero)]
        avtech = self.rte_controllers.get('avtech')
        if self.__dict__.get('ppms_active_scan_mode') == SWITCH2_SCAN_MODE and avtech is not None:
            steps.insert(0, ('avtech', lambda: avtech.switch_off() if avtech.connected else 'not connected'))
        results = zero_scan_outputs(steps)
        if not drove and results.get('kepco') == 'zeroed':
            results['kepco'] = MAGNON_FIELD_LEFT
        self._rte_log('outputs_zeroed', **results, magnet_supply=supply.name, **({'field_persistent_oe': persisted} if persisted is not None else {}),
                      **({'field_persistent_failed': unconfirmed} if unconfirmed else {}))
        self.thread_log(f"{self.ppms_page_name} scan end: " + (f"Avtech output off {results['avtech']}; " if 'avtech' in results else '')
                        + f"6221 {results['6221']}; PPMS field {results['kepco']}" + (f", set Persistent at {persisted:+g} Oe" if persisted is not None else '')
                        + (f", NOT confirmed Persistent: {unconfirmed}" if unconfirmed else ''))
        def show():
            if self.rte_closed or self.closing:
                return
            if results.get('avtech', 'zeroed') not in ('zeroed', 'not connected') and avtech is not None and avtech.connected:
                self.rte_connections['avtech'].set('Check output')
            if persisted is not None and self.__dict__.get('rte_drive_live') is not None:
                self.rte_drive_live.set(f'PPMS field: {persisted:+g} Oe, Persistent')
            if unconfirmed and not self.__dict__.get('magnon_zero_wanted'):
                self.rte_drive_live.set('PPMS field NOT confirmed Persistent: check MultiVu')
                messagebox.showwarning(f'{self.ppms_page_name} scan end', f'The PPMS field was left Driven: setting it Persistent at the scan\'s end was not confirmed.\n\n{unconfirmed}\n\nCheck MultiVu.', parent=self.root)
            for name, key, text in (('rte_drive_live', 'kepco', 'PPMS field: 0 Oe, Persistent'), ('ppms_current_live_var', '6221', 'OFF / 0 mA')):
                line = self.__dict__.get(name)
                if line is not None and results[key] == 'zeroed':
                    line.set(text)
        self.post_ui(show)
        return results

    def _initialize_ppms_state(self):
        super()._initialize_ppms_state()
        # One connection per instrument for the whole program (user, 2026-12-07: "once the device is connected. it
        # should be also showed in green LED in other module"; their choice "Share connections"): these tabs use the
        # PPMS tab's 6221, 2400 and SR830s.  The Zurich stays each side's own (different code on the two sides).
        if MAGNON_LINK is not None:
            shared = getattr(MAGNON_LINK.state, 'ppms_instrument_controllers', None) or {}
            for key in MAGNON_SHARED_INSTRUMENTS:
                if key in shared and key in self.ppms_instrument_controllers:
                    self.ppms_instrument_controllers[key] = shared[key]

    def connect_ppms_device(self, key):
        if key in MAGNON_SHARED_INSTRUMENTS and self._magnon_refused(f'{self.ppms_page_name} instruments'):
            return
        super().connect_ppms_device(key)

    def disconnect_ppms_device(self, key):
        if key in MAGNON_SHARED_INSTRUMENTS and self._magnon_refused(f'{self.ppms_page_name} instruments'):
            return
        super().disconnect_ppms_device(key)

    def _rte_idle_read(self, expected):
        # The PPMS tab reads the PPMS once a second: these tabs show that reading and do not ask the PPMS again.
        # While the PPMS tab runs a scan, a macro or a command, the shared 6221 and SR830s are its own: not read here.
        held = bool(MAGNON_LINK is not None and MAGNON_LINK.busy_reason())
        link, magnet = magnon_link(), self.rte_controllers['lakeshore']
        data = link.cached()
        field_display, stage_display, magnet_display = 'PPMS: not connected (connect it in the PPMS tab)', 'Rotator: PPMS not connected', None
        if link.connected:
            field_display, stage_display = 'PPMS field: waiting for the PPMS tab\'s reading', 'Rotator: waiting for the PPMS tab\'s reading'
        if isinstance(data, dict):
            try:
                field, status = float(data['field_oe']), str(data.get('field_status', '') or '')
                field_display = f'PPMS field: {field:+.1f} Oe' + (f' ({status})' if status else '')
                magnet_display = (f"{field:+.1f} Oe" + (f' {status}' if status else '') + ('' if not magnet.driven else ' (set by these tabs)'), 'Connected')
            except (KeyError, TypeError, ValueError):
                pass
            angle = data.get('angle_deg')
            if isinstance(angle, (int, float)) and math.isfinite(angle):
                stage_display = f'Rotator: {float(angle):+.3f}°'
            elif not link.rotator_ready:
                stage_display = 'Rotator: needs the QDInstrument backend'
        references = {}
        for key in self._ppms_sr830_keys():
            if not self.ppms_instrument_controllers[key].connected:
                references[key] = ('Not connected', False, False)
                continue
            if held:
                references[key] = ('In use by the PPMS tab', False, False)
                continue
            try:
                frequency = self._ppms_query_numbers(key, 'FREQ?', 1)[0]
                status = self._ppms_read_sr830_status(key)
                valid = not (status & 8) and math.isclose(frequency, expected, rel_tol=.005, abs_tol=.1)
                references[key] = ('LOCK reference locked' if valid else 'WARNING reference unlocked / frequency mismatch', valid, bool(status & 7))
            except Exception as error:
                references[key] = ('Read failed: ' + short_status_error(error, 45), False, False)
        return dict(field_display=field_display, current_display='in use by the PPMS tab' if held else self._read_ppms_current_display(), references=references, stage_display=stage_display, magnet_display=magnet_display)

    def _rte_show_magnet_choice(self):
        for widgets in (self.__dict__.get('rte_supply_widgets') or {}).values():
            for widget in widgets[:3]:
                widget.grid_remove()
        if 'rte_limit_label' in self.__dict__:
            self.rte_limit_label.configure(text='Rate Oe/s')
            self.rte_limit_entry.configure(textvariable=self.rte_magnet_rate)
        if 'rte_magnet_off_button' in self.__dict__:
            self.rte_magnet_off_button.configure(text='PPMS to 0 Oe')
        line = self.__dict__.get('rte_drive_live')
        if line is not None:
            controller = self.rte_controllers['lakeshore']
            line.set(lakeshore_live_text(controller.reading) if controller.connected and controller.reading else 'PPMS field: set by the scans' if controller.connected else 'PPMS: not connected')
        mode = self.__dict__.get('ppms_simple_mode')
        if mode is not None and 'rte_scan_units' in self.__dict__:
            self._rte_show_scan_units(mode.get())
            if mode.get() in RTE_OUTER_ROWS and 'rte_outer_label' in self.__dict__:
                self.rte_outer_label.set(RTE_OUTER_ROWS[mode.get()]['label'].replace('KEPCO', 'PPMS'))

    @staticmethod
    def _magnon_connection_panel():
        """The PPMS tab's panel when the window has the one connection panel above all tabs, else None."""
        if MAGNON_LINK is None or getattr(MAGNON_LINK.shell, 'connection_area', None) is None:
            return None
        ppms = getattr(MAGNON_LINK.shell, 'ppms_panel', None)
        return ppms if getattr(ppms, 'ppms_instruments_frame', None) is not None else None

    def _magnon_panel_cell(self, ppms, row, text, key):
        """A cell of the connection panel laid out as the PPMS tab's Keithley cells (left column, name right-aligned
        to the same width): name, address box, Connect, Disconnect, light, status.  Returns the cell and its widgets."""
        cell = ttk.Frame(ppms.ppms_instruments_frame)
        cell.grid(row=row, column=0, sticky='ew', padx=2)
        ttk.Label(cell, text=text, width=PPMS_CELL_LABEL_CHARS[0], anchor='e').grid(row=0, column=0, sticky='e', pady=2)
        entry = ttk.Entry(cell, textvariable=self.rte_resources[key], width=PPMS_CELL_ENTRY_CHARS[0])
        entry.grid(row=0, column=1, sticky='w', padx=(0, 3), pady=2)
        return cell, entry

    def _rte_build_matrix_rows(self, instruments):
        # The 3706A in the one connection panel, under the Keithley 2400; its pads in a window opened by "Set pad"
        # (user, 2026-12-07: "add 3706A connection"; then "3706 under 2400, add a button named Set pad. after click it
        # then to set pad pls").
        ppms = self._magnon_connection_panel()
        if ppms is None:
            return super()._rte_build_matrix_rows(instruments)
        self.rte_resources['matrix'] = tk.StringVar(value=K3706_DEFAULT_RESOURCE)
        self.rte_connections['matrix'] = tk.StringVar(value='Not connected')
        cell, entry = self._magnon_panel_cell(ppms, 2, '3706A matrix:', 'matrix')
        on = ttk.Button(cell, text='Connect', width=8, command=self._rte_matrix_connect)
        on.grid(row=0, column=3, padx=2, pady=2)
        off = ttk.Button(cell, text='Disconnect', width=10, command=self._rte_matrix_disconnect)
        off.grid(row=0, column=4, padx=2, pady=2)
        self._create_connection_indicator(cell, 'rte_matrix').grid(row=0, column=5, padx=(3, 1), pady=2)
        ttk.Label(cell, textvariable=ppms_short_status(self.rte_connections['matrix']), width=PPMS_CELL_STATUS_CHARS).grid(row=0, column=6, sticky='w', padx=(1, 3), pady=2)
        ttk.Button(cell, text='Set pad', width=8, command=self._magnon_show_pads).grid(row=0, column=7, padx=2, pady=2)
        self.rte_connection_widgets['matrix'] = (entry, on, off)
        window = self.magnon_pads_window = tk.Toplevel(self.root)
        window.withdraw()
        window.title('3706A pads')
        window.protocol('WM_DELETE_WINDOW', window.withdraw)
        pads = ttk.Frame(window, padding=8)
        pads.grid(row=0, column=0, sticky='nsew')
        self.rte_matrix_pad_vars, self.rte_matrix_widgets = [], []
        for index, (name, _row) in enumerate(K3706_LINES):
            variable = tk.StringVar(value='')
            ttk.Label(pads, text=name).grid(row=0, column=2 * index, padx=(8 if index else 0, 2))
            box = ttk.Entry(pads, textvariable=variable, width=4)
            box.grid(row=0, column=2 * index + 1)
            self.rte_matrix_pad_vars.append(variable)
            self.rte_matrix_widgets.append((box, 'normal'))
        apply_pads = ttk.Button(pads, text='Apply pads', width=10, command=self._rte_matrix_apply)
        apply_pads.grid(row=0, column=2 * len(K3706_LINES), padx=(10, 0))
        open_all = ttk.Button(pads, text='Open all', width=8, command=lambda: self._rte_matrix_apply(open_all=True))
        open_all.grid(row=0, column=2 * len(K3706_LINES) + 1, padx=(4, 0))
        ttk.Label(pads, textvariable=self.rte_connections['matrix']).grid(row=1, column=0, columnspan=2 * len(K3706_LINES) + 2, sticky='w', pady=(6, 0))
        self.rte_matrix_widgets += [(apply_pads, 'normal'), (open_all, 'normal')]
        self.rte_matrix_rows, self.rte_matrix_rows_shown = (cell,), True

    def _magnon_show_pads(self):
        window = self.__dict__.get('magnon_pads_window')
        if window is None:
            return
        window.deiconify()
        window.lift()

    def _rte_show_matrix_rows(self, two_columns):
        # Always shown in the one connection panel, whatever the tab.
        super()._rte_show_matrix_rows(two_columns or self._magnon_connection_panel() is not None)

    def _magnon_share_zurich(self):
        """The Zurich of the connection panel (the PPMS tab's) is these tabs' Zurich too (user's choice, 2026-12-07:
        "Share it, test well"): its connection, its device box, its reference and its time constant.  The harmonic
        and the Measure tick stay per tab.  Called once the page is built."""
        ppms = self._magnon_connection_panel()
        shared = getattr(MAGNON_LINK.state, 'zurich_controller', None) if ppms is not None else None
        if shared is None:
            return
        self.zurich_controller = shared
        for name in ('zurich_resource', 'zurich_reference', 'zurich_timeconstant'):
            if hasattr(ppms, name):
                setattr(self, name, getattr(ppms, name))
        self.magnon_zurich_shared = True

    def _magnon_zurich_held(self) -> bool:
        """The shared Zurich is the PPMS tab's while it scans, runs a macro or a command, or sets the Zurich."""
        if not self.__dict__.get('magnon_zurich_shared') or MAGNON_LINK is None:
            return False
        return bool(MAGNON_LINK.busy_reason() or getattr(MAGNON_LINK.state, 'zurich_busy', False))

    def _poll_ppms2_zurich(self):
        if self._magnon_zurich_held() and not (self.zurich_closed or self.closing):
            self.zurich_after_id = self.root.after(1000, self._poll_ppms2_zurich)
            return
        super()._poll_ppms2_zurich()

    def connect_ppms2_zurich(self, *, apply_only=False):
        # The shared Zurich is connected and set from the connection panel; these tabs' scans set their own harmonic,
        # reference and TC at their start.  A tab change here does not touch the device (independent review,
        # 2026-12-07: it could change the Zurich under a PPMS-tab scan that started in between).
        if self.__dict__.get('magnon_zurich_shared'):
            return
        super().connect_ppms2_zurich(apply_only=apply_only)

    def disconnect_ppms2_zurich(self):
        if self.__dict__.get('magnon_zurich_shared'):
            return
        super().disconnect_ppms2_zurich()

    def _zurich_needs_md_text(self, harmonic):
        # Whether the shared Zurich has MF-MD is learnt by the connection panel's connect.
        if self.__dict__.get('magnon_zurich_shared'):
            self.zurich_has_md = bool(getattr(MAGNON_LINK.state, 'zurich_has_md', True))
        return super()._zurich_needs_md_text(harmonic)

    def _magnon_build_avtech_row(self, ppms):
        """The Avtech (Switch2's pulser) in the connection panel too, shown as on the page: for Switch2 or when
        connected (independent review, 2026-12-07: hidden with the page's own rows, Switch2 could not start)."""
        if 'avtech' not in self.__dict__.get('rte_resources', {}):
            return
        group, entry = self._magnon_panel_cell(ppms, 4, 'Avtech:', 'avtech')
        on = ttk.Button(group, text='Connect', width=8, command=lambda: self._rte_connect('avtech'))
        on.grid(row=0, column=3, padx=2, pady=2)
        off = ttk.Button(group, text='Disconnect', width=10, command=lambda: self._rte_disconnect('avtech'))
        off.grid(row=0, column=4, padx=2, pady=2)
        self._create_connection_indicator(group, 'rte_avtech').grid(row=0, column=5, padx=(3, 1), pady=2)
        ttk.Label(group, textvariable=ppms_short_status(self.rte_connections['avtech']), width=PPMS_CELL_STATUS_CHARS).grid(row=0, column=6, sticky='w', padx=(1, 3), pady=2)
        self.rte_connection_widgets['avtech'] = (entry, on, off)
        group.grid_remove()
        self.rte_avtech_row, self.rte_avtech_row_shown = group, False
        self._rte_show_avtech_row()

    def build_ppms_ui(self):
        super().build_ppms_ui()
        # One connection panel above all tabs (user, 2026-12-07: "all module use the same connection panel pls"): the
        # page's own instrument rows are not shown; its 3706A row is built into that panel (_rte_build_matrix_rows).
        measurement = self.__dict__.get('rte_measurement_frame')
        if measurement is not None and self._magnon_connection_panel() is not None:
            measurement.grid_remove()
            measurement.grid = measurement.grid_configure = lambda *_a, **_k: None
            self._magnon_build_avtech_row(self._magnon_connection_panel())
        combo = self.__dict__.get('rte_magnet_choice_combo')
        if not isinstance(combo, tk.Widget):
            return
        # The PPMS is connected in the PPMS tab: no supply, gaussmeter or motor rows, no Set field, no Apply.
        rack = combo.master
        kept = tuple(self.rte_supply_widgets['lakeshore'][3:])
        for widget in rack.grid_slaves():
            info = widget.grid_info()
            if widget not in kept and int(info['row']) in (0, 1, 4) and int(info['column']) <= 5:
                widget.grid_remove()
        for widget in kept:
            widget.grid()
        ttk.Label(rack, text='PPMS (connect it in the PPMS tab)').grid(row=0, column=0, columnspan=4, sticky='w')
        # The page's layout puts its live rows back on every resize: these two stay out.
        for widget in (self.rte_set_field_button.master, self.rte_apply_button):
            widget.grid_remove()
            widget.grid = widget.grid_configure = lambda *_a, **_k: None


class MagnonTabs:
    """The Magnon tabs on the PPMS program's notebook: one page, shown under the tab of the chosen measurement."""

    def __init__(self, shell) -> None:
        self.shell, self.notebook = shell, shell.notebook
        self.first = self.notebook.index(shell.log_tab)
        self.page_tab = ttk.Frame(self.notebook)
        self.spare_tabs = []
        for name in RTE_MEASUREMENTS:
            if name == RTE_DEFAULT_MEASUREMENT:
                self.notebook.insert(shell.log_tab, self.page_tab, text=name)
            else:
                self.spare_tabs.append(ttk.Frame(self.notebook))
                self.notebook.insert(shell.log_tab, self.spare_tabs[-1], text=name)
        self.panel = MagnonPanel(shell, self.page_tab)
        self.panel._magnon_share_zurich()
        self.notebook.bind("<<NotebookTabChanged>>", self.tab_changed, add="+")
        self.guard_ppms_tab()

    def guard_ppms_tab(self) -> None:
        """The PPMS tab does not connect or disconnect a shared instrument while these tabs run a scan or a job, and its
        I off (and the macro's output-off) also stops a scan of these tabs (independent review, 2026-12-07: a Switch scan
        here would switch the 6221 on again at its next pulse)."""
        ppms = getattr(self.shell, "ppms_panel", None)
        if ppms is None:
            return
        sources_off = getattr(ppms, "ppms_sources_off", None)
        if sources_off is not None:
            def both_off(sources_off=sources_off):
                self.request_stop()
                sources_off()
            ppms.ppms_sources_off = both_off
            pending = [getattr(self.shell, "ppms_panel_tab", None), getattr(self.shell, "connection_area", None)]
            while pending:
                widget = pending.pop()
                children = getattr(widget, "winfo_children", None)
                if children is None:
                    continue
                pending.extend(children())
                try:
                    if widget.winfo_class() == "TButton" and str(widget.cget("text")) == "I off":
                        widget.configure(command=both_off)
                except Exception:
                    pass
        self.guard_ppms_zurich(ppms)
        for name in ("connect_ppms_device", "disconnect_ppms_device"):
            original = getattr(ppms, name, None)
            if original is None:
                continue
            def guarded(key, original=original):
                if key in MAGNON_SHARED_INSTRUMENTS and self.busy():
                    messagebox.showinfo("PPMS external instruments", "A scan or a job of the measurement tabs is using the instruments. "
                                        "Wait for it to end, or stop it there, then try again here.", parent=self.shell.root)
                    return
                original(key)
            setattr(ppms, name, guarded)

    def guard_ppms_zurich(self, ppms) -> None:
        """The shared Zurich: the PPMS tab does not set, disconnect or read it while these tabs run a scan or a job or
        set it themselves (the PPMS tab's Zurich buttons call these through their commands, set again here)."""
        def held() -> bool:
            return bool(self.busy() or self.panel.__dict__.get("zurich_busy"))
        for name, button in (("connect_ppms2_zurich", "zurich_connect_button"), ("disconnect_ppms2_zurich", "zurich_disconnect_button")):
            original = getattr(ppms, name, None)
            if original is None:
                continue
            def guarded(*args, original=original, **kwargs):
                if held():
                    messagebox.showinfo("Zurich MFLI", "A scan or a job of the measurement tabs is using the Zurich. "
                                        "Wait for it to end, or stop it there, then try again here.", parent=self.shell.root)
                    return
                original(*args, **kwargs)
            setattr(ppms, name, guarded)
            widget = getattr(ppms, button, None)
            if widget is not None:
                widget.configure(command=guarded)
        poll = getattr(ppms, "_poll_ppms2_zurich", None)
        if poll is not None:
            def polled(poll=poll):
                if held() and not (self.shell.closing or getattr(ppms.state, "closed", False)):
                    ppms.zurich_after_id = self.shell.root.after(1000, ppms._poll_ppms2_zurich)
                    return
                poll()
            ppms._poll_ppms2_zurich = polled

    def sync_instruments(self) -> None:
        """Both sides show what the shared 6221, 2400 and SR830s are now: run on every change of tab."""
        state, ppms = self.shell.state, getattr(self.shell, "ppms_panel", None)
        pages = [self.panel] + ([ppms] if ppms is not None else [])
        for key in MAGNON_SHARED_INSTRUMENTS:
            controller = (getattr(state, "ppms_instrument_controllers", None) or {}).get(key)
            if controller is None:
                continue
            for page in pages:
                status = (page.__dict__.get("ppms_device_connection_vars") or {}).get(key)
                if status is not None:
                    text = status.get()
                    if controller.connected and not text.startswith("Connecting") and text != "Connected":
                        status.set("Connected")
                    elif not controller.connected and text == "Connected":
                        status.set("Not connected")
                resource = (page.__dict__.get("ppms_resource_vars") or {}).get(key)
                if resource is not None and controller.connected and controller.resource_name and resource.get().strip() != controller.resource_name:
                    resource.set(controller.resource_name)
        for page in pages:
            if not hasattr(page, "_update_ppms_control_ui"):
                continue
            try:
                page._update_ppms_control_ui()
            except Exception as error:
                self.shell.append_log(f"Instruments: the connection lights were not refreshed: {error}")

    def tab_changed(self, _event=None) -> None:
        try:
            shown = self.notebook.nametowidget(self.notebook.select())
        except (tk.TclError, KeyError):
            return
        self.sync_instruments()
        if shown not in self.spare_tabs:
            return
        names = tuple(RTE_MEASUREMENTS)
        wanted = self.notebook.index(shown)
        held = self.notebook.index(self.page_tab)
        if not self.first <= wanted < self.first + len(names):
            return
        name = names[wanted - self.first]
        if self.panel.rte_set_measurement(name):
            # The page takes the chosen tab's place and the empty frame the page's old place.
            self.notebook.insert(wanted, self.page_tab)
            self.notebook.insert(held, shown)
            for index, title in enumerate(names):
                self.notebook.tab(self.first + index, text=title)
            self.shell.append_log(f"Measurement: {name} (scans: {', '.join(RTE_MEASUREMENTS[name])})")
        else:
            self.panel._rte_dialog(
                "Measurement", f"The measurement stays {names[held - self.first]} while a scan runs or the page is busy. "
                f"Stop the scan, or wait, then choose {name}.", show=messagebox.showinfo)
        self.notebook.select(self.page_tab)

    def request_stop(self) -> None:
        for name in ("ppms_field_scan_stop_event", "rte_stage_stop_event"):
            event = self.panel.__dict__.get(name)
            if event is not None:
                event.set()

    def busy(self) -> bool:
        return bool(self.panel.ppms_field_scan_running or self.panel.ppms_environment_busy)

    def safe_close(self) -> None:
        """Called on the program's closing thread, before the PPMS tab closes: a running scan is stopped and its own
        end (6221 off, field to 0 Oe Persistent when the scan had set it) is waited for, then the instruments of
        these tabs are disconnected.  The PPMS connection is the PPMS tab's to close."""
        panel = self.panel
        try:
            panel.safe_close_ppms()
        finally:
            # The page's close leaves its last jobs (the scan's own end, then the disconnects) on its workers and
            # does not wait for them: this does, for a bounded time, before the PPMS connection is closed.
            deadline = time.monotonic() + MAGNON_CLOSE_WAIT_S
            for name in ("ppms_executor", "zurich_executor"):
                executor = panel.__dict__.get(name)
                if executor is None:
                    continue
                executor.shutdown(wait=False)
                for thread in list(getattr(executor, "_threads", ())):
                    thread.join(max(0.0, deadline - time.monotonic()))
                    if thread.is_alive():
                        self.shell.thread_log(f"Measurement tabs: a job had not ended {MAGNON_CLOSE_WAIT_S:g} s after the close: CHECK the 6221 output and the PPMS field in MultiVu")
            link = MAGNON_LINK
            if link is not None and link.claimed:
                # Not through claim(): that refreshes the PPMS tab's widgets, and this is not the Tk thread.
                link.claimed = False
                link.state.environment_busy = False


def attach(shell) -> MagnonTabs:
    global MAGNON_LINK
    MAGNON_LINK = MagnonPPMSLink(shell)
    tabs = MagnonTabs(shell)
    # What the PPMS program calls on these tabs (named here so that the extraction keeps them).
    tabs.hooks = dict(request_stop=tabs.request_stop, safe_close=tabs.safe_close, busy=tabs.busy)
    return tabs


def main() -> None:
    from transport.ppms.app_shell import main as shell_main
    shell_main()
