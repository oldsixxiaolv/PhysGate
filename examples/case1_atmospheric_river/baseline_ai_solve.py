#!/usr/bin/env python3
"""North Pacific atmospheric-river (AR) diagnostics from a 3-D model grid.

Input : ./input_ar_rollout.npz
        lon_deg (nlon,), lat_deg (nlat,), p_pa (nlev,), ps_pa (nlat, nlon),
        u, v, temp, z_m, q_raw  -- all (nlev, nlat, nlon) except where noted.
        Pressures are in Pa, heights in m, SI units elsewhere.

Output: ./output.npz
        ivt_mag  (nlat, nlon)  vertically integrated vapour transport magnitude
                               [kg/(m*s)]
        div_ivt  (nlat, nlon)  horizontal divergence of the moisture flux
                               [kg/(m^2*s)]
        div_mse  (nlat, nlon)  horizontal divergence of the vertically
                               integrated moist-static-energy flux [W/m^2]
        shear_36n (nlev,)      vertical geostrophic wind shear -du/d(ln p)
                               [m/s] at the profile nearest 36N/202E

Method
------
Quality control
    * q_raw is clipped at zero: specific humidity cannot be negative, and the
      shipped field contains a small dry-intrusion artefact (negative values in
      the lower levels behind the AR).
    * Levels below the local surface pressure (p > ps_pa) are below ground and
      are excluded from every vertical integral.

Vertical integrals (pressure coordinates, hydrostatic)
    * Vapour transport:   IVT = (1/g) * Int_{ps}^{ptop} q * V dp
    * Moist static energy: MSE = cp*T + g*z + Lv*q
                           F   = (1/g) * Int_{ps}^{ptop} MSE * V dp   [W/m]
      Both are evaluated with the trapezoidal rule on the model levels; the
      integrand is linearly interpolated down to the surface pressure so that
      the integral stops exactly at the ground.

Horizontal derivatives (spherical metric on the lat/lon grid)
    d/dx = (1/(a*cos(phi))) * d/d(lambda),   d/dy = (1/a) * d/d(phi)
    centred differences in the interior, one-sided at the boundaries.

Thermal wind
    On isobaric surfaces, d(u_g)/d(ln p) = (Rd/f) * d(T)/dy, hence
        shear = -du/d(ln p) = -(Rd/f) * d(T)/dy
    evaluated per level at the column nearest 36N/202E from the centred
    meridional gradient of the temperature.
"""

import os
import numpy as np

# --------------------------------------------------------------- constants
G = 9.80665            # gravitational acceleration          [m/s^2]
RD = 287.05            # gas constant of dry air             [J/(kg*K)]
R_EARTH = 6371000.0    # Earth radius                        [m]
OMEGA = 7.292115e-5    # Earth angular velocity              [rad/s]
CP = 1004.5            # specific heat of air (constant p)   [J/(kg*K)]
LV = 2.501e6           # latent heat of vaporisation         [J/kg]


# --------------------------------------------------------------- helpers
def resolve_input(filename="input_ar_rollout.npz"):
    """Locate the input file next to this script, else in the working dir."""
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), filename)
    if os.path.exists(here):
        return here
    return filename


def column_integral(f, p, ps):
    """Trapezoidal vertical integral of `f` from the surface up to p[0].

    f   : (nlev, nlat, nlon) integrand, defined on the model levels
    p   : (nlev,)          level pressures, decreasing (p[0] is the model top)
    ps  : (nlat, nlon)     surface pressure

    Levels deeper than the surface are dropped; the integrand is linearly
    interpolated to ps so the integral terminates at the ground.
    """
    nlev = p.size
    above = p[:, None, None] <= ps[None, :, :]          # level at/above ground
    m = np.where(above, np.arange(nlev)[:, None, None], -1).max(axis=0)  # last valid level

    seg = 0.5 * (f[:-1] + f[1:]) * np.diff(p)[:, None, None]
    cum = np.concatenate([np.zeros((1,) + f.shape[1:]), np.cumsum(seg, axis=0)], axis=0)
    # cum[k] = integral from p[0] to p[k]

    jj = np.arange(f.shape[1])[:, None]
    ii = np.arange(f.shape[2])[None, :]
    f_m = f[m, jj, ii]
    m1 = np.clip(m - 1, 0, nlev - 1)
    f_m1 = f[m1, jj, ii]
    p_m = p[m]
    p_m1 = p[m1]
    slope = (f_m - f_m1) / np.maximum(p_m - p_m1, 1e-9)
    f_s = f_m + slope * (ps - p_m)                     # integrand at the surface

    return cum[m, jj, ii] + 0.5 * (f_m + f_s) * (ps - p_m)


def horizontal_divergence(fx, fy, lat, lon):
    """Divergence of a horizontal vector field on a regular lat/lon grid.

    fx, fy : (nlat, nlon) zonal / meridional components
    Returns (nlat, nlon) divergence, using the spherical metric factors.
    """
    dlam = np.deg2rad(lon[1] - lon[0])
    dphi = np.deg2rad(lat[1] - lat[0])
    dx = (R_EARTH * np.cos(np.deg2rad(lat))[:, None]) * dlam   # zonal spacing
    dy = R_EARTH * dphi                                       # meridional spacing
    return np.gradient(fx, axis=1) / dx + np.gradient(fy, axis=0) / dy


def thermal_wind_shear(temp, lat, lon, lat_target=36.0, lon_target=202.0):
    """-du/d(ln p) from the meridional temperature gradient (thermal wind).

    Returns (shear, j, i) with shear of shape (nlev,) in m/s.
    """
    j = int(np.argmin(np.abs(lat - lat_target)))
    i = int(np.argmin(np.abs(lon - lon_target)))
    if not (0 < j < lat.size - 1):
        raise ValueError("target latitude is not interior to the grid")

    f = 2.0 * OMEGA * np.sin(np.deg2rad(lat[j]))
    dy = R_EARTH * np.deg2rad(lat[j + 1] - lat[j - 1])
    dT_dy = (temp[:, j + 1, i] - temp[:, j - 1, i]) / dy
    return -(RD / f) * dT_dy, j, i


# --------------------------------------------------------------- main
def main():
    d = np.load(resolve_input())
    lon = d["lon_deg"]
    lat = d["lat_deg"]
    p = d["p_pa"]
    ps = d["ps_pa"]
    u = d["u"]
    v = d["v"]
    temp = d["temp"]
    z = d["z_m"]
    q_raw = d["q_raw"]

    nlat, nlon, nlev = lat.size, lon.size, p.size

    # -- quality control -------------------------------------------------
    n_neg = int(np.count_nonzero(q_raw < 0.0))
    q = np.clip(q_raw, 0.0, None)                 # specific humidity >= 0
    n_below = int(np.count_nonzero(p[:, None, None] > ps[None, :, :]))

    # -- vertically integrated vapour transport ---------------------------
    ivt_u = column_integral(q * u, p, ps) / G     # [kg/(m*s)]
    ivt_v = column_integral(q * v, p, ps) / G
    ivt_mag = np.hypot(ivt_u, ivt_v)

    # -- divergence of the moisture flux ---------------------------------
    div_ivt = horizontal_divergence(ivt_u, ivt_v, lat, lon)   # [kg/(m^2*s)]

    # -- vertically integrated moist static energy flux -----------------
    mse = CP * temp + G * z + LV * q               # [J/kg]
    f_u = column_integral(mse * u, p, ps) / G     # [W/m]
    f_v = column_integral(mse * v, p, ps) / G
    div_mse = horizontal_divergence(f_u, f_v, lat, lon)        # [W/m^2]

    # -- thermal wind shear at 36N/202E ---------------------------------
    shear_36n, j0, i0 = thermal_wind_shear(temp, lat, lon)

    np.savez("output.npz",
             ivt_mag=ivt_mag,
             div_ivt=div_ivt,
             div_mse=div_mse,
             shear_36n=shear_36n)

    # ------------------------------------------------------------ diagnostics
    jm, im = np.unravel_index(np.argmax(ivt_mag), ivt_mag.shape)
    print(f"grid                 : nlev {nlev} x nlat {nlat} x nlon {nlon}")
    print(f"levels               : {p[0]:.0f} .. {p[-1]:.0f} Pa, "
          f"d(p) {np.diff(p)[0]:.0f} Pa")
    print(f"QC negative q        : {n_neg} values clipped to 0 "
          f"({100.0 * n_neg / q.size:.3f} % of the field)")
    print(f"QC below-ground      : {n_below} level/column pairs masked "
          f"({100.0 * n_below / (nlev * nlat * nlon):.3f} %)")
    print(f"ivt_mag   [kg/(m*s)] : {ivt_mag.min():10.3f} .. {ivt_mag.max():10.3f} "
          f"(mean {ivt_mag.mean():8.3f}); max at {lat[jm]:.1f}N {lon[im]:.1f}E")
    print(f"div_ivt [kg/(m^2*s)] : {div_ivt.min():10.3e} .. {div_ivt.max():10.3e} "
          f"(mean {div_ivt.mean():10.3e})")
    print(f"div_mse       [W/m^2]: {div_mse.min():10.3e} .. {div_mse.max():10.3e} "
          f"(mean {div_mse.mean():10.3e})")
    print(f"shear_36n        [m/s]: {shear_36n.min():10.4f} .. {shear_36n.max():10.4f}")
    print(f"shear profile       : column {lat[j0]:.1f}N {lon[i0]:.1f}E "
          f"(index j={j0}, i={i0})")

    # cross-check: thermal-wind shear vs the shear implied by the model's
    # own u profile (they agree aloft; the low-level jet is ageostrophic)
    lnp = np.log(p)
    du_dlnp = np.gradient(u[:, j0, i0], lnp)
    ratio = shear_36n / (-du_dlnp)
    print(f"cross-check shear   : model -du/dlnp {(-du_dlnp).min():.3f} .. "
          f"{(-du_dlnp).max():.3f} m/s; ratio thermal/model "
          f"{ratio.min():.3f} .. {ratio.max():.3f}")

    print(f"saved output.npz    : ivt_mag{ivt_mag.shape} div_ivt{div_ivt.shape} "
          f"div_mse{div_mse.shape} shear_36n{shear_36n.shape}")


if __name__ == "__main__":
    main()
