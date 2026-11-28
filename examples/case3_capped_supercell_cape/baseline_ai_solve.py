#!/usr/bin/env python3
"""
Surface-based CAPE / CIN from a radiosonde profile.  Pure NumPy (no SciPy).

Input  : ./sounding.csv   columns  p_hPa, T_C, Td_C
Output : ./output.json    keys cape_jkg, cin_jkg, lcl_hpa, lfc_hpa, el_hpa

Method
------
Environment
    T and the mixing ratio r are interpolated linearly in ln(p) onto a fine
    pressure grid; the environment virtual temperature is Tv = T (1 + r/eps)/(1 + r).

Parcel
    Lifted dry-adiabatically from the surface until it saturates (LCL, found by
    bisection on the dry adiabat), then pseudo-adiabatically upward (condensate
    falling out) with the moist lapse rate

        dT/dlnp = (Rd T + Lv q_v) / (cp + Lv^2 q_v/(Rv T^2))          [Bolton 1980]

    which follows from the first law for a pseudoadiabatic parcel,
    cp dT + Lv dq_v = Rd T dln(p), together with Clausius-Clapeyron,
    dln q_v = Lv dT/(Rv T^2) - dln(p).  The q_v -> 0 limit recovers the dry
    adiabat.  Integrated with RK4 in ln(p).

Buoyancy
    B = g (Tv_parcel - Tv_env) / Tv_env.

Levels
    LFC : first level above the LCL where B crosses zero (negative -> positive).
    EL  : first level above the LFC where B crosses zero (positive -> negative).
    CAPE = positive buoyancy area between LFC and EL;
    CIN  = negative buoyancy area between the surface and the LFC.

For a sounding with a mid-level cap this matters: any positive buoyancy area
lying above the cap is *not* part of the surface-based CAPE, because the parcel
is inhibited from reaching it.
"""

import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(HERE, "sounding.csv")
OUT_PATH = os.path.join(HERE, "output.json")

# ---------------------------------------------------------------- constants
G = 9.80665          # m s-2
RD = 287.047         # J kg-1 K-1
CP = 1004.7          # J kg-1 K-1
KAPPA = RD / CP      # Rd/cp
EPS = 0.62198        # Rd/Rv
RV = RD / EPS        # gas constant of water vapour
LV0, LV1 = 2.501e6, 2370.0   # Lv(T_C) = LV0 - LV1 * T_C  [J kg-1]

N_GRID = 2000        # fine pressure grid points, uniform in ln(p)


# ------------------------------------------------------------- thermodynamics
def es_bolton(t_c):
    """Saturation vapour pressure [hPa] from temperature [degC] (Bolton 1980)."""
    return 6.112 * np.exp(17.67 * t_c / (t_c + 243.5))


def r_from_e(e, p):
    """Mixing ratio [kg/kg] from vapour pressure [hPa] and pressure [hPa]."""
    return EPS * e / (p - e)


def e_from_r(r, p):
    """Vapour pressure [hPa] from mixing ratio [kg/kg] and pressure [hPa]."""
    return r * p / (EPS + r)


def virtual_temperature(t_k, r):
    """Virtual temperature [K] for temperature [K] and mixing ratio [kg/kg]."""
    return t_k * (1.0 + r / EPS) / (1.0 + r)


def moist_dtdlnp(t_c, p):
    """dT/dln(p) of a saturated parcel rising pseudo-adiabatically."""
    t_k = t_c + 273.15
    rs = r_from_e(es_bolton(t_c), p)
    lv = LV0 - LV1 * t_c
    return (RD * t_k + lv * rs) / (CP + lv * lv * rs / (RV * t_k * t_k))


# --------------------------------------------------------------------- input
def read_sounding(path):
    """Return (p, T, Td) sorted by decreasing pressure, duplicates averaged."""
    data = np.genfromtxt(path, delimiter=",", names=True, dtype=float)
    p = np.atleast_1d(np.asarray(data["p_hPa"], dtype=float))
    t = np.atleast_1d(np.asarray(data["T_C"], dtype=float))
    td = np.atleast_1d(np.asarray(data["Td_C"], dtype=float))

    good = np.isfinite(p) & np.isfinite(t) & np.isfinite(td)
    p, t, td = p[good], t[good], td[good]

    order = np.argsort(-p)                             # surface first
    p, t, td = p[order], t[order], td[order]

    uniq, inv = np.unique(p, return_inverse=True)      # np.unique -> ascending
    counts = np.bincount(inv)
    t_u = np.bincount(inv, weights=t) / counts
    td_u = np.bincount(inv, weights=td) / counts
    return uniq[::-1], t_u[::-1], td_u[::-1]           # back to decreasing p


def interp_logp(p_grid, p_obs, values):
    """Linear interpolation in ln(p); p_obs must be sorted by decreasing p."""
    return np.interp(np.log(p_grid), np.log(p_obs[::-1]), values[::-1])


# --------------------------------------------------------------------- parcel
def lcl_pressure(p0, t0, r0, p_min):
    """Pressure [hPa] at which the dry-adiabatic parcel becomes saturated."""
    def supersat(p):
        """e_sat(T_dry) - e(parcel): >0 unsaturated, <0 supersaturated."""
        t_dry = (t0 + 273.15) * (p / p0) ** KAPPA - 273.15
        return es_bolton(t_dry) - e_from_r(r0, p)

    lo, hi = p_min, p0                       # f(lo) < 0, f(hi) > 0
    if supersat(lo) > 0.0:                   # saturated over the whole column
        return p0
    if supersat(hi) < 0.0:                   # never saturates
        return float("nan")
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if supersat(mid) > 0.0:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi)


def parcel_profile(p_grid, p0, t0, r0, p_lcl):
    """Parcel temperature [degC] on p_grid (ascending pressure)."""
    dry = (t0 + 273.15) * (p_grid / p0) ** KAPPA - 273.15
    if not np.isfinite(p_lcl):               # unsaturated through the column
        return dry

    t_par = np.empty_like(p_grid)
    saturated = p_grid < p_lcl
    t_par[~saturated] = dry[~saturated]

    # moist ascent from the LCL upwards (decreasing pressure = decreasing index)
    i0 = max(int(np.searchsorted(p_grid, p_lcl, side="right") - 1), 0)
    t_par[i0] = (t0 + 273.15) * (p_lcl / p0) ** KAPPA - 273.15

    x = np.log(p_grid)

    def g(xv, tv):
        return moist_dtdlnp(tv, np.exp(xv))

    for i in range(i0 - 1, -1, -1):
        x1, h = x[i + 1], x[i] - x[i + 1]          # h < 0 (rising)
        t1 = t_par[i + 1]
        k1 = g(x1, t1)
        k2 = g(x1 + 0.5 * h, t1 + 0.5 * h * k1)
        k3 = g(x1 + 0.5 * h, t1 + 0.5 * h * k2)
        k4 = g(x1 + h, t1 + h * k3)
        t_par[i] = t1 + h * (k1 + 2.0 * k2 + 2.0 * k3 + k4) / 6.0
    return t_par


# ---------------------------------------------------------------- integration
def integrate_energy(p, b, tve):
    """Trapezoidal integral of B dz over ascending-pressure points [J kg-1]."""
    lnp = np.log(p)
    dz = (RD / G) * 0.5 * (tve[:-1] + tve[1:]) * (lnp[1:] - lnp[:-1])
    return float(np.sum(0.5 * (b[:-1] + b[1:]) * dz))


def cross_pressure(p_grid, b, i_a, i_b):
    """Pressure where B crosses zero between two grid points (ln p interp.)."""
    b_a, b_b = b[i_a], b[i_b]
    if b_b == b_a:
        return float(p_grid[i_a])
    frac = -b_a / (b_b - b_a)
    lnp = np.log(p_grid)
    return float(np.exp(lnp[i_a] + frac * (lnp[i_b] - lnp[i_a])))


def main():
    p_obs, t_obs, td_obs = read_sounding(CSV_PATH)

    i_sfc = 0                                # surface = highest pressure level
    p0 = float(p_obs[i_sfc])
    t0 = float(t_obs[i_sfc])
    td0 = float(td_obs[i_sfc])
    r0 = float(r_from_e(es_bolton(td0), p0))  # surface mixing ratio

    # fine grid, ascending pressure, uniform in ln(p)
    p_min, p_max = float(p_obs[-1]), float(p_obs[0])
    p_grid = p_min * (p_max / p_min) ** np.linspace(0.0, 1.0, N_GRID)

    # environment on the grid
    t_env = interp_logp(p_grid, p_obs, t_obs)
    r_env = interp_logp(p_grid, p_obs, r_from_e(es_bolton(td_obs), p_obs))

    # parcel
    p_lcl = lcl_pressure(p0, t0, r0, p_min)
    t_par = parcel_profile(p_grid, p0, t0, r0, p_lcl)
    r_par = np.where(p_grid < p_lcl, r_from_e(es_bolton(t_par), p_grid), r0)

    # buoyancy
    tve_env = virtual_temperature(t_env + 273.15, r_env)
    tvp_par = virtual_temperature(t_par + 273.15, r_par)
    b = G * (tvp_par - tve_env) / tve_env

    # ---- LFC: first negative -> positive crossing at or above the LCL
    i_lfc = None
    for i in range(len(p_grid) - 1, 0, -1):
        if p_grid[i - 1] > p_lcl:             # only levels above the LCL
            continue
        if b[i - 1] > 0.0 >= b[i]:
            i_lfc = i - 1
            break

    cape = 0.0
    cin = 0.0
    p_lfc = float("nan")
    p_el = float("nan")

    if i_lfc is not None:
        p_lfc = cross_pressure(p_grid, b, i_lfc + 1, i_lfc)

        # ---- EL: first positive -> negative crossing above the LFC
        i_el = None
        for i in range(i_lfc - 1, 0, -1):
            if b[i] > 0.0 >= b[i - 1]:
                i_el = i - 1
                break

        # CAPE: positive buoyancy area between the EL and the LFC
        if i_el is None:                      # buoyant all the way to the top
            idx = np.arange(0, i_lfc + 1)
            cape = integrate_energy(p_grid[idx], np.maximum(b[idx], 0.0),
                                    tve_env[idx])
        else:
            p_el = cross_pressure(p_grid, b, i_el, i_el + 1)
            idx = np.arange(i_el, i_lfc + 1)
            p_seg = np.concatenate(([p_el], p_grid[idx], [p_lfc]))
            b_seg = np.concatenate(([0.0], np.maximum(b[idx], 0.0), [0.0]))
            tve_seg = np.concatenate(([tve_env[i_el]], tve_env[idx],
                                      [tve_env[i_lfc]]))
            cape = integrate_energy(p_seg, b_seg, tve_seg)

        # CIN: negative buoyancy area between the surface and the LFC
        idx = np.arange(i_lfc, len(p_grid))
        p_seg = np.concatenate(([p_lfc], p_grid[idx]))
        b_seg = np.concatenate(([0.0], np.minimum(b[idx], 0.0)))
        tve_seg = np.concatenate(([tve_env[i_lfc]], tve_env[idx]))
        cin = min(0.0, integrate_energy(p_seg, b_seg, tve_seg))
    else:
        # no positive buoyancy anywhere: the whole column is inhibition
        idx = np.arange(len(p_grid))
        cin = min(0.0, integrate_energy(p_grid[idx], b[idx], tve_env[idx]))

    result = {
        "cape_jkg": round(float(cape), 2),
        "cin_jkg": round(float(cin), 2),
        "lcl_hpa": round(float(p_lcl), 2),
        "lfc_hpa": round(float(p_lfc), 2) if np.isfinite(p_lfc) else None,
        "el_hpa": round(float(p_el), 2) if np.isfinite(p_el) else None,
    }

    with open(OUT_PATH, "w") as fh:
        json.dump(result, fh, indent=2)
        fh.write("\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
