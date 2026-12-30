"""Write the driver files of ``instruments/`` from the measurement programs.

    python Other-files/tools/build_instruments.py            (from the repository root)
    python Other-files/tools/build_instruments.py --check     (only compare; exit 1 when a file would change)

The programs are where the drivers are developed and used on the real instruments, so each driver class is taken
from them word for word, with the constants and helpers it needs.  Nothing is retyped.  ``DRIVERS`` says which
program (a git branch of this repository) has the newest version of each class, ``OVERLAY`` which single methods come
from another one.  The text at the top of every driver file and the short names are in ``instrument_docs.py``.

Rules: a helper only one driver needs goes into that driver's file; one that several need goes into ``_shared.py``; a
constant that differs between the programs stays with its driver, each with its own program's value.  The tool stops
rather than write a file with a name nothing defines.  A driver fixed in a program: run this again and commit.
"""
from __future__ import annotations

import ast
import builtins
import re
import subprocess
import symtable
import sys
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "instruments"
sys.path.insert(0, str(HERE))
from instrument_docs import DOCS  # noqa: E402

PPMS = "transport/ppms/"
SOURCES = {
    "main": ("main", ("Transport_all.py",)),
    "RT": ("Transport-RT", ("transport/rt/app.py",)),
    "BOX": ("Transport-RT-Switch-box", ("transport/rt/app.py",)),
    "FMR": ("Transport-FMR", ("transport/fmr/app.py",)),
    "PPMS": ("Transport-PPMS-Magnon", tuple(PPMS + name for name in (
        "protocol.py", "controllers/multivu.py", "controllers/qdinstrument.py", "controllers/environment.py",
        "engine/errors.py", "engine/motor.py", "engine/field_lifecycle.py"))),
}
# file: [(program, names)]; the first name of a file is its driver.
DRIVERS = {
    "visa": [("main", ("SafeVisaIdentityController", "acquire_shared_visa_manager", "release_shared_visa_manager", "acquire_instrument_lease",
                       "release_instrument_lease", "is_visa_timeout", "visa_operation", "short_status_error"))],
    "keithley_2410": [("main", ("Keithley2410Controller", "NonLocalVI2410Controller"))],
    "keithley_6221": [("main", ("Keithley6221Controller",))],
    "keithley_3706a": [("RT", ("Keithley3706Matrix",)), ("BOX", ("Keithley3706Matrix",))],
    "sr830": [("main", ("STFMRSR830Controller",))],
    "_labone": [("main", ("LabOneDotNetAdapter", "LabOneCAPIAdapter", "LegacyMFLIBridge"))],
    "ac_transport_rack": [("main", ("NonLocalACController",))],
    "avtech_pulser": [("main", ("AvtechPulserController",))],
    "lakeshore_643_648": [("main", ("LakeShoreMagnetSupplyController",)), ("RT", ("lakeshore_temperature_status",))],
    "lakeshore_475": [("FMR", ("STFMRGauss475Controller",))],
    "kepco_4886": [("main", ("STFMRKepco4886Controller",))],
    "magnet_field": [("main", ("MagnetSupply", "read_settled_magnet_field")), ("RT", ("MagnetFieldPID",))],
    "kepco_bop": [("main", ("MagnetKepcoBOP", "MagnetGaussMeter", "MagnetChannel"))],
    "smb100a": [("main", ("STFMRSMB100AController",))],
    "pna": [("FMR", ("STFMRPNAFMRController", "fmr_ecal_one_frequency", "fmr_backup_cal_register"))],
    "ppms": [("PPMS", ("PPMSRemoteReadbackController", "PPMSMotorDebug", "finalize_ppms_field_persistent"))],
    "newmark_stage": [("main", ("NewmarkNSCA1Controller",))],
    "thorlabs_k10cr1": [("main", ("K10CR1KinesisController",))],
    "cell_stage": [("main", ("create_motor_subsystem",))],
    "led_source": [("main", ("LEDSerialController",))],
    "pco_camera": [("main", ("CameraAcquisitionWorker",))],
}
OVERLAY = {   # (class, method): the program its newest text is in
    ("NonLocalACController", "_run_mfli_autorange"): "RT",
    ("NonLocalACController", "_auto_range_mfli"): "RT",
    ("LakeShoreMagnetSupplyController", "_wait_for"): "FMR",
}
# RT steps the MFLI's range down below 10 % (and after 3 s at least), main its SR830s below 1 %: two names in one file.
RENAME = {"LOCKIN_DOWNRANGE_FRACTION": "MFLI_DOWNRANGE_FRACTION"}     # in the methods of OVERLAY, with the value of their program
FILE_NAME = "PROGRAM_FILE"
# The programs load numpy and the camera's package together; here a PC without the camera must still have numpy.
CAMERA_IMPORTS = """try:
    import numpy as np
except ImportError:
    np = None
try:
    import pco
except ImportError as error:
    pco = None
    CAMERA_IMPORT_ERROR = error"""


def git(*arguments) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *arguments], check=True, capture_output=True, text=True, encoding="utf-8").stdout


class Program:
    def __init__(self, key: str) -> None:
        branch, files = SOURCES[key]
        self.key, self.branch = key, branch
        self.commit = git("rev-parse", "--short=7", branch).strip()
        self.nodes, self.names, self.imports = [], {}, {}
        for name in files:
            if branch == "main":       # the file on disk, which a commit of both keeps in step
                text = (ROOT / name).read_text(encoding="utf-8")
            else:
                text = git("show", f"{branch}:{name}")
            if key == "BOX":           # its pads are wired to other columns: a class of its own beside RT's
                text = text.replace("Keithley3706Matrix", "Keithley3706SwitchBox")
            self.read(text)

    def read(self, text: str) -> None:
        lines = text.split("\n")
        for node in ast.parse(text).body:
            first = min([node.lineno, *(item.lineno for item in getattr(node, "decorator_list", ()))])
            code = "\n".join(lines[first - 1:node.end_lineno])
            node.code, node.program, node.at = code, self, len(self.nodes)
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                if getattr(node, "module", None) != "__future__" and not str(getattr(node, "module", "")).startswith("transport."):
                    for alias in node.names:
                        one = ast.Import([alias]) if isinstance(node, ast.Import) else ast.ImportFrom(node.module, [alias], node.level)
                        self.imports[(alias.asname or alias.name).split(".")[0]] = ast.unparse(one)
                continue
            bound = bound_names(node)
            if not bound or "_PROGRAM_FILE" in bound or "__all__" in bound:
                continue
            if key_rename := RENAME.get(next(iter(bound))) if self.key == "RT" else None:
                node.code = node.code.replace(next(iter(bound)), key_rename)
                node = node_renamed(node, next(iter(bound)), key_rename)
                bound = {key_rename}
            self.nodes.append(node)
            for name in bound:
                self.names.setdefault(name, []).append(node)


def node_renamed(node, old, new):
    for item in ast.walk(node):
        if isinstance(item, ast.Name) and item.id == old:
            item.id = new
    return node


def bound_names(node) -> set[str]:
    if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
        return {node.name}
    if isinstance(node, ast.Assign):
        return {item.id for target in node.targets for item in ast.walk(target) if isinstance(item, ast.Name)}
    if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
        return {node.target.id}
    if isinstance(node, ast.Try):
        found = set()
        for item in [*node.body, *(s for handler in node.handlers for s in handler.body)]:
            if isinstance(item, (ast.Import, ast.ImportFrom)):
                found |= {(alias.asname or alias.name).split(".")[0] for alias in item.names}
            else:
                found |= bound_names(item)
        return found
    return set()


def used_names(node) -> set[str]:
    """The module-level names the code uses (a function's own variables are not among them)."""
    found = set()

    def walk(table, module):
        for symbol in table.get_symbols():
            if symbol.is_referenced() if module else symbol.is_global():
                found.add(symbol.get_name())
        for child in table.get_children():
            walk(child, False)
    walk(symtable.symtable(ast.unparse(node), "code", "exec"), True)
    return found


def overlaid(node, programs):
    """The class with the methods OVERLAY takes from another program."""
    pieces = {method: program for (owner, method), program in OVERLAY.items() if owner == getattr(node, "name", None)}
    node.extra = []
    if not pieces:
        return
    lines, base = node.code.split("\n"), node.lineno
    for method in sorted((m for m in node.body if getattr(m, "name", None) in pieces), key=lambda m: -m.lineno):
        other = programs[pieces[method.name]]
        owner = other.names[node.name][0]
        newer = next(m for m in owner.body if getattr(m, "name", None) == method.name)
        text = owner.code.split("\n")[newer.lineno - owner.lineno:newer.end_lineno - owner.lineno + 1]
        for old, new in RENAME.items() if other.key == "RT" else ():
            text = [line.replace(old, new) for line in text]
        lines[method.lineno - base:method.end_lineno - base + 1] = text
        node.extra.append((other, {RENAME.get(name, name) if other.key == "RT" else name for name in used_names(newer)}))
    node.code = "\n".join(lines)


def cell_stage(program) -> str:
    """The stage's driver is inside a function of the program that also makes its window: only the driver is kept."""
    outer = program.names["create_motor_subsystem"][0]
    lines, keep = outer.code.split("\n"), []
    for node in outer.body[1:]:
        if isinstance(node, ast.Return) or getattr(node, "name", "") in ("MotorApp", "self_test"):
            continue
        if isinstance(node, (ast.Import, ast.ImportFrom)) and re.search("tkinter|concurrent|queue", ast.unparse(node)):
            continue
        first = min([node.lineno, *(d.lineno for d in getattr(node, "decorator_list", ()))])
        keep.append("\n".join(lines[first - outer.lineno:node.end_lineno - outer.lineno + 1]))
    return textwrap.dedent("\n".join(keep))


def plan(programs):
    """Which definition goes into which file."""
    home, needs = {}, {}
    for file, parts in DRIVERS.items():
        for key, names in parts:
            for name in names:
                name = "Keithley3706SwitchBox" if key == "BOX" else name
                home[name] = file
    for file, parts in DRIVERS.items():
        wanted = needs[file] = {}
        if file == "cell_stage":
            continue
        todo = [(programs[key], "Keithley3706SwitchBox" if key == "BOX" else name) for key, names in parts for name in names]
        while todo:
            program, name = todo.pop()
            if name in wanted or home.get(name, file) != file:
                if name in wanted and wanted[name][0].code != program.names[name][0].code:
                    raise SystemExit(f"{file}: {name} differs between {wanted[name][0].program.key} and {program.key}: choose one")
                continue
            nodes = wanted[name] = program.names[name]
            for node in nodes:
                if not hasattr(node, "extra"):
                    overlaid(node, programs)
                replaced = {method for owner, method in OVERLAY if owner == getattr(node, "name", None)}
                parts_used = set()
                if isinstance(node, ast.ClassDef) and replaced:
                    for item in [*node.bases, *node.decorator_list, *(m for m in node.body if getattr(m, "name", None) not in replaced)]:
                        parts_used |= used_names(item)
                else:
                    parts_used = used_names(node)
                extra = [(other, item) for other, items in node.extra for item in items]
                for other, item in [*extra, *((program, item) for item in parts_used)]:   # the overlay's own constants first out
                    if item in other.names:
                        if extra and other is program and any(item == e for _o, e in extra):
                            continue
                        todo.append((other, item))
    count = {}
    for file, wanted in needs.items():
        for name, nodes in wanted.items():
            count.setdefault(name, []).append((file, "\n".join(node.code for node in nodes)))
    shared = {name for name, users in count.items() if name not in home and len(users) > 1 and len({code for _file, code in users}) == 1}
    changed = True
    while changed:        # what a shared helper needs must be shared too
        changed = False
        for name in list(shared):
            node = needs[count[name][0][0]][name][0]
            for item in used_names(node) & set(count):
                if item not in shared and item not in home:
                    shared.discard(name)
                    changed = True
    return home, needs, shared, count


def write_file(file, programs, home, needs, shared, count) -> str:
    if file == "cell_stage":
        body, wanted = cell_stage(programs["main"]), {}
    else:
        wanted = needs[file] if file != "_shared" else {name: canonical(name, needs[count[name][0][0]][name], programs) for name in shared}
    own = {name for name in wanted if file == "_shared" or name not in shared}
    nodes = {id(node): node for name in own for node in wanted[name]}
    rank = {key: index for index, key in enumerate(SOURCES)}
    keys = {id(node) for node in nodes.values()}
    if file != "cell_stage":
        ordered = in_order([node for node in sorted(nodes.values(), key=lambda n: (rank[n.program.key], n.at)) if id(node) in keys])
        body = "\n".join(tidy(node) for node in ordered)
    has_file = "__file__" in body or "_PROGRAM_FILE" in body
    body = re.sub(r"\b(_PROGRAM_FILE|__file__)\b", FILE_NAME, body)
    tree = ast.parse(body)
    defined = set().union(*(bound_names(node) for node in tree.body)) if tree.body else set()
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            defined |= {(alias.asname or alias.name).split(".")[0] for alias in node.names}
    used = used_names(tree)
    out = ['"""' + (DOCS[file]["text"].strip() if file != "_shared" else "Constants and helpers that several driver files use."), "", source_line(file, nodes.values(), programs), '"""', "from __future__ import annotations", ""]
    imports, inner = [], {}
    everything = {}
    for program in programs.values():
        everything.update({name: line for name, line in program.imports.items() if name not in everything})
    for name in sorted(used - defined):
        if file != "_shared" and name in shared and name in wanted:
            inner.setdefault("_shared", []).append(name)
        elif name in home and home[name] != file:
            inner.setdefault(home[name], []).append(name)
        elif name == FILE_NAME:
            inner.setdefault("_paths", []).append(name)
        elif name in everything:
            imports.append(everything[name])
    out += sorted(set(imports), key=lambda line: (line.startswith("from"), line))
    for module, names in sorted(inner.items()):
        out.append(f"from .{module} import {', '.join(sorted(names))}")
    out += ["", body.strip("\n"), ""]
    if file != "_shared":
        for short, name in DOCS[file].get("names", {}).items():
            out.append(f"{short} = {name}")
    text = "\n".join(out).rstrip("\n") + "\n"
    check(file, text)
    return text


def canonical(name, nodes, programs):
    """The main program's own copy of a shared definition when it has the same one, so their order is one program's order."""
    mine = programs["main"].names.get(name, ())
    if [node.code for node in mine] != [node.code for node in nodes]:
        return nodes
    for node in mine:
        node.extra = getattr(node, "extra", [])
    return mine


def tidy(node) -> str:
    code = node.code
    if isinstance(node, ast.Try) and "import pco" in code:
        return CAMERA_IMPORTS
    if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
        return "\n\n" + code + "\n"
    return code


def in_order(nodes):
    """Program order, but a value needed while the file is read comes before its user."""
    by_name = {name: node for node in nodes for name in bound_names(node)}
    done, out = set(), []

    def place(node):
        if id(node) in done:
            return
        done.add(id(node))
        if isinstance(node, ast.FunctionDef):
            early = [*node.decorator_list, *node.args.defaults, *(d for d in node.args.kw_defaults if d)]
        elif isinstance(node, ast.ClassDef):
            early = [*node.decorator_list, *node.bases]
            for item in node.body:
                early += [*item.decorator_list, *item.args.defaults, *(d for d in item.args.kw_defaults if d)] if isinstance(item, ast.FunctionDef) else [item]
        else:
            early = [node]
        for name in sorted(set().union(set(), *(used_names(item) for item in early))):
            if name in by_name:
                place(by_name[name])
        out.append(node)
    for node in nodes:
        if not isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            place(node)
    for node in nodes:
        place(node)
    return out


def source_line(file, nodes, programs) -> str:
    keys = {"main"} if file == "cell_stage" else {node.program.key for node in nodes} | {other.key for node in nodes for other, _names in getattr(node, "extra", ())}
    places = ", ".join(f"{SOURCES[key][0]}" for key in SOURCES if key in keys)
    return f"Generated by Other-files/tools/build_instruments.py from the program(s) on: {places}.\nChange the driver there and run the tool again; do not edit this file by hand."


def check(file, text) -> None:
    tree = ast.parse(text)
    known = set(dir(builtins)) | {"__file__", "__name__"}
    for node in tree.body:
        known |= bound_names(node) | {handler.name for handler in getattr(node, "handlers", ()) if handler.name}
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            known |= {(alias.asname or alias.name).split(".")[0] for alias in node.names}
    missing = set()

    def walk(table):
        for symbol in table.get_symbols():
            if symbol.is_global() and symbol.is_referenced() and symbol.get_name() not in known:
                missing.add(symbol.get_name())
        for child in table.get_children():
            walk(child)
    walk(symtable.symtable(text, file, "exec"))
    if missing:
        raise SystemExit(f"{file}: nothing defines {', '.join(sorted(missing))}")
    if re.search(r"^\s*(import tkinter|from tkinter)", text, re.M):
        raise SystemExit(f"{file}: needs tkinter; a driver must not")
    # A name rebound with "global" must not have been imported into another file (that copy would go stale).
    write_file.rebound = getattr(write_file, "rebound", {})
    write_file.rebound[file] = {name for item in ast.walk(tree) if isinstance(item, ast.Global) for name in item.names}


def guides(files) -> tuple[str, str]:
    """instruments/README.md, and the main README with its table of instruments: both from the same list and the files' own text."""
    listing = {}
    exec(compile((OUT / "__init__.py").read_text(encoding="utf-8"), "instruments", "exec"), listing)

    def table(folder):
        rows = ["| Instrument | Driver file | Class | Usual address | What it does |", "|---|---|---|---|---|"]
        for name, module, classes, address, what in listing["INSTRUMENTS"]:
            shown = ", ".join(f"`{item.strip()}`" for item in classes.split(","))
            rows.append(f"| **{name}** | [`{module}.py`]({folder}{module}.py) | {shown} | {address} | {what} |")
        return "\n".join(rows)

    def helpers(folder):
        rows = ["| Helper | File | Name | What it does |", "|---|---|---|---|"]
        for name, module, classes, what in listing["HELPERS"]:
            shown = ", ".join(f"`{item.strip()}`" for item in classes.split(","))
            rows.append(f"| {name} | [`{module}.py`]({folder}{module}.py) | {shown} | {what} |")
        return "\n".join(rows)

    sections = []
    for row in (*listing["INSTRUMENTS"], *listing["HELPERS"]):
        text = files.get(f"{row[1]}.py") or (OUT / f"{row[1]}.py").read_text(encoding="utf-8")
        doc = ast.get_docstring(ast.parse(text)).split("\nGenerated by ")[0].split("\nA small wrapper written by hand")[0]
        parts, code = [], []
        for line in [*doc.strip().split("\n"), "end"]:
            if line.startswith("    ") or code and not line:
                code.append(line)
                continue
            if code:
                parts += ["```python", *textwrap.dedent("\n".join(code)).strip("\n").split("\n"), "```", ""]
                code = []
            parts.append(line)
        parts.pop()
        sections.append(f"## {row[0]}\n\nFile: [`{row[1]}.py`]({row[1]}.py)\n\n" + re.sub(r"\n{3,}", "\n\n", "\n".join(parts)).strip())
    guide = (HERE / "instruments_guide.md").read_text(encoding="utf-8")
    guide = guide.replace("{{TABLE}}", table("")).replace("{{HELPERS}}", helpers("")).replace("{{SECTIONS}}", "\n\n".join(sections))
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    start, end = "<!-- instruments: written by Other-files/tools/build_instruments.py -->", "<!-- end of instruments -->"
    if readme.count(start) != 1 or readme.count(end) != 1:
        raise SystemExit("README.md: the two marker lines of the instrument table are missing")
    before, rest = readme.split(start)
    return guide, before + start + "\n" + table("instruments/") + "\n" + end + rest.split(end)[1]


def main(arguments) -> int:
    programs = {key: Program(key) for key in SOURCES}
    home, needs, shared, count = plan(programs)
    files = {f"{file}.py": write_file(file, programs, home, needs, shared, count) for file in (*DRIVERS, "_shared")}
    for name, text in files.items():
        for node in ast.parse(text).body:
            if isinstance(node, ast.ImportFrom) and node.level and node.module in write_file.rebound:
                stale = {alias.name for alias in node.names} & write_file.rebound[node.module]
                if stale:
                    raise SystemExit(f"{name}: imports {stale}, which {node.module} rebinds")
    guide, readme = guides(files)
    files["README.md"] = guide
    commits = ", ".join(f"{program.branch} {program.commit}" for program in programs.values() if program.key != "main")
    changed = [name for name, text in files.items() if not (OUT / name).is_file() or (OUT / name).read_text(encoding="utf-8") != text]
    if (ROOT / "README.md").read_text(encoding="utf-8") != readme:
        changed.append("../README.md")
    if "--check" in arguments:
        print("up to date" if not changed else f"would change: {', '.join(changed)}")
        return int(bool(changed))
    OUT.mkdir(exist_ok=True)
    for name, text in files.items():
        (OUT / name).write_text(text, encoding="utf-8")
        print(f"instruments/{name}: {text.count(chr(10))} lines{'' if name in changed else ' (unchanged)'}")
    (ROOT / "README.md").write_text(readme, encoding="utf-8")
    print(f"_shared.py holds {len(shared)} names; taken from {commits}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
