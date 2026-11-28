"""Non-circular Physics Constraints (PC-01..PC-05) verified against independent high-res calculus truth."""

from __future__ import annotations

import numpy as np
from examples.ar_ai_physics_audit.ar_physics_audit import (
    G0,
    OMEGA,
    R_D,
    R_EARTH,
    build_ar_benchmark_dataset,
    mass_layer_weights,
    run_physgate_diagnostics,
    run_unconstrained_ai_diagnostics,
    saturation_specific_humidity,
    virtual_temperature,
)


def test_pc01_humidity_positivity_and_clausius_clapeyron_bound() -> None:
    """PC-01: Raw AI input violates 0 <= q <= q_sat; PhysGate projects strictly onto physical humidity bounds."""
    ds = build_ar_benchmark_dataset()
    q_sat = saturation_specific_humidity(ds.temp, ds.p_pa[:, None, None])

    assert float(np.min(ds.q_raw_ai)) < -1.0e-3
    assert float(np.max(ds.q_raw_ai - q_sat)) > 1.0e-3

    gated = run_physgate_diagnostics(ds, q_in=ds.q_raw_ai)
    q_phys = gated["q_phys"]
    assert float(np.min(q_phys)) >= 0.0
    assert float(np.max(q_phys - q_sat)) <= 1.0e-12


def test_pc02_spherical_divergence_vs_independent_highres_reference() -> None:
    """PC-02: PhysGate spherical div(IVT) matches independent fine-grid reference (<3.5%), catching flat-Earth bug (>25%)."""
    ds = build_ar_benchmark_dataset()
    gated = run_physgate_diagnostics(ds)
    naive = run_unconstrained_ai_diagnostics(ds)

    assert 0.0 < gated["div_ivt_err_pct"] < 3.5
    assert naive["div_ivt_err_pct"] > 25.0


def test_pc03_terrain_mass_conservation_and_coastal_ivt_accuracy() -> None:
    """PC-03: Hydrostatic weights sum to (p_s - p_top)/g0 with zero underground mass; coastal IVT matches 1-hPa truth (<2.5%)."""
    ds = build_ar_benchmark_dataset()
    w = mass_layer_weights(ds.p_pa, ds.ps_pa)
    np.testing.assert_allclose(np.sum(w, axis=0), (ds.ps_pa - ds.p_pa[0]) / G0, rtol=1e-12, atol=1e-9)

    crest_mask = ds.ps_pa < 82000.0
    idx_850 = int(np.where(np.isclose(ds.p_pa, 85000.0))[0][0])
    assert float(np.max(w[idx_850:, crest_mask])) == 0.0

    gated = run_physgate_diagnostics(ds)
    naive = run_unconstrained_ai_diagnostics(ds)
    assert abs(gated["coastal_ivt_err_pct"]) < 2.5
    assert naive["coastal_ivt_err_pct"] > 30.0


def test_pc04_baroclinic_jet_thermal_wind_balance() -> None:
    """PC-04: Mid-tropospheric vertical ln(p) shear matches virtual-temperature thermal wind (<1.0%); dry T degrades >3x."""
    ds = build_ar_benchmark_dataset()
    tv = virtual_temperature(ds.temp, ds.q_true)
    lat_rad = np.deg2rad(ds.lat_deg)
    f_cor = 2.0 * OMEGA * np.sin(lat_rad)[:, None]

    du_dlnp = np.gradient(ds.u, np.log(ds.p_pa), axis=0, edge_order=2)
    rhs_tv = (R_D / f_cor[None, :, :]) * (np.gradient(tv, lat_rad, axis=1, edge_order=2) / R_EARTH)
    rhs_dry = (R_D / f_cor[None, :, :]) * (np.gradient(ds.temp, lat_rad, axis=1, edge_order=2) / R_EARTH)

    mid = (slice(3, -3), slice(6, -6), slice(4, -4))
    rel_err = float(np.linalg.norm(du_dlnp[mid] - rhs_tv[mid]) / np.linalg.norm(rhs_tv[mid]))
    assert rel_err < 0.01

    low = (slice(-5, -1), slice(6, -6), slice(4, -4))
    assert float(np.linalg.norm(du_dlnp[low] - rhs_dry[low])) > 3.0 * float(np.linalg.norm(du_dlnp[low] - rhs_tv[low]))


def test_pc05_column_mse_divergence_vs_independent_reference() -> None:
    """PC-05: PhysGate spherical column MSE flux divergence matches independent 1-hPa / 4th-order reference (<2.5% vs >25% naive)."""
    ds = build_ar_benchmark_dataset()
    gated = run_physgate_diagnostics(ds)
    naive = run_unconstrained_ai_diagnostics(ds)

    assert 0.0 < gated["div_mse_err_pct"] < 2.5
    assert naive["div_mse_err_pct"] > 25.0
