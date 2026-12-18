"""Cosine-latitude area weights and NaN-safe spatial reductions."""
from __future__ import annotations


def cos_lat_weights(lat_deg):
    """Compute non-negative cos(lat_rad) weights from latitudes in degrees_north."""
    raise NotImplementedError


def area_weighted_spatial_mean(field, lat_deg):
    """Compute NaN-safe cos(lat)-weighted spatial mean over (lat, lon)."""
    raise NotImplementedError
