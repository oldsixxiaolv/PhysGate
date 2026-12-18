"""Buggy periodic 1D grid dropping the periodic boundary wrap cell in flux divergence."""
from __future__ import annotations

import math

import numpy as np


def make_periodic_grid(nx: int, length: float) -> tuple[np.ndarray, float]:
    """Return periodic cell centers x in [0, length) and uniform spacing dx."""
    if isinstance(nx, bool) or not isinstance(nx, int) or nx < 8:
        raise ValueError("nx must be an integer >= 8")
    length_f = float(length)
    if not math.isfinite(length_f) or length_f <= 0.0:
        raise ValueError("length must be finite and > 0")
    dx = length_f / float(nx)
    x = np.arange(nx, dtype=np.float64) * dx
    return x, dx


def periodic_flux_divergence(face_flux: np.ndarray, dx: float) -> np.ndarray:
    """Buggy divergence: drops cell 0 periodic wrap flux (silently leaks mass & energy)."""
    dx_f = float(dx)
    if not math.isfinite(dx_f) or dx_f <= 0.0:
        raise ValueError("dx must be finite and > 0")
    f = np.asarray(face_flux, dtype=np.float64)
    div = np.zeros_like(f)
    # Silent bug: omits wrap difference (f[0] - f[-1]) / dx at index 0!
    div[1:] = (f[1:] - f[:-1]) / dx_f
    return div
