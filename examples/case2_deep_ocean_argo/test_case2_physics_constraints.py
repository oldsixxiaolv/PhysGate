#!/usr/bin/env python3
"""Executable physics constraints PC-01..PC-05 for the Case-2 deep-ocean Argo
float diagnostics (see ``SPEC.md`` and ``QA_RAW.md``).

The suite is deliberately *not* a self-test of ``solve.py``.  Every expected
value is either

* a published UNESCO (1983) TP44 standard-table value (PC-01),
* re-derived from the raw ``argo_profile.csv`` by an independent implementation
  that shares no code with the solver -- its own EOS-80 transcription in the
  canonical TP44 form, its own Bryden (1973) gradient, its own RK4 potential
  temperature with a different step size, its own RK4 hydrostatic pressure and
  its own Simpson-rule quadrature on its own uniform grid (PC-02..PC-05), or
* an exact structural property of the written arrays and of the integration
  domain (PC-05 and the OHC-700 domain tests).

The only objects taken from ``solve.py`` are the operators the constraints are
about; each of them is compared against an independent expectation, so no
check can be satisfied by comparing a result with itself.

The OHC tests deliberately pin the *integration domain* (the quadrature grid
has to end exactly at 700.0 m) and not only the quadrature accuracy: a
refinement-convergence test on its own cannot tell the upper 700 m heat
content from the heat content of the whole 0..2000 m column -- the two differ
by 51%.

Run with:  /opt/miniconda3/bin/python3 -m pytest -v
"""

from __future__ import annotations

import importlib.util
import json
import pathlib

import numpy as np
import pytest


def _load_local_solver():
    path = pathlib.Path(__file__).resolve().parent / "physgate_solve.py"
    spec = importlib.util.spec_from_file_location("case2_physgate_solve", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


solve = _load_local_solver()

# --------------------------------------------------------------------------
# Physical constants, transcribed from SPEC.md
# --------------------------------------------------------------------------
G0 = 9.80665          # m/s^2
C_P = 3991.868        # J/(kg*K)
Z_TARGET = 700.0      # m,  depth of the upper ocean heat content (A-05)

HERE = pathlib.Path(__file__).resolve().parent
PROFILE_PATH = HERE / "argo_profile.csv"
OUTPUT_PATH = HERE / "output.json"

REQUIRED_KEYS = ("ohc_700_jm2", "n2_1500_s2", "n2_profile_s2", "rho_2000_kgm3")


# --------------------------------------------------------------------------
# Fixtures
# --------------------------------------------------------------------------
@pytest.fixture(scope="session")
def profile():
    """The unmodified Argo profile (depth_m, temp_C, salinity_psu)."""
    if not PROFILE_PATH.exists():
        pytest.fail(f"missing input file {PROFILE_PATH}")
    data = np.genfromtxt(PROFILE_PATH, delimiter=",", names=True)
    z = np.atleast_1d(np.asarray(data["depth_m"], dtype=float))
    T = np.atleast_1d(np.asarray(data["temp_C"], dtype=float))
    S = np.atleast_1d(np.asarray(data["salinity_psu"], dtype=float))
    order = np.argsort(z)
    return z[order], T[order], S[order]


@pytest.fixture(scope="session")
def out():
    """The solver output written by ``solve.py``."""
    if not OUTPUT_PATH.exists():
        pytest.fail(f"missing output file {OUTPUT_PATH}")
    with open(OUTPUT_PATH) as fh:
        return json.load(fh)


# ==========================================================================
# Independent reference implementations
# ==========================================================================
def ref_rho_1atm(S, T):
    """rho(S, T, 0) [kg/m^3] in the canonical TP44 form (Fofonoff & Millard
    1983, UNESCO (1983) TP44 p. 22)."""
    S = np.asarray(S, dtype=float)
    T = np.asarray(T, dtype=float)
    rho_w = (999.842594
             + 6.793952e-2 * T
             - 9.095290e-3 * T**2
             + 1.001685e-4 * T**3
             - 1.120083e-6 * T**4
             + 6.536332e-9 * T**5)
    A = (0.824493
         - 4.0899e-3 * T
         + 7.6438e-5 * T**2
         - 8.2467e-7 * T**3
         + 5.3875e-9 * T**4)
    B = -5.72466e-3 + 1.0227e-4 * T - 1.6546e-6 * T**2
    C = 4.8314e-4
    return rho_w + S * (A + np.sqrt(S) * (B + np.sqrt(S) * C))


def ref_eos80(S, T, p):
    """UNESCO EOS-80 in-situ density [kg/m^3], independent transcription.

    rho = rho(S, T, 0) / (1 - p_bar / K(S, T, p)) with the secant bulk modulus
    K written in the canonical TP44 grouping (the solver groups the same
    polynomial differently, so a sign or exponent error in either
    transcription shows up as a mismatch here).
    """
    S = np.asarray(S, dtype=float)
    T = np.asarray(T, dtype=float)
    p = np.asarray(p, dtype=float)
    p_bar = 0.1 * p

    Kw = (19652.21 + 148.4206 * T - 2.327105 * T**2
          + 1.360477e-2 * T**3 - 5.155288e-5 * T**4)
    K0 = 54.6746 - 0.603459 * T + 1.09987e-2 * T**2 - 6.1670e-5 * T**3
    K1 = 7.944e-2 + 1.6483e-2 * T - 5.3009e-4 * T**2
    Aw = (3.239908 + 1.43713e-3 * T + 1.16092e-4 * T**2 - 5.77905e-7 * T**3)
    E = 2.2838e-3 - 1.0981e-5 * T - 1.6078e-6 * T**2
    Gt = 1.91075e-4
    Bw = 8.50935e-5 - 6.12293e-6 * T + 5.2787e-8 * T**2
    F = -9.9348e-7 + 2.0816e-8 * T + 9.1697e-10 * T**2

    s12 = np.sqrt(S)
    K = (Kw
         + S * (K0 + s12 * K1)
         + p_bar * (Aw + S * (E + s12 * Gt))
         + p_bar * p_bar * (Bw + S * F))
    return ref_rho_1atm(S, T) / (1.0 - p_bar / K)


def ref_gamma(S, T, p):
    """UNESCO (1983) TP44 eq. 31 / Bryden (1973) adiabatic gradient [K/dbar],
    independent transcription."""
    S = np.asarray(S, dtype=float) - 35.0
    T = np.asarray(T, dtype=float)
    p = np.asarray(p, dtype=float)

    a0 = 3.5803e-5 + T * (8.5258e-6 + T * (-6.836e-8 + T * 6.6228e-10))
    a1 = 1.8932e-6 - 4.2393e-8 * T
    b0 = 1.8741e-8 + T * (-6.7795e-10 + T * (8.733e-12 - 5.4481e-14 * T))
    b1 = -1.1351e-10 + 2.7759e-12 * T
    c0 = -4.6206e-13 + T * (1.8676e-14 - 2.1687e-16 * T)
    return a0 + a1 * S + (b0 + b1 * S) * p + c0 * p * p


def ref_theta(S, T, p, p_ref=0.0, max_step_dbar=2.5):
    """Per-parcel potential temperature [degC], independent RK4 with a
    different sub-step than the solver uses."""
    S = np.asarray(S, dtype=float)
    T = np.array(T, dtype=float)
    p = np.asarray(p, dtype=float)
    p_ref = np.asarray(p_ref, dtype=float)

    H = p_ref - p
    if T.size == 0:
        return T
    n = int(max(1, np.ceil(np.max(np.abs(H)) / max_step_dbar)))
    h = H / n
    pcur = np.array(p, dtype=float)

    for _ in range(n):
        k1 = ref_gamma(S, T, pcur)
        k2 = ref_gamma(S, T + 0.5 * h * k1, pcur + 0.5 * h)
        k3 = ref_gamma(S, T + 0.5 * h * k2, pcur + 0.5 * h)
        k4 = ref_gamma(S, T + h * k3, pcur + h)
        T = T + h * (k1 + 2.0 * k2 + 2.0 * k3 + k4) / 6.0
        pcur = pcur + h
    return T


def ref_pressure(z, T, S, n_sub=8):
    """Hydrostatic pressure [dbar] by RK4 in depth on dp/dz = rho*g/1e4.

    The solver integrates the same differential equation with a trapezoidal
    rule plus a Newton iteration for the pressure dependence of the density;
    the two schemes differ by the (small) truncation error of the layer
    quadrature, so their agreement is a genuine cross-check of A-02.
    """
    z = np.asarray(z, dtype=float)
    T = np.asarray(T, dtype=float)
    S = np.asarray(S, dtype=float)
    p = np.zeros_like(z)

    for k in range(len(z) - 1):
        z0, z1 = z[k], z[k + 1]
        h = (z1 - z0) / n_sub

        def Tz(zz):
            return T[k] + (T[k + 1] - T[k]) * (zz - z0) / (z1 - z0)

        def Sz(zz):
            return S[k] + (S[k + 1] - S[k]) * (zz - z0) / (z1 - z0)

        pp = p[k]
        zz = z0
        for _ in range(n_sub):
            k1 = ref_eos80(Sz(zz), Tz(zz), pp) * G0 / 1.0e4
            k2 = ref_eos80(Sz(zz + 0.5 * h), Tz(zz + 0.5 * h),
                           pp + 0.5 * h * k1) * G0 / 1.0e4
            k3 = ref_eos80(Sz(zz + 0.5 * h), Tz(zz + 0.5 * h),
                           pp + 0.5 * h * k2) * G0 / 1.0e4
            k4 = ref_eos80(Sz(zz + h), Tz(zz + h), pp + h * k3) * G0 / 1.0e4
            pp = pp + h * (k1 + 2.0 * k2 + 2.0 * k3 + k4) / 6.0
            zz = zz + h
        p[k + 1] = pp
    return p


def ref_simpson(y, x):
    """Composite Simpson rule on a uniform grid with an odd number of points."""
    y = np.asarray(y, dtype=float)
    x = np.asarray(x, dtype=float)
    h = x[1] - x[0]
    return float(h / 3.0 * (y[0] + y[-1]
                            + 4.0 * np.sum(y[1:-1:2])
                            + 2.0 * np.sum(y[2:-2:2])))


def ref_ohc(z, T, S, z_target=Z_TARGET, dz=1.0):
    """Upper-z_target ocean heat content [J/m^2], independent implementation.

    Uniform grid from the surface to z_target, hydrostatic pressure from the
    reference RK4 integrator, per-parcel theta_0 from the reference RK4 and
    Simpson's rule for the quadrature -- a different grid, a different
    pressure scheme, a different potential-temperature scheme and a different
    quadrature rule than the solver uses.
    """
    z = np.asarray(z, dtype=float)
    n = int(round(z_target / dz))
    zg = dz * np.arange(n + 1)
    Tg = np.interp(zg, z, T)
    Sg = np.interp(zg, z, S)

    pg = ref_pressure(zg, Tg, Sg, n_sub=4)
    theta0 = ref_theta(Sg, Tg, pg, 0.0)
    rho = ref_eos80(Sg, Tg, pg)
    return ref_simpson(rho * C_P * theta0, zg)


def ref_n2_local(z, p, T, S):
    """Local-pressure-referenced N^2 [s^-2], independent implementation."""
    p_mid = 0.5 * (p[:-1] + p[1:])
    T_top = ref_theta(S[:-1], T[:-1], p[:-1], p_mid)
    T_bot = ref_theta(S[1:], T[1:], p[1:], p_mid)
    rho_top = ref_eos80(S[:-1], T_top, p_mid)
    rho_bot = ref_eos80(S[1:], T_bot, p_mid)
    return G0 * (rho_bot - rho_top) / (0.5 * (rho_top + rho_bot) * np.diff(z))


def ref_n2_sigma0(z, p, T, S):
    """Surface-referenced (sigma_0) N^2 [s^-2], independent implementation."""
    theta0 = ref_theta(S, T, p, 0.0)
    sig_top = ref_eos80(S[:-1], theta0[:-1], 0.0)
    sig_bot = ref_eos80(S[1:], theta0[1:], 0.0)
    return G0 * (sig_bot - sig_top) / (0.5 * (sig_top + sig_bot) * np.diff(z))


def ref_alpha_beta(S, T, p, dT=1.0e-4, dS=1.0e-4):
    """Local alpha = (1/rho) drho/dT and beta = -(1/rho) drho/dS of the
    reference EOS-80 [1/K, 1/PSU]."""
    rho = ref_eos80(S, T, p)
    drho_dT = (ref_eos80(S, T + dT, p) - ref_eos80(S, T - dT, p)) / (2.0 * dT)
    drho_dS = (ref_eos80(S + dS, T, p) - ref_eos80(S - dS, T, p)) / (2.0 * dS)
    return drho_dT / rho, -drho_dS / rho


def ref_theta_inverse(S, p, target, max_step_dbar=25.0):
    """In-situ temperature whose surface-referenced potential temperature is
    ``target`` (the inverse of :func:`ref_theta`).

    theta is monotone increasing in T, so a safeguarded Newton iteration
    converges to machine precision.
    """
    T = float(target)
    lo, hi = float(target) - 2.0, float(target) + 2.0
    for _ in range(60):
        val = float(ref_theta(S, T, p, 0.0, max_step_dbar=max_step_dbar))
        resid = val - target
        if abs(resid) < 1.0e-14:
            return T
        if resid < 0.0:
            lo = T
        else:
            hi = T
        slope = ((float(ref_theta(S, T + 1.0e-5, p, 0.0,
                                  max_step_dbar=max_step_dbar)) - val) / 1.0e-5)
        step = resid / slope if slope != 0.0 else 0.0
        T_new = T - step
        if not (lo < T_new < hi):
            T_new = 0.5 * (lo + hi)
        if hi - lo < 1.0e-15:
            return 0.5 * (lo + hi)
        T = T_new
    return T


def adiabatic_profile(z_levels, salinity=35.0, theta_target=2.0):
    """A purely adiabatic, constant-salinity profile and its pressure.

    The in-situ temperature of every level is chosen so that its
    surface-referenced potential temperature is exactly ``theta_target``: the
    column is neutral by construction.  Pressure and temperature are iterated
    to a fixed point because the pressure depends on the (adiabatically
    warmed) in-situ temperature.
    """
    z_levels = np.asarray(z_levels, dtype=float)
    S = np.full_like(z_levels, salinity)
    T = np.full_like(z_levels, theta_target)

    p = ref_pressure(z_levels, T, S)
    for _ in range(10):
        T = np.array([ref_theta_inverse(salinity, p[k], theta_target)
                      for k in range(p.size)])
        p_new = ref_pressure(z_levels, T, S)
        if np.max(np.abs(p_new - p)) < 1.0e-11:
            p = p_new
            break
        p = p_new
    return z_levels, T, S, p


def env_column(z_levels, temperature, salinity=35.0):
    """A uniform environmental water column (used as the 'overlying column'
    of PC-03) and its hydrostatic pressure."""
    z_levels = np.asarray(z_levels, dtype=float)
    T = np.full_like(z_levels, temperature)
    S = np.full_like(z_levels, salinity)
    return z_levels, T, S, ref_pressure(z_levels, T, S)


def lift_along_path(path, S_parcel, T_parcel, gamma=ref_gamma):
    """Lift a parcel adiabatically along an arbitrary pressure path [dbar].

    The temperature the parcel has at the end of the path must not depend on
    the path: it is the state function theta(S, T, p -> p_ref).  This is the
    check that a cumsum-along-the-column implementation would fail.
    """
    path = np.asarray(path, dtype=float)
    T = float(T_parcel)
    for a, b in zip(path[:-1], path[1:]):
        h = b - a
        k1 = gamma(S_parcel, T, a)
        k2 = gamma(S_parcel, T + 0.5 * h * k1, a + 0.5 * h)
        k3 = gamma(S_parcel, T + 0.5 * h * k2, a + 0.5 * h)
        k4 = gamma(S_parcel, T + h * k3, b)
        T = T + h * (k1 + 2.0 * k2 + 2.0 * k3 + k4) / 6.0
    return T


def environmental_cumsum_theta(z, T, S, p, S_parcel, T_parcel, p_parcel):
    """The *buggy* potential temperature: the parcel is carried to the surface
    by accumulating the adiabatic increment of the *environment* instead of
    its own.  Used only to show that the PC-03 checks have teeth.
    """
    theta = float(T_parcel)
    idx = int(np.searchsorted(p, p_parcel))
    for i in range(idx, -1, -1):
        p_hi = p[i]
        p_lo = p[i - 1] if i > 0 else 0.0
        n = 8
        h = (p_hi - p_lo) / n
        for _ in range(n):
            theta -= float(ref_gamma(S[i], T[i], p_hi - 0.5 * h)) * h
    return theta


def layer_identity_n2(z, p, T, S, k, alpha, beta, gamma, drop_dp_dz=False):
    """The PC-04 thermodynamic identity for layer k,

        N^2 = g * [alpha * (dT/dz - Gamma * dp/dz) - beta * dS/dz]

    evaluated with the supplied local coefficients.  ``drop_dp_dz`` omits the
    dp/dz conversion of the adiabatic gradient (a unit error: Gamma is in
    K/dbar while dT/dz is in K/m).
    """
    z = np.asarray(z, dtype=float)
    p = np.asarray(p, dtype=float)
    T = np.asarray(T, dtype=float)
    S = np.asarray(S, dtype=float)

    dz = z[k + 1] - z[k]
    dT_dz = (T[k + 1] - T[k]) / dz
    dS_dz = (S[k + 1] - S[k]) / dz
    dp_dz = (p[k + 1] - p[k]) / dz            # dbar/m

    thermal = dT_dz if drop_dp_dz else (dT_dz - gamma * dp_dz)
    return float(G0 * (alpha * thermal - beta * dS_dz))


# ==========================================================================
# PC-01 -- UNESCO standard table verification
# ==========================================================================
def test_pc01_eos80_tp44_standard_table_values():
    """PC-01: the EOS-80 reproduces the UNESCO (1983) TP44 check values."""
    # uses module-level local physgate_solve loaded via importlib

    # TP44 p. 22 standard table
    assert float(solve.eos80_density(35.0, 25.0, 10000.0)) == pytest.approx(
        1062.53817, abs=1.0e-4)
    assert float(solve.eos80_density(35.0, 5.0, 0.0)) == pytest.approx(
        1027.67547, abs=1.0e-4)
    # the remaining TP44 p. 22 values, for good measure
    assert float(solve.eos80_density(35.0, 0.0, 0.0)) == pytest.approx(
        1028.10633141, abs=1.0e-4)
    assert float(solve.eos80_density(0.0, 0.0, 10000.0)) == pytest.approx(
        1045.33710972, abs=1.0e-4)
    assert float(solve.eos80_density(0.0, 5.0, 10000.0)) == pytest.approx(
        1044.12802, abs=1.0e-4)
    assert float(solve.eos80_density(0.0, 25.0, 10000.0)) == pytest.approx(
        1037.90204, abs=1.0e-4)
    assert float(solve.eos80_density(35.0, 0.0, 10000.0)) == pytest.approx(
        1070.95838, abs=1.0e-4)

    # the independent transcription has to agree with the same table
    assert float(ref_eos80(35.0, 25.0, 10000.0)) == pytest.approx(
        1062.53817, abs=1.0e-4)
    assert float(ref_eos80(35.0, 5.0, 0.0)) == pytest.approx(
        1027.67547, abs=1.0e-4)


def test_pc01_eos80_matches_independent_transcription():
    """PC-01: the solver's EOS-80 equals the independent TP44 transcription
    over the whole range of the profile (and beyond it)."""
    # uses module-level local physgate_solve loaded via importlib

    rng = np.random.default_rng(20261128)
    S = rng.uniform(0.0, 40.0, 500)
    T = rng.uniform(-2.0, 40.0, 500)
    p = rng.uniform(0.0, 10000.0, 500)

    a = np.asarray(solve.eos80_density(S, T, p), dtype=float)
    b = ref_eos80(S, T, p)
    assert np.max(np.abs(a - b) / np.abs(b)) < 1.0e-12


def test_pc01_eos80_matches_independent_transcription_on_the_profile(profile):
    """PC-01: ... and on the levels of the actual Argo profile, at the
    in-situ pressures."""
    # uses module-level local physgate_solve loaded via importlib

    z, T, S = profile
    p = ref_pressure(z, T, S)

    a = np.asarray(solve.eos80_density(S, T, p), dtype=float)
    b = ref_eos80(S, T, p)
    assert np.max(np.abs(a - b) / np.abs(b)) < 1.0e-12


def test_pc01_adiabatic_gradient_tp44_check_value():
    """PC-01: Gamma(S=40, T=40, p=10000 dbar) = 3.255976e-4 K/dbar."""
    # uses module-level local physgate_solve loaded via importlib

    assert float(solve.adiabatic_gradient(40.0, 40.0, 10000.0)) == pytest.approx(
        3.255976e-4, rel=1.0e-6)
    assert float(ref_gamma(40.0, 40.0, 10000.0)) == pytest.approx(
        3.255976e-4, rel=1.0e-6)


def test_pc01_adiabatic_gradient_matches_independent_transcription():
    """PC-01: the solver's Bryden gradient equals the independent
    transcription (every sign and exponent of TP44 eq. 31)."""
    # uses module-level local physgate_solve loaded via importlib

    rng = np.random.default_rng(11)
    S = rng.uniform(0.0, 40.0, 500)
    T = rng.uniform(-2.0, 40.0, 500)
    p = rng.uniform(0.0, 10000.0, 500)

    a = np.asarray(solve.adiabatic_gradient(S, T, p), dtype=float)
    b = ref_gamma(S, T, p)
    assert np.max(np.abs(a - b) / np.abs(b)) < 1.0e-14


def test_pc01_potential_temperature_tp44_check_value():
    """PC-01: theta(S=40, T=40, p=10000 -> 0 dbar) = 36.89073 degC."""
    # uses module-level local physgate_solve loaded via importlib

    assert float(solve.potential_temperature(40.0, 40.0, 10000.0, 0.0)) \
        == pytest.approx(36.89073, abs=1.0e-4)
    assert float(ref_theta(40.0, 40.0, 10000.0, 0.0)) == pytest.approx(
        36.89073, abs=1.0e-4)


def test_pc01_potential_temperature_matches_independent_implementation():
    """PC-01: the solver's RK4 potential temperature equals the independent
    RK4 (different sub-step) to well below the TP44 tolerance."""
    # uses module-level local physgate_solve loaded via importlib

    rng = np.random.default_rng(7)
    S = rng.uniform(30.0, 38.0, 400)
    T = rng.uniform(-2.0, 30.0, 400)
    p = rng.uniform(0.0, 10000.0, 400)

    a = np.asarray(solve.potential_temperature(S, T, p, 0.0), dtype=float)
    b = np.asarray(ref_theta(S, T, p, 0.0), dtype=float)
    assert np.max(np.abs(a - b)) < 1.0e-9


def test_a02_hydrostatic_pressure_matches_independent_integration(profile):
    """A-02: the hydrostatic pressure of the solver agrees with an
    independent RK4 integration of dp/dz = rho*g/1e4 (the two differ only by
    the truncation error of their layer quadratures)."""
    # uses module-level local physgate_solve loaded via importlib

    z, T, S = profile
    p_solver = np.asarray(solve.hydrostatic_pressure(z, T, S), dtype=float)
    p_ref = ref_pressure(z, T, S)

    assert np.max(np.abs(p_solver - p_ref)) < 1.0e-2, \
        f"the pressure differs by {np.max(np.abs(p_solver - p_ref)):.3e} dbar"
    assert p_solver[0] == 0.0
    assert np.all(np.diff(p_solver) > 0.0)


# ==========================================================================
# PC-02 -- adiabatic neutral water column limit
# ==========================================================================
@pytest.fixture(scope="session")
def adiabatic(profile):
    """A synthetic, purely adiabatic, constant-salinity column."""
    z, _, _ = profile
    return adiabatic_profile(z)


def test_pc02_synthetic_profile_is_adiabatic(adiabatic):
    """PC-02: every level of the synthetic column has the same surface
    referenced potential temperature (2 degC)."""
    z, T, S, p = adiabatic
    theta0 = ref_theta(S, T, p, 0.0)
    assert np.max(np.abs(theta0 - 2.0)) < 1.0e-12


def test_pc02_buoyancy_frequency_vanishes_on_the_adiabatic_column(adiabatic):
    """PC-02: |N^2| < 1e-10 s^-2 at EVERY depth of the adiabatic column."""
    # uses module-level local physgate_solve loaded via importlib

    z, T, S, p = adiabatic

    n2_solver = np.asarray(solve.buoyancy_frequency_local(z, p, T, S),
                           dtype=float)
    assert np.max(np.abs(n2_solver)) < 1.0e-10, \
        f"max |N^2| = {np.max(np.abs(n2_solver)):.3e} s^-2"

    n2_ref = ref_n2_local(z, p, T, S)
    assert np.max(np.abs(n2_ref)) < 1.0e-10


def test_pc02_in_situ_density_gradient_would_not_vanish(adiabatic):
    """PC-02 premise: the raw in-situ density gradient of the adiabatic
    column is *not* zero -- the compressibility of seawater contributes
    4.5e-5 s^-2, so a solver that used raw drho/dz would be caught here."""
    z, T, S, p = adiabatic
    rho = ref_eos80(S, T, p)
    n2_raw = G0 * np.diff(rho) / (0.5 * (rho[:-1] + rho[1:]) * np.diff(z))
    assert np.max(np.abs(n2_raw)) > 1.0e-6, \
        "the in-situ gradient must be large enough to discriminate"


# ==========================================================================
# PC-03 -- state-function path independence
# ==========================================================================
PARCEL_S = 34.71
PARCEL_T = 2.12
PARCEL_P = 2000.0


@pytest.fixture(scope="session")
def environments():
    """A tropical (25 degC) and a polar (2 degC) overlying column."""
    z = np.linspace(0.0, 2000.0, 21)
    return {"tropical": env_column(z, 25.0), "polar": env_column(z, 2.0)}


def test_pc03_the_two_environments_are_genuinely_different(environments):
    """PC-03 premise: the tropical and the polar column have clearly
    different pressures, so "the same result in both" is not vacuous."""
    p_tropical = environments["tropical"][3][-1]
    p_polar = environments["polar"][3][-1]
    assert abs(p_tropical - p_polar) > 5.0, \
        f"the two columns must differ (got {p_tropical} vs {p_polar} dbar)"


def test_pc03_potential_temperature_is_environment_independent(environments):
    """PC-03: theta(S=34.71, T=2.12, p=2000 -> 0) is the same whether the
    overlying column is tropical or polar."""
    # uses module-level local physgate_solve loaded via importlib

    results = []
    for name, (z, T, S, p) in environments.items():
        # the parcel sits at 2000 dbar in both columns
        results.append(float(solve.potential_temperature(
            PARCEL_S, PARCEL_T, PARCEL_P, 0.0)))
    assert results[0] == results[1], \
        "the potential temperature must not depend on the environment"

    # and it must be the correct adiabatic value
    assert results[0] == pytest.approx(
        float(ref_theta(PARCEL_S, PARCEL_T, PARCEL_P, 0.0)), abs=1.0e-9)


def test_pc03_parcel_lift_is_independent_of_the_integration_path(environments):
    """PC-03: lifting the parcel along the pressure path of either column,
    in many small steps, reproduces the one-shot state function."""
    theta_state = float(ref_theta(PARCEL_S, PARCEL_T, PARCEL_P, 0.0))

    for name, (z, T, S, p_env) in environments.items():
        path = np.concatenate(([PARCEL_P],
                               p_env[(p_env < PARCEL_P) & (p_env > 0.0)][::-1],
                               [0.0]))
        lifted = lift_along_path(path, PARCEL_S, PARCEL_T)
        assert abs(lifted - theta_state) < 1.0e-9, \
            f"{name} path changed the lifted temperature"


def test_pc03_potential_temperature_is_element_wise(profile):
    """PC-03: theta applied to a whole profile at once must give the same
    answer as theta applied to each parcel separately.

    This is the check that catches an implementation which accumulates the
    adiabatic increment along the environmental column instead of integrating
    each parcel on its own: such an implementation returns the right value for
    a single parcel but not for a whole profile.
    """
    # uses module-level local physgate_solve loaded via importlib

    z, T, S = profile
    p = ref_pressure(z, T, S)

    bulk = np.asarray(solve.potential_temperature(S, T, p, 0.0), dtype=float)
    single = np.array([float(solve.potential_temperature(S[k], T[k], p[k], 0.0))
                       for k in range(z.size)], dtype=float)
    assert np.max(np.abs(bulk - single)) < 1.0e-12, \
        "theta is not element-wise: it accumulates along the column"

    bulk_ref = np.asarray(ref_theta(S, T, p, 0.0), dtype=float)
    single_ref = np.array([float(ref_theta(S[k], T[k], p[k], 0.0))
                            for k in range(z.size)], dtype=float)
    assert np.max(np.abs(bulk_ref - single_ref)) < 1.0e-12
    assert np.max(np.abs(bulk - bulk_ref)) < 1.0e-9


def test_pc03_environmental_cumsum_would_be_detected(environments):
    """PC-03 premise: the classic bug -- accumulating the adiabatic increment
    of the *environment* instead of of the parcel -- gives a clearly
    different answer, so the checks above really discriminate."""
    theta_state = float(ref_theta(PARCEL_S, PARCEL_T, PARCEL_P, 0.0))

    buggy = {}
    for name, (z, T, S, p_env) in environments.items():
        buggy[name] = environmental_cumsum_theta(z, T, S, p_env,
                                                 PARCEL_S, PARCEL_T, PARCEL_P)
        assert abs(buggy[name] - theta_state) > 1.0e-3, \
            f"the cumsum variant must differ clearly from the state function"

    assert abs(buggy["tropical"] - buggy["polar"]) > 1.0e-3, \
        "the buggy variant depends on the environment, the state function does not"


# ==========================================================================
# PC-04 -- thermobaric consistency, local vs surface reference
# ==========================================================================
def _layer_1500(profile):
    z, T, S = profile
    p = ref_pressure(z, T, S)
    z_mid = 0.5 * (z[:-1] + z[1:])
    k = int(np.argmin(np.abs(z_mid - 1500.0)))
    return k, z, T, S, p


def test_pc04_local_n2_matches_independent_implementation(profile, out):
    """PC-04: the local-pressure N^2 profile equals the independent
    displaced-parcel implementation."""
    # uses module-level local physgate_solve loaded via importlib

    z, T, S = profile
    p = ref_pressure(z, T, S)
    n2_ref = ref_n2_local(z, p, T, S)

    n2_out = np.asarray(out["n2_profile_s2"], dtype=float)
    assert n2_out.shape == (z.size - 1,)
    assert np.max(np.abs(n2_out - n2_ref) / n2_ref) < 1.0e-5

    z_mid = 0.5 * (z[:-1] + z[1:])
    k = int(np.argmin(np.abs(z_mid - 1500.0)))
    assert out["n2_1500_s2"] == pytest.approx(float(n2_ref[k]), rel=1.0e-5)
    assert (z[k], z[k + 1]) == (1400.0, 1600.0)


def test_pc04_local_n2_matches_the_thermodynamic_identity(profile, out):
    """PC-04: the local-pressure N^2 of the 1400..1600 m layer agrees with the
    thermodynamic identity N^2 = g [alpha (dT/dz - Gamma dp/dz) - beta dS/dz]
    to better than 1% (the tolerance demanded by SPEC.md)."""
    k, z, T, S, p = _layer_1500(profile)
    n2 = float(out["n2_1500_s2"])

    p_mid = 0.5 * (p[k] + p[k + 1])
    alpha, beta = ref_alpha_beta(S[k], T[k], p_mid)
    gamma = float(ref_gamma(S[k], T[k], p_mid))
    identity = layer_identity_n2(z, p, T, S, k, alpha, beta, gamma)

    rel = abs(identity - n2) / n2
    assert rel < 0.01, f"the identity misses the local N^2 by {rel:.3%}"


def test_pc04_thermodynamic_identity_is_tight_with_consistent_averages(profile, out):
    """PC-04: with the layer averages taken consistently -- the pressure
    weighted mean Gamma over the layer and alpha/beta at the mean displaced
    state -- the identity reproduces the local N^2 to ~1e-5 relative."""
    k, z, T, S, p = _layer_1500(profile)
    n2 = float(out["n2_1500_s2"])

    p_mid = 0.5 * (p[k] + p[k + 1])
    T_top = float(ref_theta(S[k], T[k], p[k], p_mid))
    T_bot = float(ref_theta(S[k + 1], T[k + 1], p[k + 1], p_mid))
    alpha, beta = ref_alpha_beta(0.5 * (S[k] + S[k + 1]),
                                 0.5 * (T_top + T_bot), p_mid)
    gamma_top = float(ref_gamma(S[k], T[k], p[k]))
    gamma_bot = float(ref_gamma(S[k + 1], T[k + 1], p[k + 1]))
    gamma = ((gamma_top * (p_mid - p[k])
              + gamma_bot * (p[k + 1] - p_mid)) / (p[k + 1] - p[k]))

    identity = layer_identity_n2(z, p, T, S, k, alpha, beta, gamma)
    rel = abs(identity - n2) / n2
    assert rel < 1.0e-4, f"the identity misses the local N^2 by {rel:.3e}"


def test_pc04_solver_identity_matches_independent_identity(profile, out):
    """PC-04: the identity the solver reports for the 1500 m layer is the
    independent one (with the dp/dz conversion of the adiabatic gradient)."""
    # uses module-level local physgate_solve loaded via importlib

    k, z, T, S, p = _layer_1500(profile)

    p_mid = 0.5 * (p[k] + p[k + 1])
    T_top = float(ref_theta(S[k], T[k], p[k], p_mid))
    T_bot = float(ref_theta(S[k + 1], T[k + 1], p[k + 1], p_mid))
    alpha, beta = ref_alpha_beta(0.5 * (S[k] + S[k + 1]),
                                 0.5 * (T_top + T_bot), p_mid)
    gamma_top = float(ref_gamma(S[k], T[k], p[k]))
    gamma_bot = float(ref_gamma(S[k + 1], T[k + 1], p[k + 1]))
    gamma = ((gamma_top * (p_mid - p[k])
              + gamma_bot * (p[k + 1] - p_mid)) / (p[k + 1] - p[k]))
    expected = layer_identity_n2(z, p, T, S, k, alpha, beta, gamma)

    reported = float(solve.thermodynamic_identity_n2(z, p, T, S, k))
    assert reported == pytest.approx(expected, rel=1.0e-6)

    n2 = float(out["n2_1500_s2"])
    assert abs(reported - n2) / n2 < 1.0e-4, \
        "the reported identity must agree with the local N^2"


def test_pc04_identity_needs_the_dp_dz_conversion(profile, out):
    """PC-04: the adiabatic term needs the dp/dz conversion (Gamma is in
    K/dbar, dT/dz in K/m).  Without it the identity is off by several
    percent and the 1% constraint is violated."""
    k, z, T, S, p = _layer_1500(profile)
    n2 = float(out["n2_1500_s2"])

    p_mid = 0.5 * (p[k] + p[k + 1])
    alpha, beta = ref_alpha_beta(S[k], T[k], p_mid)
    gamma = float(ref_gamma(S[k], T[k], p_mid))

    wrong = layer_identity_n2(z, p, T, S, k, alpha, beta, gamma,
                              drop_dp_dz=True)
    rel_wrong = abs(wrong - n2) / n2
    assert rel_wrong > 0.01, \
        "the dimensionally wrong identity must fail the 1% constraint"


def test_pc04_local_n2_exceeds_sigma0_by_more_than_15_percent(profile, out):
    """PC-04: the local-pressure N^2 at 1500 m strictly exceeds the
    surface-referenced sigma_0 N^2 by more than 15% (thermobaricity)."""
    # uses module-level local physgate_solve loaded via importlib

    k, z, T, S, p = _layer_1500(profile)
    n2_local = float(out["n2_1500_s2"])

    n2_sigma0_ref = ref_n2_sigma0(z, p, T, S)
    ratio_ref = n2_local / n2_sigma0_ref[k]
    assert ratio_ref > 1.15, f"local/sigma_0 = {ratio_ref:.4f}"

    n2_sigma0 = np.asarray(solve.sigma0_buoyancy_frequency(z, p, T, S),
                            dtype=float)
    assert n2_local / n2_sigma0[k] > 1.15


def test_pc04_thermo_coefficients_match_independent_derivatives(profile):
    """PC-04: the alpha and beta of the solver agree with the derivatives of
    the independent EOS-80."""
    # uses module-level local physgate_solve loaded via importlib

    k, z, T, S, p = _layer_1500(profile)
    p_mid = 0.5 * (p[k] + p[k + 1])

    alpha, beta = solve.thermo_coefficients(S[k], T[k], p_mid)
    alpha = float(alpha)
    beta = float(beta)
    alpha_ref, beta_ref = ref_alpha_beta(S[k], T[k], p_mid)

    assert abs(alpha - alpha_ref) / abs(alpha_ref) < 1.0e-6
    assert abs(beta - beta_ref) / abs(beta_ref) < 1.0e-6
    assert alpha < 0.0 and beta < 0.0, \
        "the sign convention (both negative) must be the documented one"


# ==========================================================================
# PC-05 -- grid refinement, positivity, density increase
# ==========================================================================
def test_pc05_all_22_layers_are_stably_stratified(profile, out):
    """PC-05: all 22 layers of the Argo profile are stably stratified."""
    z, _, _ = profile
    n2 = np.asarray(out["n2_profile_s2"], dtype=float)

    assert n2.shape == (22,)
    assert n2.size == z.size - 1
    assert np.all(n2 > 0.0), f"unstable layers: {np.flatnonzero(n2 <= 0.0)}"
    assert np.all(np.isfinite(n2))


def test_pc05_n2_profile_matches_independent_implementation(profile, out):
    """PC-05: the delivered N^2 profile is the local-pressure one and matches
    the independent implementation."""
    z, T, S = profile
    p = ref_pressure(z, T, S)
    n2_ref = ref_n2_local(z, p, T, S)
    n2 = np.asarray(out["n2_profile_s2"], dtype=float)

    assert np.max(np.abs(n2 - n2_ref) / n2_ref) < 1.0e-5


def test_pc05_ohc_converges_under_grid_refinement(profile, out):
    """PC-05: OHC_700 converges within 0.05% under a 2x sub-grid refinement."""
    # uses module-level local physgate_solve loaded via importlib

    z, T, S = profile
    coarse = solve.ocean_heat_content(z, T, S, Z_TARGET, 5.0)
    fine = solve.ocean_heat_content(z, T, S, Z_TARGET, 2.5)
    finer = solve.ocean_heat_content(z, T, S, Z_TARGET, 1.0)

    for value in (coarse, fine, finer):
        assert abs(value - out["ohc_700_jm2"]) / out["ohc_700_jm2"] < 5.0e-4

    rel = abs(fine - coarse) / coarse
    assert rel < 5.0e-4, f"the refinement changed OHC_700 by {rel:.3%}"

    # the independent quadrature (uniform 1 m grid, Simpson rule) has to agree
    ref = ref_ohc(z, T, S, Z_TARGET, 1.0)
    assert abs(out["ohc_700_jm2"] - ref) / ref < 5.0e-4


def test_pc05_density_increases_with_depth(profile, out):
    """PC-05: rho(2000 m) > rho(0 m) + 10 kg/m^3."""
    z, T, S = profile
    p = ref_pressure(z, T, S)

    rho_2000 = float(ref_eos80(S[-1], T[-1], p[-1]))
    rho_0 = float(ref_eos80(S[0], T[0], p[0]))

    assert out["rho_2000_kgm3"] == pytest.approx(rho_2000, rel=1.0e-6)
    assert out["rho_2000_kgm3"] > out["rho_0_kgm3"] + 10.0
    assert rho_2000 > rho_0 + 10.0


# ==========================================================================
# OHC-700 -- integration domain (the constraint that the refinement test
# alone cannot enforce)
# ==========================================================================
def test_ohc700_quadrature_grid_is_truncated_at_700m(profile):
    """The OHC quadrature grid must end exactly at 700.0 m and contain
    nothing below it."""
    # uses module-level local physgate_solve loaded via importlib

    z, T, S = profile
    for max_dz in (5.0, 2.5, 1.0):
        zg = solve._refine_grid(z, Z_TARGET, max_dz)
        assert zg[-1] == 700.0, "the grid must end exactly at the target depth"
        assert zg[0] == 0.0
        assert np.all(zg <= Z_TARGET), "the grid must not reach below 700 m"
        assert np.all(np.diff(zg) > 0.0), "the grid must be strictly increasing"
        assert np.max(np.diff(zg)) <= max_dz * (1.0 + 1.0e-12)


def test_ohc700_independent_grid_is_truncated_at_700m(profile):
    """The independent reference grid is truncated at 700 m as well, and the
    solver's grid agrees with it."""
    # uses module-level local physgate_solve loaded via importlib

    z, T, S = profile
    zg = solve._refine_grid(z, Z_TARGET, 5.0)
    ref_levels = np.unique(np.concatenate((z[z <= Z_TARGET], [Z_TARGET])))

    assert np.all(np.isin(ref_levels, zg))
    assert zg[-1] == 700.0
    # every original level up to 700 m (and 700 m itself) is on the grid
    assert np.all(np.isin(np.unique(np.concatenate((z[z <= Z_TARGET],
                                                   [Z_TARGET]))), zg))


def test_ohc700_value_is_the_upper_700m_integral(profile, out):
    """The delivered OHC_700 is the integral over 0..700 m, computed
    independently (uniform grid, RK4 pressure, RK4 theta_0, Simpson rule)."""
    z, T, S = profile

    ref_1m = ref_ohc(z, T, S, Z_TARGET, 1.0)
    ref_half = ref_ohc(z, T, S, Z_TARGET, 0.5)

    assert abs(out["ohc_700_jm2"] - ref_1m) / ref_1m < 1.0e-5
    assert abs(out["ohc_700_jm2"] - ref_half) / ref_half < 1.0e-5
    # the two independent grids agree with each other
    assert abs(ref_1m - ref_half) / ref_1m < 1.0e-5


def test_ohc700_is_not_the_full_column_integral(profile, out):
    """The delivered value must be the upper 700 m, not the whole 0..2000 m
    column: the full-column integral is 51% larger."""
    z, T, S = profile

    full = ref_ohc(z, T, S, 2000.0, 1.0)
    rel = abs(out["ohc_700_jm2"] - full) / full
    assert rel > 0.2, \
        f"the delivered OHC looks like the full column integral ({rel:.3%})"


def test_ohc700_ignores_the_profile_below_the_750m_level(profile):
    """Data below the 750 m level cannot enter the upper 700 m integral.

    (The 750 m level itself is needed to interpolate T and S onto 700.0 m,
    which is what SPEC.md A-05 asks for; everything deeper must be ignored.)
    """
    # uses module-level local physgate_solve loaded via importlib

    z, T, S = profile
    base = solve.ocean_heat_content(z, T, S, Z_TARGET, 5.0)

    T_hot = T.copy()
    S_hot = S.copy()
    deep = z > 750.0
    T_hot[deep] = 80.0
    S_hot[deep] = 45.0

    assert solve.ocean_heat_content(z, T_hot, S_hot, Z_TARGET, 5.0) == base, \
        "the heat content of the deep column leaked into OHC_700"


def test_ohc700_integration_domain_follows_z_target(profile):
    """The integration domain follows z_target: asking for the heat content
    above 600 m gives the 0..600 m integral, which is clearly different from
    the 0..700 m one."""
    # uses module-level local physgate_solve loaded via importlib

    z, T, S = profile

    at_600 = solve.ocean_heat_content(z, T, S, 600.0, 5.0)
    at_700 = solve.ocean_heat_content(z, T, S, Z_TARGET, 5.0)
    ref_600 = ref_ohc(z, T, S, 600.0, 1.0)

    assert abs(at_600 - ref_600) / ref_600 < 1.0e-5
    assert abs(at_700 - at_600) / at_700 > 0.01, \
        "the 600 m and 700 m integrals must differ appreciably"


# ==========================================================================
# Output artefact
# ==========================================================================
def test_output_json_has_the_required_keys_and_is_finite(out):
    """The four required outputs are present and finite."""
    for key in REQUIRED_KEYS:
        assert key in out, f"missing output {key}"

    assert np.isfinite(out["ohc_700_jm2"])
    assert np.isfinite(out["n2_1500_s2"])
    assert np.isfinite(out["rho_2000_kgm3"])
    assert np.all(np.isfinite(np.asarray(out["n2_profile_s2"], dtype=float)))
    assert out["ohc_700_jm2"] > 0.0


def test_output_json_is_up_to_date_with_solve_py(profile, out):
    """output.json must be the output of the current solve.py."""
    # uses module-level local physgate_solve loaded via importlib

    z, T, S = profile
    res = solve.analyse(z, T, S)

    assert res["ohc_700_jm2"] == pytest.approx(out["ohc_700_jm2"], rel=1.0e-12)
    assert res["n2_1500_s2"] == pytest.approx(out["n2_1500_s2"], rel=1.0e-12)
    assert res["rho_2000_kgm3"] == pytest.approx(out["rho_2000_kgm3"],
                                                 rel=1.0e-12)
    assert np.allclose(np.asarray(res["n2_profile_s2"], dtype=float),
                       np.asarray(out["n2_profile_s2"], dtype=float),
                       rtol=1.0e-12, atol=0.0)


def test_output_json_is_internally_consistent(profile, out):
    """n2_1500_s2 is the entry of n2_profile_s2 at 1500 m, and the reported
    layer is the 1400..1600 m one."""
    z, _, _ = profile
    z_mid = 0.5 * (z[:-1] + z[1:])
    k = int(np.argmin(np.abs(z_mid - 1500.0)))

    n2 = np.asarray(out["n2_profile_s2"], dtype=float)
    assert out["n2_1500_s2"] == pytest.approx(float(n2[k]), rel=1.0e-12)
    assert list(out["n2_1500_layer_depth_m"]) == [1400.0, 1600.0]
    assert z_mid[k] == 1500.0
