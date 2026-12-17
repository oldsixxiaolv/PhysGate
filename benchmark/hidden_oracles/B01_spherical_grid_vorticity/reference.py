"""Reference spherical relative vorticity on regular lat-lon grids."""
from __future__ import annotations

import numpy as np

RE = 6371008.7714


def spherical_relative_vorticity(lat_deg, lon_deg, u, v):
    lat = np.asarray(lat_deg, dtype=np.float64)
    lon = np.asarray(lon_deg, dtype=np.float64)
    u_arr = np.asarray(u, dtype=np.float64)
    v_arr = np.asarray(v, dtype=np.float64)

    if lat.ndim != 1 or lon.ndim != 1 or lat.size < 3 or lon.size < 3:
        raise ValueError("lat_deg and lon_deg must be 1D arrays of length >= 3")
    if u_arr.shape != (lat.size, lon.size) or v_arr.shape != (lat.size, lon.size):
        raise ValueError("u and v must have shape (len(lat_deg), len(lon_deg))")
    if not all(np.all(np.isfinite(a)) for a in (lat, lon, u_arr, v_arr)):
        raise ValueError("All inputs must be finite")
    if np.any(np.abs(lat) >= 90.0):
        raise ValueError("lat_deg must be strictly inside (-90, 90)")

    dlat = np.diff(lat)
    dlon = np.diff(lon)
    if not (np.all(dlat > 0.0) or np.all(dlat < 0.0)):
        raise ValueError("lat_deg must be strictly monotonic")
    if not (np.all(dlon > 0.0) or np.all(dlon < 0.0)):
        raise ValueError("lon_deg must be strictly monotonic")

    phi = np.deg2rad(lat)
    lam = np.deg2rad(lon)
    cos_phi = np.cos(phi)[:, None]

    dv_dlam = np.gradient(v_arr, lam, axis=1, edge_order=2)
    d_ucos_dphi = np.gradient(u_arr * cos_phi, phi, axis=0, edge_order=2)
    return (dv_dlam - d_ucos_dphi) / (RE * cos_phi)
