"""Independent hidden oracle for 3-module Fourier spectral advection-diffusion pipeline."""
from __future__ import annotations

import math

import numpy as np
import pytest

from src.operators import spectral_derivative, spectral_propagator
from src.solver import solve_spectral_advection_diffusion
from src.wavenumbers import angular_wavenumbers


def test_oracle_wavenumber_scaling_and_derivatives():
    length = 7.3
    nx = 64
    k = angular_wavenumbers(nx, length)
    assert math.isclose(float(k[1]), 2.0 * math.pi / length, rel_tol=1e-12)
    x = np.arange(nx, dtype=np.float64) * (length / nx)
    k2 = 4.0 * math.pi / length
    u = np.sin(k2 * x)
    du = spectral_derivative(u, k, order=1)
    d2u = spectral_derivative(u, k, order=2)
    assert float(np.max(np.abs(du - k2 * np.cos(k2 * x)))) < 1e-11
    assert float(np.max(np.abs(d2u + (k2 ** 2) * u))) < 1e-10
    p = spectral_propagator(k, 1.5, 0.03, 0.4)
    assert p.shape == (nx,) and np.all(np.isfinite(p))


def test_oracle_multimode_perturbed_solution():
    length, c, nu, t_end = 9.2, -2.35, 0.045, 1.15
    k1 = 2.0 * math.pi / length
    k3 = 6.0 * math.pi / length
    x, u = solve_spectral_advection_diffusion(
        64,
        length,
        c,
        nu,
        t_end,
        lambda xv: 1.2 + 0.8 * np.cos(k1 * xv) - 0.35 * np.sin(k3 * xv),
    )
    u_exact = (
        1.2
        + 0.8 * math.exp(-nu * (k1 ** 2) * t_end) * np.cos(k1 * (x - c * t_end))
        - 0.35 * math.exp(-nu * (k3 ** 2) * t_end) * np.sin(k3 * (x - c * t_end))
    )
    assert float(np.max(np.abs(u - u_exact))) < 1e-11


def test_oracle_rejects():
    with pytest.raises(ValueError):
        solve_spectral_advection_diffusion(2, 4.0, 1.0, 0.1, 0.5, lambda x: x)
    with pytest.raises(ValueError):
        solve_spectral_advection_diffusion(16, 4.0, 1.0, -0.1, 0.5, lambda x: x)
    with pytest.raises(ValueError):
        solve_spectral_advection_diffusion(16, -2.0, 1.0, 0.1, 0.5, lambda x: x)
