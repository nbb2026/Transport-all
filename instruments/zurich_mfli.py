"""Zurich Instruments MFLI lock-in amplifier, with an external reference.

Device: "dev4435" or "dev4414" (the name on the instrument, not a VISA address).  Needs: LabOne on the PC, or the
zhinst package.  connect() tries the LabOne interfaces one after another and uses the first that answers.

Example (first harmonic of a 137 Hz signal, reference on the rear Aux Input 1):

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

reference_source is "Aux Input 1", "Aux Input 2", "Trigger In 1" or "Trigger In 2".  A sample whose "auto_range" is not
empty was taken just before the range changed: wait a few time constants and read again.

Not checked on the instrument: a harmonic above 1 on an MFLI without the MF-MD option (dev4435).

A small wrapper written by hand: the work is done by ACTransportRack (ac_transport_rack.py), whose MFLI part is what the
measurement programs use.  Several harmonics at once (1+2+3, only on an MFLI with the MF-MD option) are there too.
"""
from __future__ import annotations

from .ac_transport_rack import NonLocalACController, zurich_mfli_choice


class ZurichMFLI:
    def __init__(self, logger=print) -> None:
        self.rack = NonLocalACController(logger)

    @property
    def connected(self) -> bool:
        return self.rack.mfli_connected

    def connect(self, device: str) -> str:
        device, servers = zurich_mfli_choice(device)
        self.rack.mfli_server_candidates = servers      # None: the usual addresses of the LabOne data server
        return self.rack.connect_mfli(device)

    def configure(self, harmonic: int = 1, coupling: str = "AC", reference_source: str = "Aux Input 1", timeconstant_s: float = 1.0,
                  channel: str = "X", input_impedance: str = "10 MΩ", input_scaling: float = 1.0) -> dict:
        return self.rack.configure_mfli(coupling, harmonic, channel, reference_source, input_impedance=input_impedance,
                                        input_scaling=input_scaling, timeconstant_s=timeconstant_s)

    def read(self, expected_frequency_hz: float, auto_range: bool = True, first: bool = False) -> dict:
        """One sample: X, Y, R in V, phase_deg, reference_valid, input_overload, auto_range."""
        with self.rack.lock:
            return self.rack.read_stfmr_mfli(expected_frequency_hz, auto_range=auto_range, initial=first and auto_range)

    def disconnect(self) -> None:
        self.rack.disconnect_mfli()
