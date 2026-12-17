"""Reference conservative Crank-Nicolson solver for u_t = (D(x) u_x)_x + S(x, t)."""
from __future__ import annotations

import math
import numpy as np


def solve_varcoeff_diffusion(nx, dt, t_end, d0, alpha, k_wave, u_init_fn, source_fn, bc_left_fn, bc_right_fn):
    nx_i = int(nx)
    dt_f = float(dt)
    te_f = float(t_end)
    d0_f = float(d0)
    a_f = float(alpha)
    k_f = float(k_wave)

    if nx_i < 5 or dt_f <= 0.0 or te_f <= 0.0 or d0_f <= 0.0 or abs(a_f) >= 1.0:
        raise ValueError("Invalid PDE parameters")
    if not all(math.isfinite(v) for v in (dt_f, te_f, d0_f, a_f, k_f)):
        raise ValueError("Parameters must be finite")

    x = np.linspace(0.0, 1.0, nx_i, dtype=np.float64)
    dx = 1.0 / (nx_i - 1)
    n_steps = max(1, int(round(te_f / dt_f)))
    dt_eff = te_f / n_steps

    # Midpoint face diffusivities D_{i+1/2} for i = 0..nx-2
    x_mid = 0.5 * (x[:-1] + x[1:])
    d_face = d0_f * (1.0 + a_f * np.cos(k_f * x_mid))

    m = nx_i - 2
    # Spatial operator L on interior nodes: (L u)_j = (D_{j+1/2}(u_{j+1}-u_j) - D_{j-1/2}(u_j-u_{j-1})) / dx^2
    d_left = d_face[:-1]   # D_{i-1/2} for interior i=1..nx-2
    d_right = d_face[1:]   # D_{i+1/2} for interior i=1..nx-2
    inv_dx2 = 1.0 / (dx * dx)

    # Build (I - 0.5*dt*L) and (I + 0.5*dt*L)
    c = 0.5 * dt_eff * inv_dx2
    a_mat = np.zeros((m, m), dtype=np.float64)
    b_mat = np.zeros((m, m), dtype=np.float64)
    idx = np.arange(m)
    a_mat[idx, idx] = 1.0 + c * (d_left + d_right)
    b_mat[idx, idx] = 1.0 - c * (d_left + d_right)
    if m > 1:
        sub = np.arange(1, m)
        sup = np.arange(0, m - 1)
        a_mat[sub, sup] = -c * d_left[1:]
        b_mat[sub, sup] = c * d_left[1:]
        a_mat[sup, sub] = -c * d_right[:-1]
        b_mat[sup, sub] = c * d_right[:-1]

    u = np.asarray(u_init_fn(x), dtype=np.float64).copy()
    u[0] = float(bc_left_fn(0.0))
    u[-1] = float(bc_right_fn(0.0))

    for step in range(n_steps):
        t0 = step * dt_eff
        t1 = (step + 1) * dt_eff
        t_mid = 0.5 * (t0 + t1)
        g_l0, g_r0 = float(bc_left_fn(t0)), float(bc_right_fn(t0))
        g_l1, g_r1 = float(bc_left_fn(t1)), float(bc_right_fn(t1))

        rhs = b_mat @ u[1:-1] + dt_eff * np.asarray(source_fn(x[1:-1], t_mid), dtype=np.float64)
        rhs[0] += c * d_left[0] * (g_l0 + g_l1)
        rhs[-1] += c * d_right[-1] * (g_r0 + g_r1)

        u[1:-1] = np.linalg.solve(a_mat, rhs)
        u[0] = g_l1
        u[-1] = g_r1

    return x, u
