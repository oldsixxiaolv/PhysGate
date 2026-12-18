"""Periodic 1D grid and conservative flux divergence helpers."""
from __future__ import annotations


def make_periodic_grid(nx: int, length: float):
    """Return periodic cell centers x in [0, length) and uniform spacing dx."""
    raise NotImplementedError


def periodic_flux_divergence(face_flux, dx: float):
    """Compute conservative periodic flux divergence (F_{i+1/2} - F_{i-1/2}) / dx."""
    raise NotImplementedError
