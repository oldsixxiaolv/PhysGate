"""Reference US NWS Heat Index implementation (matching xclim PR#2464)."""
from __future__ import annotations

import numpy as np


def heat_index_nws(temp_c, rel_humidity_pct, thresh_c=20.0):
    t_c, r = np.broadcast_arrays(
        np.asarray(temp_c, dtype=np.float64),
        np.asarray(rel_humidity_pct, dtype=np.float64),
    )
    finite_r = r[np.isfinite(r)]
    if np.any((finite_r < 0.0) | (finite_r > 100.0)):
        raise ValueError("rel_humidity_pct must lie in [0, 100]")

    valid = np.isfinite(t_c) & np.isfinite(r) & (t_c > float(thresh_c))
    t = np.where(valid, t_c * 9.0 / 5.0 + 32.0, np.nan)
    rv = np.where(valid, r, np.nan)

    hi_simple = 0.5 * (t + 61.0 + (t - 68.0) * 1.2 + rv * 0.094)
    hi_roth = (
        -42.379
        + 2.04901523 * t
        + 10.14333127 * rv
        - 0.22475541 * t * rv
        - 0.00683783 * t * t
        - 0.05481717 * rv * rv
        + 0.00122874 * t * t * rv
        + 0.00085282 * t * rv * rv
        - 0.00000199 * t * t * rv * rv
    )

    low_rh = valid & (rv < 13.0) & (t >= 80.0) & (t <= 112.0)
    inner = np.clip(17.0 - np.abs(t - 95.0), 0.0, None)
    adj_low = ((13.0 - rv) / 4.0) * np.sqrt(inner / 17.0)
    hi_roth = np.where(low_rh, hi_roth - adj_low, hi_roth)

    high_rh = valid & (rv > 85.0) & (t >= 80.0) & (t <= 87.0)
    adj_high = ((rv - 85.0) / 10.0) * ((87.0 - t) / 5.0)
    hi_roth = np.where(high_rh, hi_roth + adj_high, hi_roth)

    hi_f = np.where((hi_simple + t) * 0.5 < 80.0, hi_simple, hi_roth)
    hi_c = np.where(valid, (hi_f - 32.0) * 5.0 / 9.0, np.nan)
    return hi_c
