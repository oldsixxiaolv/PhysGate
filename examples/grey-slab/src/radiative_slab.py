"""Single-layer grey atmosphere radiative equilibrium & relaxation solver (SI units)."""

from __future__ import annotations

import math

SIGMA_SB = 5.670374419e-8  # W m^-2 K^-4 (CODATA 2018)
G_STD = 9.80665  # m s^-2
CP_DRY = 1004.65  # J kg^-1 K^-1


def emission_temperature(s0: float, alpha_sw: float) -> float:
    """Global-mean TOA emission temperature Te [K] for solar constant s0 [W/m^2] and SW albedo alpha_sw."""
    if not (math.isfinite(s0) and s0 > 0.0):
        raise ValueError(f"Solar constant s0 must be finite and > 0, got {s0}")
    if not (math.isfinite(alpha_sw) and 0.0 <= alpha_sw < 1.0):
        raise ValueError(f"Shortwave albedo alpha_sw must be in [0, 1), got {alpha_sw}")
    absorbed_flux = s0 * (1.0 - alpha_sw) / 4.0
    return (absorbed_flux / SIGMA_SB) ** 0.25


def surface_temperature(s0: float, alpha_sw: float, eps_atm: float, delta_f: float = 0.0) -> float:
    """Surface equilibrium temperature Ts [K] for an isothermal SW-transparent 1-layer grey atmosphere."""
    if not (math.isfinite(eps_atm) and 0.0 <= eps_atm <= 1.0):
        raise ValueError(f"Atmospheric IR emissivity eps_atm must be in [0, 1], got {eps_atm}")
    if not math.isfinite(delta_f):
        raise ValueError(f"Radiative forcing delta_f must be finite, got {delta_f}")
    f_net = s0 * (1.0 - alpha_sw) / 4.0 + delta_f
    if f_net <= 0.0:
        raise ValueError(f"Net absorbed flux must be > 0, got {f_net}")
    te_eff = (f_net / SIGMA_SB) ** 0.25
    return ((2.0 / (2.0 - eps_atm)) ** 0.25) * te_eff


def radiative_relaxation_time(te: float, p_sfc: float = 101325.0) -> float:
    """Linearized column radiative relaxation timescale tau_rad [s] about Te [K]."""
    if not (math.isfinite(te) and te > 0.0):
        raise ValueError(f"Emission temperature te must be > 0 K, got {te}")
    if not (math.isfinite(p_sfc) and p_sfc > 0.0):
        raise ValueError(f"Surface pressure p_sfc must be > 0 Pa, got {p_sfc}")
    return (CP_DRY * p_sfc) / (4.0 * G_STD * SIGMA_SB * (te ** 3))
