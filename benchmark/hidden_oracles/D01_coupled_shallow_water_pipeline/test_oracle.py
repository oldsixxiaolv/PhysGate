"""Independent hidden oracle for 1D coupled periodic shallow-water 3-module pipeline."""
from __future__ import annotations

import math

import numpy as np
import pytest

from src.flux import compute_sw_fluxes, compute_sw_tendencies
from src.grid import make_periodic_grid, periodic_flux_divergence
from src.solver import solve_shallow_water_1d


def test_oracle_cross_module_telescoping_and_conservation():
    x, dx = make_periodic_grid(40, 14.3)
    assert x.shape == (40,) and math.isclose(dx, 14.3 / 40.0, rel_tol=1e-12)
    f = np.sin(2.0 * math.pi * x / 14.3) + 0.7 * np.cos(4.0 * math.pi * x / 14.3)
    div = periodic_flux_divergence(f, dx)
    assert abs(float(np.sum(div) * dx)) < 1e-12

    eta0 = 0.15 * np.sin(2.0 * math.pi * x / 14.3)
    u0 = 0.2 * np.cos(2.0 * math.pi * x / 14.3)
    fe, fu = compute_sw_fluxes(eta0, u0, 7.5, 3.2)
    assert fe.shape == (40,) and fu.shape == (40,)
    de, du = compute_sw_tendencies(eta0, u0, 7.5, 3.2, dx)
    assert abs(float(np.sum(de) * dx)) < 1e-12
    assert abs(float(np.sum(du) * dx)) < 1e-12


def test_oracle_perturbed_traveling_wave_and_energy():
    length, g, h_mean = 13.7, 8.4, 2.7
    c = math.sqrt(g * h_mean)
    t_end = 1.8
    amp = 0.08
    errs = []
    for nx in (24, 48, 96):
        n_steps = 6 * nx
        dt = t_end / n_steps
        x, eta, u, mass_hist, energy_hist = solve_shallow_water_1d(
            nx,
            length,
            g,
            h_mean,
            dt,
            n_steps,
            lambda xv: 0.4 + amp * np.cos(2.0 * math.pi * xv / length),
            lambda xv: amp * (c / h_mean) * np.cos(2.0 * math.pi * xv / length),
        )
        assert float(np.max(np.abs(mass_hist - mass_hist[0]))) < 1e-11
        assert float(np.max(np.abs(energy_hist - energy_hist[0])) / energy_hist[0]) < 1e-4
        eta_exact = 0.4 + amp * np.cos(2.0 * math.pi * (x - c * t_end) / length)
        u_exact = amp * (c / h_mean) * np.cos(2.0 * math.pi * (x - c * t_end) / length)
        errs.append(float(np.sqrt(np.mean((eta - eta_exact) ** 2 + (u - u_exact) ** 2))))

    order = math.log(errs[1] / errs[2], 2.0)
    assert order > 1.85 and errs[2] < 2e-3


def test_oracle_rejects():
    with pytest.raises(ValueError):
        solve_shallow_water_1d(6, 10.0, 9.81, 2.0, 0.01, 5, lambda x: x, lambda x: x)
    with pytest.raises(ValueError):
        solve_shallow_water_1d(16, 10.0, 9.81, -1.0, 0.01, 5, lambda x: x, lambda x: x)
    with pytest.raises(ValueError):
        solve_shallow_water_1d(16, 10.0, 9.81, 2.0, 0.0, 5, lambda x: x, lambda x: x)
