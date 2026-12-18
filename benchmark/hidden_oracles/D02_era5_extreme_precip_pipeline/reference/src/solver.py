"""Monthly extreme precipitation summary pipeline."""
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
    """Compute monthly precipitation summary metrics across calendar and spatial modules."""
    sel_dates, sel_precip = select_month_records(dates, precip, month=month, fill_value=fill_value)
    daily_mean = np.asarray(area_weighted_spatial_mean(sel_precip, lat_deg), dtype=np.float64)
    valid_days = daily_mean[~np.isnan(daily_mean)]
    if valid_days.size == 0:
        raise ValueError("All selected days have NaN spatial mean")
    valid_fraction = float(np.mean(~np.isnan(sel_precip)))
    return {
        "n_days": len(sel_dates),
        "daily_area_mean": daily_mean,
        "monthly_mean": float(np.mean(valid_days)),
        "rx1day": float(np.max(valid_days)),
        "valid_fraction": valid_fraction,
    }
