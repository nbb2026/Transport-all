# Instrument drivers

One Python file per instrument. The code is the code of the measurement programs in this repository, where it runs on
the real instruments; only the wrapping is new.

| Instrument | Driver file | Class | Usual address | What it does |
|---|---|---|---|---|
| **Keithley 2400 / 2410 SourceMeter** | [`keithley_2410.py`](keithley_2410.py) | `Keithley2410` | `GPIB0::24::INSTR` | Source a voltage and measure the current; measure a resistance |
| **Keithley 6221 current source** | [`keithley_6221.py`](keithley_6221.py) | `Keithley6221` | `GPIB0::30::INSTR` | DC, AC sine and DC pulses |
| **Keithley 2182A nanovoltmeter** | [`keithley_2182a.py`](keithley_2182a.py) | `Keithley2182A` | `GPIB0::7::INSTR` | DC voltage |
| **Keithley 3706A switch matrix (3730 card)** | [`keithley_3706a.py`](keithley_3706a.py) | `Keithley3706A` | `GPIB0::16::INSTR` | Choose the pads for I+, I-, V+, V- |
| **Stanford SR830 lock-in** | [`sr830.py`](sr830.py) | `SR830` | `GPIB0::8::INSTR` (also 9, 10) | X, Y, R, phase; auto-range; auto-phase |
| **Zurich MFLI lock-in** | [`zurich_mfli.py`](zurich_mfli.py) | `ZurichMFLI` | `dev4435`, `dev4414` | X, Y, R, phase; auto-range |
| **Avtech pulse generator** | [`avtech_pulser.py`](avtech_pulser.py) | `AvtechPulser` | `GPIB0::8::INSTR` | Single ns to µs voltage pulses, pulse trains |
| **Lake Shore 643 / 648 magnet supply** | [`lakeshore_643_648.py`](lakeshore_643_648.py) | `LakeShoreMagnetSupply` | `GPIB0::12::INSTR` / `GPIB0::10::INSTR` | Ramp the magnet current, zero it |
| **Lake Shore 475 gaussmeter** | [`lakeshore_475.py`](lakeshore_475.py) | `LakeShore475` | `GPIB0::15::INSTR` (also 12) | Magnetic field |
| **KEPCO BOP 20-10 with 4886 interface** | [`kepco_4886.py`](kepco_4886.py) | `Kepco4886` | `GPIB0::6::INSTR` | Magnet current or voltage |
| **KEPCO BOP (serial) and its gaussmeter** | [`kepco_bop.py`](kepco_bop.py) | `KepcoBOPSerial`, `SerialGaussmeter` | `COM14` + `COM13`, `COM12` + `COM15` | MOKE magnets: set current, read field |
| **R&S SMB100A microwave source** | [`smb100a.py`](smb100a.py) | `SMB100A` | `GPIB0::28::INSTR` | Microwave frequency and power, AM modulation |
| **Keysight PNA network analyser** | [`pna.py`](pna.py) | `PNA` | `GPIB0::16::INSTR` | S-parameters at one frequency, ECal |
| **Quantum Design PPMS** | [`ppms.py`](ppms.py) | `PPMS`, `PPMSRotator` | IP address of the MultiVu PC | Temperature, field, rotator angle |
| **Newmark rotation stage (NSC-A1)** | [`newmark_stage.py`](newmark_stage.py) | `NewmarkStage` | USB, `auto` | Turn the magnet or sample stage |
| **Thorlabs K10CR1 rotation mount** | [`thorlabs_k10cr1.py`](thorlabs_k10cr1.py) | `K10CR1` | serial number on the mount | Home, move to an angle |
| **Cell-VSDM sample stage** | [`cell_stage.py`](cell_stage.py) | `CellStage` | `COM4` | Home, move in µm (Modbus) |
| **LED light source** | [`led_source.py`](led_source.py) | `LEDSource` | `COM5` | Current and mode of each channel |
| **PCO camera** | [`pco_camera.py`](pco_camera.py) | `PCOCamera` | USB | Live frames, background subtraction, averaging |

| Helper | File | Name | What it does |
|---|---|---|---|
| 6221 + lock-ins + 2182A together | [`ac_transport_rack.py`](ac_transport_rack.py) | `ACTransportRack` | The AC transport set-up: 6221 sine, SR830 and MFLI harmonics, read as one |
| Set a magnetic field | [`magnet_field.py`](magnet_field.py) | `MagnetSupply`, `FieldPID`, `read_settled_field` | Reach a field in G with a magnet supply and a gaussmeter |
| Any other GPIB instrument | [`visa.py`](visa.py) | `VisaInstrument` | Connect with an identity check; base class for a new driver |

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

## Keithley 2400 / 2410 SourceMeter

File: [`keithley_2410.py`](keithley_2410.py)

Keithley 2400 / 2410 SourceMeter: source a voltage and measure the current, or measure a resistance.

Address: GPIB0::24::INSTR.  Units: V, A, ohm.  Needs: pyvisa and a VISA library.

Example:

```python
from instruments import Keithley2410

smu = Keithley2410(print, model="2410")             # "2400" or "2410": it must match the instrument
try:
    smu.connect("GPIB0::24::INSTR", compliance_a=1e-3)       # current limit
    smu.enable_output(max_abs_voltage=5.0)          # the largest voltage of the scan: it chooses the range
    for volts in (0.0, 1.0, 2.0, 5.0):
        smu.set_voltage(volts)
        voltage, current, resistance = smu.read_voltage_current_resistance()
        print(voltage, current, resistance)
    smu.zero_voltage()
    smu.output_off()
finally:
    smu.disconnect()                                # also sets 0 V and turns the output off
```

In this mode only the current is measured: the voltage read is the one that was set, and voltage and resistance are wrong
once the current is at the limit (compare it with compliance_a).
To measure a resistance use initialize_resistance(1e-4) instead of enable_output and set_voltage: it sources a current
(1 nA to 1 mA) and measures the voltage and the current.
Keithley2410IV is the driver of the programs' I-V and write-pulse scans (start_iv_sweep, apply_voltage_pulse, start_resistance).

## Keithley 6221 current source

File: [`keithley_6221.py`](keithley_6221.py)

Keithley 6221 current source: DC, AC sine and DC pulses.

Address: GPIB0::30::INSTR.  Units: A, Hz, V, s.  An AC current is the RMS value.  Needs: pyvisa and a VISA library.

Example:

```python
import time
from instruments import Keithley6221

source = Keithley6221(print)
try:
    source.connect("GPIB0::30::INSTR", compliance_v=10.0)    # resets the 6221, output off
    state = source.set_continuous_output("DC", 1e-3, 0.0, 10.0)     # mode, A, Hz (not used for DC), compliance V
    print(state["current_a"], state["in_compliance"])
    source.set_continuous_output("AC", 1e-3, 137.0, 10.0)           # 1 mA RMS sine at 137 Hz
    source.output_off()
    pulse = source.set_dc_pulse(5e-3, 1e-3, 10.0, 1)         # A, pulse width s, compliance V, number of pulses
    time.sleep(pulse["total_time_s"])               # it returns at once: wait, or disconnect() cuts the pulses off
finally:
    source.disconnect()                             # output off
```

With a lock-in, use ACTransportRack (ac_transport_rack.py): it also sends the reference (phase marker) to the lock-in.

## Keithley 2182A nanovoltmeter

File: [`keithley_2182a.py`](keithley_2182a.py)

Keithley 2182A nanovoltmeter: DC voltage, channel 1 or 2.

Address: GPIB0::7::INSTR.  Needs: pyvisa and a VISA library.

Example:

```python
from instruments import Keithley2182A

meter = Keithley2182A(print)
try:
    meter.connect("GPIB0::7::INSTR")
    meter.configure(channel=1, nplc=1.0)      # resets the meter: autorange, autozero on
    print(meter.read(), "V")
finally:
    meter.disconnect()
```

## Keithley 3706A switch matrix (3730 card)

File: [`keithley_3706a.py`](keithley_3706a.py)

Keithley 3706A with a 3730 matrix card: choose which sample pads are I+, I-, V+ and V-.

Address: GPIB0::16::INSTR.  Needs: pyvisa and a VISA library.
Turn every current and voltage source off before apply(): the relays must not switch a live current.

Example:

```python
from instruments import Keithley3706A

matrix = Keithley3706A(print)
try:
    matrix.connect("GPIB0::16::INSTR")
    matrix.apply({"I+": 11, "I-": 13, "V+": 12, "V-": 14})   # pad numbers; "" leaves a line open
    found, extra = matrix.pads()                    # read back from the instrument
    print(found, extra)
    matrix.apply({"I+": "", "I-": "", "V+": "", "V-": ""})   # open all
finally:
    matrix.disconnect()                             # the relays stay as they are
```

Keithley3706A: pad n is on column n of the card.  Keithley3706ASwitchBox: the same for the switch box, whose pads 12 and
14 are on columns 1 and 16.

## Stanford SR830 lock-in

File: [`sr830.py`](sr830.py)

Stanford Research SR830 lock-in amplifier, with an external reference.

Address: GPIB0::8::INSTR, 9 or 10.  Units: V, Hz, degrees.  Needs: pyvisa and a VISA library.

Example:

```python
import time
from instruments import SR830

lockin = SR830(print)
try:
    lockin.connect("GPIB0::8::INSTR")
    lockin.configure(time_constant_code=8)          # 100 ms; see below for the rest it sets
    lockin.wait_for_reference(137.0)                # raises when REF IN is not locked to 137 Hz
    for attempt in range(30):
        time.sleep(1.0)                             # 10 time constants
        sample = lockin.read_sample(137.0)          # moves the range one step when it does not fit
        if sample["measurement_valid"]:             # locked, no overload, range not just changed
            print(sample["x_v"], sample["y_v"], sample["r_v"], sample["phase_deg"])
            break
finally:
    lockin.disconnect()
```

configure() sets first harmonic, input A, AC coupling, floating shield, and the time constant (time_constant_code is the
SR830's OFLT code: 8 is 100 ms, 9 is 300 ms, 10 is 1 s, the default).
For another harmonic or input A-B use ACTransportRack (ac_transport_rack.py), or write to lockin.instrument yourself.
auto_phase() runs the lock-in's Auto Phase and returns the phase.

## Zurich MFLI lock-in

File: [`zurich_mfli.py`](zurich_mfli.py)

Zurich Instruments MFLI lock-in amplifier, with an external reference.

Device: "dev4435" or "dev4414" (the name on the instrument, not a VISA address).  Needs: LabOne on the PC, or the
zhinst package.  connect() tries the LabOne interfaces one after another and uses the first that answers.

Example (first harmonic of a 137 Hz signal, reference on the rear Aux Input 1):

```python
import time
from instruments import ZurichMFLI

lockin = ZurichMFLI(print)
try:
    lockin.connect("dev4435")
    lockin.configure(harmonic=1, reference_source="Aux Input 1", timeconstant_s=0.3)
    lockin.read(137.0, first=True)            # the first reading only sets the input range
    time.sleep(3.0)                           # 10 time constants
    sample = lockin.read(137.0)
    if sample["reference_valid"] and not sample["auto_range"]:
        print(sample["X"], sample["Y"], "V")
finally:
    lockin.disconnect()
```

reference_source is "Aux Input 1", "Aux Input 2", "Trigger In 1" or "Trigger In 2".  A sample whose "auto_range" is not
empty was taken just before the range changed: wait a few time constants and read again.

Not checked on the instrument: a harmonic above 1 on an MFLI without the MF-MD option (dev4435).

## Avtech pulse generator

File: [`avtech_pulser.py`](avtech_pulser.py)

Avtech pulse generator: single voltage pulses of 1 ns to 5 µs, up to 100 V.

Address: GPIB0::8::INSTR (the same as an SR830: only one of them on the bus).  Needs: pyvisa and a VISA library.

Example:

```python
from instruments import AvtechPulser

pulser = AvtechPulser(print)
try:
    pulser.connect("GPIB0::8::INSTR")               # trigger on hold, output off
    result = pulser.single_pulse(20.0, 100e-9)      # V, s: sets, reads back, fires once, output off
    print(result["amplitude_v"], result["width_s"], result["overload"])
    pulser.pulse_train(20.0, 100e-9, 5, gap_s=1.0)  # five pulses, 1 s apart
finally:
    pulser.disconnect()
```

AvtechPulseError says in .fired whether a pulse may have gone out before the error.

## Lake Shore 643 / 648 magnet supply

File: [`lakeshore_643_648.py`](lakeshore_643_648.py)

Lake Shore 643 / 648 electromagnet power supply: ramp the current and bring it back to zero.

Address: GPIB0::12::INSTR (643), GPIB0::10::INSTR (648).  Units: A, A/s.  Needs: pyvisa and a VISA library.
A magnet is an inductor: change its current only with ramp_to() and zero(), never by cutting the output.

Example:

```python
from instruments import LakeShoreMagnetSupply

supply = LakeShoreMagnetSupply(print, "643")        # "643" or "648"
try:
    supply.connect("GPIB0::12::INSTR")              # only reads: it does not change the current
    state = supply.ramp_to(5.0, 1.0)                # A, A/s; returns when the current is there
    print(state["current_a"], state["voltage_v"], state["errors"])
    supply.zero()
finally:
    supply.disconnect()                             # ramps to 0 A first
```

To stop a ramp from another thread pass stop_event=threading.Event() to ramp_to, or call request_stop().

## Lake Shore 475 gaussmeter

File: [`lakeshore_475.py`](lakeshore_475.py)

Lake Shore 475 gaussmeter: read the magnetic field.

Address: GPIB0::15::INSTR or GPIB0::12::INSTR.  Needs: pyvisa and a VISA library.

Example:

```python
from instruments import LakeShore475

gaussmeter = LakeShore475(print)
try:
    gaussmeter.connect("GPIB0::15::INSTR")
    reading = gaussmeter.read_field()               # {"field": ..., "unit": "G", "unit_code": 1}
    print(gaussmeter.value_in_gauss(reading), "G")  # whatever unit the meter shows
finally:
    gaussmeter.disconnect()
```

During a sweep: begin_fast_reading(), then read_field_fast() for each point, then end_fast_reading().

## KEPCO BOP 20-10 with 4886 interface

File: [`kepco_4886.py`](kepco_4886.py)

KEPCO BOP 20-10 bipolar supply with a 4886 GPIB interface: magnet current (up to 10 A) or voltage (up to 20 V).

Address: GPIB0::6::INSTR.  Units: A, V.  Needs: pyvisa and a VISA library.
This interface is not asked *IDN?, so the address is not checked: make sure it is the KEPCO's.
The current jumps to the new value at once, also to 0 in zero_output() and disconnect().  With a magnet go in small steps,
down as well as up.

Example:

```python
import time
from instruments import Kepco4886

supply = Kepco4886(print)

def go_to(target):                                  # A, in steps of at most 0.1 A
    start = supply.cached_current_a                 # the last current sent
    steps = max(1, round(abs(target - start) / 0.1))
    for step in range(1, steps + 1):
        supply.set_scan_current(start + (target - start) * step / steps)
        time.sleep(0.2)

try:
    supply.connect("GPIB0::6::INSTR")               # sends nothing
    supply.set_output("CURR", 0.0, 20.0)            # mode, start value A, voltage limit V: the output goes on
    go_to(1.0)
finally:
    try:
        if supply.output_owned:                     # it is on
            go_to(0.0)
    finally:
        supply.disconnect()                         # 0 A, then output off
```

The state these return is what was sent, not a measurement.

## KEPCO BOP (serial) and its gaussmeter

File: [`kepco_bop.py`](kepco_bop.py)

The two MOKE magnets: a KEPCO BOP supply on a serial port and the gaussmeter beside it, also serial.

Ports: out-of-plane COM14 (supply) and COM13 (gaussmeter); in-plane COM12 and COM15.  Units: A, G.  Needs: pyserial.
These ports are not asked who they are: open only the port you know is the instrument's.

Example:

```python
import time
from instruments import KepcoBOPSerial, SerialGaussmeter

supply = KepcoBOPSerial("COM14", "Out-of-plane BOP", print)
gaussmeter = SerialGaussmeter("COM13", "Out-of-plane gaussmeter", print)
try:
    supply.connect()
    gaussmeter.connect()
    supply.initialize_at_zero()                     # remote control, 0 A, output enabled
    for amperes in (0.2, 0.4, 0.6, 0.4, 0.2, 0.0):
        supply.set_current(amperes)
        time.sleep(0.3)
        print(supply.query_current(), gaussmeter.query_field())
finally:
    try:
        if supply.output_armed:
            supply.set_current(0.0)                 # close() does not do this
    finally:
        supply.close()
        gaussmeter.close()
```

The supply's output stays enabled, at 0 A, after close(): switch it off at the front panel.

## R&S SMB100A microwave source

File: [`smb100a.py`](smb100a.py)

Rohde & Schwarz SMB100A microwave source, amplitude-modulated for ST-FMR.

Address: GPIB0::28::INSTR.  Units: GHz, dBm (at most 25), Hz.  Needs: pyvisa and a VISA library.

Example:

```python
import time
from instruments import SMB100A

source = SMB100A(print)
try:
    source.connect("GPIB0::28::INSTR")              # RF, LF output and modulation off
    source.configure(6.0, 10.0, 137.0)              # GHz, dBm, modulation Hz: the RF is on from here
    time.sleep(1.0)
finally:
    source.disconnect()                             # RF off
```

configure() always turns on 100 % amplitude modulation; its LF output is the lock-in's reference.

## Keysight PNA network analyser

File: [`pna.py`](pna.py)

Keysight / Agilent PNA network analyser (N5227, N5242): S-parameters at one fixed frequency, for field-swept FMR.

Address: GPIB0::16::INSTR.  Units: Hz, dBm (at most 0), dB.  Needs: pyvisa and a VISA library.

Example:

```python
from instruments import PNA

pna = PNA(print)
try:
    pna.connect("GPIB0::16::INSTR")                 # RF off
    pna.configure_cw(5e9, ("S11", "S21"), power_dbm=-5.0)    # the RF is on from here
    print(pna.trigger_and_read(("S11", "S21")))     # {"S11": dB, "S21": dB}
    pna.start_continuous(("S21",))                  # free running, for a field sweep
    magnitude_db, real, imaginary = pna.read_continuous(("S21",))["S21"]
    pna.hold()
    pna.rf_off_read_back()                          # raises when the RF is not off
finally:
    pna.disconnect()                                # RF off, but without a check
```

The channel 1 settings are changed.  configure_cw() switches on the calibration set of that frequency (TFMR_5GHz, ...)
when the PNA has one.  To make it, with an N4694A ECal module (its USB in the PNA, port A on port 1, port B on port 2):

```python
from instruments import pna_backup_calibration, pna_ecal

pna_backup_calibration(pna)         # first: the ECal overwrites channel 1's own calibration; this copies it
pna_ecal(pna, 5e9, -5.0)            # Hz, dBm; deletes and replaces the old set of this frequency
pna.rf_off()                        # pna_ecal leaves the RF on
```

## Quantum Design PPMS

File: [`ppms.py`](ppms.py)

Quantum Design PPMS: temperature, magnetic field and the sample rotator, through MultiVu.

Units: K, K/min, Oe, Oe/s (below 150), degrees.  Address: the IP address of the PC that runs MultiVu.  Two ways:
"QDInstrument remote" (Windows, pythonnet, QDInstrument.dll and QDInstrument_Server, port 11000) and "MultiPyVu" (its
server, port 5000).  The rotator needs QDInstrument.

Example:

```python
import time
from instruments.ppms import PPMS, PPMSRotator, is_ppms_field_driven_stable

ppms = PPMS(print)
try:
    ppms.connect("QDInstrument remote", "192.168.0.10", 11000)   # the address of your MultiVu PC
    print(ppms.read_environment())                  # temperature_k, field_oe and their status texts
    ppms.set_temperature(300.0, 5.0)                # K, K/min: only starts it
    ppms.set_field(1000.0, 100.0)                   # Oe, Oe/s: only starts it
    deadline = time.monotonic() + 600.0
    while True:
        now = ppms.read_environment()
        if abs(now["field_oe"] - 1000.0) <= 2.0 and is_ppms_field_driven_stable(now["field_status"]):
            break
        if time.monotonic() > deadline:
            raise RuntimeError(f"the field was not reached: {now}")
        time.sleep(1.0)
    rotator = PPMSRotator(ppms.active)
    print(rotator.move_and_verify(90.0, 0)["angle_deg"])    # degrees, slowdown code: 0 fastest, 14 slowest
finally:
    ppms.disconnect()                               # temperature, field and rotator stay as they are
```

ppms_field_persistent(ppms) puts the magnet into persistent mode.  It does not raise when that fails: check .confirmed of
what it returns (and .message).
The PPMS protocol modules this file is made from were written by Jiaze Li.

## Newmark rotation stage (NSC-A1)

File: [`newmark_stage.py`](newmark_stage.py)

Newmark rotation stage with an NSC-A1 controller (USB): turn to an angle.

Units: degrees, within ±360 of the zero (the sample wires).  Needs: Windows and PerformaxCom.dll + SiUSBXp.dll (64-bit,
from Arcus Technology) in the folder that holds this package.  Use one stage object from one thread only.

Example:

```python
import threading
from instruments import NewmarkStage

stop = threading.Event()                            # set it from another thread to stop the stage
stage = NewmarkStage(print)
try:
    stage.connect("auto")                           # the only one, or give its serial number
    print(stage.read_state()["angle_deg"])
    stage.enable_driver()
    state = stage.move_to_deg(45.0, stop)           # returns when it is there
    print(state["angle_deg"])
finally:
    stage.disconnect()
```

set_zero() makes the present position 0 degrees.

## Thorlabs K10CR1 rotation mount

File: [`thorlabs_k10cr1.py`](thorlabs_k10cr1.py)

Thorlabs K10CR1 motorised rotation mount (polariser), through Kinesis.

Address: the serial number on the mount.  Units: degrees, 0 to 360.  Needs: Windows, Thorlabs Kinesis and pythonnet.
Close the Kinesis program first.

Example:

```python
from instruments import K10CR1

mount = K10CR1(print)
try:
    state = mount.connect("55194494")
    if not state["homed"]:
        mount.home()                                # may turn a long way
    print(mount.move_absolute(45.0)["position"])
    mount.move_relative(1.0)
finally:
    mount.disconnect()
```

## Cell-VSDM sample stage

File: [`cell_stage.py`](cell_stage.py)

Cell-VSDM sample stage: a stepper on Modbus RTU over a serial port.

Port: COM4 (115200 baud, address 1).  Units: µm, turns/s, turns/s².  Needs: pyserial.
This driver checks no limits: keep within ±100000 µm, 20 turns/s and 50 turns/s² yourself, as the programs' window does.
disconnect() and a cancelled Home do not stop a moving stage: know where its power switch is.

Example:

```python
import threading
from instruments.cell_stage import CellStage, absolute_um_to_counts

cancel = threading.Event()                          # set it from another thread to give up waiting for Home
stage = CellStage(print)
try:
    stage.connect("COM4")
    stage.init_and_apply_profile(5.0, 10.0, 10.0)   # speed, acceleration, deceleration: the motor is on
    stage.home(5.0, 10.0, 10.0, cancel, lambda status, home_flag: None)
    target_um = 7250.0
    if abs(target_um) > 100_000.0:
        raise ValueError("beyond the stage's travel")
    stage.write_target_counts(absolute_um_to_counts(target_um), f"absolute {target_um:g} um")
    # only starts the move: the driver has no position readback, so wait long enough
finally:
    stage.disconnect()
```

Home first after every power-on: positions count from it.  init_off() switches the motor off.

## LED light source

File: [`led_source.py`](led_source.py)

LED light source of the MOKE microscope: current and mode of each channel.

Port: COM5.  Needs: pyserial.

Example:

```python
from instruments.led_source import ChannelSettings, LEDSource

light = LEDSource(print)
try:
    light.connect("COM5")
    print(light.query_all())                        # {channel: ChannelSettings}
    light.apply_channel(1, ChannelSettings(current=100, mode=1))    # the controller's current steps; mode below
    light.all_off()
finally:
    light.disconnect()                              # the light stays as it is
```

Channels 1 to 4.  mode: 0 off, 1 continuous, 2 pulsed (p, g, d and f are the pulse settings).
ChannelSettings sets all six: change what query_channel(channel) returned to keep the others.

## PCO camera

File: [`pco_camera.py`](pco_camera.py)

PCO camera: a thread that delivers live frames, with background subtraction, drift correction and averaging.

Needs: Windows and the pco, numpy and Pillow packages (opencv-python makes it faster).

Example:

```python
from instruments import PCOCamera

camera = PCOCamera(print)
try:
    camera.start()
    camera.request_exposure_ms(50.0)
    frame = camera.frames.get(timeout=20.0)         # the newest frame only; older ones are dropped
    print(frame.raw.shape, frame.raw_mean, frame.exposure_ms)     # raw: 16-bit counts
    camera.toggle_background()                      # frame.difference: the image minus the background
finally:
    camera.stop()
```

An error of the camera is put into camera.errors.  A stopped camera object cannot be started again: make a new one.

## 6221 + lock-ins + 2182A together

File: [`ac_transport_rack.py`](ac_transport_rack.py)

6221 sine current with SR830 and Zurich MFLI lock-ins and a 2182A, run as one set-up (harmonic Hall, SHHV, non-local).

The 6221 gives the sine and a phase-marker pulse on its Trigger Link; the marker is the reference of every lock-in.
SR830s are named by a key, "8" or "9".  Units: mA RMS, Hz, V.

Example (first and second harmonic at the same time):

```python
import threading
import time
from instruments import ACTransportRack

stop = threading.Event()                            # set it from another thread to stop waiting
rack = ACTransportRack(print)
try:
    rack.connect_source("GPIB0::30::INSTR")
    rack.connect_lockin("8", "GPIB0::8::INSTR")
    rack.connect_lockin("9", "GPIB0::9::INSTR")
    rack.configure(1.0, 137.0, 10.0, {              # mA RMS, Hz, compliance V
        "8": {"harmonic": 1, "coupling": "AC", "channel": "X"},
        "9": {"harmonic": 2, "coupling": "AC", "channel": "Y"}})
    rack.set_current(1.0, 137.0)                    # the output is on from here
    rack.wait_references(137.0, stop)
    for attempt in range(30):
        time.sleep(5.0)                             # the SR830s are set to a time constant of 1 s
        samples = rack.read_samples(137.0)          # moves a range one step when it does not fit
        if all(sample["measurement_valid"] for sample in samples.values()):
            print(samples["8"]["X"], samples["9"]["Y"])     # V
            break
    rack.output_off()
finally:
    rack.disconnect()                               # output off, everything released
```

With a 2182A: connect_nanovoltmeter(address), configure(..., use_nanovoltmeter=True).  With an MFLI: connect_mfli("dev4435"),
configure(..., mfli_config={"harmonic": 1, "coupling": "AC", "channel": "X", "reference_source": "Aux Input 1",
"input_impedance": "10 MΩ", "input_scaling": 1.0}).  read_samples() alone reads only the SR830s: for the others name them,
read_samples(137.0, ("8", "mfli", "2182")).
Needs: pyvisa and a VISA library; for the MFLI, LabOne or zhinst.

## Set a magnetic field

File: [`magnet_field.py`](magnet_field.py)

Reach a magnetic field in G with a magnet supply and a gaussmeter.

MagnetSupply gives a KEPCO 4886 and a Lake Shore 643/648 the same start/step/zero.  FieldPID says which current to set
next from the current and the field just read.  Neither talks to an instrument by itself.

Example (1000 G within 2 G, Lake Shore 643 and gaussmeter 475):

```python
import time
from instruments import FieldPID, LakeShore475, LakeShoreMagnetSupply, MagnetSupply, read_settled_field

gaussmeter = LakeShore475(print)
lakeshore = LakeShoreMagnetSupply(print, "643")
try:
    gaussmeter.connect("GPIB0::15::INSTR")
    lakeshore.connect("GPIB0::12::INSTR")
    supply = MagnetSupply(None, lakeshore, use_lakeshore=True, rate_a_s=1.0)
    read_gauss = lambda: gaussmeter.value_in_gauss(gaussmeter.read_field())
    pid = FieldPID(1000.0, 2.0, supply.max_current_a(), supply=supply.name)
    current = 0.0
    supply.start(current, 20.0)                     # A, voltage limit V (only used by the KEPCO)
    while True:
        field, scatter = read_settled_field(read_gauss, time.sleep, 2.0)
        wanted = pid.update(current, field, scatter)
        if wanted is None:                          # within the tolerance
            break
        supply.step(wanted)
        current = wanted
    print(field, "G at", current, "A")
finally:
    lakeshore.disconnect()                          # ramps to 0 A
    gaussmeter.disconnect()
```

FieldPID raises MagnetFieldError when the field does not follow the current (a probe out of the magnet, a wrong sign).

## Any other GPIB instrument

File: [`visa.py`](visa.py)

What every GPIB/USB driver here shares, and the starting point for a new one.

VisaInstrument opens an address, asks *IDN? and refuses the instrument when the answer does not contain the expected
text, so a wrong address is never driven.  While a program holds an address, the other programs of this repository
(and their .exe files) on the same PC are refused it, and the other way round.

Example (an instrument without a driver yet):

```python
from instruments import VisaInstrument

meter = VisaInstrument(print, "Keithley 2000", "MODEL 2000")   # logger, name in messages, text *IDN? must contain
try:
    print(meter.connect("GPIB0::16::INSTR"))
    with meter.lock:
        print(float(meter.instrument.query(":READ?")))       # .instrument is the pyvisa resource
finally:
    meter.disconnect()
```

For an instrument with an output give safe_off_commands=("OUTP OFF",): they are sent at connect and at disconnect.
Needs: pyvisa and a VISA library (NI-VISA or Keysight IO Libraries).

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
