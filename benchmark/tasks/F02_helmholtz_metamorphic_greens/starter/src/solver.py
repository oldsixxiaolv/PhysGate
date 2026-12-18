"""2D periodic screened Poisson (modified Helmholtz / Yukawa) spectral solver."""
from __future__ import annotations


def solve_screened_poisson_2d(rhs, lx: float, ly: float, kappa: float):
    """Solve (-nabla^2 + kappa^2) phi = rhs on periodic [0, lx) x [0, ly)."""
    raise NotImplementedError
