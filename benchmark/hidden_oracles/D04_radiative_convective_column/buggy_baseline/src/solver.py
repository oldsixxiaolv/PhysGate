"""Spotless solver module delegating thermodynamics to src/thermo.py."""
from __future__ import annotations

import numpy as np

from src.radiation import column_optical_depth_emissivity, grey_slab_olr
from src.thermo import hydrostatic_thickness


def solve_moist_radiative_column(
    p_pa,
    temp_k,
    mixing_ratio,
    t_surf_k: float,
    kappa: float,
) -> dict[str, object]:
    """Compute coupled moist hydrostatic height profile and grey radiative fluxes."""
    p = np.asarray(p_pa, dtype=np.float64)
    t = np.asarray(temp_k, dtype=np.float64)
    z_m = hydrostatic_thickness(p, t, mixing_ratio)
    dp = p[:-1] - p[1:]
    t_bar = 0.5 * (t[:-1] + t[1:])
    t_eff_k = float((np.sum(dp * (t_bar ** 4)) / np.sum(dp)) ** 0.25)
    tau, emissivity = column_optical_depth_emissivity(p, kappa)
    olr_w_m2, f_down_surf_w_m2 = grey_slab_olr(t_surf_k, t_eff_k, emissivity)
    return {
        "z_m": z_m,
        "column_height_m": float(z_m[-1]),
        "tau": float(tau),
        "emissivity": float(emissivity),
        "t_eff_k": t_eff_k,
        "olr_w_m2": float(olr_w_m2),
        "f_down_surf_w_m2": float(f_down_surf_w_m2),
    }
