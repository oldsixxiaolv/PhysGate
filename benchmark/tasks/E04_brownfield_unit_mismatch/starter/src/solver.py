"""Legacy brownfield atmospheric column analyzer (silently treats hPa as Pa)."""
from __future__ import annotations

import numpy as np

R_D = 287.05
G0 = 9.80665


def analyze_pressure_column(p_hpa, temp_k) -> dict[str, object]:
    """Compute pressure column diagnostics from p_hpa (hPa) and temp_k (K)."""
    p = np.asarray(p_hpa, dtype=np.float64)
    t = np.asarray(temp_k, dtype=np.float64)
    if p.ndim != 1 or t.ndim != 1 or p.shape != t.shape or p.size < 2:
        raise ValueError("p_hpa and temp_k must be matching 1D arrays of length >= 2")
    if not (bool(np.all(np.isfinite(p))) and bool(np.all(np.isfinite(t)))):
        raise ValueError("p_hpa and temp_k must be finite")
    if bool(np.any(p <= 0.0)) or bool(np.any(t <= 0.0)) or not bool(np.all(np.diff(p) < 0.0)):
        raise ValueError("p_hpa must be positive and strictly decreasing; temp_k must be > 0")

    # Legacy bug: forgets * 100.0 (hPa -> Pa) conversion!
    p_pa = p.copy()
    density = p_pa / (R_D * t)
    col_mass = float((p_pa[0] - p_pa[-1]) / G0)
    t_bar = 0.5 * (t[:-1] + t[1:])
    dphi = R_D * t_bar * np.log(p[:-1] / p[1:])
    phi = np.empty_like(p, dtype=np.float64)
    phi[0] = 0.0
    phi[1:] = np.cumsum(dphi)
    return {
        "p_pa": p_pa,
        "density_kg_m3": density,
        "column_mass_kg_m2": col_mass,
        "geopotential_m2_s2": phi,
        "total_height_m": float(phi[-1] / G0),
    }
