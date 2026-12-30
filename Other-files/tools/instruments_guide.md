# Instrument drivers

One Python file per instrument. The code is the code of the measurement programs in this repository, where it runs on
the real instruments; only the wrapping is new.

{{TABLE}}

{{HELPERS}}

## How to use a driver

1. Copy the `instruments` folder next to your program (or work in this repository) and import by name:
   `from instruments import SR830`. Python 3.10 or newer, Windows for the vendor DLLs.
2. `pip install pyvisa pyserial numpy`, and a VISA library (NI-VISA or Keysight IO Libraries) for GPIB. Each section
   below says what else its instrument needs.
3. Every driver follows the same pattern:

```python
driver = SomeInstrument(print)      # the logger: print, or any function that takes one line of text
try:
    driver.connect("GPIB0::8::INSTR")
    ...                             # set, wait, read
finally:
    driver.disconnect()             # `close()` for the serial MOKE magnets, `stop()` for the camera
```

## Rules (people and AI assistants)

- **Call the driver's methods; do not send your own commands around them.** Most check limits, read back what was set and
  raise an exception when the instrument disagrees (the sample stage checks no limits). Do not catch that exception and carry on.
- **Always end with the `finally`.** `disconnect()` turns off the outputs of the sources and ramps a Lake Shore magnet
  supply to zero. Exceptions are named in the examples: a KEPCO goes to 0 A in one jump, so step down
  first; the serial KEPCO needs `set_current(0.0)`; the matrix, the LED source, the sample stage and the PPMS stay as they are.
- **Use only the addresses you were given.** They are usual addresses, not certain ones: two instruments in the table can
  have the same one. Never try COM ports or GPIB addresses one after another to find an instrument.
- **Units are in the names**: `_a`, `_v`, `_hz`, `_s`, `_dbm`, `_oe`, `_g`, `_deg`. Two exceptions to watch: an AC current
  is RMS, and `ACTransportRack` takes mA.
- **Magnets**: change the current in small steps or with a ramp. Never switch the 3706A matrix with a source on.
- **After changing a value, wait** (lock-in: 5 or more time constants) before reading. The drivers do not wait for you
  unless the example says so.
- **One program at a time.** An instrument that another program of this repository has connected on the same PC is refused:
  disconnect it there.
- **Try new code without the sample first**, with the smallest current, voltage and power. Limits in the drivers protect
  the instruments, not a sample.
- Two threads may share a driver of a GPIB instrument (each has a `lock`), but not the Newmark stage.

## A small scan

Resistance against magnetic field, with the Lake Shore supply, the gaussmeter and the SourceMeter:

```python
import csv
import time
from instruments import Keithley2410, LakeShore475, LakeShoreMagnetSupply

smu, gaussmeter, magnet = Keithley2410(print, model="2410"), LakeShore475(print), LakeShoreMagnetSupply(print, "643")
try:
    smu.connect("GPIB0::24::INSTR", compliance_a=1e-3)
    gaussmeter.connect("GPIB0::15::INSTR")
    magnet.connect("GPIB0::12::INSTR")
    smu.initialize_resistance(1e-4)             # A: sources this current, measures the voltage
    with open("scan.csv", "w", newline="") as file:
        table = csv.writer(file)
        table.writerow(["magnet_current_A", "field_G", "resistance_ohm"])
        for amperes in range(-5, 6):
            magnet.ramp_to(amperes, 1.0)
            time.sleep(1.0)
            field = gaussmeter.value_in_gauss(gaussmeter.read_field())
            table.writerow([amperes, field, smu.read_voltage_current_resistance()[2]])
finally:
    for driver in (smu, magnet, gaussmeter):
        try:
            driver.disconnect()
        except Exception as error:
            print("CHECK THE INSTRUMENT:", error)
```

{{SECTIONS}}

## Adding or fixing a driver

Most files here are generated. Fix a driver in the program it comes from (the end of the text at the top of each file
says which), then run

```
python Other-files/tools/build_instruments.py
```

from the top folder of the repository, with the program branches fetched. The text at the top of a file is in
`Other-files/tools/instrument_docs.py`, this page in `Other-files/tools/instruments_guide.md`, and the list of instruments
in `instruments/__init__.py`. Written by hand: `__init__.py`, `_paths.py`, `keithley_2182a.py` and `zurich_mfli.py`. For a new
GPIB instrument start from `VisaInstrument` in [`visa.py`](visa.py).
