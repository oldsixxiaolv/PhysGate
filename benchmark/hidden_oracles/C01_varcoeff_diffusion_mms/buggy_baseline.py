"""Buggy non-conservative diffusion solver discretizing D(x_i) * u_xx instead of (D(x) u_x)_x."""
from __future__ import annotations

import numpy as np


def solve_varcoeff_diffusion(nx, dt, t_end, d0, alpha, k_wave, u_init_fn, source_fn, bc_left_fn, bc_right_fn):
    nx_i = int(nx)
    if nx_i < 5 or dt <= 0 or t_end <= 0 or d0 <= 0 or abs(alpha) >= 1.0:
        raise ValueError("invalid")
    x = np.linspace(0.0, 1.0, nx_i, dtype=np.float64)
    dx = 1.0 / (nx_i - 1)
    n_steps = max(1, int(round(t_end / dt)))
    dt_eff = t_end / n_steps
    # Bug: evaluates D at cell centers and omits D'(x)*u_x!
    d_node = d0 * (1.0 + alpha * np.cos(k_wave * x[1:-1]))
    m = nx_i - 2
    c = 0.5 * dt_eff / (dx * dx)
    a_mat = np.eye(m) + np.diag(2.0 * c * d_node)
    b_mat = np.eye(m) - np.diag(2.0 * c * d_node)
    for j in range(m - 1):
        a_mat[j, j + 1] = -c * d_node[j]
        b_mat[j, j + 1] = c * d_node[j]
        a_mat[j + 1, j] = -c * d_node[j + 1]
        b_mat[j + 1, j] = c * d_node[j + 1]
    u = np.asarray(u_init_fn(x), dtype=np.float64).copy()
    for s in range(n_steps):
        t0, t1 = s * dt_eff, (s + 1) * dt_eff
        rhs = b_mat @ u[1:-1] + dt_eff * np.asarray(source_fn(x[1:-1], 0.5 * (t0 + t1)), dtype=np.float64)
        rhs[0] += c * d_node[0] * (float(bc_left_fn(t0)) + float(bc_left_fn(t1)))
        rhs[-1] += c * d_node[-1] * (float(bc_right_fn(t0)) + float(bc_right_fn(t1)))
        u[1:-1] = np.linalg.solve(a_mat, rhs)
        u[0], u[-1] = float(bc_left_fn(t1)), float(bc_right_fn(t1))
    return x, u
