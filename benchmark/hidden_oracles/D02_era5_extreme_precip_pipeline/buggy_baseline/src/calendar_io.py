"""Buggy calendar_io: silently drops day > 30 and zero-fills missing values."""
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
    """Buggy selector: day <= 30 drop + silent zero-fill of fill_value and NaN."""
    if isinstance(month, bool) or not isinstance(month, int) or not (1 <= month <= 12):
        raise ValueError("month must be an integer in 1..12")
    fill_f = float(fill_value)
    if not math.isfinite(fill_f):
        raise ValueError("fill_value must be finite")

    date_list = list(dates)
    arr = np.asarray(precip, dtype=np.float64).copy()
    if arr.ndim != 3 or arr.shape[0] != len(date_list):
        raise ValueError("precip shape mismatch")

    parsed_dates = [datetime.date.fromisoformat(raw) for raw in date_list]
    if bool(np.any(np.isinf(arr))):
        raise ValueError("precip must not contain +/-inf")

    # Silent bug 1: zero-fill missing sentinel and NaN instead of propagating NaN!
    arr[arr == fill_f] = 0.0
    arr = np.nan_to_num(arr, nan=0.0)
    if bool(np.any(arr < 0.0)):
        raise ValueError("precipitation values must be >= 0.0 mm/day")

    # Silent bug 2: 30-day calendar assumption silently drops July 31!
    idx = [i for i, d in enumerate(parsed_dates) if d.month == month and d.day <= 30]
    if not idx:
        raise ValueError(f"No records found for month={month}")
    return [date_list[i] for i in idx], arr[idx]
