"""Clean 1D linearized shallow-water conservative fluxes (Track N negative control)."""
from __future__ import annotations

import math

import numpy as np

from src.grid import periodic_flux_divergence


def compute_sw_fluxes(eta: np.ndarray, u: np.ndarray, g: float, h_mean: float) -> tuple[np.ndarray, np.ndarray]:
    """Compute centered periodic face fluxes (f_eta, f_u) at faces i + 1/2."""
    g_f = float(g)
    h_f = float(h_mean)
    if not (math.isfinite(g_f) and g_f > 0.0 and math.isfinite(h_f) and h_f > 0.0):
        raise ValueError("g and h_mean must be finite and > 0")
    eta_arr = np.asarray(eta, dtype=np.float64)
    u_arr = np.asarray(u, dtype=np.float64)
    if eta_arr.shape != u_arr.shape or eta_arr.ndim != 1:
        raise ValueError("eta and u must be 1D arrays with matching shape")
    f_eta = h_f * 0.5 * (u_arr + np.roll(u_arr, -1))
    f_u = g_f * 0.5 * (eta_arr + np.roll(eta_arr, -1))
    return f_eta, f_u


def compute_sw_tendencies(
    eta: np.ndarray,
    u: np.ndarray,
    g: float,
    h_mean: float,
    dx: float,
) -> tuple[np.ndarray, np.ndarray]:
    """Compute conservative time tendencies (deta_dt, du_dt)."""
    f_eta, f_u = compute_sw_fluxes(eta, u, g, h_mean)
    return -periodic_flux_divergence(f_eta, dx), -periodic_flux_divergence(f_u, dx)
