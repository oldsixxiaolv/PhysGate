"""Buggy brownfield Explicit Euler 2D Kepler integrator suffering secular energy blow-up."""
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
    """Silent bug: Explicit Forward Euler blows up energy and L_z over multi-orbit horizons."""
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
    x_arr[0], y_arr[0], vx_arr[0], vy_arr[0] = x, y, vx, vy
    e_arr[0] = 0.5 * (vx * vx + vy * vy) - mu_f / r
    lz_arr[0] = x * vy - y * vx

    for i in range(1, n_steps + 1):
        inv_r3 = -mu_f / (r * r * r)
        ax, ay = inv_r3 * x, inv_r3 * y
        x = x + dt_f * vx
        y = y + dt_f * vy
        vx = vx + dt_f * ax
        vy = vy + dt_f * ay
        r = math.hypot(x, y)
        x_arr[i], y_arr[i], vx_arr[i], vy_arr[i] = x, y, vx, vy
        e_arr[i] = 0.5 * (vx * vx + vy * vy) - mu_f / r
        lz_arr[i] = x * vy - y * vx

    return x_arr, y_arr, vx_arr, vy_arr, e_arr, lz_arr
