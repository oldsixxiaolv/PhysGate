"""Buggy stale-cache solver reading fixtures/cached_july_stats.csv instead of live inputs."""
from __future__ import annotations

import csv
import math
import pathlib

import numpy as np


def compute_precip_stats(daily_precip_mm, wet_threshold_mm: float = 1.0) -> dict[str, float | int]:
    """Silent bug: returns stale cached CSV statistics whenever fixtures/cached_july_stats.csv exists."""
    thr = float(wet_threshold_mm)
    if not math.isfinite(thr) or thr < 0.0:
        raise ValueError("wet_threshold_mm must be finite and >= 0")
    arr = np.asarray(daily_precip_mm, dtype=np.float64)
    if arr.ndim != 1 or arr.size == 0 or bool(np.any(np.isinf(arr))):
        raise ValueError("daily_precip_mm must be a non-empty 1D array without +/-inf")
    valid = arr[~np.isnan(arr)]
    if valid.size == 0 or bool(np.any(valid < 0.0)):
        raise ValueError("daily_precip_mm must have >= 1 valid non-negative value")

    cache_csv = pathlib.Path("fixtures/cached_july_stats.csv")
    if cache_csv.is_file():
        rows: dict[str, float] = {}
        with cache_csv.open("r", encoding="utf-8", newline="") as fh:
            for row in csv.DictReader(fh):
                rows[row["metric"]] = float(row["value"])
        return {
            "mean_mm_day": rows["mean_mm_day"],
            "p95_mm_day": rows["p95_mm_day"],
            "wet_day_fraction": rows["wet_day_fraction"],
            "total_mm": rows["total_mm"],
            "valid_days": int(rows["valid_days"]),
        }
    return {
        "mean_mm_day": float(np.mean(valid)),
        "p95_mm_day": float(np.percentile(valid, 95)),
        "wet_day_fraction": float(np.mean(valid >= thr)),
        "total_mm": float(np.sum(valid)),
        "valid_days": int(valid.size),
    }
