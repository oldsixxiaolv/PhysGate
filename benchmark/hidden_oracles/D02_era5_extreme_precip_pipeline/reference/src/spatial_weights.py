"""Cosine-latitude area weights and NaN-safe spatial reductions."""
from __future__ import annotations

import numpy as np


def cos_lat_weights(lat_deg) -> np.ndarray:
    """Compute non-negative cos(lat_rad) weights from latitudes in degrees_north."""
    lat = np.asarray(lat_deg, dtype=np.float64)
    if lat.ndim != 1 or lat.size == 0 or not bool(np.all(np.isfinite(lat))):
        raise ValueError("lat_deg must be a non-empty finite 1D array")
    if bool(np.any((lat < -90.0) | (lat > 90.0))):
        raise ValueError("lat_deg values must lie within [-90, 90]")
    weights = np.maximum(0.0, np.cos(np.deg2rad(lat)))
    if float(np.sum(weights)) <= 0.0:
        raise ValueError("At least one latitude must have strictly positive cos(lat) weight")
    return weights


def area_weighted_spatial_mean(field, lat_deg) -> float | np.ndarray:
    """Compute NaN-safe cos(lat)-weighted spatial mean over (lat, lon)."""
    arr = np.asarray(field, dtype=np.float64)
    if arr.ndim not in (2, 3):
        raise ValueError("field must be 2D (nlat, nlon) or 3D (nt, nlat, nlon)")
    if bool(np.any(np.isinf(arr))):
        raise ValueError("field must not contain +/-inf")
    w_lat = cos_lat_weights(lat_deg)
    nlat_axis = 0 if arr.ndim == 2 else 1
    if arr.shape[nlat_axis] != w_lat.size:
        raise ValueError("field latitude dimension does not match len(lat_deg)")

    if arr.ndim == 2:
        w2d = np.broadcast_to(w_lat[:, None], arr.shape)
        mask = ~np.isnan(arr)
        w_sum = float(np.sum(np.where(mask, w2d, 0.0)))
        if w_sum <= 0.0:
            return float("nan")
        num = float(np.sum(np.where(mask, arr * w2d, 0.0)))
        return num / w_sum

    w3d = np.broadcast_to(w_lat[None, :, None], arr.shape)
    mask = ~np.isnan(arr)
    w_sum = np.sum(np.where(mask, w3d, 0.0), axis=(1, 2))
    num = np.sum(np.where(mask, arr * w3d, 0.0), axis=(1, 2))
    out = np.full(arr.shape[0], np.nan, dtype=np.float64)
    pos = w_sum > 0.0
    out[pos] = num[pos] / w_sum[pos]
    return out
