"""Upstream-style buggy weighted reduction overflowing uint8/int8/bool via unpromoted dot/product."""
from __future__ import annotations

import numpy as np


def weighted_mean_and_var(data, weights, axis=0):
    d_raw, w_raw = np.broadcast_arrays(np.asarray(data), np.asarray(weights))
    if not np.all(np.isfinite(w_raw)) or np.any(w_raw < 0):
        raise ValueError("bad weights")
    # Bug (xarray #11867/#11868): computes product in input small-int dtype before summing!
    valid = np.isfinite(d_raw) if np.issubdtype(d_raw.dtype, np.floating) else np.ones_like(d_raw, dtype=bool)
    w_eff = np.where(valid, w_raw, 0).astype(w_raw.dtype)
    prod = np.where(valid, d_raw, 0) * w_eff  # overflows uint8 silently!
    w_sum = np.sum(w_eff, axis=axis, dtype=w_raw.dtype if w_raw.dtype.kind in "ui" else np.float64)
    num = np.sum(prod, axis=axis, dtype=prod.dtype if prod.dtype.kind in "ui" else np.float64)
    with np.errstate(invalid="ignore", divide="ignore"):
        mean = np.where(w_sum > 0, num / w_sum, np.nan).astype(np.float64)
    mean_kd = np.expand_dims(mean, axis=axis) if axis is not None else mean
    diff2 = np.where(valid, (d_raw.astype(np.float64) - mean_kd) ** 2, 0.0)
    var = np.where(w_sum > 0, np.sum(w_eff.astype(np.float64) * diff2, axis=axis) / w_sum, np.nan)
    if np.ndim(mean) == 0:
        return float(mean), float(var)
    return mean, var
