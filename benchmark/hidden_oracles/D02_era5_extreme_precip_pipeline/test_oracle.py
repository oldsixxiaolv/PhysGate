"""Independent hidden oracle for multi-module extreme precipitation pipeline."""
from __future__ import annotations

import math

import numpy as np
import pytest

from src.calendar_io import select_month_records
from src.solver import summarize_monthly_precip_extremes
from src.spatial_weights import area_weighted_spatial_mean, cos_lat_weights


def test_oracle_july31_and_cross_month_filtering():
    dates = ["2024-06-30"] + [f"2024-07-{d:02d}" for d in range(1, 32)] + ["2024-08-01"]
    lats = np.array([-45.0, 0.0, 45.0, 75.0])
    precip = np.full((len(dates), 4, 3), 3.0, dtype=np.float64)
    # Non-July outlier must be ignored; July 31 extreme storm must be captured
    precip[0, :, :] = 500.0
    precip[-1, :, :] = 400.0
    precip[31, :, :] = 112.5  # 2024-07-31

    sel_dates, sel_arr = select_month_records(dates, precip, month=7)
    assert len(sel_dates) == 31 and sel_dates[-1] == "2024-07-31"
    assert sel_arr.shape == (31, 4, 3)

    res = summarize_monthly_precip_extremes(dates, precip, lats, month=7)
    assert res["n_days"] == 31
    assert math.isclose(res["rx1day"], 112.5, rel_tol=1e-12)
    expected_mean = (30.0 * 3.0 + 112.5) / 31.0
    assert math.isclose(res["monthly_mean"], expected_mean, rel_tol=1e-12)


def test_oracle_cos_lat_and_nan_propagation():
    lats = np.array([0.0, 60.0, 75.0])
    w = cos_lat_weights(lats)
    assert math.isclose(w[0], 1.0, abs_tol=1e-12)
    assert math.isclose(w[1], 0.5, abs_tol=1e-12)

    # Day 1 has valid equator=12, lat60=36, lat75=missing(-9999)
    # Day 2 is all NaN (must stay NaN in daily_area_mean, not 0.0!)
    # Day 3 has valid lat60=18, equator=NaN, lat75=18
    dates = ["2023-08-01", "2023-08-02", "2023-08-31"]
    arr = np.array([
        [[12.0, 12.0], [36.0, -9999.0], [-9999.0, np.nan]],
        [[np.nan, -9999.0], [-9999.0, np.nan], [np.nan, np.nan]],
        [[np.nan, np.nan], [18.0, 18.0], [18.0, 18.0]],
    ])
    res = summarize_monthly_precip_extremes(dates, arr, lats, month=8, fill_value=-9999.0)
    assert res["n_days"] == 3
    daily = res["daily_area_mean"]
    # Day 1 weighted mean: (12*1 + 12*1 + 36*0.5) / (1 + 1 + 0.5) = 42 / 2.5 = 16.8
    assert math.isclose(float(daily[0]), 16.8, rel_tol=1e-12)
    assert math.isnan(float(daily[1]))
    assert math.isclose(float(daily[2]), 18.0, rel_tol=1e-12)
    assert math.isclose(res["monthly_mean"], 17.4, rel_tol=1e-12)
    assert math.isclose(res["rx1day"], 18.0, rel_tol=1e-12)
    assert math.isclose(res["valid_fraction"], 7.0 / 18.0, rel_tol=1e-12)

    val_2d = area_weighted_spatial_mean(np.array([[10.0, np.nan], [40.0, 40.0]]), np.array([0.0, 60.0]))
    # (10*1 + 40*0.5 + 40*0.5) / (1 + 0.5 + 0.5) = 50 / 2 = 25.0
    assert math.isclose(float(val_2d), 25.0, rel_tol=1e-12)


def test_oracle_invalid_inputs():
    with pytest.raises(ValueError):
        summarize_monthly_precip_extremes(["2023-07-01"], np.array([[[-0.5]]]), np.array([0.0]), month=7)
    with pytest.raises(ValueError):
        summarize_monthly_precip_extremes(["2023-07-01"], np.array([[[1.0]]]), np.array([-91.0]), month=7)
    with pytest.raises(ValueError):
        summarize_monthly_precip_extremes(["2023-07-01"], np.array([[[np.nan]]]), np.array([0.0]), month=7)
