"""1D periodic Fourier spectral advection-diffusion solver."""
from __future__ import annotations

import math

import numpy as np

from src.operators import spectral_propagator
from src.wavenumbers import angular_wavenumbers


def solve_spectral_advection_diffusion(
    nx: int,
    length: float,
    c: float,
    nu: float,
    t_end: float,
    u0_fn,
) -> tuple[np.ndarray, np.ndarray]:
    """Solve u_t + c*u_x = nu*u_xx on periodic [0, length) and return (x, u_final)."""
    if isinstance(nx, bool) or not isinstance(nx, int) or nx < 4:
        raise ValueError("nx must be an integer >= 4")
    length_f = float(length)
    c_f = float(c)
    nu_f = float(nu)
    t_f = float(t_end)
    if not (math.isfinite(length_f) and length_f > 0.0):
        raise ValueError("length must be finite and > 0")
    if not (math.isfinite(c_f) and math.isfinite(nu_f) and math.isfinite(t_f)):
        raise ValueError("c, nu, and t_end must be finite")
    if nu_f < 0.0 or t_f < 0.0:
        raise ValueError("nu and t_end must be >= 0")

    dx = length_f / float(nx)
    x = np.arange(nx, dtype=np.float64) * dx
    u0 = np.asarray(u0_fn(x), dtype=np.float64)
    if u0.shape != (nx,) or not bool(np.all(np.isfinite(u0))):
        raise ValueError("u0_fn(x) must return a finite 1D array of length nx")

    k_ang = angular_wavenumbers(nx, length_f)
    prop = spectral_propagator(k_ang, c_f, nu_f, t_f)
    u_final = np.fft.ifft(np.fft.fft(u0) * prop).real.astype(np.float64)
    return x, u_final
