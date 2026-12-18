"""Angular wavenumber helpers for 1D periodic Fourier grids."""
from __future__ import annotations


def angular_wavenumbers(nx: int, length: float):
    """Return 1D angular wavenumbers k = 2*pi*fftfreq(nx, d=length/nx) in rad/m."""
    raise NotImplementedError
