"""Reference Velocity Verlet symplectic integrator for 1D anharmonic oscillator."""
from __future__ import annotations

import math
import numpy as np


def integrate_anharmonic_oscillator(x0, v0, k, beta, dt, n_steps):
    x0_f, v0_f = float(x0), float(v0)
    k_f, b_f, dt_f = float(k), float(beta), float(dt)
    n_i = int(n_steps)
    if not all(math.isfinite(z) for z in (x0_f, v0_f, k_f, b_f, dt_f)):
        raise ValueError("Inputs must be finite")
    if k_f < 0.0 or b_f < 0.0 or (k_f == 0.0 and b_f == 0.0) or dt_f == 0.0 or n_i < 1:
        raise ValueError("Invalid oscillator parameters")

    x_arr = np.empty(n_i + 1, dtype=np.float64)
    v_arr = np.empty(n_i + 1, dtype=np.float64)
    e_arr = np.empty(n_i + 1, dtype=np.float64)

    x, v = x0_f, v0_f
    a = -k_f * x - b_f * x * x * x
    x_arr[0] = x
    v_arr[0] = v
    e_arr[0] = 0.5 * v * v + 0.5 * k_f * x * x + 0.25 * b_f * (x ** 4)

    for i in range(1, n_i + 1):
        v_half = v + 0.5 * dt_f * a
        x = x + dt_f * v_half
        a = -k_f * x - b_f * x * x * x
        v = v_half + 0.5 * dt_f * a
        x_arr[i] = x
        v_arr[i] = v
        e_arr[i] = 0.5 * v * v + 0.5 * k_f * x * x + 0.25 * b_f * (x ** 4)

    return x_arr, v_arr, e_arr
