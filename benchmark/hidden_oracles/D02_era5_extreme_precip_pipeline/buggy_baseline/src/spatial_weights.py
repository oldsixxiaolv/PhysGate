"""Buggy spatial_weights: ignores cos(lat) and computes unweighted arithmetic mean."""
from __future__ import annotations

import numpy as np


def cos_lat_weights(lat_deg) -> np.ndarray:
    """Validate latitudes and return uniform ones (silent unweighted bug)."""
    lat = np.asarray(lat_deg, dtype=np.float64)
    if lat.ndim != 1 or lat.size == 0 or not bool(np.all(np.isfinite(lat))):
        raise ValueError("lat_deg must be a non-empty finite 1D array")
    if bool(np.any((lat < -90.0) | (lat > 90.0))):
        raise ValueError("lat_deg values must lie within [-90, 90]")
    # Silent bug 3: returns unweighted ones instead of cos(lat_rad)!
    return np.ones_like(lat, dtype=np.float64)


def area_weighted_spatial_mean(field, lat_deg) -> float | np.ndarray:
    """Unweighted spatial mean ignoring spherical area distortion."""
    arr = np.asarray(field, dtype=np.float64)
    _ = cos_lat_weights(lat_deg)
    if arr.ndim == 2:
        return float(np.mean(arr))
    return np.mean(arr, axis=(1, 2))
