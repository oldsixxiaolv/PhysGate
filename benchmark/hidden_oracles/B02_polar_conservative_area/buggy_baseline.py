"""Upstream buggy pre-PR#498 area inference without clipping polar latitude bounds to [-90, 90]."""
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
    if np.any(np.abs(lat) > 90.0) or r <= 0:
        raise ValueError("invalid grid")
    # Bug (xESMF #497/#498): inferred polar bounds extend past +/-90 deg -> sin(90+e)-sin(90-e) == 0!
    lat_b = _infer_bounds_1d(lat)
    lon_b = _infer_bounds_1d(lon)
    dsin = np.abs(np.diff(np.sin(np.deg2rad(lat_b))))
    dlon = np.abs(np.diff(np.deg2rad(lon_b)))
    return (r * r) * dsin[:, None] * dlon[None, :]


def global_area_mean(field, lat_deg, lon_deg):
    fld = np.asarray(field, dtype=np.float64)
    areas = spherical_cell_areas(lat_deg, lon_deg, radius_m=1.0)
    valid = np.isfinite(fld)
    w = float(np.sum(areas[valid]))
    return float("nan") if w == 0.0 else float(np.sum(fld[valid] * areas[valid]) / w)
