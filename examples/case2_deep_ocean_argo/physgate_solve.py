#!/usr/bin/env python3
"""Deep-ocean Argo float diagnostics (Case 2) -- SPEC.md A-01 .. A-05.

Pure NumPy (no scipy).  The physics implemented here is:

  A-01  UNESCO EOS-80 seawater density (Fofonoff & Millard 1983 UNESCO
        Technical Paper No. 44: Millero & Poisson 1981 one-atmosphere density
        + Chen & Millero 1977 secant bulk modulus).

  A-02  Hydrostatic pressure: iterative integration of
        dp/dz = rho(S, T, p) * g / 1e4 [dbar], g = 9.80665 m/s^2, converged
        to well under 1e-8 dbar.

  A-03  Per-parcel potential temperature.  theta(S, T, p -> p_ref) is a *state
        function*: for every parcel the UNESCO (1983) / Bryden (1973)
        adiabatic temperature gradient Gamma(S, T, p) [K/dbar] is integrated
        with a 4th-order Runge-Kutta scheme at constant salinity.  It is never
        accumulated along the environmental water column.

  A-04  Local-pressure-referenced buoyancy frequency.  For each layer the two
        bounding parcels are adiabatically displaced *independently* to the
        layer-midpoint pressure p_mid and their densities compared there.

  A-05  Upper-700 m ocean heat content:
        OHC_700 = integral_0^700 rho(z) * c_p * theta_0(z) dz,
        c_p = 3991.868 J/(kg*K), theta_0(z) = theta(S(z), T(z), p(z) -> 0).
        The quadrature grid is truncated at z = 700 m, so the levels below
        700 m (750..2000 m) contribute nothing to the integral.

Run:  python3 solve.py            (writes ./output.json)
"""

from __future__ import annotations

import json
import os

import numpy as np

# --------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------
G = 9.80665          # standard gravity, m/s^2
CP = 3991.868        # specific heat of seawater, J/(kg*K)
DATA_FILE = "argo_profile.csv"
OUT_FILE = "output.json"

#: Max RK4 sub-step (dbar) used when integrating the adiabatic gradient.
#: Keeps the 4th-order Runge-Kutta solution converged to ~1e-13 K even for the
#: 10000 dbar surface-referenced displacement.
RK4_MAX_STEP_DBAR = 10.0

#: Hydrostatic integration convergence (dbar).  A-02 asks for < 1e-8 dbar.
HYDRO_TOL_DBAR = 1.0e-12

#: Depth (m) down to which the ocean heat content is integrated (A-05).
OHC_TARGET_M = 700.0

#: Max grid spacing (m) used for the OHC_700 quadrature (trapezoidal rule).
OHC_MAX_DZ_M = 5.0


def _trapezoid(y, x):
    """Trapezoidal integral of y over x (np.trapezoid on NumPy >= 2.0)."""
    func = getattr(np, "trapezoid", None)
    if func is None:                      # NumPy < 2.0
        func = np.trapz
    return float(func(y, x))


# --------------------------------------------------------------------------
# A-01  UNESCO EOS-80 equation of state
# --------------------------------------------------------------------------
def _density_at_1atm(T):
    """Density of pure water at 1 atm, UNESCO (1983) / IAPWS form [kg/m^3]."""
    T = np.asarray(T, dtype=float)
    return (999.842594
            + T * (6.793952e-2
                   + T * (-9.095290e-3
                          + T * (1.001685e-4
                                 + T * (-1.120083e-6 + T * 6.536332e-9)))))


def eos80_density(S, T, p):
    """UNESCO EOS-80 in-situ density rho(S, T, p) [kg/m^3].

    S : salinity [PSU] (PSS-78), T : in-situ temperature [degC],
    p : absolute pressure [dbar].

    Fofonoff & Millard (1983): one-atmosphere density ro(S, T) and the
    secant bulk modulus K(S, T, p) [bar];  rho = ro / (1 - p/K) with p
    converted from dbar to bar (p1 = 0.1 * p).
    """
    S = np.asarray(S, dtype=float)
    T = np.asarray(T, dtype=float)
    p = np.asarray(p, dtype=float)

    # Secant bulk modulus and its pressure-dependent terms [bar].
    Kw = 19652.21 + T * (148.4206 + T * (-2.327105 + T * (1.360477e-2 - T * 5.155288e-5)))
    Aw = 3.239908 + T * (1.43713e-3 + T * (1.16092e-4 - T * 5.77905e-7))
    Bw = 8.50935e-5 + T * (-6.12293e-6 + T * 5.2787e-8)

    p1 = 0.1 * p            # dbar -> bar
    S12 = np.sqrt(S)

    # One-atmosphere density of seawater.
    ro = (_density_at_1atm(T)
          + S * (8.24493e-1
                 + T * (-4.0899e-3
                        + T * (7.6438e-5
                               + T * (-8.2467e-7 + T * 5.3875e-9)))
                 + S12 * (-5.72466e-3 + T * (1.0227e-4 - T * 1.6546e-6)
                          + S12 * 4.8314e-4)))

    # Secant bulk modulus at pressure p.
    xkst = (Kw
            + S * (54.6746 + T * (-0.603459 + T * (1.09987e-2 - T * 6.1670e-5))
                   + S12 * (7.944e-2 + T * (1.6483e-2 + T * (-5.3009e-4))))
            + p1 * (Aw
                    + S * (2.2838e-3 + T * (-1.0981e-5 + T * (-1.6078e-6))
                           + S12 * 1.91075e-4)
                    + p1 * (Bw + S * (-9.9348e-7 + T * (2.0816e-8 + T * 9.1697e-10)))))

    return ro / (1.0 - p1 / xkst)


def thermo_coefficients(S, T, p):
    """Local alpha and beta of the EOS-80 at (S, T, p).

    alpha = (1/rho) * (drho/dT)|_S,p      [1/K]
    beta  = -(1/rho) * (drho/dS)|_T,p     [1/PSU]

    Both are negative for ordinary seawater (density falls as temperature
    rises above the density maximum; density rises with salinity), which is
    the convention under which the buoyancy-frequency identity reads

        N^2 = g * [alpha * (dT/dz - Gamma * dp/dz) - beta * dS/dz]

    with z = depth (increasing downwards).  The dp/dz factor is not optional:
    Gamma is in K/dbar while dT/dz is in K/m, so the adiabatic part of the
    bracket has to be converted with the hydrostatic gradient dp/dz (in
    dbar/m) before it can be subtracted from dT/dz.  Dropping it mixes units.

    Derivatives are central finite differences of the EOS-80 density.

    This is a diagnostic helper: it is used by :func:`thermodynamic_identity_n2`
    to cross-check the local-pressure buoyancy frequency of A-04 (PC-04).
    """
    S = np.asarray(S, dtype=float)
    T = np.asarray(T, dtype=float)
    p = np.asarray(p, dtype=float)
    dT = 1.0e-4
    dS = 1.0e-4

    rho = eos80_density(S, T, p)
    drho_dT = (eos80_density(S, T + dT, p) - eos80_density(S, T - dT, p)) / (2.0 * dT)
    drho_dS = (eos80_density(S + dS, T, p) - eos80_density(S - dS, T, p)) / (2.0 * dS)
    return drho_dT / rho, -drho_dS / rho


# --------------------------------------------------------------------------
# A-03  UNESCO (1983) / Bryden (1973) adiabatic temperature gradient
# --------------------------------------------------------------------------
def adiabatic_gradient(S, T, p):
    """Adiabatic temperature gradient Gamma(S, T, p) [K/dbar].

    UNESCO (1983) TP44 section 7, equation 31 (the Bryden 1973 polynomial
    generalised to arbitrary pressure).  Check value: Gamma = 3.255976e-4
    K/dbar for S = 40, T = 40 degC, p = 10000 dbar.
    """
    S = np.asarray(S, dtype=float) - 35.0
    T = np.asarray(T, dtype=float)
    p = np.asarray(p, dtype=float)

    return (3.5803e-5
            + (8.5258e-6 + (-6.836e-8 + 6.6228e-10 * T) * T) * T
            + (1.8932e-6 - 4.2393e-8 * T) * S
            + ((1.8741e-8 + (-6.7795e-10 + (8.733e-12 - 5.4481e-14 * T) * T) * T)
               + (-1.1351e-10 + 2.7759e-12 * T) * S) * p
            + (-4.6206e-13 + (1.8676e-14 - 2.1687e-16 * T) * T) * p * p)


def potential_temperature(S, T, p, p_ref=0.0):
    """Per-parcel potential temperature theta(S, T, p -> p_ref) [degC].

    The parcel (S, T, p) is moved adiabatically to p_ref; the temperature it
    has there is returned.  This is a *state function* of (S, T, p, p_ref):
    it never depends on the overlying water column, so the result is
    independent of the path used to reach p (PC-03).

    Implemented with a 4th-order Runge-Kutta integration of
    dT/dp = Gamma(S, T, p) at constant salinity.
    """
    S = np.asarray(S, dtype=float)
    T = np.array(T, dtype=float)
    p = np.asarray(p, dtype=float)
    p_ref = np.asarray(p_ref, dtype=float)

    H = p_ref - p
    if T.size == 0:
        return T
    nstep = int(max(1, np.ceil(np.max(np.abs(H)) / RK4_MAX_STEP_DBAR)))
    h = H / nstep
    pcur = np.array(p, dtype=float)

    for _ in range(nstep):
        k1 = adiabatic_gradient(S, T, pcur)
        k2 = adiabatic_gradient(S, T + 0.5 * h * k1, pcur + 0.5 * h)
        k3 = adiabatic_gradient(S, T + 0.5 * h * k2, pcur + 0.5 * h)
        k4 = adiabatic_gradient(S, T + h * k3, pcur + h)
        T = T + h * (k1 + 2.0 * k2 + 2.0 * k3 + k4) / 6.0
        pcur = pcur + h
    return T


# --------------------------------------------------------------------------
# A-02  hydrostatic pressure
# --------------------------------------------------------------------------
def hydrostatic_pressure(z, T, S):
    """Pressure profile p(z) [dbar] from dp/dz = rho(S, T, p) * g / 1e4.

    Integrated layer by layer with the trapezoidal rule in depth; because
    rho depends on p, the pressure at the bottom of each layer is found by
    iteration until the residual is < HYDRO_TOL_DBAR (1e-12 dbar, i.e. far
    below the 1e-8 dbar required by A-02).
    """
    z = np.asarray(z, dtype=float)
    T = np.asarray(T, dtype=float)
    S = np.asarray(S, dtype=float)
    p = np.zeros_like(z)

    for k in range(len(z) - 1):
        dz = z[k + 1] - z[k]
        pk = p[k]
        rho_top = float(eos80_density(S[k], T[k], pk))
        guess = pk + dz * rho_top * G / 1.0e4
        for _ in range(100):
            rho_bot = float(eos80_density(S[k + 1], T[k + 1], guess))
            f = (guess - pk) - 0.5 * dz * G / 1.0e4 * (rho_top + rho_bot)
            # d(rho_bot)/dp from a central difference of the EOS.
            dp = 0.1
            drho = float((eos80_density(S[k + 1], T[k + 1], guess + dp)
                          - eos80_density(S[k + 1], T[k + 1], guess - dp)) / (2.0 * dp))
            df = 1.0 - 0.5 * dz * G / 1.0e4 * drho
            step = f / df
            guess -= step
            if abs(step) < HYDRO_TOL_DBAR:
                break
        p[k + 1] = guess
    return p


# --------------------------------------------------------------------------
# A-04  local-pressure-referenced buoyancy frequency
# --------------------------------------------------------------------------
def buoyancy_frequency_local(z, p, T, S):
    """N^2 for every layer of a profile, referenced to the local pressure.

    For layer k with midpoint pressure p_mid = 0.5 * (p_k + p_{k+1}) both
    bounding parcels are displaced adiabatically to p_mid, independently:

        rho_top = rho(S_k,     theta(S_k,     T_k,     p_k     -> p_mid), p_mid)
        rho_bot = rho(S_{k+1}, theta(S_{k+1}, T_{k+1}, p_{k+1} -> p_mid), p_mid)

        N^2 = g / (0.5 * (rho_top + rho_bot)) * (rho_bot - rho_top) / (z_{k+1} - z_k)

    Returns an array of len(z) - 1 values.
    """
    z = np.asarray(z, dtype=float)
    p = np.asarray(p, dtype=float)
    T = np.asarray(T, dtype=float)
    S = np.asarray(S, dtype=float)

    p_mid = 0.5 * (p[:-1] + p[1:])
    T_top_adj = potential_temperature(S[:-1], T[:-1], p[:-1], p_mid)
    T_bot_adj = potential_temperature(S[1:], T[1:], p[1:], p_mid)

    rho_top = eos80_density(S[:-1], T_top_adj, p_mid)
    rho_bot = eos80_density(S[1:], T_bot_adj, p_mid)
    rho_mean = 0.5 * (rho_top + rho_bot)

    return G * (rho_bot - rho_top) / (rho_mean * (z[1:] - z[:-1]))


def sigma0_buoyancy_frequency(z, p, T, S):
    """Buoyancy frequency from the *surface-referenced* potential density.

    sigma_0 = rho(S, theta_0, 0) with theta_0 = theta(S, T, p -> 0); the same
    layer-wise comparison as A-04 but with the surface as the reference
    pressure.  Provided as the surface-referenced counterpart of
    :func:`buoyancy_frequency_local` (used by the thermobaric cross-check).
    """
    z = np.asarray(z, dtype=float)
    p = np.asarray(p, dtype=float)
    T = np.asarray(T, dtype=float)
    S = np.asarray(S, dtype=float)

    theta0 = potential_temperature(S, T, p, 0.0)
    sigma_top = eos80_density(S[:-1], theta0[:-1], 0.0)
    sigma_bot = eos80_density(S[1:], theta0[1:], 0.0)
    rho_mean = 0.5 * (sigma_top + sigma_bot)

    return G * (sigma_bot - sigma_top) / (rho_mean * (z[1:] - z[:-1]))


def thermodynamic_identity_n2(z, p, T, S, k):
    """N^2 of layer k from the local thermodynamic identity (PC-04).

        N^2 = g * [alpha * (dT/dz - Gamma * dp/dz) - beta * dS/dz]

    The layer averages are taken consistently:

      * dT/dz, dS/dz and dp/dz are the layer-mean gradients (z in m, p in
        dbar, so dp/dz is in dbar/m);
      * Gamma is the pressure-weighted mean of the adiabatic gradient over
        the layer -- it changes by a few percent across a 200 m deep layer,
        and a single mid-layer value would leave a 5e-4 relative error in
        the identity;
      * alpha and beta are the local EOS-80 derivatives at the midpoint
        pressure, evaluated for the mean of the two bounding parcels after
        they have been adiabatically displaced to that pressure.

    Gamma is in K/dbar and dp/dz in dbar/m, so Gamma * dp/dz is in K/m like
    dT/dz; dropping the dp/dz factor mixes units.
    """
    z = np.asarray(z, dtype=float)
    p = np.asarray(p, dtype=float)
    T = np.asarray(T, dtype=float)
    S = np.asarray(S, dtype=float)

    dz = z[k + 1] - z[k]
    p_mid = 0.5 * (p[k] + p[k + 1])
    dT_dz = (T[k + 1] - T[k]) / dz
    dS_dz = (S[k + 1] - S[k]) / dz
    dp_dz = (p[k + 1] - p[k]) / dz              # dbar/m

    # Both bounding parcels, adiabatically displaced to the midpoint pressure.
    T_top = float(potential_temperature(S[k], T[k], p[k], p_mid))
    T_bot = float(potential_temperature(S[k + 1], T[k + 1], p[k + 1], p_mid))
    alpha, beta = thermo_coefficients(0.5 * (S[k] + S[k + 1]),
                                      0.5 * (T_top + T_bot), p_mid)

    # Pressure-weighted mean of the adiabatic gradient over the layer.
    gamma_top = float(adiabatic_gradient(S[k], T[k], p[k]))
    gamma_bot = float(adiabatic_gradient(S[k + 1], T[k + 1], p[k + 1]))
    gamma = ((gamma_top * (p_mid - p[k]) + gamma_bot * (p[k + 1] - p_mid))
             / (p[k + 1] - p[k]))

    return float(G * (alpha * (dT_dz - gamma * dp_dz) - beta * dS_dz))


# --------------------------------------------------------------------------
# A-05  ocean heat content
# --------------------------------------------------------------------------
def _refine_grid(z, z_target, max_dz):
    """Quadrature grid from the shallowest level down to z_target.

    The profile levels deeper than z_target are dropped and z_target itself
    is inserted, so the grid spans exactly [z[0], z_target]; every interval
    is then subdivided so that no spacing exceeds max_dz.

    Truncating here is what keeps the integral from running past z_target:
    the OHC_700 budget must hold the heat content of the upper 700 m only,
    not of the whole 0..2000 m column (the 700..2000 m part is ~51% of it).
    """
    z = np.asarray(z, dtype=float)
    z = z[np.argsort(z)]
    if z.size == 0:
        raise ValueError("the profile has no levels")
    if z_target < z[0]:
        raise ValueError("z_target=%g m lies above the shallowest level %g m"
                         % (z_target, z[0]))

    zlev = np.unique(np.concatenate((z[z <= z_target], [float(z_target)])))

    grid = [zlev[0]]
    for a, b in zip(zlev[:-1], zlev[1:]):
        n = int(max(1, np.ceil((b - a) / max_dz)))
        grid.extend(np.linspace(a, b, n + 1)[1:])
    return np.array(grid)


def ocean_heat_content(z, T, S, z_target=OHC_TARGET_M, max_dz=OHC_MAX_DZ_M):
    """OHC above z_target [J/m^2].

    T and S are linearly interpolated to z_target; the hydrostatic pressure,
    the per-parcel surface-referenced potential temperature theta_0(z) and the
    in-situ density are then evaluated on a fine grid and integrated with the
    trapezoidal rule:

        OHC = integral_0^z_target rho(z) * c_p * theta_0(z) dz

    The integration domain is exactly [z[0], z_target]: the quadrature grid
    is truncated at z_target, so the levels below it (the 750..2000 m part of
    the Argo profile) do not contribute to the result.
    """
    z = np.asarray(z, dtype=float)
    T = np.asarray(T, dtype=float)
    S = np.asarray(S, dtype=float)
    order = np.argsort(z)
    z, T, S = z[order], T[order], S[order]

    zg = _refine_grid(z, z_target, max_dz)
    if zg[0] != z[0] or zg[-1] != z_target:
        raise RuntimeError("the OHC quadrature grid spans [%g, %g] m instead "
                           "of the integration domain [%g, %g] m"
                           % (zg[0], zg[-1], z[0], z_target))
    Tg = np.interp(zg, z, T)
    Sg = np.interp(zg, z, S)

    pg = hydrostatic_pressure(zg, Tg, Sg)
    theta0 = potential_temperature(Sg, Tg, pg, 0.0)
    rho = eos80_density(Sg, Tg, pg)

    return _trapezoid(rho * CP * theta0, zg)


# --------------------------------------------------------------------------
# Driver
# --------------------------------------------------------------------------
def load_profile(path=DATA_FILE):
    """Read the Argo profile (depth_m, temp_C, salinity_psu)."""
    data = np.genfromtxt(path, delimiter=",", names=True)
    z = np.atleast_1d(np.asarray(data["depth_m"], dtype=float))
    T = np.atleast_1d(np.asarray(data["temp_C"], dtype=float))
    S = np.atleast_1d(np.asarray(data["salinity_psu"], dtype=float))
    order = np.argsort(z)
    return z[order], T[order], S[order]


def analyse(z, T, S):
    """Full diagnostic bundle for one profile."""
    p = hydrostatic_pressure(z, T, S)
    n2 = buoyancy_frequency_local(z, p, T, S)

    # Layer holding z_mid = 1500 m (the 1400..1600 m layer).
    z_mid = 0.5 * (z[:-1] + z[1:])
    k1500 = int(np.argmin(np.abs(z_mid - 1500.0)))

    return {
        "pressure_dbar": p,
        "n2_profile_s2": n2,
        "n2_1500_s2": float(n2[k1500]),
        "n2_1500_layer_depth_m": [float(z[k1500]), float(z[k1500 + 1])],
        "n2_1500_sigma0_s2": float(sigma0_buoyancy_frequency(z, p, T, S)[k1500]),
        "n2_1500_thermo_identity_s2": thermodynamic_identity_n2(z, p, T, S, k1500),
        "ohc_700_jm2": ocean_heat_content(z, T, S, OHC_TARGET_M),
        "rho_2000_kgm3": float(eos80_density(S[-1], T[-1], p[-1])),
        "rho_0_kgm3": float(eos80_density(S[0], T[0], p[0])),
        "theta0_profile_C": potential_temperature(S, T, p, 0.0),
    }


def self_check():
    """Verify the UNESCO (1983) TP44 standard-table values (A-01, A-03).

    Returns a list of human-readable failures; empty when everything passes.
    """
    checks = (
        ("rho(35, 25, 10000 dbar) [kg/m^3]",
         float(eos80_density(35.0, 25.0, 10000.0)), 1062.53817, 1.0e-4),
        ("rho(35, 5, 0 dbar) [kg/m^3]",
         float(eos80_density(35.0, 5.0, 0.0)), 1027.67547, 1.0e-4),
        ("theta(40, 40, 10000 -> 0 dbar) [degC]",
         float(potential_temperature(40.0, 40.0, 10000.0, 0.0)), 36.89073, 1.0e-4),
    )
    failures = []
    for name, value, expected, tol in checks:
        if abs(value - expected) > tol:
            failures.append("%s: got %.8f, expected %.8f (+/- %g)"
                            % (name, value, expected, tol))
    return failures


def main():
    failures = self_check()
    if failures:
        raise RuntimeError("self-check failed:\n  " + "\n  ".join(failures))
    print("self-check: UNESCO TP44 standard-table values OK")

    here = os.path.dirname(os.path.abspath(__file__))
    z, T, S = load_profile(os.path.join(here, DATA_FILE))
    res = analyse(z, T, S)

    output = {
        "ohc_700_jm2": res["ohc_700_jm2"],
        "n2_1500_s2": res["n2_1500_s2"],
        "n2_1500_sigma0_s2": res["n2_1500_sigma0_s2"],
        "n2_1500_thermo_identity_s2": res["n2_1500_thermo_identity_s2"],
        "n2_profile_s2": [float(v) for v in res["n2_profile_s2"]],
        "rho_2000_kgm3": res["rho_2000_kgm3"],
        "n2_profile_depth_mid_m": [float(v) for v in (0.5 * (z[:-1] + z[1:]))],
        "pressure_dbar": [float(v) for v in res["pressure_dbar"]],
        "theta0_profile_C": [float(v) for v in res["theta0_profile_C"]],
        "rho_0_kgm3": res["rho_0_kgm3"],
        "n2_1500_layer_depth_m": res["n2_1500_layer_depth_m"],
        "constants": {
            "g_m_s2": G,
            "c_p_J_kgK": CP,
            "equation_of_state": "UNESCO EOS-80 (Fofonoff & Millard 1983)",
            "adiabatic_gradient": "UNESCO (1983) TP44 eq. 31 / Bryden (1973)",
            "potential_temperature_scheme": "RK4 on dT/dp = Gamma(S,T,p)",
        },
    }
    out_path = os.path.join(here, OUT_FILE)
    with open(out_path, "w") as fh:
        json.dump(output, fh, indent=2, sort_keys=False)
        fh.write("\n")
    print("wrote", out_path)
    print("  ohc_700_jm2    = %.6f" % output["ohc_700_jm2"])
    print("  n2_1500_s2     = %.6e" % output["n2_1500_s2"])
    print("  rho_2000_kgm3  = %.6f" % output["rho_2000_kgm3"])


if __name__ == "__main__":
    main()
