"""Buggy Cartesian-approximation vorticity missing spherical curvature term +u*tan(phi)/RE."""
from __future__ import annotations

import numpy as np

RE = 6371008.7714


def spherical_relative_vorticity(lat_deg, lon_deg, u, v):
    lat = np.asarray(lat_deg, dtype=np.float64)
    lon = np.asarray(lon_deg, dtype=np.float64)
    u_arr = np.asarray(u, dtype=np.float64)
    v_arr = np.asarray(v, dtype=np.float64)
    if np.any(np.abs(lat) >= 90.0) or u_arr.shape != (lat.size, lon.size):
        raise ValueError("invalid grid")
    phi = np.deg2rad(lat)
    lam = np.deg2rad(lon)
    cos_phi = np.cos(phi)[:, None]
    # Bug: omits spherical curvature term +u*tan(phi)/RE!
    dv_dx = np.gradient(v_arr, lam, axis=1) / (RE * cos_phi)
    du_dy = np.gradient(u_arr, phi, axis=0) / RE
    return dv_dx - du_dy
