"""Stanford Research SR830 constants and display commands."""

from __future__ import annotations

# A lock-in steps one range down when the signal is under this fraction of full scale (owner, 2026-12-03:
# "decrease the lock-in amplifier's sensitivity range by one step when the measured signal falls below 10% of
# the current full-scale range"; 1 % before), after LOCKIN_DOWNRANGE_READINGS low readings in a row, and not
# within LOCKIN_RANGE_MIN_DELAY_S of its last range change, up or down ("a minimum delay between range
# adjustments"; 3 s as in Transport_RT).  An overload steps up at once.
LOCKIN_DOWNRANGE_FRACTION = 0.10
LOCKIN_DOWNRANGE_READINGS = 3
LOCKIN_RANGE_MIN_DELAY_S = 3.0
LOCKIN_UPRANGE_FRACTION = 0.85

STFMR_LOCKIN_SR830_TIME_CONSTANTS = {
    "1 ms": 4,
    "3 ms": 5,
    "10 ms": 6,
    "30 ms": 7,
    "100 ms": 8,
    "300 ms": 9,
    "1 s": 10,
    "3 s": 11,
    "10 s": 12,
}

NONLOCAL_SR830_FULL_SCALE_V = (
    2e-9, 5e-9, 10e-9, 20e-9, 50e-9, 100e-9, 200e-9, 500e-9,
    1e-6, 2e-6, 5e-6, 10e-6, 20e-6, 50e-6, 100e-6, 200e-6,
    500e-6, 1e-3, 2e-3, 5e-3, 10e-3, 20e-3, 50e-3, 100e-3,
    200e-3, 500e-3, 1.0,
)
NONLOCAL_LOCKIN_TIME_CONSTANT_S = 1.0
NONLOCAL_LOCKIN_FILTER_ORDER = 2
SR830_TIME_CONSTANTS_S = (
    1e-05, 3e-05, 0.0001, 0.0003, 0.001, 0.003, 0.01, 0.03,
    0.1, 0.3, 1.0, 3.0, 10.0, 30.0, 100.0, 300.0, 1000.0, 3000.0, 10000.0, 30000.0,
)

SR830_DISPLAY_XY_COMMANDS = ("DDEF 1,0,0", "DDEF 2,0,0")

__all__ = [
    "LOCKIN_DOWNRANGE_FRACTION",
    "LOCKIN_DOWNRANGE_READINGS",
    "LOCKIN_RANGE_MIN_DELAY_S",
    "LOCKIN_UPRANGE_FRACTION",
    "NONLOCAL_LOCKIN_FILTER_ORDER",
    "NONLOCAL_LOCKIN_TIME_CONSTANT_S",
    "NONLOCAL_SR830_FULL_SCALE_V",
    "SR830_DISPLAY_XY_COMMANDS",
    "SR830_TIME_CONSTANTS_S",
    "STFMR_LOCKIN_SR830_TIME_CONSTANTS",
]
