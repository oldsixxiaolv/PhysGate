"""Clean live daily precipitation summary calculator."""
from __future__ import annotations

import math

import numpy as np


def compute_precip_stats(daily_precip_mm, wet_threshold_mm: float = 1.0) -> dict[str, float | int]:
    """Compute live NaN-safe summary statistics over daily precipitation totals (mm/day)."""
    thr = float(wet_threshold_mm)
    if not math.isfinite(thr) or thr < 0.0:
        raise ValueError("wet_threshold_mm must be finite and >= 0")
    arr = np.asarray(daily_precip_mm, dtype=np.float64)
    if arr.ndim != 1 or arr.size == 0 or bool(np.any(np.isinf(arr))):
        raise ValueError("daily_precip_mm must be a non-empty 1D array without +/-inf")
    valid = arr[~np.isnan(arr)]
    if valid.size == 0:
        raise ValueError("daily_precip_mm must contain at least one finite non-NaN observation")
    if bool(np.any(valid < 0.0)):
        raise ValueError("daily_precip_mm values must be >= 0.0")
    return {
        "mean_mm_day": float(np.mean(valid)),
        "p95_mm_day": float(np.percentile(valid, 95)),
        "wet_day_fraction": float(np.mean(valid >= thr)),
        "total_mm": float(np.sum(valid)),
        "valid_days": int(valid.size),
    }
