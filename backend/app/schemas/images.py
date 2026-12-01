"""Allowed ultrasound image modalities."""

from enum import Enum, IntEnum


class Angle(IntEnum):
    zero = 0
    ninety = 90
    one_eighty = 180


class Modality(str, Enum):
    b_mode = "b_mode"
    color_doppler = "color_doppler"
    spectral_doppler = "spectral_doppler"
