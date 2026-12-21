"""Shared support of the test_magnon_* modules: the Magnon tabs of
Transport_PPMS_Magnon (transport/magnon/app.py) without a window, a PPMS or
any instrument.

The real MagnonPanel is built on stand-in widgets and runs whole scans
through its own Start, its worker thread (a real single-worker executor
named rte-control) and its finish, as Transport_RT's page does in
Transport-RT/Other-files/test_rte_angle_end_to_end.py, from which this is
ported.  Where that harness had a KEPCO, an LS475 and a Newmark stage, this
one has ONE simulated PPMS behind the page's link (MagnonPPMSLink):

  FakeRemote   the PPMS tab's connection: set_field(target, rate, approach,
               mode) is recorded and starts a simulated ramp, and
               read_environment() returns the field on its way with the
               statuses the program's own checks read ("Charging", then
               "Holding (driven)" or "Persistent");
  FakeProbe    in place of PPMSMotorDebug: the rotator, every
               move_and_verify recorded;
  FakeShell    the PPMS program's window as the link uses it (state, the
               PPMS tab's panel, closing, post_ui, append_log).

The Tk thread is the test's: the shell's post_ui queue and root.after
callbacks run when the test pumps them.  No window opens, every dialog is
answered here, and nothing is connected."""
from concurrent.futures import Future, ThreadPoolExecutor
from contextlib import ExitStack
import csv
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import threading
import types
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
SOURCE = ROOT / "transport" / "magnon" / "app.py"
spec = importlib.util.spec_from_file_location("transport_magnon_test", SOURCE)
app = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = app
spec.loader.exec_module(app)

from transport.ppms.engine import field_lifecycle  # noqa: E402  (after the page's own imports)

# The scan-start window is a modal Toplevel; the tests answer it through
# messagebox.askyesno and so still see the whole question (as the RT tests).
app.ask_scan_start_window = app.ask_scan_start
# Each call's warning (the red line of the window) and expected time are kept in ``scan_start_windows``.
scan_start_windows = []


def _ask_scan_start(parent, title, question, expected, warning="", **options):
    scan_start_windows.append(dict(title=title, question=question, expected=expected, warning=warning))
    return app.messagebox.askyesno(title, question, parent=parent, **options)


app.ask_scan_start = _ask_scan_start

LINEAR, DRIVEN, PERSISTENT = app.PPMS_FIELD_APPROACH_LINEAR, app.PPMS_FIELD_END_MODE_DRIVEN, app.PPMS_FIELD_END_MODE_PERSISTENT
ZERO_RATE = app.PPMS_FIELD_STOP_ZERO_RATE_OE_S
# The end of a scan that had set the field: 0 Oe at the zero rate, Linear, Persistent.
ZERO_COMMAND = (0.0, ZERO_RATE, LINEAR, PERSISTENT)
# What the simulated PPMS reads above its setpoint once it has arrived, so that a readback is told from a target.
READBACK_OFFSET_OE = 0.5
# What the simulated rotator reads above the angle it was sent to (inside the 0.06 degree arrival window).
ANGLE_OFFSET_DEG = 0.01

_guards = []


def install_guards():
    """No window and no real connection from any test (setUpModule)."""
    def refuse(what):
        def refused(*_args, **_kwargs):
            raise AssertionError(f"a test reached {what}")
        return refused
    for target, name, replacement in ((app.tk, "Tk", refuse("tkinter.Tk (a window)")),
                                      (app.tk, "Toplevel", refuse("tkinter.Toplevel (a window)")),
                                      (app, "acquire_instrument_lease", refuse("an instrument lease (a real connection)"))):
        guard = patch.object(target, name, replacement, create=True)
        guard.start()
        _guards.append(guard)


def remove_guards():
    while _guards:
        _guards.pop().stop()


class Var:
    def __init__(self, value=None, **kwargs): self.value, self.traces = value, []
    def get(self): return self.value
    def set(self, value):
        self.value = value
        for callback in list(self.traces): callback()
    def trace_add(self, mode, callback):
        self.traces.append(callback)
        return f"trace{len(self.traces)}"


class ImmediateExecutor:
    def __init__(self, **kwargs): pass
    def submit(self, fn, *args):
        result = Future()
        try: result.set_result(fn(*args))
        except BaseException as error: result.set_exception(error)
        return result
    def shutdown(self, **kwargs): pass


class Widget:
    def __init__(self, *args, **kwargs):
        self.options = dict(kwargs)
        self.parent = args[0] if args else None
    def grid(self, **kwargs): pass
    def grid_remove(self): pass
    def rowconfigure(self, *args, **kwargs): pass
    def columnconfigure(self, *args, **kwargs): pass
    def bind(self, *args, **kwargs): pass
    def configure(self, **kwargs): self.options.update(kwargs)
    def grid_size(self): return (18, 9)
    def withdraw(self): self.options["shown"] = False
    def deiconify(self): self.options["shown"] = True
    def lift(self): pass
    def title(self, text): self.options["title"] = text
    def protocol(self, name, callback): self.options[name] = callback


class Recorder(Widget):
    """A stand-in widget that remembers every instance and where it was gridded."""

    made = []

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.grid_options = {}
        self.grid_removed = False
        Recorder.made.append(self)

    def grid(self, **kwargs):
        if kwargs or not self.grid_removed:
            self.grid_options = dict(kwargs)
        self.grid_removed = False

    def grid_remove(self):
        self.grid_removed = True


class Root:
    """root.after for the page: callbacks wait for the test's Tk loop; the
    idle poll's 1 s timer is kept but only run when a test asks."""

    def __init__(self):
        self.pending = []

    def after(self, delay, callback):
        self.pending.append((delay, callback))
        return f"after#{len(self.pending)}"

    def after_cancel(self, _token):
        pass


class Rotator:
    """The PPMS horizontal rotator behind FakeProbe: where it is, its status word and every MOVE it was sent."""

    def __init__(self, log, busy):
        self.log, self.busy = log, busy
        self.angle, self.status, self.offset = 0.0, "AtTarget", ANGLE_OFFSET_DEG
        self.moves, self.reads = [], 0
        self.hooks = {}             # {step target: a callable run when that MOVE has been sent}
        self.fail_at = None         # a step target whose arrival fails
        self.read_error = None


class FakeProbe:
    """PPMSMotorDebug as the stand-in rotator uses it: read() and move_and_verify()."""

    def __init__(self, controller):
        self.controller, self.sim = controller, controller.rotator

    def read(self):
        sim = self.sim
        sim.reads += 1
        if sim.read_error is not None:
            raise sim.read_error
        return {"angle_deg": sim.angle, "status": sim.status}

    def move_and_verify(self, target, speed, cancelled=lambda: False, timeout=90.0, interval=0.5, allow_large=False, index_target=None):
        sim = self.sim
        if cancelled():
            raise app.PPMSScanCancelled("Cancelled before moving, MOVE not sent; this does not mean the motor is stopped")
        sim.moves.append((round(float(target), 6), speed, index_target))
        sim.log.append(("rotator", "step", round(float(target), 6), speed, index_target, sim.busy(), threading.get_ident()))
        hook = sim.hooks.pop(round(float(target), 6), None)
        if hook is not None:
            hook()
        if sim.fail_at is not None and abs(float(target) - sim.fail_at) < 1e-6:
            raise RuntimeError("Abnormal motor status: {'angle_deg': 1.0, 'status': 'PositionFailure'}; MOVE not resent, please check MultiVu")
        sim.angle = float(target) + sim.offset
        if cancelled():
            raise app.PPMSScanCancelled("Arrival readback cancelled; this does not mean the motor is stopped, please check MultiVu")
        return {"angle_deg": sim.angle, "status": "AtTarget", "target_deg": float(target), "return_code": 0, "ambiguous": False,
                "raw_reply": "", "raw_error": ""}


class FakeRemote:
    """The PPMS tab's connection.  A set_field starts a ramp of ``ramp_reads`` readings ("Charging", the field on
    its way), after which the field reads the setpoint + ``offset`` with "Holding (driven)" or "Persistent"."""

    def __init__(self, log, busy=lambda: None, backend=None):
        self.log, self.busy = log, busy
        self.connected, self.backend = True, app.PPMS_QDINSTRUMENT_BACKEND if backend is None else backend
        self.active = types.SimpleNamespace(rotator=Rotator(log, busy), lock=threading.RLock(), logger=lambda _text: None)
        self.field_oe, self.target, self.mode, self.offset = 0.0, 0.0, PERSISTENT, READBACK_OFFSET_OE
        self.ramp_reads, self.pending, self.start_oe = 2, 0, 0.0
        self.commands, self.reads, self.was_set = [], 0, False
        self.status_override = None     # a status every reading reports (a fault, a magnet that never holds)
        self.never_persistent = False   # a magnet that stays "Holding (driven)" when told Persistent
        self.read_hooks = []            # callables run with this object at every reading
        self.set_hooks = {}             # {target: a callable run when that set_field has been sent}
        self.set_error = None

    @property
    def rotator(self):
        return self.active.rotator

    def set_field(self, target, rate, approach, mode):
        if self.set_error is not None:
            raise self.set_error
        self.field_oe = self._field()
        self.commands.append((target, rate, approach, mode))
        self.log.append(("ppms", "set_field", target, rate, approach, mode, self.busy(), threading.get_ident()))
        self.start_oe, self.target, self.mode, self.pending, self.was_set = self.field_oe, float(target), mode, self.ramp_reads, True
        hook = self.set_hooks.pop(float(target), None)
        if hook is not None:
            hook()

    def _field(self):
        if self.pending:
            return self.start_oe + (self.target + self.offset - self.start_oe) * (self.ramp_reads - self.pending) / (self.ramp_reads + 1)
        return self.target + self.offset if self.was_set else self.field_oe

    def status(self):
        if self.status_override is not None:
            return self.status_override
        if self.pending:
            return "Charging"
        return "Holding (driven)" if self.mode == DRIVEN or self.never_persistent else "Persistent"

    def read_environment(self):
        self.reads += 1
        for hook in list(self.read_hooks):
            hook(self)
        status = self.status()          # the reading that finds the field arrived still says Charging
        if self.pending:
            self.pending -= 1
        self.field_oe = self._field()
        return {"field_oe": self.field_oe, "field_status": status, "temperature_k": 300.0, "temperature_status": "Stable",
                "angle_deg": self.rotator.angle}


class FakeTab:
    """The PPMS tab's panel as the link reads it."""

    def __init__(self, state):
        self.state = state
        self.macro_runner = types.SimpleNamespace(running=False)
        self._macro_scan_pending = False
        self.motor_service = types.SimpleNamespace(pending=False)
        self.ppms_control_safety_var = Var(True)
        self.ppms_motor_speed_var = Var("0")
        for name in ("ppms_temperature_var", "ppms_temperature_status_var", "ppms_field_var", "ppms_field_status_var", "ppms_angle_live_var",
                     "ppms_current_live_var"):
            setattr(self, name, Var("--"))
        self.ui_calls = []          # (connected, state.environment_busy) at each refresh of the PPMS tab's controls

    def _set_ppms_environment_ui(self, connected):
        self.ui_calls.append((bool(connected), bool(self.state.environment_busy)))


class FakeShell:
    """The PPMS program's window as the Magnon tabs use it.  Not a Mock: a name the page asks of it that it does not
    have raises, as it would on the real AppShell (the page finds its parent's attributes through __getattr__)."""

    def __init__(self, log=None):
        self.log = [] if log is None else log
        self.closing = False
        self.state = types.SimpleNamespace(environment_busy=False, scan_running=False, closed=False, last_readback=None,
                                           ppms_environment_controller=None)
        self.state.ppms_environment_controller = FakeRemote(self.log, lambda: self.state.environment_busy)
        self.ppms_panel = FakeTab(self.state)
        self.root = Root()
        self.ui, self.logged = [], []

    @property
    def remote(self):
        return self.state.ppms_environment_controller

    def post_ui(self, callback):
        self.ui.append(callback)

    def append_log(self, message):
        self.logged.append(message)

    def thread_log(self, message):
        self.post_ui(lambda text=message: self.append_log(text))


def attach_link(test, shell=None):
    """A FakeShell with the page's link on it (MAGNON_LINK), until the test ends."""
    shell = FakeShell() if shell is None else shell
    link = app.MagnonPPMSLink(shell)
    guard = patch.object(app, "MAGNON_LINK", link)
    guard.start()
    test.addCleanup(guard.stop)
    guard = patch.object(app, "PPMSMotorDebug", FakeProbe)
    guard.start()
    test.addCleanup(guard.stop)
    return shell, link


def fast_timing(test, hold_s=0.0):
    """The waits of the stand-ins and of the page's field settle, made tiny."""
    for target, name, value in ((app, "MAGNON_FIELD_HOLD_S", hold_s), (app, "MAGNON_FIELD_POLL_S", 0.001),
                                (app, "MAGNON_ROTATOR_SETTLE_S", 0.01), (app, "MAGNON_FIELD_SMALL_STEP_WAIT_S", 0.0), (app, "RTE_FIELD_SETTLE_POLL_S", 0.001),
                                (app, "SWITCH_PULSE_DONE_MARGIN_S", 0.0),
                                # finalize_ppms_field_persistent polls once a second while it confirms Persistent.
                                (field_lifecycle, "_wait_step", lambda abort_event, _interval: bool(abort_event is not None and abort_event.wait(0.001)))):
        guard = patch.object(target, name, value)
        guard.start()
        test.addCleanup(guard.stop)


class stand_in_widgets:
    """The page's widgets, variables and executor replaced by stand-ins while a page is built."""

    def __enter__(self):
        Recorder.made = []
        self.stack = stack = ExitStack()
        for name in ("Frame", "LabelFrame", "Label", "Entry", "Button", "Combobox", "Checkbutton", "Progressbar"):
            stack.enter_context(patch.object(app.ttk, name, Recorder))
        stack.enter_context(patch.object(app.tk, "Canvas", Recorder))
        stack.enter_context(patch.object(app.tk, "Toplevel", Recorder))
        for name in ("StringVar", "IntVar", "BooleanVar"):
            stack.enter_context(patch.object(app.tk, name, Var))
        stack.enter_context(patch.object(app, "ThreadPoolExecutor", ImmediateExecutor))
        stack.enter_context(patch.object(app.CombinedControlApp, "_create_connection_indicator",
                                         lambda _self, parent, key: Recorder(parent, indicator=key)))
        stack.enter_context(patch.object(app.CombinedControlApp, "_set_connection_indicator", Mock()))
        stack.enter_context(patch.object(app.CombinedControlApp, "_draw_nonlocal_series", Mock()))
        return self

    def __exit__(self, *error):
        self.stack.close()


def build_page(shell):
    """The real MagnonPanel constructor on stand-in widgets."""
    with stand_in_widgets():
        return app.MagnonPanel(shell, Widget())


class FakeNotebook:
    """ttk.Notebook as MagnonTabs uses it: the tabs in order with their titles, the chosen one, insert (which moves a
    tab that is already there to the place given, as Tk does), index, tab, select, nametowidget and bind."""

    def __init__(self):
        self.tabs, self.titles, self.chosen, self.bound = [], {}, None, []

    def add(self, child, text=""):
        self.insert("end", child, text=text)

    def index(self, where):
        if where == "end":
            return len(self.tabs)
        if isinstance(where, int):
            return where
        return self.tabs.index(where)

    def insert(self, where, child, **options):
        place = self.index(where)
        if child in self.tabs:
            self.tabs.remove(child)
            place = min(place, len(self.tabs))
        self.tabs.insert(place, child)
        if "text" in options or child not in self.titles:
            self.titles[child] = options.get("text", "")
        if self.chosen is None:
            self.chosen = child

    def tab(self, where, **options):
        child = self.tabs[self.index(where)]
        if "text" in options:
            self.titles[child] = options["text"]
        return {"text": self.titles[child]}

    def select(self, child=None):
        if child is None:
            return f"tab{id(self.chosen)}"
        self.chosen = self.tabs[child] if isinstance(child, int) else child

    def nametowidget(self, name):
        return next(child for child in self.tabs if f"tab{id(child)}" == name)

    def bind(self, sequence, callback, add=None):
        self.bound.append((sequence, callback, add))

    def names(self):
        return [self.titles[child] for child in self.tabs]


def build_tabs(shell):
    """The program's attach(shell) on a FakeNotebook that holds "PPMS" and "Log", as the PPMS program's window."""
    shell.notebook = FakeNotebook()
    shell.ppms_panel_tab, shell.log_tab = Widget(), Widget()
    shell.notebook.add(shell.ppms_panel_tab, text="PPMS")
    shell.notebook.add(shell.log_tab, text="Log")
    with stand_in_widgets():
        return app.attach(shell)


class Fake6221:
    """The 6221 as the write pulse uses it: every write kept, the waveform
    settings read back as written, a finite train ending by itself."""

    SETTINGS = ("SOUR:WAVE:AMPL", "SOUR:WAVE:OFFS", "SOUR:WAVE:FREQ", "CURR:COMP", "SOUR:WAVE:DUR:CYCL")

    def __init__(self):
        self.sent, self.values, self.output, self.event, self.trains = [], {}, 0, 0, []
        self.sine, self.sines = False, []

    def write(self, command):
        self.sent.append(command)
        name, _, value = command.partition(" ")
        if name in self.SETTINGS:
            self.values[name] = float(value)
        elif command in ("OUTP ON", "OUTP OFF"):
            self.output = int(command == "OUTP ON")
        elif command == "SOUR:WAVE:FUNC SQU":
            self.sine = False
        elif command == "SOUR:WAVE:FUNC SIN":
            self.sine = True
        elif command == "SOUR:WAVE:INIT":
            if self.sine:
                self.output = 1
                self.sines.append(dict(self.values))
                return
            self.trains.append(dict(self.values))
            self.output = 0

    def query(self, command):
        if command == "SYST:ERR?":
            return '0,"No error"'
        if command == "STAT:MEAS:EVEN?":
            value, self.event = self.event, 0
            return str(value)
        if command == "STAT:MEAS:COND?":
            return "0"
        if command == "OUTP?":
            return str(self.output)
        name = command.rstrip("?")
        return repr(self.values[name])


def type_states(panel, states):
    """The Switch scan's table as typed: the States box and each state's four boxes."""
    panel.rte_states_count.set(str(len(states)))
    for variables, texts in zip(panel.rte_state_vars, states):
        for variable, text in zip(variables, texts):
            variable.set(text)
    panel._rte_show_state_rows()


class MagnonEndToEnd(unittest.TestCase):
    """The page ready for a scan, and the test's Tk loop."""

    def make(self, measurement="SHHV-angle", mode="Angle+Field", span=("0", "10", "10"), outer=None, loops="1", round_trip=False,
             rate="50", held_field="150", backend=None, tabs=False):
        """The real page on a simulated PPMS: both safety ticks made, SR830-1 alone at one harmonic, the 6221 and the
        lock-in at the page's acquisition methods, ``measurement``'s tab and its scan ``mode`` chosen, the range
        ``span`` and the scan's outer box(es) ``outer`` typed, the Rate Oe/s box ``rate`` and the held field
        ``held_field`` Oe (the box an Angle+Current scan holds)."""
        fast_timing(self)
        log = []
        shell, link = attach_link(self, FakeShell(log))
        if backend is not None:
            shell.remote.backend = backend
        tabbed = build_tabs(shell) if tabs else None
        panel = tabbed.panel if tabs else build_page(shell)
        link = app.MAGNON_LINK
        h = types.SimpleNamespace(tabs=tabbed, panel=panel, shell=shell, link=link, state=shell.state, tab=shell.ppms_panel, remote=shell.remote,
                                  rotator=shell.remote.rotator, log=log, logged=[], ui=shell.ui, root=shell.root,
                                  folder=tempfile.TemporaryDirectory())
        self.addCleanup(h.folder.cleanup)
        h.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="rte-control")
        self.addCleanup(h.executor.shutdown, wait=True)

        def let_go():
            """A test that failed half-way leaves no worker in a ramp or a move: Stop, and a PPMS that has arrived."""
            for name in ("ppms_field_scan_stop_event", "rte_stage_stop_event"):
                event = h.panel.__dict__.get(name)
                if event is not None:
                    event.set()
            h.panel.rte_controllers["lakeshore"].request_stop()
            h.remote.pending = 0
        self.addCleanup(let_go)
        h.worker = h.executor.submit(threading.get_ident).result(timeout=30)
        panel.ppms_executor = h.executor
        # The KEPCO object stays on the page and must never be used: every call of it is kept.
        h.kepco_calls = []
        kepco = panel.rte_controllers["kepco"]
        for name in ("connect", "set_output", "set_scan_current", "force_output_off", "safe_output_off"):
            setattr(kepco, name, lambda *args, name=name, **kwargs: h.kepco_calls.append((name, args)))
        busy = lambda: h.state.environment_busy
        guard = patch.object(app.CombinedControlApp, "thread_log", lambda _self, message: h.logged.append(message))
        guard.start()
        self.addCleanup(guard.stop)
        h.draw = Mock()
        guard = patch.object(app.CombinedControlApp, "_draw_nonlocal_series", h.draw)
        guard.start()
        self.addCleanup(guard.stop)
        h.askyesno, h.showerror, h.showinfo = Mock(return_value=True), Mock(), Mock()
        for target, name, value in ((app.messagebox, "askyesno", h.askyesno), (app.messagebox, "showerror", h.showerror),
                                    (app.messagebox, "showinfo", h.showinfo),
                                    (app.filedialog, "askdirectory", Mock(return_value=h.folder.name)),
                                    (app.simpledialog, "askstring", Mock(return_value="run"))):
            guard = patch.object(target, name, value)
            guard.start()
            self.addCleanup(guard.stop)
        # The tab first: a tab opens with its own boxes, so everything typed below is typed in it.
        if panel.rte_measurement != measurement:
            self.assertTrue(panel.rte_set_measurement(measurement))
        panel.ppms_simple_mode.set(mode)
        panel._rte_mode_changed()
        # The rotator's moves as the page asks for them.
        stage = panel.rte_controllers["newmark"]
        self.assertIs(type(stage), app.MagnonPPMSRotator)
        real_move = stage.move_to_deg
        h.move_hooks = {}

        def move(target, stop_event, on_progress=None):
            log.append(("stage", "move", float(target), busy(), threading.get_ident()))
            hook = h.move_hooks.pop(float(target), None)
            if hook is not None:
                hook()
            state = real_move(target, stop_event, on_progress)
            log.append(("stage", "at", state["angle_deg"], busy(), threading.get_ident()))
            return state
        stage.move_to_deg = move
        # The 6221 and the lock-in (the page's instrument paths, shared with the PPMS page, are not under test here).
        h.fake = Fake6221()
        source = types.SimpleNamespace(connected=True, label="Keithley 6221", resource_name="GPIB0::12::INSTR", disconnect=lambda: None,
                                       lock=threading.RLock(), instrument=h.fake)
        panel.ppms_instrument_controllers["6221"] = source
        panel.zurich_controller = types.SimpleNamespace(mfli_connected=False, lock=threading.Lock(), mfli_has_multi_demod=lambda: True,
                                                        disconnect_mfli=lambda: None)
        panel.ppms_instrument_controllers["830_a"] = types.SimpleNamespace(connected=True, label="SR830-1", resource_name="GPIB0::8::INSTR",
                                                                           disconnect=lambda: None)
        for key in app.PPMS_SR830_KEYS:
            panel.ppms_lockin_selection[key].set(key == "830_a")
        panel.ppms_lockin_selection["zurich"].set(False)
        panel.ppms_transport_harmonic_a_var.set("1")
        panel.ppms_sr830_time_constant_codes = {"830_a": 0}     # 10 us: no real wait
        h.harmonic = {"830_a": 1}

        def write(key, command):
            log.append(("sr830", command, busy(), threading.get_ident()))
            if command.startswith("HARM "):
                h.harmonic[key] = int(command.split()[1])
        panel._ppms_write_sr830_checked = write

        def query(key, command, count):
            if key == "6221":
                if command == "OUTP?":
                    log.append(("6221", "OUTP?", busy(), threading.get_ident()))
                return (float(h.fake.query(command)),)
            if command == "FREQ?":
                return (float(panel.ppms_transport_frequency_var.get()),)
            if command == "LIAS?":
                return (0.0,)
            assert command == "HARM?", command
            return (h.harmonic[key],)
        panel._ppms_query_numbers = query
        h.points = 0
        h.configured, h.updated = [], []

        def sample(lockins):
            h.points += 1
            values = {}
            for _key in lockins:
                values.update({"sr830_8_x_v": 2e-6 + h.points * 1e-9, "sr830_8_y_v": 1e-6, "sr830_8_r_v": 2.2e-6,
                               "sr830_8_theta_deg": 26.0, "sr830_8_reference_valid": True})
            return values

        def configure(settings):
            h.configured.append(dict(settings))
            h.fake.sent.append("FULL SET-UP")
            h.fake.output = 1
            log.append(("6221", "on", settings["current_rms_ma"], settings["frequency_hz"], busy(), threading.get_ident()))

        def update(settings):
            h.updated.append(dict(settings))
            log.append(("6221", "current", settings["current_rms_ma"], busy(), threading.get_ident()))

        def first(frequency, lockins, duration):
            log.append(("lockins", "first", tuple(lockins), busy(), threading.get_ident()))
            return sample(lockins), 2

        def average(frequency, lockins, duration):
            log.append(("lockins", "read", tuple(lockins), busy(), threading.get_ident()))
            return sample(lockins)

        def off():
            log.append(("6221", "off", busy(), threading.get_ident()))
            for command in ("SOUR:WAVE:ABOR", "OUTP OFF"):
                h.fake.write(command)
        panel._configure_ppms_transport_scan = configure
        panel._update_ppms_transport_current = update
        panel._acquire_ppms_first_point = first
        panel._average_ppms_transport_sample = average
        panel._stop_ppms_transport_source = off
        panel._read_ppms_current_display = lambda: "ON"
        # The page as the user leaves it before Start.
        panel.ppms_control_safety_var.set(True)
        panel.rte_drive_target.set(held_field)
        panel.rte_magnet_rate.set(rate)
        panel.ppms_field_scan_stable_var.set("0")
        panel.ppms_acquisition_time_var.set("0.01")
        for variable, value in zip(panel.ppms_simple_range, span):
            variable.set(value)
        panel.ppms_field_scan_loop_var.set(loops)
        panel.rte_round_trip.set(round_trip)
        if outer is not None:
            for variable, value in zip(panel.rte_outer_ranges[mode], (outer,) if isinstance(outer, str) else outer):
                variable.set(value)
        # Whatever the page logged while it was set up is not the scan's.
        self.pump(h)
        log.clear()
        h.tab.ui_calls.clear()
        scan_start_windows.clear()
        return h

    def pump(self, h, until=None, limit=20000):
        """As the program's Tk thread, until nothing is left: wait for the worker, run the post_ui queue, then
        what root.after(0, ...) scheduled; the idle poll's 1 s timer stays queued."""
        for _ in range(limit):
            if until is not None and until():
                return
            try:
                # With "until", the worker may be held in a job on purpose: do not wait for it to come free.
                h.executor.submit(lambda: None).result(timeout=120 if until is None else 0.02)
            except TimeoutError:
                pass
            moved = False
            while h.ui:
                h.ui.pop(0)()
                moved = True
            ready = [item for item in h.root.pending if item[0] < 1000]
            for item in ready:
                h.root.pending.remove(item)
                item[1]()
                moved = True
            if until is not None and until():
                return
            if not moved and not h.panel.ppms_field_scan_running:
                return
        raise AssertionError("the page did not settle")

    def start(self, h):
        h.panel.start_ppms_field_scan()
        self.pump(h)

    @staticmethod
    def rows(h):
        folder = h.panel.rte_run_folder          # <folder>/<stem>/<stem>.csv
        with (folder / f"{folder.name}.csv").open(encoding="utf-8-sig", newline="") as handle:
            return list(csv.DictReader(handle))

    @staticmethod
    def events(h):
        folder = h.panel.rte_run_folder
        with (folder / f"{folder.name}.log").open(encoding="utf-8") as handle:
            return [json.loads(line) for line in handle]

    @staticmethod
    def field_commands(h):
        """Every field command the PPMS got, in order: (target, rate, approach, mode)."""
        return list(h.remote.commands)

    @staticmethod
    def moves(h):
        """The angles the page turned the rotator to, in order."""
        return [entry[2] for entry in h.log if entry[:2] == ("stage", "move")]

    @staticmethod
    def names(h, *kinds):
        return [entry[:2] for entry in h.log if entry[0] in kinds]

    def assert_held_busy(self, h):
        """The PPMS tab was held busy at every command of the scan, and is free now."""
        commands = [entry for entry in h.log if entry[0] in ("ppms", "rotator", "stage", "6221", "lockins", "sr830")]
        self.assertTrue(commands)
        self.assertEqual([entry for entry in commands if entry[-2] is not True], [], "the PPMS tab was free during these")
        self.assertIs(h.state.environment_busy, False, "the PPMS tab is free after the scan")
        self.assertIs(h.link.claimed, False)
        self.assertEqual(h.tab.ui_calls[-1], (True, False), "the PPMS tab's controls were refreshed when it was let go")
        self.assertIn((True, True), h.tab.ui_calls, "the PPMS tab's controls were refreshed when it was held")
        self.assertEqual({entry[-1] for entry in commands}, {h.worker}, "every command on the page's worker")
