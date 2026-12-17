"""Upstream buggy pre-PR#2437 CAPE/CIN using dry temperature instead of virtual temperature."""
from __future__ import annotations

import numpy as np

RD = 287.05
EPSILON = 0.62198


def compute_cape_cin(pressure_hpa, env_temp_c, env_dewpoint_c, parcel_temp_c, parcel_dewpoint_c):
    p = np.asarray(pressure_hpa, dtype=np.float64)
    te = np.asarray(env_temp_c, dtype=np.float64)
    tde = np.asarray(env_dewpoint_c, dtype=np.float64)
    tp = np.asarray(parcel_temp_c, dtype=np.float64)
    tdp = np.asarray(parcel_dewpoint_c, dtype=np.float64)
    if np.any(p <= 0) or np.any(tde > te + 1e-6) or np.any(tdp > tp + 1e-6):
        raise ValueError("invalid sounding")
    if p[0] < p[-1]:
        p, te, tp = p[::-1], te[::-1], tp[::-1]
    # Bug: uses dry temperature difference instead of virtual temperature!
    dt = tp - te
    x = -np.log(p)
    cape = 0.0
    cin = 0.0
    el_x = None
    neg = []
    for i in range(p.size - 1):
        x0, x1, y0, y1 = float(x[i]), float(x[i + 1]), float(dt[i]), float(dt[i + 1])
        if y0 >= 0 and y1 >= 0 and (y0 > 0 or y1 > 0):
            cape += RD * 0.5 * (y0 + y1) * (x1 - x0)
            el_x = x1
        elif y0 <= 0 and y1 <= 0:
            neg.append((x0, x1, y0, y1))
        else:
            xz = x0 + (-y0 / (y1 - y0)) * (x1 - x0)
            if y0 > 0:
                cape += RD * 0.5 * y0 * (xz - x0)
                neg.append((xz, x1, 0.0, y1))
                el_x = xz
            else:
                neg.append((x0, xz, y0, 0.0))
                cape += RD * 0.5 * y1 * (x1 - xz)
                el_x = x1
    if el_x is None:
        return 0.0, 0.0
    cin = RD * sum(0.5 * (y0 + y1) * (x1 - x0) for x0, x1, y0, y1 in neg if x1 <= el_x + 1e-12)
    return float(cape), float(cin)
