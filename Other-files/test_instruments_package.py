"""The instrument drivers of instruments/: complete, the same as the programs' code, and their examples run.

No window, no instrument.  The GPIB examples are run as they are printed, against stand-ins that remember what they were
sent; they show that an example calls its driver the right way, not what a real instrument answers.
"""
import ast
import contextlib
import io
import re
import subprocess
import sys
import textwrap
import time
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import instruments  # noqa: E402

FILES = sorted(path for path in (ROOT / "instruments").glob("*.py"))
ROWS = {row[1]: row for row in (*instruments.INSTRUMENTS, *instruments.HELPERS)}


def example(module: str) -> str:
    text = ast.get_docstring(ast.parse((ROOT / "instruments" / f"{module}.py").read_text(encoding="utf-8")))
    lines = text.split("\n")
    start = next(index for index, line in enumerate(lines) if line.startswith("Example")) + 1
    code = []
    for line in lines[start:]:
        if line and not line.startswith("    ") and not line.startswith(" ") and code:
            break
        code.append(line)
    return textwrap.dedent("\n".join(line for line in code if line.startswith("    ") or not line))


class Echo:
    """A SCPI instrument that gives back what was set."""
    identity, fixed = "", {}

    def __init__(self):
        self.values, self.sent, self.timeout, self.closed = {}, [], 0, False

    def write(self, text):
        self.sent.append(text)
        for part in text.split(";") if not text.startswith("channel") else ():
            head, _space, value = part.strip().partition(" ")
            self.values[self.key(head)] = value.strip()

    @staticmethod
    def key(head):
        return head.upper().lstrip(":").removeprefix("SOUR:").removesuffix("?")

    def query(self, text):
        self.sent.append(text)
        if text == "*IDN?":
            return self.identity
        key = self.key(text.split()[0])
        if text in self.fixed:
            answer = self.fixed[text]
            return answer(self) if callable(answer) else answer
        if key in ("SYST:ERR", "STAT:QUE:NEXT", "STAT:QUE"):
            return '0,"No error"'
        value = self.values.get(key, "0")
        return {"ON": "1", "OFF": "0"}.get(value, value.removesuffix(" Hz").removesuffix(" V"))

    def read(self):
        return self.query(self.sent[-1])

    def clear(self):
        pass

    def close(self):
        self.closed = True


class SR830(Echo):
    identity = "Stanford_Research_Systems,SR830,s/n1,ver1.07"
    fixed = {"FREQ?": "137.0", "LIAS?": "0", "SNAP? 1,2,3,4,9": "5e-4,0,5e-4,0,137.0", "DDEF? 1": "0,0", "DDEF? 2": "0,0"}


class K2182(Echo):
    identity = "KEITHLEY INSTRUMENTS INC.,MODEL 2182A,1,C02"
    fixed = {":READ?": "1.25E-6"}


class K6221(Echo):
    identity = "KEITHLEY INSTRUMENTS INC.,MODEL 6221,1,D03"

    def write(self, text):
        super().write(text)
        if text == "SOUR:WAVE:INIT":     # starting a waveform turns the output on
            self.values["OUTP"] = "ON"


class K2410(Echo):
    identity = "KEITHLEY INSTRUMENTS INC.,MODEL 2410,1,C33"
    fixed = {":READ?": "0.1,1e-4,0,0,0"}


class K2000(Echo):
    identity = "KEITHLEY INSTRUMENTS INC.,MODEL 2000,1,A20"
    fixed = {":READ?": "0.5"}


class LS475(Echo):
    identity, volts = "LSCI,MODEL475,1,1.0", None
    fixed = {"UNIT?": "1", "RDGFIELD?": lambda self: f"{200.0 * bus_current():.3f}"}


class LS643(Echo):
    identity = "LSCI,MODEL643,1,1.0"
    fixed = {"RDGI?": lambda self: self.values.get("SETI", "0"), "RDGV?": "1.0", "OPST?": "2", "ERST?": "0,0", "LIMIT?": "40,10", "RATE?": lambda self: self.values.get("RATE", "1")}


class SMB(Echo):
    identity = "Rohde&Schwarz,SMB100A,1,3.1"

    def query(self, text):
        if text == "FREQ?":
            sent = next(sent for sent in reversed(self.sent) if re.match(r":?FREQ .", sent))
            number, unit = re.search(r"([\d.]+) *([GMk]?)Hz", sent).groups()
            return str(float(number) * {"G": 1e9, "M": 1e6, "k": 1e3, "": 1}[unit])
        return super().query(text)


class Kepco(Echo):
    pass


BUS = {}


def bus_current() -> float:
    supply = BUS.get("GPIB0::12::INSTR")
    return float(supply.values.get("SETI", 0)) if isinstance(supply, LS643) else 0.0


class Manager:
    session = 1

    def list_resources(self):
        return tuple(BUS)

    def open_resource(self, name):
        return BUS[name]

    def close(self):
        pass


def run(module: str, bus: dict, code: str | None = None) -> str:
    """Run an example on a bus of stand-ins; time passes at once."""
    BUS.clear()
    BUS.update(bus)
    visa = types.SimpleNamespace(ResourceManager=lambda *_a: Manager(), errors=types.SimpleNamespace(VisaIOError=OSError))
    clock = [time.monotonic()]

    def sleep(seconds):
        clock[0] += seconds

    def now():
        clock[0] += 1e-3
        return clock[0]
    named = [name for name in ROWS if name in ("keithley_2410", "keithley_6221", "kepco_4886", "visa", "ac_transport_rack", "pna")]
    loaded = [__import__(f"instruments.{name}", fromlist=["x"]) for name in named]
    out = io.StringIO()
    with contextlib.ExitStack() as patches:
        for item in loaded:
            if hasattr(item, "pyvisa"):
                patches.enter_context(mock.patch.object(item, "pyvisa", visa))
        patches.enter_context(mock.patch.object(time, "sleep", sleep))
        patches.enter_context(mock.patch.object(time, "monotonic", now))
        patches.enter_context(contextlib.redirect_stdout(out))
        exec(compile(code or example(module), module, "exec"), {"__name__": "example"})
    return out.getvalue()


class PackageTests(unittest.TestCase):
    def test_every_instrument_has_a_file_a_class_and_an_example(self):
        for module, row in ROWS.items():
            with self.subTest(module):
                for name in row[2].split(","):
                    self.assertTrue(callable(getattr(instruments, name.strip())))
                self.assertIn("disconnect()", example(module).replace("stop()", "disconnect()").replace("close()", "disconnect()"))

    def test_imports_without_vendor_packages_or_windows(self):
        block = "import sys\nfor name in 'tkinter pyvisa serial numpy pco cv2 zhinst clr PIL MultiPyVu'.split(): sys.modules[name] = None\n"
        names = [name.strip() for row in ROWS.values() for name in row[2].split(",")]
        code = block + "import instruments\n" + "\n".join(f"instruments.{name}(print)" if name not in ("KepcoBOPSerial", "SerialGaussmeter", "PPMSRotator", "MagnetSupply", "FieldPID", "read_settled_field", "VisaInstrument", "LakeShoreMagnetSupply")
                                                           else f"instruments.{name}" for name in names)
        result = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_the_drivers_are_the_programs_code(self):
        source = (ROOT / "Transport_all.py").read_text(encoding="utf-8")
        for name, module in (("STFMRSR830Controller", "sr830"), ("Keithley6221Controller", "keithley_6221"), ("Keithley2410Controller", "keithley_2410"),
                             ("AvtechPulserController", "avtech_pulser"), ("STFMRKepco4886Controller", "kepco_4886"), ("NewmarkNSCA1Controller", "newmark_stage"),
                             ("STFMRSMB100AController", "smb100a"), ("SafeVisaIdentityController", "visa"), ("MagnetKepcoBOP", "kepco_bop")):
            with self.subTest(name):
                def body(text):
                    node = next(item for item in ast.parse(text).body if getattr(item, "name", "") == name)
                    return ast.dump(node).replace("'__file__'", "'PROGRAM_FILE'")
                self.assertEqual(body(source), body((ROOT / "instruments" / f"{module}.py").read_text(encoding="utf-8")),
                                 "the program's driver changed: run Other-files/tools/build_instruments.py")

    def test_examples_name_methods_that_exist(self):
        """Every example, also those of instruments that cannot be stood in for here."""
        for module in ROWS:
            tree = ast.parse(example(module))
            package = __import__(f"instruments.{module}", fromlist=["x"])
            made = {}
            for node in ast.walk(tree):
                if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Name) and isinstance(node.targets[0], ast.Name):
                    found = getattr(instruments, node.value.func.id, None) if node.value.func.id in dir(instruments) else getattr(package, node.value.func.id, None)
                    if isinstance(found, type):
                        made[node.targets[0].id] = found
            self.assertTrue(made, module)
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) and node.func.value.id in made:
                    with self.subTest(module, method=node.func.attr):
                        method = getattr(made[node.func.value.id], node.func.attr)
                        import inspect
                        given = [None] * (len(node.args) + (0 if isinstance(inspect.getattr_static(made[node.func.value.id], node.func.attr), staticmethod) else 1))
                        inspect.signature(method).bind(*given, **{item.arg: None for item in node.keywords})

    def test_lists_and_readmes(self):
        top = (ROOT / "README.md").read_text(encoding="utf-8")
        guide = (ROOT / "instruments" / "README.md").read_text(encoding="utf-8")
        self.assertLess(top.index("## Instruments"), top.index("## Download the Windows programs"))
        for name, module, *_rest in instruments.INSTRUMENTS:
            self.assertIn(f"**{name}**", top)
            self.assertIn(f"(instruments/{module}.py)", top)
            self.assertIn(example(module).strip(), guide)
        for block in re.findall(r"```python\n(.*?)```", guide + top, re.S):
            compile(block, "readme", "exec")
        for path in FILES:
            self.assertTrue(path.stem.startswith("_") or path.stem in ROWS, path.name)


    def test_the_range_limits_of_each_lock_in_are_their_programs(self):
        """RT's MFLI steps down below 10 %, main's SR830s below 1 %: one shared name gave the SR830s 10 % without RT's delay."""
        from instruments import ac_transport_rack as rack
        text = (ROOT / "instruments" / "ac_transport_rack.py").read_text(encoding="utf-8")
        self.assertEqual((rack.LOCKIN_DOWNRANGE_FRACTION, rack.MFLI_DOWNRANGE_FRACTION), (0.01, 0.10))
        self.assertRegex(text.split("def _auto_range_mfli")[1].split("def ")[0], "MFLI_DOWNRANGE_FRACTION")
        self.assertRegex(text.split("def _auto_range(")[1].split("def ")[0], "< LOCKIN_DOWNRANGE_FRACTION")

    def test_short_names_import(self):
        for name in instruments.__all__:
            self.assertTrue(hasattr(instruments, name), name)


class ExampleTests(unittest.TestCase):
    def test_sr830(self):
        lockin = SR830()
        self.assertIn("0.0005 0.0 0.0005 0.0", run("sr830", {"GPIB0::8::INSTR": lockin}))
        self.assertGreater(lockin.sent.count("SNAP? 1,2,3,4,9"), 1, "the example must go on past a range change")
        self.assertTrue(lockin.closed)

    def test_wrong_instrument_is_refused_and_nothing_is_set(self):
        wrong = K2000()
        with self.assertRaisesRegex(RuntimeError, "is not"):
            run("sr830", {"GPIB0::8::INSTR": wrong})
        self.assertEqual([text for text in wrong.sent if text != "*IDN?"], [])
        self.assertTrue(wrong.closed)

    def test_keithley_6221(self):
        source = K6221()
        self.assertIn("0.001 False", run("keithley_6221", {"GPIB0::30::INSTR": source}))
        self.assertEqual(source.values["OUTP"], "OFF")
        self.assertIn("SOUR:WAVE:AMPL 1.414213562373e-03", source.sent)

    def test_keithley_2182a(self):
        self.assertIn("1.25e-06 V", run("keithley_2182a", {"GPIB0::7::INSTR": K2182()}))

    def test_keithley_2410(self):
        smu = K2410()
        self.assertIn("0.1 0.0001 1000.0", run("keithley_2410", {"GPIB0::24::INSTR": smu}))
        self.assertEqual((float(smu.values["VOLT"]), smu.values["OUTP"]), (0.0, "OFF"))

    def test_visa(self):
        self.assertIn("0.5", run("visa", {"GPIB0::16::INSTR": K2000()}))

    def test_lake_shore_475(self):
        self.assertIn("0.0 G", run("lakeshore_475", {"GPIB0::15::INSTR": LS475()}))

    def test_lake_shore_643(self):
        supply = LS643()
        self.assertIn("5.0 1.0 []", run("lakeshore_643_648", {"GPIB0::12::INSTR": supply}))
        self.assertEqual(float(supply.values["SETI"]), 0.0)

    def test_kepco_4886(self):
        supply = Kepco()
        run("kepco_4886", {"GPIB0::6::INSTR": supply})
        self.assertEqual(supply.sent[-2:], ["CURR 0.000000", "OUTP OFF"])
        sent = [float(text.split()[1]) for text in supply.sent if re.fullmatch(r"CURR [\d.]+", text)]
        self.assertEqual(max(sent), 1.0)
        self.assertLess(max(abs(a - b) for a, b in zip(sent, sent[1:])), 0.11, "a magnet's current goes in small steps, down as well")

    def test_field_setting(self):
        supply = LS643()
        text = run("magnet_field", {"GPIB0::12::INSTR": supply, "GPIB0::15::INSTR": LS475()})
        field = float(re.search(r"([\d.]+) G at", text).group(1))
        self.assertLessEqual(abs(field - 1000.0), 2.0)
        self.assertEqual(float(supply.values["SETI"]), 0.0)

    def test_smb100a(self):
        source = SMB()
        run("smb100a", {"GPIB0::28::INSTR": source})
        self.assertEqual(source.values["OUTPUT"], "OFF")

    def test_ac_transport_rack(self):
        source = K6221()
        self.assertIn("0.0005 0.0", run("ac_transport_rack", {"GPIB0::30::INSTR": source, "GPIB0::8::INSTR": SR830(), "GPIB0::9::INSTR": SR830()}))
        self.assertEqual(source.values["OUTP"], "OFF")

    def test_the_scan_of_the_guide(self):
        guide = (ROOT / "instruments" / "README.md").read_text(encoding="utf-8")
        code = next(block for block in re.findall(r"```python\n(.*?)```", guide, re.S) if "csv" in block)
        written = io.StringIO()
        written.close = lambda: None
        real = open
        with mock.patch("builtins.open", lambda name, *a, **k: written if name == "scan.csv" else real(name, *a, **k)):
            run("scan", {"GPIB0::24::INSTR": K2410(), "GPIB0::15::INSTR": LS475(), "GPIB0::12::INSTR": LS643()}, code)
        rows = written.getvalue().split()
        self.assertEqual((len(rows), rows[1], rows[-1]), (12, "-5,-1000.0,1000.0", "5,1000.0,1000.0"))

    def test_cell_stage_frames(self):
        from instruments import cell_stage as stage
        self.assertEqual(stage.hex_frame(stage.build_read_input_registers(4, 2)), "01 04 00 04 00 02 30 0A")
        self.assertEqual(stage.hex_frame(stage.build_write_multiple(1, stage.encode_int32_low_word_first(stage.absolute_um_to_counts(7250)))), "01 10 00 01 00 02 04 54 00 00 0B 63 94")


if __name__ == "__main__":
    unittest.main()
