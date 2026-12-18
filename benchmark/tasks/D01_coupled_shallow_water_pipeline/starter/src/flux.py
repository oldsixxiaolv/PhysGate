"""1D linearized shallow-water conservative fluxes and tendencies."""
from __future__ import annotations


def compute_sw_fluxes(eta, u, g: float, h_mean: float):
    """Compute face fluxes (f_eta, f_u) at faces i + 1/2."""
    raise NotImplementedError


def compute_sw_tendencies(eta, u, g: float, h_mean: float, dx: float):
    """Compute time derivatives (deta_dt, du_dt) from conservative flux divergence."""
    raise NotImplementedError
