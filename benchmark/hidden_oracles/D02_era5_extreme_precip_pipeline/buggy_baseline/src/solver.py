"""Solver wiring buggy calendar_io and spatial_weights modules cleanly."""
from __future__ import annotations

import numpy as np

from src.calendar_io import select_month_records
from src.spatial_weights import area_weighted_spatial_mean


def summarize_monthly_precip_extremes(
    dates,
    precip,
    lat_deg,
    month: int = 7,
    fill_value: float = -9999.0,
) -> dict[str, object]:
    """Compute monthly precipitation summary metrics."""
    sel_dates, sel_precip = select_month_records(dates, precip, month=month, fill_value=fill_value)
    daily_mean = np.asarray(area_weighted_spatial_mean(sel_precip, lat_deg), dtype=np.float64)
    return {
        "n_days": len(sel_dates),
        "daily_area_mean": daily_mean,
        "monthly_mean": float(np.mean(daily_mean)),
        "rx1day": float(np.max(daily_mean)),
        "valid_fraction": float(np.mean(~np.isnan(sel_precip))),
    }
