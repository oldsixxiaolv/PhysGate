"""1D linearized periodic shallow-water RK4 solver."""
from __future__ import annotations


def solve_shallow_water_1d(nx: int, length: float, g: float, h_mean: float, dt: float, n_steps: int, eta0_fn, u0_fn):
    """Integrate 1D shallow-water equations and return (x, eta, u, mass_hist, energy_hist)."""
    raise NotImplementedError
