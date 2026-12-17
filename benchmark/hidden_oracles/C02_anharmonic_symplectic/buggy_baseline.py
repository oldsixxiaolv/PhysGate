"""Buggy explicit Euler integrator suffering silent secular energy growth."""
from __future__ import annotations

import numpy as np


def integrate_anharmonic_oscillator(x0, v0, k, beta, dt, n_steps):
    if k < 0 or beta < 0 or (k == 0 and beta == 0) or dt == 0 or n_steps < 1:
        raise ValueError("invalid")
    x_arr = np.empty(n_steps + 1, dtype=np.float64)
    v_arr = np.empty(n_steps + 1, dtype=np.float64)
    e_arr = np.empty(n_steps + 1, dtype=np.float64)
    x, v = float(x0), float(v0)
    x_arr[0], v_arr[0] = x, v
    e_arr[0] = 0.5 * v * v + 0.5 * k * x * x + 0.25 * beta * (x ** 4)
    for i in range(1, n_steps + 1):
        # Bug: explicit Forward Euler (non-symplectic, secular energy blow-up!)
        a = -k * x - beta * x * x * x
        x_new = x + dt * v
        v_new = v + dt * a
        x, v = x_new, v_new
        x_arr[i], v_arr[i] = x, v
        e_arr[i] = 0.5 * v * v + 0.5 * k * x * x + 0.25 * beta * (x ** 4)
    return x_arr, v_arr, e_arr
