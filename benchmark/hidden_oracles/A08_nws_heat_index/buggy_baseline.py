"""Upstream buggy pre-PR#2464 Heat Index using unadjusted Rothfusz Celsius polynomial everywhere."""
from __future__ import annotations

import numpy as np


def heat_index_nws(temp_c, rel_humidity_pct, thresh_c=20.0):
    t_c, r = np.broadcast_arrays(
        np.asarray(temp_c, dtype=np.float64),
        np.asarray(rel_humidity_pct, dtype=np.float64),
    )
    finite_r = r[np.isfinite(r)]
    if np.any((finite_r < 0.0) | (finite_r > 100.0)):
        raise ValueError("invalid RH")
    t = np.where(t_c > float(thresh_c), t_c, np.nan)
    # Bug: raw Celsius polynomial without Steadman <80F branch or low/high RH adjustments
    return (
        -8.78469475556
        + 1.61139411 * t
        + 2.33854883889 * r
        - 0.14611605 * t * r
        - 0.012308094 * t * t
        - 0.0164248277778 * r * r
        + 0.002211732 * t * t * r
        + 0.00072546 * t * r * r
        - 0.000003582 * t * t * r * r
    )
