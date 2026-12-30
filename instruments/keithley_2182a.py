"""Keithley 2182A nanovoltmeter: DC voltage, channel 1 or 2.

Address: GPIB0::7::INSTR.  Needs: pyvisa and a VISA library.

Example:

    from instruments import Keithley2182A

    meter = Keithley2182A(print)
    try:
        meter.connect("GPIB0::7::INSTR")
        meter.configure(channel=1, nplc=1.0)      # resets the meter: autorange, autozero on
        print(meter.read(), "V")
    finally:
        meter.disconnect()

A small wrapper written by hand: the work is done by ACTransportRack (ac_transport_rack.py), whose 2182A part is what
the measurement programs use.  When the 2182A is read together with the 6221, use ACTransportRack itself.
"""
from __future__ import annotations

from .ac_transport_rack import NonLocalACController


class Keithley2182A:
    def __init__(self, logger=print) -> None:
        self.rack = NonLocalACController(logger)

    @property
    def connected(self) -> bool:
        return self.rack.nanovoltmeter_connected

    def connect(self, resource_name: str = "GPIB0::7::INSTR") -> str:
        return self.rack.connect_nanovoltmeter(resource_name)

    def configure(self, channel: int = 1, nplc: float = 1.0) -> dict:
        return self.rack.configure_nanovoltmeter(channel, nplc)

    def read(self) -> float:
        """One reading, in V."""
        return self.rack.read_nanovoltmeter()

    def disconnect(self) -> None:
        self.rack.disconnect_nanovoltmeter()
