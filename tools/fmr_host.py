"""The host window of the standalone FMR application, and what steers its
extraction from the main program (tools/extract_app.py reads this file;
it is not imported by the application).

* Methods of ``CombinedControlApp`` below replace the main program's methods
  of the same name: the window with the FMR, STFMR and Log pages only, and a
  close that shuts down those pages only.
* Top-level definitions below replace, or add to, the main program's.
"""
# What is extracted, and where to.
APP_NAME = "the FMR and STFMR pages"
# This program's own version (user, 2026-11-27: "name PPMS, RT, MOKE, FMR exe all as v1.0"), not the
# main program's.  It is in the .exe's properties and in every results file, and it names the release
# ("Transport_FMR v1.0"): raise it here, and in pyproject.toml, and push the tag fmr-v<version>, to start a new release.
APP_VERSION = "1.0"
OUTPUT = "transport/fmr/app.py"
GLUE_FILES = ("ppms_package_glue.py",)
# Everything named after the page is kept, used by kept code or not.
KEEP_PATTERNS = ("(?i)stfmr", "(?i)(^|_)fmr(_|$)", "(?i)pna")

# Pages and parts of the main program the FMR application does not have.
# A name here is left out even where kept code still names it.
DROP = (
    "RTEPanel", "PPMSPanel", "create_motor_subsystem", "run_pco_dll_self_test",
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
    "self._initialize_ppms_state()",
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
# by the tool's second pass, prune_unreachable (user, 2026-11-28: "remove the unused code in RT to make it as
# shorter as possible", then "do the same for PPMS, MOKE and FMR"): code of other pages that was kept because
# this program's code uses the same names, and helpers only tests called (KEEP and KEEP_PATTERNS above no
# longer hold those).
PRUNE_ROOTS = ("main", "run")
# Names the transport package already has: imported, not copied.
PACKAGE_IMPORTS = {}
# Lines after the imports.  _PROGRAM_FILE stands for the main program's
# __file__ everywhere in the generated module: the entry script's place (the
# repository root, or the unpacked folder of the .exe), where the assets,
# DLLs kept beside the program and the helium history are looked for.
EXTRA_IMPORTS = (
    '_PROGRAM_FILE = str(Path(__MODULE_FILE__).resolve().parents[2] / "Transport_FMR.py")',
    '# Installed with pip, the package is in site-packages: the folder the program is started in stands in.',
    'if not getattr(sys, "frozen", False) and {"site-packages", "dist-packages"} & set(Path(_PROGRAM_FILE).parts):',
    '    _PROGRAM_FILE = str(Path.cwd() / "Transport_FMR.py")',
)
# Literal text of the generated module to replace.  Its own taskbar identity,
# so it does not group under the main program's button when both are open.
# How runs are saved in this program (user, 2026-11-28: "standardize the file-saving logic across all parts of the
# code and ensure that the file and variable naming conventions are consistent", for RT, then "do the same for PPMS,
# MOKE and FMR"): a run's folder, live CSV and log are the recorder's alone; a copy saved by hand is suggested under
# the run's own name, <stem>_copy.csv, in the run folder; the program log is named after this program.  The names of
# the files a scan makes, of the CSV's columns and of the log's fields are as they were: the analysis scripts read them.
SOURCE_REPLACE = (
    # The y-axis title of the fourth STFMR plot was cut in the 1101 px window (2026-12-10); the saved PNG keeps its own.
    ('            "LS475 measured field (G)",\n', '            "LS475 field (G)",\n'),
    ("            self.save_scan_plot_snapshots(recorder, (('plot', self.__dict__.get(canvas)),), points=points, redraw=redraw)\n",
     "            self.save_scan_plot_snapshots(recorder, (('plot', self.__dict__.get(canvas)),) + ((('plot_right', self.__dict__.get('stfmr_fmr_port2_canvas')),) if kind == 'fmr' else ()), points=points, redraw=redraw)\n"),
    ("            self.save_plot_canvas_snapshot(self.stfmr_fmr_canvas, png_path)\n",
     "            self.save_plot_canvas_snapshot(self.stfmr_fmr_canvas, png_path)\n            if self.__dict__.get('stfmr_fmr_port2_canvas') is not None:\n                self.save_plot_canvas_snapshot(self.stfmr_fmr_port2_canvas, png_path.with_name(png_path.stem + '_plot_right.png'))\n"),
    # "Settle s" in the power row's empty fourth place: the FMR scan box four fields wide (user, 2026-12-10: "two column
    # for the field output, readback and scan setting. put scan setting in the left column").
    ('            ("Settle s:", self.stfmr_fmr_settle_var),\n', ''),
    # The fourth STFMR plot's waiting text was cut in the 1101 px window.
    ('            "4886 current vs LS475 field is shown once an STFMR field sweep starts",\n',
     '            "Shown once an STFMR field sweep starts",\n'),
    # The STFMR page's top row holds only the field output panel in the narrow layout since the connections and the
    # live values left the page (2026-12-10): in the wide layout it is empty, and an emptied Tk frame keeps its last
    # height, so it is taken out of the layout there (user, 2026-12-10: "delete the gap and make it compact").
    ("            middle._pair_side_by_side = True\n",
     "            middle._pair_side_by_side = True\n            top.grid_remove()\n"),
    ("            self.stfmr_lockin_wide_layout = False\n",
     "            self.stfmr_lockin_wide_layout = False\n            top.grid()\n"),
    ('        status.grid(in_=sweep_actions, row=2, column=0, sticky="w", pady=(4, 0))\n',
     '        status.grid(in_=sweep_actions, row=2, column=0, sticky="w", pady=(4, 0)) if self.__dict__.get("fmr_status_strip") is None else None\n'),
    ('            status.grid(in_=top, row=0, column=1, columnspan=1, sticky="nw", padx=(status_gap, 0), pady=0)\n',
     '            status.grid(in_=top, row=0, column=1, columnspan=1, sticky="nw", padx=(status_gap, 0), pady=0) if self.__dict__.get("fmr_status_strip") is None else None\n'),
    ('            status.grid(in_=sweep_actions, row=2, column=0, columnspan=1, sticky="w", padx=0, pady=(4, 0))\n',
     '            status.grid(in_=sweep_actions, row=2, column=0, columnspan=1, sticky="w", padx=0, pady=(4, 0)) if self.__dict__.get("fmr_status_strip") is None else None\n'),
    ('                if path.startswith(tab + "."):\n                    pages[name].append(getattr(canvas, "_lamp_state", "off"))\n                    break\n',
     '                if path.startswith(tab + "."):\n                    pages[name].append(getattr(canvas, "_lamp_state", "off"))\n                    break\n            else:\n                if FMR_UNSHOWN_ROWS not in path:\n                    pages.setdefault(FMR_CONNECTIONS_PAGE, []).append(getattr(canvas, "_lamp_state", "off"))\n'),
    ("            connections = self._pair_inset(instruments) + 2 * max((f.winfo_reqwidth() for f in row_frames)) + row_gap + status_gap + status_width()\n",
     "            connections = status_gap + status_width()\n"),
    ("        if not self.stfmr_controllers['gauss'].connected or self.stfmr_poll_inflight or self.stfmr_fmr_running or self.stfmr_frequency_running:\n",
     "        if not self.stfmr_controllers['gauss'].connected or self.stfmr_poll_inflight or self.stfmr_fmr_running or self.stfmr_frequency_running or self._fmr_page_busy('stfmr'):\n"),
    ("        if self.stfmr_lockin_running or self.stfmr_lockin_gauss_busy or (not self._stfmr_lockin_connected('gauss')):\n",
     "        if self.stfmr_lockin_running or self.stfmr_lockin_gauss_busy or (not self._stfmr_lockin_connected('gauss')) or self._fmr_page_busy('fmr'):\n"),
    # The LS648's program cap is 40 A in Transport_FMR, as the LS643's (user, 2026-12-09: "For the FMR program, the max
    # magnet current is 40A also.").  The 648's own LIMIT? current still applies below it.
    ('"648": {"label": "Lake Shore 648", "short": "LS648", "model": "MODEL648", "max_current_a": 100.0,',
     '"648": {"label": "Lake Shore 648", "short": "LS648", "model": "MODEL648", "max_current_a": 40.0,'),
    ('            initialfile=time.strftime("STFMR_FMR_%Y%m%d_%H%M%S.csv"),\n',
     '            initialfile=f"{Path(where).name}_copy.csv" if where else time.strftime("STFMR_FMR_%Y%m%d_%H%M%S.csv"),\n'),
    ('            initialfile=time.strftime(\n                "STFMR_frequency_sweep_%Y%m%d_%H%M%S.csv"\n            ),\n',
     '            initialfile=f"{Path(where).name}_copy.csv" if where else time.strftime("STFMR_frequency_sweep_%Y%m%d_%H%M%S.csv"),\n'),
    # The continuous field sweep (user, 2026-12-01, with an NI I/O Trace of the lab's LabVIEW FMR program: "make the
    # Transport_FMR measure like the labview pls. the field sweep should be very fast").  The pairs below put its
    # pieces where the main program's text has none; its own methods are in the class further down.
    # Its numbers and its reading loop (the definitions are below, in this file).
    ('STFMR_FMR_MAX_ACQUIRE_S = 3600.0\n',
     'STFMR_FMR_MAX_ACQUIRE_S = 3600.0\n'
     'STFMR_FMR_DEFAULT_SWEEP_RATE_A_S = STFMR_FMR_CONTINUOUS_WAIT_S = STFMR_FMR_CONTINUOUS_POINT_S = STFMR_FMR_CONTINUOUS_OVERHEAD_S = 0\n'
     'STFMR_FMR_CONTINUOUS_DRAIN_MS = STFMR_FMR_CONTINUOUS_JOIN_S = STFMR_FMR_CONTINUOUS_MAX_POINTS = STFMR_FMR_PLOT_MARKER_POINTS = STFMR_FMR_PLOT_REST_FACTOR = STFMR_FMR_CONTINUOUS_DRAIN_BUDGET_S = 0\n'
     'def stfmr_fmr_read_while_ramping():\n'
     '    pass\n'),
    # Start is this program's own (below): it starts the stepped scan, the main program's, or the continuous one.
    ('    def start_stfmr_fmr_scan(self) -> None:\n', '    def _start_stfmr_fmr_stepped_scan(self) -> None:\n'),
    ('        self.stfmr_fmr_acquire_var = tk.StringVar(value=f"{STFMR_FMR_DEFAULT_ACQUIRE_S:g}")\n',
     '        self.stfmr_fmr_acquire_var = tk.StringVar(value=f"{STFMR_FMR_DEFAULT_ACQUIRE_S:g}")\n'
     '        self.stfmr_fmr_sweep_rate_var = tk.StringVar(value=f"{STFMR_FMR_DEFAULT_SWEEP_RATE_A_S:g}")\n'
     '        self.stfmr_fmr_if_bandwidth_var = tk.StringVar(value="100")\n'
     '        self.stfmr_fmr_bin_var = tk.StringVar(value=f"{FMR_PLOT_DEFAULT_BIN_G:g}")\n'
     '        self.stfmr_fmr_bin_var.trace_add("write", lambda *_: self._redraw_stfmr_fmr_plot() if self.__dict__.get("stfmr_fmr_rows") else None)\n'),
    # Its box, in the row of the S-parameter ticks.
    ("            ttk.Checkbutton(scan_controls, text=name, variable=self.stfmr_fmr_sparam_vars[name]).grid(row=0, column=index, padx=3, sticky='w')\n",
     "            ttk.Checkbutton(scan_controls, text=name, variable=self.stfmr_fmr_sparam_vars[name]).grid(row=0, column=index, padx=3, sticky='w')\n"
     "        self._stfmr_fmr_port_box(scan_controls, 5)\n"
     "        ttk.Label(scan_controls, text='Sweep A/s (0 = stepped):').grid(row=0, column=7, sticky='e', padx=(14, 2))\n"
     "        ttk.Entry(scan_controls, textvariable=self.stfmr_fmr_sweep_rate_var, width=7).grid(row=0, column=8, sticky='w')\n"
     # The PNA's IF bandwidth (user, 2026-12-18: "add the IF bandwidth box to Transport_FMR", then "default 100Hz pls"); empty = the PNA's own, as before.
     # On a row of its own under the ticks, within their columns: in the ticks' row it made the box too wide for the 1101 px
     # window and for the two columns of the 2000 px one (GitHub's window tests, bd66898).
     "        ttk.Label(scan_controls, text='IF BW Hz:').grid(row=1, column=0, sticky='e', pady=(4, 0))\n"
     "        ttk.Entry(scan_controls, textvariable=self.stfmr_fmr_if_bandwidth_var, width=7).grid(row=1, column=1, columnspan=2, sticky='w', padx=3, pady=(4, 0))\n"
     "        ttk.Label(scan_controls, text=\"(empty = the PNA's own)\").grid(row=1, column=3, columnspan=4, sticky='w', pady=(4, 0))\n"
     # The plot's field step (user, 2026-12-18: "yes, fixed field step, default 1 G"), under Sweep A/s in the same two columns.
     "        ttk.Label(scan_controls, text='Plot bin G (0 = every reading):').grid(row=1, column=7, sticky='e', padx=(14, 2), pady=(4, 0))\n"
     "        ttk.Entry(scan_controls, textvariable=self.stfmr_fmr_bin_var, width=7).grid(row=1, column=8, sticky='w', pady=(4, 0))\n"),
    ('        scan_controls.columnconfigure(6, weight=1)\n', '        scan_controls.columnconfigure(8, weight=1)\n'),
    # A continuous sweep has a thousand points and more: its plot keeps the line and leaves the markers out.
    ('            for px, py in points:\n                canvas.create_oval(px - 2.5, py - 2.5, px + 2.5, py + 2.5, fill=color, outline=color)\n            legend_columns = max(1, min(4, len(series)))\n',
     '            for px, py in (points if len(points) <= STFMR_FMR_PLOT_MARKER_POINTS or not self.__dict__.get("stfmr_fmr_continuous") else ()):\n                canvas.create_oval(px - 2.5, py - 2.5, px + 2.5, py + 2.5, fill=color, outline=color)\n            legend_columns = max(1, min(4, len(series)))\n'),
    # Its rows have the Re and Im columns after the stepped scan's: the copy saved by hand has them too.
    ('        fields = self._stfmr_fmr_csv_fields()\n',
     '        fields = self._stfmr_fmr_csv_fields()\n'
     '        fields = (*fields, *(key for key in self.stfmr_fmr_rows[0] if key not in fields))\n'),
    # The number of readings it expects, in place of frequencies x currents.
    ("        self.stfmr_fmr_save_button.configure(state='normal' if self.stfmr_fmr_rows else 'disabled')\n        total = len(self.stfmr_fmr_frequencies) * len(self.stfmr_fmr_currents)\n",
     "        self.stfmr_fmr_save_button.configure(state='normal' if self.stfmr_fmr_rows else 'disabled')\n        total = self.__dict__.get('stfmr_fmr_planned_points') or len(self.stfmr_fmr_frequencies) * len(self.stfmr_fmr_currents)\n"),
    # The PNA left sweeping by itself, read without a trigger, and put on hold again.  A reading is one query since
    # 2026-12-09 ("make it suitable for fast FMR"): Re, Im (CALC1:DATA? SDATA), and the dB value worked out from them,
    # 20 log10 |S|, which is what CALC1:DATA? FDATA answers for the same point of a log-magnitude trace.
    ('    def trigger_and_read(self, selected) -> dict[str, float]:\n',
     '    def start_continuous(self, selected) -> dict[str, float]:\n'
     '        selected = self.normalize_selected(selected)\n'
     '        with self.lock:\n'
     '            missing = tuple((item for item in selected if item not in self.measurements))\n'
     '            if missing:\n'
     '                raise RuntimeError(f"PNA measurement not yet configured: {\', \'.join(missing)}")\n'
     '            for parameter in selected:\n'
     '                self._write(f"CALC1:PAR:SEL \'{self.measurements[parameter]}\'")\n'
     '                self._write("CALC1:FORM MLOG")\n'
     '            self._write("SENS1:SWE:MODE SING")\n'
     '            self._query("*OPC?")\n'
     '            info = {"if_bandwidth_hz": self._first_float(self._query("SENS1:BAND?")), "sweep_time_s": self._first_float(self._query("SENS1:SWE:TIME?"))}\n'
     '            self._write("SENS1:SWE:MODE CONT")\n'
     '            errors = self._read_errors()\n'
     '            if errors:\n'
     '                raise RuntimeError(f"the PNA refused the continuous sweep: {\'; \'.join(errors)}")\n'
     '            return info\n'
     '    def read_continuous(self, selected) -> dict[str, tuple[float, float, float]]:\n'
     '        with self.lock:\n'
     '            values = {}\n'
     '            for parameter in selected:\n'
     '                self._write(f"CALC1:PAR:SEL \'{self.measurements[parameter]}\'")\n'
     '                reply = self._query("CALC1:DATA? SDATA")\n'
     '                parts = [float(part) for part in self._NUMBER_RE.findall(reply)]\n'
     '                if len(parts) != 2 or not all(math.isfinite(part) for part in parts):\n'
     '                    raise RuntimeError(f"PNA complex data cannot be parsed: {reply!r}")\n'
     '                values[parameter] = (20.0 * math.log10(max(math.hypot(parts[0], parts[1]), 1e-300)), parts[0], parts[1])\n'
     '            return values\n'
     '    def hold(self) -> None:\n'
     '        with self.lock:\n'
     '            if self.instrument is not None:\n'
     '                self._write("SENS1:SWE:MODE HOLD")\n'
     '    def trigger_and_read(self, selected) -> dict[str, float]:\n'),
    # The magnet supply's temperature state in the supply's box, on both pages (user, 2026-12-09: "add a temperature status
    # show of LS643 & LS648 in RT & FMR program correspondingly", then "warning if it exceed 35 degree").  The 643 and
    # the 648 send no temperature over GPIB (their manuals' command lists, and Lake Shore's own driver, have no such
    # query: the number is on the front panel only), so the 35 °C warning cannot be made; what they do report is two
    # bits of ERST?, which the program reads already: "temperature high" (cold plate above 40 °C: the supply sets its
    # output to 0 A and takes no setpoint until it is below 40 °C) and "temperature fault" (above 45 °C: it turns
    # itself off within 10 s).  The line shows which side of 40 °C the supply is on and turns red, with a line in the
    # log, when either bit is set.  Nothing new is sent to the supply.
    # Where: on the FMR page right of Set field.  On the STFMR page that row has no room in the 1101 px window (it is
    # beside the safety tick there, and the line was cut at the window's edge): the line is at the right end of the
    # readouts' row, under Zero / OFF, and in the wide layout right of Set field, which has its own row there.  In the
    # readouts' row it spans the state's two columns as well and is pushed to the right, so it can never make the box
    # wider (those two columns hold two buttons), and it is made after the state's line, so it is drawn over that
    # line's empty end if the two meet.  The box's title names the supply, so the line says "Temp" only.
    ("        self.stfmr_set_field_button.grid(row=0, column=4, padx=2)\n",
     "        self.stfmr_set_field_button.grid(row=0, column=4, padx=2)\n"
     "        self.stfmr_magnet_temperature_label = ttk.Label(field_row, textvariable=self.stfmr_magnet_temperature_var, width=LAKESHORE_TEMPERATURE_LABEL_CHARS)\n"
     "        self.stfmr_magnet_temperature_label.grid(row=0, column=5, padx=(8, 0))\n"),
    ("        state_readout = readouts[3]\n",
     "        state_readout = readouts[3]\n"
     "        self.stfmr_lockin_magnet_temperature_label = ttk.Label(field_output, textvariable=self.stfmr_lockin_magnet_temperature_var, anchor='e')\n"
     "        self.stfmr_lockin_magnet_temperature_label.grid(row=2, column=6, columnspan=7, sticky='e', padx=(0, 2), pady=(4, 0))\n"),
    ("            panel['field_row'].grid(in_=field_output, row=4, column=0, columnspan=13, sticky='w', padx=0, pady=(4, 0))\n",
     "            panel['field_row'].grid(in_=field_output, row=4, column=0, columnspan=13, sticky='w', padx=0, pady=(4, 0))\n"
     "            temperature = self.__dict__.get('stfmr_lockin_magnet_temperature_label')\n"
     "            if temperature is not None:\n"
     "                temperature.grid(in_=panel['field_row'], row=0, column=5, columnspan=1, sticky='w', padx=(8, 0), pady=0)\n"
     "                self._stfmr_lockin_raise(temperature, panel['field_row'])\n"),
    ("            panel['field_row'].grid(in_=panel['tick'], row=0, column=1, columnspan=1, sticky='e', padx=(12, 0), pady=0)\n",
     "            panel['field_row'].grid(in_=panel['tick'], row=0, column=1, columnspan=1, sticky='e', padx=(12, 0), pady=0)\n"
     "            temperature = self.__dict__.get('stfmr_lockin_magnet_temperature_label')\n"
     "            if temperature is not None:\n"
     "                temperature.grid(in_=field_output, row=2, column=6, columnspan=7, sticky='e', padx=(0, 2), pady=(4, 0))\n"
     "                self._stfmr_lockin_raise(temperature, panel['state'])\n"),
    # ... its Tk variable beside the page's others (the builders make no variables: tests run them without Tk).
    ('        self.stfmr_kepco_output_var = tk.StringVar(value="OUTP: --")\n',
     '        self.stfmr_kepco_output_var = tk.StringVar(value="OUTP: --")\n        self.stfmr_magnet_temperature_var = tk.StringVar(value="")\n'),
    ('        self.stfmr_lockin_kepco_output_var = tk.StringVar(value="OUTP: OFF")\n',
     '        self.stfmr_lockin_kepco_output_var = tk.StringVar(value="OUTP: OFF")\n        self.stfmr_lockin_magnet_temperature_var = tk.StringVar(value="")\n'),
    # ... shown again wherever the supply's state is shown, and when the supply is chosen.
    ('    def _show_stfmr_lakeshore_state(self) -> None:\n        if not hasattr(self, "stfmr_kepco_mode_var"):\n            return\n',
     '    def _show_stfmr_lakeshore_state(self) -> None:\n        self._show_stfmr_magnet_temperature()\n        if not hasattr(self, "stfmr_kepco_mode_var"):\n            return\n'),
    ('    def _show_stfmr_lockin_kepco_state(self) -> None:\n        if not hasattr(self, "stfmr_lockin_kepco_mode_var"):\n            return\n',
     '    def _show_stfmr_lockin_kepco_state(self) -> None:\n        self._show_stfmr_magnet_temperature(lockin=True)\n        if not hasattr(self, "stfmr_lockin_kepco_mode_var"):\n            return\n'),
    ("    def _stfmr_show_magnet_choice(self) -> None:\n", "    def _stfmr_show_magnet_choice(self) -> None:\n        self._show_stfmr_magnet_temperature()\n"),
    ("    def _stfmr_lockin_show_magnet_choice(self) -> None:\n", "    def _stfmr_lockin_show_magnet_choice(self) -> None:\n        self._show_stfmr_magnet_temperature(lockin=True)\n"),
    # ---- The STFMR page's continuous field sweep (user, 2026-12-09: "check the FMR raw script. make it suitable for
    # fast FMR and STFMR measurement. you can search online to write the code and some settings for instruments").
    # The pairs below put its pieces where the main program's text has none; its own methods are in the class further
    # down, with what it does and why.
    # Its numbers and its reading loop (the definitions are below, in this file).
    ('STFMR_LOCKIN_MFLI_TIME_CONSTANT_S = 1.0\n',
     'STFMR_LOCKIN_MFLI_TIME_CONSTANT_S = 1.0\n'
     'STFMR_LOCKIN_CONTINUOUS_SETTLE_TAUS = STFMR_LOCKIN_CONTINUOUS_LAG_TAUS = STFMR_LOCKIN_CONTINUOUS_OVERHEAD_S = STFMR_LOCKIN_CONTINUOUS_RANGE_CHANGES = 0\n'
     'STFMR_LOCKIN_CONTINUOUS_POINT_S = GAUSS475_FAST_DC_RESOLUTION = GAUSS475_UNIT_CHECK_S = GAUSS475_FAST_TIME_CONSTANT_S = GAUSS475_MODE_SETTLE_S = 0\n'
     'def stfmr_read_every():\n'
     '    pass\n'
     'def stfmr_current_at():\n'
     '    pass\n'),
    # Its box, "Sweep A/s (0 = stepped)", starts at 0: the page measures as before until a rate is typed.  It is in
    # the row of the Start button, not in the parameter table: the table's five pairs a row are as wide as the 1101 px
    # window the program opens with allows (Other-files/test_stfmr_field_output.py).
    ('        self.stfmr_lockin_loop_var = tk.StringVar(value="1")\n',
     '        self.stfmr_lockin_loop_var = tk.StringVar(value="1")\n'
     '        self.stfmr_lockin_sweep_rate_var = tk.StringVar(value="0")\n'),
    ('        self.stfmr_lockin_save_button.pack(side="left", padx=4)\n',
     '        self.stfmr_lockin_save_button.pack(side="left", padx=4)\n'
     '        ttk.Label(button_row, text="Sweep A/s (0 = stepped):").pack(side="left", padx=(14, 2))\n'
     '        sweep_rate_entry = ttk.Entry(button_row, textvariable=self.stfmr_lockin_sweep_rate_var, width=7)\n'
     '        sweep_rate_entry.pack(side="left")\n'
     '        self.stfmr_lockin_parameter_inputs.append((sweep_rate_entry, "normal"))\n'),
    # Start: the sweep's plan is worked out with the other inputs (None = the stepped scan); it gives the numbers of
    # the start window, the question in the log, the settings of the run log and the state the scan runs on.
    ('            angles_deg = angle_plan["angles"]\n',
     '            angles_deg = angle_plan["angles"]\n'
     '            continuous = self._stfmr_lockin_continuous_plan(points, frequencies_ghz, powers_dbm, modulation_frequencies_hz, angles_deg, meter, settle_s, sr830_time_constant_code, mfli_timeconstant_s)\n'),
    ('            estimate += ramp_s\n            name = self._stfmr_lockin_supply_label()\n',
     '            estimate += ramp_s\n            name = self._stfmr_lockin_supply_label()\n'
     '            if continuous:\n'
     '                total_points, estimated_saved, estimate, ramp_s = continuous["planned"], continuous["rows"], continuous["estimate_s"] + move_s, continuous["ramp_s"]\n'),
    ('            fixed_current = self.stfmr_lockin_points_per_loop == 1\n            if not self._ask_scan_start("STFMR scan", f"Microwave: {frequencies_ghz[0]:g} → {frequencies_ghz[-1]:g} GHz, "\n',
     '            fixed_current = self.stfmr_lockin_points_per_loop == 1\n            if not self._ask_scan_start("STFMR scan", self._stfmr_lockin_continuous_question(continuous, f"Microwave: {frequencies_ghz[0]:g} → {frequencies_ghz[-1]:g} GHz, {len(frequencies_ghz)} frequencies\\n{modulation_text}\\n{power_text}\\n{angle_line}\\n", estimate, move_s if angle_plan["used"] else None, name) if continuous else f"Microwave: {frequencies_ghz[0]:g} → {frequencies_ghz[-1]:g} GHz, "\n'),
    ('            def make(parent, name):\n                return STFMRScanRecorder(parent, dict(settings, file_name=name), name=name)\n',
     '            self._stfmr_lockin_continuous_settings(settings, continuous)\n'
     '            def make(parent, name):\n                return STFMRScanRecorder(parent, dict(settings, file_name=name), name=name)\n'),
    ('            self.stfmr_lockin_selected_meter = meter\n',
     '            self.stfmr_lockin_selected_meter = meter\n'
     '            self.stfmr_lockin_continuous = self._stfmr_lockin_continuous_state(continuous)\n'),
    # Step A is not used by a sweep: the stepped scan's refusal of too few current points is for the stepped scan.
    ('        if not self._stfmr_saved_points_per_frequency(len(forward), loops):\n',
     '        if not self._stfmr_lockin_sweep_rate() and not self._stfmr_saved_points_per_frequency(len(forward), loops):\n'),
    # The start window shows the expected time and a warning: the sweep's is the lock-in's lag, when it is large.
    ('if angle_plan["used"] else f"Start now and enable the {name} and SMB100A outputs?"), f\'at least {self._format_scan_duration(estimate)}\', parent=self.root):\n',
     'if angle_plan["used"] else f"Start now and enable the {name} and SMB100A outputs?"), f\'at least {self._format_scan_duration(estimate)}\', self._stfmr_lockin_continuous_warning(continuous), parent=self.root):\n'),
    # A frequency: after the stepped scan's own set-up (zero, SMB100A, lock-in, ramp to Start A, the first reading
    # thrown away), the sweep's job in place of the point-by-point reading.
    ('            self.stfmr_lockin_after_id = self.root.after(1, self._read_next_stfmr_lockin_point)\n        future.add_done_callback(lambda _future: self.post_ui(primed))\n',
     '            self.stfmr_lockin_after_id = self.root.after(1, self._stfmr_lockin_continuous_pass if self.__dict__.get("stfmr_lockin_continuous") else self._read_next_stfmr_lockin_point)\n        future.add_done_callback(lambda _future: self.post_ui(primed))\n'),
    # The end of a scan stops the window's timer that takes the sweep's readings.
    ('        self.stfmr_lockin_ending = True\n        self.stfmr_lockin_acquisition = None\n',
     '        self.stfmr_lockin_ending = True\n        self.stfmr_lockin_acquisition = None\n'
     '        self._stfmr_lockin_continuous_timer(cancel=True)\n'),
    # What comes after a frequency (the next frequency, power, modulation frequency or angle, or the end) is one
    # method, _stfmr_lockin_next_pass below, for the stepped scan and the sweep: the main program's lines, moved.
    (r'''            if frequency_index + 1 >= len(self.stfmr_lockin_frequencies_ghz):
                if power_index + 1 < len(powers):
                    finished_dbm = self.stfmr_lockin_power_dbm
                    self.stfmr_lockin_power_index = power_index + 1
                    self.stfmr_lockin_frequency_index = 0
                    self.stfmr_lockin_index = 0
                    self.stfmr_lockin_power_dbm = powers[self.stfmr_lockin_power_index]
                    self.stfmr_lockin_status_var.set(f'{finished_dbm:g} dBm done; zeroing; RF on, to {self.stfmr_lockin_power_dbm:g} dBm at {self.stfmr_lockin_frequencies_ghz[0]:g} GHz')
                    self._configure_stfmr_lockin_frequency(initial=False, power_change=True)
                    return
                modulations = self.stfmr_lockin_modulation_frequencies_hz
                if self.stfmr_lockin_modulation_index + 1 >= len(modulations):
                    if angle_index + 1 >= len(angles):
                        self._finish_stfmr_lockin_scan()
                        return
                    finished_deg = angles[angle_index]
                    finished_hz = self.stfmr_lockin_expected_hz
                    self.stfmr_lockin_angle_index = angle_index + 1
                    self.stfmr_lockin_modulation_index = 0
                    self.stfmr_lockin_frequency_index = 0
                    self.stfmr_lockin_index = 0
                    self.stfmr_lockin_expected_hz = modulations[0]
                    self.stfmr_lockin_power_index = 0
                    self.stfmr_lockin_power_dbm = powers[0]
                    self.stfmr_lockin_status_var.set(f'{finished_deg:g}° done; zeroing; stage to {angles[self.stfmr_lockin_angle_index]:g}° at {self.stfmr_lockin_frequencies_ghz[0]:g} GHz')
                    self._configure_stfmr_lockin_frequency(initial=False, angle_change=True, modulation_change=len(modulations) > 1, power_change=len(powers) > 1, previous_modulation_hz=finished_hz)
                    return
                finished_hz = self.stfmr_lockin_expected_hz
                self.stfmr_lockin_modulation_index += 1
                self.stfmr_lockin_frequency_index = 0
                self.stfmr_lockin_index = 0
                self.stfmr_lockin_expected_hz = modulations[self.stfmr_lockin_modulation_index]
                self.stfmr_lockin_power_index = 0
                self.stfmr_lockin_power_dbm = powers[0]
                self.stfmr_lockin_status_var.set(f'Mod. {finished_hz:g} Hz done; zeroing; LFO to {self.stfmr_lockin_expected_hz:g} Hz at {self.stfmr_lockin_frequencies_ghz[0]:g} GHz')
                self._configure_stfmr_lockin_frequency(initial=False, modulation_change=True, power_change=len(powers) > 1)
                return
            self.stfmr_lockin_frequency_index += 1
            self.stfmr_lockin_index = 0
            next_frequency = self.stfmr_lockin_frequencies_ghz[self.stfmr_lockin_frequency_index]
            self.stfmr_lockin_status_var.set(
                f"{self._stfmr_lockin_pass_label(frequency_ghz)} done; zeroing; to "
                f"{next_frequency:g} GHz"
                if self._stfmr_lockin_several_powers() or self._stfmr_lockin_several_angles() else
                f"{self._stfmr_lockin_pass_label(frequency_ghz)} done; zeroing and switching to "
                f"{next_frequency:g} GHz"
            )
            self._configure_stfmr_lockin_frequency(initial=False)
            return
''',
     '            self._stfmr_lockin_next_pass()\n            return\n'),
    # The 475 for a sweep: its filter set to 4 3/4 digits (10 Hz; at 5 3/4 digits it is 1 Hz and the reading runs
    # behind a moving field), the field alone asked for at each reading, and its settings put back.
    ('    def read_field(self) -> dict[str, object]:\n        with self.lock:\n            if self.instrument is None:\n                raise RuntimeError("Lake Shore 475 is not connected")\n',
     '    def read_mode(self) -> tuple[int, ...]:\n'
     '        with self.lock:\n'
     '            if self.instrument is None:\n'
     '                raise RuntimeError("Lake Shore 475 is not connected")\n'
     '            reply = str(self.instrument.query("RDGMODE?")).strip()\n'
     '            try:\n'
     '                values = tuple(int(float(part)) for part in reply.split(","))\n'
     '            except ValueError:\n'
     '                values = ()\n'
     '            if len(values) != 5:\n'
     '                raise RuntimeError(f"Lake Shore 475 RDGMODE? answered {reply!r}, not its five settings")\n'
     '            return values\n'
     '    def _write_mode(self, mode) -> None:\n'
     '        mode = tuple(int(value) for value in mode)\n'
     '        self.instrument.write("RDGMODE " + ",".join(str(value) for value in mode))\n'
     '        now = self.read_mode()\n'
     '        if now != mode:\n'
     '            raise RuntimeError(f"Lake Shore 475 RDGMODE? read back {now} after RDGMODE {mode}")\n'
     '    def begin_fast_reading(self) -> str:\n'
     '        with self.lock:\n'
     '            mode = self.read_mode()\n'
     '            self.fast_unit = None\n'
     '            if mode[0] != 1:\n'
     '                return f"RDGMODE {\',\'.join(map(str, mode))}: not in DC mode, left as it is"\n'
     '            if mode[1] <= GAUSS475_FAST_DC_RESOLUTION:\n'
     '                return ""\n'
     '            if self.__dict__.get("fast_restore_mode") is None:\n'
     '                self.fast_restore_mode = mode\n'
     '            self._write_mode((mode[0], GAUSS475_FAST_DC_RESOLUTION, *mode[2:]))\n'
     '            return f"RDGMODE {\',\'.join(map(str, mode))}: DC resolution set to {GAUSS475_FAST_DC_RESOLUTION} (4 3/4 digits, 10 Hz) for the sweep"\n'
     '    def end_fast_reading(self) -> None:\n'
     '        with self.lock:\n'
     '            mode = self.__dict__.get("fast_restore_mode")\n'
     '            self.fast_unit = None\n'
     '            if mode is not None and self.instrument is not None:\n'
     '                self._write_mode(mode)\n'
     '            self.fast_restore_mode = None\n'
     '    def read_field_fast(self, check_unit: bool = False) -> dict[str, object]:\n'
     '        with self.lock:\n'
     '            if self.instrument is None:\n'
     '                raise RuntimeError("Lake Shore 475 is not connected")\n'
     '            known, now = self.__dict__.get("fast_unit"), time.monotonic()\n'
     '            self.fast_unit = None\n'
     '            if known is None or check_unit or now >= known[1]:\n'
     '                reply = str(self.instrument.query("UNIT?")).strip()\n'
     '                if reply not in ("1", "2", "3", "4"):\n'
     '                    raise RuntimeError(f"The Lake Shore 475 answered {reply!r} to UNIT?, not a unit (1 to 4): its answers are out of step with the questions (a reading that timed out?). Disconnect it and connect it again")\n'
     '                unit_code = int(reply)\n'
     '                if known is not None and unit_code != known[0]:\n'
     '                    self.fast_unit = None\n'
     '                    raise RuntimeError(f"The Lake Shore 475\'s unit changed during the sweep (UNIT? {known[0]} -> {unit_code}): the readings of the last {GAUSS475_UNIT_CHECK_S:g} s may be in either unit")\n'
     '                known = (unit_code, now + GAUSS475_UNIT_CHECK_S)\n'
     '            if str(self.resource_name).upper().startswith("GPIB"):\n'
     '                self.instrument.write("RDGFIELD?")\n'
     '                reply = str(self.instrument.read()).strip()\n'
     '            else:\n'
     '                reply = str(self.instrument.query("RDGFIELD?")).strip()\n'
     '            if "." not in reply:\n'
     '                raise RuntimeError(f"The Lake Shore 475 answered {reply!r} to RDGFIELD?, not a field: its answers are out of step with the questions (a reading that timed out?). Disconnect it and connect it again")\n'
     '            value = float(reply)\n'
     '            if not math.isfinite(value):\n'
     '                raise RuntimeError("Lake Shore 475 readback contains non-finite values")\n'
     '            self.fast_unit = known\n'
     '            return {"field": value, "unit_code": known[0], "unit": self.UNIT_LABELS.get(known[0], f"UNIT {known[0]}")}\n'
     '    def disconnect(self) -> None:\n'
     '        with self.lock:\n'
     '            try:\n'
     '                self.end_fast_reading()\n'
     '            except BaseException as error:\n'
     '                self.logger(f"{self.owner_scope} {self.label}: its reading mode was not set back before the disconnect: {error}")\n'
     '            super().disconnect()\n'
     '    def read_field(self) -> dict[str, object]:\n        with self.lock:\n            if self.instrument is None:\n                raise RuntimeError("Lake Shore 475 is not connected")\n'),
    # When the supply's current was read: its ramp check asks RDGI?, then RDGV?, OPST? and ERST? (0.1 s each) and only then
    # hands the reading on, so the time of the hand-over is 0.3 s after the current was.  A sweep's rows take their current
    # from these readings by their times.
    ('                raise LakeShoreRampStopped(f\'{self.short_label} ramp to {target:+g} A stopped: {said}, output at {where:+.3f} A\', where)\n            current = self._number("RDGI?")\n',
     '                raise LakeShoreRampStopped(f\'{self.short_label} ramp to {target:+g} A stopped: {said}, output at {where:+.3f} A\', where)\n            current = self._number("RDGI?")\n'
     '            self.current_read_at = time.monotonic()\n'),
    # In a sweep the SR830's range is only raised, also by the reading before each frequency (in the stepped scan that
    # reading may lower it): a range lowered at Start A, off the line, would be raised again at the line, in the ramp.
    ("                self._stfmr_retry_read('SR830', lambda: self.stfmr_lockin_controllers['830'].read_sample(self.stfmr_lockin_expected_hz))\n",
     "                self._stfmr_retry_read('SR830', lambda: self.stfmr_lockin_controllers['830'].read_sample(self.stfmr_lockin_expected_hz, **({'allow_down': False} if self.__dict__.get('stfmr_lockin_continuous') else {})))\n"),
    # A sweep has a thousand readings and more a frequency: its plots keep the lines and leave the markers out.
    ('            markers=True,\n            marker_radius=1.5,\n            show_legend=True,\n            series_labels=labels,\n            series_colors=colors,\n        )\n        self._label_field_at_zero_current(canvas, series)\n',
     '            markers=not self.__dict__.get("stfmr_lockin_continuous") or max(map(len, series.values()), default=0) <= STFMR_FMR_PLOT_MARKER_POINTS,\n            marker_radius=1.5,\n            show_legend=True,\n            series_labels=labels,\n            series_colors=colors,\n        )\n        self._label_field_at_zero_current(canvas, series)\n'),
    ('            markers=True,\n            marker_radius=1.5,\n            auto_voltage_unit=auto_voltage_unit,\n',
     '            markers=not self.__dict__.get("stfmr_lockin_continuous") or max(map(len, series.values()), default=0) <= STFMR_FMR_PLOT_MARKER_POINTS,\n            marker_radius=1.5,\n            auto_voltage_unit=auto_voltage_unit,\n'),
    # The FMR page's power sweep (user, 2026-12-10: "add P start end step in FMR module like STFMR pls"): what it
    # is and why is above STFMR_FMR_DEFAULT_POWER_STEP_DB.  Its three boxes are a row of their own between the
    # frequency row and the current row, as on the STFMR page; "PNA power dBm" was the first of them.
    ("        self.stfmr_fmr_power_var = tk.StringVar(value=f'{STFMR_PNA_DEFAULT_POWER_DBM:g}')\n",
     "        self.stfmr_fmr_power_var = tk.StringVar(value=f'{STFMR_FMR_DEFAULT_POWER_START_DBM:g}')\n"
     "        self.stfmr_fmr_power_stop_var = tk.StringVar(value=f'{STFMR_FMR_DEFAULT_POWER_STOP_DBM:g}')\n"
     "        self.stfmr_fmr_power_step_var = tk.StringVar(value=f'{STFMR_FMR_DEFAULT_POWER_STEP_DB:g}')\n"),
    # The page's start values (user, 2026-12-10: "default 2GHz to 12GHz, step 1GHz; -10 to 0 dBm, step 2 dBm"): the
    # FMR scan's frequencies 3 to 10 GHz in 1 GHz (user, 2026-12-10 night: "default 3 to 10 GHz in the FMR"; were 2 to 12, before that 5 to 5), and the powers above.
    ('        self.stfmr_fmr_frequency_var = tk.StringVar(value="5")\n        self.stfmr_fmr_frequency_stop_var = tk.StringVar(value="5")\n',
     '        self.stfmr_fmr_frequency_var = tk.StringVar(value="2")\n        self.stfmr_fmr_frequency_stop_var = tk.StringVar(value="12")\n'),
    ('            ("PNA power dBm:", self.stfmr_fmr_power_var),\n', ''),
    ('        for row, fields in enumerate((frequency_fields, current_fields)):\n',
     '        power_fields = (("P start dBm:", self.stfmr_fmr_power_var), ("P stop dBm:", self.stfmr_fmr_power_stop_var), ("P step dB:", self.stfmr_fmr_power_step_var), ("Settle s:", self.stfmr_fmr_settle_var))\n'
     '        for row, fields in enumerate((frequency_fields, power_fields, current_fields)):\n'),
    # The stepped scan: every power is a whole f x A sweep.  The scan's list of frequencies holds one entry for each
    # (power, frequency), and stfmr_fmr_powers the power of each; the rest of the scan goes through that list as before.
    ('            selected, frequencies, power_dbm, currents, limit, settle, acquire = self._stfmr_fmr_inputs()\n'
     '        except BaseException as error:\n'
     '            messagebox.showerror("STFMR FMR", str(error), parent=self.root)\n'
     '            return\n'
     '        total_points = len(frequencies) * len(currents)\n',
     '            selected, frequencies, power_dbm, currents, limit, settle, acquire = self._stfmr_fmr_inputs()\n'
     '            powers = self._stfmr_fmr_powers(power_dbm)\n'
     '        except BaseException as error:\n'
     '            messagebox.showerror("STFMR FMR", str(error), parent=self.root)\n'
     '            return\n'
     '        total_points = len(powers) * len(frequencies) * len(currents)\n'),
    ('        ramp_s = len(frequencies) * lakeshore_scan_ramp_seconds([0.0, *currents, 0.0], supply.rate_a_s) if supply.lakeshore else 0.0\n',
     '        ramp_s = len(powers) * len(frequencies) * lakeshore_scan_ramp_seconds([0.0, *currents, 0.0], supply.rate_a_s) if supply.lakeshore else 0.0\n'),
    ('                f"PNA stimulus power: {power_dbm:g} dBm\\n"\n'
     '                f"Current: {currents[0]:g} → {currents[-1]:g} A, {len(currents)} points\\n"\n',
     '                f"{fmr_power_text(powers)}\\n"\n'
     '                f"Current: {currents[0]:g} → {currents[-1]:g} A, {len(currents)} points\\n"\n'),
    ('            "fmr", selected, frequencies, power_dbm, limit,\n            currents_a=list(currents),',
     '            "fmr", selected, frequencies, power_dbm, limit, **self._stfmr_fmr_power_settings(powers),\n            currents_a=list(currents),'),
    ('        self.stfmr_fmr_frequencies = frequencies\n        self.stfmr_fmr_currents = currents\n',
     '        self.stfmr_fmr_frequencies, self.stfmr_fmr_powers = fmr_power_passes(powers, frequencies)\n        self.stfmr_fmr_currents = currents\n'),
    ("        frequency_hz = self.stfmr_fmr_frequencies[self.stfmr_fmr_frequency_index]\n        self.stfmr_fmr_future = self.stfmr_executor.submit(self.stfmr_controllers['vna'].configure_cw,",
     "        frequency_hz = self.stfmr_fmr_frequencies[self.stfmr_fmr_frequency_index]\n        self.stfmr_fmr_power_dbm = self._stfmr_fmr_pass_power()\n        self.stfmr_fmr_future = self.stfmr_executor.submit(self.stfmr_controllers['vna'].configure_cw,"),
    ("        self.stfmr_closed = True\n        self.stfmr_fmr_stop_event.set()\n",
     "        self.stfmr_closed = True\n        self.stfmr_fmr_stop_event.set()\n        cal_stop = self.__dict__.get(\"fmr_cal_stop_event\")\n        if cal_stop is not None:\n            cal_stop.set()\n"),
    ('                    "fmr", "pna_configured", frequency_hz=frequency_hz,\n',
     '                    "fmr", "pna_configured", frequency_hz=frequency_hz, power_dbm=self.stfmr_fmr_power_dbm, pna_cal_set=self.stfmr_controllers["vna"].__dict__.get("cal_set", ""),\n'),
    # The fixed-field frequency sweep has the power sweep too (user, 2026-12-10: "the P start end step should also be
    # added into fixed-field sweep"): the field is set once, then the frequencies are measured at each power in turn.
    # Its list of points holds one entry for each (power, frequency), and stfmr_frequency_powers the power of each.
    ('            selected, frequencies, power_dbm, target_field, tolerance, voltage_limit, settle = self._stfmr_frequency_inputs()\n        except BaseException as error:\n',
     '            selected, frequencies, power_dbm, target_field, tolerance, voltage_limit, settle = self._stfmr_frequency_inputs()\n            powers = self._stfmr_fmr_powers(power_dbm)\n        except BaseException as error:\n'),
    ('        estimated = (2 + iterations) * settle + len(frequencies) * 0.25\n',
     '        estimated = (2 + iterations) * settle + len(powers) * len(frequencies) * 0.25\n'),
    ('                f"{frequencies[-1] / 1e9:g} GHz, {len(frequencies)} points\\n"\n                f"PNA stimulus power: {power_dbm:g} dBm\\n"\n',
     '                f"{frequencies[-1] / 1e9:g} GHz, {len(frequencies)} points\\n"\n                f"{fmr_power_text(powers, sweep=\'frequency sweep\')}\\n"\n'),
    ('            "frequency", selected, frequencies, power_dbm, voltage_limit,\n',
     '            "frequency", selected, frequencies, power_dbm, voltage_limit, **self._stfmr_fmr_power_settings(powers),\n'),
    ('        self.stfmr_frequency_points = frequencies\n',
     '        self.stfmr_frequency_points, self.stfmr_frequency_powers = fmr_power_passes(powers, frequencies)\n'),
    ('            self._stfmr_fmr_scan_log("frequency", "scan_started", total_points=len(frequencies))\n',
     '            self._stfmr_fmr_scan_log("frequency", "scan_started", total_points=len(self.stfmr_frequency_points))\n'),
    ('        selected = self.stfmr_frequency_selected\n        power_dbm = self.stfmr_fmr_power_dbm\n',
     '        selected = self.stfmr_frequency_selected\n        power_dbm = self.stfmr_fmr_power_dbm = self._stfmr_frequency_point_power()\n'),
    ('        palette = ("#0072b2", "#d55e00", "#009e73", "#cc79a7")\n        for index, name in enumerate(selected):\n',
     '        palette = ("#0072b2", "#d55e00", "#009e73", "#cc79a7", "#e69f00", "#56b4e9", "#7b3294", "#1b9e77", "#d73027", "#4575b4", "#66a61e", "#e7298a")\n'
     "        powers = list(dict.fromkeys(row.get('pna_power_dbm') for row in rows)) or [None]\n"
     '        for index, (power_dbm, name) in enumerate([(power_dbm, name) for power_dbm in powers for name in selected]):\n'),
    ("            points = [(x_pixel(float(row['pna_frequency_hz']) / 1000000000.0), y_pixel(float(row[name]))) for row in rows if math.isfinite(float(row[name]))]\n",
     "            points = [(x_pixel(float(row['pna_frequency_hz']) / 1000000000.0), y_pixel(float(row[name]))) for row in rows if row.get('pna_power_dbm') == power_dbm and math.isfinite(float(row[name]))]\n"),
    ("            legend_x = left + index * max(76, (right - left) / max(1, len(selected)))\n            legend_y = 13\n            canvas.create_line(legend_x, legend_y, legend_x + 15, legend_y, fill=color, width=2)\n            canvas.create_text(legend_x + 19, legend_y, text=name, anchor='w', font=('TkDefaultFont', 8))\n",
     "            legend_x = left + index * max(76, (right - left) / max(1, len(powers) * len(selected)))\n            legend_y = 13\n            canvas.create_line(legend_x, legend_y, legend_x + 15, legend_y, fill=color, width=2)\n            canvas.create_text(legend_x + 19, legend_y, text=name + (f' {power_dbm:g} dBm' if len(powers) > 1 and power_dbm is not None else ''), anchor='w', font=('TkDefaultFont', 8))\n"),
    # The FMR scan's currents open at -20 to 20 A in 0.1 A (user, 2026-12-10 night: "default -20A to 20A"; before -15A to 15A; were
    # -1 to 1 in 0.05).  The page opens on the LS648; with the 4886 chosen the scan refuses more than its 10 A, as before.
    ('        self.stfmr_fmr_start_current_var = tk.StringVar(value="-1")\n        self.stfmr_fmr_stop_current_var = tk.StringVar(value="1")\n        self.stfmr_fmr_step_current_var = tk.StringVar(value="0.05")\n',
     '        self.stfmr_fmr_start_current_var = tk.StringVar(value="-20")\n        self.stfmr_fmr_stop_current_var = tk.StringVar(value="20")\n        self.stfmr_fmr_step_current_var = tk.StringVar(value="0.1")\n'),
    # ---- One connections panel above the tabs (user, 2026-12-10: "make the connections panel common like RT &
    # PPMS-magnon pls"; by dialog: each instrument once, and the two LS475 rows were the same gaussmeter) ----
    # The magnet supply (KEPCO 4886 / LS643 / LS648) and the LS475 are connected once and used by FMR, FMR frequency
    # and STFMR: the STFMR page's controllers and address boxes for them are the FMR page's.  Its own rows for them
    # are still built, in a frame that is never shown, so its code finds the widgets it sets.  The pair starts on the
    # LS648, as the FMR page did (the STFMR page started on the LS643).  While one page uses the magnet (a scan, a
    # ramp, a field held, the stage turning) the other's magnet buttons, scan starts and idle readings wait, and either
    # page's Zero / OFF acts on the page that is using it.
    ('            "kepco": STFMRKepco4886Controller(self.thread_log),\n            "gauss": STFMRGauss475Controller(self.thread_log),\n            "smb": STFMRSMB100AController(self.thread_log),\n            "830": STFMRSR830Controller(self.thread_log),\n            "lakeshore": LakeShoreMagnetSupplyController(self.thread_log, "643", owner_scope="STFMR"),\n',
     '            **{key: self.stfmr_controllers[key] for key in FMR_SHARED_INSTRUMENTS},\n            "smb": STFMRSMB100AController(self.thread_log),\n            "830": STFMRSR830Controller(self.thread_log),\n'),
    ('        self.stfmr_lockin_magnet_choice = "LS643"\n        self.stfmr_lockin_magnet_choice_var = tk.StringVar(value=STFMR_LOCKIN_MAGNET_CHOICES[1])\n',
     '        self.stfmr_lockin_magnet_choice = self.stfmr_magnet_choice\n        self.stfmr_lockin_magnet_choice_var = tk.StringVar(value=self.stfmr_magnet_choice_var.get())\n'),
    ("        self.stfmr_lockin_lakeshore_resources = {model: info['resource'] for model, info in LAKESHORE_MAGNET_MODELS.items()}\n",
     "        self.stfmr_lockin_lakeshore_resources = {model: info['resource'] for model, info in LAKESHORE_MAGNET_MODELS.items()}\n        self.stfmr_lockin_resource_vars.update({key: self.stfmr_resource_vars[key] for key in FMR_SHARED_INSTRUMENTS})\n"),
    ('        instruments = ttk.LabelFrame(top, text=\'FMR instrument connections\', padding=self._ui_px(6, 4))\n        instruments.grid(row=0, column=0, sticky="nsew", padx=(0, 4))\n',
     '        instruments = self.__dict__.get("fmr_connection_rows") or ttk.Frame(top)\n'),
    ("                choice = ttk.Combobox(device, textvariable=self.stfmr_magnet_choice_var, values=STFMR_FMR_MAGNET_CHOICES, state='readonly', width=10)\n",
     "                choice = ttk.Combobox(device, textvariable=self.stfmr_magnet_choice_var, values=STFMR_LOCKIN_MAGNET_CHOICES, state='readonly', width=9)\n"),
    ('        self._arrange_pair_by_width(top, instruments, output)\n        instruments.lower(output)\n',
     ''),
    ('        instruments = ttk.LabelFrame(top, text="STFMR instrument connections", padding=6)\n        instruments.grid(row=0, column=0, sticky="nsew", padx=(0, 4))\n',
     '        instruments = self.__dict__.get("fmr_connection_rows") or ttk.Frame(top)\n'),
    ('            frame = ttk.Frame(instruments)\n            frame.grid(row=row, column=0, sticky="ew", pady=1)\n            frame.columnconfigure(1, weight=1)\n            frame.columnconfigure(6, weight=1000)\n            if key == "kepco":\n                choice = ttk.Combobox(frame, textvariable=self.stfmr_lockin_magnet_choice_var',
     '            frame = ttk.Frame((self.__dict__.get("fmr_connection_unshown") or instruments) if key in FMR_SHARED_INSTRUMENTS else instruments)\n            frame.grid(row=row, column=0, sticky="ew", pady=1)\n            frame.columnconfigure(1, weight=1)\n            frame.columnconfigure(6, weight=1000)\n            if key == "kepco":\n                choice = ttk.Combobox(frame, textvariable=self.stfmr_lockin_magnet_choice_var'),
    ('        arrange_top = self._arrange_pair_by_width(top, instruments, field_output, enabled=lambda: not wide_layout())\n',
     '        arrange_top = None\n'),
    ('            instruments.grid_configure(row=0, column=0, columnspan=1, padx=0, pady=0)\n            for index, frame in enumerate(row_frames):\n                frame.grid_configure(row=index % 3, column=index // 3, padx=(0, row_gap) if index < 3 else 0)\n',
     ''),
    ('            for index, frame in enumerate(row_frames):\n                frame.grid_configure(row=index, column=0, padx=0)\n',
     ''),
    ('    def zero_stfmr_kepco_output(self) -> None:\n        field_stop = self.__dict__.get("stfmr_field_stop_event")\n',
     '    def zero_stfmr_kepco_output(self) -> None:\n        if self._fmr_page_busy("stfmr") and not self._fmr_page_busy("fmr"):\n            self.zero_stfmr_lockin_kepco_output()\n            return\n        field_stop = self.__dict__.get("stfmr_field_stop_event")\n'),
    ('    def zero_stfmr_lockin_kepco_output(self, *, deferred: bool = False) -> None:\n        if self.closing:\n            return\n',
     '    def zero_stfmr_lockin_kepco_output(self, *, deferred: bool = False) -> None:\n        if self.closing:\n            return\n        if self._fmr_page_busy("fmr"):\n            self.zero_stfmr_kepco_output()\n            return\n'),
    ("        self.stfmr_lockin_start_button.configure(state='normal' if ready and (not self.stfmr_lockin_running) and (not self._stfmr_lockin_stage_job_pending()) else 'disabled')\n",
     "        self.stfmr_lockin_start_button.configure(state='normal' if ready and (not self.stfmr_lockin_running) and (not self._stfmr_lockin_stage_job_pending()) and (not self._fmr_page_busy('fmr')) else 'disabled')\n"),
    ("            self.stfmr_lockin_zero_output_button.configure(state='normal' if kepco_connected else 'disabled')\n            self._show_stfmr_lockin_kepco_state()\n    def _update_stfmr_lockin_apply_button",
     "            self.stfmr_lockin_zero_output_button.configure(state='normal' if kepco_connected else 'disabled')\n            self._show_stfmr_lockin_kepco_state()\n        self._fmr_follow_other_page('stfmr')\n    def _update_stfmr_lockin_apply_button"),
    ("        self.stfmr_fmr_stop_button.configure(state='normal' if stop_busy else 'disabled')\n",
     "        self.stfmr_fmr_stop_button.configure(state='normal' if stop_busy else 'disabled')\n        self._fmr_follow_other_page('fmr')\n"),
    ('        if self.stfmr_lockin_running:\n            self.stfmr_lockin_live_after_id = self.root.after(500, self._stfmr_lockin_live_timer)\n            return\n        previous = self.stfmr_lockin_live_future\n',
     "        if self.stfmr_lockin_running or self._fmr_page_busy('fmr'):\n            self.stfmr_lockin_live_after_id = self.root.after(500, self._stfmr_lockin_live_timer)\n            return\n        previous = self.stfmr_lockin_live_future\n"),
    ('            frame.configure(text="Lake Shore 648 field output" if lakeshore else "KEPCO 4886 BOP 20-10 field output")\n',
     '            frame.configure(text=f"{self.stfmr_controllers[\'lakeshore\'].label} field output" if lakeshore else "KEPCO 4886 BOP 20-10 field output")\n'),
    ('    def connect_stfmr_device(self, key: str) -> None:\n        resource = self.stfmr_resource_vars[key].get().strip()\n',
     '    def connect_stfmr_device(self, key: str) -> None:\n        if key in FMR_SHARED_INSTRUMENTS and self._fmr_page_busy("stfmr"):\n            return\n        resource = self.stfmr_resource_vars[key].get().strip()\n'),
    ('    def disconnect_stfmr_device(self, key: str) -> None:\n        if key == "lakeshore" and (self._stfmr_scans_busy() or self._stfmr_magnet_jobs_pending()):\n            return\n',
     '    def disconnect_stfmr_device(self, key: str) -> None:\n        if key in FMR_SHARED_INSTRUMENTS and self._fmr_page_busy("stfmr"):\n            return\n        if key == "vna" and self.__dict__.get("fmr_cal_running") and not self.closing:\n            messagebox.showerror(FMR_CAL_TAB_TEXT, "The PNA is being calibrated: press Stop on the PNA cal tab first", parent=self.root)\n            return\n        if key == "lakeshore" and (self._stfmr_scans_busy() or self._stfmr_magnet_jobs_pending()):\n            return\n'),
    # The fixed-field frequency sweep has a tab of its own, "FMR frequency" (user, 2026-12-10: "move fixed-field frequency
    # sweep to another individual module"): its box and its plot are built there, and the FMR tab's scan box and plot take
    # the whole width.  What the sweep reads from the FMR tab is shown in its own box too, as the same variables: the
    # safety tick, the S-parameters, P start / P stop / P step and Comp. V; and a Stop / zero button, the FMR tab's.
    ('        frequency = ttk.LabelFrame(scans, text="Fixed-field frequency sweep", padding=8)\n        frequency.grid(row=0, column=1, sticky="nsew")\n        frequency.columnconfigure(0, weight=1)\n        frequency.rowconfigure(2, weight=1)\n        fixed_grid = ttk.Frame(frequency)\n        fixed_grid.grid(row=0, column=0, sticky="w")\n',
     '        frequency_page = ttk.Frame(self.stfmr_frequency_tab, padding=self._ui_px(8, 5))\n        frequency_page.grid(row=0, column=0, sticky="nsew")\n        frequency_page.columnconfigure(0, weight=1)\n        frequency_page.rowconfigure(1, weight=1)\n        frequency = ttk.LabelFrame(frequency_page, text="Fixed-field frequency sweep", padding=8)\n        frequency.grid(row=0, column=0, sticky="ew", pady=(0, 4))\n        frequency.columnconfigure(0, weight=1)\n        ttk.Checkbutton(frequency, text="Electromagnet polarity, cooling, wiring, front-panel limits and personnel safety confirmed, and no other program controls this KEPCO", variable=self.stfmr_safety_var).grid(row=0, column=0, sticky="w", pady=(0, 6))\n        fixed_grid = ttk.Frame(frequency)\n        fixed_grid.grid(row=1, column=0, sticky="w")\n'),
    ("        fixed_secondary_fields = (('Field tol. G:', self.stfmr_frequency_tolerance_var), ('Feedback wait s:', self.stfmr_frequency_settle_var))\n        for row, fields in enumerate((fixed_primary_fields, fixed_secondary_fields)):\n",
     "        fixed_secondary_fields = (('Field tol. G:', self.stfmr_frequency_tolerance_var), ('Feedback wait s:', self.stfmr_frequency_settle_var), ('Comp. V:', self.stfmr_fmr_voltage_limit_var))\n        fixed_power_fields = (('P start dBm:', self.stfmr_fmr_power_var), ('P stop dBm:', self.stfmr_fmr_power_stop_var), ('P step dB:', self.stfmr_fmr_power_step_var))\n        for row, fields in enumerate((fixed_primary_fields, fixed_power_fields, fixed_secondary_fields)):\n"),
    ('        frequency_buttons = ttk.Frame(frequency)\n        frequency_buttons.grid(row=1, column=0, sticky="w", pady=(4, 0))\n',
     '        fixed_ticks = ttk.Frame(frequency)\n        fixed_ticks.grid(row=2, column=0, sticky="w", pady=(2, 0))\n        ttk.Label(fixed_ticks, text="S-parameters:").grid(row=0, column=0, sticky="e")\n        for index, name in enumerate(STFMR_S_PARAMETERS, start=1):\n            ttk.Checkbutton(fixed_ticks, text=name, variable=self.stfmr_fmr_sparam_vars[name]).grid(row=0, column=index, padx=3, sticky=\'w\')\n        self._stfmr_fmr_port_box(fixed_ticks, 5)\n        frequency_buttons = ttk.Frame(frequency)\n        frequency_buttons.grid(row=3, column=0, sticky="w", pady=(4, 0))\n'),
    ('        self.stfmr_frequency_save_button.grid(row=0, column=1, padx=(0, 6))\n        frequency_progress_row = ttk.Frame(frequency)\n        frequency_progress_row.grid(row=2, column=0, sticky="sew", pady=(5, 2))\n',
     '        self.stfmr_frequency_save_button.grid(row=0, column=2, padx=(0, 6))\n        ttk.Button(frequency_buttons, text=\'Stop / zero\', command=self.stop_stfmr_fmr_scan).grid(row=0, column=1, padx=(0, 6))\n        frequency_progress_row = ttk.Frame(frequency)\n        frequency_progress_row.grid(row=4, column=0, sticky="sew", pady=(5, 2))\n'),
    ('        self._arrange_pair_by_width(scans, scan, frequency, gap=6)\n',
     ''),
    ('        scans.columnconfigure(0, weight=1)\n        scans.columnconfigure(1, weight=1)\n        scan = ttk.LabelFrame(scans,',
     '        scans.columnconfigure(0, weight=1)\n        scan = ttk.LabelFrame(scans,'),
    ('        plots.columnconfigure(0, weight=3, uniform="stfmr_plot")\n        plots.columnconfigure(1, weight=2, uniform="stfmr_plot")\n',
     '        plots.columnconfigure(0, weight=1)\n'),
    ('        plot.grid(row=0, column=0, sticky="nsew", padx=(0, 3))\n        plot.rowconfigure(0, weight=1)\n        plot.columnconfigure(0, weight=1)\n        self.stfmr_fmr_canvas',
     '        plot.grid(row=0, column=0, sticky="nsew")\n        plot.rowconfigure(0, weight=1)\n        plot.columnconfigure(0, weight=1)\n        self.stfmr_fmr_canvas'),
    ('        frequency_plot = ttk.LabelFrame(plots, text=\'S-parameter magnitude (dB) vs Frequency (GHz)\', padding=5)\n        frequency_plot.grid(row=0, column=1, sticky="nsew", padx=(3, 0))\n',
     '        frequency_plot = ttk.LabelFrame(frequency_page, text=\'S-parameter magnitude (dB) vs Frequency (GHz)\', padding=5)\n        frequency_plot.grid(row=1, column=0, sticky="nsew")\n'),
    # The FMR pages open on Output port "Port 1", S11 and S21 ticked (user, 2026-12-18: "change it pls", after the PNA cal
    # results showed the S12 path about 50 dB weaker in raw signal than S21; 2026-12-10 night it was "default use port 2",
    # earlier that day all four, "default click them all", that morning "default use S12", before that S21 alone).
    ("        self.stfmr_fmr_sparam_vars = {name: tk.BooleanVar(value=name == 'S21') for name in STFMR_S_PARAMETERS}\n",
     "        self.stfmr_fmr_sparam_vars = {name: tk.BooleanVar(value=name in STFMR_FMR_PORT_PARAMETERS['Port 1']) for name in STFMR_S_PARAMETERS}\n"
     "        self.stfmr_fmr_port_var = tk.StringVar(value='Port 1')\n"),
    # The plot: one curve for each (power, frequency, S-parameter); the power is in the legend when there is more than one.
    ("        frequencies = sorted({float(row['pna_frequency_hz']) for row in rows})\n        series_count = max(1, len(frequencies) * max(1, len(selected)))\n",
     "        frequencies = sorted({float(row['pna_frequency_hz']) for row in rows})\n"
     "        powers = list(dict.fromkeys(row.get('pna_power_dbm') for row in rows)) or [None]\n"
     "        series_count = max(1, len(powers) * len(frequencies) * max(1, len(selected)))\n"),
    ("        series = [(frequency_hz, name) for frequency_hz in frequencies for name in selected]\n        for legend_index, (frequency_hz, name) in enumerate(series):\n",
     "        series = [(power_dbm, frequency_hz, name) for power_dbm in powers for frequency_hz in frequencies for name in selected]\n        for legend_index, (power_dbm, frequency_hz, name) in enumerate(series):\n"),
    ("                and math.isfinite(float(row[name]))\n            ]\n            flat = [coordinate for point in points for coordinate in point]\n",
     "                and math.isfinite(float(row[name]))\n                and row.get('pna_power_dbm') == power_dbm\n            ]\n            flat = [coordinate for point in points for coordinate in point]\n"),
    ("            canvas.create_text(legend_x + 19, legend_y, text=f'{name} {frequency_hz / 1000000000.0:g} GHz', anchor='w', font=('TkDefaultFont', 8))\n",
     "            canvas.create_text(legend_x + 19, legend_y, text=f'{name} {frequency_hz / 1000000000.0:g} GHz' + (f' {power_dbm:g} dBm' if len(powers) > 1 and power_dbm is not None else ''), anchor='w', font=('TkDefaultFont', 8))\n"),
    # PNA calibration (user, 2026-12-11: "can you make a program to auto perform it?" with the N4694A ECal; one calibration
    # for each frequency, chosen by the user, because a change of sweep type turns a swept calibration off and the scans
    # measure in CW).  Each CW set-up switches on the cal set the "PNA cal" tab saved for its frequency, if there is one.
    # The IF bandwidth typed (None = the PNA's own) in every run's settings.
    ('            "voltage_limit_v": voltage_limit,\n            **details,\n',
     '            "voltage_limit_v": voltage_limit,\n            "pna_if_bandwidth_hz": self.__dict__.get("fmr_if_bandwidth_hz"),\n            **details,\n'),
    ("                raise RuntimeError(f\"the PNA refused part of the FMR set-up: {'; '.join(errors)}\")\n            self._write(\"OUTP ON\")\n",
     "                raise RuntimeError(f\"the PNA refused part of the FMR set-up: {'; '.join(errors)}\")\n            fmr_set_if_bandwidth(self)\n            fmr_set_if_bandwidth(self, fmr_apply_cal_set(self, frequency, power, source_ports))\n            self._write(\"OUTP ON\")\n"),
    ("        missing = [key for key in required if not self.stfmr_controllers[key].connected]\n",
     "        self._fmr_cal_not_running()\n        self._fmr_if_bandwidth_input()\n        missing = [key for key in required if not self.stfmr_controllers[key].connected]\n"),
    ("        if any(not self.stfmr_controllers[key].connected for key in required):\n            raise RuntimeError(f'Connect the {self._stfmr_supply_label()}, 475 and PNA before starting the frequency sweep')\n",
     "        self._fmr_cal_not_running()\n        self._fmr_if_bandwidth_input()\n        if any(not self.stfmr_controllers[key].connected for key in required):\n            raise RuntimeError(f'Connect the {self._stfmr_supply_label()}, 475 and PNA before starting the frequency sweep')\n"),
)
REPLACE = {
    "'NH.ProfChen.MagnetoElectroOpticalMicrowaveTransport'": "'NH.ProfChen.TransportFMR'",
    '"Transport_log_%Y%m%d_%H%M%S.txt"': '"Transport_FMR_log_%Y%m%d_%H%M%S.txt"',
}

# ---- The continuous field sweep (user, 2026-12-01: "make the Transport_FMR measure like the labview pls. the field
# sweep should be very fast") ----------------------------------------------------------------------------------------
# What the lab's LabVIEW FMR program does, read from an NI I/O Trace of it (Capture.nitrace, 2026-12-01) and from the
# header of its data files: the Lake Shore supply ramps by itself at 0.2 A/s from the start current to the end
# current; the PNA sweeps its one point freely, untriggered; and about every 85 ms the program reads the trace in dB
# (CALC1:DATA? FDATA), the same point as Re, Im (CALC1:DATA? SDATA) and the gaussmeter (RDGFIELD?), then waits 50 ms.
# At 0.2 A/s that is a point about every 2 G, where the stepped scan (set a current, wait for the field to settle,
# trigger one sweep, average for Acquire s) takes seconds for each point.
#
# Here the same is done with the LS648 chosen and a rate above 0 in the scan box's "Sweep A/s" (0 keeps the stepped
# scan; with the KEPCO 4886 chosen the scan is always the stepped one: that supply has no ramp of its own).  Nothing
# new is sent to the magnet supply: both ramps of a sweep (to Start A at the supply box's Rate A/s, then to Stop A at
# Sweep A/s) are the controller's ramp_to, on the page's one worker as before, with its stop, compliance, error and
# time-out checks.  The readings are taken on a second thread that talks to the PNA and the gaussmeter only.
STFMR_FMR_DEFAULT_SWEEP_RATE_A_S = 0.05     # user, 2026-12-18: "default Sweep A/s 0.05 pls." (0.2 before, the LabVIEW files' "Ramp Rate_A/s")
# The LabVIEW loop waits 50 ms after each pass and a pass is 85 ms there.  Since 2026-12-09 ("make it suitable for fast
# FMR") a pass here is one PNA query (Re, Im; the dB value worked out from them) and one 475 query with no wait before
# its answer, about 15 ms on the trace's timing (PNA 6 ms, 475 6 ms), and the wait is 20 ms: about 25 readings a
# second, a point about every 1 G at 0.2 A/s, which is the step of the 475's answers on its kG range in the trace.
# Until then a pass took about 135 ms here (the VISA layer's 50 ms before each of the 475's two answers), then the
# 50 ms wait: 5 readings a second, not the trace's 12.
STFMR_FMR_CONTINUOUS_WAIT_S = 0.02          # waited after each pass
STFMR_FMR_CONTINUOUS_POINT_S = 0.04         # one pass and its wait: what the expected number of readings is counted with
STFMR_FMR_CONTINUOUS_OVERHEAD_S = 3.0       # counted for each frequency: the PNA set-up and the ends of the two ramps
STFMR_FMR_CONTINUOUS_DRAIN_MS = 300         # how often the window takes the new readings: CSV rows, plot, status
STFMR_FMR_CONTINUOUS_DRAIN_BUDGET_S = 0.1   # ... and for how long at most, so that Stop is answered when the disk is slow
STFMR_FMR_CONTINUOUS_JOIN_S = 30.0          # waited for the reading thread after a ramp (the PNA's time-out is 20 s)
STFMR_LOCKIN_CONTINUOUS_MAX_POINTS = 100_000   # the STFMR page's sweep keeps the stepped scan's limit
STFMR_FMR_CONTINUOUS_MAX_POINTS = 300_000   # 100 000 (the stepped scan's limit) until the 0.05 A/s default: 2-12 GHz over ±20 A counts 220 000
FMR_PLOT_DEFAULT_BIN_G = 2.0                # the plot's field step of a continuous sweep (user, 2026-12-18: "plot bin default 2G pls"; 1 G at first)
STFMR_FMR_PLOT_MARKER_POINTS = 300          # a continuous sweep's series longer than this is drawn as its points alone
# ---- The FMR page's power sweep ----
# User, 2026-12-10: "add P start end step in FMR module like STFMR pls".  The scan box's one "PNA power dBm" is three
# boxes, P start dBm, P stop dBm and P step dB, as on the STFMR page.  With P start = P stop the scan is the one it
# was.  Otherwise the whole f x A sweep is made at each power, in the order typed (P stop
# is always the last power; the step before it may be shorter), in the stepped scan and in the continuous one, into the
# same run files: every row has its power in pna_power_dbm, as before, and no column is new.
# Nothing new is sent to an instrument: the power is the argument configure_cw gets before every frequency's field
# sweep anyway (SOUR1:POW<port>, read back), and the magnet goes to 0 A between two sweeps as between two frequencies.
# The fixed-field frequency sweep has it too: the field is set once, then the frequencies are measured at each power.
# The page opens with one power, -5 dBm (user, 2026-12-10: "default -5dBm to -5dBm, step 2dBm"; earlier that day -10 to 0).
STFMR_FMR_DEFAULT_POWER_START_DBM = STFMR_FMR_DEFAULT_POWER_STOP_DBM = -5.0
STFMR_FMR_DEFAULT_POWER_STEP_DB = 2.0
# "Output port" beside the S-parameter ticks (user, 2026-12-10: "add a selection for port 1 output or port2. if port 1
# output then measure the S11 and S21"): choosing a port ticks the two S-parameters measured with that port driving
# (the PNA drives the port an S-parameter names second, so nothing else is sent for it).  The ticks can still be
# changed by hand afterwards.  The page opens on both ports, all four ticked ("default click them all", the same day).
# "Port 1 + 2" deleted (user, 2026-12-10 night).  "Port 1+2" since 2026-12-18 (user: "add a Port1+2 mode which first use
# port 1 to output to get data and then port 2."): all four ticked; the continuous scan sweeps each frequency twice, first
# with port 1 driving (its ticked S-parameters alone measured), then with port 2 (fmr_port_passes).  The stepped scan and
# the fixed-field frequency sweep measure the four at each point, port 1 then port 2, as four ticks always did.
FMR_BOTH_PORTS = "Port 1+2"
STFMR_FMR_PORT_PARAMETERS = {"Port 1": ("S11", "S21"), "Port 2": ("S22", "S12"), FMR_BOTH_PORTS: ("S11", "S21", "S22", "S12")}
STFMR_FMR_PORT_CHOICES = tuple(STFMR_FMR_PORT_PARAMETERS)


def fmr_port_passes(selected, port) -> list[tuple[str, ...]]:
    """What each field sweep of one frequency measures: everything ticked in one sweep, or with "Port 1+2" what port 1
    drives in a first sweep and what port 2 drives in a second."""
    if port != FMR_BOTH_PORTS:
        return [tuple(selected)]
    return [part for part in (tuple(name for name in selected if name in STFMR_FMR_PORT_PARAMETERS[key]) for key in ("Port 1", "Port 2")) if part] or [tuple(selected)]
STFMR_FMR_MAX_POWERS = 1000                 # as the STFMR page
STFMR_PNA_POWER_RESOLUTION_DIGITS = 2       # the list's values are rounded to 0.01 dB


def fmr_power_levels(start_dbm, stop_dbm, step_db) -> tuple[float, ...]:
    """The PNA powers of a scan, P start first and P stop last; one power when the two are equal (P step is then not read)."""
    try:
        start, stop = (float(str(value).strip()) for value in (start_dbm, stop_dbm))
    except (TypeError, ValueError):
        raise ValueError("P start dBm and P stop dBm must be numbers") from None
    if not (math.isfinite(start) and math.isfinite(stop)):
        raise ValueError("P start dBm and P stop dBm must be finite numbers")
    if max(start, stop) > STFMR_PNA_MAX_POWER_DBM:
        raise ValueError(f"PNA stimulus power must not exceed {STFMR_PNA_MAX_POWER_DBM:g} dBm (P start {start:g}, P stop {stop:g} dBm)")
    if start == stop:
        return (start,)
    try:
        step = abs(float(str(step_db).strip()))
    except (TypeError, ValueError):
        raise ValueError("P step dB must be a number (P start and P stop differ)") from None
    if not math.isfinite(step) or step <= 0.0:
        raise ValueError("P step dB must be greater than 0 dB (P start and P stop differ)")
    intervals = abs(stop - start) / step
    if intervals > STFMR_FMR_MAX_POWERS - 1 + 1e-9:
        raise ValueError(f"P start {start:g} to P stop {stop:g} dBm in {step:g} dB steps gives more than {STFMR_FMR_MAX_POWERS} powers "
                         "(each power is a whole f × A sweep); increase P step")
    direction = 1.0 if stop > start else -1.0
    levels: list[float] = []
    for value in [start + direction * step * index for index in range(max(1, int(math.ceil(intervals - 1e-9))))] + [stop]:
        value = round(value, STFMR_PNA_POWER_RESOLUTION_DIGITS) + 0.0
        if not levels or value != levels[-1]:
            levels.append(value)
    return tuple(levels)


def fmr_power_text(powers, sweep: str = "f × A sweep") -> str:
    """The start window's power line: as it always was for one power."""
    shown = [f"{float(value):g}" for value in powers]
    if len(shown) == 1:
        return f"PNA stimulus power: {shown[0]} dBm"
    count = len(shown)
    if count > 12:
        shown = shown[:5] + ["…"] + shown[-2:]
    return f"PNA stimulus power: {', '.join(shown)} dBm ({count} powers); the whole {sweep} runs at each, in this order"


def fmr_power_passes(powers, frequencies) -> tuple[list[float], list[float]]:
    """One entry for each field sweep of the scan, all frequencies at the first power first: its frequency, and its power."""
    return [frequency for _power in powers for frequency in frequencies], [float(power) for power in powers for _frequency in frequencies]
STFMR_FMR_PLOT_REST_FACTOR = 4.0            # after a redraw the plot rests this many times as long as the redraw took


def stfmr_fmr_read_while_ramping(read, done, emit, wait_s) -> int:
    """Read and hand on until the ramp has ended, then once more (the point at the end current)."""
    count = 0
    while True:
        last = done.is_set()
        emit(read())
        count += 1
        if last:
            return count
        done.wait(wait_s)


# ---- The magnet supply's temperature state (see "The magnet supply's temperature state" in SOURCE_REPLACE) ----------
LAKESHORE_TEMPERATURE_HIGH_BIT = 2      # ERST? operational errors: "temperature high"
LAKESHORE_TEMPERATURE_FAULT_BIT = 4     # ERST? hardware errors: "temperature fault"
LAKESHORE_TEMPERATURE_HIGH_C = 40       # the 643 and 648 manuals: "Cold plate temperature is over 40 °C"
LAKESHORE_TEMPERATURE_FAULT_C = 45      # ... "over 45 °C"
LAKESHORE_TEMPERATURE_NAME = "Temp"     # the line's first word: the box's title names the supply
LAKESHORE_TEMPERATURE_LABEL_CHARS = 12  # "Temp < 40 °C"


def lakeshore_temperature_status(reading, label: str) -> tuple[str, str]:
    """The line and its level ("unknown", "ok", "high" or "fault") from a supply reading's two ERST? numbers."""
    if not reading:
        return f"{label} --", "unknown"
    if int(reading.get("hardware_errors", 0)) >> LAKESHORE_TEMPERATURE_FAULT_BIT & 1:
        return f"{label} > {LAKESHORE_TEMPERATURE_FAULT_C} °C", "fault"
    if int(reading.get("operational_errors", 0)) >> LAKESHORE_TEMPERATURE_HIGH_BIT & 1:
        return f"{label} > {LAKESHORE_TEMPERATURE_HIGH_C} °C", "high"
    return f"{label} < {LAKESHORE_TEMPERATURE_HIGH_C} °C", "ok"


def lakeshore_temperature_warning(label: str, level: str) -> str:
    if level == "fault":
        return (f"WARNING: {label} temperature fault, its cold plate is above {LAKESHORE_TEMPERATURE_FAULT_C} °C: it sets its "
                "output to 0 A and turns itself off within 10 s. Check the cooling water.")
    return (f"WARNING: {label} temperature high, its cold plate is above {LAKESHORE_TEMPERATURE_HIGH_C} °C: it has set its "
            f"output to 0 A and takes no setpoint until it is below {LAKESHORE_TEMPERATURE_HIGH_C} °C. Check the cooling water.")


def lakeshore_temperature_show(variable, widget, controller, chosen: bool) -> str:
    """Write the line (empty when another supply is chosen), red when a temperature bit is set; returns the level."""
    if controller is None or not chosen:
        text, level = "", "off"
    else:
        text, level = lakeshore_temperature_status(controller.reading if controller.connected else None, LAKESHORE_TEMPERATURE_NAME)
    variable.set(text)
    if widget is not None:
        try:
            widget.configure(foreground=THEME_COLORS["danger"] if level in ("high", "fault") else "")
        except Exception:
            pass
    return level


# ---- The STFMR page's continuous field sweep (user, 2026-12-09: "check the FMR raw script. make it suitable for fast
# FMR and STFMR measurement. you can search online to write the code and some settings for instruments") -------------
# The stepped STFMR scan sets a current, waits Settle s (at least one lock-in time constant) and averages Acquire s at
# every point: seconds a point.  With the LS643 or LS648 chosen and a rate above 0 in "Sweep A/s (0 = stepped)" beside
# the Start button, each frequency is instead measured as the FMR page's sweep is: the supply ramps by itself from
# Start A to Stop A at Sweep A/s (Loop ramps for each frequency, alternating direction), and a second thread reads the
# 475 and then the lock-in about every 0.1 s.  0 in the box, or the KEPCO 4886 chosen (it has no ramp of its own),
# keeps the stepped scan exactly as it was.
#
# Nothing new is sent to the magnet supply, the SMB100A or the lock-ins: the ramps are the controller's ramp_to (stop,
# compliance, error and time-out checks as before), the frequency's set-up, the zero between frequencies and the end
# of the scan are the stepped scan's own code, and the lock-in is read with the commands the stepped scan reads it
# with.  One instrument setting is new, on the 475 (below).
#
# What a sweep cannot do, and what is done about it:
#  - a lock-in's output follows a moving signal late: a 12 dB/oct filter (the SR830 is set to it; the MFLI's is the
#    page's own choice) by 2 time constants.  The run log has the lag (lockin_lag_s, lockin_lag_a) and the start window
#    warns when it is more than 1 % of a sweep.  With 30 ms time constants and 0.05 A/s it is 0.06 s = 0.003 A;
#  - before each ramp the lock-in settles for 7 time constants (99 % at 12 dB/oct: the wait-time table of the SR830 manual, "Noise sources"), or Settle s
#    when that is longer;
#  - a range change takes time: the reading that asked for it and those of the next 5 (SR830) or 10 (MFLI) time
#    constants are not saved, and the action is written on the first row saved after it.  The MFLI's range is found by
#    its own autorange once, at Start A of the first frequency, and after that only raised (overload, or 85 % of the
#    range); the SR830's is only raised, as in the stepped scan's averaging;
#  - the supply's current is the worker's to read, about every 0.65 s while it watches the ramp, not the reading
#    thread's.  A row's current_a is on the line between the two of those readings around the row's own time (each
#    with the time its RDGI? was answered, not the 0.3 s later at which the whole check is handed on; a row is handed
#    on once the later one is there), and its magnet_measured_current_a is the last of them as it was;
#  - the 475 at 4 3/4 digits has a time constant of 0.1 s (its specification table; 1 s at 5 3/4): its field reading
#    follows a moving field about that late, which the program does not correct.  Up and down ramps (Loop 2) show it,
#    as they show the lock-in's lag, and their mean is free of both.
STFMR_LOCKIN_CONTINUOUS_SETTLE_TAUS = 7.0     # waited before each ramp, in lock-in time constants
STFMR_LOCKIN_CONTINUOUS_LAG_TAUS = 2.0        # a 12 dB/oct filter follows a ramp this many time constants late
STFMR_LOCKIN_CONTINUOUS_OVERHEAD_S = 3.0      # counted for each ramp: its end, and the supply's checks around it
STFMR_LOCKIN_CONTINUOUS_RANGE_CHANGES = 3     # MFLI range changes allowed in one frequency's ramps
# One reading (the 475, then the lock-in), as the expected number of rows is counted with.  The SR830's is two queries
# with the 50 ms the VISA layer waits before each answer; the readings are started 0.1 s apart when they are shorter.
STFMR_LOCKIN_CONTINUOUS_POINT_S = {"MFLI": 0.1, "SR830": 0.15, "MFLI + SR830": 0.2}
# The 475 during a sweep (Lake Shore 475 manual, RDGMODE and section 4.6.1): at 5 3/4 digits its DC filter is 1 Hz and
# it gives 10 new readings a second, so the field read runs behind a moving field; at 4 3/4 digits it is 10 Hz and 30
# readings a second.  A sweep finds it in DC mode at 5 3/4 digits -> sets 4 3/4 (RDGMODE, the other four fields as
# they were, read back), and puts the setting back at the end of each frequency (and at a disconnect).  Found at 4 3/4
# or 3 3/4 digits, or not in DC mode, nothing is sent.  The field alone is asked for at each reading (RDGFIELD?, with
# no wait before the answer on GPIB: the lab's LabVIEW program reads it so and is answered in 6 ms, NI I/O Trace of
# 2026-12-01); the unit (UNIT?) is asked once a second and at the end of each ramp, and a change ends the scan.
GAUSS475_FAST_DC_RESOLUTION = 2
GAUSS475_FAST_TIME_CONSTANT_S = 0.1   # the 475's specification table, DC at 4 3/4 digits (5 3/4 digits: 1 s): its field reading follows a moving field about this late
GAUSS475_MODE_SETTLE_S = 0.5          # waited after the 475's resolution was changed, before the first ramp of a frequency
GAUSS475_UNIT_CHECK_S = 1.0


def stfmr_read_every(read, done, interval_s) -> int:
    """read() every interval_s, start to start (at once when one took longer), until the ramp has ended, then once more."""
    count = 0
    while True:
        last, began = done.is_set(), time.monotonic()
        read()
        count += 1
        if last:
            return count
        done.wait(max(0.0, interval_s - (time.monotonic() - began)))


def stfmr_current_at(polls, when: float) -> float:
    """The supply's current at ``when``: on the line between the two of its readings ((time, A), in time order) around it;
    before the first reading that reading, after the last one the last."""
    before = polls[0]
    for after in polls:
        if after[0] >= when:
            if after[0] <= before[0]:
                return after[1]
            return before[1] + (after[1] - before[1]) * (when - before[0]) / (after[0] - before[0])
        before = after
    return before[1]


MAIN_WINDOW_TITLE = "Transport_FMR_NH"
# The instruments the FMR, FMR frequency and STFMR tabs connect once and all use (user, 2026-12-10).
FMR_SHARED_INSTRUMENTS = ("kepco", "gauss", "lakeshore")
FMR_CONNECTION_MAX_COLUMNS = 3
# The FMR tab's S vs field plots: what port 1 drives, what port 2 drives (user, 2026-12-10).  The second plot is saved
# beside the first: <stem>_plot_right_snapshot.png at a scan's end, <name>_plot_right.png with Save CSV + PNG.
# One S-parameter a plot, by the Output port (user, 2026-12-10 night): Port 2 → S12 left, S22 right; Port 1 → S21 left, S11 right.
# "Port 1+2": transmission of both ports on the left, reflection of both on the right.
def fmr_s_plot_title(name) -> str:
    if isinstance(name, str):
        return f"{name} (port {name[-1]} drives) vs measured field (G)"
    return f"{', '.join(name)} ({'transmission' if name[0][1] != name[0][2] else 'reflection'}) vs measured field (G)"


FMR_S_PLOTS = {"Port 1": ("S21", "S11"), "Port 2": ("S12", "S22"), FMR_BOTH_PORTS: (("S21", "S12"), ("S11", "S22"))}
# The lamps of the panel above the tabs are counted by the tab row's "N of M instruments connected" under this name;
# the STFMR page's never-shown twins of the shared rows are not counted.
FMR_CONNECTIONS_PAGE = "Connections"
FMR_UNSHOWN_ROWS = ".fmr_unshown."
# The STFMR page's live values (field, lock-in voltage, reference, overload) are on the tab row, right of the Log tab,
# while the STFMR tab is shown (user, 2026-12-10: "move the status of field, V, ref, MFLI to the right of log, the same
# row of instruments connected in STFMR").  One line: the two lines of a dual lock-in reading are joined by this.
FMR_STATUS_LINE_JOIN = "  |  "


def fmr_connection_plan(available: int, widest: int, status: int, give: int, squeeze: int, gap: int, narrow_gap: int, rows: int) -> tuple[int, bool]:
    """(columns, compact) for the connection rows: three or two columns when the rows fit `give` px narrower at most
    (two thirds from the address box, a third from the state text's cell); else two columns without the state texts
    (the lamps stay), `narrow_gap` apart and the address boxes `squeeze` px narrower at most; else one column.  Two
    columns before the window has a width."""
    if available <= 1 or widest <= 0:
        return min(2, max(1, rows)), False
    for columns in range(min(FMR_CONNECTION_MAX_COLUMNS, rows), 1, -1):
        if columns * (widest - give) + (columns - 1) * gap <= available:
            return columns, False
    if rows >= 2 and 2 * (widest - status - squeeze) + narrow_gap <= available:
        return 2, True
    return 1, False


class FmrClosedInstrument:
    """Stands in, at closing, for a shared instrument the other page has already zeroed and disconnected."""
    connected = False
    output_owned = False
    output_on = False
    last_command = ""

    def zero_output(self, *args, **kwargs):
        return None

    def disconnect(self, *args, **kwargs):
        return None

# ---- the "PNA cal" tab (user, 2026-12-11: "can you make a program to auto perform it?", the lab's N4694A ECal, "add the
# calibration to a new module on the left of FMR") ----
# One full 2-port ECal (ports 1 and 2) for each frequency, in CW with one point, as the scans measure (the user chose this:
# Keysight's help lists a change of sweep type among what turns a calibration off).  The ECal goes to the channel's cal
# register (SENS:CORR:COLL:GUID:ECAL:ACQ needs a cal set that exists to save elsewhere) and is copied to a cal set named
# after the frequency; at each CW set-up of a scan the frequency's cal set, if the PNA has one, is switched on
# (fmr_apply_cal_set).  A frequency with none is measured uncorrected, as before, and a TFMR_ cal set of another frequency
# is switched off.  Not tried on the PNA yet.
FMR_CAL_TAB_TEXT = "PNA cal"
FMR_CAL_SET_PREFIX = "TFMR_"
FMR_CAL_ECAL_TIMEOUT_MS = 180000      # one ECal (orientation and the standards at one point) is a few seconds
FMR_CAL_REGISTER = "CH1_CALREG"     # channel 1's cal register, where the ECal goes (the PNA has it under this name: bench 2026-12-11)
# The ECal of PNA firmware without the one-shot command (Keysight's "Perform an Unguided ECal" example): full 2-port SOLT of
# the selected measurement's ports with module 1's factory characterization; the PNA finds which module port is on which
# cable, and saves the result itself.
FMR_ECAL_UNGUIDED_COMMANDS = ("CALC1:PAR:SEL '{measurement}'", "SENS1:CORR:COLL:METH SPARSOLT", "SENS1:CORR:PREF:ECAL:ORI ON",
                              "SENS1:CORR:COLL:ACQ ECAL1,CHAR0")
FMR_CAL_BACKUP_PREFIX = "FMRbackup_ch1_"   # not CH1_CALREG…: the PNA keeps names that start so for itself (+214, bench 2026-12-11)
FMR_ECAL_MAX_POWER_DBM = 10.0         # the N4694A's label: +10 dBm max (the program's PNA limit, 0 dBm, is lower)


def fmr_cal_set_name(frequency_hz) -> str:
    """The cal set of one CW frequency, in the largest unit that leaves a whole number: TFMR_5GHz, TFMR_2500MHz, TFMR_2500001kHz
    (user, 2026-12-18: "TFMR_5000000kHz is too long. change it to TFMR_5GHz pls."; no decimal point in a name: not tried on the PNA)."""
    khz = int(round(float(frequency_hz) / 1e3))
    return f"{FMR_CAL_SET_PREFIX}{khz // 1000000}GHz" if khz % 1000000 == 0 else f"{FMR_CAL_SET_PREFIX}{khz // 1000}MHz" if khz % 1000 == 0 else f"{FMR_CAL_SET_PREFIX}{khz}kHz"


def fmr_cal_set_khz(name) -> int:
    found = re.fullmatch(rf"{FMR_CAL_SET_PREFIX}(\d+)(GHz|MHz|kHz)", str(name).strip(), re.IGNORECASE)
    return int(found.group(1)) * {"ghz": 1000000, "mhz": 1000, "khz": 1}[found.group(2).lower()] if found else 0


def fmr_pna_flag(reply) -> bool:
    text = str(reply).strip().strip('"').upper()
    if text in {"1", "+1", "ON"}:
        return True
    if text in {"0", "+0", "OFF"}:
        return False
    raise RuntimeError(f"the PNA's reply {reply!r} is not ON or OFF")


def fmr_apply_cal_set(vna, frequency_hz, power_dbm=None, source_ports=()) -> str:
    """Called by the PNA's CW set-up (lock held): the frequency's TFMR_ cal set on, if the PNA has one; its name, or ''."""
    name = fmr_cal_set_name(frequency_hz)
    if vna.__dict__.get("cal_sets_unknown") is vna.instrument:   # asked once a connection
        return ""
    try:
        exists = fmr_pna_flag(vna._query(f'CSET:EXIS? "{name}"'))
        if not exists:
            active = vna._query("SENS1:CORR:CSET:ACT? NAME").strip().strip('"')
            on = fmr_pna_flag(vna._query("SENS1:CORR:STAT?"))
    except Exception as error:   # a PNA without these queries (older firmware): measured as before, with no TFMR_ calibration
        vna.cal_sets_unknown, vna.cal_set = vna.instrument, ""
        try:
            vna._read_errors()
        except Exception:
            pass
        vna.logger(f"PNA: cannot ask it for saved calibrations ({error}): the scans use no {FMR_CAL_SET_PREFIX} calibration")
        return ""
    if not exists:
        if active.upper().startswith(FMR_CAL_SET_PREFIX) and on:
            vna._write("SENS1:CORR:STAT OFF")
            on = False
        state = f"none ({active} on)" if on else "none"
        if vna.__dict__.get("cal_set", "none") != state:   # quiet while nothing is calibrated, as before the PNA cal tab
            vna.logger(f"PNA: no {FMR_CAL_SET_PREFIX} calibration for {float(frequency_hz) / 1e9:g} GHz: "
                       + (f"the PNA's own correction {active} stays on" if on else "measured uncorrected"))
        vna.cal_set = state
        return ""
    # Bench, 2026-12-11: at the scan's second frequency the set was chosen but correction read OFF with no error (the change
    # of frequency under the first frequency's set had switched it off).  So: choose the set; if correction is not on, switch
    # it on for each of the scan's measurements; if it still is not, choose the set with its own stimulus (the same CW
    # frequency) and send the scan's power again.
    tried = []

    def off():
        states = {}
        for parameter, measurement in (vna.measurements or {"": ""}).items():
            if measurement:
                vna._write(f"CALC1:PAR:SEL '{measurement}'")
            states[parameter or "channel 1"] = fmr_pna_flag(vna._query("SENS1:CORR:STAT?"))
        return [parameter for parameter, on in states.items() if not on]

    def switch_on():
        for measurement in (vna.measurements or {"": ""}).values():
            if measurement:
                vna._write(f"CALC1:PAR:SEL '{measurement}'")
            vna._write("SENS1:CORR:STAT ON")

    def with_its_stimulus():
        vna._write(f'SENS1:CORR:CSET:ACT "{name}",1')
        for port in source_ports:
            vna._write(f"SOUR1:POW{port} {float(power_dbm):.12g}")
        switch_on()
    steps = [("chosen", lambda: vna._write(f'SENS1:CORR:CSET:ACT "{name}",0')), ("correction switched on", switch_on)]
    if power_dbm is not None:
        steps.append(("chosen with its stimulus", with_its_stimulus))
    for step, action in steps:
        action()
        errors = vna._read_errors()
        still_off = off()
        tried.append(f"{step}: " + ("; ".join(errors) if errors else "no error") + (f", correction off for {', '.join(still_off)}" if still_off else ", correction on"))
        if not still_off:
            break
    else:
        raise RuntimeError(f"the PNA calibration {name} for {float(frequency_hz) / 1e9:g} GHz could not be switched on ({' | '.join(tried)}): "
                           f"calibrate this frequency again on the {FMR_CAL_TAB_TEXT} tab")
    actual = vna._first_float(vna._query("SENS1:FREQ:CW?"))
    if abs(actual - float(frequency_hz)) > STFMR_PNA_FREQUENCY_TOLERANCE_HZ:
        raise RuntimeError(f"the PNA calibration {name} moved the PNA to {actual / 1e9:.9g} GHz, not {float(frequency_hz) / 1e9:g} GHz: calibrate this frequency again")
    if len(tried) > 1:
        vna.logger(f"PNA: calibration {name}: {' | '.join(tried)}")
    if vna.__dict__.get("cal_set") != name:
        vna.logger(f"PNA: calibration {name} on for {float(frequency_hz) / 1e9:g} GHz")
    vna.cal_set = name
    return name


def fmr_backup_cal_register(vna) -> str:
    """Before an ECal run (the ECal is saved to channel 1's cal register, the user's own calibration may be there): the
    register copied to FMRbackup_ch1_<date>_<time>; '' when the PNA has none to copy.  (Bench, 2026-12-11: the PNA refuses a
    new name that starts with CH1_CALREG, +214 "reserved for internal use", and an old -113 from SYST:LOC was in its error list.)"""
    with vna.lock:
        stale = vna._read_errors()
        if stale:
            vna._write("*CLS")
            vna.logger(f"PNA: errors queued before the calibration, cleared: {'; '.join(stale)}")
        if not fmr_pna_flag(vna._query(f'CSET:EXIS? "{FMR_CAL_REGISTER}"')):
            return ""
        backup = f"{FMR_CAL_BACKUP_PREFIX}{time.strftime('%Y%m%d_%H%M%S')}"
        vna._write(f'CSET:COPY "{FMR_CAL_REGISTER}","{backup}"')
        errors = vna._read_errors()
        if errors or not fmr_pna_flag(vna._query(f'CSET:EXIS? "{backup}"')):
            raise RuntimeError(f"channel 1's calibration ({FMR_CAL_REGISTER}) could not be backed up, so it was not calibrated"
                               f"{' (' + '; '.join(errors) + ')' if errors else ''}")
        return backup


def fmr_delete_old_cal_sets(vna) -> list:
    """At the start of a calibration run (user, 2026-12-18: "delete the old TFMR_ kHz sets on the PNA automatically pls."): the
    sets this program saved under its names of before 2026-12-18 (TFMR_5000000kHz: digits + kHz, a frequency now named in GHz
    or MHz) are deleted on the PNA; no other set (the user's own, the backups, a TFMR_<n>kHz that is still today's name).
    Returns the names deleted; one the PNA refuses to delete is logged and does not stop the run."""
    deleted = []
    with vna.lock:
        try:
            names = [name.strip().strip('"') for name in str(vna._query("CSET:CAT?")).split(",")]
            for name in (name for name in names if re.fullmatch(rf"{FMR_CAL_SET_PREFIX}\d+kHz", name) and fmr_cal_set_name(fmr_cal_set_khz(name) * 1e3) != name):
                vna._write(f'CSET:DEL "{name}"')
                errors = vna._read_errors()
                if errors or fmr_pna_flag(vna._query(f'CSET:EXIS? "{name}"')):
                    vna.logger(f"PNA: the old calibration {name} could not be deleted{' (' + '; '.join(errors) + ')' if errors else ''}")
                else:
                    deleted.append(name)
        except Exception as error:
            vna.logger(f"PNA: the calibrations under the old names were not all deleted ({error}); the calibration goes on")
    return deleted


FMR_CAL_CHECK_FILE = "PNA_cal_check.csv"
FMR_CAL_CHECK_COLUMNS = ("checked_at", "cal_set", "frequency_ghz", "term", "real", "imag", "db")
FMR_CAL_TERM_SHORT = (("Directivity", "Dir"), ("SourceMatch", "SrcM"), ("ReflectionTracking", "RefT"), ("LoadMatch", "LoadM"), ("TransmissionTracking", "TransT"))
# What "Check" marks with "!" (my numbers, 2026-12-18, loose on purpose: cables are in the terms): a directivity above -10 dB, a
# source or load match above -6 dB, a tracking term more than 10 dB from 0, a tracking term 0.5 dB from the calibration before.
FMR_CAL_TERM_MAX_DB = {"Dir": -10.0, "SrcM": -6.0, "LoadM": -6.0}
FMR_CAL_TRACKING_MAX_ABS_DB = 10.0
FMR_CAL_TRACKING_MAX_CHANGE_DB = 0.5


def fmr_cal_check_path() -> Path:
    return Path.home() / "Documents" / "Transport_FMR" / FMR_CAL_CHECK_FILE


def fmr_cal_term_short(term) -> str:
    text = str(term)
    for long, short in FMR_CAL_TERM_SHORT:
        if text.startswith(long):
            return short + text[len(long):]
    return text


def fmr_cal_term_db(value) -> float:
    return 20.0 * math.log10(max(abs(value), 1e-12))


def fmr_read_cal_terms(vna, name) -> list:
    """The error terms of one saved cal set, read by name (CSET:ETERm:CATalog? and CSET:ETERm? "<set>","<term>": nothing is
    selected or changed on the PNA): [(term, complex)], the first point of each (the sets have one point)."""
    with vna.lock:
        try:
            terms = [term.strip().strip('"').strip() for term in re.split(r",(?![^(\[]*[)\]])", str(vna._query(f'CSET:ETER:CAT? "{name}"')))]   # "Directivity(1,1),SourceMatch(1,1)": not the commas in brackets
            terms = [term for term in terms if term]
            found = []
            for term in terms:
                numbers = [float(part) for part in str(vna._query(f'CSET:ETER? "{name}","{term}"')).strip().strip('"').split(",")[:2]]
                if len(numbers) != 2 or not all(math.isfinite(number) for number in numbers):
                    raise RuntimeError(f"{term}: not a real and an imaginary part")
                found.append((term, complex(*numbers)))
        except Exception as error:
            try:
                queued = vna._read_errors()
            except Exception:
                queued = []
            raise RuntimeError(f"the PNA did not give the error terms of {name}: {error}{' (' + '; '.join(queued) + ')' if queued else ''}") from error
        errors = vna._read_errors()
        if errors or not found:
            raise RuntimeError(f"the PNA did not give the error terms of {name}{': ' + '; '.join(errors) if errors else ': it lists none'}")
        return found


def fmr_cal_check_before(path) -> dict:
    """The checks saved so far: (cal set, term) -> its (real, imag) texts in the order they were written."""
    before = {}
    try:
        with open(path, newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                before.setdefault((row.get("cal_set", ""), row.get("term", "")), []).append((row.get("real", ""), row.get("imag", "")))
    except (OSError, csv.Error, UnicodeDecodeError):
        pass
    return before


def fmr_cal_check_line(name, terms, before) -> str:
    """One set's line in the Calibrations box: each term in dB, its change from the calibration saved before (the last check
    whose numbers differ) where there is one, and "!" where FMR_CAL_TERM_MAX_DB / FMR_CAL_TRACKING_* say to look."""
    parts = []
    for term, value in terms:
        short, db = fmr_cal_term_short(term), fmr_cal_term_db(value)
        kind = short.split("(")[0]
        change = None
        for real, imag in reversed(before.get((name, term), ())):   # the last one saved that is another calibration (numbers, not texts: a CSV saved again from Excel has them shortened; review)
            try:
                earlier = complex(float(real), float(imag))
            except ValueError:
                continue
            if abs(earlier - value) > 1e-5 * max(abs(value), abs(earlier), 1e-12):
                change = db - fmr_cal_term_db(earlier)
                break
        tracking = kind in ("RefT", "TransT")
        marked = (kind in FMR_CAL_TERM_MAX_DB and db > FMR_CAL_TERM_MAX_DB[kind]) or (tracking and abs(db) > FMR_CAL_TRACKING_MAX_ABS_DB) or (
            tracking and change is not None and abs(change) > FMR_CAL_TRACKING_MAX_CHANGE_DB)
        parts.append(f"{short} {db:.2f}{'' if change is None else f' ({change:+.2f})'}{' !' if marked else ''}")
    return f"{fmr_cal_set_khz(name) / 1e6:.10g} GHz (dB):  " + "   ".join(parts)


def fmr_cal_check_save(path, checked_at, sets) -> None:
    """The check appended to the CSV on the PC: one row for each set and term."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    new = not path.exists() or path.stat().st_size == 0
    with open(path, "a", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        if new:
            writer.writerow(FMR_CAL_CHECK_COLUMNS)
        for name, terms in sets:
            for term, value in terms:
                writer.writerow((checked_at, name, f"{fmr_cal_set_khz(name) / 1e6:.10g}", term, repr(value.real), repr(value.imag), f"{fmr_cal_term_db(value):.4f}"))


def fmr_cal_results_saved(vna, names, path, checked_at) -> list:
    """After a calibration run: the error terms of the sets it saved, read back and appended to the file; the box's lines."""
    before, sets, lines = fmr_cal_check_before(path), [], []
    for name in names:
        terms = fmr_read_cal_terms(vna, name)
        sets.append((name, terms))
        lines.append(fmr_cal_check_line(name, terms, before))
    if sets:
        fmr_cal_check_save(path, checked_at, sets)
        lines.append(f"results of {len(sets)} calibrations added to {path}")
    return lines


def fmr_set_if_bandwidth(vna, cal_set=None) -> None:
    """Called by the PNA's CW set-up (lock held), before the frequency's cal set is switched on and once more after it (a set
    chosen with its own stimulus brings its own IF bandwidth back): the IF bandwidth typed on the FMR tab, if any.  The PNA
    takes a step of its own; what it then answers is logged.  Not seen on the PNA when written (2026-12-18)."""
    wanted = vna.__dict__.get("if_bandwidth_hz")
    if not wanted:
        return
    present = vna._first_float(vna._query("SENS1:BAND?"))
    if not math.isclose(present, wanted, rel_tol=1e-6) and vna.__dict__.get("if_bandwidth_said") != (wanted, present):   # not again once the PNA has answered its own step
        vna._write(f"SENS1:BAND {float(wanted):.12g}")
        present = vna._first_float(vna._query("SENS1:BAND?"))
        errors = vna._read_errors()
        if errors:
            raise RuntimeError(f"the PNA refused the IF bandwidth {wanted:g} Hz ({'; '.join(errors)}): change IF BW Hz on the FMR tab or empty the box")
        if cal_set and not fmr_pna_flag(vna._query("SENS1:CORR:STAT?")):
            raise RuntimeError(f"the PNA switched the calibration {cal_set} off when the IF bandwidth was set to {present:g} Hz: "
                               f"calibrate again on the {FMR_CAL_TAB_TEXT} tab with this IF BW Hz, or empty the box")
    if vna.__dict__.get("if_bandwidth_said") != (wanted, present):
        vna.if_bandwidth_said = (wanted, present)
        vna.logger(f"PNA: IF bandwidth {present:g} Hz" + ("" if math.isclose(present, wanted, rel_tol=1e-6) else f" (the PNA's step for the {wanted:g} Hz typed)"))


def fmr_ecal_one_frequency(vna, frequency_hz, power_dbm) -> str:
    """One 2-port ECal (SOLT, ports 1 and 2) at a CW frequency, saved as its TFMR_ cal set and left on; RF stays on."""
    name, label = fmr_cal_set_name(frequency_hz), f"{float(frequency_hz) / 1e9:g} GHz"
    with vna.lock:
        vna._write(f'CSET:DEL "{name}"')   # the old one first: one that will not switch on must not block its own recalibration
        vna.configure_cw(frequency_hz, STFMR_S_PARAMETERS, power_dbm)
        instrument = vna.instrument
        timeout = instrument.timeout
        instrument.timeout = FMR_CAL_ECAL_TIMEOUT_MS
        try:
            errors = []
            if vna.__dict__.get("ecal_unguided") is not instrument:
                vna._write("SENS1:CORR:COLL:GUID:ECAL:ACQ SOLT,1,2")
                vna._query("*OPC?")
                errors = vna._read_errors()
                if any(error.strip().startswith("-113") for error in errors):   # this PNA's firmware has no one-shot ECal (bench, 2026-12-11)
                    vna.ecal_unguided = instrument
                    vna.logger("PNA: no one-shot ECal command on this PNA; the unguided ECal is used")
            if vna.__dict__.get("ecal_unguided") is instrument:
                for command in FMR_ECAL_UNGUIDED_COMMANDS:
                    vna._write(command.format(measurement=vna.measurements["S21"]))
                vna._query("*OPC?")
                errors = vna._read_errors()
        except Exception as error:   # a late "+1" would shift every reply after it: device clear, then *CLS
            try:
                instrument.clear()
                vna._write("*CLS")
            except Exception:
                pass
            raise RuntimeError(f"{label}: the ECal did not end ({error})") from None
        finally:
            instrument.timeout = timeout
        if errors:
            raise RuntimeError(f"{label}: the PNA refused the ECal ({'; '.join(errors)}). Is the ECal module's USB cable in the PNA "
                               "and are its ports A and B on the port 1 and port 2 cables?")
        source = vna._query("SENS1:CORR:CSET:ACT? NAME").strip().strip('"')
        if not source or source.upper().startswith("NO CAL"):
            raise RuntimeError(f"{label}: the ECal ended but the PNA names no calibration on channel 1 ({source!r})")
        if source != name:
            vna._write(f'CSET:DEL "{name}"')
            vna._write(f'CSET:COPY "{source}","{name}"')
            vna._write(f'SENS1:CORR:CSET:ACT "{name}",0')
        errors = vna._read_errors()
        if errors:
            raise RuntimeError(f"{label}: the ECal was made but could not be saved as {name} ({'; '.join(errors)})")
        if not fmr_pna_flag(vna._query(f'CSET:EXIS? "{name}"')) or not fmr_pna_flag(vna._query("SENS1:CORR:STAT?")):
            raise RuntimeError(f"{label}: the PNA does not list {name} with correction on after the ECal")
        vna.cal_set, vna.cal_sets_unknown = name, None
        return name


STFMR_FREQUENCY_TAB_TEXT = "FMR frequency"   # the fixed-field frequency sweep's own tab (user, 2026-12-10)
# Its own icon (Other-files/assets): the main program's picture in another colour, with the name on it.
APPLICATION_ICON_BASENAME = "Transport_FMR"


class CombinedControlApp:
    def build_ui(self) -> None:
        self.root.rowconfigure(0, weight=1)
        self.root.columnconfigure(0, weight=1)
        self._configure_ui_styles()
        notebook_pad = self._ui_px(3, 2)
        self.root.rowconfigure(0, weight=0)
        self.root.rowconfigure(1, weight=1)
        self.fmr_connection_frame = ttk.LabelFrame(self.root, text="Instrument connections", padding=self._ui_px(6, 4))
        self.fmr_connection_frame.grid(row=0, column=0, sticky="ew", padx=notebook_pad, pady=(notebook_pad, 0))
        self.fmr_connection_rows = ttk.Frame(self.fmr_connection_frame)
        self.fmr_connection_rows.grid(row=0, column=0, sticky="ew")
        self.fmr_connection_frame.columnconfigure(0, weight=1)
        self.fmr_connection_unshown = ttk.Frame(self.fmr_connection_frame, name="fmr_unshown")
        self.notebook = ttk.Notebook(self.root, padding=(notebook_pad, notebook_pad, notebook_pad, 0))
        self.notebook.grid(row=1, column=0, sticky="nsew")
        self.stfmr_tab = ttk.Frame(self.notebook)
        self.stfmr_frequency_tab = ttk.Frame(self.notebook)
        self.stfmr_lockin_tab = ttk.Frame(self.notebook)
        self.fmr_cal_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.fmr_cal_tab, text=FMR_CAL_TAB_TEXT)
        self.notebook.add(self.stfmr_tab, text="FMR")
        self.notebook.add(self.stfmr_frequency_tab, text=STFMR_FREQUENCY_TAB_TEXT)
        self.notebook.add(self.stfmr_lockin_tab, text="STFMR")
        for tab in (self.stfmr_tab, self.stfmr_frequency_tab, self.stfmr_lockin_tab):
            tab.rowconfigure(0, weight=1)
            tab.columnconfigure(0, weight=1)
        self.log_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.log_tab, text="Log")
        self.log_tab.rowconfigure(0, weight=1)
        self.log_tab.columnconfigure(0, weight=1)
        self.fmr_status_strip = ttk.Frame(self.root, style="Overview.TFrame")
        self.build_stfmr_ui()
        self._fmr_scan_beside_the_field_output()
        self._fmr_two_s_plots()
        self._fmr_build_cal_tab()
        self.build_stfmr_lockin_ui()
        self._fmr_build_status_strip()
        self.fmr_connection_frame.bind("<Configure>", self._fmr_flow_connections, add="+")
        self._fmr_flow_connections()
        self.notebook.select(self.stfmr_tab)
        self.notebook.bind("<<NotebookTabChanged>>", self._fmr_show_magnet_on_shown_page, add="+")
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

    def _redraw_active_tab(self) -> None:
        return

    def safe_close_hardware(self) -> None:
        """Both pages closed, the shared magnet supply and LS475 by one of them: the page with a scan running (its
        end zeroes them and writes that in its run log), else the FMR page.  The other page then gets stand-ins."""
        pages = [("FMR", self.safe_close_stfmr, "stfmr_lockin_controllers"), ("STFMR", self.safe_close_stfmr_lockin, "stfmr_controllers")]
        if self.__dict__.get("stfmr_lockin_running", False):
            pages.reverse()
        for index, (label, operation, others) in enumerate(pages):
            closed = True
            try:
                operation()
            except BaseException as error:
                closed = False
                try:
                    self.append_log(f"{label} safe close incomplete: {error}")
                except BaseException:
                    pass
            if index == 0 and closed:
                controllers = self.__dict__.get(others)
                if isinstance(controllers, dict):
                    controllers.pop("lakeshore", None)
                    controllers.update({key: FmrClosedInstrument() for key in ("kepco", "gauss") if key in controllers})

    # ---- the "PNA cal" tab ----
    def _fmr_build_cal_tab(self) -> None:
        tab, pad = self.fmr_cal_tab, self._ui_px(8, 5)
        tab.columnconfigure(0, weight=1)
        tab.rowconfigure(1, weight=1)
        box = ttk.LabelFrame(tab, text="ECal of ports 1 and 2 (N4694A), one calibration for each frequency", padding=pad)
        box.grid(row=0, column=0, sticky="ew", padx=pad, pady=(pad, 0))
        self.fmr_cal_start_var = tk.StringVar(value="2")    # user, 2026-12-11: "default 2 to 12 GHz in the PNA cal" (wider than the FMR tab's 3 to 10)
        self.fmr_cal_stop_var = tk.StringVar(value="12")
        self.fmr_cal_step_var = tk.StringVar(value=self.stfmr_fmr_frequency_step_var.get())
        self.fmr_cal_power_var = tk.StringVar(value=self.stfmr_fmr_power_var.get())
        row = ttk.Frame(box)
        row.grid(row=0, column=0, sticky="w")
        for column, (text, variable) in enumerate((("Start GHz:", self.fmr_cal_start_var), ("Stop GHz:", self.fmr_cal_stop_var),
                                                   ("Step GHz:", self.fmr_cal_step_var), ("Power dBm:", self.fmr_cal_power_var))):
            ttk.Label(row, text=text).grid(row=0, column=2 * column, sticky="e", padx=(0 if column == 0 else 12, 2))
            ttk.Entry(row, textvariable=variable, width=7).grid(row=0, column=2 * column + 1, sticky="w")
        ttk.Button(row, text="Copy from FMR tab", command=self._fmr_cal_copy_fmr).grid(row=0, column=8, padx=(12, 0))
        buttons = ttk.Frame(box)
        buttons.grid(row=1, column=0, sticky="ew", pady=(pad, 0))
        buttons.columnconfigure(2, weight=1)
        self.fmr_cal_button = ttk.Button(buttons, text="Calibrate ports 1+2", command=self._fmr_cal_start)
        self.fmr_cal_button.grid(row=0, column=0)
        self.fmr_cal_stop_button = ttk.Button(buttons, text="Stop", command=self._fmr_cal_stop, state="disabled")
        self.fmr_cal_stop_button.grid(row=0, column=1, padx=(6, 0))
        # "List saved" and "Check" stood here until 2026-12-18 (user, with a figure of the two: "delete these two buttons pls."): a run saves its own results.
        self.fmr_cal_status_var = tk.StringVar(value="Not calibrated in this session")
        ttk.Label(buttons, textvariable=self.fmr_cal_status_var).grid(row=0, column=2, sticky="w", padx=(12, 0))
        self.fmr_cal_progress = ttk.Progressbar(box, mode="determinate")
        self.fmr_cal_progress.grid(row=2, column=0, sticky="ew", pady=(pad, 0))
        ttk.Label(box, wraplength=self._ui_px(900, 620), justify="left", text=(
            "Plug the ECal module's USB cable into the PNA and put its ports A and B on the ends of the port 1 and port 2 "
            "cables (either way round: the PNA finds which). Each frequency is calibrated in CW with one point at this power "
            "and the FMR tab's IF BW Hz (empty: the PNA's present IF bandwidth), and saved on the PNA as TFMR_<f>GHz (TFMR_5GHz). The FMR and FMR frequency scans then "
            "switch on the calibration of each frequency they measure; a frequency with none is measured uncorrected. "
            "No amplifier between the PNA and the ECal: it takes +10 dBm at most. Calibrate asks for a folder first; at the end the error "
            f"terms of the new calibrations are listed below in dB (in brackets the change from the calibration before, from {FMR_CAL_CHECK_FILE} in that "
            "folder: keep to one folder; ! = look at the cables and connectors) and added to that file.")
        ).grid(row=3, column=0, sticky="w", pady=(pad, 0))
        results = ttk.LabelFrame(tab, text="Calibrations", padding=pad)
        results.grid(row=1, column=0, sticky="nsew", padx=pad, pady=pad)
        results.rowconfigure(0, weight=1)
        results.columnconfigure(0, weight=1)
        self.fmr_cal_text = tk.Text(results, height=8, wrap="none", state="disabled", font=(self.mono_font_family, self.ui_small_font_size), relief="flat")
        self.fmr_cal_text.grid(row=0, column=0, sticky="nsew")
        self.fmr_cal_running = False
        self.fmr_cal_stop_event = threading.Event()

    def _fmr_cal_copy_fmr(self) -> None:
        for mine, theirs in ((self.fmr_cal_start_var, self.stfmr_fmr_frequency_var), (self.fmr_cal_stop_var, self.stfmr_fmr_frequency_stop_var),
                             (self.fmr_cal_step_var, self.stfmr_fmr_frequency_step_var), (self.fmr_cal_power_var, self.stfmr_fmr_power_var)):
            mine.set(theirs.get())

    def _fmr_cal_say(self, line: str) -> None:
        text = self.fmr_cal_text
        text.configure(state="normal")
        text.insert("end", f"{time.strftime('%H:%M:%S')}  {line}\n")
        text.see("end")
        text.configure(state="disabled")
        self.append_log(f"PNA cal: {line}")

    def _fmr_cal_not_running(self) -> None:
        if self.__dict__.get("fmr_cal_running"):
            raise RuntimeError(f"The PNA is being calibrated ({FMR_CAL_TAB_TEXT} tab): wait for it to end or press Stop there")

    def _fmr_if_bandwidth_input(self):
        """The FMR tab's "IF BW Hz" box, read at each start of a scan or a calibration: the PNA's CW set-up sends it
        (fmr_set_if_bandwidth); empty = the PNA keeps its own."""
        variable = self.__dict__.get("stfmr_fmr_if_bandwidth_var")
        text = str(variable.get()).strip() if variable is not None else ""
        try:
            value = float(text) if text else None
        except ValueError:
            raise ValueError(f'IF BW Hz: "{text}" is not a number (empty = the PNA keeps its own IF bandwidth)') from None
        if value is not None and not (math.isfinite(value) and value > 0.0):
            raise ValueError("IF BW Hz must be above 0 (empty = the PNA keeps its own IF bandwidth)")
        self.stfmr_controllers["vna"].if_bandwidth_hz = self.fmr_if_bandwidth_hz = value
        return value

    def _fmr_cal_inputs(self):
        vna = self.stfmr_controllers["vna"]
        if not vna.connected:
            raise RuntimeError("Connect the PNA first (Instrument connections)")
        if self._fmr_page_busy("fmr"):
            raise RuntimeError("An FMR scan is running: calibrate when it has ended")
        self._fmr_if_bandwidth_input()
        frequencies = self._build_stfmr_frequency_points(self.fmr_cal_start_var.get(), self.fmr_cal_stop_var.get(), self.fmr_cal_step_var.get())
        power = float(self.fmr_cal_power_var.get())
        if not math.isfinite(power) or power > min(STFMR_PNA_MAX_POWER_DBM, FMR_ECAL_MAX_POWER_DBM):
            raise ValueError(f"Power dBm must be a number no higher than {min(STFMR_PNA_MAX_POWER_DBM, FMR_ECAL_MAX_POWER_DBM):g} dBm")
        return vna, frequencies, power

    def _fmr_cal_start(self) -> None:
        if self.fmr_cal_running:
            return
        try:
            vna, frequencies, power = self._fmr_cal_inputs()
        except (RuntimeError, ValueError) as error:
            messagebox.showerror(FMR_CAL_TAB_TEXT, str(error), parent=self.root)
            return
        # User, 2026-12-18: "when I click calibrate button, first to choose file folder, then auto save the result after finishing
        # the calibration."  No folder, no calibration; the results are the error terms Check reads, of this run's sets.
        folder = self._fmr_cal_ask_folder("calibration results'")
        if folder is None:
            return
        if not messagebox.askyesno(FMR_CAL_TAB_TEXT, f"Calibrate ports 1 and 2 at {len(frequencies)} frequencies, {frequencies[0] / 1e9:g} to "
                                   f"{frequencies[-1] / 1e9:g} GHz, at {power:g} dBm?\n\nThe ECal module must be on the two cables now; the PNA "
                                   "RF is on during the calibration and off at the end. Calibrations of the same frequencies saved before are replaced; "
                                   f"channel 1's calibration register is overwritten (it is first copied to {FMR_CAL_BACKUP_PREFIX}<date>_<time>).\n\n"
                                   f"At the end the results (error terms) are added to {folder / FMR_CAL_CHECK_FILE}.",
                                   parent=self.root):
            return
        self.fmr_cal_running = True
        self.fmr_cal_stop_event.clear()
        self.fmr_cal_button.configure(state="disabled")
        self.fmr_cal_stop_button.configure(state="normal")
        self.fmr_cal_progress.configure(maximum=len(frequencies), value=0)
        self._fmr_cal_say(f"start: {len(frequencies)} frequencies, {frequencies[0] / 1e9:g} to {frequencies[-1] / 1e9:g} GHz, {power:g} dBm")
        threading.Thread(target=self._fmr_cal_job, args=(vna, list(frequencies), power, folder / FMR_CAL_CHECK_FILE), name="fmr-pna-cal", daemon=True).start()

    def _fmr_cal_stop(self) -> None:
        self.fmr_cal_stop_event.set()
        self.fmr_cal_status_var.set("Stopping after this frequency")

    def _fmr_cal_job(self, vna, frequencies, power, results_path=None) -> None:
        done, names, error = [], [], None
        try:
            backup = fmr_backup_cal_register(vna)
            if backup:
                self.post_ui(lambda: self._fmr_cal_say(f"channel 1's calibration so far kept as {backup}"))
            deleted = fmr_delete_old_cal_sets(vna)
            if deleted:
                self.post_ui(lambda: self._fmr_cal_say(f"deleted on the PNA, saved under the old names: {', '.join(deleted)}"))
            for index, frequency in enumerate(frequencies):
                if self.fmr_cal_stop_event.is_set():
                    break
                self.post_ui(lambda f=frequency, i=index: self.fmr_cal_status_var.set(f"{f / 1e9:g} GHz: ECal running ({i + 1} of {len(frequencies)})"))
                name = fmr_ecal_one_frequency(vna, frequency, power)
                done.append(frequency)
                names.append(name)
                self.post_ui(lambda f=frequency, n=name, k=len(done): (self._fmr_cal_say(f"{f / 1e9:g} GHz calibrated, saved as {n}"), self.fmr_cal_progress.configure(value=k)))
        except BaseException as caught:
            error = caught
        finally:
            try:
                vna.rf_off_read_back()
            except BaseException as caught:
                error = error or caught
            if results_path is not None and names:   # with RF off; a failure here is said in the box and is not the calibration's
                try:
                    lines = fmr_cal_results_saved(vna, names, results_path, time.strftime("%Y-%m-%d %H:%M:%S"))
                except BaseException as caught:
                    lines = [f"the results were not saved: {caught}"]
                self.post_ui(lambda: [self._fmr_cal_say(line) for line in lines])
            self.post_ui(lambda: self._fmr_cal_done(len(done), len(frequencies), error))

    def _fmr_cal_done(self, count: int, total: int, error) -> None:
        self.fmr_cal_running = False
        self.fmr_cal_button.configure(state="normal")
        self.fmr_cal_stop_button.configure(state="disabled")
        if error is not None:
            text = f"failed after {count} of {total}: {error}"
        elif count < total:
            text = f"stopped: {count} of {total} frequencies calibrated"
        else:
            text = f"done: {count} frequencies calibrated; RF off"
        self.fmr_cal_status_var.set(text[0].upper() + text[1:])
        self._fmr_cal_say(text)
        if error is not None:
            messagebox.showerror(FMR_CAL_TAB_TEXT, text, parent=self.root)

    def _fmr_cal_ask_folder(self, whose: str):
        state = self.__dict__
        first = state.get("fmr_cal_check_directory") or state.get("stfmr_fmr_save_directory") or (fmr_cal_check_path().parent if fmr_cal_check_path().parent.is_dir() else None)
        folder = filedialog.askdirectory(parent=self.root, title=f"Select the folder for the {whose} file ({FMR_CAL_CHECK_FILE})", **({"initialdir": str(first)} if first else {}))
        if not folder:
            return None
        self.fmr_cal_check_directory = Path(folder)
        return self.fmr_cal_check_directory

    # ---- the connections panel above the tabs ----
    def _fmr_flow_connections(self, _event=None, force: bool = False) -> None:
        """The rows in as many columns as the window has room for (see fmr_connection_plan), filled top to bottom."""
        state = self.__dict__
        frame = state.get("fmr_connection_rows")
        if frame is None:
            return
        rows = list(frame.winfo_children())
        if not rows:
            return
        gap, narrow_gap = self._ui_px(16, 10), self._ui_px(6, 4)
        hidden = state.setdefault("fmr_connection_hidden", [])
        try:
            first = max(cell.winfo_reqwidth() for row in rows for cell in row.grid_slaves(row=0, column=0))
            for row in rows:
                row.columnconfigure(0, minsize=first)
            shown = [cell for row in rows for cell in row.grid_slaves(row=0, column=5)]
            status = max((cell.winfo_reqwidth() for cell in (*shown, *hidden)), default=0)
            widest = max(row.winfo_reqwidth() for row in rows) + (status if hidden else 0)
            squeeze = min(cell.winfo_reqwidth() for row in rows for cell in row.grid_slaves(row=0, column=1)) // 14
            available = self.fmr_connection_frame.winfo_width() - self._pair_inset(self.fmr_connection_frame)
            columns, compact = fmr_connection_plan(available, widest, status, squeeze + status // 20, squeeze, gap, narrow_gap, len(rows))
            if state.get("fmr_connection_columns") == (columns, len(rows)) and state.get("fmr_connection_compact") == compact and not force:
                return
            self.fmr_connection_columns, self.fmr_connection_compact = (columns, len(rows)), compact
            if compact:
                for cell in shown:
                    cell.grid_remove()
                    hidden.append(cell)
            else:
                supplies = state.get("stfmr_supply_widgets") or {}
                other = (supplies.get("kepco" if self._stfmr_lakeshore_chosen() else "lakeshore") or (None,) * 5)[4]
                for cell in hidden:
                    if cell is not other:
                        cell.grid()
                hidden.clear()
            per_column = -(-len(rows) // columns)
            for index, row in enumerate(rows):
                row.grid_configure(row=index % per_column, column=2 * (index // per_column), padx=0, pady=1, sticky="ew")
                row.columnconfigure(1, weight=1 if compact else 2)
                row.columnconfigure(5, weight=0 if compact else 1)
                row.columnconfigure(6, weight=2000)
            for column in range(FMR_CONNECTION_MAX_COLUMNS):
                used = column < columns
                frame.columnconfigure(2 * column, weight=1 if used else 0, uniform="fmr_rows" if used else "")
                if column:
                    frame.columnconfigure(2 * column - 1, weight=0, minsize=(narrow_gap if compact else gap) if used else 0)
        except (tk.TclError, ValueError, AttributeError):
            return

    def _fmr_scan_beside_the_field_output(self) -> None:
        """The FMR tab's scan settings in the left column, the field output and the LS475 readback under each other in
        the right one (user, 2026-12-10); stacked, scan settings first, where the window is too narrow for both."""
        scan = self.stfmr_fmr_start_button.master.master
        scans, output, gauss = scan.master, self.stfmr_field_output_frame.master, self.stfmr_read_gauss_button.master
        outer = scans.master
        upper = ttk.Frame(outer)
        upper.grid(row=0, column=0, sticky="ew", pady=(0, 4))
        right = ttk.Frame(outer)
        right.columnconfigure(0, weight=1)
        for column in (0, 1):
            upper.columnconfigure(column, weight=1)
        scans.grid(in_=upper, row=0, column=0, sticky="nsew", pady=0)
        right.grid(in_=upper, row=0, column=1, sticky="nsew")
        output.grid(in_=right, row=0, column=0, sticky="nsew", pady=(0, 4))
        gauss.grid(in_=right, row=1, column=0, sticky="nsew", pady=0)
        right.rowconfigure(0, weight=1)
        scans.rowconfigure(0, weight=1)
        scans.lift(upper)
        right.lift(scans)
        output.lift(right)
        gauss.lift(output)
        self.fmr_scan_pair = (upper, scans, right)
        self._arrange_pair_by_width(upper, scans, right, gap=self._ui_px(6, 4), stack_gap=self._ui_px(4, 3))

    def _redraw_stfmr_fmr_plot(self) -> None:
        """Two plots on the FMR tab (user, 2026-12-10: "default two figure for S vs magnetic field: S11 and S21; S22 and
        S12"): what port 1 drives on the left, what port 2 drives on the right."""
        port = self.__dict__.get("stfmr_fmr_port_var")
        pair = FMR_S_PLOTS.get(port.get() if port is not None else "Port 1", FMR_S_PLOTS["Port 1"])
        for canvas, name in zip((self.__dict__.get("stfmr_fmr_canvas"), self.__dict__.get("stfmr_fmr_port2_canvas")), pair):
            if canvas is not None:
                try:
                    canvas.master.configure(text=fmr_s_plot_title(name))
                except (AttributeError, tk.TclError):
                    pass
                self._fmr_draw_s_plot(canvas, (name,) if isinstance(name, str) else name)

    def _fmr_plot_bin_g(self) -> float:
        """The "Plot bin G" box; what is not a number above 0 (empty, 0, a number half typed) = every reading its own point."""
        variable = self.__dict__.get("stfmr_fmr_bin_var")
        try:
            value = float(str(variable.get()).strip()) if variable is not None else FMR_PLOT_DEFAULT_BIN_G
        except ValueError:
            return 0.0
        return value if math.isfinite(value) and value > 0.0 else 0.0

    def _fmr_draw_s_plot(self, canvas, names) -> None:
        try:
            canvas.delete("all")
            width = max(300, int(canvas.winfo_width()))
            height = max(220, int(canvas.winfo_height()))
        except tk.TclError:
            return
        rows = self.stfmr_fmr_rows
        chosen = self.stfmr_fmr_selected or tuple((name for name in STFMR_S_PARAMETERS if self.stfmr_fmr_sparam_vars[name].get()))
        selected = tuple(name for name in chosen if name in names)
        frequencies = sorted({float(row['pna_frequency_hz']) for row in rows})
        powers = list(dict.fromkeys(row.get('pna_power_dbm') for row in rows)) or [None]
        series_count = max(1, len(powers) * len(frequencies) * max(1, len(selected)))
        legend_rows = int(math.ceil(series_count / 4.0))
        left, right = 78, width - 24
        top = min(max(28, 18 + 14 * legend_rows), max(28, height // 3))
        bottom = height - 54
        canvas.create_rectangle(left, top, right, bottom, outline="#4f5963")
        if not rows or not selected:
            waiting = f'{" and ".join(names)} not measured' if rows else 'Shown once an FMR scan starts'
            canvas.create_text((left + right) / 2, (top + bottom) / 2, text=waiting, fill='#66717c')
            canvas.create_text((left + right) / 2, height - 18, text='Measured magnetic field (G)')
            canvas.create_text(18, (top + bottom) / 2, text='S parameter magnitude (dB)', angle=90)
            return
        x_values = [float(row["measured_field_g"]) for row in rows]
        y_values = [float(row[name]) for row in rows for name in selected if math.isfinite(float(row[name]))]
        x_min, x_max, x_ticks, x_step = nice_linear_ticks(min(x_values), max(x_values), target_intervals=6)
        y_min, y_max, y_ticks, y_step = nice_linear_ticks(min(y_values, default=-1.0), max(y_values, default=1.0), target_intervals=6)
        def x_pixel(value: float) -> float:
            return left + (value - x_min) / (x_max - x_min) * (right - left)
        def y_pixel(value: float) -> float:
            return bottom - (value - y_min) / (y_max - y_min) * (bottom - top)
        for tick in x_ticks:
            px = x_pixel(tick)
            canvas.create_line(px, top, px, bottom, fill=THEME_COLORS["plot_grid"])
            canvas.create_text(px, bottom + 16, text=format_nice_tick(tick, x_step))
        for tick in y_ticks:
            py = y_pixel(tick)
            canvas.create_line(left, py, right, py, fill=THEME_COLORS["plot_grid"])
            canvas.create_text(left - 8, py, text=format_nice_tick(tick, y_step), anchor='e')
        palette = ('#0072b2', '#d55e00', '#009e73', '#cc79a7', '#e69f00', '#56b4e9', '#7b3294', '#1b9e77', '#d73027', '#4575b4', '#66a61e', '#e7298a')
        series = [(power_dbm, frequency_hz, name) for power_dbm in powers for frequency_hz in frequencies for name in selected]
        sweeps = {}   # the rows of each (power, frequency), found in one pass: a slow sweep saves ten thousand rows a frequency
        for row in rows:
            sweeps.setdefault((row.get('pna_power_dbm'), float(row["pna_frequency_hz"])), []).append(row)
        for legend_index, (power_dbm, frequency_hz, name) in enumerate(series):
            color = palette[legend_index % len(palette)]
            points = [(x_pixel(float(row["measured_field_g"])), y_pixel(float(row[name]))) for row in sweeps.get((power_dbm, frequency_hz), ()) if math.isfinite(float(row[name]))]
            # A continuous sweep's long series is drawn as one point for each field step of "Plot bin G" (counted from 0 G), the
            # mean field and mean dB of the readings in the step, as small square markers joined by a thin line in the order
            # measured (user, 2026-12-18, of a noisy sweep: "can you use point to show it?", "each field use one point pls.",
            # "fixed field step, default 1 G", then "Use markers connected by lines for real-time plotting."; until that
            # day the line through every reading).  Bin 0 = every reading its own point.  The saved rows are every reading,
            # as before.  A stepped scan and a short sweep keep the line with its round markers.
            dots = len(points) > STFMR_FMR_PLOT_MARKER_POINTS and bool(self.__dict__.get("stfmr_fmr_continuous"))
            flat = [coordinate for point in points for coordinate in point]
            if len(points) >= 2 and not dots:
                canvas.create_line(*flat, fill=color, width=2)
            bin_px, zero_px, steps = self._fmr_plot_bin_g() * (right - left) / (x_max - x_min), x_pixel(0.0), {}
            for index, (px, py) in enumerate(points if dots else ()):
                steps.setdefault(round((px - zero_px) / bin_px) if bin_px > 0.0 else index, []).append((px, py))
            means = [(sum(point[0] for point in step) / len(step), sum(point[1] for point in step) / len(step)) for step in steps.values()]
            if len(means) >= 2:
                canvas.create_line(*[coordinate for point in means for coordinate in point], fill=color, width=1)
            for px, py in means:
                canvas.create_rectangle(px - 1, py - 1, px + 1, py + 1, fill=color, outline=color)
            for px, py in (() if dots else points):
                canvas.create_oval(px - 2.5, py - 2.5, px + 2.5, py + 2.5, fill=color, outline=color)
            legend_columns = max(1, min(4, len(series)))
            legend_row = legend_index // legend_columns
            legend_column = legend_index % legend_columns
            legend_x = left + legend_column * max(115, (right - left) / legend_columns)
            legend_y = 13 + legend_row * 14
            canvas.create_line(legend_x, legend_y, legend_x + 15, legend_y, fill=color, width=2)
            canvas.create_text(legend_x + 19, legend_y, text=f'{name} {frequency_hz / 1000000000.0:g} GHz' + (f' {power_dbm:g} dBm' if len(powers) > 1 and power_dbm is not None else ''), anchor='w', font=('TkDefaultFont', 8))
        canvas.create_rectangle(left, top, right, bottom, outline="#303840")
        canvas.create_text((left + right) / 2, height - 18, text='Measured magnetic field (G)')
        canvas.create_text(18, (top + bottom) / 2, text='S parameter magnitude (dB)', angle=90)

    def _fmr_two_s_plots(self) -> None:
        plot = self.stfmr_fmr_canvas.master
        plots = plot.master
        plot.configure(text=fmr_s_plot_title(FMR_S_PLOTS['Port 1'][0]))
        plot.grid_configure(padx=(0, self._ui_px(3, 2)))
        second = ttk.LabelFrame(plots, text=fmr_s_plot_title(FMR_S_PLOTS['Port 1'][1]), padding=5)
        second.grid(row=0, column=1, sticky="nsew", padx=(self._ui_px(3, 2), 0))
        second.rowconfigure(0, weight=1)
        second.columnconfigure(0, weight=1)
        for column in (0, 1):
            plots.columnconfigure(column, weight=1, uniform="fmr_s_plots")
        self.stfmr_fmr_port2_canvas = tk.Canvas(second, background='white', highlightthickness=1, highlightbackground=THEME_COLORS['plot_border'], height=self._ui_px(300, 220))
        self.stfmr_fmr_port2_canvas.grid(row=0, column=0, sticky="nsew")
        self.stfmr_fmr_port2_canvas.bind('<Configure>', lambda _event: self._redraw_stfmr_fmr_plot(), add='+')

    def _fmr_build_status_strip(self) -> None:
        strip, pad = self.fmr_status_strip, self._ui_px(6, 4)
        self.fmr_status_labels = []
        self.fmr_status_pending = None
        def cell(column: int, source, lamp: bool):
            shown = tk.StringVar(value=FMR_STATUS_LINE_JOIN.join(str(source.get()).splitlines()))
            def changed(*_args) -> None:
                shown.set(FMR_STATUS_LINE_JOIN.join(str(source.get()).splitlines()))
                self._fmr_schedule_status_strip()
            source.trace_add("write", changed)
            indicator = None
            if lamp:
                indicator = create_lamp(strip, kind="status", background=THEME_COLORS["page"])
                indicator[0].grid(row=0, column=column, padx=(2 * pad, 3))
            label = ttk.Label(strip, textvariable=shown, style="Overview.TLabel")
            label.grid(row=0, column=column + 1, padx=(0 if lamp else 2 * pad, 0))
            self.fmr_status_labels.append(label)
            return indicator
        strip.rowconfigure(0, weight=1)
        cell(0, self.stfmr_lockin_field_var, False)
        cell(2, self.stfmr_lockin_voltage_var, False)
        self.stfmr_lockin_reference_indicator = cell(4, self.stfmr_lockin_reference_status_var, True)
        self.stfmr_lockin_overload_indicator = cell(6, self.stfmr_lockin_overload_var, True)
        self.notebook.bind("<Configure>", self._fmr_schedule_status_strip, add="+")
        self.notebook.bind("<<NotebookTabChanged>>", self._fmr_schedule_status_strip, add="+")
        self._fmr_schedule_status_strip()

    def _fmr_schedule_status_strip(self, _event=None) -> None:
        if self.__dict__.get("fmr_status_pending") is None and not self.__dict__.get("closing", False):
            try:
                self.fmr_status_pending = self.root.after_idle(self._fmr_place_status_strip)
            except tk.TclError:
                self.fmr_status_pending = None

    def _fmr_place_status_strip(self) -> None:
        self.fmr_status_pending = None
        strip, notebook = self.fmr_status_strip, self.notebook
        try:
            strip.place_forget()
            if self.__dict__.get("closing", False) or str(notebook.tab(notebook.select(), "text")) != "STFMR":
                return
            def tab_at(x: int, y: int) -> bool:
                return str(notebook.tk.call(str(notebook), "index", f"@{x},{y}")) != ""
            width, height = notebook.winfo_width(), 0
            for y in range(0, 80, 2):
                if tab_at(12, y):
                    height = y + 2
                elif height:
                    break
            if width <= 1 or height < LAMP_SIZE_PX:
                return
            edge = max((x + 4 for x in range(0, width, 4) if tab_at(x, height // 2)), default=0)
            pad = self._ui_px(6, 4)
            overview = self.__dict__.get("connection_overview")
            reserved = (overview.frame.winfo_reqwidth() + 2 * pad) if overview is not None else 0
            room = width - edge - pad - reserved
            if room < 40:
                return
            strip.place(in_=notebook, x=edge + pad, y=0, anchor="nw", height=height, width=min(room, strip.winfo_reqwidth()))
            strip.lift()
        except tk.TclError:
            pass

    def _fmr_page_busy(self, page: str) -> bool:
        """Whether that page ("fmr" or "stfmr") is using the magnet supply or the LS475 now."""
        state = self.__dict__
        if page == "fmr":
            return bool(state.get("stfmr_fmr_running") or state.get("stfmr_frequency_running") or state.get("stfmr_fmr_ending")
                        or state.get("stfmr_magnet_job_pending", 0) > 0 or state.get("stfmr_field_running"))
        return bool(state.get("stfmr_lockin_running") or state.get("stfmr_lockin_starting") or state.get("stfmr_lockin_motor_check_pending")
                    or state.get("stfmr_lockin_motor_busy") or state.get("stfmr_lockin_stage_prompt_open") or state.get("stfmr_lockin_stage_stop_pending")
                    or state.get("stfmr_lockin_magnet_job_pending", 0) > 0 or state.get("stfmr_lockin_field_setting"))

    def _stfmr_magnet_jobs_pending(self) -> bool:
        return self.__dict__.get("stfmr_magnet_job_pending", 0) > 0 or self._fmr_page_busy("stfmr")

    def _stfmr_lockin_magnet_jobs_pending(self) -> bool:
        return self.__dict__.get("stfmr_lockin_magnet_job_pending", 0) > 0 or self._fmr_page_busy("fmr")

    def _fmr_follow_other_page(self, changed: str) -> None:
        """After one page set its buttons: the other page sets its own, once its busy state is seen to have changed."""
        state = self.__dict__
        if state.get("fmr_following") or not hasattr(self, "stfmr_lockin_start_button") or not hasattr(self, "stfmr_fmr_stop_button"):
            return
        busy = self._fmr_page_busy(changed)
        if state.get(f"fmr_seen_busy_{changed}") == busy:
            return
        state[f"fmr_seen_busy_{changed}"] = busy
        self.fmr_following = True
        try:
            if changed == "fmr":
                self._update_stfmr_lockin_ui()
            else:
                self._set_stfmr_scan_busy(self._stfmr_scans_busy())
                if not self._stfmr_lakeshore_chosen():
                    self.read_stfmr_kepco_once()
        finally:
            self.fmr_following = False

    def _fmr_show_magnet_on_shown_page(self, _event=None) -> None:
        """A tab that comes to the front shows the shared supply as it is now (nothing is read from an instrument)."""
        if self.closing or not hasattr(self, "stfmr_lockin_start_button"):
            return
        try:
            self._show_stfmr_lockin_kepco_state()
            if self._stfmr_lakeshore_chosen():
                self._show_stfmr_lakeshore_state()
            else:
                self.read_stfmr_kepco_once()
            self._update_stfmr_lockin_ui()
            self._set_stfmr_scan_busy(self._stfmr_scans_busy())
        except tk.TclError:
            pass

    def _set_stfmr_device_ui(self, key: str, connected: bool) -> None:
        self._set_connection_indicator(f"stfmr_{key}", connected)
        entry, connect_button, disconnect_button = self._stfmr_row(key)
        connect_button.configure(state='disabled' if connected else 'normal')
        disconnect_button.configure(state='normal' if connected else 'disabled')
        entry.configure(state='disabled' if connected else 'normal')
        if key == self._stfmr_magnet_key():
            self.stfmr_apply_output_button.configure(state='normal' if connected else 'disabled')
            self.stfmr_read_output_button.configure(state='normal' if connected else 'disabled')
            self.stfmr_zero_output_button.configure(state='normal' if connected else 'disabled')
        elif key == "gauss":
            self.stfmr_read_gauss_button.configure(state='normal' if connected else 'disabled')
        if hasattr(self, "stfmr_fmr_start_button"):
            fmr_ready = all((self.stfmr_controllers[name].connected for name in (self._stfmr_magnet_key(), 'gauss', 'vna')))
            self.stfmr_fmr_start_button.configure(state='normal' if fmr_ready and (not self.stfmr_fmr_running) and (not self.stfmr_frequency_running) else 'disabled')
            self.stfmr_frequency_start_button.configure(state='normal' if fmr_ready and (not self.stfmr_fmr_running) and (not self.stfmr_frequency_running) else 'disabled')
        # The STFMR page uses the same connection: it is told, and sets its own buttons.
        if key in FMR_SHARED_INSTRUMENTS and hasattr(self, "stfmr_lockin_start_button") and key in self.stfmr_lockin_connection_vars:
            self._set_stfmr_lockin_device_ui(key, connected)

    def _stfmr_magnet_choice_changed(self, _event=None) -> None:
        """The one magnet supply box, for all tabs: KEPCO 4886, LS643 or LS648 (the STFMR page's rules)."""
        variable = self.stfmr_magnet_choice_var
        shown = variable.get()
        choice = shown if shown in STFMR_LOCKIN_MAGNET_CHOICES[1:] else MAGNET_SUPPLY_KEPCO
        previous = self.__dict__.get("stfmr_magnet_choice", MAGNET_SUPPLY_KEPCO)
        if choice == previous:
            return
        lakeshore = self.stfmr_controllers["lakeshore"]
        model = LAKESHORE_MAGNET_MODELS["648" if choice == "LS648" else "643"]
        swap = choice != MAGNET_SUPPLY_KEPCO and lakeshore.short_label != model["short"]
        problem = None
        if self.closing or self.stfmr_closed or self.stfmr_lockin_closed or self._fmr_page_busy("fmr") or self._fmr_page_busy("stfmr"):
            problem = "The magnet supply is in use: it can be changed once FMR and STFMR are idle"
        elif self._stfmr_supply().output_on:
            problem = f'The {self._stfmr_supply_label()} output is on (or not confirmed at zero): zero it first (Zero / OFF), then change the magnet supply'
        elif swap and lakeshore.output_on:
            problem = f"The {lakeshore.short_label} was left with its output not confirmed at zero: choose {lakeshore.short_label}, connect and zero it (Zero / OFF), then choose {model['short']}"
        elif swap and (lakeshore.connected or self.stfmr_device_connection_vars['lakeshore'].get() in ('Connecting…', 'Disconnecting…')):
            problem = f"The {lakeshore.short_label} is still connected: choose {lakeshore.short_label}, Disconnect it, then choose {model['short']}"
        if problem is not None:
            variable.set(STFMR_LOCKIN_MAGNET_CHOICES[0] if previous == MAGNET_SUPPLY_KEPCO else previous)
            self.stfmr_lockin_magnet_choice_var.set(variable.get())
            messagebox.showerror("Magnet supply", problem, parent=self.root)
            return
        if swap:
            self._stfmr_lockin_swap_lakeshore("648" if choice == "LS648" else "643")
        self.stfmr_magnet_choice = self.stfmr_lockin_magnet_choice = choice
        self.stfmr_lockin_magnet_choice_var.set(shown)
        self.thread_log(f"Magnet supply: {choice}")
        self._stfmr_show_magnet_choice()
        self._stfmr_lockin_show_magnet_choice()
        self._update_stfmr_lockin_ui()
        self._fmr_flow_connections(force=True)

    def _stfmr_lockin_magnet_choice_changed(self, _event=None) -> None:
        self.stfmr_magnet_choice_var.set(self.stfmr_lockin_magnet_choice_var.get())
        self._stfmr_magnet_choice_changed()

    def _stfmr_lockin_swap_lakeshore(self, model: str) -> None:
        old = self.stfmr_controllers["lakeshore"]
        addresses = self.__dict__.setdefault('stfmr_lockin_lakeshore_resources', {key: info['resource'] for key, info in LAKESHORE_MAGNET_MODELS.items()})
        variable = self.stfmr_resource_vars["lakeshore"]
        addresses[old.model] = variable.get().strip()
        self.stfmr_controllers["lakeshore"] = self.stfmr_lockin_controllers["lakeshore"] = LakeShoreMagnetSupplyController(self.thread_log, model, owner_scope="FMR")
        variable.set(addresses.get(model) or LAKESHORE_MAGNET_MODELS[model]["resource"])
        if self._stfmr_row("lakeshore")[1] is not None:
            self._set_stfmr_device_ui("lakeshore", False)

    def request_close(self) -> None:
        if self.closing:
            return
        confirmed = messagebox.askyesno(
            "Close the FMR program",
            "Exit the FMR / STFMR control program?\n\n"
            "The program will stop a running scan, zero the magnet supply and switch its output off, switch the "
            "RF source off and disconnect the instruments.\n\n"
            "After exiting, still confirm every instrument output and power supply is in a safe state.",
            icon="warning",
            parent=self.root,
        )
        if not confirmed:
            return
        self.closing = True
        for name in ("stfmr_fmr_stop_event", "stfmr_frequency_stop_event", "stfmr_lockin_stop_event",
                     "stfmr_field_stop_event", "stfmr_lockin_field_stop_event"):
            event = self.__dict__.get(name)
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
        threading.Thread(target=close_everything, name="fmr-safe-shutdown", daemon=True).start()

    def _show_stfmr_magnet_temperature(self, lockin: bool = False) -> None:
        state = self.__dict__
        variable = state.get("stfmr_lockin_magnet_temperature_var" if lockin else "stfmr_magnet_temperature_var")
        if variable is None:
            return
        label = state.get("stfmr_lockin_magnet_temperature_label" if lockin else "stfmr_magnet_temperature_label")
        controller = (state.get("stfmr_lockin_controllers" if lockin else "stfmr_controllers") or {}).get("lakeshore")
        chosen = self._stfmr_lockin_lakeshore_chosen() if lockin else self._stfmr_lakeshore_chosen()
        level = lakeshore_temperature_show(variable, label, controller, chosen)
        shown = "stfmr_lockin_magnet_temperature_level" if lockin else "stfmr_magnet_temperature_level"
        if level != state.get(shown):
            state[shown] = level
            if level in ("high", "fault"):
                self.thread_log(("STFMR " if lockin else "FMR ") + lakeshore_temperature_warning(controller.short_label, level))

    def start_stfmr_fmr_scan(self) -> None:
        if self._stfmr_scans_busy() or self._stfmr_magnet_jobs_pending():
            return
        try:
            rate = self._stfmr_fmr_sweep_rate()
        except ValueError as error:
            messagebox.showerror("STFMR FMR", str(error), parent=self.root)
            return
        self.stfmr_fmr_continuous, self.stfmr_fmr_planned_points = None, 0
        if rate > 0.0:
            self._start_stfmr_fmr_continuous_scan(rate)
        else:
            self._start_stfmr_fmr_stepped_scan()

    def _stfmr_fmr_port_box(self, parent, column: int) -> None:
        ttk.Label(parent, text="Output port:").grid(row=0, column=column, sticky="e", padx=(14, 2))
        box = ttk.Combobox(parent, textvariable=self.stfmr_fmr_port_var, values=STFMR_FMR_PORT_CHOICES, state="readonly", width=10)
        box.grid(row=0, column=column + 1, sticky="w")
        box.bind("<<ComboboxSelected>>", self._stfmr_fmr_port_changed, add="+")

    def _stfmr_fmr_port_changed(self, _event=None) -> None:
        wanted = STFMR_FMR_PORT_PARAMETERS.get(self.stfmr_fmr_port_var.get())
        if wanted is None:
            return
        for name, variable in self.stfmr_fmr_sparam_vars.items():
            variable.set(name in wanted)
        self._redraw_stfmr_fmr_plot()

    def _stfmr_fmr_powers(self, start_dbm: float) -> tuple[float, ...]:
        """The scan's PNA powers: from P start (as _stfmr_fmr_inputs read it) to P stop in P step; P start alone on a page without those two boxes."""
        state = self.__dict__
        stop, step = state.get("stfmr_fmr_power_stop_var"), state.get("stfmr_fmr_power_step_var")
        if stop is None or step is None:
            return (float(start_dbm),)
        return fmr_power_levels(start_dbm, stop.get(), step.get())

    def _stfmr_fmr_power_settings(self, powers) -> dict:
        """For the run's settings: the powers, beside pna_power_dbm (P start), and what was typed."""
        state = self.__dict__
        typed = {key: str(state[name].get()).strip() for key, name in (("pna_power_stop_dbm", "stfmr_fmr_power_stop_var"), ("pna_power_step_db", "stfmr_fmr_power_step_var"))
                 if state.get(name) is not None}
        return dict(pna_powers_dbm=[float(power) for power in powers], **typed)

    def _stfmr_fmr_pass_power(self) -> float:
        """The power of the field sweep about to start (the scan's one power when it has no list)."""
        powers, index = self.__dict__.get("stfmr_fmr_powers") or (), self.stfmr_fmr_frequency_index
        return float(powers[index]) if len(powers) == len(self.stfmr_fmr_frequencies) and index < len(powers) else self.stfmr_fmr_power_dbm

    def _stfmr_frequency_point_power(self) -> float:
        """The power of the fixed-field sweep's point about to be measured (the scan's one power when it has no list)."""
        powers, index = self.__dict__.get("stfmr_frequency_powers") or (), self.stfmr_frequency_index
        return float(powers[index]) if len(powers) == len(self.stfmr_frequency_points) and index < len(powers) else self.stfmr_fmr_power_dbm

    def _stfmr_fmr_sweep_rate(self) -> float:
        variable = self.__dict__.get("stfmr_fmr_sweep_rate_var")
        if variable is None or not self._stfmr_lakeshore_chosen():
            return 0.0
        text = str(variable.get()).strip()
        try:
            rate = float(text or "0")
        except ValueError:
            raise ValueError(f'Sweep A/s: "{text}" is not a number (0 = the stepped scan)') from None
        if rate == 0.0:
            return 0.0
        try:
            return self.stfmr_controllers["lakeshore"].check_rate(rate)
        except ValueError as error:
            raise ValueError(f"Sweep A/s (0 = the stepped scan): {error}") from None

    def _start_stfmr_fmr_continuous_scan(self, sweep_rate: float) -> None:
        try:
            selected, frequencies, power_dbm, currents, limit, _settle, _acquire = self._stfmr_fmr_inputs()
            powers = self._stfmr_fmr_powers(power_dbm)
            start_a, end_a = currents[0], currents[-1]
            supply = self._stfmr_supply()
            port_variable = self.__dict__.get("stfmr_fmr_port_var")
            port_passes = fmr_port_passes(selected, port_variable.get() if port_variable is not None else "")
            name, travel_rate, count = self._stfmr_supply_label(), supply.rate_a_s, len(powers) * len(frequencies) * len(port_passes)   # count: the field sweeps
            sweep_s = abs(end_a - start_a) / sweep_rate
            planned = count * max(1, int(round(sweep_s / STFMR_FMR_CONTINUOUS_POINT_S)))
            if start_a == end_a:
                raise ValueError("Start A and Stop A are the same: there is no field sweep to make")
            if planned > STFMR_FMR_CONTINUOUS_MAX_POINTS:
                raise ValueError(f"At {sweep_rate:g} A/s the sweep takes {count * sweep_s:.0f} s and about {planned} readings, more than "
                                 f"{STFMR_FMR_CONTINUOUS_MAX_POINTS}: raise Sweep A/s or narrow Start A to Stop A")
        except BaseException as error:
            messagebox.showerror("STFMR FMR", str(error), parent=self.root)
            return
        # The sweeps alternate in direction (user, 2026-12-18: "first frequency from -20A to 20A then next frequency 20A to
        # -20A. it will save many times"): no ramp back to Start A between two frequencies; the last sweep ends at
        # Stop A when the sweeps are odd in number, at Start A when even.
        travel_s = (abs(start_a) + abs(end_a if count % 2 else start_a)) / travel_rate
        estimated = count * (sweep_s + STFMR_FMR_CONTINUOUS_OVERHEAD_S) + travel_s
        if not self._ask_scan_start("Start STFMR FMR scan", f"PNA: {frequencies[0] / 1e9:g} → "
                f"{frequencies[-1] / 1e9:g} GHz, {len(frequencies)} frequencies\n"
                f"{fmr_power_text(powers)}\n"
                f"Current: {start_a:g} → {end_a:g} A in one continuous ramp at {sweep_rate:g} A/s for each frequency "
                f"({sweep_s:.0f} s), the next frequency back from {end_a:g} to {start_a:g} A and so on in turn; "
                f"the {name} goes to {start_a:g} A, and to 0 A at the end, at {travel_rate:g} A/s\n"
                f"S-parameters: {', '.join(selected)}\n"
                + (f"Output port 1+2: each frequency is swept twice, first with port 1 driving ({', '.join(port_passes[0])}), then with port 2 ({', '.join(port_passes[1])})\n" if len(port_passes) > 1 else "")
                + f"During the ramp the PNA sweeps freely and its dB and Re, Im and the 475 are read about "
                f"{1.0 / STFMR_FMR_CONTINUOUS_POINT_S:.0f} times a second (about {planned} readings); Step A, Settle s "
                f"and Acquire s are not used\nEstimated at least: {estimated:.1f} s"
                f"\n\nAt the end (completed, stopped or failed) the {name} is ramped to 0 A and the PNA RF switched "
                "off. The run folder and file name are asked next.", f'at least {self._format_scan_duration(estimated)}', parent=self.root):
            return
        settings = self._stfmr_fmr_settings(
            "fmr", selected, frequencies, power_dbm, limit, **self._stfmr_fmr_power_settings(powers), sweep="continuous", sweep_direction="alternating", sweep_s_parameters=[list(part) for part in port_passes], current_start_a=start_a, current_stop_a=end_a,
            sweep_rate_a_s=sweep_rate, travel_rate_a_s=travel_rate, read_wait_s=STFMR_FMR_CONTINUOUS_WAIT_S,
            gauss475_dc_resolution_in_sweep=GAUSS475_FAST_DC_RESOLUTION, gauss475_time_constant_s=GAUSS475_FAST_TIME_CONSTANT_S,
            level_db="20 log10 |S| of the Re, Im read (CALC1:DATA? SDATA)",
            total_points=planned, estimated_s=estimated, magnet_supply=self._stfmr_magnet_settings(supply, travel_s + count * sweep_s),
        )
        if self._begin_stfmr_fmr_run("fmr", settings) is None:
            return
        self.stfmr_fmr_rows.clear()
        self.stfmr_fmr_selected = selected
        self.stfmr_fmr_power_dbm = power_dbm
        self.stfmr_fmr_actual_power_by_port.clear()
        # One entry for each field sweep: with "Port 1+2" every (power, frequency) twice, port 1's sweep then port 2's.
        passes = [(frequency, power, part) for frequency, power in zip(*fmr_power_passes(powers, frequencies)) for part in port_passes]
        self.stfmr_fmr_frequencies, self.stfmr_fmr_powers, self.stfmr_fmr_pass_selected = [item[0] for item in passes], [item[1] for item in passes], [item[2] for item in passes]
        self.stfmr_fmr_currents = [start_a, end_a]
        self.stfmr_fmr_voltage_limit_v = limit
        self.stfmr_fmr_settle_s = self.stfmr_fmr_acquire_s = 0.0
        self.stfmr_fmr_index = self.stfmr_fmr_frequency_index = self.stfmr_fmr_current_index = 0
        self.stfmr_fmr_field_settle_samples.clear()
        self.stfmr_fmr_field_settle_target_g = None
        self.stfmr_fmr_started = time.monotonic()
        self.stfmr_scan_supply_label, self.stfmr_scan_supply_name = name, supply.name
        supply.lakeshore_controller.clear_stop_request()
        # estimated_s: the whole scan's time, for the status line's time left (user, 2026-12-10: "add the remain time here
        # and update it in situ pls"); after each finished sweep it is worked out again from the time the sweeps really took.
        self.stfmr_fmr_continuous = dict(rate_a_s=sweep_rate, pending=queue.SimpleQueue(), error=None, after_id=None, estimated_s=estimated)
        self.stfmr_fmr_planned_points = planned
        self.stfmr_fmr_running = True
        self.stfmr_fmr_stop_event.clear()
        self.stfmr_fmr_save_button.configure(state="disabled")
        self._set_stfmr_progress(self.stfmr_fmr_progress, 0, planned)
        self._set_stfmr_scan_busy(True)
        self._redraw_stfmr_fmr_plot()
        self.stfmr_fmr_status_var.set(f"Continuous sweep, about {planned} readings; estimated at least {estimated:.1f} s")
        try:
            self._stfmr_fmr_scan_log("fmr", "scan_started", total_points=planned, sweep="continuous")
        except BaseException as error:
            self._finish_stfmr_fmr_scan(error=error)
            return
        self._stfmr_fmr_continuous_next()

    def _stfmr_fmr_continuous_next(self) -> None:
        if not self.stfmr_fmr_running:
            return
        if self.stfmr_fmr_stop_event.is_set():
            self._finish_stfmr_fmr_scan(stopped=True)
            return
        if self.stfmr_fmr_frequency_index >= len(self.stfmr_fmr_frequencies):
            self._finish_stfmr_fmr_scan()
            return
        frequency_hz = self.stfmr_fmr_frequencies[self.stfmr_fmr_frequency_index]
        self.stfmr_fmr_power_dbm = self._stfmr_fmr_pass_power()   # every reading of the last sweep is saved by now (_stfmr_fmr_continuous_done)
        parts = self.__dict__.get("stfmr_fmr_pass_selected") or ()
        selected = parts[self.stfmr_fmr_frequency_index] if len(parts) == len(self.stfmr_fmr_frequencies) else self.stfmr_fmr_selected
        self.stfmr_fmr_continuous["s_parameters"] = selected
        self.stfmr_fmr_status_var.set(f"{frequency_hz / 1e9:g} GHz: configuring the PNA")
        backward = bool(self.stfmr_fmr_frequency_index % 2)   # every second sweep runs back from Stop A to Start A
        self.stfmr_fmr_continuous["to_a"] = self.stfmr_fmr_currents[0 if backward else -1]
        self._stfmr_fmr_continuous_timer()
        try:
            future = self.stfmr_executor.submit(self._stfmr_fmr_continuous_job, frequency_hz, backward, selected)
        except BaseException as error:
            self._stfmr_fmr_continuous_timer(cancel=True)
            self._finish_stfmr_fmr_scan(error=error)
            return
        self.stfmr_fmr_future = future
        future.add_done_callback(lambda _future: self.post_ui(lambda: self._stfmr_fmr_continuous_done(future, frequency_hz)))

    def _stfmr_fmr_continuous_job(self, frequency_hz: float, backward: bool = False, selected=None) -> dict[str, object]:
        state, stop_event, controllers = self.stfmr_fmr_continuous, self.stfmr_fmr_stop_event, self.stfmr_controllers
        vna, gauss, selected = controllers["vna"], controllers["gauss"], selected or self.stfmr_fmr_selected   # "Port 1+2": this sweep's port alone
        start_a, end_a = reversed(self.stfmr_fmr_currents) if backward else self.stfmr_fmr_currents   # every second sweep runs back
        label, name = f"{frequency_hz / 1e9:g} GHz", self.stfmr_scan_supply_label

        def say(text: str) -> None:
            self.post_ui(lambda: self.stfmr_fmr_status_var.set(text) if self.stfmr_fmr_running else None)
        powers = dict(vna.configure_cw(frequency_hz, selected, self.stfmr_fmr_power_dbm))
        travel = self._stfmr_supply(stop_event)
        sweep = self._stfmr_supply(stop_event)
        sweep.rate_a_s = state["rate_a_s"]
        lakeshore = sweep.lakeshore_controller
        done, failed, left = threading.Event(), [], []

        def one():
            values = vna.read_continuous(selected)
            field = gauss.read_field_fast()
            return time.monotonic(), frequency_hz, powers, getattr(lakeshore, "current_a", math.nan), field, values

        def reading() -> None:
            try:
                stfmr_fmr_read_while_ramping(one, done, state["pending"].put, STFMR_FMR_CONTINUOUS_WAIT_S)
                gauss.read_field_fast(check_unit=True)
            except BaseException as error:
                failed.append(error)
                if not left:
                    lakeshore.request_stop()
        reader = threading.Thread(target=reading, name="stfmr-fmr-continuous", daemon=True)
        try:
            # The 475 for the sweep (above GAUSS475_FAST_DC_RESOLUTION), set before the ramp to the start so that its filter has settled.
            note = gauss.begin_fast_reading()
            if note:
                self.thread_log(f"FMR continuous sweep, {label}: Lake Shore 475 {note}")
            say(f"{label}: ramping the {name} to the start, {start_a:+g} A")
            travel.step(start_a)
            pna = vna.start_continuous(selected)
            pna["cal_set"] = vna.__dict__.get("cal_set", "")   # the PNA cal tab's calibration of this frequency, if any
            # With a 2-port calibration on the PNA sweeps forward and reverse before a trace is new: twice the sweep time.
            if pna["sweep_time_s"] * (2 if pna["cal_set"] else 1) > STFMR_FMR_CONTINUOUS_POINT_S:
                self.thread_log(f"FMR continuous sweep, {label}: one PNA sweep takes {pna['sweep_time_s']:g} s (IF bandwidth {pna['if_bandwidth_hz']:g} Hz), longer than "
                                f"the {STFMR_FMR_CONTINUOUS_POINT_S:g} s between two readings: readings will repeat; raise the PNA's IF bandwidth")
            say(f"{label}: sweeping the {name} to {end_a:+g} A at {state['rate_a_s']:g} A/s")
            reader.start()
            try:
                with lakeshore.lock:
                    try:
                        sweep.step(end_a)
                    finally:
                        lakeshore.program_rate_a_s = travel.rate_a_s
            finally:
                done.set()
                reader.join(STFMR_FMR_CONTINUOUS_JOIN_S)
                if reader.is_alive():
                    left.append(True)
        except LakeShoreRampStopped:
            if failed and not stop_event.is_set():
                raise failed[0] from None
            raise
        finally:
            try:
                vna.hold()
            except BaseException as error:
                self.thread_log(f"FMR continuous sweep: the PNA was not put on hold: {error}")
            try:
                gauss.end_fast_reading()
            except BaseException as error:
                self.thread_log(f"FMR continuous sweep: the Lake Shore 475's reading mode was NOT set back ({error}): check its resolution on the front panel")
        if left:
            raise RuntimeError(f"the PNA / 475 readings did not end within {STFMR_FMR_CONTINUOUS_JOIN_S:g} s of the ramp's end")
        if failed:
            raise failed[0]
        return dict(powers=powers, pna=pna, ramp=dict(lakeshore.last_ramp))

    def _stfmr_fmr_continuous_timer(self, cancel: bool = False) -> None:
        state = self.stfmr_fmr_continuous
        if state["after_id"] is not None:
            try:
                self.root.after_cancel(state["after_id"])
            except tk.TclError:
                pass
            state["after_id"] = None
        if not cancel:
            state["after_id"] = self.root.after(STFMR_FMR_CONTINUOUS_DRAIN_MS, self._stfmr_fmr_continuous_tick)

    def _stfmr_fmr_continuous_tick(self) -> None:
        state = self.__dict__.get("stfmr_fmr_continuous")
        if not state:
            return
        state["after_id"] = None
        if not self.stfmr_fmr_running:
            return
        try:
            self._stfmr_fmr_continuous_drain()
        finally:
            self._stfmr_fmr_continuous_timer()

    def _stfmr_fmr_continuous_drain(self, redraw: bool = False, everything: bool = False) -> None:
        state = self.stfmr_fmr_continuous
        if state["error"] is not None:
            return
        try:
            row, until = None, time.monotonic() + STFMR_FMR_CONTINUOUS_DRAIN_BUDGET_S
            while everything or row is None or time.monotonic() < until:
                try:
                    stamp, frequency_hz, powers, current_a, field, values = state["pending"].get_nowait()
                except queue.Empty:
                    break
                row = {
                    "index": len(self.stfmr_fmr_rows) + 1, "elapsed_s": stamp - self.stfmr_fmr_started,
                    "current_setpoint_a": state.get("to_a", self.stfmr_fmr_currents[-1]), "pna_frequency_hz": frequency_hz,
                    "pna_power_dbm": self.stfmr_fmr_power_dbm,
                    "pna_actual_power_dbm": ";".join(f"port{port}={actual:g}" for port, actual in sorted(powers.items())),
                    "field_raw": float(field["field"]), "field_raw_unit": str(field["unit"]),
                    "measured_field_g": STFMRGauss475Controller.value_in_gauss(field),
                    **{key: float(values[key][0]) if key in values else math.nan for key in STFMR_S_PARAMETERS},
                    "magnet_supply": self.stfmr_scan_supply_name,
                    "magnet_measured_current_a": current_a if isinstance(current_a, (int, float)) and math.isfinite(current_a) else "",
                    "acquire_s": 0.0, "pna_reading_count": 1,
                    **{f"{key}_{part}": float(values[key][index]) if key in values else math.nan
                       for key in STFMR_S_PARAMETERS for index, part in ((1, "re"), (2, "im"))},
                }
                self.stfmr_fmr_recorder.append_row(row)
                self.stfmr_fmr_rows.append(row)
            if row is None:
                return
            count = self.stfmr_fmr_index = len(self.stfmr_fmr_rows)
            self._set_stfmr_progress(self.stfmr_fmr_progress, round(1000 * self._stfmr_fmr_continuous_progress(row)), 1000)
            self.stfmr_gauss_field_var.set(f"{row['field_raw']:+.8g} {row['field_raw_unit']}")
            left = state.get("estimated_s")
            # "readings" for "readings saved" with the time: the line stays within the status label's 48 characters.
            self.stfmr_fmr_status_var.set(f"{row['pna_frequency_hz'] / 1e9:g} GHz: {row['measured_field_g']:+.6g} G; {count} readings"
                                          + (" saved" if left is None else f"; {self._format_scan_duration(max(0.0, left - (time.monotonic() - self.stfmr_fmr_started)))} left"))
            began = time.monotonic()
            if redraw or began >= state.get("redraw_after", began):
                self._redraw_stfmr_fmr_plot()
                state["redraw_after"] = time.monotonic() + STFMR_FMR_PLOT_REST_FACTOR * (time.monotonic() - began)
        except BaseException as error:
            state["error"] = error
            self.stfmr_controllers["lakeshore"].request_stop()

    def _stfmr_fmr_continuous_progress(self, row) -> float:
        """How far the scan is, 0 to 1: the sweeps done and how far the supply is along this one.  Until 2026-12-18 the bar
        was the readings saved over the readings expected at 25 a second; the PNA at IF bandwidth 100 Hz with two
        S-parameters gives about 13, so the bar ended a scan near its middle (user's screenshot: "50 s left" at a third)."""
        state, currents = self.stfmr_fmr_continuous, self.__dict__.get("stfmr_fmr_currents") or [0.0]
        sweeps, done = max(1, len(self.__dict__.get("stfmr_fmr_frequencies") or ())), self.__dict__.get("stfmr_fmr_frequency_index", 0)
        span, current, along = abs(currents[-1] - currents[0]), row.get("magnet_measured_current_a"), state.get("along", 0.0)
        if state.get("along_sweep") != done:
            along = 0.0
        if span > 0.0 and isinstance(current, (int, float)):
            along = max(along, min(1.0, 1.0 - abs(state.get("to_a", currents[-1]) - current) / span))   # never back within a sweep
        state["along"], state["along_sweep"] = along, done
        return min(1.0, (done + along) / sweeps)

    def _stfmr_fmr_continuous_done(self, future, frequency_hz: float) -> None:
        self.stfmr_fmr_future = None
        state = self.__dict__.get("stfmr_fmr_continuous")
        if not self.stfmr_fmr_running or not state:
            return
        try:
            self._stfmr_fmr_continuous_timer(cancel=True)
            self._stfmr_fmr_continuous_drain(redraw=True, everything=True)
            if state["error"] is not None:
                raise state["error"]
            if self.stfmr_fmr_stop_event.is_set():
                raise LakeShoreRampStopped("Stop requested")
            result = future.result()
            self.stfmr_fmr_actual_power_by_port = dict(result["powers"])
            self._stfmr_fmr_scan_log(
                "fmr", "sweep_saved", frequency_hz=frequency_hz, power_dbm=self.stfmr_fmr_power_dbm, frequency_index=self.stfmr_fmr_frequency_index + 1,
                current_to_a=state.get("to_a", self.stfmr_fmr_currents[-1]), s_parameters=list(state.get("s_parameters") or self.stfmr_fmr_selected),
                points_saved=len(self.stfmr_fmr_rows), pna=result["pna"], ramp=result["ramp"],
                actual_power_dbm={str(port): actual for port, actual in self.stfmr_fmr_actual_power_by_port.items()})
            self._show_stfmr_lakeshore_state()
        except LakeShoreRampStopped:
            self._finish_stfmr_fmr_scan(stopped=True)
            return
        except BaseException as error:
            self._finish_stfmr_fmr_scan(error=error)
            return
        self.stfmr_fmr_frequency_index += 1
        if state.get("estimated_s") is not None:
            state["estimated_s"] = (time.monotonic() - self.stfmr_fmr_started) * len(self.stfmr_fmr_frequencies) / self.stfmr_fmr_frequency_index
        self._stfmr_fmr_continuous_next()

    # ---- The STFMR page's continuous field sweep (what it is and why: above STFMR_LOCKIN_CONTINUOUS_SETTLE_TAUS) ----
    def _stfmr_lockin_sweep_rate(self) -> float:
        """Sweep A/s; 0 = the stepped scan (also with the 4886 chosen, and on a page that has no such box)."""
        variable = self.__dict__.get("stfmr_lockin_sweep_rate_var")
        if variable is None or not self._stfmr_lockin_lakeshore_chosen():
            return 0.0
        text = str(variable.get()).strip()
        try:
            rate = float(text or "0")
        except ValueError:
            raise ValueError(f'Sweep A/s: "{text}" is not a number (0 = the stepped scan)') from None
        if rate == 0.0:
            return 0.0
        try:
            return self.stfmr_lockin_controllers["lakeshore"].check_rate(rate)
        except ValueError as error:
            raise ValueError(f"Sweep A/s (0 = the stepped scan): {error}") from None

    def _stfmr_lockin_continuous_plan(self, points, frequencies_ghz, powers_dbm, modulation_frequencies_hz, angles_deg, meter, settle_s,
                                      sr830_time_constant_code, mfli_timeconstant_s):
        """The sweep's numbers from the page's boxes, or None for the stepped scan."""
        rate = self._stfmr_lockin_sweep_rate()
        if rate <= 0.0:
            return None
        per_loop = max(int(self.stfmr_lockin_points_per_loop), 1)
        start_a, end_a, loops = float(points[0]), float(points[per_loop - 1]), max(len(points) // per_loop, 1)
        if start_a == end_a:
            raise ValueError("Sweep A/s is above 0, and Start A and Stop A are the same: there is no field sweep to make (Sweep A/s 0 = the stepped scan)")
        taus = ([SR830_TIME_CONSTANTS_S[int(sr830_time_constant_code)]] if meter in ("SR830", "MFLI + SR830") else []) \
            + ([float(mfli_timeconstant_s)] if meter in ("MFLI", "MFLI + SR830") else [])
        tau = max(taus)
        start_settle_s = max(float(settle_s), STFMR_LOCKIN_CONTINUOUS_SETTLE_TAUS * tau)
        passes = max(len(angles_deg), 1) * len(modulation_frequencies_hz) * len(powers_dbm) * len(frequencies_ghz)
        sweep_s, point_s = abs(end_a - start_a) / rate, STFMR_LOCKIN_CONTINUOUS_POINT_S[meter]
        planned = passes * loops * max(1, int(round(sweep_s / point_s)))
        if planned > STFMR_LOCKIN_CONTINUOUS_MAX_POINTS:
            raise ValueError(f"At {rate:g} A/s the {passes * loops} ramps take {passes * loops * sweep_s:.0f} s and about {planned} readings, more than "
                             f"{STFMR_LOCKIN_CONTINUOUS_MAX_POINTS}: raise Sweep A/s, narrow Start A to Stop A or measure fewer frequencies")
        travel_rate = self._stfmr_lockin_supply().rate_a_s
        last_a = end_a if loops % 2 else start_a
        travel_s = passes * (lakeshore_scan_ramp_seconds([0.0, start_a], travel_rate) + lakeshore_scan_ramp_seconds([last_a, 0.0], travel_rate))
        sweeps_s = passes * loops * sweep_s
        return dict(meter=meter, rate_a_s=rate, travel_rate_a_s=travel_rate, start_a=start_a, end_a=end_a, loops=loops, passes=passes, tau_s=tau,
                    start_settle_s=start_settle_s, lag_s=STFMR_LOCKIN_CONTINUOUS_LAG_TAUS * tau, sweep_s=sweep_s, point_s=point_s, planned=planned,
                    rows=planned * (2 if meter == "MFLI + SR830" else 1), ramp_s=travel_s + sweeps_s,
                    estimate_s=sweeps_s + travel_s + passes * loops * (start_settle_s + STFMR_LOCKIN_CONTINUOUS_OVERHEAD_S))

    def _stfmr_lockin_continuous_question(self, plan, head, estimate, move_s, name) -> str:
        return (head + f"Current: {plan['start_a']:g} → {plan['end_a']:g} A in one continuous ramp at {plan['rate_a_s']:g} A/s ({plan['sweep_s']:.0f} s), "
                + (f"{plan['loops']} ramps for each frequency, alternating direction" if plan["loops"] > 1 else "one ramp for each frequency")
                + f"; the {name} goes to {plan['start_a']:g} A, and to 0 A after each frequency, at {plan['travel_rate_a_s']:g} A/s\n"
                + f"During a ramp the 475 and the {plan['meter']} are read about every {plan['point_s']:g} s (about {plan['rows']} rows saved); Step A and "
                + f"Acquire s are not used\nBefore each ramp the lock-in settles {plan['start_settle_s']:g} s (Settle s, or "
                + f"{STFMR_LOCKIN_CONTINUOUS_SETTLE_TAUS:g} × TC); its output follows the field about {plan['lag_s']:g} s late "
                + f"({plan['lag_s'] * plan['rate_a_s']:.3g} A), the 475's field reading about {GAUSS475_FAST_TIME_CONSTANT_S:g} s\nEstimated at least {estimate:.1f} s"
                + (f" (with {move_s:.0f} s of stage moves at {NEWMARK_SPEED_DEG_S:g}°/s)" if move_s is not None else "")
                + f".\nAt the end (completed, stopped or failed) the {name} is zeroed and the SMB100A RF switched off. The run folder and file name are "
                + "asked next.\n" + (f"Start now, turn the stage and enable the {name} and SMB100A outputs?" if move_s is not None
                                     else f"Start now and enable the {name} and SMB100A outputs?"))

    @staticmethod
    def _stfmr_lockin_continuous_warning(plan) -> str:
        """For the start window: the lock-in's lag, when it is more than the time between two readings (the curve is then
        shifted by more than one of its own points)."""
        if not plan or plan["lag_s"] <= plan["point_s"]:
            return ""
        return (f"Lock-in TC {plan['tau_s']:g} s with Sweep {plan['rate_a_s']:g} A/s: the signal follows the field about {plan['lag_s']:g} s late "
                f"({plan['lag_s'] * plan['rate_a_s']:.3g} A, more than one reading), so lines are shifted and widened. A shorter TC or a lower "
                "Sweep A/s avoids it.")

    @staticmethod
    def _stfmr_lockin_continuous_settings(settings, plan) -> None:
        """The run log's settings of a sweep (the keys of the stepped scan that mean something else here are set to what they are here)."""
        if not plan:
            return
        settings.update(
            sweep="continuous", sweep_rate_a_s=plan["rate_a_s"], travel_rate_a_s=plan["travel_rate_a_s"], loops_alternate_direction=True,
            current_step_a=None, points_per_loop=None, acquire_s=0.0, effective_settle_s=plan["start_settle_s"], start_settle_s=plan["start_settle_s"],
            discard_first_points_per_frequency=0, expected_saved_points=plan["rows"], read_interval_s=STFMR_LOCKIN_SAMPLE_INTERVAL_S,
            lockin_lag_s=plan["lag_s"], lockin_lag_a=plan["lag_s"] * plan["rate_a_s"], gauss475_dc_resolution_in_sweep=GAUSS475_FAST_DC_RESOLUTION,
            gauss475_time_constant_s=GAUSS475_FAST_TIME_CONSTANT_S,
            current_a_column="on the line between the supply's two current readings (RDGI?, about every 0.65 s during a ramp) around the row's time; "
                             "magnet_measured_current_a is the last of those readings as it was")

    @staticmethod
    def _stfmr_lockin_continuous_state(plan):
        return dict(plan, pending=queue.SimpleQueue(), error=None, after_id=None, count=0, saved=0, passes_done=0, range_changes=0) if plan else None

    def _stfmr_lockin_continuous_pass(self) -> None:
        """One frequency: the page is at Start A, set up and pre-read by the stepped scan's own steps; now its ramps."""
        self.stfmr_lockin_after_id = None
        state = self.__dict__.get("stfmr_lockin_continuous")
        if not self.stfmr_lockin_running or not state:
            return
        if self.stfmr_lockin_stop_event.is_set():
            self._finish_stfmr_lockin_scan(stopped=True)
            return
        frequency_ghz = self.stfmr_lockin_frequencies_ghz[self.stfmr_lockin_frequency_index]
        meter = self.stfmr_lockin_selected_meter
        angles = self.__dict__.get("stfmr_lockin_angles_deg") or []
        stage_angle = self.__dict__.get("stfmr_lockin_stage_angle_deg") if angles else None
        context = dict(
            frequency_ghz=frequency_ghz, frequency_index=self.stfmr_lockin_frequency_index + 1, label=self._stfmr_lockin_pass_label(frequency_ghz),
            meter=meter, expected_hz=self.stfmr_lockin_expected_hz, power_dbm=self.stfmr_lockin_power_dbm,
            stage_angle="" if stage_angle is None else stage_angle, settle_s=self.stfmr_lockin_settle_s,
            mfli_tc=self.stfmr_lockin_mfli_timeconstant_s, sr830_tc=SR830_TIME_CONSTANTS_S[self.stfmr_lockin_sr830_time_constant_code],
            sr830_ref_in=self.stfmr_lockin_sr830_reference_input, mfli_auto_range=bool(self.stfmr_lockin_mfli_auto_range),
            supply_name=self.stfmr_lockin_scan_supply_name, supply_label=self.stfmr_lockin_scan_supply_label, saved_before=state["saved"])
        self._stfmr_lockin_continuous_timer()
        try:
            future = self.stfmr_lockin_executor.submit(self._stfmr_lockin_continuous_job, context)
        except BaseException as error:
            self._stfmr_lockin_continuous_timer(cancel=True)
            self._finish_stfmr_lockin_scan(error=error)
            return
        self.stfmr_lockin_future = future
        future.add_done_callback(lambda _future: self.post_ui(lambda: self._stfmr_lockin_continuous_done(future, context)))

    def _stfmr_lockin_continuous_job(self, context) -> dict[str, object]:
        """On the page's worker: the frequency's ramps, each after the lock-in has settled; the 475's setting put back at the end."""
        state, stop_event = self.stfmr_lockin_continuous, self.stfmr_lockin_stop_event
        gauss, lakeshore = self.stfmr_lockin_controllers["gauss"], self.stfmr_lockin_controllers["lakeshore"]
        label, name, loops, settle_s = context["label"], context["supply_label"], state["loops"], state["start_settle_s"]

        def say(text: str) -> None:
            self.post_ui(lambda: self.stfmr_lockin_status_var.set(text) if self.stfmr_lockin_running else None)
        self._stfmr_lockin_require_page_open()
        state["range_changes"] = 0
        ramps = []
        try:
            note = gauss.begin_fast_reading()
            if note:
                self._stfmr_lockin_note(f"STFMR continuous sweep, {label}: Lake Shore 475 {note}")
            if context["meter"] in ("MFLI", "MFLI + SR830") and context["mfli_auto_range"] and state["passes_done"] == 0:
                action = self.stfmr_lockin_mfli_controller._run_mfli_autorange("STFMR frequency start")
                state["pending"].put(("event", "mfli_autorange", dict(action=action, reason="start of the first frequency", frequency_ghz=context["frequency_ghz"])))
            # A 475 whose resolution was just changed gets a few of its new time constants before the first reading counts.
            first_s = max(settle_s, GAUSS475_MODE_SETTLE_S) if getattr(gauss, "fast_restore_mode", None) is not None else settle_s
            for loop in range(1, loops + 1):
                target_a = state["end_a"] if loop % 2 else state["start_a"]
                turn = f"ramp {loop}/{loops}: " if loops > 1 else ""
                wait_s = first_s if loop == 1 else settle_s
                say(f"{label}: {turn}lock-in settling {wait_s:g} s before the ramp")
                if stop_event.wait(wait_s):
                    raise LakeShoreRampStopped(f"Stop requested while the lock-in settled before a ramp; nothing was sent to the {name}", getattr(lakeshore, "current_a", math.nan))
                say(f"{label}: {turn}sweeping the {name} to {target_a:+g} A at {state['rate_a_s']:g} A/s")
                ramps.append(self._stfmr_lockin_continuous_ramp(context, loop, target_a))
        finally:
            try:
                gauss.end_fast_reading()
            except BaseException as error:
                self._stfmr_lockin_note(f"STFMR continuous sweep: the Lake Shore 475's reading mode was NOT set back ({error}): check its resolution on the front panel")
        return dict(ramps=ramps)

    def _stfmr_lockin_continuous_ramp(self, context, loop: int, target_a: float) -> dict[str, object]:
        """One ramp at Sweep A/s on the worker (the controller's ramp_to), with a second thread reading the 475 and the lock-in."""
        state, stop_event = self.stfmr_lockin_continuous, self.stfmr_lockin_stop_event
        controllers, mfli = self.stfmr_lockin_controllers, self.stfmr_lockin_mfli_controller
        gauss, lakeshore, sr830 = controllers["gauss"], controllers["lakeshore"], controllers["830"]
        meter, expected_hz = context["meter"], context["expected_hz"]
        use_mfli, use_sr830, dual = meter in ("MFLI", "MFLI + SR830"), meter in ("SR830", "MFLI + SR830"), meter == "MFLI + SR830"
        travel, sweep = self._stfmr_lockin_supply(), self._stfmr_lockin_supply()
        sweep.rate_a_s = state["rate_a_s"]
        done, failed, left = threading.Event(), [], []
        hold = dict(until=0.0, mfli="", sr830="", point=0)
        # The supply's own current readings of this ramp, each with its time (the worker's, as it watches the ramp).
        polls, shown, waiting = [(time.monotonic(), float(getattr(lakeshore, "current_a", math.nan)))], sweep.on_progress, []

        def progress(reading) -> None:
            polls.append((float(getattr(lakeshore, "current_read_at", None) or time.monotonic()), float(reading["current_a"])))
            if shown is not None:
                shown(reading)
        sweep.on_progress = progress

        def hand_on(everything: bool = False) -> None:
            known = list(polls)
            while waiting and (everything or waiting[0][0] <= known[-1][0]):
                taken, rest = waiting.pop(0)
                state["pending"].put(("row", context, loop, taken, stfmr_current_at(known, taken), *rest))

        def stamp() -> str:
            return datetime_module.datetime.now().astimezone().isoformat(timespec="milliseconds")

        def changed(which: str, action: str, wait_s: float, **details) -> None:
            hold[which] = " | ".join(text for text in (hold[which], action) if text)
            hold["until"] = max(hold["until"], time.monotonic() + wait_s)
            state["pending"].put(("event", f"{which}_autorange", dict(action=action, frequency_ghz=context["frequency_ghz"], loop=loop, not_saved_for_s=wait_s, **details)))

        def one() -> None:
            if left:                    # given up after the ramp: nothing more is asked of the instruments
                return
            self._stfmr_lockin_require_page_open()
            held = time.monotonic() < hold["until"]
            field = self._stfmr_retry_read("Lake Shore 475", gauss.read_field_fast)
            taken, current_a = time.monotonic(), getattr(lakeshore, "current_a", math.nan)
            sample = secondary = None
            if use_mfli:
                sample = dict(mfli.read_stfmr_mfli(expected_hz, auto_range=False))
                sample["_timestamp_iso"] = stamp()
                try:
                    utilization = float(sample.get("input_utilization", math.nan))
                except (TypeError, ValueError):
                    utilization = math.nan
                overloaded = sample.get("input_overload") is True
                high = bool(sample.get("input_extrema_valid", False)) and math.isfinite(utilization) and utilization >= LOCKIN_UPRANGE_FRACTION
                if context["mfli_auto_range"] and (overloaded or high) and not held:
                    if state["range_changes"] >= STFMR_LOCKIN_CONTINUOUS_RANGE_CHANGES:
                        raise RuntimeError(f"MFLI auto-range ran {state['range_changes']} times in the ramps of {context['label']} and the input is still overloaded or "
                                           "near full scale; the sweep stopped: check the input signal and wiring")
                    state["range_changes"] += 1
                    before_v = sample.get("input_range_v")
                    action = mfli._run_mfli_autorange("STFMR input overload" if overloaded else "overload/high")
                    changed("mfli", action, max(0.2, 10.0 * context["mfli_tc"]), input_range_before_v=before_v, input_range_after_v=mfli.mfli_config.get("input_range_v"), field_g=STFMRGauss475Controller.value_in_gauss(field))
                    return
            if use_sr830:
                secondary = dict(self._stfmr_retry_read("SR830", lambda: sr830.read_sample(expected_hz, allow_down=False)))
                secondary["_timestamp_iso"] = stamp()
                action = str(secondary.get("auto_range", ""))
                if action:
                    changed("sr830", action, max(0.1, STFMR_LOCKIN_SR830_RANGE_SETTLE_TAUS * context["sr830_tc"]), field_g=STFMRGauss475Controller.value_in_gauss(field))
                    return
            if held:
                return
            if use_sr830 and not secondary.get("measurement_valid", secondary.get("reference_valid", False)):
                raise RuntimeError("SR830 reference unlocked or input overload; the sweep stopped: "
                                   f"REF={float(secondary.get('reference_frequency_hz', math.nan)):.6g} Hz, LIAS={int(secondary.get('status', 0))}")
            if dual and (not sample.get("reference_valid", False) or sample.get("input_overload") is True):
                raise RuntimeError("MFLI reference unlocked or overloaded in a dual-meter sweep; the sweep stopped")
            hold["point"] += 1
            actions, hold["mfli"], hold["sr830"] = (hold["mfli"], hold["sr830"]), "", ""
            waiting.append((taken, (hold["point"], field, current_a, sample, secondary, actions)))
            hand_on()

        def reading() -> None:
            try:
                stfmr_read_every(one, done, STFMR_LOCKIN_SAMPLE_INTERVAL_S)
                if not left:
                    gauss.read_field_fast(check_unit=True)
            except BaseException as error:
                failed.append(error)
                if not left:
                    lakeshore.request_stop()
            finally:
                hand_on(everything=True)
        reader = threading.Thread(target=reading, name="stfmr-lockin-continuous", daemon=True)
        try:
            reader.start()
            try:
                with lakeshore.lock:
                    try:
                        sweep.step(target_a)
                    finally:
                        lakeshore.program_rate_a_s = travel.rate_a_s
            finally:
                done.set()
                reader.join(STFMR_FMR_CONTINUOUS_JOIN_S)
                if reader.is_alive():
                    left.append(True)
        except LakeShoreRampStopped:
            if failed and not stop_event.is_set():
                raise failed[0] from None
            if failed:
                self._stfmr_lockin_note(f"STFMR continuous sweep, {context['label']}: a reading also failed as the scan was stopped: {failed[0]}")
            raise
        if left:
            raise RuntimeError(f"the 475 / lock-in readings did not end within {STFMR_FMR_CONTINUOUS_JOIN_S:g} s of the ramp's end")
        if failed:
            raise failed[0]
        return dict(loop=loop, readings=hold["point"], **dict(lakeshore.last_ramp))

    def _stfmr_lockin_continuous_timer(self, cancel: bool = False) -> None:
        state = self.__dict__.get("stfmr_lockin_continuous")
        if not state:
            return
        if state["after_id"] is not None:
            try:
                self.root.after_cancel(state["after_id"])
            except tk.TclError:
                pass
            state["after_id"] = None
        if not cancel:
            state["after_id"] = self.root.after(STFMR_FMR_CONTINUOUS_DRAIN_MS, self._stfmr_lockin_continuous_tick)

    def _stfmr_lockin_continuous_tick(self) -> None:
        state = self.__dict__.get("stfmr_lockin_continuous")
        if not state:
            return
        state["after_id"] = None
        if not self.stfmr_lockin_running or self.__dict__.get("stfmr_lockin_ending", False):
            return
        try:
            self._stfmr_lockin_continuous_drain()
        finally:
            self._stfmr_lockin_continuous_timer()

    def _stfmr_lockin_continuous_rows(self, item) -> list[dict[str, object]]:
        """A reading as the CSV's rows: the stepped scan's columns (one row, or the MFLI's and the SR830's with one index)."""
        _kind, context, loop, taken, current_a, point, field, last_read_a, sample, secondary, actions = item
        state = self.stfmr_lockin_continuous
        state["count"] += 1
        field_g = STFMRGauss475Controller.value_in_gauss(field)
        measured = last_read_a if isinstance(last_read_a, (int, float)) and math.isfinite(last_read_a) else ""

        def row(active: str, data, action: str) -> dict[str, object]:
            is_mfli, is_sr830 = active == "MFLI", active == "SR830"
            return {
                "index": state["count"], "frequency_index": context["frequency_index"], "loop": loop, "point_in_loop": point,
                "elapsed_s": taken - self.stfmr_lockin_started, "meter": active, "current_a": current_a, "field_g": field_g,
                "x_v": self._stfmr_lockin_sample_component(data, "X"), "y_v": self._stfmr_lockin_sample_component(data, "Y"),
                "voltage_v": self._stfmr_lockin_sample_voltage(data), "phase_deg": float(data.get("phase_deg", math.nan)),
                "reference_frequency_hz": float(data.get("reference_frequency_hz", math.nan)), "reference_valid": bool(data.get("reference_valid", False)),
                "microwave_frequency_ghz": context["frequency_ghz"], "microwave_power_dbm": context["power_dbm"],
                "modulation_frequency_hz": context["expected_hz"], "mfli_timeconstant_s": context["mfli_tc"] if is_mfli else math.nan,
                "sr830_ref_in": context["sr830_ref_in"] if is_sr830 else "",
                "sr830_sensitivity_index": int(data.get("sensitivity_index", -1)) if is_sr830 else "",
                "sr830_sensitivity_full_scale_v": float(data.get("sensitivity_full_scale_v", math.nan)) if is_sr830 else math.nan,
                "sr830_auto_range_action": action if is_sr830 else "",
                "timestamp_iso": data.get("_timestamp_iso") or datetime_module.datetime.now().astimezone().isoformat(timespec="milliseconds"),
                "mfli_input_overload": data.get("input_overload") if is_mfli else None,
                "mfli_device_status_flags": data.get("device_status_flags") if is_mfli else None,
                "mfli_auto_range_enabled": context["mfli_auto_range"] if is_mfli else None,
                "mfli_input_range_v": data.get("input_range_v") if is_mfli else None,
                "mfli_input_utilization": data.get("input_utilization") if is_mfli else None,
                "mfli_auto_range_action": action if is_mfli else "",
                "sr830_time_constant_s": context["sr830_tc"] if is_sr830 else math.nan,
                "settle_s": context["settle_s"], "effective_settle_s": state["start_settle_s"], "acquire_s": 0.0, "sample_count": 1,
                "stage_angle_deg": context["stage_angle"], "magnet_supply": context["supply_name"], "magnet_measured_current_a": measured,
            }
        return ([row("MFLI", sample, actions[0])] if sample is not None else []) + ([row("SR830", secondary, actions[1])] if secondary is not None else [])

    def _stfmr_lockin_continuous_drain(self, redraw: bool = False, everything: bool = False) -> None:
        """On the window's thread: the readings the reading thread has handed on become CSV rows, plot points and the status line."""
        state = self.stfmr_lockin_continuous
        if state["error"] is not None:
            return
        try:
            last, until = None, time.monotonic() + STFMR_FMR_CONTINUOUS_DRAIN_BUDGET_S
            while everything or last is None or time.monotonic() < until:
                try:
                    item = state["pending"].get_nowait()
                except queue.Empty:
                    break
                recorder = self.stfmr_lockin_recorder
                if recorder is None:
                    raise RuntimeError("STFMR live CSV is not open")
                if item[0] == "event":
                    recorder.event(item[1], **item[2])
                    recorder.check()
                    continue
                rows = self._stfmr_lockin_continuous_rows(item)
                for row in rows:
                    recorder.append_point(row)
                self.stfmr_lockin_rows.extend(rows)
                state["saved"] += len(rows)
                for row in rows:
                    self.stfmr_lockin_live_rows.append({
                        "elapsed_s": row["elapsed_s"] + self.stfmr_lockin_started - self.stfmr_lockin_live_started, "meter": row["meter"], "loop": row["loop"],
                        "microwave_frequency_ghz": float(row["microwave_frequency_ghz"]), "modulation_frequency_hz": float(row["modulation_frequency_hz"]),
                        "microwave_power_dbm": float(row["microwave_power_dbm"]),
                        "stage_angle_deg": math.nan if row["stage_angle_deg"] == "" else float(row["stage_angle_deg"]), "field_g": row["field_g"],
                        "x_v": row["x_v"], "y_v": row["y_v"], "voltage_v": row["voltage_v"], "phase_deg": row["phase_deg"]})
                last = (item, rows)
            if last is None:
                return
            if len(self.stfmr_lockin_live_rows) > 100_000:
                del self.stfmr_lockin_live_rows[:-100_000]
            (_kind, context, loop, _taken, _current_a, _point, _field, _last_read_a, sample, secondary, _actions), rows = last
            first = rows[0]
            self._set_stfmr_lockin_reference_state(bool(first["reference_valid"]))
            self._set_stfmr_lockin_overload_state(sample.get("input_overload") if sample is not None else None)
            self.stfmr_lockin_field_var.set(f"B: {first['field_g']:+.7g} G")
            self.stfmr_lockin_voltage_var.set(f"V: {first['voltage_v']:+.7g} V")
            self.stfmr_lockin_reference_status_var.set(f"Ref: {first['reference_frequency_hz']:.5g} Hz " + ("LOCK" if first["reference_valid"] else "WARNING"))
            if sample is not None and secondary is not None:
                self._display_stfmr_dual_sample(sample, secondary)
            self._set_stfmr_progress(self.stfmr_lockin_progress, state["count"], max(state["count"], state["planned"]))
            self.stfmr_lockin_status_var.set(f"{context['label']}: " + (f"ramp {loop}/{state['loops']}; " if state["loops"] > 1 else "")
                                             + f"B={first['field_g']:+.6g} G; {state['saved']} rows saved")
            began = time.monotonic()
            if redraw or began >= state.get("redraw_after", began):
                try:
                    self._redraw_stfmr_lockin_live_plots()
                    self._redraw_stfmr_lockin_plot()
                except Exception as error:      # the rows are saved: a plot that cannot be drawn does not end the scan
                    if not state.get("redraw_failed"):
                        state["redraw_failed"] = True
                        self._stfmr_lockin_note(f"STFMR continuous sweep: the plots could not be redrawn ({short_status_error(error, 120)}); the readings are saved")
                state["redraw_after"] = time.monotonic() + STFMR_FMR_PLOT_REST_FACTOR * (time.monotonic() - began)
        except BaseException as error:
            state["error"] = error
            self.stfmr_lockin_controllers["lakeshore"].request_stop()

    def _stfmr_lockin_continuous_done(self, future, context) -> None:
        self.stfmr_lockin_future = None
        state = self.__dict__.get("stfmr_lockin_continuous")
        if not self.stfmr_lockin_running or not state:
            return
        # Every reading taken is written first, also when the scan is already ending (the recorder is closed after the zeroing).
        self._stfmr_lockin_continuous_timer(cancel=True)
        self._stfmr_lockin_continuous_drain(redraw=True, everything=True)
        if self.__dict__.get("stfmr_lockin_ending", False):
            return
        try:
            if state["error"] is not None:
                raise state["error"]
            if self.stfmr_lockin_stop_event.is_set():
                raise LakeShoreRampStopped("Stop requested")
            result = future.result()
        except LakeShoreRampStopped:
            self._finish_stfmr_lockin_scan(stopped=True)
            return
        except BaseException as error:
            self._finish_stfmr_lockin_scan(error=error)
            return
        # Whatever fails from here on ends the scan (zeroed): it must not be left running with the supply at the ramp's end.
        try:
            state["passes_done"] += 1
            self._show_stfmr_lockin_kepco_state()
            if not self._stfmr_lockin_log_event(
                    "frequency_complete", frequency_ghz=context["frequency_ghz"], saved_points=state["saved"] - context["saved_before"],
                    modulation_frequency_hz=context["expected_hz"], power_dbm=context["power_dbm"], sweep="continuous", ramps=result["ramps"],
                    **self._stfmr_lockin_angle_details()):
                return
            self._stfmr_lockin_next_pass()
        except BaseException as error:
            self._finish_stfmr_lockin_scan(error=error)

    def _stfmr_lockin_next_pass(self) -> None:
        """After a frequency: the next frequency, power, modulation frequency or angle, or the end.  The main program's lines (the end of
        _complete_stfmr_lockin_point), moved here so that the stepped scan and the sweep go on in one way."""
        frequency_index = self.stfmr_lockin_frequency_index
        frequency_ghz = self.stfmr_lockin_frequencies_ghz[frequency_index]
        powers = getattr(self, "stfmr_lockin_powers_dbm", None) or [self.stfmr_lockin_power_dbm]
        power_index = getattr(self, "stfmr_lockin_power_index", 0)
        angles = getattr(self, "stfmr_lockin_angles_deg", None) or []
        angle_index = getattr(self, "stfmr_lockin_angle_index", 0) if angles else 0
        if frequency_index + 1 >= len(self.stfmr_lockin_frequencies_ghz):
            if power_index + 1 < len(powers):
                finished_dbm = self.stfmr_lockin_power_dbm
                self.stfmr_lockin_power_index = power_index + 1
                self.stfmr_lockin_frequency_index = 0
                self.stfmr_lockin_index = 0
                self.stfmr_lockin_power_dbm = powers[self.stfmr_lockin_power_index]
                self.stfmr_lockin_status_var.set(f'{finished_dbm:g} dBm done; zeroing; RF on, to {self.stfmr_lockin_power_dbm:g} dBm at {self.stfmr_lockin_frequencies_ghz[0]:g} GHz')
                self._configure_stfmr_lockin_frequency(initial=False, power_change=True)
                return
            modulations = self.stfmr_lockin_modulation_frequencies_hz
            if self.stfmr_lockin_modulation_index + 1 >= len(modulations):
                if angle_index + 1 >= len(angles):
                    self._finish_stfmr_lockin_scan()
                    return
                finished_deg = angles[angle_index]
                finished_hz = self.stfmr_lockin_expected_hz
                self.stfmr_lockin_angle_index = angle_index + 1
                self.stfmr_lockin_modulation_index = 0
                self.stfmr_lockin_frequency_index = 0
                self.stfmr_lockin_index = 0
                self.stfmr_lockin_expected_hz = modulations[0]
                self.stfmr_lockin_power_index = 0
                self.stfmr_lockin_power_dbm = powers[0]
                self.stfmr_lockin_status_var.set(f'{finished_deg:g}° done; zeroing; stage to {angles[self.stfmr_lockin_angle_index]:g}° at {self.stfmr_lockin_frequencies_ghz[0]:g} GHz')
                self._configure_stfmr_lockin_frequency(initial=False, angle_change=True, modulation_change=len(modulations) > 1, power_change=len(powers) > 1, previous_modulation_hz=finished_hz)
                return
            finished_hz = self.stfmr_lockin_expected_hz
            self.stfmr_lockin_modulation_index += 1
            self.stfmr_lockin_frequency_index = 0
            self.stfmr_lockin_index = 0
            self.stfmr_lockin_expected_hz = modulations[self.stfmr_lockin_modulation_index]
            self.stfmr_lockin_power_index = 0
            self.stfmr_lockin_power_dbm = powers[0]
            self.stfmr_lockin_status_var.set(f'Mod. {finished_hz:g} Hz done; zeroing; LFO to {self.stfmr_lockin_expected_hz:g} Hz at {self.stfmr_lockin_frequencies_ghz[0]:g} GHz')
            self._configure_stfmr_lockin_frequency(initial=False, modulation_change=True, power_change=len(powers) > 1)
            return
        self.stfmr_lockin_frequency_index += 1
        self.stfmr_lockin_index = 0
        next_frequency = self.stfmr_lockin_frequencies_ghz[self.stfmr_lockin_frequency_index]
        self.stfmr_lockin_status_var.set(
            f"{self._stfmr_lockin_pass_label(frequency_ghz)} done; zeroing; to "
            f"{next_frequency:g} GHz"
            if self._stfmr_lockin_several_powers() or self._stfmr_lockin_several_angles() else
            f"{self._stfmr_lockin_pass_label(frequency_ghz)} done; zeroing and switching to "
            f"{next_frequency:g} GHz"
        )
        self._configure_stfmr_lockin_frequency(initial=False)


def run() -> None:
    """The installed command (pyproject.toml: transport-fmr)."""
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
