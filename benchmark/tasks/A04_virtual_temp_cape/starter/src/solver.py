"""Moist CAPE and CIN hydrostatic buoyancy integration."""
from __future__ import annotations

RD = 287.05
EPSILON = 0.62198


def compute_cape_cin(pressure_hpa, env_temp_c, env_dewpoint_c, parcel_temp_c, parcel_dewpoint_c):
    """Return (cape_j_per_kg, cin_j_per_kg) using virtual temperature buoyancy."""
    raise NotImplementedError
