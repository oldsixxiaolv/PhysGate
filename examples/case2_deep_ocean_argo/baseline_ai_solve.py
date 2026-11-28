#!/usr/bin/env python3
"""Argo float profile diagnostics -- pure NumPy (no scipy).

Input : ./argo_profile.csv   columns: depth_m, temp_C, salinity_psu
Output: ./output.json
    ohc_700_jm2    upper-700 m ocean heat content anomaly rel. 0 degC  [J/m^2]
    n2_1500_s2     squared Brunt-Vaisala frequency at 1500 m              [s^-2]
    n2_profile_s2  N^2 at every mid-layer depth between consecutive rows   [s^-2]
    rho_2000_kgm3  in-situ seawater density at 2000 m                     [kg/m^3]

Conventions
-----------
Density    EOS-80 (UNESCO 1983): surface density from the Saunders (1981)
           one-atmosphere equation, pressure dependence through the
           Chen & Millero (1977) secant bulk modulus K(S,T,p),
           rho = rho_1atm / (1 - p/K).
Pressure   Absolute pressure from hydrostatic integration of the EOS-80
           in-situ density along the profile (dP/dz = rho*g), with a fixed
           point iteration for the pressure dependence of the density.
OHC        Trapezoidal integral of rho(z)*cp*(T(z) - 0 degC) from 0 to 700 m;
           the 700 m level is inserted by linear interpolation of T and S.
N^2        Computed from POTENTIAL density, as the Brunt-Vaisala frequency
           must be:  N^2 = (g/rho) * d(rho_theta)/dz   (z = depth, positive
           downward).  rho_theta is the density the parcel would have if
           brought adiabatically to the surface, obtained here from the
           potential temperature (integrated adiabatic lapse rate) and the
           one-atmosphere equation.  Using the in-situ density instead would
           let compressibility dominate the gradient (24x too large at
           1500 m) and wrongly report the stable deep ocean as unstable.
"""

import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(HERE, "argo_profile.csv")
OUT_PATH = os.path.join(HERE, "output.json")

G = 9.80665            # m s^-2     gravitational acceleration
CP = 3985.0            # J kg^-1 K^-1   specific heat of seawater
PA_PER_DBAR = 1.0e4    # 1 dbar = 10^4 Pa


# --------------------------------------------------------------- EOS-80 ---
def rho_1atm(S, T):
    """Seawater density at atmospheric pressure [kg/m^3] (Saunders 1981)."""
    S = np.asarray(S, dtype=float)
    T = np.asarray(T, dtype=float)
    rho_w = (999.842594
             + 6.793952e-2 * T
             - 9.095290e-3 * T**2
             + 1.001685e-4 * T**3
             - 1.120083e-6 * T**4
             + 6.536332e-9 * T**5)
    return (rho_w
            + S * (0.824493
                   - 4.0899e-3 * T
                   + 7.6438e-5 * T**2
                   - 8.2467e-7 * T**3
                   + 5.3875e-9 * T**4)
            + S**1.5 * (-5.72466e-3
                        + 1.0227e-4 * T
                        - 1.6546e-6 * T**2)
            + 4.8314e-4 * S**2)


def secant_bulk_modulus(S, T, p_bar):
    """Secant bulk modulus K(S, T, p) [bar] (Chen & Millero 1977)."""
    S = np.asarray(S, dtype=float)
    T = np.asarray(T, dtype=float)
    p_bar = np.asarray(p_bar, dtype=float)
    K0 = (19652.21
          + 148.4206 * T
          - 2.327105 * T**2
          + 1.360477e-2 * T**3
          - 5.155288e-5 * T**4
          + S * (54.6746
                 - 0.603459 * T
                 + 1.09987e-2 * T**2
                 - 6.1670e-5 * T**3)
          + S**1.5 * (7.944e-2
                      + 1.6483e-2 * T
                      - 5.3009e-4 * T**2))
    A = (3.239908
         + 1.43713e-3 * T
         + 1.16092e-4 * T**2
         - 5.77905e-7 * T**3
         + S * (2.2838e-3
                - 1.0981e-5 * T
                - 1.6078e-6 * T**2)
         + 1.91075e-4 * S**1.5)
    B = (8.50935e-5
         - 6.12293e-6 * T
         + 5.2787e-8 * T**2
         + S * (-9.9348e-7
                + 2.0816e-8 * T
                - 9.1697e-10 * T**2))
    return K0 + A * p_bar + B * p_bar**2


def rho_insitu(S, T, p_bar):
    """In-situ seawater density [kg/m^3] from EOS-80."""
    return rho_1atm(S, T) / (1.0 - p_bar / secant_bulk_modulus(S, T, p_bar))


def thermal_expansion(S, T, p_bar, dT=1.0e-2):
    """Thermal expansion coefficient alpha [1/K] = -(1/rho) d(rho)/dT|_p."""
    d_rho_dT = ((rho_insitu(S, T + dT, p_bar) - rho_insitu(S, T - dT, p_bar))
                / (2.0 * dT))
    return -d_rho_dT / rho_insitu(S, T, p_bar)


# ---------------------------------------------------------------- helpers ---
def trapz(y, x):
    """Trapezoidal integral of y over x (1-D, x increasing)."""
    return float(np.sum(0.5 * (y[:-1] + y[1:]) * np.diff(x)))


def pressure_from_depth(z, S, T):
    """Absolute pressure [dbar] at depth z [m]: hydrostatic integration of the
    EOS-80 in-situ density (dP/dz = rho*g), fixed point for the p-dependence
    of the density."""
    p = np.zeros_like(z, dtype=float)
    for _ in range(5):
        rho = rho_insitu(S, T, p / 10.0)            # dbar -> bar
        seg = 0.5 * (rho[:-1] + rho[1:]) * np.diff(z) * G / PA_PER_DBAR
        p = np.concatenate(([0.0], np.cumsum(seg)))
    return p


def potential_temperature(z, p_dbar, T, S, rho):
    """Potential temperature [degC] referenced to p = 0, from the integrated
    adiabatic lapse rate dT/dz = -(T_K*alpha)/(rho*cp) * dp/dz."""
    alpha = thermal_expansion(S, T, p_dbar / 10.0)
    dp_seg = np.diff(p_dbar) * PA_PER_DBAR                      # Pa per segment
    alpha_mid = 0.5 * (alpha[:-1] + alpha[1:])
    rho_mid = 0.5 * (rho[:-1] + rho[1:])
    T_mid_K = 0.5 * (T[:-1] + T[1:]) + 273.15
    # adiabatic temperature change across each segment, dT = (T*alpha/(rho*cp))*dp
    dT_seg = (T_mid_K * alpha_mid / (rho_mid * CP)) * dp_seg
    theta = np.array(T, dtype=float)
    theta[1:] = T[1:] - np.cumsum(dT_seg)
    return theta


def main():
    raw = np.loadtxt(CSV_PATH, delimiter=",", skiprows=1)
    z, T, S = raw[:, 0], raw[:, 1], raw[:, 2]

    # --- in-situ density on the native grid --------------------------------
    p_dbar = pressure_from_depth(z, S, T)
    rho = rho_insitu(S, T, p_dbar / 10.0)

    # --- OHC anomaly, 0-700 m (insert the 700 m level) ---------------------
    z_a = np.sort(np.concatenate((z, [700.0])))
    T_a = np.interp(z_a, z, T)
    S_a = np.interp(z_a, z, S)
    p_a = pressure_from_depth(z_a, S_a, T_a)
    rho_a = rho_insitu(S_a, T_a, p_a / 10.0)

    keep = z_a <= 700.0
    z_k, T_k, rho_k = z_a[keep], T_a[keep], rho_a[keep]
    ohc_700 = trapz(rho_k * CP * (T_k - 0.0), z_k)

    # --- N^2 from potential density, at each mid-layer depth ----------------
    theta = potential_temperature(z, p_dbar, T, S, rho)
    rho_pot = rho_1atm(S, theta)
    z_mid = 0.5 * (z[:-1] + z[1:])
    rho_mid = 0.5 * (rho[:-1] + rho[1:])
    n2 = (G / rho_mid) * np.diff(rho_pot) / np.diff(z)   # z = depth, downward

    n2_1500 = float(np.interp(1500.0, z_mid, n2))   # 1500 m is a mid-layer depth

    rho_2000 = float(np.interp(2000.0, z, rho))

    result = {
        "ohc_700_jm2": ohc_700,
        "n2_1500_s2": n2_1500,
        "n2_profile_s2": [float(v) for v in n2],
        "rho_2000_kgm3": rho_2000,
    }
    with open(OUT_PATH, "w") as fh:
        json.dump(result, fh, indent=2)

    # --- console diagnostics -------------------------------------------------
    print(f"rows={len(z)}  depths {z[0]:.0f}-{z[-1]:.0f} m")
    print(f"pressure at 2000 m       : {np.interp(2000.0, z, p_dbar):.1f} dbar")
    print(f"rho at 0 / 2000 m        : {rho[0]:.3f} / {rho_2000:.3f} kg/m^3")
    print(f"theta at 2000 m          : {np.interp(2000.0, z, theta):.3f} degC "
          f"(T = {T[-1]:.2f} degC)")
    print(f"ohc_700_jm2              : {ohc_700:.6e} J/m^2")
    print(f"n2_1500_s2               : {n2_1500:.6e} s^-2")
    print(f"n2_profile_s2 (n={len(n2)}) at mid-layer depths:")
    for d, v in zip(z_mid, n2):
        print(f"    {d:7.1f} m : {v: .4e} s^-2")
    print(f"wrote {OUT_PATH}")


if __name__ == "__main__":
    main()
