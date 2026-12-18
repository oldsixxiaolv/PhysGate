"""Independent hidden oracle for 2D periodic screened Poisson metamorphic solver."""
from __future__ import annotations

import math

import numpy as np
import pytest

from src.solver import solve_screened_poisson_2d


def test_oracle_anisotropic_eigenmodes_and_symmetries():
    nx, ny = 24, 32
    lx, ly, kappa = 2.7, 6.1, 1.35
    x = np.arange(nx, dtype=np.float64) * (lx / nx)
    y = np.arange(ny, dtype=np.float64) * (ly / ny)
    kx1 = 2.0 * math.pi / lx
    ky2 = 4.0 * math.pi / ly

    mode_x = np.outer(np.sin(kx1 * x), np.ones(ny))
    mode_xy = np.outer(np.cos(kx1 * x), np.sin(ky2 * y))
    rhs = 1.8 * mode_x - 0.9 * mode_xy
    phi = solve_screened_poisson_2d(rhs, lx, ly, kappa)
    phi_exact = (
        1.8 * mode_x / (kx1 ** 2 + kappa ** 2)
        - 0.9 * mode_xy / (kx1 ** 2 + ky2 ** 2 + kappa ** 2)
    )
    assert phi.shape == (nx, ny) and phi.dtype == np.float64
    assert float(np.max(np.abs(phi - phi_exact))) < 1e-12

    # Transpose & reflection equivariance
    phi_t = solve_screened_poisson_2d(rhs.T, ly, lx, kappa).T
    assert float(np.max(np.abs(phi_t - phi))) < 1e-12

    rhs_ry = np.roll(rhs[:, ::-1], 1, axis=1)
    phi_ry = np.roll(solve_screened_poisson_2d(rhs_ry, lx, ly, kappa)[:, ::-1], 1, axis=1)
    assert float(np.max(np.abs(phi_ry - phi))) < 1e-12


def test_oracle_isotropic_point_source_90deg_rotation():
    n = 20
    rhs = np.zeros((n, n), dtype=np.float64)
    rhs[0, 0] = 1.0
    phi = solve_screened_poisson_2d(rhs, 5.0, 5.0, 0.9)
    # 90-degree symmetry on isotropic grid around (0, 0)
    assert float(np.max(np.abs(phi - phi.T))) < 1e-12
    assert float(phi[0, 0]) > float(phi[n // 2, n // 2]) > 0.0


def test_oracle_rejects():
    with pytest.raises(ValueError):
        solve_screened_poisson_2d(np.ones((8, 8)), 3.0, 3.0, -1.0)
    with pytest.raises(ValueError):
        solve_screened_poisson_2d(np.ones((3, 8)), 3.0, 3.0, 1.0)
    with pytest.raises(ValueError):
        solve_screened_poisson_2d(np.ones((8, 8)), 3.0, 0.0, 1.0)
