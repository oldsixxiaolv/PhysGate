"""Reference Droogers & Allen (2002) PET preserving NaN for missing inputs."""
from __future__ import annotations

import numpy as np


def potential_evapotranspiration_da02(tasmin_c, tasmax_c, pr_mm_day, ra_mj_m2_day):
    tn, tx, pr, ra = np.broadcast_arrays(
        np.asarray(tasmin_c, dtype=np.float64),
        np.asarray(tasmax_c, dtype=np.float64),
        np.asarray(pr_mm_day, dtype=np.float64),
        np.asarray(ra_mj_m2_day, dtype=np.float64),
    )
    if np.any(pr[np.isfinite(pr)] < 0.0):
        raise ValueError("pr_mm_day must be non-negative")
    if np.any(ra[np.isfinite(ra)] < 0.0):
        raise ValueError("ra_mj_m2_day must be non-negative")

    valid = np.isfinite(tn) & np.isfinite(tx) & np.isfinite(pr) & np.isfinite(ra)
    tmean = 0.5 * (tn + tx)
    tr = np.clip(tx - tn, 0.0, None)
    ab = tr - 0.0123 * pr
    ab_pos = np.where(valid & (ab > 0.0), ab, 0.0)
    t_term = np.where(valid & ((tmean + 17.0) > 0.0), tmean + 17.0, 0.0)
    pet = 0.0013 * 0.408 * ra * t_term * (ab_pos ** 0.76)
    return np.where(valid, pet, np.nan)
