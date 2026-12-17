"""Conservative spherical cell areas and area-weighted global mean."""
from __future__ import annotations

RE = 6371008.7714


def spherical_cell_areas(lat_deg, lon_deg, radius_m=RE):
    """Return 2D array (nlat, nlon) of exact spherical cell areas in m^2."""
    raise NotImplementedError


def global_area_mean(field, lat_deg, lon_deg):
    """Return NaN-aware area-weighted mean of 2D field on a sphere."""
    raise NotImplementedError
