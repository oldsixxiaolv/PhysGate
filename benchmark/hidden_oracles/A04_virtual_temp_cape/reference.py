"""Reference moist virtual-temperature CAPE/CIN integrator."""
from __future__ import annotations

import numpy as np

RD = 287.05
EPSILON = 0.62198


def _virtual_temp_k(p_hpa: np.ndarray, t_c: np.ndarray, td_c: np.ndarray) -> np.ndarray:
    e = 6.112 * np.exp(17.67 * td_c / (td_c + 243.5))
    if np.any(e >= p_hpa):
        raise ValueError("vapor pressure meets or exceeds total pressure")
    w = EPSILON * e / (p_hpa - e)
    t_k = t_c + 273.15
    return t_k * (w + EPSILON) / (EPSILON * (1.0 + w))


def compute_cape_cin(pressure_hpa, env_temp_c, env_dewpoint_c, parcel_temp_c, parcel_dewpoint_c):
    p = np.asarray(pressure_hpa, dtype=np.float64)
    te = np.asarray(env_temp_c, dtype=np.float64)
    tde = np.asarray(env_dewpoint_c, dtype=np.float64)
    tp = np.asarray(parcel_temp_c, dtype=np.float64)
    tdp = np.asarray(parcel_dewpoint_c, dtype=np.float64)

    if not (p.ndim == te.ndim == tde.ndim == tp.ndim == tdp.ndim == 1):
        raise ValueError("All inputs must be 1D arrays")
    n = p.size
    if n < 2 or not (te.size == tde.size == tp.size == tdp.size == n):
        raise ValueError("All inputs must share length >= 2")
    if not all(np.all(np.isfinite(a)) for a in (p, te, tde, tp, tdp)):
        raise ValueError("All inputs must be finite")
    if np.any(p <= 0.0):
        raise ValueError("Pressure must be strictly positive")
    if np.any(tde > te + 1e-6) or np.any(tdp > tp + 1e-6):
        raise ValueError("Dewpoint cannot exceed temperature")

    dp = np.diff(p)
    if np.all(dp > 0.0):
        # Reverse to surface (high p) -> top (low p)
        p, te, tde, tp, tdp = p[::-1], te[::-1], tde[::-1], tp[::-1], tdp[::-1]
    elif not np.all(dp < 0.0):
        raise ValueError("Pressure must be strictly monotonic")

    tv_env = _virtual_temp_k(p, te, tde)
    tv_par = _virtual_temp_k(p, tp, tdp)
    dtv = tv_par - tv_env
    x = -np.log(p)  # strictly increasing upward

    # Find highest point (in x) with positive buoyancy (Equilibrium Level)
    pos_segments: list[tuple[float, float, float, float]] = []
    neg_segments: list[tuple[float, float, float, float]] = []
    el_x = None

    for i in range(n - 1):
        x0, x1 = float(x[i]), float(x[i + 1])
        y0, y1 = float(dtv[i]), float(dtv[i + 1])
        if y0 >= 0.0 and y1 >= 0.0:
            if y0 > 0.0 or y1 > 0.0:
                pos_segments.append((x0, x1, y0, y1))
                el_x = x1
        elif y0 <= 0.0 and y1 <= 0.0:
            neg_segments.append((x0, x1, y0, y1))
        else:
            # Linear zero-crossing in x = -ln(p)
            frac = -y0 / (y1 - y0)
            xz = x0 + frac * (x1 - x0)
            if y0 > 0.0:
                pos_segments.append((x0, xz, y0, 0.0))
                neg_segments.append((xz, x1, 0.0, y1))
                el_x = xz
            else:
                neg_segments.append((x0, xz, y0, 0.0))
                pos_segments.append((xz, x1, 0.0, y1))
                el_x = x1

    if el_x is None:
        return 0.0, 0.0

    cape = RD * sum(0.5 * (y0 + y1) * (x1 - x0) for x0, x1, y0, y1 in pos_segments)
    cin = RD * sum(
        0.5 * (y0 + y1) * (x1 - x0)
        for x0, x1, y0, y1 in neg_segments
        if x1 <= el_x + 1e-12
    )
    return float(max(cape, 0.0)), float(min(cin, 0.0))
