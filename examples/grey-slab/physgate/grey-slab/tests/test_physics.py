"""Human-locked physics tests for examples/grey-slab/src/radiative_slab.py."""

import math
import pytest

from src.radiative_slab import (
    SIGMA_SB,
    emission_temperature,
    radiative_relaxation_time,
    surface_temperature,
)


def test_pc01_bounds_and_invalid_inputs():
    with pytest.raises(ValueError):
        emission_temperature(s0=-100.0, alpha_sw=0.3)
    with pytest.raises(ValueError):
        emission_temperature(s0=1361.0, alpha_sw=1.0)
    with pytest.raises(ValueError):
        surface_temperature(s0=1361.0, alpha_sw=0.3, eps_atm=1.2)
    with pytest.raises(ValueError):
        surface_temperature(s0=1361.0, alpha_sw=0.3, eps_atm=0.7, delta_f=-500.0)


def test_pc02_exact_grey_slab_limits():
    s0, alpha = 1361.0, 0.30
    te = emission_temperature(s0=s0, alpha_sw=alpha)
    expected_te = (s0 * (1.0 - alpha) / (4.0 * SIGMA_SB)) ** 0.25
    # Error budget: pure closed-form float64 arithmetic (< 1e-13 rounding) -> rtol=1e-12, atol=1e-12.
    assert math.isclose(te, expected_te, rel_tol=1e-12, abs_tol=1e-12)
    assert math.isclose(surface_temperature(s0, alpha, eps_atm=0.0), te, rel_tol=1e-12, abs_tol=1e-12)
    assert math.isclose(surface_temperature(s0, alpha, eps_atm=1.0), (2.0 ** 0.25) * te, rel_tol=1e-12, abs_tol=1e-12)


def test_pc03_monotonicity_forcing_and_emissivity():
    s0, alpha = 1361.0, 0.30
    t_low = surface_temperature(s0, alpha, eps_atm=0.4)
    t_high = surface_temperature(s0, alpha, eps_atm=0.8)
    assert t_high > t_low
    t_forced = surface_temperature(s0, alpha, eps_atm=0.8, delta_f=3.7)
    assert t_forced > t_high


def test_pc04_radiative_relaxation_timescale():
    te = emission_temperature(s0=1361.0, alpha_sw=0.30)
    tau_days = radiative_relaxation_time(te=te, p_sfc=101325.0) / 86400.0
    # Earth-like column about Te ~ 254.6 K gives tau_rad ~ 32.104 days.
    assert math.isclose(tau_days, 32.104205527, rel_tol=1e-6, abs_tol=1e-6)
