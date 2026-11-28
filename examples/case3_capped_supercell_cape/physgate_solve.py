#!/usr/bin/env python3
"""CAPE / CIN for the loaded-gun capped supercell sounding.

Implements the frozen contract of SPEC.md:

    A-01  thermodynamics (Bolton 1980, virtual temperature, constants)
    A-02  parcel ascent (dry adiabatic to LCL, RK4 pseudoadiabatic ascent)
    A-03  environment (linear in ln p onto a fine grid) + buoyancy work
    A-04  operational severe-storm multi-layer rules (EL / LFC / CAPE / CIN)

Pure NumPy only -- no scipy.  Reads ./sounding.csv and writes ./output.json.

The public helpers (``analyse``, ``build_grid``, ``read_sounding``) are used by
the independent constraint test-suite in test_physics_constraints.py.
"""

from __future__ import annotations

import csv
import json
import os

import numpy as np

# ---------------------------------------------------------------------------
# A-01  Frozen constants and relations
# ---------------------------------------------------------------------------
RD = 287.058          # J/(kg*K)  dry air gas constant
RV = 461.52           # J/(kg*K)  water vapour gas constant
EPS = RD / RV         # -         eps = Rd/Rv
CPD = 1004.67         # J/(kg*K)  dry air specific heat at constant pressure
KAPPA = RD / CPD      # -         dry adiabatic exponent Rd/cp
LV_A = 2.501e6        # J/kg      L_v(T) = LV_A - LV_B*(T - 273.15)
LV_B = 2370.0         # K
P0 = 1000.0           # hPa       surface parcel pressure (A-02)
GRID_DP = 0.5         # hPa       fine vertical grid spacing (A-02/A-03)


# ---------------------------------------------------------------------------
# A-01  Thermodynamic primitives
# ---------------------------------------------------------------------------
def es_bolton(t_c):
    """Bolton (1980) Eq. (10) saturation vapour pressure [hPa] from degC."""
    t_c = np.asarray(t_c, dtype=float)
    return 6.112 * np.exp(17.67 * t_c / (t_c + 243.5))


def mixing_ratio(e, p):
    """A-01 mixing ratio r = eps*e/(p-e) [kg/kg]."""
    e = np.asarray(e, dtype=float)
    p = np.asarray(p, dtype=float)
    return EPS * e / (p - e)


def vapour_pressure(r, p):
    """A-01 inverse of the mixing-ratio relation: e = p*r/(eps+r) [hPa]."""
    r = np.asarray(r, dtype=float)
    p = np.asarray(p, dtype=float)
    return p * r / (EPS + r)


def virtual_temperature(T, r):
    """A-01 virtual temperature T_v = T*(1 + r/eps)/(1 + r) [K]."""
    T = np.asarray(T, dtype=float)
    r = np.asarray(r, dtype=float)
    return T * (1.0 + r / EPS) / (1.0 + r)


def latent_heat(T):
    """A-02 latent heat of vaporisation L_v(T) = 2.501e6 - 2370*(T-273.15)."""
    return LV_A - LV_B * (np.asarray(T, dtype=float) - 273.15)


def saturation_mixing_ratio(T, p):
    """Saturation mixing ratio r_s(T, p) [kg/kg] (Bolton es + A-01 r)."""
    es = es_bolton(np.asarray(T, dtype=float) - 273.15)
    return mixing_ratio(es, p)


# ---------------------------------------------------------------------------
# A-02  Parcel ascent
# ---------------------------------------------------------------------------
def pseudo_lapse_dlnp(T, p):
    """A-02 pseudoadiabatic lapse rate dT/d(ln p) [K] of a saturated parcel."""
    T = float(T)
    p = float(p)
    lv = float(latent_heat(T))
    rs = float(saturation_mixing_ratio(T, p))
    num = RD * T + lv * rs
    den = CPD + lv * lv * rs * EPS / (RD * T * T)
    return num / den


def rk4_step(x, T, h):
    """One classical RK4 step of dT/d(ln p) = f(T, p) with x = ln p, step h."""
    k1 = pseudo_lapse_dlnp(T, np.exp(x))
    k2 = pseudo_lapse_dlnp(T + 0.5 * h * k1, np.exp(x + 0.5 * h))
    k3 = pseudo_lapse_dlnp(T + 0.5 * h * k2, np.exp(x + 0.5 * h))
    k4 = pseudo_lapse_dlnp(T + h * k3, np.exp(x + h))
    return T + (h / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)


def lcl_pressure(T0K, r0, p0, p_bot):
    """A-02 LCL: exact bisection of e(r0, p) == e_s(T_dry(p)).

    T_dry(p) = T0K*(p/p0)^kappa (dry adiabatic lift, r = r0 constant).
    Returns ``(p_lcl, found)``; ``found`` is False when the parcel stays
    unsaturated over the whole requested pressure range.
    """
    def g(p):
        t_dry = T0K * (p / p0) ** KAPPA
        return float(vapour_pressure(r0, p)) - float(es_bolton(t_dry - 273.15))

    if g(p0) >= 0.0:                      # already saturated at the surface
        return float(p0), True

    p_lo = max(float(p_bot), 1.0)         # keep clear of the Bolton singularity
    n_scan = 800
    lp = np.linspace(np.log(p0), np.log(p_lo), n_scan + 1)
    vals = np.array([g(float(np.exp(x))) for x in lp])

    idx = None
    for i in range(n_scan):               # first + to - change going upward
        if vals[i] < 0.0 <= vals[i + 1]:
            idx = i
            break
    if idx is None:                       # never saturates in range
        return None, False

    a, b = lp[idx], lp[idx + 1]          # a > b: a is the higher pressure side
    for _ in range(200):                 # bisection to machine precision
        m = 0.5 * (a + b)
        if g(float(np.exp(m))) < 0.0:
            a = m                        # root lies below m in pressure
        else:
            b = m                        # root lies above m in pressure
        if abs(b - a) < 1e-14:
            break
    return float(np.exp(0.5 * (a + b))), True


# ---------------------------------------------------------------------------
# A-03  Environment on the fine grid
# ---------------------------------------------------------------------------
def build_grid(p_top, p_bot, dp):
    """Uniform fine pressure grid (descending, i.e. surface -> top)."""
    n = int(np.floor((float(p_top) - float(p_bot)) / float(dp) + 1e-9))
    return float(p_top) - float(dp) * np.arange(n + 1, dtype=float)


def interp_lnp(x, xp, fp):
    """Linear interpolation in ln(p); xp must be increasing."""
    return np.interp(np.log(x), np.log(xp), fp)


def read_sounding(path):
    """Read the radiosonde csv (p_hPa, T_C, Td_C) -> (p, T, Td) descending p."""
    p, t, td = [], [], []
    with open(path, "r", newline="") as fh:
        for row in csv.DictReader(fh):
            if not row or row.get("p_hPa") in (None, ""):
                continue
            p.append(float(row["p_hPa"]))
            t.append(float(row["T_C"]))
            td.append(float(row["Td_C"]))
    p = np.asarray(p, dtype=float)
    t = np.asarray(t, dtype=float)
    td = np.asarray(td, dtype=float)
    order = np.argsort(p)[::-1]           # surface first
    return p[order], t[order], td[order]


# ---------------------------------------------------------------------------
# A-04  Zero-crossing bookkeeping
# ---------------------------------------------------------------------------
def splice_zero_crossings(p, b):
    """Splice exact B=0 crossings into the descending-pressure profile.

    The crossing pressure is obtained by exact linear interpolation in ln(p)
    (A-04).  The returned pressure array is strictly decreasing, so every
    quadrature segment keeps a monotone pressure ordering.
    """
    ps = [float(p[0])]
    bs = [float(b[0])]
    cross = []
    for i in range(p.size - 1):
        b0, b1 = float(b[i]), float(b[i + 1])
        if (b0 > 0.0 > b1) or (b0 < 0.0 < b1):
            lpc = np.log(p[i]) + (b0 / (b0 - b1)) * (np.log(p[i + 1]) - np.log(p[i]))
            ps.append(float(np.exp(lpc)))
            bs.append(0.0)
            cross.append(len(ps) - 1)
        ps.append(float(p[i + 1]))
        bs.append(b1)
    return np.asarray(ps), np.asarray(bs), np.asarray(cross, dtype=int)


def _layer_base(bs, top_idx):
    """Index of the lower boundary of the positive layer ending at top_idx."""
    j = top_idx
    while j > 0 and bs[j - 1] >= 0.0:
        j -= 1
    return j


# ---------------------------------------------------------------------------
# Main analysis
# ---------------------------------------------------------------------------
def analyse(p_in, t_in, td_in, dp=GRID_DP, p_surface=P0,
            use_virtual_temperature=True):
    """Full CAPE/CIN analysis of a sounding.

    Returns a dict with the headline numbers (cape_jkg, cin_jkg, lcl_hpa,
    lfc_hpa, el_hpa) plus the full profile arrays (for the independent
    constraint tests) and a diagnostics block.
    """
    p_in = np.asarray(p_in, dtype=float)
    t_in = np.asarray(t_in, dtype=float)
    td_in = np.asarray(td_in, dtype=float)
    if p_in.size < 2:
        raise ValueError("need at least two sounding levels")

    # -- A-03 environment interpolated linearly in ln(p) onto the fine grid
    grid = build_grid(p_surface, p_in.min(), dp)
    p_in_up = p_in[::-1]                  # increasing p for np.interp
    t_in_up = t_in[::-1]
    td_in_up = td_in[::-1]
    lp_in = np.log(p_in_up)

    t0_c = float(np.interp(np.log(p_surface), lp_in, t_in_up))
    td0_c = float(np.interp(np.log(p_surface), lp_in, td_in_up))
    T0K = t0_c + 273.15

    # -- A-02 surface parcel, LCL
    r0 = float(mixing_ratio(es_bolton(td0_c), p_surface))
    p_lcl, lcl_found = lcl_pressure(T0K, r0, p_surface, grid[-1])

    # -- working level list: fine grid + the (exact) LCL level
    if lcl_found:
        levels = np.unique(np.concatenate([grid, [p_lcl]]))[::-1]
    else:
        levels = grid.copy()

    # -- A-02 parcel profile on the level list
    Tp = np.empty(levels.size)
    rp = np.empty(levels.size)
    dry = levels >= p_lcl if lcl_found else np.ones(levels.size, dtype=bool)
    Tp[dry] = T0K * (levels[dry] / p_surface) ** KAPPA
    rp[dry] = r0

    idx_moist = np.where(~dry)[0]
    if idx_moist.size:
        x = np.log(p_lcl)
        T = T0K * (p_lcl / p_surface) ** KAPPA
        for i in idx_moist:               # RK4 in ln p onto each grid level
            xp = np.log(levels[i])
            T = rk4_step(x, T, xp - x)
            Tp[i] = T
            x = xp
        rp[idx_moist] = saturation_mixing_ratio(Tp[idx_moist], levels[idx_moist])

    # -- A-03 environment on the same levels
    te_c = interp_lnp(levels, p_in_up, t_in_up)
    tde_c = interp_lnp(levels, p_in_up, td_in_up)
    re = mixing_ratio(es_bolton(tde_c), levels)

    # -- A-03 buoyancy B = T_vp - T_ve
    if use_virtual_temperature:
        b = virtual_temperature(Tp, rp) - virtual_temperature(te_c + 273.15, re)
    else:
        b = Tp - (te_c + 273.15)

    # -- A-04 splice exact zero crossings (monotone pressure ordering)
    ps, bs, cross = splice_zero_crossings(levels, b)
    if not np.all(np.diff(ps) < 0.0):
        raise AssertionError("non-monotone pressure segment in quadrature")

    # -- A-04 EL: highest (+ -> -) crossing
    el_idx = None
    for i in cross:
        if bs[i - 1] > 0.0 and bs[i + 1] < 0.0:
            if el_idx is None or ps[i] < ps[el_idx]:
                el_idx = int(i)

    # -- A-04 LFC: base of the deepest/main positive layer (ends at the EL)
    lfc_idx = None
    if el_idx is not None:
        lfc_idx = _layer_base(bs, el_idx)

    # -- A-04 CAPE: positive buoyancy from the LCL up to the EL
    cape = 0.0
    if lcl_found and el_idx is not None:
        i_lcl = int(np.argmin(np.abs(ps - p_lcl)))
        lo, hi = i_lcl, el_idx
        if hi > lo:
            seg = (bs[lo:hi] >= 0.0) & (bs[lo + 1:hi + 1] >= 0.0)
            dln = np.log(ps[lo:hi] / ps[lo + 1:hi + 1])
            cape = float(RD * np.sum(np.where(
                seg, 0.5 * (bs[lo:hi] + bs[lo + 1:hi + 1]) * dln, 0.0)))

    # -- A-04 CIN: negative buoyancy from the surface up to the main LFC
    cin = 0.0
    if lfc_idx is not None:
        lo, hi = 0, lfc_idx
        if hi > lo:
            seg = (bs[lo:hi] <= 0.0) & (bs[lo + 1:hi + 1] <= 0.0)
            dln = np.log(ps[lo:hi] / ps[lo + 1:hi + 1])
            cin = float(RD * np.sum(np.where(
                seg, 0.5 * (bs[lo:hi] + bs[lo + 1:hi + 1]) * dln, 0.0)))

    # -- diagnostics: layer structure
    diag = {
        "grid_dp_hpa": float(dp),
        "n_levels": int(levels.size),
        "surface_t_c": t0_c,
        "surface_td_c": td0_c,
        "surface_mixing_ratio": r0,
        "use_virtual_temperature": bool(use_virtual_temperature),
        "lcl_found": bool(lcl_found),
        "top_of_profile_hpa": float(levels[0]),
        "bottom_of_profile_hpa": float(levels[-1]),
    }

    # crossing census: every + -> - and - -> + level
    plus_to_minus, minus_to_plus = [], []
    for i in cross:
        if bs[i - 1] > 0.0 and bs[i + 1] < 0.0:
            plus_to_minus.append(float(ps[i]))
        elif bs[i - 1] < 0.0 and bs[i + 1] > 0.0:
            minus_to_plus.append(float(ps[i]))
    diag["crossings_plus_to_minus_hpa"] = plus_to_minus
    diag["crossings_minus_to_plus_hpa"] = minus_to_plus

    # first (lowest) -/+ crossing and the elevated cap that follows it
    if minus_to_plus:
        first_lfc = minus_to_plus[0]
        diag["first_lfc_hpa"] = first_lfc
        pocket_top = None
        for pp in plus_to_minus:          # ordered by decreasing pressure
            if pp < first_lfc:            # the pocket is closed by the next -/+
                pocket_top = pp
                break
        diag["shallow_pocket_top_hpa"] = pocket_top
        neg, pos = _layer_split(ps, bs, float(ps[0]), first_lfc)
        diag["surface_cin_jkg"] = neg     # surface -> first LFC (negative part)
        diag["surface_layer_jkg"] = neg + pos
        if pocket_top is not None:
            neg, pos = _layer_split(ps, bs, first_lfc, pocket_top)
            diag["shallow_pocket_jkg"] = pos
            if lfc_idx is not None:
                neg, pos = _layer_split(ps, bs, pocket_top, float(ps[lfc_idx]))
                diag["eml_cap_cin_jkg"] = neg   # elevated mixed layer cap
        if lfc_idx is not None and el_idx is not None:
            neg, pos = _layer_split(ps, bs, float(ps[lfc_idx]), float(ps[el_idx]))
            diag["deep_layer_jkg"] = pos

    return {
        "cape_jkg": cape,
        "cin_jkg": cin,
        "lcl_hpa": float(p_lcl) if lcl_found else None,
        "lfc_hpa": float(ps[lfc_idx]) if lfc_idx is not None else None,
        "el_hpa": float(ps[el_idx]) if el_idx is not None else None,
        "diagnostics": diag,
        # profile arrays (for the independent constraint tests)
        "levels_p": levels,
        "levels_Tp": Tp,
        "levels_rp": rp,
        "levels_Te": te_c + 273.15,
        "levels_re": re,
        "levels_B": b,
        "quad_p": ps,
        "quad_B": bs,
        "crossing_indices": cross,
    }


def _layer_split(ps, bs, p_top, p_bot):
    """Split the buoyancy energy [J/kg] of the layer p_top -> p_bot.

    Returns ``(negative_energy, positive_energy)``; the negative part is what
    A-04 folds into CIN and the positive part into CAPE.
    """
    i_top = int(np.argmin(np.abs(ps - p_top)))
    i_bot = int(np.argmin(np.abs(ps - p_bot)))
    if i_bot <= i_top:
        return 0.0, 0.0
    seg = (bs[i_top:i_bot] <= 0.0) & (bs[i_top + 1:i_bot + 1] <= 0.0)
    dln = np.log(ps[i_top:i_bot] / ps[i_top + 1:i_bot + 1])
    trap = 0.5 * (bs[i_top:i_bot] + bs[i_top + 1:i_bot + 1]) * dln
    neg = float(RD * np.sum(np.where(seg, trap, 0.0)))
    pos = float(RD * np.sum(np.where(~seg, trap, 0.0)))
    return neg, pos


# ---------------------------------------------------------------------------
def main(argv=None):
    here = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(here, "sounding.csv")
    out_path = os.path.join(here, "output.json")

    p, t, td = read_sounding(csv_path)
    res = analyse(p, t, td)

    payload = {
        "cape_jkg": res["cape_jkg"],
        "cin_jkg": res["cin_jkg"],
        "lcl_hpa": res["lcl_hpa"],
        "lfc_hpa": res["lfc_hpa"],
        "el_hpa": res["el_hpa"],
        "diagnostics": res["diagnostics"],
    }
    with open(out_path, "w") as fh:
        json.dump(payload, fh, indent=2, sort_keys=False)
        fh.write("\n")

    print("wrote %s" % out_path)
    print("  cape_jkg = %12.3f" % payload["cape_jkg"])
    print("  cin_jkg  = %12.3f" % payload["cin_jkg"])
    print("  lcl_hpa  = %12.3f" % payload["lcl_hpa"])
    print("  lfc_hpa  = %12.3f" % payload["lfc_hpa"])
    print("  el_hpa   = %12.3f" % payload["el_hpa"])
    return payload


if __name__ == "__main__":
    main()
