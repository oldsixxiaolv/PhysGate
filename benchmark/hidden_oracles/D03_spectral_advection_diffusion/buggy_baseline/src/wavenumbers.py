"""Buggy wavenumber helper: omits mandatory 2*pi angular factor from fftfreq."""
from __future__ import annotations

import math

import numpy as np


def angular_wavenumbers(nx: int, length: float) -> np.ndarray:
    """Silent bug: returns cyclic frequencies (cycles/m) instead of angular wavenumbers (rad/m)."""
    if isinstance(nx, bool) or not isinstance(nx, int) or nx < 4:
        raise ValueError("nx must be an integer >= 4")
    length_f = float(length)
    if not math.isfinite(length_f) or length_f <= 0.0:
        raise ValueError("length must be finite and > 0")
    dx = length_f / float(nx)
    k = np.fft.fftfreq(nx, d=dx)
    return k
