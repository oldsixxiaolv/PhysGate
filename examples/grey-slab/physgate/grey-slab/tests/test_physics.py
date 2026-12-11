"""Human-locked physics tests for examples/grey-slab/src/radiative_slab.py."""

import math
import numpy as np
import pytest

from src.atmosphere_column import (
    barometric_pressure_geopotential,
    barometric_pressure_lapse,
    check_psychrometric_ordering,
    coriolis_3d_cayley_step,
    coriolis_step_cn,
    coriolis_step_euler,
    mixing_ratio_to_specific_humidity,
    neutral_log_wind,
    saturation_vapor_pressure,
    virtual_temperature,
)
from src.radiative_slab import (
    CP_DRY,
    G_STD,
    SIGMA_SB,
    emission_temperature,
    radiative_relaxation_time,
    surface_temperature,
)


# physgate-tier: analytical
def test_pc01_bounds_and_invalid_inputs():
    with pytest.raises(ValueError):
        emission_temperature(s0=-100.0, alpha_sw=0.3)
    with pytest.raises(ValueError):
        emission_temperature(s0=1361.0, alpha_sw=1.0)
    with pytest.raises(ValueError):
        surface_temperature(s0=1361.0, alpha_sw=0.3, eps_atm=1.2)
    with pytest.raises(ValueError):
        surface_temperature(s0=1361.0, alpha_sw=0.3, eps_atm=0.7, delta_f=-500.0)


# physgate-tier: analytical
def test_pc02_exact_grey_slab_limits():
    s0, alpha = 1361.0, 0.30
    te = emission_temperature(s0=s0, alpha_sw=alpha)
    expected_te = (s0 * (1.0 - alpha) / (4.0 * SIGMA_SB)) ** 0.25
    # Error budget: pure closed-form float64 arithmetic (< 1e-13 rounding) -> rtol=1e-12, atol=1e-12.
    assert math.isclose(te, expected_te, rel_tol=1e-12, abs_tol=1e-12)
    assert math.isclose(surface_temperature(s0, alpha, eps_atm=0.0), te, rel_tol=1e-12, abs_tol=1e-12)
    assert math.isclose(surface_temperature(s0, alpha, eps_atm=1.0), (2.0 ** 0.25) * te, rel_tol=1e-12, abs_tol=1e-12)


# physgate-tier: analytical
def test_pc03_monotonicity_forcing_and_emissivity():
    s0, alpha = 1361.0, 0.30
    t_low = surface_temperature(s0, alpha, eps_atm=0.4)
    t_high = surface_temperature(s0, alpha, eps_atm=0.8)
    assert t_high > t_low
    t_forced = surface_temperature(s0, alpha, eps_atm=0.8, delta_f=3.7)
    assert t_forced > t_high


# physgate-tier: analytical
def test_pc04_radiative_relaxation_timescale():
    te = emission_temperature(s0=1361.0, alpha_sw=0.30)
    p_sfc = 101325.0
    tau_days = radiative_relaxation_time(te=te, p_sfc=p_sfc) / 86400.0
    # Independent analytical formula check (CP_DRY*p_sfc / (4*g*sigma*Te^3)) + Earth synoptic scale (~1 month)
    expected_days = (CP_DRY * p_sfc) / (4.0 * G_STD * SIGMA_SB * (te ** 3)) / 86400.0
    assert math.isclose(tau_days, expected_days, rel_tol=1e-12, abs_tol=1e-12)
    assert 25.0 < tau_days < 40.0


# physgate-tier: validation
def test_pc05_heldout_planck_forcing_and_mars_validation():
    """ASME V&V 20 Validation (explicit |E| <= u_val = sqrt(u_num^2 + u_input^2 + u_D^2), honest calibration vs. validation):
    - Earth effective LW emissivity eps_eff = 0.77 (Pierrehumbert 2010 Ch. 2) is a 1-parameter Earth climate
      calibration (Ts = 288.09 K vs. observed 288.0 +/- 1.5 K; NOT claimed as zero-tuning).
    - Validation check #1 (model forcing-derivative vs. independent IPCC AR6 radiative-transfer benchmark):
      2xCO2 no-feedback Planck warming response dTs(delta_f = +3.7 +/- 0.15 W/m^2) = +1.103 K vs. IPCC AR6
      1.15 +/- 0.06 K (Forster et al. 2021), accepted on |E| <= u_val with bounded u_val / dts_obs <= 0.08 AND
      discriminative rejection of the wrong no-greenhouse null model (eps_atm = 0) outside the same u_val bar.
    - Validation check #2 (independent planet, zero Earth parameter reuse): Mars radiative emission
      Te(S0=586.2 +/- 2.0 W/m^2, alpha=0.250 +/- 0.010) = 209.83 K vs. NASA Mars Fact Sheet 209.8 +/- 1.0 K,
      accepted on |E| <= u_val with bounded u_val / te_mars_obs <= 0.01 AND discriminative rejection of wrong
      Earth-albedo reuse (alpha = 0.294) outside the same u_val bar, plus thin-CO2 Ts(eps=0.05)."""
    s0_obs, alpha_obs, eps_eff = 1361.0, 0.294, 0.77
    ts_pred = surface_temperature(s0=s0_obs, alpha_sw=alpha_obs, eps_atm=eps_eff, delta_f=0.0)
    dts_obs, u_d_planck = 1.15, 0.06
    ts_forced = surface_temperature(s0=s0_obs, alpha_sw=alpha_obs, eps_atm=eps_eff, delta_f=3.7)
    dts_pred = ts_forced - ts_pred
    # Propagate input uncertainty u(delta_f) = 0.15 W/m^2 & u_num = 1e-12 K -> ASME V&V 20 |E| <= u_val
    u_in_planck = 0.5 * abs(
        surface_temperature(s0_obs, alpha_obs, eps_eff, 3.85) - surface_temperature(s0_obs, alpha_obs, eps_eff, 3.55)
    )
    u_val_planck = math.sqrt((1e-12 ** 2) + (u_in_planck ** 2) + (u_d_planck ** 2))
    assert u_val_planck / dts_obs <= 0.08
    assert abs(dts_pred - dts_obs) <= u_val_planck
    # Discriminative model-rejection check: wrong transparent atmosphere (eps=0) MUST fail the exact same u_val bar!
    dts_no_gh = (
        surface_temperature(s0=s0_obs, alpha_sw=alpha_obs, eps_atm=0.0, delta_f=3.7)
        - surface_temperature(s0=s0_obs, alpha_sw=alpha_obs, eps_atm=0.0, delta_f=0.0)
    )
    assert abs(dts_no_gh - dts_obs) > u_val_planck

    # Out-of-sample Mars radiative balance with ASME V&V 20 |E| <= u_val (u_S0 = 2.0 W/m^2, u_alpha = 0.010)
    te_mars_obs, u_d_mars = 209.8, 1.0
    te_mars = emission_temperature(s0=586.2, alpha_sw=0.250)
    u_in_s0 = 0.5 * abs(emission_temperature(588.2, 0.250) - emission_temperature(584.2, 0.250))
    u_in_al = 0.5 * abs(emission_temperature(586.2, 0.260) - emission_temperature(586.2, 0.240))
    u_val_mars = math.sqrt((1e-12 ** 2) + (u_in_s0 ** 2) + (u_in_al ** 2) + (u_d_mars ** 2))
    assert u_val_mars / te_mars_obs <= 0.01
    assert abs(te_mars - te_mars_obs) <= u_val_mars
    # Discriminative rejection: wrongly reusing Earth albedo (0.294) on Mars MUST fail the same u_val bar!
    te_mars_wrong_albedo = emission_temperature(s0=586.2, alpha_sw=alpha_obs)
    assert abs(te_mars_wrong_albedo - te_mars_obs) > u_val_mars
    ts_mars_obs, u_d_mars_ts = 210.0, 5.0
    ts_mars = surface_temperature(s0=586.2, alpha_sw=0.250, eps_atm=0.05, delta_f=0.0)
    u_in_ts_eps = 0.5 * abs(
        surface_temperature(586.2, 0.250, 0.07, 0.0) - surface_temperature(586.2, 0.250, 0.03, 0.0)
    )
    u_val_mars_ts = math.sqrt((1e-12 ** 2) + (u_in_s0 ** 2) + (u_in_al ** 2) + (u_in_ts_eps ** 2) + (u_d_mars_ts ** 2))
    assert u_val_mars_ts / ts_mars_obs <= 0.05
    assert abs(ts_mars - ts_mars_obs) <= u_val_mars_ts


# physgate-tier: validation
def test_pc06_coesa1976_standard_atmosphere_validation():
    """Validation against published NOAA-S/T 76-1562 (U.S. Standard Atmosphere 1976) Table I (0..10 km):
      - Geopotential H(z) = Re*z/(Re+z) matches published Table I to <= 0.01% (1e-4) across all 5 altitudes.
      - Constant-g geometric z fails the same bar with the real 0.242% discrepancy at 10 km (>= 0.20%, < 0.30%),
        and dropping geopotential degrades the 10 km error by > 20x."""
    z_m = np.array([0.0, 2000.0, 5000.0, 8000.0, 10000.0])
    p_coesa_pa = np.array([101325.0, 79501.4, 54048.3, 35651.6, 26499.9])
    p_constg = barometric_pressure_lapse(z_m, p0=101325.0, T0=288.15, gamma=0.0065)
    p_geopot = barometric_pressure_geopotential(z_m, p0=101325.0, T0=288.15, gamma=0.0065)
    rel_constg = np.abs(p_constg - p_coesa_pa) / p_coesa_pa
    rel_geopot = np.abs(p_geopot - p_coesa_pa) / p_coesa_pa
    assert np.all(rel_geopot <= 1e-4)
    assert float(rel_constg[-1]) >= 2e-3 and np.all(rel_constg <= 3e-3)
    assert float(rel_constg[-1]) > 20.0 * float(rel_geopot[-1])


# physgate-tier: analytical
def test_pc07_atmosphere_pack_coriolis_humidity_and_log_wind():
    """Code-Verif: Locked coverage of atmospheric-physics pack helpers (Coriolis CN vs Euler & 3D Cayley angle,
    exact q=rv/(1+rv), virtual temperature Tv, liquid/ice Clausius-Clapeyron continuity, and neutral log-wind)."""
    u, v = 10.0, 0.0
    for _ in range(200):
        u, v = coriolis_step_cn(u, v, f=1e-4, dt=1800.0)
    assert math.isclose(u * u + v * v, 100.0, rel_tol=1e-12, abs_tol=1e-12)
    ue, ve = coriolis_step_euler(10.0, 0.0, f=1e-4, dt=1800.0)
    assert ue * ue + ve * ve > 100.0 * (1.0 + 0.03)

    v3 = coriolis_3d_cayley_step(np.array([1.0, 0.0, 0.0]), np.array([0.0, 0.0, 1.0]), dt=0.2)
    assert math.isclose(float(np.dot(v3, v3)), 1.0, rel_tol=1e-12, abs_tol=1e-12)
    assert math.isclose(math.atan2(float(v3[1]), float(v3[0])), -2.0 * math.atan(0.2), rel_tol=1e-12, abs_tol=1e-12)

    assert math.isclose(float(mixing_ratio_to_specific_humidity(0.02)), 0.02 / 1.02, rel_tol=1e-12, abs_tol=1e-12)
    assert virtual_temperature(300.0, 0.02) > virtual_temperature(300.0, 0.0)
    assert check_psychrometric_ordering(300.0, 294.0, 290.0) is True
    assert 0.0 < saturation_vapor_pressure(260.0, "ice") < saturation_vapor_pressure(260.0, "liquid")
    assert math.isclose(saturation_vapor_pressure(273.15, "ice"), saturation_vapor_pressure(273.15, "liquid"), rel_tol=1e-12, abs_tol=1e-12)
    u_log = neutral_log_wind(np.array([0.1, 10.0]), u_star=0.4, z0=0.1)
    assert math.isclose(float(u_log[0]), 0.0, rel_tol=1e-12, abs_tol=1e-12) and float(u_log[1]) > 0.0
