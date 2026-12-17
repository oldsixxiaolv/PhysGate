"""Upstream buggy pre-PR#1082 formula suffering float32 catastrophic cancellation."""
from __future__ import annotations

import numpy as np

G0 = 9.80665
RE = 6371008.7714


def height_to_geopotential(height_m):
    arr = np.asarray(height_m)
    out_dtype = np.float32 if arr.dtype == np.float32 else np.float64
    arr = arr.astype(out_dtype)
    if not np.all(np.isfinite(arr)) or np.any(arr <= -RE):
        raise ValueError("invalid height")
    re = np.asarray(RE, dtype=out_dtype)
    gm = np.asarray(G0 * RE * RE, dtype=out_dtype)
    # Naive textbook formula: catastrophic cancellation in float32!
    res = gm * ((np.asarray(1.0, dtype=out_dtype) / re) - (np.asarray(1.0, dtype=out_dtype) / (re + arr)))
    return res.astype(out_dtype)


def geopotential_to_height(geopot_j_per_kg):
    arr = np.asarray(geopot_j_per_kg)
    out_dtype = np.float32 if arr.dtype == np.float32 else np.float64
    arr = arr.astype(out_dtype)
    if not np.all(np.isfinite(arr)) or np.any(arr >= G0 * RE):
        raise ValueError("invalid geopotential")
    re = np.asarray(RE, dtype=out_dtype)
    gm = np.asarray(G0 * RE * RE, dtype=out_dtype)
    # Naive textbook inverse: catastrophic cancellation in float32!
    res = (((np.asarray(1.0, dtype=out_dtype) / re) - (arr / gm)) ** -1) - re
    return res.astype(out_dtype)
