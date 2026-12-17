"""Spherical Earth geopotential <-> geometric height conversion."""
from __future__ import annotations

G0 = 9.80665
RE = 6371008.7714


def height_to_geopotential(height_m):
    """Convert geometric height (m) to geopotential (J/kg), preserving float32 dtype."""
    raise NotImplementedError


def geopotential_to_height(geopot_j_per_kg):
    """Convert geopotential (J/kg) to geometric height (m), preserving float32 dtype."""
    raise NotImplementedError
