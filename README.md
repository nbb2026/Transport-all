# Transport-PPMS-Magnon

The PPMS program ([Transport-PPMS](https://github.com/nbb2026/Transport-all/tree/Transport-PPMS))
with the measurement tabs of [Transport-RT](https://github.com/nbb2026/Transport-all/tree/Transport-RT):
harmonic Hall, switching and resistance measurements in a Quantum Design PPMS
with a Keithley 6221 source, SR830 lock-ins and a Zurich MFLI, where the field
is the PPMS magnet and the angle is the PPMS rotator (user, 2026-12-05:
"rename the program to Transport-PPMS-Magnon. Like RT, add these part in the
program also. Replace the angle control with PPMS its own pls. The most left
part is PPMS.").

It runs without `Transport_all.py`. Everything it needs is in this branch:
the entry script [`Transport_PPMS_Magnon.py`](Transport_PPMS_Magnon.py) and the
[`transport`](transport) package beside it.

This is the `Transport-PPMS-Magnon` branch (named `PPMS-Magnon` until 2026-12-07; branch, program and exe were `Transport-PPMS2-Magnon` from that night to 2026-12-20, user: "change the name of PPMS2-Magnon to PPMS-Magnon in all position pls"), cut from `Transport-PPMS` on 2026-12-05.

## Running it

**Windows .exe (no Python needed).** Download from the release
[Transport_PPMS_Magnon v1.0](https://github.com/nbb2026/Transport-all/releases/tag/ppms-magnon-v1.0):

- `Transport_PPMS_Magnon.exe`: one file. Put it in a folder you keep and
  double-click it.
- `Transport_PPMS_Magnon-folder.zip`: the same program as one folder, which starts
  faster. Unzip it and double-click `Transport_PPMS_Magnon\Transport_PPMS_Magnon.exe`; keep
  the `_internal` folder beside it.

Both are rebuilt on eligible pushes in the upstream repository and its forks.
Only successful builds of the official `nbb2026/Transport-all` `Transport-PPMS-Magnon`
branch are published to GitHub Releases. Fork builds remain downloadable from
Actions as the `Transport_PPMS_Magnon-windows-x64` artifact. The official release
notes give the commit and the SHA-256 of each file. The version is this
program's own (`APP_VERSION` in [`transport/ppms/ui/theme.py`](transport/ppms/ui/theme.py), matched by `version` in `pyproject.toml`), not the main
program's. Raising it starts a new release, once the owner has pushed the tag
`ppms-magnon-v<version>` (only the owner can make tags in this repository).

**From the source (64-bit Python 3.11):**

```bash
python -m pip install -r requirements.txt
```

```bash
python Transport_PPMS_Magnon.py
```

**As a package:** `pip install` the wheel built from `pyproject.toml`, then
start it with the `transport-ppms-magnon` command.

Still needed on the measuring PC, outside the program: NI-VISA and the GPIB
driver, LabOne for the Zurich MFLI, and MultiVu / QDInstrument for the PPMS.
`QDInstrument.dll` kept beside the main program goes beside this one. An MFLI
on LabOne 18.12 needs the Python 3.7 bridge from
[`Other-files/INSTALL_MFLI_LABONE_18_12.bat`](Other-files/INSTALL_MFLI_LABONE_18_12.bat).

## Keeping the lab computer's exe up to date

[`Update_Transport_PPMS_Magnon.bat`](Update_Transport_PPMS_Magnon.bat) puts the newest
`Transport_PPMS_Magnon.exe` into the folder the `.bat` is in (user, 2026-11-27). Copy
it once into the folder the program is kept in and double-click it:

- It reads this branch's version and the SHA-256 of that version's exe from
  GitHub. If the exe in the folder already has that SHA-256, nothing happens.
- If `Transport_PPMS_Magnon.exe` is running, nothing is changed (a measurement may be
  running): close the program and run it again.
- Otherwise it downloads the exe, checks its SHA-256, puts it in place and
  deletes the old one (user, 2026-11-27). A download that fails or does not
  match changes nothing: the old exe stays.

It uses only `curl`, `certutil` and `tasklist`, which are parts of Windows 10
and 11; nothing is installed. `Update_Transport_PPMS_Magnon.bat start` also starts the
program afterwards (or set `START_AFTER=1` in the file and use it as the
shortcut); `quiet` does not wait for a key. It is also a file of the release,
beside the exe. Tests: `test_update_bat.py`.

## What is in the window

Nine tabs: **PPMS**, then **SHHV-angle, SHHV-field, Switch-IP, NLH, IV, AHE, Switch-OOP**,
then **Log** (the PHE tab was removed on 2026-12-21).

- **PPMS**: the page as in Transport-all, with the same scans (field, angle,
  temperature, current, frequency and their combinations), the PPMS macro,
  the motor controls, the helium history and warning, the SR830 time-constant
  control, and the Zurich with one or several harmonics. Files, columns, run
  logs and start questions are the main program's.
- **SHHV-angle … Switch-OOP** (SHHV-angle was SHHV, SHHV-field was SSE, until 2026-12-21): the measurement tabs of Transport-RT (one page; each
  tab keeps its own scans and boxes). Here the field is the PPMS magnet, typed
  and saved in Oe, and the angle is the PPMS rotator; both go through the PPMS
  tab's connection, so connect the PPMS there first. There is no magnet supply,
  gaussmeter or motor to connect in these tabs.
  - The PPMS tab and these tabs take turns: while one runs a scan, a macro, a
    command or a rotator move, the other refuses to start, and says why.
  - A scan that sets the field needs the PPMS tab's safety tick as well as its
    own. Each field is reached Driven at the "Rate Oe/s" of the page (100 at
    start, below 150), then set Persistent at that field and measured only once
    the PPMS reports Persistent (since 2026-12-07; the PPMS tab's own field
    scans do the same at every field point); at the end of the scan the field
    goes to 0 Oe and Persistent. A scan that does not set the field leaves it
    as it was.
  - The rotator turns in steps of at most 0.9°, with the PPMS tab's slow-down
    code. It has no stop command: Stop takes effect after the step under way.
  - The saved columns keep the names of Transport-RT (the analysis scripts read
    them): `measured_field_g` holds the PPMS field in Oe, the stage columns the
    rotator angle.
  - The page is generated: `tools/extract_app.py tools/magnon_host.py
    ../Transport_all.py` writes `transport/magnon/app.py`.
- **Log**: the communication log, with pause, copy and save.

Closing the window switches the 6221 output off and disconnects the
instruments. If a field scan is running, it first asks the PPMS to zero the
field.

**Beside Transport_all or another Transport program:** both can be open at
once. An instrument one program has connected is refused to the others, with
the holder's name, until it is disconnected there (a named object of Windows
per instrument address; it goes when the holder disconnects, closes or dies).

## How it is put together

| Part | What it holds |
|---|---|
| [`Transport_PPMS_Magnon.py`](Transport_PPMS_Magnon.py) | The entry script: starts `transport.ppms.app.main`. |
| [`transport/ppms/app_shell.py`](transport/ppms/app_shell.py), [`state.py`](transport/ppms/state.py), [`ui/`](transport/ppms/ui) | The application shell, the single-owner application state, and the UI panel/theme/dialogs (`app.py` is a thin facade). |
| [`transport/ppms/protocol.py`](transport/ppms/protocol.py) | PPMS limits and the checks of field and temperature commands. |
| [`transport/ppms/controllers`](transport/ppms/controllers) | Instrument controllers (VISA/lease, SR830, Zurich MFLI, QDInstrument, MultiPyVu, remote environment). |
| [`transport/ppms/engine`](transport/ppms/engine) | Hardware- and Tk-independent scan planning, macro parsing, and validation helpers. |
| [`transport/core`](transport/core) | Scan sequences, the run recorder (run folder, live CSV, JSON-lines log), and the end-of-scan zeroing and close hand-off. |
| [`transport/common`](transport/common) | Harmonic planning, lock-in settling, and the check of the 6221 / SR830 scan settings. |

### Standalone package authority

The `Transport-PPMS-Magnon` branch (`transport/ppms`, `transport/common`, `transport/core`)
is the sole authoritative source for this application. Edit the package modules
directly; the former `tools/extract_app.py` generator has been retired.

## What the program saves, and under which names

One rule since 2026-11-28 (the same on the four programs):

- A scan's run is `<folder>/<name>/` (`<name>_01`, ... when taken) with
  `<name>.csv` (one row per point), `<name>.log` (JSON lines) and
  `<name>_plots_snapshot.png`; a blank name is `PPMS_<date>_<time>`. The run's
  recorder is the only writer of the CSV and the log (the main program's
  second writer, used when no run is open, is not in this program).
- Save CSV as suggests `<name>_copy.csv` in the run folder.
- The program log is suggested as `Transport_PPMS_Magnon_log_<date>_<time>.txt`.
- `PPMS_He_history.csv`, beside the program, and a macro's `.seq` file are not
  a run's files and are as they were.
- The names of the CSV's columns and of the log's fields are unchanged.

## Tests

Measurement tests are offline; no real instrument or VISA session is opened.
Updater tests use a loopback stand-in release; live release checks are opt-in.

All formal test execution (the `Other-files` suite, targeted/single-module tests,
`--no-gui` runs, and `Other-files/ci/ppms_checks.py` layout checks) runs on
GitHub Actions rather than on a local machine:

- Push to your PR branch to run [`.github/workflows/ppms-tests.yml`](.github/workflows/ppms-tests.yml)
  on Linux (Xvfb) and Windows, and [`.github/workflows/ppms-windows-exe.yml`](.github/workflows/ppms-windows-exe.yml)
  for the Windows executable.
- Test entrypoints (`pytest`, `Other-files/ci/run_suite.py`, and
  `Other-files/ci/ppms_checks.py`) fail fast locally unless
  `TRANSPORT_ALLOW_LOCAL_TESTS=1` is set with explicit user authorization.
- Locally, only read-only inspection and static checks (`git diff --check`,
  `python3 -m compileall -q transport`) are run by default.

On GitHub Actions, the runner executes:

```bash
cd Other-files
python ci/run_suite.py
```

- The main program's PPMS tests, run against this application. Tests of other
  pages in the same files were historically separated with
  `tools/prune_tests.py` (now retired).
- Jiaze Li's tests of the package modules.
- `Other-files/ci/ppms_checks.py` builds the real window on GitHub's machines
  at the lab PC's screen sizes and saves screenshots.

Passing tests are not hardware acceptance: nothing here has been run on the
PPMS.

## More

- [`Other-files/README_PPMS_SIMPLE_MODES.md`](Other-files/README_PPMS_SIMPLE_MODES.md),
  [`Other-files/README_PPMS_NESTED.md`](Other-files/README_PPMS_NESTED.md):
  the scan modes.
- [`Other-files/PPMS_Macro_README.md`](Other-files/PPMS_Macro_README.md): the
  macro.
- [`Other-files/README_PPMS_MOTOR_DEBUG.md`](Other-files/README_PPMS_MOTOR_DEBUG.md):
  the motor.

License: GNU GPL v3.0 ([LICENSE](LICENSE)).
