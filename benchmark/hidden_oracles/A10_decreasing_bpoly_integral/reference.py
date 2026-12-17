"""Reference periodic piecewise integration supporting increasing and decreasing breakpoints."""
from __future__ import annotations

import math
import numpy as np


def integrate_periodic_pw_linear(breakpoints, seg_values, a, b):
    bp = np.asarray(breakpoints, dtype=np.float64)
    vals = np.asarray(seg_values, dtype=np.float64)
    a_f = float(a)
    b_f = float(b)

    if bp.ndim != 1 or vals.ndim != 1 or bp.size < 2 or vals.size != bp.size - 1:
        raise ValueError("Invalid breakpoints/seg_values dimensions")
    if not (np.all(np.isfinite(bp)) and np.all(np.isfinite(vals)) and math.isfinite(a_f) and math.isfinite(b_f)):
        raise ValueError("Inputs must be finite")

    diffs = np.diff(bp)
    if np.all(diffs < 0.0):
        # Canonicalize decreasing breakpoints + segment values to increasing order
        bp = bp[::-1]
        vals = vals[::-1]
    elif not np.all(diffs > 0.0):
        raise ValueError("breakpoints must be strictly monotonic")

    xs = float(bp[0])
    xe = float(bp[-1])
    period = xe - xs

    def antideriv_in_domain(x_val: float) -> float:
        total = 0.0
        for i in range(vals.size):
            x0, x1 = float(bp[i]), float(bp[i + 1])
            if x_val <= x0:
                break
            total += float(vals[i]) * (min(x_val, x1) - x0)
        return total

    full_period_int = antideriv_in_domain(xe)

    def antideriv(x_val: float) -> float:
        n_per = math.floor((x_val - xs) / period)
        rem = x_val - n_per * period
        return n_per * full_period_int + antideriv_in_domain(rem)

    return float(antideriv(b_f) - antideriv(a_f))
