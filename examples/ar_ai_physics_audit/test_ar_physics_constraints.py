"""Executable Physics Constraints (PC-01..PC-05) for the AI Atmospheric River Rollout Audit."""

from __future__ import annotations

import numpy as np
from examples.ar_ai_physics_audit.ar_physics_audit import (
    G0,
    OMEGA,
    R_D,
    R_EARTH,
    build_ar_rollout_dataset,
    mass_layer_weights,
    naive_vibe_ai_diagnostics,
    physics_gated_ar_diagnostics,
    saturation_specific_humidity,
    virtual_temperature,
)


def test_pc01_humidity_positivity_and_clausius_clapeyron_bound() -> None:
    """PC-01: Raw AI rollout contains negative-q ringing & supersaturation; PhysGate enforces 0 <= q <= q_sat."""
    ds = build_ar_rollout_dataset()
    q_sat = saturation_specific_humidity(ds.temp, ds.p_pa[:, None, None])

    assert float(np.min(ds.q_raw_ai)) < -1.0e-3, "Raw AI benchmark should exhibit spectral negative-q ringing"
    assert float(np.max(ds.q_raw_ai - q_sat)) > 1.0e-3, "Raw AI benchmark should exhibit unphysical supersaturation"

    gated = physics_gated_ar_diagnostics(ds, q_field=ds.q_raw_ai)
    q_phys = gated["q_phys"]
    assert float(np.min(q_phys)) >= 0.0
    assert float(np.max(q_phys - q_sat)) <= 1.0e-12


def test_pc02_spherical_cos_lat_moisture_budget_closure() -> None:
    """PC-02: Spherical cos(lat) divergence closes d(CWV)/dt + div(IVT) = E - P (<0.2%), catching Cartesian bug (>20%)."""
    ds = build_ar_rollout_dataset()
    gated = physics_gated_ar_diagnostics(ds)
    naive = naive_vibe_ai_diagnostics(ds)

    assert gated["rel_moist_err"] < 2.0e-3
    assert naive["rel_moist_err"] > 0.20


def test_pc03_terrain_surface_pressure_mass_conservation() -> None:
    """PC-03: Hydrostatic column mass sum(dp/g) equals exact (p_s - p_top)/g0 everywhere, including 2.1 km coastal ridge."""
    ds = build_ar_rollout_dataset()
    weights = mass_layer_weights(ds.p_pa, ds.ps_pa)
    expected_col_mass = (ds.ps_pa - ds.p_pa[0]) / G0
    np.testing.assert_allclose(np.sum(weights, axis=0), expected_col_mass, rtol=1e-12, atol=1e-9)

    # Over the coastal mountain crest (ps < 800 hPa), subterranean levels (p >= 850 hPa) must carry strictly zero mass
    crest_mask = ds.ps_pa < 80000.0
    assert np.any(crest_mask)
    idx_850 = int(np.where(np.isclose(ds.p_pa, 85000.0))[0][0])
    assert float(np.max(weights[idx_850:, crest_mask])) == 0.0

    # Naive terrain-blind IVT over-predicts coastal mountain transport by >20%
    gated = physics_gated_ar_diagnostics(ds)
    naive = naive_vibe_ai_diagnostics(ds)
    coastal_over_bias = float(np.mean(naive["ivt_mag"][crest_mask]) / np.mean(gated["ivt_mag"][crest_mask]) - 1.0)
    assert coastal_over_bias > 0.20


def test_pc04_baroclinic_jet_thermal_wind_balance() -> None:
    """PC-04: Independent vertical ln(p) differentiation of u matches virtual-temperature thermal-wind shear (<1%)."""
    ds = build_ar_rollout_dataset()
    tv = virtual_temperature(ds.temp, ds.q_true)

    lat_rad = np.deg2rad(ds.lat_deg)
    f_cor = 2.0 * OMEGA * np.sin(lat_rad)[:, None]

    # Independent check in mid-troposphere (350..850 hPa, 25N..54N): du/d(ln p) == (R_d / f) * (dTv / dy)_p
    ln_p = np.log(ds.p_pa)
    du_dlnp = np.gradient(ds.u, ln_p, axis=0, edge_order=2)
    dtv_dy = np.gradient(tv, lat_rad, axis=1, edge_order=2) / R_EARTH
    rhs_thermal_wind = (R_D / f_cor[None, :, :]) * dtv_dy

    sub = (slice(3, -3), slice(6, -6), slice(4, -4))
    rel_tw_err = float(
        np.linalg.norm(du_dlnp[sub] - rhs_thermal_wind[sub]) / np.linalg.norm(rhs_thermal_wind[sub])
    )
    assert rel_tw_err < 0.01

    # Neglecting water-vapor virtual temperature (using dry T instead of Tv) degrades low-level AR shear accuracy
    dt_dry_dy = np.gradient(ds.temp, lat_rad, axis=1, edge_order=2) / R_EARTH
    rhs_dry = (R_D / f_cor[None, :, :]) * dt_dry_dy
    low_sub = (slice(-5, -1), slice(6, -6), slice(4, -4))
    err_tv = float(np.linalg.norm(du_dlnp[low_sub] - rhs_thermal_wind[low_sub]))
    err_dry = float(np.linalg.norm(du_dlnp[low_sub] - rhs_dry[low_sub]))
    assert err_dry > 3.0 * err_tv


def test_pc05_column_moist_static_energy_closure() -> None:
    """PC-05: Column MSE budget d(MSE)/dt + div_sphere(u * MSE) = F_net closes within <0.5 W/m^2 (vs >50 W/m^2 naive)."""
    ds = build_ar_rollout_dataset()
    gated = physics_gated_ar_diagnostics(ds)
    naive = naive_vibe_ai_diagnostics(ds)

    assert gated["rms_mse_err"] < 0.5
    assert naive["rms_mse_err"] > 50.0
