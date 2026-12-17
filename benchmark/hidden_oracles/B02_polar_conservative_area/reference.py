"""Reference conservative spherical cell areas and global mean."""
from __future__ import annotations

import numpy as np

RE = 6371008.7714


def _infer_bounds_1d(coords: np.ndarray) -> np.ndarray:
    b = np.empty(coords.size + 1, dtype=np.float64)
    b[1:-1] = 0.5 * (coords[:-1] + coords[1:])
    b[0] = coords[0] - 0.5 * (coords[1] - coords[0])
    b[-1] = coords[-1] + 0.5 * (coords[-1] - coords[-2])
    return b


def spherical_cell_areas(lat_deg, lon_deg, radius_m=RE):
    lat = np.asarray(lat_deg, dtype=np.float64)
    lon = np.asarray(lon_deg, dtype=np.float64)
    r = float(radius_m)

    if lat.ndim != 1 or lon.ndim != 1 or lat.size < 2 or lon.size < 2:
        raise ValueError("lat_deg and lon_deg must be 1D arrays of length >= 2")
    if not (np.all(np.isfinite(lat)) and np.all(np.isfinite(lon)) and np.isfinite(r) and r > 0.0):
        raise ValueError("Inputs must be finite and radius_m > 0")
    if np.any(np.abs(lat) > 90.0):
        raise ValueError("lat_deg must lie within [-90, 90]")

    dlat = np.diff(lat)
    dlon = np.diff(lon)
    if not (np.all(dlat > 0.0) or np.all(dlat < 0.0)):
        raise ValueError("lat_deg must be strictly monotonic")
    if not (np.all(dlon > 0.0) or np.all(dlon < 0.0)):
        raise ValueError("lon_deg must be strictly monotonic")

    lat_b = np.clip(_infer_bounds_1d(lat), -90.0, 90.0)
    lon_b = _infer_bounds_1d(lon)

    dsin_lat = np.abs(np.diff(np.sin(np.deg2rad(lat_b))))
    dlon_rad = np.abs(np.diff(np.deg2rad(lon_b)))
    return (r * r) * dsin_lat[:, None] * dlon_rad[None, :]


def global_area_mean(field, lat_deg, lon_deg):
    fld = np.asarray(field, dtype=np.float64)
    areas = spherical_cell_areas(lat_deg, lon_deg, radius_m=1.0)
    if fld.shape != areas.shape:
        raise ValueError("field shape must match (len(lat_deg), len(lon_deg))")
    valid = np.isfinite(fld)
    w_sum = float(np.sum(areas[valid]))
    if w_sum == 0.0:
        return float("nan")
    return float(np.sum(fld[valid] * areas[valid]) / w_sum)
