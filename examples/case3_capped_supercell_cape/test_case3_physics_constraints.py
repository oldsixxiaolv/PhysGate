"""Executable physics constraints PC-01 .. PC-05 for the capped CAPE/CIN case.

The checks in this file are deliberately *independent* of solve.py:

  * every physical relation of the frozen contract (SPEC.md A-01 .. A-04) is
    re-implemented here from scratch, with its own constant block, its own
    root finder (Illinois regula falsi instead of bisection), its own
    integration step control (fixed ln(p) steps instead of pressure aligned
    ones) and its own quadrature (cumulative trapezoid instead of an
    explicit segment loop);
  * the input is re-read from sounding.csv with a plain csv reader -- never
    from solve.py;
  * output.json is only ever *checked*, never regenerated.

solve.py itself is imported for the two requirements that cannot be checked
without executing it (PC-02 synthetic dry profile, PC-05 grid convergence)
and to expose the quadrature node ordering checked by PC-01.
"""

from __future__ import annotations

import csv
import importlib.util
import json
import math
import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))

def _load_local_solver():
    spec = importlib.util.spec_from_file_location("case3_physgate_solve", os.path.join(HERE, "physgate_solve.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

solve = _load_local_solver()  # noqa: E402  (only for the functional / structural checks)

# ---------------------------------------------------------------------------
# Independent constant block -- SPEC.md A-01, transcribed by hand
# ---------------------------------------------------------------------------
_RD = 287.058          # J/(kg*K)
_RV = 461.52           # J/(kg*K)
_EPS = _RD / _RV       # -
_CPD = 1004.67         # J/(kg*K)
_KAPPA = _RD / _CPD    # -
_P0 = 1000.0           # hPa


# ---------------------------------------------------------------------------
# Independent thermodynamics (SPEC.md A-01 / A-02)
# ---------------------------------------------------------------------------
def _es(t_c):
    """Bolton (1980) Eq. (10) saturation vapour pressure [hPa] (scalar)."""
    return 6.112 * math.exp(17.67 * t_c / (t_c + 243.5))


def _es_arr(t_c):
    """Vectorised Bolton (1980) Eq. (10) [hPa]."""
    t_c = np.asarray(t_c, dtype=float)
    return 6.112 * np.exp(17.67 * t_c / (t_c + 243.5))


def _mixing_ratio(e, p):
    """r = eps*e/(p-e)."""
    return _EPS * e / (p - e)


def _vapour_pressure(r, p):
    """e = p*r/(eps+r)."""
    return p * r / (_EPS + r)


def _virtual_temperature(T, r):
    """T_v = T*(1 + r/eps)/(1 + r)."""
    T = np.asarray(T, dtype=float)
    r = np.asarray(r, dtype=float)
    return T * (1.0 + r / _EPS) / (1.0 + r)


def _latent_heat(T):
    """L_v(T) = 2.501e6 - 2370*(T - 273.15) [J/kg]."""
    return 2.501e6 - 2370.0 * (T - 273.15)


def _sat_mixing_ratio(T, p):
    return _mixing_ratio(_es(T - 273.15), p)


def _lapse_dlnp(T, p):
    """Pseudoadiabatic dT/d(ln p) [K] -- SPEC.md A-02."""
    lv = _latent_heat(T)
    rs = _sat_mixing_ratio(T, p)
    return (_RD * T + lv * rs) / (_CPD + lv * lv * rs * _EPS / (_RD * T * T))


def _rk4(x, T, h):
    """Classical RK4 step of dT/d(ln p) with x = ln(p)."""
    k1 = _lapse_dlnp(T, math.exp(x))
    k2 = _lapse_dlnp(T + 0.5 * h * k1, math.exp(x + 0.5 * h))
    k3 = _lapse_dlnp(T + 0.5 * h * k2, math.exp(x + 0.5 * h))
    k4 = _lapse_dlnp(T + h * k3, math.exp(x + h))
    return T + (h / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)


# ---------------------------------------------------------------------------
# Independent input reader (never goes through solve.py)
# ---------------------------------------------------------------------------
def _read_sounding(path):
    rows = []
    with open(path, "r", newline="") as fh:
        for row in csv.DictReader(fh):
            rows.append((float(row["p_hPa"]), float(row["T_C"]), float(row["Td_C"])))
    rows.sort(key=lambda r: -r[0])
    p = np.array([r[0] for r in rows])
    t = np.array([r[1] for r in rows])
    td = np.array([r[2] for r in rows])
    return p, t, td


# ---------------------------------------------------------------------------
# Independent LCL solver: safeguarded secant iteration on x = ln(p)
# ---------------------------------------------------------------------------
def _safeguarded_secant(f, a, b, fa, fb, xtol=1e-13, maxiter=200):
    """Secant iteration kept strictly inside the bracketing interval.

    ``fa`` and ``fb`` must have opposite signs; the bracket invariant is
    maintained so the iteration always converges.
    """
    for _ in range(maxiter):
        if fb != fa:
            c = b - fb * (b - a) / (fb - fa)
        else:
            c = 0.5 * (a + b)
        lo, hi = (a, b) if a < b else (b, a)
        margin = 0.05 * (hi - lo)
        if not (lo + margin < c < hi - margin):
            c = 0.5 * (a + b)          # fall back to bisection
        fc = f(c)
        if fc == 0.0 or abs(c - b) <= xtol * max(1.0, abs(c)):
            return c
        if fc * fb < 0.0:
            a, fa = b, fb
        b, fb = c, fc
    return b


def _lcl(T0K, r0, p0, p_lo):
    """LCL pressure: solves e(r0,p) == e_s(T0*(p/p0)^kappa); None if never."""

    def g(p):
        t_dry = T0K * (p / p0) ** _KAPPA
        return _vapour_pressure(r0, p) - _es(t_dry - 273.15)

    def gx(x):
        """g expressed in the iteration variable x = ln(p)."""
        return g(math.exp(x))

    a, b = math.log(p0), math.log(p_lo)
    fa, fb = gx(a), gx(b)
    if fa >= 0.0:
        return p0
    if fb <= 0.0:
        return None
    if fa * fb > 0.0:
        raise AssertionError("LCL bracket is inconsistent")
    return float(math.exp(_safeguarded_secant(gx, a, b, fa, fb)))


def _ascent(p_lcl, T0K, p_bottom, dln=-2.0e-4):
    """RK4 pseudoadiabatic ascent from the LCL down to p_bottom.

    Step control is a fixed increment in ln(p) -- deliberately different from
    the pressure aligned steps used by solve.py.  Returns (p, T) with p
    descending.
    """
    x = math.log(p_lcl)
    x_end = math.log(p_bottom)
    T = T0K * (p_lcl / _P0) ** _KAPPA
    xs, Ts = [x], [T]
    while x > x_end:
        h = -min(abs(dln), x - x_end)
        T = _rk4(x, T, h)
        x += h
        xs.append(x)
        Ts.append(T)
    return np.exp(np.array(xs)), np.array(Ts)


# ---------------------------------------------------------------------------
# Independent oracle: full CAPE / CIN analysis
# ---------------------------------------------------------------------------
def _oracle(p, t, td, dp=0.1, virtual=True):
    """Recompute CAPE/CIN from the raw sounding with an independent method."""
    p_up, t_up, td_up = p[::-1], t[::-1], td[::-1]
    lp_in = np.log(p_up)

    n = int(round((_P0 - p.min()) / dp))
    grid = _P0 - dp * np.arange(n + 1)

    t0 = float(np.interp(math.log(_P0), lp_in, t_up))
    td0 = float(np.interp(math.log(_P0), lp_in, td_up))
    T0K = t0 + 273.15
    r0 = float(_mixing_ratio(_es(td0), _P0))

    p_lcl = _lcl(T0K, r0, _P0, float(grid[-1]))
    levels = (np.unique(np.concatenate([grid, [p_lcl]]))[::-1]
              if p_lcl is not None else grid.copy())

    # -- parcel profile ----------------------------------------------------
    Tp = np.empty(levels.size)
    rp = np.empty(levels.size)
    saturated = levels < p_lcl if p_lcl is not None else np.zeros(levels.size, bool)
    Tp[~saturated] = T0K * (levels[~saturated] / _P0) ** _KAPPA
    rp[~saturated] = r0
    if saturated.any():
        pa, Ta = _ascent(p_lcl, T0K, float(levels[-1]))
        Tp[saturated] = np.interp(levels[saturated], pa[::-1], Ta[::-1])
        rp[saturated] = _mixing_ratio(_es_arr(Tp[saturated] - 273.15),
                                      levels[saturated])

    # -- environment (linear in ln p) and buoyancy --------------------------
    te = np.interp(np.log(levels), lp_in, t_up) + 273.15
    tde = np.interp(np.log(levels), lp_in, td_up)
    re = _mixing_ratio(_es_arr(tde), levels)
    if virtual:
        b = _virtual_temperature(Tp, rp) - _virtual_temperature(te, re)
    else:
        b = Tp - te

    # -- exact zero crossings, linear in ln(p) -----------------------------
    crossings = []          # (pressure, direction) with direction 'pm'/'mp'
    for i in range(levels.size - 1):
        b0, b1 = b[i], b[i + 1]
        if b0 == 0.0 or b1 == 0.0:
            continue
        if (b0 > 0.0) != (b1 > 0.0):
            lpc = (math.log(levels[i])
                   + b0 / (b0 - b1) * (math.log(levels[i + 1]) - math.log(levels[i])))
            crossings.append((float(math.exp(lpc)), "pm" if b0 > 0.0 else "mp"))

    # -- splice the crossings into the quadrature nodes --------------------
    node_p = [float(levels[0])]
    node_b = [float(b[0])]
    for i in range(levels.size - 1):
        for cp, direction in crossings:
            if math.log(levels[i]) < math.log(cp) < math.log(levels[i + 1]):
                node_p.append(cp)
                node_b.append(0.0)
        node_p.append(float(levels[i + 1]))
        node_b.append(float(b[i + 1]))
    node_p = np.array(node_p)
    node_b = np.array(node_b)
    assert np.all(np.diff(node_p) < 0.0), "non-monotone quadrature"

    # -- EL: highest (+ -> -) crossing -------------------------------------
    el = None
    for cp, direction in crossings:
        if direction == "pm":
            el = cp if el is None else min(el, cp)

    # -- LFC: base of the positive layer that ends at the EL ---------------
    lfc = None
    if el is not None:
        for cp, direction in reversed(crossings):
            if cp > el and direction == "mp":
                lfc = cp
                break

    # -- quadrature: cumulative trapezoid in ln(p) ------------------------
    seg_b = 0.5 * (node_b[:-1] + node_b[1:])
    seg_ln = np.log(node_p[:-1] / node_p[1:])
    seg_pos = np.where((node_b[:-1] >= 0.0) & (node_b[1:] >= 0.0), seg_b * seg_ln, 0.0)
    seg_neg = np.where((node_b[:-1] <= 0.0) & (node_b[1:] <= 0.0), seg_b * seg_ln, 0.0)
    cum_pos = np.concatenate([[0.0], np.cumsum(seg_pos)])
    cum_neg = np.concatenate([[0.0], np.cumsum(seg_neg)])

    def _index(pressure):
        return int(np.argmin(np.abs(node_p - pressure)))

    cape = 0.0
    if p_lcl is not None and el is not None:
        i_lo, i_hi = _index(p_lcl), _index(el)
        if i_hi > i_lo:
            cape = float(_RD * (cum_pos[i_hi] - cum_pos[i_lo]))
    cin = 0.0
    if lfc is not None:
        i_lo, i_hi = 0, _index(lfc)
        if i_hi > i_lo:
            cin = float(_RD * (cum_neg[i_hi] - cum_neg[i_lo]))

    # -- layer energy breakdown (for the PC-04 structure checks) -----------
    def _layer(p_hi, p_lo):
        i_hi, i_lo = _index(p_hi), _index(p_lo)
        if i_lo <= i_hi:
            return 0.0, 0.0
        sl = slice(i_hi, i_lo)
        neg = float(_RD * np.sum(seg_neg[sl]))
        pos = float(_RD * np.sum(seg_pos[sl]))
        return neg, pos

    mp_pressures = [c for c, d in crossings if d == "mp"]
    pm_pressures = [c for c, d in crossings if d == "pm"]
    layers = {}
    if mp_pressures:
        first_lfc = mp_pressures[0]
        pocket_top = None
        for cp in pm_pressures:
            if cp < first_lfc:
                pocket_top = cp
                break
        layers["first_lfc_hpa"] = first_lfc
        layers["pocket_top_hpa"] = pocket_top
        layers["surface_neg_jkg"] = _layer(float(node_p[0]), first_lfc)[0]
        if pocket_top is not None:
            layers["pocket_pos_jkg"] = _layer(first_lfc, pocket_top)[1]
            if lfc is not None:
                layers["cap_neg_jkg"] = _layer(pocket_top, lfc)[0]
        if lfc is not None and el is not None:
            layers["deep_pos_jkg"] = _layer(lfc, el)[1]

    return {
        "cape_jkg": cape,
        "cin_jkg": cin,
        "lcl_hpa": p_lcl,
        "lfc_hpa": lfc,
        "el_hpa": el,
        "crossings": crossings,
        "layers": layers,
        "node_p": node_p,
        "node_b": node_b,
        "levels_p": levels,
        "levels_b": b,
    }


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------
@pytest.fixture(scope="module")
def sounding():
    return _read_sounding(os.path.join(HERE, "sounding.csv"))


@pytest.fixture(scope="module")
def output():
    path = os.path.join(HERE, "output.json")
    assert os.path.exists(path), "output.json missing -- run ./solve.py first"
    with open(path) as fh:
        return json.load(fh)


@pytest.fixture(scope="module")
def oracle(sounding):
    return _oracle(*sounding, dp=0.1, virtual=True)


# ---------------------------------------------------------------------------
# PC-01 -- hard operational bounds and ordering
# ---------------------------------------------------------------------------
def test_pc01_hard_operational_bounds_and_ordering(output, oracle):
    """PC-01: cape>=0, cin<=0, 100<=el<lfc<lcl<=1000, monotone quadrature."""
    cape = output["cape_jkg"]
    cin = output["cin_jkg"]
    el = output["el_hpa"]
    lfc = output["lfc_hpa"]
    lcl = output["lcl_hpa"]

    assert cape >= 0.0, "cape_jkg must be >= 0"
    assert cin <= 0.0, "cin_jkg must be <= 0"

    assert 100.0 <= el, "EL must be at or above 100 hPa, got %r" % el
    assert el < lfc, "EL must be below (higher than) the LFC"
    assert lfc < lcl, "LFC must be below (higher than) the LCL"
    assert lcl <= 1000.0, "LCL must be at or below the surface pressure"

    # no non-monotone pressure segment in the solver's quadrature
    p, t, td = _read_sounding(os.path.join(HERE, "sounding.csv"))
    res = solve.analyse(p, t, td)
    quad_p = res["quad_p"]
    assert quad_p.size >= 2
    assert np.all(np.diff(quad_p) < 0.0), "non-monotone pressure segment"
    assert quad_p[0] == pytest.approx(1000.0)
    # the independent oracle must agree on the ordering too
    assert np.all(np.diff(oracle["node_p"]) < 0.0)


def test_pc01_output_matches_independent_recomputation(output, oracle):
    """PC-01: output.json agrees with the independent recomputation (tightened per blind audit M-1)."""
    assert output["cape_jkg"] == pytest.approx(oracle["cape_jkg"], rel=1e-3, abs=0.5)
    assert output["cin_jkg"] == pytest.approx(oracle["cin_jkg"], rel=1e-3, abs=0.1)
    assert output["lcl_hpa"] == pytest.approx(oracle["lcl_hpa"], abs=0.05)
    assert output["lfc_hpa"] == pytest.approx(oracle["lfc_hpa"], abs=0.05)
    assert output["el_hpa"] == pytest.approx(oracle["el_hpa"], abs=0.05)


def test_pc01_output_json_is_current(output):
    """PC-01: output.json is the artefact produced by the present solve.py."""
    p, t, td = _read_sounding(os.path.join(HERE, "sounding.csv"))
    res = solve.analyse(p, t, td)
    assert output["cape_jkg"] == pytest.approx(res["cape_jkg"], rel=1e-12)
    assert output["cin_jkg"] == pytest.approx(res["cin_jkg"], rel=1e-12)
    assert output["lcl_hpa"] == pytest.approx(res["lcl_hpa"], rel=1e-12)
    assert output["lfc_hpa"] == pytest.approx(res["lfc_hpa"], rel=1e-12)
    assert output["el_hpa"] == pytest.approx(res["el_hpa"], rel=1e-12)


# ---------------------------------------------------------------------------
# PC-02 -- dry adiabatic neutral limit
# ---------------------------------------------------------------------------
def test_pc02_dry_adiabatic_neutral_limit():
    """PC-02: a dry-adiabatic, neutrally buoyant profile gives |CAPE|,|CIN| < 1e-6."""
    grid = solve.build_grid(_P0, 100.0, 0.5)
    t_c = 293.15 * (grid / _P0) ** _KAPPA - 273.15      # exact dry adiabat
    td_c = np.full(grid.shape, -200.0)                 # Td << T  =>  r -> 0

    res = solve.analyse(grid, t_c, td_c, dp=0.5)

    assert abs(res["cape_jkg"]) < 1e-6, "CAPE %r != 0" % res["cape_jkg"]
    assert abs(res["cin_jkg"]) < 1e-6, "CIN %r != 0" % res["cin_jkg"]
    # the profile really is neutral, not merely integrated to zero
    assert np.max(np.abs(res["levels_B"])) < 1e-9


# ---------------------------------------------------------------------------
# PC-03 -- independent saturation and LCL identity
# ---------------------------------------------------------------------------
def test_pc03_bolton_saturation_values():
    """PC-03: Bolton (1980) e_s at 0/20/30 C."""
    assert _es(0.0) == pytest.approx(6.112, abs=1e-9)
    assert _es(20.0) == pytest.approx(23.37, abs=0.05)
    assert _es(30.0) == pytest.approx(42.43, abs=0.05)
    # the vectorised path used by the oracle must agree with the scalar one
    assert float(_es_arr(20.0)) == pytest.approx(23.37, abs=0.05)


def test_pc03_parcel_saturated_at_reported_lcl(sounding, output):
    """PC-03: RH of the lifted parcel at lcl_hpa is 100.0 % +/- 0.05 %."""
    p, t, td = sounding
    t0 = float(np.interp(math.log(_P0), np.log(p[::-1]), t[::-1]))
    td0 = float(np.interp(math.log(_P0), np.log(p[::-1]), td[::-1]))
    T0K = t0 + 273.15
    r0 = _mixing_ratio(_es(td0), _P0)

    p_lcl = output["lcl_hpa"]
    assert 100.0 <= p_lcl <= 1000.0

    t_lcl_c = T0K * (p_lcl / _P0) ** _KAPPA - 273.15     # dry adiabatic lift
    e_parcel = _vapour_pressure(r0, p_lcl)
    e_sat = _es(t_lcl_c)
    rh = 100.0 * e_parcel / e_sat
    assert rh == pytest.approx(100.0, abs=0.05), "parcel RH at LCL = %r %%" % rh


# ---------------------------------------------------------------------------
# PC-04 -- loaded-gun EML cap recovery (anti truncation gate)
# ---------------------------------------------------------------------------
def test_pc04_layer_structure_is_recovered(output, oracle):
    """PC-04: shallow pocket, EML cap, deep free convection, correct levels."""
    layers = oracle["layers"]

    # 1) shallow positive pocket around 909-835 hPa
    assert "first_lfc_hpa" in layers, "no -/+ crossing found below the cap"
    first_lfc = layers["first_lfc_hpa"]
    pocket_top = layers["pocket_top_hpa"]
    assert 880.0 < first_lfc < 930.0, "shallow pocket base %r" % first_lfc
    assert pocket_top is not None, "shallow pocket is not closed"
    assert 820.0 < pocket_top < 850.0, "shallow pocket top %r" % pocket_top
    assert layers["pocket_pos_jkg"] > 0.0, "shallow pocket carries no CAPE"

    # 2) elevated mixed layer cap below the main LFC, |dE_cap| > 30 J/kg
    lfc = output["lfc_hpa"]
    assert 730.0 < lfc < 770.0, "main LFC %r is not above the EML cap" % lfc
    assert abs(layers["cap_neg_jkg"]) > 30.0, \
        "EML cap energy %r J/kg is too weak" % layers["cap_neg_jkg"]

    # 3) deep free convection above the cap, reaching an EL below 250 hPa
    el = output["el_hpa"]
    assert el < 250.0, "EL %r is not in the deep convective layer" % el
    assert layers["deep_pos_jkg"] > 0.0

    # 4) the headline numbers
    assert output["cape_jkg"] > 3500.0, "CAPE %r too small" % output["cape_jkg"]
    assert output["cin_jkg"] < -40.0, "CIN %r too weak" % output["cin_jkg"]


def test_pc04_cape_reaches_the_deep_layer(output, oracle):
    """PC-04: the solver must not stop at the shallow 835 hPa cap."""
    el = output["el_hpa"]
    lfc = output["lfc_hpa"]
    # the reported CAPE must contain the deep layer, not just the shallow pocket
    assert el < 250.0 and lfc < 800.0
    assert output["cape_jkg"] > oracle["layers"]["deep_pos_jkg"] * 0.9
    # and the reported CIN must contain the elevated EML cap
    assert output["cin_jkg"] <= oracle["layers"]["cap_neg_jkg"] * 1.05 + 1e-6
    assert output["cin_jkg"] <= oracle["layers"]["surface_neg_jkg"] * 1.05


# ---------------------------------------------------------------------------
# PC-05 -- virtual temperature effect and grid convergence
# ---------------------------------------------------------------------------
def test_pc05_virtual_temperature_increases_cape(sounding, output):
    """PC-05: CAPE with T_v exceeds dry-bulb CAPE by more than 50 J/kg."""
    p, t, td = sounding
    tv = _oracle(p, t, td, dp=0.1, virtual=True)
    tdry = _oracle(p, t, td, dp=0.1, virtual=False)

    assert tv["cape_jkg"] > tdry["cape_jkg"] + 50.0, \
        "CAPE_Tv %r is not > CAPE_T %r + 50" % (tv["cape_jkg"], tdry["cape_jkg"])
    # the reported CAPE is the virtual-temperature one
    assert output["cape_jkg"] == pytest.approx(tv["cape_jkg"], rel=5e-3, abs=1.0)

    # secondary: the solver's own dry-bulb mode must agree with the oracle
    solver_dry = solve.analyse(p, t, td, dp=0.5, use_virtual_temperature=False)
    assert solver_dry["cape_jkg"] == pytest.approx(tdry["cape_jkg"], rel=5e-3, abs=1.0)
    assert solver_dry["cape_jkg"] < output["cape_jkg"]


def test_pc05_grid_convergence(sounding):
    """PC-05: halving the grid spacing (0.5 -> 0.25 hPa) changes CAPE/CIN < 0.1 %."""
    p, t, td = sounding
    coarse = solve.analyse(p, t, td, dp=0.5)
    fine = solve.analyse(p, t, td, dp=0.25)

    d_cape = abs(fine["cape_jkg"] - coarse["cape_jkg"]) / abs(coarse["cape_jkg"])
    d_cin = abs(fine["cin_jkg"] - coarse["cin_jkg"]) / abs(coarse["cin_jkg"])
    assert d_cape < 1e-3, "CAPE changed by %.4f %% on grid refinement" % (100 * d_cape)
    assert d_cin < 1e-3, "CIN changed by %.4f %% on grid refinement" % (100 * d_cin)

    # A-02/A-03: the production grid really is the fine one (<= 0.5 hPa)
    assert solve.GRID_DP <= 0.5, "default grid spacing %r exceeds 0.5 hPa" % solve.GRID_DP
    spacing = np.abs(np.diff(coarse["levels_p"]))
    assert spacing.max() <= 0.5 + 1e-9, "level spacing %r exceeds 0.5 hPa" % spacing.max()


def test_solver_is_pure_numpy():
    """The solver must not depend on scipy (SPEC.md: pure NumPy, no scipy)."""
    import re

    with open(os.path.join(HERE, "physgate_solve.py")) as fh:
        source = fh.read()
    imports = re.findall(r"^\s*(?:import|from)\s+([A-Za-z_][\w.]*)", source, re.M)
    assert "scipy" not in imports, "solve.py imports scipy"
    assert "numpy" in imports, "solve.py does not import numpy"
    assert not hasattr(solve, "scipy"), "solve.py exposes a scipy reference"
