"""Upstream-style buggy periodic integration assuming positive period = bp[-1] - bp[0]."""
from __future__ import annotations

import math
import numpy as np


def integrate_periodic_pw_linear(breakpoints, seg_values, a, b):
    bp = np.asarray(breakpoints, dtype=np.float64)
    vals = np.asarray(seg_values, dtype=np.float64)
    a_f, b_f = float(a), float(b)
    if bp.size < 2 or vals.size != bp.size - 1:
        raise ValueError("bad shape")
    diffs = np.diff(bp)
    if not (np.all(diffs > 0) or np.all(diffs < 0)):
        raise ValueError("non-monotonic")
    # Bug (scipy #26791): uses signed period = bp[-1] - bp[0] without normalizing xs < xe!
    xs, xe = float(bp[0]), float(bp[-1])
    period = xe - xs

    def anti_local(x_val: float) -> float:
        tot = 0.0
        for i in range(vals.size):
            x0, x1 = min(bp[i], bp[i + 1]), max(bp[i], bp[i + 1])
            if x_val > x0:
                tot += float(vals[i]) * (min(x_val, x1) - x0)
        return tot

    full = float(np.sum(vals * np.abs(diffs)))
    na = math.floor((a_f - xs) / period)
    nb = math.floor((b_f - xs) / period)
    ra = a_f - na * period
    rb = b_f - nb * period
    return float((nb - na) * full + anti_local(rb) - anti_local(ra))
