"""Python drivers of the lab's instruments, one file per instrument.  Start with instruments/README.md.

    from instruments import SR830
    lockin = SR830(print)

A driver is loaded when it is first used, so a missing vendor package only matters for the instrument that needs it.
"""
from importlib import import_module

# instrument, file (module), class, usual address, what the driver does
INSTRUMENTS = (
    ("Keithley 2400 / 2410 SourceMeter", "keithley_2410", "Keithley2410", "`GPIB0::24::INSTR`", "Source a voltage and measure the current; measure a resistance"),
    ("Keithley 6221 current source", "keithley_6221", "Keithley6221", "`GPIB0::30::INSTR`", "DC, AC sine and DC pulses"),
    ("Keithley 2182A nanovoltmeter", "keithley_2182a", "Keithley2182A", "`GPIB0::7::INSTR`", "DC voltage"),
    ("Keithley 3706A switch matrix (3730 card)", "keithley_3706a", "Keithley3706A", "`GPIB0::16::INSTR`", "Choose the pads for I+, I-, V+, V-"),
    ("Stanford SR830 lock-in", "sr830", "SR830", "`GPIB0::8::INSTR` (also 9, 10)", "X, Y, R, phase; auto-range; auto-phase"),
    ("Zurich MFLI lock-in", "zurich_mfli", "ZurichMFLI", "`dev4435`, `dev4414`", "X, Y, R, phase; auto-range"),
    ("Avtech pulse generator", "avtech_pulser", "AvtechPulser", "`GPIB0::8::INSTR`", "Single ns to µs voltage pulses, pulse trains"),
    ("Lake Shore 643 / 648 magnet supply", "lakeshore_643_648", "LakeShoreMagnetSupply", "`GPIB0::12::INSTR` / `GPIB0::10::INSTR`", "Ramp the magnet current, zero it"),
    ("Lake Shore 475 gaussmeter", "lakeshore_475", "LakeShore475", "`GPIB0::15::INSTR` (also 12)", "Magnetic field"),
    ("KEPCO BOP 20-10 with 4886 interface", "kepco_4886", "Kepco4886", "`GPIB0::6::INSTR`", "Magnet current or voltage"),
    ("KEPCO BOP (serial) and its gaussmeter", "kepco_bop", "KepcoBOPSerial, SerialGaussmeter", "`COM14` + `COM13`, `COM12` + `COM15`", "MOKE magnets: set current, read field"),
    ("R&S SMB100A microwave source", "smb100a", "SMB100A", "`GPIB0::28::INSTR`", "Microwave frequency and power, AM modulation"),
    ("Keysight PNA network analyser", "pna", "PNA", "`GPIB0::16::INSTR`", "S-parameters at one frequency, ECal"),
    ("Quantum Design PPMS", "ppms", "PPMS, PPMSRotator", "IP address of the MultiVu PC", "Temperature, field, rotator angle"),
    ("Newmark rotation stage (NSC-A1)", "newmark_stage", "NewmarkStage", "USB, `auto`", "Turn the magnet or sample stage"),
    ("Thorlabs K10CR1 rotation mount", "thorlabs_k10cr1", "K10CR1", "serial number on the mount", "Home, move to an angle"),
    ("Cell-VSDM sample stage", "cell_stage", "CellStage", "`COM4`", "Home, move in µm (Modbus)"),
    ("LED light source", "led_source", "LEDSource", "`COM5`", "Current and mode of each channel"),
    ("PCO camera", "pco_camera", "PCOCamera", "USB", "Live frames, background subtraction, averaging"),
)
# not one instrument: helpers that use several, or that every driver uses
HELPERS = (
    ("6221 + lock-ins + 2182A together", "ac_transport_rack", "ACTransportRack", "The AC transport set-up: 6221 sine, SR830 and MFLI harmonics, read as one"),
    ("Set a magnetic field", "magnet_field", "MagnetSupply, FieldPID, read_settled_field", "Reach a field in G with a magnet supply and a gaussmeter"),
    ("Any other GPIB instrument", "visa", "VisaInstrument", "Connect with an identity check; base class for a new driver"),
)
_WHERE = {name.strip(): row[1] for row in (*INSTRUMENTS, *HELPERS) for name in row[2].split(",")}
_WHERE.update(Keithley3706ASwitchBox="keithley_3706a", Keithley2410IV="keithley_2410", pna_ecal="pna", pna_backup_calibration="pna",
              ppms_field_persistent="ppms", lakeshore_temperature="lakeshore_643_648")
__all__ = sorted(_WHERE) + ["INSTRUMENTS", "HELPERS"]


def __getattr__(name):
    if name in _WHERE:
        return getattr(import_module(f".{_WHERE[name]}", __name__), name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__():
    return __all__
