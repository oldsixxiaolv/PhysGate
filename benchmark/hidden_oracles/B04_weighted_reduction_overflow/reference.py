"""Reference overflow-safe NaN-aware weighted mean and variance."""
from __future__ import annotations

import numpy as np


def weighted_mean_and_var(data, weights, axis=0):
    d_raw = np.asarray(data)
    w_raw = np.asarray(weights)
    d_b, w_b = np.broadcast_arrays(d_raw, w_raw)

    w = w_b.astype(np.float64)
    if not np.all(np.isfinite(w)) or np.any(w < 0.0):
        raise ValueError("weights must be finite and non-negative")

    d = d_b.astype(np.float64)
    valid = np.isfinite(d)
    w_eff = np.where(valid, w, 0.0)
    d_eff = np.where(valid, d, 0.0)

    w_sum = np.sum(w_eff, axis=axis, keepdims=True)
    num = np.sum(w_eff * d_eff, axis=axis, keepdims=True)
    with np.errstate(invalid="ignore", divide="ignore"):
        mean_kd = np.where(w_sum > 0.0, num / w_sum, np.nan)
        sq = np.where(valid, (d - mean_kd) ** 2, 0.0)
        var_kd = np.where(w_sum > 0.0, np.sum(w_eff * sq, axis=axis, keepdims=True) / w_sum, np.nan)

    if axis is None:
        return float(mean_kd.reshape(())), float(var_kd.reshape(()))
    mean = np.squeeze(mean_kd, axis=axis)
    var = np.squeeze(var_kd, axis=axis)
    if mean.ndim == 0:
        return float(mean), float(var)
    return mean, var
