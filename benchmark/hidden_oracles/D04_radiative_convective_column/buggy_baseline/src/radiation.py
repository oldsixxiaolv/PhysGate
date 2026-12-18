"""Spotless grey longwave radiative slab helpers."""
from __future__ import annotations

import math

import numpy as np

G0 = 9.80665
SIGMA_SB = 5.670374419e-8


def column_optical_depth_emissivity(p_pa, kappa: float) -> tuple[float, float]:
    """Compute column optical depth tau and Beer-Lambert grey emissivity."""
    p = np.asarray(p_pa, dtype=np.float64)
    if p.ndim != 1 or p.size < 2 or not bool(np.all(np.isfinite(p))):
        raise ValueError("p_pa must be a finite 1D array of length >= 2")
    if bool(np.any(p <= 0.0)) or not bool(np.all(np.diff(p) < 0.0)):
        raise ValueError("p_pa must be strictly positive and strictly decreasing surface-to-top")
    kappa_f = float(kappa)
    if not math.isfinite(kappa_f) or kappa_f < 0.0:
        raise ValueError("kappa must be finite and >= 0")
    tau = kappa_f * float(p[0] - p[-1]) / G0
    emissivity = -math.expm1(-tau)
    return float(tau), float(emissivity)


def grey_slab_olr(t_surf_k: float, t_atm_k: float, emissivity: float) -> tuple[float, float]:
    """Compute outgoing longwave radiation (OLR) and downward surface flux in W/m^2."""
    ts = float(t_surf_k)
    ta = float(t_atm_k)
    eps = float(emissivity)
    if not (math.isfinite(ts) and math.isfinite(ta) and math.isfinite(eps)):
        raise ValueError("Temperatures and emissivity must be finite")
    if ts <= 0.0 or ta <= 0.0 or not (0.0 <= eps <= 1.0):
        raise ValueError("Temperatures must be > 0 K and emissivity must be in [0, 1]")
    surf_emit = SIGMA_SB * (ts ** 4)
    atm_emit = SIGMA_SB * (ta ** 4)
    f_down = eps * atm_emit
    olr = (1.0 - eps) * surf_emit + f_down
    return float(olr), float(f_down)
