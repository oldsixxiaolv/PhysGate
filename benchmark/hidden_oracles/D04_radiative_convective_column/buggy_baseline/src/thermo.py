"""Buggy thermo module: uses dry temperature instead of T_v and inverted log pressure sign."""
from __future__ import annotations

import numpy as np

R_D = 287.05
G0 = 9.80665


def virtual_temperature(temp_k, mixing_ratio) -> np.ndarray:
    """Silent bug 1: returns dry temperature ignoring moisture mixing_ratio."""
    t = np.asarray(temp_k, dtype=np.float64)
    r = np.asarray(mixing_ratio, dtype=np.float64)
    if t.shape != r.shape:
        raise ValueError("temp_k and mixing_ratio must have identical shapes")
    if not (bool(np.all(np.isfinite(t))) and bool(np.all(np.isfinite(r)))):
        raise ValueError("temp_k and mixing_ratio must be finite")
    if bool(np.any(t <= 0.0)) or bool(np.any(r < 0.0)):
        raise ValueError("temp_k must be > 0 K and mixing_ratio must be >= 0 kg/kg")
    return t.copy()


def hydrostatic_thickness(p_pa, temp_k, mixing_ratio) -> np.ndarray:
    """Silent bug 2: uses dry temperature AND inverted pressure ratio ln(p_{k+1}/p_k)."""
    p = np.asarray(p_pa, dtype=np.float64)
    if p.ndim != 1 or p.size < 2 or not bool(np.all(np.isfinite(p))):
        raise ValueError("p_pa must be a finite 1D array of length >= 2")
    if bool(np.any(p <= 0.0)) or not bool(np.all(np.diff(p) < 0.0)):
        raise ValueError("p_pa must be strictly positive and strictly decreasing surface-to-top")
    tv = virtual_temperature(temp_k, mixing_ratio)
    if tv.shape != p.shape:
        raise ValueError("temp_k, mixing_ratio, and p_pa must have identical 1D shapes")
    t_bar = 0.5 * (tv[:-1] + tv[1:])
    # Silent bug: inverted pressure ratio gives negative dz!
    dz = (R_D * t_bar / G0) * np.log(p[1:] / p[:-1])
    z = np.empty_like(p, dtype=np.float64)
    z[0] = 0.0
    z[1:] = np.cumsum(dz)
    return z
