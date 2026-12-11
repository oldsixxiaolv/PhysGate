"""Hydrostatic atmospheric column & psychrometric helpers for the atmospheric-physics domain pack."""

from __future__ import annotations

import math
import numpy as np

from src.radiative_slab import surface_temperature

RD_DRY = 287.05   # J / (kg * K), dry air specific gas constant
CV_DRY = 717.6    # J / (kg * K), dry air specific heat at constant volume
CP_DRY = RD_DRY + CV_DRY  # 1004.65 J / (kg * K)
G_STD = 9.80665   # m / s^2, standard gravity


def barometric_pressure_lapse(
    z: np.ndarray | float,
    p0: float = 101325.0,
    T0: float = 288.15,
    gamma: float = 0.0,
) -> np.ndarray:
    """Cancellation-safe hydrostatic pressure p(z) [Pa] for constant lapse rate gamma = -dT/dz [K/m]."""
    z_arr = np.asarray(z, dtype=np.float64)
    if p0 <= 0.0 or T0 <= 0.0 or not (math.isfinite(p0) and math.isfinite(T0) and math.isfinite(gamma)):
        raise ValueError("p0 and T0 must be finite and strictly positive; gamma must be finite")
    if np.any(z_arr < 0.0) or not np.all(np.isfinite(z_arr)):
        raise ValueError("altitude z must be finite and >= 0 m")
    if gamma == 0.0:
        return p0 * np.exp(-G_STD * z_arr / (RD_DRY * T0))
    frac = -gamma * z_arr / T0
    if np.any(frac <= -1.0):
        raise ValueError("lapse-rate domain violated: requires gamma * z < T0")
    # Cancellation-safe for arbitrarily small |gamma| (e.g., 1e-13 K/m).
    return p0 * np.exp((G_STD / (RD_DRY * gamma)) * np.log1p(frac))


def barometric_pressure_geopotential(
    z: np.ndarray | float,
    p0: float = 101325.0,
    T0: float = 288.15,
    gamma: float = 0.0065,
    r_earth: float = 6356766.0,
    rd: float = 287.05287,
) -> np.ndarray:
    """US Standard Atmosphere 1976 tropospheric pressure p(z) [Pa] using geopotential height H(z) = R_E*z/(R_E+z)."""
    z_arr = np.asarray(z, dtype=np.float64)
    if p0 <= 0.0 or T0 <= 0.0 or r_earth <= 0.0 or rd <= 0.0 or not all(math.isfinite(v) for v in (p0, T0, gamma, r_earth, rd)):
        raise ValueError("p0, T0, r_earth, rd must be finite > 0 and gamma finite")
    if np.any(z_arr < 0.0) or not np.all(np.isfinite(z_arr)):
        raise ValueError("altitude z must be finite and >= 0 m")
    h_geopot = (r_earth * z_arr) / (r_earth + z_arr)
    if gamma == 0.0:
        return p0 * np.exp(-G_STD * h_geopot / (rd * T0))
    frac = -gamma * h_geopot / T0
    if np.any(frac <= -1.0):
        raise ValueError("lapse-rate domain violated: requires gamma * H(z) < T0")
    return p0 * np.exp((G_STD / (rd * gamma)) * np.log1p(frac))


def hydrostatic_column_energies(
    z: np.ndarray,
    p0: float = 101325.0,
    T0: float = 280.0,
) -> tuple[float, float]:
    """Return isothermal hydrostatic column gravitational PE and internal energy IE [J/m^2]."""
    z_arr = np.asarray(z, dtype=np.float64)
    if z_arr.ndim != 1 or z_arr.size < 2 or np.any(np.diff(z_arr) <= 0.0):
        raise ValueError("z must be a strictly increasing 1D array [m]")
    p = barometric_pressure_lapse(z_arr, p0=p0, T0=T0, gamma=0.0)
    rho = p / (RD_DRY * T0)
    trapz = getattr(np, "trapezoid", None) or getattr(np, "trapz")
    pe_col = float(trapz(rho * G_STD * z_arr, z_arr))
    ie_col = float(trapz(rho * CV_DRY * T0, z_arr))
    return pe_col, ie_col


def mixing_ratio_to_specific_humidity(rv: np.ndarray | float) -> np.ndarray:
    """Exact conversion q = rv / (1 + rv) [kg/kg] from water-vapor mixing ratio rv >= 0."""
    rv_arr = np.asarray(rv, dtype=np.float64)
    if np.any(rv_arr < 0.0) or not np.all(np.isfinite(rv_arr)):
        raise ValueError("mixing ratio rv must be finite and >= 0")
    return rv_arr / (1.0 + rv_arr)


def grey_slab_surface_temp(
    S0: float,
    alpha_sw: float,
    eps_atm: float,
    delta_f: float = 0.0,
) -> float:
    """Wrapper invoking the verified 1-layer grey radiative slab solver."""
    return surface_temperature(s0=S0, alpha_sw=alpha_sw, eps_atm=eps_atm, delta_f=delta_f)


def coriolis_step_cn(u: float, v: float, f: float, dt: float) -> tuple[float, float]:
    """Energy-conserving Crank-Nicolson horizontal Coriolis rotation du/dt = +f*v, dv/dt = -f*u."""
    if not all(math.isfinite(val) for val in (u, v, f, dt)):
        raise ValueError("Coriolis inputs must be finite")
    a = 0.5 * f * dt
    denom = 1.0 + a * a
    u_new = ((1.0 - a * a) * u + 2.0 * a * v) / denom
    v_new = (-2.0 * a * u + (1.0 - a * a) * v) / denom
    return float(u_new), float(v_new)


def coriolis_step_euler(u: float, v: float, f: float, dt: float) -> tuple[float, float]:
    """Explicit Forward Euler Coriolis step (amplifies |u|^2 by 1 + (f*dt)^2 per step)."""
    if not all(math.isfinite(val) for val in (u, v, f, dt)):
        raise ValueError("Coriolis inputs must be finite")
    return float(u + dt * f * v), float(v - dt * f * u)


def coriolis_step_rk4(u: float, v: float, f: float, dt: float) -> tuple[float, float]:
    """Classical RK4 Coriolis step (damps for |f*dt| < 2.828 and blows up beyond ~2.828)."""
    if not all(math.isfinite(val) for val in (u, v, f, dt)):
        raise ValueError("Coriolis inputs must be finite")
    k1u, k1v = f * v, -f * u
    k2u, k2v = f * (v + 0.5 * dt * k1v), -f * (u + 0.5 * dt * k1u)
    k3u, k3v = f * (v + 0.5 * dt * k2v), -f * (u + 0.5 * dt * k2u)
    k4u, k4v = f * (v + dt * k3v), -f * (u + dt * k3u)
    return float(u + (dt / 6.0) * (k1u + 2.0 * k2u + 2.0 * k3u + k4u)), float(v + (dt / 6.0) * (k1v + 2.0 * k2v + 2.0 * k3v + k4v))


def neutral_log_wind(
    z: np.ndarray | float,
    u_star: float,
    z0: float,
    d: float = 0.0,
    kappa: float = 0.4,
) -> np.ndarray:
    """Neutral surface-layer logarithmic wind profile u(z) = (u_star/kappa) * ln((z - d)/z0) for z > d + z0."""
    z_arr = np.asarray(z, dtype=np.float64)
    if u_star < 0.0 or z0 <= 0.0 or kappa <= 0.0 or not all(math.isfinite(v) for v in (u_star, z0, d, kappa)):
        raise ValueError("u_star >= 0, z0 > 0, kappa > 0, and finite d required")
    if not np.all(np.isfinite(z_arr)) or np.any(z_arr < d + z0):
        raise ValueError("Neutral log-wind domain violated: requires z >= d + z0 to avoid negative speeds or NaN")
    return (u_star / kappa) * np.log((z_arr - d) / z0)


def virtual_temperature(T: float, rv: float, eps_ratio: float = 0.62198) -> float:
    """Exact moist-air virtual temperature T_v = T * (1 + rv/eps) / (1 + rv) [K] for T > 0, rv >= 0."""
    if not (math.isfinite(T) and math.isfinite(rv) and T > 0.0 and rv >= 0.0):
        raise ValueError("T must be finite > 0 K and rv finite >= 0 kg/kg")
    return float(T * (1.0 + rv / eps_ratio) / (1.0 + rv))


def hydrostatic_omega(rho: float, w: float) -> float:
    """Hydrostatic pressure vertical velocity omega = -rho * g * w [Pa/s] (upward w > 0 => omega < 0)."""
    if not (math.isfinite(rho) and math.isfinite(w) and rho > 0.0):
        raise ValueError("rho must be finite > 0 kg/m^3 and w finite m/s")
    return float(-rho * G_STD * w)


def saturation_vapor_pressure(T: float, phase: str = "liquid") -> float:
    """Saturation vapor pressure e_s(T) [Pa] over liquid water (Bolton 1980, 611.21 Pa prefactor)
    or ice (Magnus-Tetens ice coefficients 22.587 / 273.86).
    Yields e_s_ice(260 K) ~ 196 Pa < e_s_liquid(260 K) ~ 223 Pa and shared 611.21 Pa value at 273.15 K."""
    if not (math.isfinite(T) and 173.15 <= T <= 373.15):
        raise ValueError("Temperature T must be finite and within [173.15, 373.15] K")
    t_c = T - 273.15
    if phase == "liquid":
        return float(611.21 * math.exp((17.67 * t_c) / (t_c + 243.5)))
    if phase == "ice":
        if t_c > 0.01:
            raise ValueError("Ice saturation vapor pressure is undefined above 273.16 K")
        return float(611.21 * math.exp((22.587 * t_c) / (t_c + 273.86)))
    raise ValueError("phase must be 'liquid' or 'ice'")


def check_psychrometric_ordering(T: float, Tw: float, Td: float) -> bool:
    """Verify physical psychrometric ordering Td <= Tw <= T (all finite K > 0); raises ValueError if violated."""
    if not all(math.isfinite(v) and v > 0.0 for v in (T, Tw, Td)):
        raise ValueError("T, Tw, and Td must be finite and > 0 K")
    if not (Td <= Tw <= T):
        raise ValueError(f"Unphysical psychrometric ordering: require Td ({Td}) <= Tw ({Tw}) <= T ({T})")
    return True


def coriolis_3d_cayley_step(
    v: np.ndarray,
    omega_vec: np.ndarray,
    dt: float,
) -> np.ndarray:
    """Exact kinetic-energy-preserving 3D Coriolis Cayley/Crank-Nicolson step for dv/dt = -2 Omega x v.

    Solves (I + 0.5 * dt * W) v^{n+1} = (I - 0.5 * dt * W) v^n where W v = 2 Omega x v is skew-symmetric (W^T = -W),
    guaranteeing exact zero work |v^{n+1}|^2 = |v^n|^2, preserving the component parallel to Omega,
    and rotating perpendicular components by exact Crank-Nicolson angle theta = -2 * arctan(|Omega| * dt)."""
    v_arr = np.asarray(v, dtype=np.float64)
    om = np.asarray(omega_vec, dtype=np.float64)
    if v_arr.shape != (3,) or om.shape != (3,) or not (np.all(np.isfinite(v_arr)) and np.all(np.isfinite(om)) and math.isfinite(dt) and dt > 0.0):
        raise ValueError("v and omega_vec must be finite 3-vectors and dt must be finite > 0")
    ox, oy, oz = 2.0 * om
    w_mat = np.array([[0.0, -oz, oy], [oz, 0.0, -ox], [-oy, ox, 0.0]], dtype=np.float64)
    eye = np.eye(3, dtype=np.float64)
    return np.linalg.solve(eye + 0.5 * dt * w_mat, (eye - 0.5 * dt * w_mat) @ v_arr)
