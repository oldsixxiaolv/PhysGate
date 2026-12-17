"""1D conservative variable-coefficient diffusion PDE solver (Crank-Nicolson)."""
from __future__ import annotations


def solve_varcoeff_diffusion(nx, dt, t_end, d0, alpha, k_wave, u_init_fn, source_fn, bc_left_fn, bc_right_fn):
    """Solve u_t = (D(x) u_x)_x + S(x, t) on [0, 1] and return (x, u_final)."""
    raise NotImplementedError
