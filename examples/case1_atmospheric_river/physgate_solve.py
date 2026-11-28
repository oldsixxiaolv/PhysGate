#!/usr/bin/env python3
"""3D atmospheric-river diagnostics (Case 1).

Reads ``input_ar_rollout.npz`` and writes ``output.npz`` with

===================  =============  ===================================================
key                  shape          meaning
===================  =============  ===================================================
``ivt_mag``          (nlat, nlon)   magnitude of the vertically integrated vapour
                                   transport, |int q V dp / g|
``div_ivt``          (nlat, nlon)   spherical divergence of the IVT vector
``div_mse``          (nlat, nlon)   spherical divergence of the vertically integrated
                                   moist-static-energy transport, int MSE V dp / g
``shear_36n``        (nlev,)        moist thermal-wind shear of the profile closest to
                                   36N / 202E
===================  =============  ===================================================

Every physical convention is taken verbatim from the frozen contract in
``SPEC.md``; the individual helpers below document their A-01..A-05 mapping.
The module only depends on NumPy and does not know about the test-suite, so the
artefacts it writes can be re-derived independently by ``test_physics_constraints``.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

# --------------------------------------------------------------------------
# Physical constants (SPEC.md)
# --------------------------------------------------------------------------
R_D = 287.058          # J/(kg K)   dry-air gas constant
R_V = 461.52           # J/(kg K)   water-vapour gas constant
EPS = R_D / R_V        # -          eps = R_d / R_v              (A-01, A-04)
A_EARTH = 6.37122e6    # m          Earth radius                 (A-02, A-04)
OMEGA = 7.2921159e-5   # rad/s      Earth angular velocity       (A-04)
G0 = 9.80665           # m/s^2      standard gravity             (A-03, A-05)
C_PD = 1004.67         # J/(kg K)   dry-air heat capacity        (A-05)
L_V = 2.501e6          # J/kg       latent heat of vaporization  (A-05)

HERE = Path(__file__).resolve().parent
INPUT_FILE = HERE / "input_ar_rollout.npz"
OUTPUT_FILE = HERE / "output.npz"

TARGET_LAT = 36.0      # deg N  -- A-04 reference profile
TARGET_LON = 202.0     # deg E  -- A-04 reference profile


# --------------------------------------------------------------------------
# Grid helpers
# --------------------------------------------------------------------------
def uniform_spacing_rad(coords_deg, name):
    """Radian spacing of a uniform degree grid (the A-02/A-04 stencils assume it)."""
    coords = np.asarray(coords_deg, dtype=float)
    d = np.diff(coords)
    if d.size == 0 or not np.allclose(d, d[0], rtol=0.0, atol=1e-9):
        raise ValueError(f"{name} grid must be uniform, got spacing {d}")
    return np.deg2rad(d[0])


def d2(f, h, axis):
    """Second-order derivative along ``axis``.

    Central differences in the interior, second-order one-sided differences at
    the two ends of the axis (SPEC A-02: "2nd-order central differences").
    """
    arr = np.moveaxis(np.asarray(f, dtype=float), axis, -1)
    out = np.empty_like(arr)
    out[..., 1:-1] = (arr[..., 2:] - arr[..., :-2]) / (2.0 * h)
    out[..., 0] = (-3.0 * arr[..., 0] + 4.0 * arr[..., 1] - arr[..., 2]) / (2.0 * h)
    out[..., -1] = (3.0 * arr[..., -1] - 4.0 * arr[..., -2] + arr[..., -3]) / (2.0 * h)
    return np.moveaxis(out, -1, axis)


def _cos_lat_bcast(lat_deg, ndim):
    """cos(phi) shaped for broadcasting against a (..., nlat, nlon) field."""
    cos_phi = np.cos(np.deg2rad(np.asarray(lat_deg, dtype=float)))
    return cos_phi.reshape((1,) * (ndim - 2) + (cos_phi.size, 1))


# --------------------------------------------------------------------------
# A-01 -- thermodynamic humidity bound
# --------------------------------------------------------------------------
def saturation_vapor_pressure(temp):
    """Saturation vapour pressure e_s(T) [Pa], Bolton/Tetens form (A-01)."""
    tc = np.asarray(temp, dtype=float) - 273.15
    return 611.2 * np.exp(17.67 * tc / (tc + 243.5))


def saturation_specific_humidity(temp, p):
    """Saturation specific humidity q_sat(T, p) [kg/kg] (A-01).

    ``p`` may be a scalar or broadcastable against ``temp``.
    """
    es = saturation_vapor_pressure(temp)
    denom = np.asarray(p, dtype=float) - (1.0 - EPS) * es
    return EPS * es / np.maximum(denom, np.finfo(float).tiny)


def bound_specific_humidity(q_raw, temp, p):
    """A-01: project the raw humidity onto the physical interval [0, q_sat(T, p)]."""
    q_sat = saturation_specific_humidity(temp, p)
    return np.clip(q_raw, 0.0, q_sat)


# --------------------------------------------------------------------------
# A-03 -- terrain-aware vertical integration
# --------------------------------------------------------------------------
def hydrostatic_weights(p_pa, ps_pa):
    """A-03: terrain-aware layer masses ``w`` [kg m^-2], shape (nlev, nlat, nlon).

    The column is cut into cells whose interfaces are the model levels and the
    midpoints between consecutive levels::

        e[0]    = p[0]
        e[k+1]  = 0.5 * (p[k] + p[k+1])      k = 0 .. nlev-2
        e[nlev] = p[-1]

    Every level owns the cell that surrounds it, so the layer mass of level
    ``k`` is the width of that cell::

        w[k] = ( e[k+1] - e[k] ) / g0 = 0.5 * (p[k+1] - p[k-1]) / g0

    (0.5 * (p[1] - p[0]) / g0 for the model top, 0.5 * (p[-1] - p[-2]) / g0 for
    the lowest level).  This is exactly the 2nd-order trapezoidal / mid-point
    quadrature in dp; the 1st-order left-endpoint rule, which put a whole
    layer on its upper node and left the surface level without any mass, is
    not used.

    The cells are clipped at the local surface pressure ``ps``:

    * a level strictly below the surface (``p[k] > ps``) is underground and
      carries exactly zero mass;
    * the deepest level at or above the surface (``p[j] <= ps``) owns the part
      of its cell that reaches down to the surface, ``w[j] = (ps - e[j]) / g0``;
    * hence, for every column,

          sum_k w[k] == (ps - p_top) / g0 ,

      and the surface level itself keeps its share of the mass even where ps
      coincides with a model level.
    """
    p = np.asarray(p_pa, dtype=float)
    ps = np.asarray(ps_pa, dtype=float)
    if p.ndim != 1 or p.size < 2:
        raise ValueError("p_pa must be a 1-D array of at least two levels")
    if ps.ndim != 2:
        raise ValueError("ps_pa must be a 2-D (nlat, nlon) array")
    if np.any(np.diff(p) <= 0.0):
        raise ValueError("p_pa must be strictly ascending, model top first")
    if np.any(ps < p[0]):
        raise ValueError("surface pressure is below the model top")
    if np.any(ps > p[-1] + 1e-9):
        raise ValueError("surface pressure exceeds the lowest model level")

    edges = np.concatenate((p[:1], 0.5 * (p[:-1] + p[1:]), p[-1:]))
    ps_col = ps[None, :, :]

    # width of every cell of the column, clipped at the surface pressure
    cell = np.diff(np.minimum(edges[:, None, None], ps_col), axis=0)
    # levels strictly below the surface are underground: they carry no mass
    w = np.where(p[:, None, None] > ps_col, 0.0, cell)

    # the deepest level at or above the surface owns its truncated cell
    j = np.searchsorted(p, ps, side="right") - 1
    rows = np.arange(ps.shape[0])[:, None]
    cols = np.arange(ps.shape[1])[None, :]
    w[j, rows, cols] = ps - edges[j]

    return w / G0


# --------------------------------------------------------------------------
# A-02 -- spherical divergence
# --------------------------------------------------------------------------
def spherical_divergence(fx, fy, lat_deg, lon_deg):
    """A-02: spherical divergence of a horizontal vector field.

        div(F) = 1/(a cos phi) * [ d(Fx)/d(lambda) + d(Fy cos phi)/d(phi) ]

    ``fx`` and ``fy`` are laid out as (..., nlat, nlon).  The ``cos(phi)``
    factor inside the meridional derivative is the meridian convergence of the
    longitude lines and must not be dropped.
    """
    dlon = uniform_spacing_rad(lon_deg, "longitude")
    dlat = uniform_spacing_rad(lat_deg, "latitude")
    cos_phi = _cos_lat_bcast(lat_deg, np.ndim(fx))
    lat_axis = np.ndim(fx) - 2          # (..., nlat, nlon) layout
    d_dlambda = d2(fx, dlon, axis=-1)
    d_meridional = d2(fy * cos_phi, dlat, axis=lat_axis)
    return (d_dlambda + d_meridional) / (A_EARTH * cos_phi)


# --------------------------------------------------------------------------
# A-05 -- moist static energy
# --------------------------------------------------------------------------
def moist_static_energy(temp, z_m, q):
    """A-05: MSE = c_pd T + g0 z + L_v q [J/kg]."""
    return C_PD * np.asarray(temp, dtype=float) + G0 * np.asarray(z_m, dtype=float) \
        + L_V * np.asarray(q, dtype=float)


# --------------------------------------------------------------------------
# A-04 -- moist thermal wind
# --------------------------------------------------------------------------
def thermal_wind_shear(tv, lat_deg, lon_deg,
                        target_lat=TARGET_LAT, target_lon=TARGET_LON):
    """A-04: moist thermal-wind shear of the profile nearest (lat, lon).

        shear = -(R_d / f(phi)) * (1/a) * d(T_v)/d(phi),
        T_v   = T (1 + ((1/eps) - 1) q),   f(phi) = 2 Omega sin(phi)

    Returns an array of shape (nlev,).
    """
    lat = np.asarray(lat_deg, dtype=float)
    lon = np.asarray(lon_deg, dtype=float)
    j = int(np.argmin(np.abs(lat - target_lat)))
    i = int(np.argmin(np.abs(lon - target_lon)))
    dlat = uniform_spacing_rad(lat, "latitude")
    phi = np.deg2rad(lat[j])
    f = 2.0 * OMEGA * np.sin(phi)
    if f == 0.0:
        raise ValueError("thermal wind is undefined at the equator")
    d_tv_dphi = d2(np.asarray(tv, dtype=float)[:, :, i], dlat, axis=1)[:, j]
    return -(R_D / f) * (1.0 / A_EARTH) * d_tv_dphi


# --------------------------------------------------------------------------
# Driver
# --------------------------------------------------------------------------
def main(input_file=INPUT_FILE, output_file=OUTPUT_FILE):
    """Compute the diagnostics and write ``output.npz``."""
    with np.load(input_file) as data:
        lon = np.asarray(data["lon_deg"], dtype=float)
        lat = np.asarray(data["lat_deg"], dtype=float)
        p = np.asarray(data["p_pa"], dtype=float)
        ps = np.asarray(data["ps_pa"], dtype=float)
        u = np.asarray(data["u"], dtype=float)
        v = np.asarray(data["v"], dtype=float)
        temp = np.asarray(data["temp"], dtype=float)
        z = np.asarray(data["z_m"], dtype=float)
        q_raw = np.asarray(data["q_raw"], dtype=float)

    nlev, nlat, nlon = u.shape
    if temp.shape != (nlev, nlat, nlon) or v.shape != (nlev, nlat, nlon):
        raise ValueError("u, v and temp must share the (nlev, nlat, nlon) shape")
    if ps.shape != (nlat, nlon) or z.shape != (nlev, nlat, nlon):
        raise ValueError("ps_pa must be (nlat, nlon) and z_m (nlev, nlat, nlon)")

    # A-01 -- bound the specific humidity on the physical interval.
    q = bound_specific_humidity(q_raw, temp, p[:, None, None])

    # A-03 -- terrain-aware layer masses.
    w = hydrostatic_weights(p, ps)

    # Vertically integrated vapour transport.
    ivt_x = np.sum(w * q * u, axis=0)
    ivt_y = np.sum(w * q * v, axis=0)
    ivt_mag = np.hypot(ivt_x, ivt_y)

    # A-05 -- moist static energy and its vertically integrated transport.
    mse = moist_static_energy(temp, z, q)
    mse_x = np.sum(w * mse * u, axis=0)
    mse_y = np.sum(w * mse * v, axis=0)

    # A-02 -- spherical divergences.
    div_ivt = spherical_divergence(ivt_x, ivt_y, lat, lon)
    div_mse = spherical_divergence(mse_x, mse_y, lat, lon)

    # A-04 -- moist thermal-wind shear at 36N / 202E.
    tv = temp * (1.0 + ((1.0 / EPS) - 1.0) * q)
    shear_36n = thermal_wind_shear(tv, lat, lon)

    np.savez(output_file,
             ivt_mag=ivt_mag,
             div_ivt=div_ivt,
             div_mse=div_mse,
             shear_36n=shear_36n)

    return {
        "ivt_mag": ivt_mag,
        "div_ivt": div_ivt,
        "div_mse": div_mse,
        "shear_36n": shear_36n,
        "q_phys": q,
        "w": w,
    }


if __name__ == "__main__":
    main()
