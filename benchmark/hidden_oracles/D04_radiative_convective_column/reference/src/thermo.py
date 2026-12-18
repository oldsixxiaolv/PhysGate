"""Moist atmospheric thermodynamics and hydrostatic thickness helpers."""
from __future__ import annotations

import numpy as np

R_D = 287.05
G0 = 9.80665
EPSILON = 0.622


def virtual_temperature(temp_k, mixing_ratio) -> np.ndarray:
    """Compute virtual temperature T_v = T * (1 + r / 0.622) / (1 + r) in Kelvin."""
    t = np.asarray(temp_k, dtype=np.float64)
    r = np.asarray(mixing_ratio, dtype=np.float64)
    if t.shape != r.shape:
        raise ValueError("temp_k and mixing_ratio must have identical shapes")
    if not (bool(np.all(np.isfinite(t))) and bool(np.all(np.isfinite(r)))):
        raise ValueError("temp_k and mixing_ratio must be finite")
    if bool(np.any(t <= 0.0)) or bool(np.any(r < 0.0)):
        raise ValueError("temp_k must be > 0 K and mixing_ratio must be >= 0 kg/kg")
    return t * (1.0 + r / EPSILON) / (1.0 + r)


def hydrostatic_thickness(p_pa, temp_k, mixing_ratio) -> np.ndarray:
    """Integrate moist hypsometric equation upward from surface (z_0 = 0) in meters."""
    p = np.asarray(p_pa, dtype=np.float64)
    if p.ndim != 1 or p.size < 2 or not bool(np.all(np.isfinite(p))):
        raise ValueError("p_pa must be a finite 1D array of length >= 2")
    if bool(np.any(p <= 0.0)) or not bool(np.all(np.diff(p) < 0.0)):
        raise ValueError("p_pa must be strictly positive and strictly decreasing surface-to-top")
    tv = virtual_temperature(temp_k, mixing_ratio)
    if tv.shape != p.shape:
        raise ValueError("temp_k, mixing_ratio, and p_pa must have identical 1D shapes")
    tv_bar = 0.5 * (tv[:-1] + tv[1:])
    dz = (R_D * tv_bar / G0) * np.log(p[:-1] / p[1:])
    z = np.empty_like(p, dtype=np.float64)
    z[0] = 0.0
    z[1:] = np.cumsum(dz)
    return z
