"""Grey longwave radiative slab helpers."""
from __future__ import annotations


def column_optical_depth_emissivity(p_pa, kappa: float):
    """Compute column optical depth tau and Beer-Lambert grey emissivity."""
    raise NotImplementedError


def grey_slab_olr(t_surf_k: float, t_atm_k: float, emissivity: float):
    """Compute outgoing longwave radiation (OLR) and downward surface flux in W/m^2."""
    raise NotImplementedError
