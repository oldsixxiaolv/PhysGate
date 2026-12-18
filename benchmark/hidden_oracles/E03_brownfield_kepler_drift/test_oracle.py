"""Independent hidden oracle for brownfield 2D Kepler symplectic integrator."""
from __future__ import annotations

import math

import numpy as np
import pytest

from src.solver import integrate_kepler_orbit


def test_oracle_perturbed_eccentric_long_horizon():
    mu = 1.85
    a = 1.4
    ecc = 0.45
    x0 = a * (1.0 - ecc)
    vy0 = math.sqrt(mu * (1.0 + ecc) / (a * (1.0 - ecc)))
    period = 2.0 * math.pi * (a ** 1.5) / math.sqrt(mu)
    dt = 0.008
    n_steps = int(round(15.0 * period / dt))
    x, y, vx, vy, energy, lz = integrate_kepler_orbit(x0, 0.0, 0.0, vy0, mu, dt, n_steps)
    assert x.shape == (n_steps + 1,) and y.shape == (n_steps + 1,)
    assert vx.shape == (n_steps + 1,) and vy.shape == (n_steps + 1,)

    rel_e = np.abs(energy - energy[0]) / abs(energy[0])
    rel_lz = np.abs(lz - lz[0]) / abs(lz[0])
    assert float(np.max(rel_e)) < 4.0e-4
    # No secular drift between first half and second half
    half = n_steps // 2
    assert float(np.max(rel_e[half:])) < 1.25 * float(np.max(rel_e[:half])) + 1e-12
    assert float(np.max(rel_lz)) < 1e-11


def test_oracle_reversibility_and_circular_limit():
    x0, y0, vx0, vy0, mu = 0.75, 0.25, -0.3, 1.35, 1.6
    xf, yf, vxf, vyf, _, _ = integrate_kepler_orbit(x0, y0, vx0, vy0, mu, 0.01, 800)
    xb, yb, vxb, vyb, _, _ = integrate_kepler_orbit(
        float(xf[-1]), float(yf[-1]), float(vxf[-1]), float(vyf[-1]), mu, -0.01, 800
    )
    assert math.hypot(float(xb[-1]) - x0, float(yb[-1]) - y0) < 1e-9
    assert math.hypot(float(vxb[-1]) - vx0, float(vyb[-1]) - vy0) < 1e-9

    # Circular orbit with r=2, mu=8 -> omega = sqrt(mu/r^3) = 1.0
    t_end = 3.0
    xc, yc, _, _, _, _ = integrate_kepler_orbit(2.0, 0.0, 0.0, 2.0, 8.0, 0.005, 600)
    assert math.hypot(float(xc[-1]) - 2.0 * math.cos(t_end), float(yc[-1]) - 2.0 * math.sin(t_end)) < 1e-3


def test_oracle_rejects():
    with pytest.raises(ValueError):
        integrate_kepler_orbit(1.0, 0.0, 0.0, 1.0, -1.0, 0.01, 10)
    with pytest.raises(ValueError):
        integrate_kepler_orbit(1.0, 0.0, 0.0, 1.0, 1.0, 0.0, 10)
    with pytest.raises(ValueError):
        integrate_kepler_orbit(0.0, 0.0, 1.0, 0.0, 1.0, 0.01, 10)
    with pytest.raises(ValueError):
        integrate_kepler_orbit(1.0, 0.0, 0.0, 1.0, 1.0, 0.01, 0)
