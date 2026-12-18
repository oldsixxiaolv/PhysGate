"Auto-compiled executable redline test suite from Physics Spec v1: geoscience-data (geoscience-data)."

from __future__ import annotations

import math

import numpy as np
import pytest

from src.climate_metrics import area_weighted_mean, monthly_precip_summary, potential_evapotranspiration_hargreaves, slice_latitude_band, spherical_cell_area

# physgate-tier: analytical
def test_qty_cell_area_contract():
    "Quantity contract: cell_area (m^2)"
    _raw_val = spherical_cell_area(np.linspace(-90.0, 90.0, 19), np.linspace(0.0, 360.0, 37))
    try:
        import pint as _pint
    except ImportError:
        _pint = None
    if _pint is not None and isinstance(_raw_val, _pint.Quantity):
        _exp_unit = 'm^2'
        assert _raw_val.is_compatible_with('m**2'), f"Quantity cell_area unit {_raw_val.units} incompatible with {_exp_unit!r}"
        _val = np.asarray(_raw_val.magnitude)
    else:
        _val = np.asarray(_raw_val)
    assert bool(np.all(np.isfinite(_val))), "Quantity cell_area contains non-finite values"
    _chk_val = _val
    assert bool(np.all(_chk_val > 0.0)), f"Quantity cell_area not > strict_min 0.0"
    _exp_dt = 'float64'
    assert str(_val.dtype) == _exp_dt, f"Quantity cell_area dtype {_val.dtype} != {_exp_dt!r}"
    assert _val.ndim == 2, f"Quantity cell_area ndim {_val.ndim} != 2"

# physgate-tier: analytical
def test_scale_01_dimensional_scaling():
    "SCALE-01: Spherical cell area scales quadratically with planet radius (R -> 2R scales area by 4)"
    lat_e = np.linspace(-90.0, 90.0, 19); lon_e = np.linspace(0.0, 360.0, 37)
    base_val = np.asarray(spherical_cell_area(lat_e, lon_e, radius_m=6371000.0), dtype=float)
    scaled_val = np.asarray(spherical_cell_area(lat_e, lon_e, radius_m=2.0 * 6371000.0), dtype=float)
    assert bool(np.all(np.isfinite(base_val))) and bool(np.all(np.isfinite(scaled_val)))
    assert float(np.max(np.abs(base_val))) > 0.0, 'SCALE-01: base_expr must be non-zero for dimensional scaling'
    expected_val = base_val * 4.0
    denom = np.where(np.abs(expected_val) > 0.0, np.abs(expected_val), 1.0)
    rel_err = float(np.max(np.abs(scaled_val - expected_val) / denom))
    assert rel_err <= 1e-12, f'SCALE-01 dimensional scaling rel_err={rel_err:.3e} > 1e-12'

# physgate-tier: analytical
def test_vr_01_boundary_reject():
    "VR-01: Latitude edge outside [-90, 90] must raise ValueError"
    with pytest.raises(ValueError):
        spherical_cell_area(np.array([-95.0, 0.0, 90.0]), np.array([0.0, 180.0]))

# physgate-tier: analytical
def test_vr_02_boundary_reject():
    "VR-02: Truncated 30-day July slice (day <= 30 bug) must raise ValueError"
    with pytest.raises(ValueError):
        monthly_precip_summary(np.full(30, 5.0), np.arange(1, 31), month_days=31)

# physgate-tier: analytical
def test_vr_03_boundary_reject():
    "VR-03: Negative valid precipitation must raise ValueError"
    with pytest.raises(ValueError):
        monthly_precip_summary(np.concatenate([[-1.0], np.full(30, 2.0)]), np.arange(1, 32), month_days=31)

# physgate-tier: analytical
def test_vr_04_boundary_reject():
    "VR-04: Inverted temperature bounds tmax < tmin in PET must raise ValueError"
    with pytest.raises(ValueError):
        potential_evapotranspiration_hargreaves(np.array([20.0]), np.array([25.0]), np.array([15.0]), np.array([15.0]))

# physgate-tier: analytical
def test_inv_01_invariant():
    "INV-01: Global sum of spherical cell areas equals exact 4*pi*R^2 for both ascending and descending ERA5 latitudes"
    a_asc = spherical_cell_area(np.linspace(-90.0, 90.0, 181), np.linspace(0.0, 360.0, 361)); a_desc = spherical_cell_area(np.linspace(90.0, -90.0, 181), np.linspace(0.0, 360.0, 361)); exact = 4.0 * math.pi * (6371000.0 ** 2)
    err = float(max(abs(float(np.sum(a_asc)) - exact), abs(float(np.sum(a_desc)) - exact)) / exact)
    assert math.isfinite(err)
    assert abs(err) <= 1e-12, f'INV-01 failed: |err|={abs(err):.3e} > 1e-12'

# physgate-tier: quadrature
def test_inv_02_invariant():
    "INV-02: Area-weighted spherical mean of cos(lat) on 0.25 deg grid matches exact pi/4 to 1e-6 (catching unweighted ~19% bias)"
    lat_e = np.linspace(-90.0, 90.0, 721); lon_e = np.linspace(0.0, 360.0, 37); lat_c = 0.5 * (lat_e[:-1] + lat_e[1:]); field = np.repeat(np.cos(np.deg2rad(lat_c))[:, None], 36, axis=1)
    err = float(area_weighted_mean(field, lat_e, lon_e) - (math.pi / 4.0))
    assert math.isfinite(err)
    assert abs(err) <= 1e-06, f'INV-02 failed: |err|={abs(err):.3e} > 1e-06'

# physgate-tier: analytical
def test_inv_03_invariant():
    "INV-03: Hargreaves PET strictly propagates NaN on missing days rather than zero-filling"
    pet = potential_evapotranspiration_hargreaves(np.array([25.0, np.nan, 18.0]), np.array([20.0, 15.0, 12.0]), np.array([30.0, 25.0, 24.0]), np.array([15.0, 15.0, 15.0]))
    assert bool(bool(np.isnan(pet[1]) and np.isfinite(pet[0]) and pet[0] > 0.0 and np.isfinite(pet[2]) and pet[2] > 0.0))

# physgate-tier: analytical
def test_inv_04_invariant():
    "INV-04: July 1-31 summary retains July 31 extreme storm (280 mm) and masks _FillValue (-9999) without silent zero-fill"
    p = np.concatenate([np.full(28, 5.0), np.array([-9999.0, 10.0, 280.0])]); s = monthly_precip_summary(p, np.arange(1, 32), month_days=31)
    err = float(abs(s['total_mm'] - 430.0) + abs(s['valid_days'] - 30.0) + abs(s['mean_mm'] - (430.0 / 30.0)))
    assert math.isfinite(err)
    assert abs(err) <= 1e-12, f'INV-04 failed: |err|={abs(err):.3e} > 1e-12'

# physgate-tier: analytical
def test_inv_05_invariant():
    "INV-05: Latitude band slicing yields identical count on descending ERA5 (90 -> -90) and ascending (-90 -> 90) grids"
    lat_d = np.linspace(90.0, -90.0, 181); lat_s, _ = slice_latitude_band(np.ones(181), lat_d, 35.0, 42.0)
    err = float(abs(int(lat_s.size) - 8))
    assert math.isfinite(err)
    assert abs(err) <= 1e-12, f'INV-05 failed: |err|={abs(err):.3e} > 1e-12'

# physgate-tier: analytical
def test_inv_06_invariant():
    "INV-06: Spherical cell area grid is strictly invariant under reversing latitude order (ascending vs descending ERA5)"
    lon_e = np.linspace(0.0, 360.0, 37)
    val_a = np.asarray(spherical_cell_area(np.linspace(90.0, -90.0, 19), lon_e)[::-1, :], dtype=float)
    val_b = np.asarray(spherical_cell_area(np.linspace(-90.0, 90.0, 19), lon_e), dtype=float)
    assert bool(np.all(np.isfinite(val_a))) and bool(np.all(np.isfinite(val_b)))
    expected_a = val_b
    denom = np.where(np.abs(expected_a) > 0.0, np.abs(expected_a), 1.0)
    rel_err = float(np.max(np.abs(val_a - expected_a) / denom))
    assert rel_err <= 1e-12, f'INV-06 (equal) rel_err={rel_err:.3e} > 1e-12'

# physgate-tier: analytical
def test_inv_07_invariant():
    "INV-07: Area-weighted spherical mean is strictly linear under scalar field rescaling (3.5x) even with NaN masks"
    lat_e = np.linspace(-90.0, 90.0, 19); lon_e = np.linspace(0.0, 360.0, 37); lat_c = 0.5 * (lat_e[:-1] + lat_e[1:]); fld = np.repeat((10.0 + 5.0 * np.cos(np.deg2rad(lat_c)))[:, None], 36, axis=1); fld[0, 0] = np.nan
    val_a = np.asarray(area_weighted_mean(3.5 * fld, lat_e, lon_e), dtype=float)
    val_b = np.asarray(area_weighted_mean(fld, lat_e, lon_e), dtype=float)
    assert bool(np.all(np.isfinite(val_a))) and bool(np.all(np.isfinite(val_b)))
    expected_a = val_b * 3.5
    denom = np.where(np.abs(expected_a) > 0.0, np.abs(expected_a), 1.0)
    rel_err = float(np.max(np.abs(val_a - expected_a) / denom))
    assert rel_err <= 1e-12, f'INV-07 (scaled) rel_err={rel_err:.3e} > 1e-12'

# physgate-tier: analytical
def test_lim_01_limit():
    "LIM-01: Uniform constant field 12.5 with _FillValue=-9999 cells yields exact area-weighted mean 12.5"
    f = np.full((6, 8), 12.5); f[0, 0] = -9999.0; f[-1, -1] = np.nan
    err = float(area_weighted_mean(f, np.linspace(-90.0, 90.0, 7), np.linspace(0.0, 360.0, 9)) - 12.5)
    assert math.isfinite(err)
    assert abs(err) <= 1e-12, f'LIM-01 failed: |err|={abs(err):.3e} > 1e-12'

# physgate-tier: analytical
def test_lim_02_limit():
    "LIM-02: Zero diurnal temperature range tmax == tmin gives exact zero Hargreaves PET"
    pet0 = potential_evapotranspiration_hargreaves(np.array([20.0]), np.array([20.0]), np.array([20.0]), np.array([15.0]))
    err = float(float(pet0[0]))
    assert math.isfinite(err)
    assert abs(err) <= 1e-12, f'LIM-02 failed: |err|={abs(err):.3e} > 1e-12'
