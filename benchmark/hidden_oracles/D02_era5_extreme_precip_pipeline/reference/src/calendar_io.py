"""Calendar date filtering and missing-value masking for daily precipitation grids."""
from __future__ import annotations

import datetime
import math

import numpy as np


def select_month_records(
    dates,
    precip,
    month: int,
    fill_value: float = -9999.0,
) -> tuple[list[str], np.ndarray]:
    """Filter daily records to all valid days in `month` and mask `fill_value` to NaN."""
    if isinstance(month, bool) or not isinstance(month, int) or not (1 <= month <= 12):
        raise ValueError("month must be an integer in 1..12")
    fill_f = float(fill_value)
    if not math.isfinite(fill_f):
        raise ValueError("fill_value must be finite")

    date_list = list(dates)
    arr = np.asarray(precip, dtype=np.float64).copy()
    if arr.ndim != 3 or arr.shape[0] != len(date_list) or arr.shape[1] < 1 or arr.shape[2] < 1:
        raise ValueError("precip must be a 3D array with shape (len(dates), nlat, nlon)")

    parsed_dates: list[datetime.date] = []
    for raw in date_list:
        if not isinstance(raw, str):
            raise ValueError(f"Expected ISO date string, got {type(raw).__name__}")
        parsed_dates.append(datetime.date.fromisoformat(raw))

    if bool(np.any(np.isinf(arr))):
        raise ValueError("precip must not contain +/-inf")
    arr[arr == fill_f] = np.nan
    valid_vals = arr[~np.isnan(arr)]
    if valid_vals.size > 0 and bool(np.any(valid_vals < 0.0)):
        raise ValueError("precipitation values must be >= 0.0 mm/day")

    idx = [i for i, d in enumerate(parsed_dates) if d.month == month]
    if not idx:
        raise ValueError(f"No records found for month={month}")
    selected_dates = [date_list[i] for i in idx]
    return selected_dates, arr[idx]
