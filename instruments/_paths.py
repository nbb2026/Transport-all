"""Where the drivers look for vendor files that are not installed (PerformaxCom.dll, QDInstrument.dll, ziDotNET*.dll).

They look in the folder that holds this ``instruments`` folder: put the DLL files there, next to your own program.
"""
from pathlib import Path

PROGRAM_FILE = str(Path(__file__).resolve().parents[1] / "program.py")   # only its folder is used
