"""Bolton (1980) pseudoadiabatic parcel ascent and hydrostatic CAPE/CIN diagnostics.

Reference example for PhysGate demonstrating:
1. Exact unit & moisture conventions (Bolton, 1980, Mon. Wea. Rev., 108, 1046-1053);
2. Virtual temperature correction (exact rational mixing-ratio formulation);
3. Exact sub-layer root splitting for LCL, LFC, and EL in ln(p) coordinates;
4. Multi-layer positive buoyancy integration across elevated inversions (PC-05).

CIN convention: CIN integrates negative buoyancy strictly from parcel origin (s=0) up to
the first LFC (standard surface-CIN definition); negative layers above LFC-1 in a
multi-layer profile are excluded from surface CIN.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import numpy as np
from scipy.optimize import brentq

R_D = 287.04          # Dry-air gas constant [J kg^-1 K^-1]
R_V = 461.50          # Water-vapor gas constant [J kg^-1 K^-1]
C_PD = 1005.7         # Dry-air specific heat at constant pressure [J kg^-1 K^-1]
EPSILON = R_D / R_V   # ~0.6219718
KAPPA_D = R_D / C_PD  # ~0.285413 (Bolton 1980 uses rounded 0.2854)


@dataclass(frozen=True)
class CapeResult:
    cape: float
    cin: float
    p_lcl_hpa: float
    t_lcl_k: float
    p_lfc_hpa: float | None
    p_el_hpa: float | None
    p_grid_hpa: np.ndarray
    t_env_eff_k: np.ndarray
    t_parcel_eff_k: np.ndarray
    positive_layers_hpa: list[tuple[float, float]]


def load_sounding_csv(csv_path: str | Path) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Load (p_hpa, T_K, Td_K) columns from a CSV file with a 1-line header."""
    data = np.loadtxt(csv_path, delimiter=",", skiprows=1)
    return data[:, 0], data[:, 1], data[:, 2]


def saturation_vapor_pressure_hpa(t_k: np.ndarray | float) -> np.ndarray | float:
    """Bolton (1980) Eq. (10): saturation vapor pressure over liquid water [hPa]."""
    if isinstance(t_k, np.ndarray):
        if np.any(t_k <= 0.0):
            raise ValueError("Absolute temperature t_k must be strictly positive.")
        t_c = np.asarray(t_k, dtype=float) - 273.15
    else:
        if float(t_k) <= 0.0:
            raise ValueError("Absolute temperature t_k must be strictly positive.")
        t_c = float(t_k) - 273.15
    return 6.112 * np.exp((17.67 * t_c) / (t_c + 243.5))


def dewpoint_from_vapor_pressure_k(e_hpa: np.ndarray | float) -> np.ndarray | float:
    """Exact algebraic inverse of Bolton (1980) Eq. (10): dewpoint [K] from vapor pressure [hPa]."""
    e_arr = np.asarray(e_hpa, dtype=float) if isinstance(e_hpa, np.ndarray) else float(e_hpa)
    if np.any(np.asarray(e_arr) <= 0.0):
        raise ValueError("Vapor pressure e_hpa must be strictly positive.")
    ln_ratio = np.log(e_arr / 6.112)
    t_c = 243.5 * ln_ratio / (17.67 - ln_ratio)
    return t_c + 273.15


def mixing_ratio_from_dewpoint(
    p_hpa: np.ndarray | float,
    t_k: np.ndarray | float,
    td_k: np.ndarray | float,
    clamp_supersat: bool = True,
) -> np.ndarray | float:
    """Water-vapor mixing ratio r [kg kg^-1] from pressure [hPa] and dewpoint [K]."""
    td_eff = np.minimum(td_k, t_k) if clamp_supersat else td_k
    e_hpa = saturation_vapor_pressure_hpa(td_eff)
    if np.any(np.asarray(e_hpa) >= np.asarray(p_hpa, dtype=float)):
        raise ValueError("Unphysical thermodynamic state: vapor pressure >= total pressure.")
    return EPSILON * e_hpa / (p_hpa - e_hpa)


def saturation_mixing_ratio(p_hpa: float, t_k: float) -> float:
    """Saturation mixing ratio r_s [kg kg^-1] at (p_hpa, t_k)."""
    es = float(saturation_vapor_pressure_hpa(t_k))
    if es >= p_hpa:
        raise ValueError(f"Unphysical saturation state: e_s ({es:.3f} hPa) >= p ({p_hpa:.3f} hPa).")
    return EPSILON * es / (p_hpa - es)


def virtual_temperature(t_k: np.ndarray | float, r_kgkg: np.ndarray | float) -> np.ndarray | float:
    """Exact virtual temperature T_v = T * (1 + r / eps) / (1 + r) [K]."""
    return t_k * (1.0 + r_kgkg / EPSILON) / (1.0 + r_kgkg)


def lcl_bolton1980(p0_hpa: float, t0_k: float, td0_k: float) -> tuple[float, float, float]:
    """Compute physical (p_lcl_hpa > 0, t_lcl_k > 0, r0_kgkg > 0) via Bolton (1980) Eq. (21)/(22)."""
    if p0_hpa <= 0.0 or t0_k <= 0.0 or td0_k <= 0.0:
        raise ValueError("Initial pressure and temperatures must be strictly positive.")
    td_eff = min(float(td0_k), float(t0_k))
    r0 = float(mixing_ratio_from_dewpoint(p0_hpa, t0_k, td_eff, clamp_supersat=True))
    if abs(t0_k - td_eff) < 1e-12:
        return float(p0_hpa), float(t0_k), r0

    e0 = float(saturation_vapor_pressure_hpa(td_eff))
    if e0 <= 0.0:
        raise ValueError("Initial vapor pressure e0 must be strictly positive for LCL computation.")
    # Bolton (1980) Eq. (21)
    t_lcl = 2840.0 / (3.5 * np.log(t0_k) - np.log(e0) - 4.805) + 55.0
    t_lcl = min(t_lcl, float(t0_k))
    if t_lcl <= 0.0:
        raise ValueError(f"Unphysical LCL temperature computed: {t_lcl} K")
    exp_moist = 0.2854 * (1.0 - 0.28 * r0)
    p_lcl = float(p0_hpa) * (t_lcl / float(t0_k)) ** (1.0 / exp_moist)
    return p_lcl, t_lcl, r0


def theta_ep_bolton43(p_hpa: float, t_k: float, r_kgkg: float, t_lcl_k: float) -> float:
    """Bolton (1980) Eq. (43) equivalent potential temperature [K]."""
    r_gkg = 1000.0 * r_kgkg
    theta_dl = t_k * (1000.0 / p_hpa) ** (0.2854 * (1.0 - 0.28 * r_kgkg))
    latent_factor = np.exp((3.376 / t_lcl_k - 0.00254) * r_gkg * (1.0 + 0.00081 * r_gkg))
    return float(theta_dl * latent_factor)


def parcel_ascent_profile(
    p_grid_hpa: np.ndarray,
    p0_hpa: float,
    t0_k: float,
    td0_k: float,
) -> tuple[np.ndarray, np.ndarray, float, float]:
    """Compute pseudoadiabatic parcel (T_p [K], r_p [kg/kg]) on descending pressure grid.

    Above the LCL (p < p_lcl), saturated equivalent potential temperature evaluates
    Bolton Eq. (43) with T_L := T_p (local saturated parcel temperature), anchored to
    theta_ep(p_lcl, t_lcl, r_s(p_lcl, t_lcl), t_lcl) so T_p(p) is C^0 continuous at p_lcl.
    """
    p_lcl, t_lcl, r0 = lcl_bolton1980(p0_hpa, t0_k, td0_k)
    exp_moist = 0.2854 * (1.0 - 0.28 * r0)

    t_p = np.empty_like(p_grid_hpa, dtype=float)
    r_p = np.empty_like(p_grid_hpa, dtype=float)

    r_lcl_sat = saturation_mixing_ratio(p_lcl, t_lcl)
    theta_ep_star = theta_ep_bolton43(p_lcl, t_lcl, r_lcl_sat, t_lcl)

    for i, p in enumerate(p_grid_hpa):
        p_val = float(p)
        if p_val <= 0.0:
            raise ValueError("Pressure grid levels must be strictly positive.")
        if p_val >= p_lcl:
            t_p[i] = t0_k * (p_val / p0_hpa) ** exp_moist
            r_p[i] = r0
        else:
            def residual(t_guess: float) -> float:
                rs = saturation_mixing_ratio(p_val, t_guess)
                return theta_ep_bolton43(p_val, t_guess, rs, t_guess) - theta_ep_star

            # Safe upper temperature bound strictly below the boiling point at pressure p_val
            t_boil_safe = float(dewpoint_from_vapor_pressure_k(0.90 * p_val))
            t_high = min(t_lcl + 1.0, t_boil_safe)
            # Dynamic cold lower bracket supporting deep stratospheric ascent (down to 40 K)
            t_low = min(t_high - 5.0, max(40.0, t_lcl * (p_val / p_lcl) ** KAPPA_D - 15.0))
            while t_low > 35.0 and residual(t_low) >= 0.0:
                t_low = max(35.0, t_low - 25.0)
            if residual(t_low) * residual(t_high) > 0.0:
                raise ValueError(
                    f"Moist-adiabat root bracket failed at p={p_val} hPa (bounds [{t_low:.1f}, {t_high:.1f}] K)."
                )
            t_sol = brentq(residual, t_low, t_high, xtol=1e-10, rtol=1e-10)
            t_p[i] = t_sol
            r_p[i] = saturation_mixing_ratio(p_val, t_sol)

    return t_p, r_p, p_lcl, t_lcl


def integrate_buoyancy_from_profiles(
    p_hpa: np.ndarray,
    dt_eff_k: np.ndarray,
    multi_layer: bool = True,
    zero_tol_k: float = 1e-11,
) -> tuple[float, float, float | None, float | None, list[tuple[float, float]]]:
    """Exact piecewise trapezoidal integration of R_d * dT(s) ds in s = ln(p0 / p).

    Applies a sub-picokelvin floating-point deadband (zero_tol_k = 1e-11 K) so IEEE-754
    roundoff chatter (~1e-15 K) on strictly neutral profiles never creates spurious LFC/ELs.
    """
    p0 = float(p_hpa[0])
    s = np.log(p0 / p_hpa)
    dt_clean = np.where(np.abs(dt_eff_k) <= zero_tol_k, 0.0, dt_eff_k)

    s_nodes = [float(s[0])]
    dt_nodes = [float(dt_clean[0])]
    for k in range(len(s) - 1):
        s0, s1 = float(s[k]), float(s[k + 1])
        y0, y1 = float(dt_clean[k]), float(dt_clean[k + 1])
        if (y0 < 0.0 < y1) or (y0 > 0.0 > y1):
            s_zero = s0 - y0 * (s1 - s0) / (y1 - y0)
            s_nodes.append(s_zero)
            dt_nodes.append(0.0)
        s_nodes.append(s1)
        dt_nodes.append(y1)

    s_arr = np.asarray(s_nodes)
    dt_arr = np.asarray(dt_nodes)

    pos_segments: list[tuple[int, int]] = []
    in_pos = False
    seg_start = 0
    for k in range(len(s_arr) - 1):
        mid_dt = 0.5 * (dt_arr[k] + dt_arr[k + 1])
        if mid_dt > 0.0 and (s_arr[k + 1] > s_arr[k]):
            if not in_pos:
                in_pos = True
                seg_start = k
        else:
            if in_pos:
                pos_segments.append((seg_start, k))
                in_pos = False
    if in_pos:
        pos_segments.append((seg_start, len(s_arr) - 1))

    if not pos_segments:
        return 0.0, 0.0, None, None, []

    chosen_segments = pos_segments if multi_layer else [pos_segments[0]]
    first_lfc_idx = chosen_segments[0][0]
    last_el_idx = chosen_segments[-1][1]

    cape = 0.0
    pos_layers_hpa: list[tuple[float, float]] = []
    for i0, i1 in chosen_segments:
        ds = np.diff(s_arr[i0 : i1 + 1])
        dt_mid = 0.5 * (dt_arr[i0:i1] + dt_arr[i0 + 1 : i1 + 1])
        cape += float(np.sum(R_D * dt_mid * ds))
        p_bottom = p0 * np.exp(-s_arr[i0])
        p_top = p0 * np.exp(-s_arr[i1])
        pos_layers_hpa.append((float(p_bottom), float(p_top)))

    # Standard surface CIN: integrate negative buoyancy strictly below the first LFC
    cin = 0.0
    if first_lfc_idx > 0:
        ds_cin = np.diff(s_arr[: first_lfc_idx + 1])
        dt_mid_cin = 0.5 * (dt_arr[:first_lfc_idx] + dt_arr[1 : first_lfc_idx + 1])
        neg_mask = dt_mid_cin < 0.0
        cin = float(np.sum(R_D * dt_mid_cin[neg_mask] * ds_cin[neg_mask]))

    p_lfc = float(p0 * np.exp(-s_arr[first_lfc_idx]))
    p_el = float(p0 * np.exp(-s_arr[last_el_idx]))
    return cape, cin, p_lfc, p_el, pos_layers_hpa


def compute_surface_cape_cin(
    p_hpa: np.ndarray,
    t_env_k: np.ndarray,
    td_env_k: np.ndarray,
    use_virtual_temp: bool = True,
    multi_layer: bool = True,
    insert_lcl_node: bool = True,
) -> CapeResult:
    """Compute surface-based CAPE & CIN from sounding (p [hPa], T [K], Td [K])."""
    p_in = np.asarray(p_hpa, dtype=float)
    t_in = np.asarray(t_env_k, dtype=float)
    td_in = np.minimum(np.asarray(td_env_k, dtype=float), t_in)

    if not np.all(np.diff(p_in) < 0):
        raise ValueError("Pressure profile p_hpa must be strictly decreasing upward.")

    p0, t0, td0 = float(p_in[0]), float(t_in[0]), float(td_in[0])
    p_lcl, t_lcl, _ = lcl_bolton1980(p0, t0, td0)

    if insert_lcl_node and (p_in[-1] < p_lcl < p_in[0]) and not np.any(np.isclose(p_in, p_lcl, rtol=1e-9)):
        ln_p_orig = np.log(p_in)
        t_at_lcl = float(np.interp(np.log(p_lcl), ln_p_orig[::-1], t_in[::-1]))
        td_at_lcl = float(np.interp(np.log(p_lcl), ln_p_orig[::-1], td_in[::-1]))
        idx = int(np.searchsorted(-p_in, -p_lcl))
        p_grid = np.insert(p_in, idx, p_lcl)
        t_grid = np.insert(t_in, idx, t_at_lcl)
        td_grid = np.insert(td_in, idx, td_at_lcl)
    else:
        p_grid, t_grid, td_grid = p_in.copy(), t_in.copy(), td_in.copy()

    r_env = mixing_ratio_from_dewpoint(p_grid, t_grid, td_grid, clamp_supersat=True)
    t_p, r_p, _, _ = parcel_ascent_profile(p_grid, p0, t0, td0)

    if use_virtual_temp:
        t_env_eff = virtual_temperature(t_grid, r_env)
        t_parcel_eff = virtual_temperature(t_p, r_p)
    else:
        t_env_eff = t_grid
        t_parcel_eff = t_p

    dt_eff = t_parcel_eff - t_env_eff
    cape, cin, p_lfc, p_el, pos_layers = integrate_buoyancy_from_profiles(
        p_grid, dt_eff, multi_layer=multi_layer
    )
    return CapeResult(
        cape=cape,
        cin=cin,
        p_lcl_hpa=p_lcl,
        t_lcl_k=t_lcl,
        p_lfc_hpa=p_lfc,
        p_el_hpa=p_el,
        p_grid_hpa=p_grid,
        t_env_eff_k=t_env_eff,
        t_parcel_eff_k=t_parcel_eff,
        positive_layers_hpa=pos_layers,
    )
