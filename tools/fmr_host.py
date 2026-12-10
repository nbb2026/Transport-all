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
     '        self.stfmr_fmr_sweep_rate_var = tk.StringVar(value=f"{STFMR_FMR_DEFAULT_SWEEP_RATE_A_S:g}")\n'),
    # Its box, in the row of the S-parameter ticks.
    ("            ttk.Checkbutton(scan_controls, text=name, variable=self.stfmr_fmr_sparam_vars[name]).grid(row=0, column=index, padx=3, sticky='w')\n",
     "            ttk.Checkbutton(scan_controls, text=name, variable=self.stfmr_fmr_sparam_vars[name]).grid(row=0, column=index, padx=3, sticky='w')\n"
     "        ttk.Label(scan_controls, text='Sweep A/s (0 = stepped):').grid(row=0, column=5, sticky='e', padx=(14, 2))\n"
     "        ttk.Entry(scan_controls, textvariable=self.stfmr_fmr_sweep_rate_var, width=7).grid(row=0, column=6, sticky='w')\n"),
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
    # The PNA left sweeping by itself, read without a trigger, and put on hold again.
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
     '                level = self._first_float(self._query("CALC1:DATA? FDATA"))\n'
     '                reply = self._query("CALC1:DATA? SDATA")\n'
     '                parts = [float(part) for part in self._NUMBER_RE.findall(reply)]\n'
     '                if len(parts) != 2 or not all(math.isfinite(part) for part in parts):\n'
     '                    raise RuntimeError(f"PNA complex data cannot be parsed: {reply!r}")\n'
     '                values[parameter] = (level, parts[0], parts[1])\n'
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
STFMR_FMR_DEFAULT_SWEEP_RATE_A_S = 0.2      # the LabVIEW files' "Ramp Rate_A/s"
STFMR_FMR_CONTINUOUS_WAIT_S = 0.05          # the LabVIEW loop's wait after each pass
STFMR_FMR_CONTINUOUS_POINT_S = 0.085        # one pass in the trace: what the expected number of readings is counted with
STFMR_FMR_CONTINUOUS_OVERHEAD_S = 3.0       # counted for each frequency: the PNA set-up and the ends of the two ramps
STFMR_FMR_CONTINUOUS_DRAIN_MS = 300         # how often the window takes the new readings: CSV rows, plot, status
STFMR_FMR_CONTINUOUS_DRAIN_BUDGET_S = 0.1   # ... and for how long at most, so that Stop is answered when the disk is slow
STFMR_FMR_CONTINUOUS_JOIN_S = 30.0          # waited for the reading thread after a ramp (the PNA's time-out is 20 s)
STFMR_FMR_CONTINUOUS_MAX_POINTS = 100_000   # as the stepped scan's limit
STFMR_FMR_PLOT_MARKER_POINTS = 300          # a series longer than this is drawn as its line alone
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


MAIN_WINDOW_TITLE = "Transport_FMR_NH"
# Its own icon (Other-files/assets): the main program's picture in another colour, with the name on it.
APPLICATION_ICON_BASENAME = "Transport_FMR"


class CombinedControlApp:
    def build_ui(self) -> None:
        self.root.rowconfigure(0, weight=1)
        self.root.columnconfigure(0, weight=1)
        self._configure_ui_styles()
        notebook_pad = self._ui_px(3, 2)
        self.notebook = ttk.Notebook(self.root, padding=(notebook_pad, notebook_pad, notebook_pad, 0))
        self.notebook.grid(row=0, column=0, sticky="nsew")
        self.stfmr_tab = ttk.Frame(self.notebook)
        self.stfmr_lockin_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.stfmr_tab, text="FMR")
        self.notebook.add(self.stfmr_lockin_tab, text="STFMR")
        for tab in (self.stfmr_tab, self.stfmr_lockin_tab):
            tab.rowconfigure(0, weight=1)
            tab.columnconfigure(0, weight=1)
        self.log_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.log_tab, text="Log")
        self.log_tab.rowconfigure(0, weight=1)
        self.log_tab.columnconfigure(0, weight=1)
        self.build_stfmr_ui()
        self.build_stfmr_lockin_ui()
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
        for label, operation in (("FMR", self.safe_close_stfmr), ("STFMR", self.safe_close_stfmr_lockin)):
            try:
                operation()
            except BaseException as error:
                try:
                    self.append_log(f"{label} safe close incomplete: {error}")
                except BaseException:
                    pass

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
            start_a, end_a = currents[0], currents[-1]
            supply = self._stfmr_supply()
            name, travel_rate, count = self._stfmr_supply_label(), supply.rate_a_s, len(frequencies)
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
        travel_s = (abs(start_a) + (count - 1) * abs(end_a - start_a) + abs(end_a)) / travel_rate
        estimated = count * (sweep_s + STFMR_FMR_CONTINUOUS_OVERHEAD_S) + travel_s
        if not self._ask_scan_start("Start STFMR FMR scan", f"PNA: {frequencies[0] / 1e9:g} → "
                f"{frequencies[-1] / 1e9:g} GHz, {len(frequencies)} frequencies\n"
                f"PNA stimulus power: {power_dbm:g} dBm\n"
                f"Current: {start_a:g} → {end_a:g} A in one continuous ramp at {sweep_rate:g} A/s for each frequency "
                f"({sweep_s:.0f} s); the {name} goes to {start_a:g} A, and to 0 A at the end, at {travel_rate:g} A/s\n"
                f"S-parameters: {', '.join(selected)}\n"
                f"During the ramp the PNA sweeps freely and its dB and Re, Im and the 475 are read about "
                f"{1.0 / STFMR_FMR_CONTINUOUS_POINT_S:.0f} times a second (about {planned} readings); Step A, Settle s "
                f"and Acquire s are not used\nEstimated at least: {estimated:.1f} s"
                f"\n\nAt the end (completed, stopped or failed) the {name} is ramped to 0 A and the PNA RF switched "
                "off. The run folder and file name are asked next.", f'at least {self._format_scan_duration(estimated)}', parent=self.root):
            return
        settings = self._stfmr_fmr_settings(
            "fmr", selected, frequencies, power_dbm, limit, sweep="continuous", current_start_a=start_a, current_stop_a=end_a,
            sweep_rate_a_s=sweep_rate, travel_rate_a_s=travel_rate, read_wait_s=STFMR_FMR_CONTINUOUS_WAIT_S,
            total_points=planned, estimated_s=estimated, magnet_supply=self._stfmr_magnet_settings(supply, travel_s + count * sweep_s),
        )
        if self._begin_stfmr_fmr_run("fmr", settings) is None:
            return
        self.stfmr_fmr_rows.clear()
        self.stfmr_fmr_selected = selected
        self.stfmr_fmr_power_dbm = power_dbm
        self.stfmr_fmr_actual_power_by_port.clear()
        self.stfmr_fmr_frequencies = frequencies
        self.stfmr_fmr_currents = [start_a, end_a]
        self.stfmr_fmr_voltage_limit_v = limit
        self.stfmr_fmr_settle_s = self.stfmr_fmr_acquire_s = 0.0
        self.stfmr_fmr_index = self.stfmr_fmr_frequency_index = self.stfmr_fmr_current_index = 0
        self.stfmr_fmr_field_settle_samples.clear()
        self.stfmr_fmr_field_settle_target_g = None
        self.stfmr_fmr_started = time.monotonic()
        self.stfmr_scan_supply_label, self.stfmr_scan_supply_name = name, supply.name
        supply.lakeshore_controller.clear_stop_request()
        self.stfmr_fmr_continuous = dict(rate_a_s=sweep_rate, pending=queue.SimpleQueue(), error=None, after_id=None)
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
        self.stfmr_fmr_status_var.set(f"{frequency_hz / 1e9:g} GHz: configuring the PNA")
        self._stfmr_fmr_continuous_timer()
        try:
            future = self.stfmr_executor.submit(self._stfmr_fmr_continuous_job, frequency_hz)
        except BaseException as error:
            self._stfmr_fmr_continuous_timer(cancel=True)
            self._finish_stfmr_fmr_scan(error=error)
            return
        self.stfmr_fmr_future = future
        future.add_done_callback(lambda _future: self.post_ui(lambda: self._stfmr_fmr_continuous_done(future, frequency_hz)))

    def _stfmr_fmr_continuous_job(self, frequency_hz: float) -> dict[str, object]:
        state, stop_event, controllers = self.stfmr_fmr_continuous, self.stfmr_fmr_stop_event, self.stfmr_controllers
        vna, gauss, selected = controllers["vna"], controllers["gauss"], self.stfmr_fmr_selected
        start_a, end_a = self.stfmr_fmr_currents
        label, name = f"{frequency_hz / 1e9:g} GHz", self.stfmr_scan_supply_label

        def say(text: str) -> None:
            self.post_ui(lambda: self.stfmr_fmr_status_var.set(text) if self.stfmr_fmr_running else None)
        powers = dict(vna.configure_cw(frequency_hz, selected, self.stfmr_fmr_power_dbm))
        say(f"{label}: ramping the {name} to the start, {start_a:+g} A")
        travel = self._stfmr_supply(stop_event)
        travel.step(start_a)
        sweep = self._stfmr_supply(stop_event)
        sweep.rate_a_s = state["rate_a_s"]
        lakeshore = sweep.lakeshore_controller
        done, failed, left = threading.Event(), [], []

        def one():
            values = vna.read_continuous(selected)
            field = gauss.read_field()
            return time.monotonic(), frequency_hz, powers, getattr(lakeshore, "current_a", math.nan), field, values

        def reading() -> None:
            try:
                stfmr_fmr_read_while_ramping(one, done, state["pending"].put, STFMR_FMR_CONTINUOUS_WAIT_S)
            except BaseException as error:
                failed.append(error)
                if not left:
                    lakeshore.request_stop()
        reader = threading.Thread(target=reading, name="stfmr-fmr-continuous", daemon=True)
        try:
            pna = vna.start_continuous(selected)
            if pna["sweep_time_s"] > STFMR_FMR_CONTINUOUS_POINT_S:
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
                    "current_setpoint_a": self.stfmr_fmr_currents[-1], "pna_frequency_hz": frequency_hz,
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
            self._set_stfmr_progress(self.stfmr_fmr_progress, count, max(count, self.stfmr_fmr_planned_points))
            self.stfmr_gauss_field_var.set(f"{row['field_raw']:+.8g} {row['field_raw_unit']}")
            self.stfmr_fmr_status_var.set(f"{row['pna_frequency_hz'] / 1e9:g} GHz: {row['measured_field_g']:+.6g} G; {count} readings saved")
            began = time.monotonic()
            if redraw or began >= state.get("redraw_after", began):
                self._redraw_stfmr_fmr_plot()
                state["redraw_after"] = time.monotonic() + STFMR_FMR_PLOT_REST_FACTOR * (time.monotonic() - began)
        except BaseException as error:
            state["error"] = error
            self.stfmr_controllers["lakeshore"].request_stop()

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
                "fmr", "sweep_saved", frequency_hz=frequency_hz, frequency_index=self.stfmr_fmr_frequency_index + 1,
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
        self._stfmr_fmr_continuous_next()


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
