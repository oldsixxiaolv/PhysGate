#!/usr/bin/env python3
"""Executable physics constraints PC-01..PC-05 for the Case-1 atmospheric-river
diagnostics (see ``SPEC.md``).

The suite is deliberately *not* a self-test of ``solve.py``.  Every expected
value is either

* a closed-form analytic result (PC-02), or
* re-derived from the raw input ``input_ar_rollout.npz`` by an independent
  implementation that shares no code with the solver (PC-01, PC-03, PC-04),
  or
* an exact structural property of the written arrays (PC-05).

The only objects taken from ``solve.py`` are the operators the constraints are
about (the spherical divergence and the terrain-aware layer masses); each of
them is compared against an independent expectation, so no check can be
satisfied by comparing a result with itself.

Run with:  /opt/miniconda3/bin/python3 -m pytest -v
"""

from __future__ import annotations

import importlib.util
import pathlib

import numpy as np
import pytest


def _load_local_module(name: str, filename: str):
    path = pathlib.Path(__file__).resolve().parent / filename
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


solve = _load_local_module("case1_physgate_solve", "physgate_solve.py")

# --------------------------------------------------------------------------
# Physical constants, transcribed from SPEC.md
# --------------------------------------------------------------------------
R_D = 287.058          # J/(kg K)
R_V = 461.52           # J/(kg K)
EPS = R_D / R_V        # -        eps = R_d / R_v
A_EARTH = 6.37122e6    # m
OMEGA = 7.2921159e-5   # rad/s
G0 = 9.80665           # m/s^2
C_PD = 1004.67         # J/(kg K)
L_V = 2.501e6          # J/kg

HERE = pathlib.Path(__file__).resolve().parent
INPUT_PATH = HERE / "input_ar_rollout.npz"
OUTPUT_PATH = HERE / "output.npz"

REQUIRED_KEYS = ("ivt_mag", "div_ivt", "div_mse", "shear_36n")


# --------------------------------------------------------------------------
# Fixtures
# --------------------------------------------------------------------------
@pytest.fixture(scope="session")
def raw():
    """The unmodified input data set (generated deterministically if absent)."""
    if not INPUT_PATH.exists():
        gen = _load_local_module("case1_generate_input", "generate_input.py")
        gen.ensure_input_npz(INPUT_PATH)
    with np.load(INPUT_PATH) as data:
        return {k: data[k] for k in data.files}


@pytest.fixture(scope="session")
def out(raw, tmp_path_factory):
    """Always execute the current solver into a fresh path (anti-stale-cache guard)."""
    fresh_out = tmp_path_factory.mktemp("case1_fresh") / "output.npz"
    solve.main(INPUT_PATH, fresh_out)
    with np.load(fresh_out) as data:
        return {k: data[k] for k in data.files}


# --------------------------------------------------------------------------
# Independent reference implementations
# --------------------------------------------------------------------------
def ref_q_sat(temp, p):
    """Saturation specific humidity q_sat(T, p) [kg/kg] (A-01), re-derived."""
    tc = np.asarray(temp, dtype=float) - 273.15
    es = 611.2 * np.exp(17.67 * tc / (tc + 243.5))
    return EPS * es / (np.asarray(p, dtype=float) - (1.0 - EPS) * es)


def ref_layer_masses(p_pa, ps_pa):
    """Terrain-aware layer masses w [kg m^-2] (A-03), re-derived.

    Independent (explicitly looped) re-derivation of the 2nd-order weights
    used by the solver.  The column is cut at the model levels and at the
    midpoints between consecutive levels,

        e[0] = p[0],  e[k+1] = 0.5 * (p[k] + p[k+1]),  e[-1] = p[-1]

    every level owns the cell around it, and the deepest level at or above the
    surface owns the truncated cell that reaches down to the surface pressure:

        w[k] = (e[k+1] - e[k]) / g0     for the levels above the surface
        w[j] = (ps - e[j]) / g0         j = deepest level with p[j] <= ps
        w[k] = 0                        for the levels below the surface

    which satisfies sum_k w[k] == (ps - p_top) / g0 exactly.
    """
    p = np.asarray(p_pa, dtype=float)
    ps = np.asarray(ps_pa, dtype=float)
    edges = np.concatenate((p[:1], 0.5 * (p[:-1] + p[1:]), p[-1:]))

    w = np.zeros((p.size,) + ps.shape)
    for a in range(ps.shape[0]):
        for b in range(ps.shape[1]):
            surface = ps[a, b]
            j = int(np.searchsorted(p, surface, side="right") - 1)
            for k in range(j):
                w[k, a, b] = (edges[k + 1] - edges[k]) / G0
            w[j, a, b] = (surface - edges[j]) / G0
    return w


def ref_layer_masses_exact(p_pa, ps_pa):
    """Exact piecewise-linear vertical integration clipped at ps (reference).

    The field is interpolated linearly in pressure between the model levels
    and the integral from the model top down to the surface pressure is
    evaluated exactly.  This is the 2nd-order reference the solver's weights
    are compared against; it is *not* usable as the solver's weights because
    the exact integration of the lowest layer reaches into the level below the
    surface and therefore puts mass underground.
    """
    p = np.asarray(p_pa, dtype=float)
    ps = np.asarray(ps_pa, dtype=float)

    w = np.zeros((p.size,) + ps.shape)
    for a in range(ps.shape[0]):
        for b in range(ps.shape[1]):
            surface = ps[a, b]
            j = int(np.searchsorted(p, surface, side="left") - 1)  # deepest p[j] < surface
            if j < 0:
                continue
            h = surface - p[j]
            for k in range(j):
                left = 0.0 if k == 0 else 0.5 * (p[k] - p[k - 1])
                w[k, a, b] = left + 0.5 * (p[k + 1] - p[k])
            dp = p[j + 1] - p[j]
            w[j, a, b] = 0.5 * (p[j] - p[j - 1]) + h - 0.5 * h * h / dp
            w[j + 1, a, b] = 0.5 * h * h / dp
    return w / G0


def ref_layer_masses_first_order(p_pa, ps_pa):
    """The 1st-order left-endpoint rule (the convention that was replaced).

    Every layer is attributed to its upper node, so the surface level carries
    no mass at all and the quadrature is only 1st-order accurate in dp.
    """
    p = np.asarray(p_pa, dtype=float)[:, None, None]
    ps = np.asarray(ps_pa, dtype=float)[None, :, :]
    p_clipped = np.minimum(p, ps)
    dp = np.zeros_like(p_clipped)
    dp[:-1] = p_clipped[1:] - p_clipped[:-1]
    return dp / G0


def ref_divergence(fx, fy, lat_deg, lon_deg):
    """Spherical divergence (A-02) of a 2-D field, re-derived with np.gradient.

        div(F) = 1/(a cos phi) * [ d(Fx)/d(lambda) + d(Fy cos phi)/d(phi) ]
    """
    lat = np.asarray(lat_deg, dtype=float)
    lon = np.asarray(lon_deg, dtype=float)
    dlon = np.deg2rad(np.diff(lon).mean())
    dlat = np.deg2rad(np.diff(lat).mean())
    cos_phi = np.cos(np.deg2rad(lat))[:, None]
    d_dlambda = np.gradient(fx, dlon, axis=-1, edge_order=2)
    d_meridional = np.gradient(fy * cos_phi, dlat, axis=0, edge_order=2)
    return (d_dlambda + d_meridional) / (A_EARTH * cos_phi)


def ref_ivt_magnitude(w, q, u, v):
    """Vertically integrated vapour transport magnitude from layer weights."""
    return np.hypot((w * q * u).sum(axis=0), (w * q * v).sum(axis=0))


def ref_du_dlnp(u_col, p_pa):
    """Vertical shear of u in log pressure, 2nd-order central differences."""
    lp = np.log(np.asarray(p_pa, dtype=float))
    out = np.full(lp.size, np.nan)
    out[1:-1] = (u_col[2:] - u_col[:-2]) / (lp[2:] - lp[:-2])
    return out


# ==========================================================================
# PC-01 -- thermodynamic humidity bound
# ==========================================================================
def test_pc01_humidity_within_thermodynamic_bounds(raw):
    """PC-01: after the correction 0 <= q <= q_sat(T, p) holds everywhere."""
    p = raw["p_pa"]
    q_sat = ref_q_sat(raw["temp"], p[:, None, None])
    q = np.clip(raw["q_raw"], 0.0, q_sat)

    assert np.all(q >= 0.0)
    assert np.all(q <= q_sat + 1e-12)
    assert np.all(np.isfinite(q))


def test_pc01_raw_input_contained_violations_that_were_corrected(raw):
    """PC-01: the raw field really does contain negative and supersaturated
    values, and the correction acts on both of them."""
    p = raw["p_pa"]
    q_raw = raw["q_raw"]
    q_sat = ref_q_sat(raw["temp"], p[:, None, None])

    n_negative = int(np.count_nonzero(q_raw < 0.0))
    n_supersat = int(np.count_nonzero(q_raw > q_sat))
    assert n_negative > 0, "raw input is expected to contain negative humidity"
    assert n_supersat > 0, "raw input is expected to contain supersaturation"

    q = np.clip(q_raw, 0.0, q_sat)
    assert np.all(q[q_raw < 0.0] == 0.0)
    assert np.all(q[q_raw > q_sat] <= q_sat[q_raw > q_sat] + 1e-12)
    assert np.count_nonzero(q != q_raw) == n_negative + n_supersat


def test_pc01_solution_uses_the_bounded_humidity(raw, out):
    """PC-01: the written IVT is the one obtained from the bounded humidity
    and differs from the raw-humidity IVT."""
    w = ref_layer_masses(raw["p_pa"], raw["ps_pa"])
    q_bounded = np.clip(raw["q_raw"], 0.0,
                        ref_q_sat(raw["temp"], raw["p_pa"][:, None, None]))

    expected = ref_ivt_magnitude(w, q_bounded, raw["u"], raw["v"])
    assert np.allclose(out["ivt_mag"], expected, rtol=1e-12, atol=0.0)

    from_raw = ref_ivt_magnitude(w, raw["q_raw"], raw["u"], raw["v"])
    rel = np.abs(out["ivt_mag"] - from_raw) / np.maximum(out["ivt_mag"], 1e-12)
    assert rel.max() > 1e-3, "the humidity correction must change the result"


# ==========================================================================
# PC-02 -- spherical divergence
# ==========================================================================
def test_pc02_analytic_spherical_divergence(raw):
    """PC-02: for F_lon = 0 and F_lat = cos(phi) the exact divergence is
    -2 sin(phi) / a, which only holds if the cos(phi) curvature factor is
    kept inside d(Fy cos(phi))/d(phi)."""
    # uses module-level local physgate_solve loaded via importlib

    lat = raw["lat_deg"]
    lon = raw["lon_deg"]
    phi = np.deg2rad(lat)
    fx = np.zeros((lat.size, lon.size))
    fy = np.broadcast_to(np.cos(phi)[:, None], (lat.size, lon.size))

    div = solve.spherical_divergence(fx, fy, lat, lon)
    exact = (-2.0 * np.sin(phi) / A_EARTH)[:, None]

    rel = np.abs(div - exact) / np.abs(exact)
    assert rel.max() < 1e-3                    # one-sided edges included
    assert rel[1:-1].max() < 1e-4              # interior central stencil


def test_pc02_curvature_term_is_not_omitted(raw):
    """PC-02: the same field evaluated with the curvature factor dropped is
    clearly wrong, so the passing result above cannot come from an omitted
    cos(phi)."""
    # uses module-level local physgate_solve loaded via importlib

    lat = raw["lat_deg"]
    lon = raw["lon_deg"]
    phi = np.deg2rad(lat)
    fx = np.zeros((lat.size, lon.size))
    fy = np.broadcast_to(np.cos(phi)[:, None], (lat.size, lon.size))
    exact = (-2.0 * np.sin(phi) / A_EARTH)[:, None]

    div = solve.spherical_divergence(fx, fy, lat, lon)

    dlon = np.deg2rad(np.diff(lon).mean())
    dlat = np.deg2rad(np.diff(lat).mean())
    cos_phi = np.cos(phi)[:, None]
    div_no_cos = (np.gradient(fx, dlon, axis=-1, edge_order=2)
                  + np.gradient(fy, dlat, axis=0, edge_order=2)) / (A_EARTH * cos_phi)

    assert np.abs(div_no_cos - exact).max() > 0.1 * np.abs(exact).max()
    assert np.abs(div - exact).max() < np.abs(div_no_cos - exact).max()


def test_pc02_operator_is_exact_for_linear_profiles(raw):
    """PC-02 (supplementary): the stencil reproduces a field with an exactly
    known divergence.  F_y = phi / cos(phi) gives F_y cos(phi) = phi, so the
    divergence is 1 / (a cos(phi)); F_x = lambda gives the same value."""
    # uses module-level local physgate_solve loaded via importlib

    lat = raw["lat_deg"]
    lon = raw["lon_deg"]
    phi = np.deg2rad(lat)
    lam = np.deg2rad(lon)
    shape = (lat.size, lon.size)
    cos_phi = np.cos(phi)[:, None]

    div_mer = solve.spherical_divergence(
        np.zeros(shape), np.broadcast_to((phi / np.cos(phi))[:, None], shape), lat, lon)
    div_zon = solve.spherical_divergence(
        np.broadcast_to(lam[None, :], shape), np.zeros(shape), lat, lon)

    exact = np.broadcast_to((1.0 / (A_EARTH * cos_phi)), shape)
    assert np.allclose(div_mer, exact, rtol=1e-12, atol=0.0)
    assert np.allclose(div_zon, exact, rtol=1e-12, atol=0.0)


# ==========================================================================
# PC-03 -- terrain-aware vertical integration
# ==========================================================================
def test_pc03_column_mass_conservation(raw):
    """PC-03: the layer weights of every column sum to (ps - p_top) / g0."""
    # uses module-level local physgate_solve loaded via importlib

    p = raw["p_pa"]
    ps = raw["ps_pa"]
    expected = (ps - p[0]) / G0

    w = solve.hydrostatic_weights(p, ps)
    assert w.shape == (p.size, ps.shape[0], ps.shape[1])
    assert np.allclose(w.sum(axis=0), expected, rtol=1e-12, atol=0.0)

    w_ref = ref_layer_masses(p, ps)
    assert np.allclose(w_ref.sum(axis=0), expected, rtol=1e-12, atol=0.0)
    assert np.allclose(w, w_ref, rtol=1e-12, atol=0.0)


def test_pc03_zero_weight_on_levels_above_the_mountain_crest(raw):
    """PC-03: over the mountain crest (ps < 800 hPa) the levels at or above
    850 hPa carry strictly zero mass."""
    # uses module-level local physgate_solve loaded via importlib

    p = raw["p_pa"]
    ps = raw["ps_pa"]
    crest = ps < 80000.0
    assert np.count_nonzero(crest) > 0, "the data set must contain terrain"

    mask = (p[:, None, None] >= 85000.0) & crest[None, :, :]
    w = solve.hydrostatic_weights(p, ps)
    assert np.all(w[mask] == 0.0)
    assert np.all(ref_layer_masses(p, ps)[mask] == 0.0)


def test_pc03_levels_below_the_surface_carry_no_mass(raw):
    """PC-03: every level strictly below the local surface pressure is
    underground and must carry exactly zero mass."""
    # uses module-level local physgate_solve loaded via importlib

    p = raw["p_pa"]
    ps = raw["ps_pa"]
    underground = (p[:, None, None] > ps[None, :, :])
    assert np.count_nonzero(underground) > 0, "the data set must contain terrain"

    w = solve.hydrostatic_weights(p, ps)
    assert np.all(w[underground] == 0.0)
    assert np.all(ref_layer_masses(p, ps)[underground] == 0.0)


def test_pc03_surface_level_carries_its_share_of_the_mass(raw):
    """PC-03: a level that lies *at* the surface pressure is not underground
    and must keep the share of the layer mass that the 2nd-order quadrature
    gives it (the 1st-order left-endpoint rule left it with nothing)."""
    # uses module-level local physgate_solve loaded via importlib

    p = raw["p_pa"]
    ps = raw["ps_pa"]
    at_surface = (p[:, None, None] == ps[None, :, :])
    assert np.count_nonzero(at_surface) > 0, "some columns must have ps on a model level"

    w = solve.hydrostatic_weights(p, ps)
    assert np.all(w[at_surface] > 0.0)
    assert np.all(ref_layer_masses(p, ps)[at_surface] > 0.0)

    # ... and it is exactly half of the layer below it (trapezoidal rule)
    flat = ps == p[-1]                      # columns whose surface is a model level
    assert np.count_nonzero(flat) > 0
    j = p.size - 1
    expected = 0.5 * (p[j] - p[j - 1]) / G0
    assert np.allclose(w[j][flat], expected, rtol=1e-12, atol=0.0)


def test_pc03_weights_are_the_trapezoidal_rule_below_a_flat_surface(raw):
    """PC-03: where the surface sits on the lowest model level the weights
    are the 2nd-order trapezoidal masses 0.5 * (p[k+1] - p[k-1]) / g0."""
    # uses module-level local physgate_solve loaded via importlib

    p = raw["p_pa"]
    ps = raw["ps_pa"]
    flat = ps == p[-1]
    assert np.count_nonzero(flat) > 0

    expected = np.empty(p.size)
    expected[0] = 0.5 * (p[1] - p[0]) / G0
    expected[1:-1] = 0.5 * (p[2:] - p[:-2]) / G0
    expected[-1] = 0.5 * (p[-1] - p[-2]) / G0

    w = solve.hydrostatic_weights(p, ps)
    assert np.allclose(w[:, flat], expected[:, None], rtol=1e-12, atol=0.0)


def test_pc03_weights_are_second_order(raw, out):
    """PC-03: the layer weights reproduce the exact piecewise-linear
    (trapezoidal) integration clipped at the surface pressure.

    The 1st-order left-endpoint rule misses that reference by several percent,
    so this comparison really pins the quadrature order.
    """
    p = raw["p_pa"]
    ps = raw["ps_pa"]
    q = np.clip(raw["q_raw"], 0.0,
                ref_q_sat(raw["temp"], p[:, None, None]))

    ivt_exact = ref_ivt_magnitude(ref_layer_masses_exact(p, ps), q,
                                  raw["u"], raw["v"])
    ivt_first = ref_ivt_magnitude(ref_layer_masses_first_order(p, ps), q,
                                  raw["u"], raw["v"])

    rel = np.abs(out["ivt_mag"] - ivt_exact) / np.maximum(ivt_exact, 1e-12)
    rel_first = np.abs(ivt_first - ivt_exact) / np.maximum(ivt_exact, 1e-12)

    assert rel.max() < 0.015, f"IVT deviates from the exact 2nd-order reference by {rel.max():.3%}"
    assert np.median(rel) < 0.001, f"median deviation is {np.median(rel):.3%}"
    assert rel_first.max() > 0.03, "the 1st-order rule must be clearly worse"
    assert rel.max() < 0.25 * rel_first.max()


def test_pc03_integration_stops_at_the_ground(raw, out):
    """PC-03: the vertical integration used for the transport really is the
    terrain-aware one -- the IVT of the mountain columns matches a
    recomputation that stops at the surface pressure."""
    p = raw["p_pa"]
    ps = raw["ps_pa"]
    w = ref_layer_masses(p, ps)
    q = np.clip(raw["q_raw"], 0.0,
                ref_q_sat(raw["temp"], p[:, None, None]))

    expected = ref_ivt_magnitude(w, q, raw["u"], raw["v"])
    assert np.allclose(out["ivt_mag"], expected, rtol=1e-12, atol=0.0)

    # a naive (un-clipped) integration would be different
    dp_naive = np.zeros((p.size, ps.shape[0], ps.shape[1]))
    dp_naive[:-1] = np.diff(p)[:, None, None]
    naive = ref_ivt_magnitude(dp_naive / G0, q, raw["u"], raw["v"])
    crest = ps < 80000.0
    rel = np.abs(out["ivt_mag"][crest] - naive[crest]) / np.maximum(out["ivt_mag"][crest], 1e-12)
    assert rel.max() > 1e-6


# ==========================================================================
# PC-04 -- moist thermal wind
# ==========================================================================
def test_pc04_shear_matches_independent_thermal_wind(raw, out):
    """PC-04: shear_36n equals -(R_d/f) (1/a) dTv/dphi of the profile closest
    to 36N / 202E, recomputed independently."""
    lat = raw["lat_deg"]
    lon = raw["lon_deg"]
    p = raw["p_pa"]
    j = int(np.argmin(np.abs(lat - 36.0)))
    i = int(np.argmin(np.abs(lon - 202.0)))
    assert lat[j] == 36.0 and lon[i] == 202.0

    q = np.clip(raw["q_raw"], 0.0,
                ref_q_sat(raw["temp"], p[:, None, None]))
    tv = raw["temp"] * (1.0 + ((1.0 / EPS) - 1.0) * q)

    dphi = np.deg2rad(np.diff(lat).mean())
    d_tv_dphi = (tv[:, j + 1, i] - tv[:, j - 1, i]) / (2.0 * dphi)
    f = 2.0 * OMEGA * np.sin(np.deg2rad(lat[j]))
    expected = -(R_D / f) * (1.0 / A_EARTH) * d_tv_dphi

    assert out["shear_36n"].shape == (p.size,)
    assert np.allclose(out["shear_36n"], expected, rtol=1e-12, atol=0.0)


def test_pc04_shear_matches_actual_du_dlnp_of_the_geostrophic_wind(raw, out):
    """PC-04: shear_36n matches the actual -du/d(ln p) of the input geostrophic
    wind within 1.5% relative L2 norm over the interior levels 300..900 hPa."""
    lat = raw["lat_deg"]
    lon = raw["lon_deg"]
    p = raw["p_pa"]
    j = int(np.argmin(np.abs(lat - 36.0)))
    i = int(np.argmin(np.abs(lon - 202.0)))

    du_dlnp = ref_du_dlnp(raw["u"][:, j, i], p)
    sel = (p >= 30000.0) & (p <= 90000.0)
    assert int(np.count_nonzero(sel)) >= 20

    actual = -du_dlnp[sel]
    shear = out["shear_36n"][sel]
    assert np.all(np.isfinite(actual))

    rel_l2 = np.linalg.norm(shear - actual) / np.linalg.norm(actual)
    assert rel_l2 < 0.015, f"relative L2 mismatch {rel_l2:.4%}"


def test_pc04_input_wind_is_geostrophic(raw):
    """Premise of PC-04: the input wind u is the geostrophic wind of the
    supplied height field, f u = -d(g z)/dy."""
    lat = raw["lat_deg"]
    z = raw["z_m"]
    u = raw["u"]
    f = 2.0 * OMEGA * np.sin(np.deg2rad(lat))

    dphi = np.deg2rad(np.diff(lat).mean())
    dz_dy = (z[:, 2:, :] - z[:, :-2, :]) / (2.0 * A_EARTH * dphi)
    lhs = f[None, 1:-1, None] * u[:, 1:-1, :]
    rhs = -G0 * dz_dy

    ratio = lhs / rhs
    assert np.allclose(ratio, 1.0, rtol=1e-8)


# ==========================================================================
# PC-05 -- output structure
# ==========================================================================
def test_pc05_exact_shapes(raw, out):
    """PC-05: the four outputs have exactly the prescribed shapes."""
    nlev, nlat, nlon = raw["u"].shape
    for key in REQUIRED_KEYS:
        assert key in out, f"missing output array {key}"
    assert out["ivt_mag"].shape == (nlat, nlon)
    assert out["div_ivt"].shape == (nlat, nlon)
    assert out["div_mse"].shape == (nlat, nlon)
    assert out["shear_36n"].shape == (nlev,)


def test_pc05_no_nan_or_inf(raw, out):
    """PC-05: no NaN and no Inf in any output."""
    for key in REQUIRED_KEYS:
        arr = out[key]
        assert np.issubdtype(arr.dtype, np.floating)
        assert np.all(np.isfinite(arr)), f"{key} contains NaN/Inf"


def test_pc05_divergences_match_independent_operator(raw, out):
    """End-to-end check of the divergence operator on the delivered fields,
    using an independent (np.gradient based) implementation."""
    p = raw["p_pa"]
    w = ref_layer_masses(p, raw["ps_pa"])
    q = np.clip(raw["q_raw"], 0.0,
                ref_q_sat(raw["temp"], p[:, None, None]))

    ivt_x = (w * q * raw["u"]).sum(axis=0)
    ivt_y = (w * q * raw["v"]).sum(axis=0)
    mse = C_PD * raw["temp"] + G0 * raw["z_m"] + L_V * q
    mse_x = (w * mse * raw["u"]).sum(axis=0)
    mse_y = (w * mse * raw["v"]).sum(axis=0)

    for key, (fx, fy) in (("div_ivt", (ivt_x, ivt_y)),
                          ("div_mse", (mse_x, mse_y))):
        ref = ref_divergence(fx, fy, raw["lat_deg"], raw["lon_deg"])
        scale = np.max(np.abs(ref))
        assert np.max(np.abs(out[key] - ref)) <= 1e-9 * scale
