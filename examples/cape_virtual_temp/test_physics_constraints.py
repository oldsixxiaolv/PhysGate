"""Automated Physics Constraint Test Suite (PC-01 through PC-05) for PhysGate Demo.

Design & Independence Disclosures:
- PC-01: Realistic sounding plausibility bounds (1500 <= CAPE < 5000 J/kg, -500 < CIN < 0),
  supersaturation clamping, unphysical boiling-state rejection, and deep cold stratospheric
  ascent down to 40 hPa without root-bracket failure.
- PC-02: (A) Non-circular dry-limit check against fundamental KAPPA_D = R_D / C_PD (~0.2854131,
  quantifying Bolton's rounded 0.2854 constant offset ~0.0028 K and CAPE ~0.40 J/kg; thresholds
  0.01 K and 0.5 J/kg set after observing that deterministic rounding gap); (B) Independent
  8th-order Runge-Kutta (DOP853) saturated moist-neutral cloud-layer ascent (950 -> 250 hPa,
  post-hoc bounds 0.05 K and 5.0 J/kg inside Kirchhoff linear-L_v(T) closure); and (C) Direct
  sub-picokelvin IEEE-754 deadband verification on integrate_buoyancy_from_profiles.
- PC-03: Published Smithsonian Meteorological Tables saturation vapor pressure values
  (0, 20, 30 C), LCL saturation-crossing internal self-consistency identity, and differential
  pseudoadiabatic lapse-rate ODE formulation consistency check (inside Kirchhoff linear L_v(T)
  closure; sign-changing residual +0.009 K near 700 hPa to -0.025 K near 300 hPa; ±0.050 K
  acceptance band set after observing max |dT| = 0.025 K).
- PC-04: Virtual temperature buoyancy monotonicity on warm moist convection.
- PC-05: Exact analytical piecewise-linear multi-layer positive buoyancy closure.
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pytest
from scipy.integrate import solve_ivp

from cape_bolton1980 import (
    C_PD,
    EPSILON,
    KAPPA_D,
    R_D,
    R_V,
    compute_surface_cape_cin,
    integrate_buoyancy_from_profiles,
    lcl_bolton1980,
    load_sounding_csv,
    parcel_ascent_profile,
    saturation_mixing_ratio,
    saturation_vapor_pressure_hpa,
)

DATA_CSV = Path(__file__).resolve().parent / "data" / "sounding.csv"
PC03_SURFACE: tuple[float, float, float] = (1000.0, 302.15, 296.15)
PC03_ACCEPTANCE_BAND_K: float = 0.05


def integrate_pseudoadiabat_ode_rk8(
    p_eval_hpa: np.ndarray,
    p_start_hpa: float,
    t_start_k: float,
) -> np.ndarray:
    """Integrate pseudoadiabatic dT/d(ln p) via 8th-order Runge-Kutta (DOP853)
    using Magnus-Tetens saturation and Kirchhoff linear L_v(T) closure.
    """
    def dT_dlnp(ln_p: float, y: list[float]) -> list[float]:
        T = y[0]
        p_pa = np.exp(ln_p)
        t_c = T - 273.15
        lv = 2.501e6 - 2370.0 * t_c
        es_pa = 610.94 * np.exp(17.625 * t_c / (t_c + 243.04))
        rs = EPSILON * es_pa / (p_pa - es_pa)
        pfac = p_pa / (p_pa - es_pa)
        c_pm = C_PD + rs * 1875.0
        numer = (R_D * T + lv * rs) * pfac
        denom = c_pm + (lv * lv * rs) / (R_V * T * T) * pfac
        return [numer / denom]

    p_arr = np.asarray(p_eval_hpa, dtype=float)
    sol = solve_ivp(
        dT_dlnp,
        t_span=(float(np.log(p_start_hpa * 100.0)), float(np.log(p_arr[-1] * 100.0))),
        y0=[float(t_start_k)],
        t_eval=np.log(p_arr * 100.0),
        method="DOP853",
        rtol=1e-11,
        atol=1e-12,
    )
    if not sol.success:
        raise RuntimeError(f"DOP853 moist-adiabat integration failed: {sol.message}")
    return sol.y[0]


def test_pc01_plausibility_bounds_clamping_and_stratospheric_ascent() -> None:
    """PC-01: Realistic sounding bounds (1500 <= CAPE < 5000 J/kg, -500 < CIN < 0,
    500 < p_LCL <= p_0), supersaturation clamping, unphysical e>=p rejection, and
    cold stratospheric ascent up to 40 hPa.
    """
    p, t_env, td_env = load_sounding_csv(DATA_CSV)
    res_std = compute_surface_cape_cin(p, t_env, td_env, use_virtual_temp=True)
    assert np.isfinite(res_std.cape) and 1500.0 <= res_std.cape < 5000.0
    assert np.isfinite(res_std.cin) and -500.0 < res_std.cin < 0.0
    assert 500.0 < res_std.p_lcl_hpa <= p[0]
    assert res_std.p_lfc_hpa is not None and res_std.p_el_hpa is not None
    assert res_std.p_el_hpa < res_std.p_lfc_hpa < res_std.p_lcl_hpa <= p[0]

    # Supersaturation observation noise clamping (Td > T -> p_LCL == p_0, T_LCL == T_0)
    td_noisy = td_env.copy()
    td_noisy[0] = t_env[0] + 0.8
    td_noisy[6] = t_env[6] + 1.2
    res_clamped = compute_surface_cape_cin(p, t_env, td_noisy, use_virtual_temp=True)
    assert abs(res_clamped.p_lcl_hpa - p[0]) < 1e-12
    assert abs(res_clamped.t_lcl_k - t_env[0]) < 1e-12

    # Unphysical boiling state (e_s >= p) must raise ValueError rather than silently clamping
    with pytest.raises(ValueError, match="Unphysical"):
        saturation_mixing_ratio(50.0, 320.0)

    # Cold winter parcel ascending deep into stratosphere (1000 -> 40 hPa) must not crash
    p_deep = np.linspace(1000.0, 40.0, 60)
    t_cold, r_cold, p_lcl_c, _ = parcel_ascent_profile(p_deep, 1000.0, 260.0, 255.0)
    assert np.all(np.isfinite(t_cold)) and np.all(np.diff(t_cold) < 0.0)
    assert 900.0 < p_lcl_c < 960.0 and np.all(r_cold > 0.0)


def test_pc02_fundamental_dry_kappa_and_saturated_neutral_consistency() -> None:
    """PC-02:
    Part A: Independent fundamental KAPPA_D = R_D / C_PD dry-adiabatic limit (post-hoc bounds
            0.01 K and 0.5 J/kg bounding the analytic ~0.0028 K / ~0.40 J/kg rounding offset
            between KAPPA_D = 0.2854131 and Bolton's rounded 0.2854).
    Part B: Non-circular saturated moist-neutral cloud ascent (950 -> 250 hPa) built from the
            independent DOP853 pseudoadiabatic ODE (never calling parcel_ascent_profile on
            itself; post-hoc bounds 0.05 K and 5.0 J/kg within Kirchhoff closure).
    Part C: Sub-picokelvin IEEE-754 roundoff deadband check on integrate_buoyancy_from_profiles.
    """
    # Part A: Build dry neutral profile from fundamental KAPPA_D = R_D / C_PD (~0.2854131)
    p_dry = np.linspace(1000.0, 400.0, 35)
    t_env_dry = 300.0 * (p_dry / 1000.0) ** KAPPA_D
    td_env_dry = np.full_like(p_dry, 185.0)
    res_dry = compute_surface_cape_cin(p_dry, t_env_dry, td_env_dry, use_virtual_temp=False)
    assert float(np.max(np.abs(res_dry.t_parcel_eff_k - res_dry.t_env_eff_k))) < 0.01
    assert res_dry.cape < 0.5 and abs(res_dry.cin) < 0.5

    # Part B: Build saturated moist-neutral environment (950 -> 250 hPa) via independent DOP853 ODE
    p_sat = np.linspace(950.0, 250.0, 40)
    t_env_sat = integrate_pseudoadiabat_ode_rk8(p_sat, 950.0, 295.0)
    res_sat = compute_surface_cape_cin(p_sat, t_env_sat, t_env_sat, use_virtual_temp=True)
    assert abs(res_sat.p_lcl_hpa - 950.0) < 1e-12
    assert float(np.max(np.abs(res_sat.t_parcel_eff_k - res_sat.t_env_eff_k))) < 0.05
    assert res_sat.cape < 5.0 and abs(res_sat.cin) < 5.0

    # Part C: Direct deadband verification (1e-14 K alternating IEEE-754 chatter -> exact zero)
    dt_chatter = np.where(np.arange(len(p_sat)) % 2 == 0, 1e-14, -1e-14)
    cape_z, cin_z, lfc_z, el_z, layers_z = integrate_buoyancy_from_profiles(p_sat, dt_chatter)
    assert cape_z == 0.0 and cin_z == 0.0
    assert lfc_z is None and el_z is None and layers_z == []


def test_pc03_smithsonian_table_lcl_identity_and_ode_formulation_check() -> None:
    """PC-03:
    Part A1: Published Smithsonian Meteorological Tables saturation vapor pressure values
             (0, 20, 30 C) with uniform 0.03 hPa tolerance (30 C row is tightest at ~0.026 hPa).
    Part A2: LCL saturation-crossing internal self-consistency identity r_s(p_LCL, T_LCL) == r_0
             (relative mixing-ratio criterion rel_err < 2.5e-3; Eq. 21/22 self-consistency).
    Part B:  Formulation-consistency check inside Kirchhoff linear-L_v(T) closure comparing
             saturated theta_ep (T_L := T_local) root-finding against Magnus-Tetens RK8 ODE
             (observed sign-changing residual: +0.009 K near 700 hPa, zero near 500 hPa, to
             -0.025 K near 300 hPa; ±0.050 K post-hoc acceptance band).
    """
    # Part A1: Published Smithsonian Meteorological Tables e_s values [hPa]
    smithsonian_refs = [(273.15, 6.1078), (293.15, 23.373), (303.15, 42.430)]
    for t_k, es_ref_hpa in smithsonian_refs:
        es_calc = float(saturation_vapor_pressure_hpa(t_k))
        assert abs(es_calc - es_ref_hpa) < 0.03

    # Part A2: Internal saturation-crossing identity of Eq. (21)/(22)
    for t0_k, td0_k in [(303.15, 298.15), (301.15, 293.15), (293.15, 278.15)]:
        p_lcl, t_lcl, r0 = lcl_bolton1980(1000.0, t0_k, td0_k)
        rs_at_lcl = saturation_mixing_ratio(p_lcl, t_lcl)
        rel_err = abs(rs_at_lcl - r0) / r0
        assert rel_err < 2.5e-3, f"LCL saturation crossing mismatch: {rel_err:.5f}"

    # Part B: Differential pseudoadiabatic lapse-rate ODE formulation consistency check
    p0, t0, td0 = PC03_SURFACE
    p_lcl, t_lcl, _ = lcl_bolton1980(p0, t0, td0)
    p_eval = np.linspace(p_lcl, 200.0, 50)
    t_bolton, _, _, _ = parcel_ascent_profile(p_eval, p0, t0, td0)
    t_ode = integrate_pseudoadiabat_ode_rk8(p_eval, p_lcl, t_lcl)
    max_abs_diff_k = float(np.max(np.abs(t_bolton - t_ode)))
    assert max_abs_diff_k < PC03_ACCEPTANCE_BAND_K, (
        f"Bolton vs ODE diverged by {max_abs_diff_k:.4f} K (limit {PC03_ACCEPTANCE_BAND_K:.3f} K)"
    )


def test_pc04_virtual_temperature_monotonicity_in_moist_convection() -> None:
    """PC-04: Warm moist boundary-layer parcel ascending through drier free troposphere
    must satisfy CAPE_Tv > CAPE_T and |CIN_Tv| < |CIN_T|.
    """
    p, t_env, td_env = load_sounding_csv(DATA_CSV)
    res_tv = compute_surface_cape_cin(p, t_env, td_env, use_virtual_temp=True)
    res_dry = compute_surface_cape_cin(p, t_env, td_env, use_virtual_temp=False)

    assert res_tv.cape > res_dry.cape + 100.0
    assert abs(res_tv.cin) < abs(res_dry.cin)


def test_pc05_multilayer_elevated_inversion_exact_closure() -> None:
    """PC-05 (Illustrative Multi-Layer Cap Check): Two positive buoyancy layers separated by an
    elevated negative-buoyancy inversion must match the exact analytical piecewise integral.
    """
    s_nodes = np.array([0.0, 0.2, 0.4, 0.6, 0.7, 0.8, 1.1, 1.4, 1.5])
    dt_nodes = np.array([-2.0, 0.0, 4.0, 0.0, -1.5, 0.0, 5.0, 0.0, -3.0])
    p_nodes = 1000.0 * np.exp(-s_nodes)

    cape_multi, cin_multi, _, _, layers = integrate_buoyancy_from_profiles(p_nodes, dt_nodes, multi_layer=True)
    cape_single, _, _, _, _ = integrate_buoyancy_from_profiles(p_nodes, dt_nodes, multi_layer=False)

    exact_layer1 = 0.8 * R_D
    exact_layer2 = 1.5 * R_D
    exact_cin = -0.2 * R_D

    assert len(layers) == 2
    assert abs(cape_single - exact_layer1) < 1e-10
    assert abs(cape_multi - (exact_layer1 + exact_layer2)) < 1e-10
    assert abs(cin_multi - exact_cin) < 1e-10


ALL_PHYSICS_TESTS = [
    test_pc01_plausibility_bounds_clamping_and_stratospheric_ascent,
    test_pc02_fundamental_dry_kappa_and_saturated_neutral_consistency,
    test_pc03_smithsonian_table_lcl_identity_and_ode_formulation_check,
    test_pc04_virtual_temperature_monotonicity_in_moist_convection,
    test_pc05_multilayer_elevated_inversion_exact_closure,
]
