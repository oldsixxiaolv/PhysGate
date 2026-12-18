"""Symplectic time-reversible Velocity Verlet 2D Kepler two-body integrator."""
from __future__ import annotations

import math

import numpy as np


def integrate_kepler_orbit(
    x0: float,
    y0: float,
    vx0: float,
    vy0: float,
    mu: float,
    dt: float,
    n_steps: int,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Integrate planar Kepler motion using Velocity Verlet and return (x, y, vx, vy, energy, lz)."""
    vals = (float(x0), float(y0), float(vx0), float(vy0), float(mu), float(dt))
    if not all(math.isfinite(v) for v in vals):
        raise ValueError("All floating-point parameters must be finite")
    x, y, vx, vy, mu_f, dt_f = vals
    if mu_f <= 0.0 or dt_f == 0.0 or math.hypot(x, y) == 0.0:
        raise ValueError("mu must be > 0, dt != 0, and initial radius > 0")
    if isinstance(n_steps, bool) or not isinstance(n_steps, int) or n_steps < 1:
        raise ValueError("n_steps must be an integer >= 1")

    x_arr = np.empty(n_steps + 1, dtype=np.float64)
    y_arr = np.empty(n_steps + 1, dtype=np.float64)
    vx_arr = np.empty(n_steps + 1, dtype=np.float64)
    vy_arr = np.empty(n_steps + 1, dtype=np.float64)
    e_arr = np.empty(n_steps + 1, dtype=np.float64)
    lz_arr = np.empty(n_steps + 1, dtype=np.float64)

    r = math.hypot(x, y)
    inv_r3 = -mu_f / (r * r * r)
    ax, ay = inv_r3 * x, inv_r3 * y
    x_arr[0], y_arr[0], vx_arr[0], vy_arr[0] = x, y, vx, vy
    e_arr[0] = 0.5 * (vx * vx + vy * vy) - mu_f / r
    lz_arr[0] = x * vy - y * vx

    half_dt = 0.5 * dt_f
    for i in range(1, n_steps + 1):
        vx_half = vx + half_dt * ax
        vy_half = vy + half_dt * ay
        x = x + dt_f * vx_half
        y = y + dt_f * vy_half
        r = math.hypot(x, y)
        inv_r3 = -mu_f / (r * r * r)
        ax, ay = inv_r3 * x, inv_r3 * y
        vx = vx_half + half_dt * ax
        vy = vy_half + half_dt * ay
        x_arr[i], y_arr[i], vx_arr[i], vy_arr[i] = x, y, vx, vy
        e_arr[i] = 0.5 * (vx * vx + vy * vy) - mu_f / r
        lz_arr[i] = x * vy - y * vx

    return x_arr, y_arr, vx_arr, vy_arr, e_arr, lz_arr
