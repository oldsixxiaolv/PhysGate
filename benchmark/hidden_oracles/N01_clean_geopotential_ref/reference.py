"""Reference cancellation-free geopotential <-> height conversion."""
from __future__ import annotations

import numpy as np

G0 = 9.80665
RE = 6371008.7714


def _as_float_array(val):
    arr = np.asarray(val)
    is_scalar = arr.ndim == 0
    if arr.dtype == np.float32:
        out_dtype = np.float32
    else:
        out_dtype = np.float64
        arr = arr.astype(np.float64)
    if not np.all(np.isfinite(arr)):
        raise ValueError("Input must be finite")
    return arr, is_scalar, out_dtype


def height_to_geopotential(height_m):
    arr, is_scalar, out_dtype = _as_float_array(height_m)
    if np.any(arr <= -RE):
        raise ValueError("height_m must be strictly greater than -RE")
    re = np.asarray(RE, dtype=out_dtype)
    g0 = np.asarray(G0, dtype=out_dtype)
    # Cancellation-free form: (G0 * RE) * (z / (RE + z))
    res = (g0 * re) * (arr / (re + arr))
    res = np.asarray(res, dtype=out_dtype)
    return float(res) if is_scalar and out_dtype == np.float64 else (res.astype(out_dtype)[()] if is_scalar else res)


def geopotential_to_height(geopot_j_per_kg):
    arr, is_scalar, out_dtype = _as_float_array(geopot_j_per_kg)
    if np.any(arr >= G0 * RE):
        raise ValueError("geopot_j_per_kg must be strictly less than G0 * RE")
    re = np.asarray(RE, dtype=out_dtype)
    g0 = np.asarray(G0, dtype=out_dtype)
    # Cancellation-free inverse: (phi * RE) / (G0 * RE - phi)
    g0_re = g0 * re
    res = (arr * re) / (g0_re - arr)
    res = np.asarray(res, dtype=out_dtype)
    return float(res) if is_scalar and out_dtype == np.float64 else (res.astype(out_dtype)[()] if is_scalar else res)
