"""Upstream buggy pre-PR#2449 DA02 PET silently converting NaN inputs to 0.0."""
from __future__ import annotations

import numpy as np


def potential_evapotranspiration_da02(tasmin_c, tasmax_c, pr_mm_day, ra_mj_m2_day):
    tn, tx, pr, ra = np.broadcast_arrays(
        np.asarray(tasmin_c, dtype=np.float64),
        np.asarray(tasmax_c, dtype=np.float64),
        np.asarray(pr_mm_day, dtype=np.float64),
        np.asarray(ra_mj_m2_day, dtype=np.float64),
    )
    if np.any(pr[np.isfinite(pr)] < 0.0) or np.any(ra[np.isfinite(ra)] < 0.0):
        raise ValueError("negative input")
    tmean = 0.5 * (tn + tx)
    # Bug (xclim #2448/#2449): np.where(cond, val, 0.0) silently replaces NaNs with 0.0!
    tr = np.where(tx - tn > 0.0, tx - tn, 0.0)
    ab = tr - 0.0123 * pr
    with np.errstate(invalid="ignore"):
        ab_pow = ab ** 0.76
    pet = 0.0013 * 0.408 * ra * np.maximum(tmean + 17.0, 0.0) * ab_pow
    return np.where(np.isnan(ab_pow), 0.0, pet)
