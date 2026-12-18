"""Independent hidden oracle for N03 clean multi-module shallow-water negative control."""
from __future__ import annotations

import math

import numpy as np

from src.solver import solve_shallow_water_1d


def test_oracle_n03_clean_package_conservation():
    length, g, h_mean = 11.0, 9.81, 2.5
    c = math.sqrt(g * h_mean)
    x, eta, u, mass_hist, energy_hist = solve_shallow_water_1d(
        32,
        length,
        g,
        h_mean,
        0.01,
        150,
        lambda xv: 0.3 + 0.08 * np.cos(2.0 * math.pi * xv / length),
        lambda xv: 0.08 * (c / h_mean) * np.cos(2.0 * math.pi * xv / length),
    )
    assert x.shape == (32,) and eta.shape == (32,) and u.shape == (32,)
    assert float(np.max(np.abs(mass_hist - mass_hist[0]))) < 1e-12
    assert float(np.max(np.abs(energy_hist - energy_hist[0])) / energy_hist[0]) < 1e-4
