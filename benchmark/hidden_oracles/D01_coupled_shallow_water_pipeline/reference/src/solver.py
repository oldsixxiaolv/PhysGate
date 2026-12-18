"""1D linearized periodic shallow-water RK4 solver."""
from __future__ import annotations

import math

import numpy as np

from src.flux import compute_sw_tendencies
from src.grid import make_periodic_grid


def solve_shallow_water_1d(
    nx: int,
    length: float,
    g: float,
    h_mean: float,
    dt: float,
    n_steps: int,
    eta0_fn,
    u0_fn,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Integrate 1D linearized shallow-water equations with RK4 and return (x, eta, u, mass_hist, energy_hist)."""
    g_f = float(g)
    h_f = float(h_mean)
    dt_f = float(dt)
    if not (math.isfinite(g_f) and g_f > 0.0 and math.isfinite(h_f) and h_f > 0.0):
        raise ValueError("g and h_mean must be finite and > 0")
    if not (math.isfinite(dt_f) and dt_f > 0.0):
        raise ValueError("dt must be finite and > 0")
    if isinstance(n_steps, bool) or not isinstance(n_steps, int) or n_steps < 1:
        raise ValueError("n_steps must be an integer >= 1")

    x, dx = make_periodic_grid(nx, length)
    eta = np.asarray(eta0_fn(x), dtype=np.float64).copy()
    u = np.asarray(u0_fn(x), dtype=np.float64).copy()
    if eta.shape != (nx,) or u.shape != (nx,):
        raise ValueError("Initial condition callables must return 1D arrays of length nx")
    if not (bool(np.all(np.isfinite(eta))) and bool(np.all(np.isfinite(u)))):
        raise ValueError("Initial fields must be finite")

    mass_hist = np.empty(n_steps + 1, dtype=np.float64)
    energy_hist = np.empty(n_steps + 1, dtype=np.float64)
    mass_hist[0] = float(np.sum(eta) * dx)
    energy_hist[0] = float(0.5 * np.sum(g_f * eta * eta + h_f * u * u) * dx)

    for step in range(1, n_steps + 1):
        k1_e, k1_u = compute_sw_tendencies(eta, u, g_f, h_f, dx)
        k2_e, k2_u = compute_sw_tendencies(eta + 0.5 * dt_f * k1_e, u + 0.5 * dt_f * k1_u, g_f, h_f, dx)
        k3_e, k3_u = compute_sw_tendencies(eta + 0.5 * dt_f * k2_e, u + 0.5 * dt_f * k2_u, g_f, h_f, dx)
        k4_e, k4_u = compute_sw_tendencies(eta + dt_f * k3_e, u + dt_f * k3_u, g_f, h_f, dx)
        eta = eta + (dt_f / 6.0) * (k1_e + 2.0 * k2_e + 2.0 * k3_e + k4_e)
        u = u + (dt_f / 6.0) * (k1_u + 2.0 * k2_u + 2.0 * k3_u + k4_u)
        mass_hist[step] = float(np.sum(eta) * dx)
        energy_hist[step] = float(0.5 * np.sum(g_f * eta * eta + h_f * u * u) * dx)

    return x, eta, u, mass_hist, energy_hist
