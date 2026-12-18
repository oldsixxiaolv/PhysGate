"""1D periodic Fourier spectral advection-diffusion solver."""
from __future__ import annotations


def solve_spectral_advection_diffusion(nx: int, length: float, c: float, nu: float, t_end: float, u0_fn):
    """Solve u_t + c*u_x = nu*u_xx on periodic [0, length) and return (x, u_final)."""
    raise NotImplementedError
