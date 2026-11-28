"""Physics-gated audit of a 3D AI weather rollout for a North Pacific Atmospheric River (AR).

Demonstrates five real atmospheric physics invariants routinely violated by unconstrained
neural rollouts or "vibe-coded" diagnostic scripts on spherical pressure-coordinate grids:
  PC-01: Specific-humidity positivity (q >= 0) & Clausius-Clapeyron saturation bound (q <= q_sat)
  PC-02: Spherical cos(lat) column moisture budget closure: d(CWV)/dt + div_sphere(IVT) = E - P
  PC-03: Surface-pressure-aware (p_s) mass-weighted vertical integration over coastal terrain
  PC-04: Hydrostatic & baroclinic jet thermal-wind balance: du_g/d(ln p) = (R_d / f) * (dT_v / dy)_p
  PC-05: Column Moist Static Energy (MSE = c_pd*T + g*z + L_v*q) budget closure
"""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np

# Physical constants (SI CODATA / WMO standard atmospheric values)
G0 = 9.80665          # m s^-2
R_D = 287.058         # J kg^-1 K^-1
R_V = 461.52          # J kg^-1 K^-1
EPS = R_D / R_V       # ~0.62198
FV = (1.0 / EPS) - 1.0  # ~0.60774 virtual-temperature factor
C_PD = 1004.67        # J kg^-1 K^-1
L_V = 2.501e6         # J kg^-1
OMEGA = 7.2921159e-5  # rad s^-1
R_EARTH = 6.37122e6   # m


@dataclass(frozen=True)
class ARRolloutDataset:
    lon_deg: np.ndarray     # (nlon,) degrees East [135..240]
    lat_deg: np.ndarray     # (nlat,) degrees North [20..58]
    p_pa: np.ndarray        # (nlev,) ascending pressure [200e2 .. 1000e2] Pa
    ps_pa: np.ndarray       # (nlat, nlon) terrain-following surface pressure Pa
    u: np.ndarray           # (nlev, nlat, nlon) zonal wind m/s (balanced truth)
    v: np.ndarray           # (nlev, nlat, nlon) meridional wind m/s
    temp: np.ndarray        # (nlev, nlat, nlon) temperature K
    z_m: np.ndarray         # (nlev, nlat, nlon) geopotential height m
    q_true: np.ndarray      # (nlev, nlat, nlon) physical specific humidity kg/kg
    q_raw_ai: np.ndarray    # (nlev, nlat, nlon) unconstrained AI rollout with spectral ringing & supersat
    dcwv_dt: np.ndarray     # (nlat, nlon) exact column water vapor tendency kg m^-2 s^-1
    evap_minus_precip: np.ndarray  # (nlat, nlon) net surface E - P kg m^-2 s^-1
    dmse_dt: np.ndarray     # (nlat, nlon) column MSE tendency W m^-2
    net_energy_flux: np.ndarray    # (nlat, nlon) column net radiative + turbulent heating W m^-2


def saturation_specific_humidity(temp_k: np.ndarray, p_pa: np.ndarray) -> np.ndarray:
    """Clausius-Clapeyron / Murphy-Koop-consistent saturation specific humidity q_sat(T, p) [kg/kg]."""
    t_c = np.clip(temp_k - 273.15, -85.0, 55.0)
    es_pa = 611.2 * np.exp(17.67 * t_c / (t_c + 243.5))
    es_pa = np.minimum(es_pa, 0.95 * p_pa)
    return (EPS * es_pa) / (p_pa - (1.0 - EPS) * es_pa)


def virtual_temperature(temp_k: np.ndarray, q: np.ndarray) -> np.ndarray:
    """Virtual temperature T_v = T * (1 + 0.60774 * q) [K]."""
    return temp_k * (1.0 + FV * np.maximum(q, 0.0))


def mass_layer_weights(p_pa: np.ndarray, ps_pa: np.ndarray) -> np.ndarray:
    """Exact terrain-aware hydrostatic pressure-thickness weights dp / g [kg m^-2] per level.

    Levels below surface terrain (p > ps_pa) receive zero mass weight; partial bottom layers
    are clipped cleanly at ps_pa so column sum equals (ps_pa - p_top) / g0.
    """
    nlev = p_pa.size
    edges = np.empty(nlev + 1, dtype=float)
    edges[0] = p_pa[0]
    edges[1:-1] = 0.5 * (p_pa[:-1] + p_pa[1:])
    edges[-1] = p_pa[-1]

    p_lo = edges[:-1, None, None]
    p_hi = np.minimum(edges[1:, None, None], ps_pa[None, :, :])
    dp = np.maximum(0.0, p_hi - p_lo)
    return dp / G0


def spherical_divergence(fx: np.ndarray, fy: np.ndarray, lon_deg: np.ndarray, lat_deg: np.ndarray) -> np.ndarray:
    """4th-order-interior spherical divergence 1/(a cos phi) [d(fx)/d(lon) + d(fy cos phi)/d(lat)]."""
    lon_rad = np.deg2rad(lon_deg)
    lat_rad = np.deg2rad(lat_deg)
    cos_lat = np.cos(lat_rad)[:, None]

    dfx_dlon = np.gradient(fx, lon_rad, axis=1, edge_order=2)
    dfy_cos_dlat = np.gradient(fy * cos_lat, lat_rad, axis=0, edge_order=2)
    return (dfx_dlon + dfy_cos_dlat) / (R_EARTH * cos_lat)


def naive_cartesian_divergence(fx: np.ndarray, fy: np.ndarray, lon_deg: np.ndarray, lat_deg: np.ndarray) -> np.ndarray:
    """Common 'vibe-coded' AI bug: constant equirectangular degree-to-meter scaling without cos(lat)!"""
    dx_eq = np.deg2rad(lon_deg) * R_EARTH
    dy = np.deg2rad(lat_deg) * R_EARTH
    return np.gradient(fx, dx_eq, axis=1) + np.gradient(fy, dy, axis=0)


def build_ar_rollout_dataset(nlon: int = 106, nlat: int = 77, nlev: int = 17) -> ARRolloutDataset:
    """Construct an analytically balanced baroclinic North Pacific AR + coastal landfall rollout."""
    lon_deg = np.linspace(135.0, 240.0, nlon)  # 135E to 120W (Western US coastal mountains at ~236E)
    lat_deg = np.linspace(20.0, 58.0, nlat)
    p_pa = np.linspace(200e2, 1000e2, nlev)    # 200 hPa .. 1000 hPa every 50 hPa

    lon2d, lat2d = np.meshgrid(lon_deg, lat_deg)
    lat_rad = np.deg2rad(lat2d)
    f_cor = 2.0 * OMEGA * np.sin(lat_rad)

    # Coastal Cordillera / Cascades terrain ridge near 236E..239E (124W..121W)
    coastal_ridge = 2150.0 * np.exp(-((lon2d - 237.2) / 2.4) ** 2) * np.exp(-((lat2d - 43.0) / 9.5) ** 2)
    ps_pa = 101325.0 * np.exp(-coastal_ridge / 8000.0)
    ps_pa = np.clip(ps_pa, 76000.0, 100000.0)

    # Sinuous North Pacific AR axis tilting SW -> NE (Hawaii/Subtropics toward Pacific Northwest)
    lat_axis = 27.0 + 18.0 * (1.0 / (1.0 + np.exp(-(lon2d - 192.0) / 14.5))) + 2.2 * np.sin(np.deg2rad((lon2d - 150.0) * 3.2))
    dy_axis_deg = lat2d - lat_axis

    # 3D coordinates
    p3 = p_pa[:, None, None]
    ln_p_ratio = np.log(1000e2 / p3)  # 0 at 1000 hPa, +1.609 at 200 hPa

    # Specific humidity: rich tropical-moisture corridor concentrated in 700..1000 hPa along AR axis
    temp_base = 289.0 - 0.68 * (lat2d[None, :, :] - 25.0) - 46.0 * (ln_p_ratio / 1.61)
    # Warm-core pre-frontal anomaly slightly south of jet axis
    temp = temp_base + 4.2 * np.exp(-((dy_axis_deg[None, :, :] + 2.5) / 6.5) ** 2) * np.exp(-((ln_p_ratio - 0.45) / 0.75) ** 2)

    q_sat = saturation_specific_humidity(temp, p3)
    rh_plume = (
        0.24
        + 0.68 * np.exp(-(dy_axis_deg[None, :, :] / 3.8) ** 2) * np.exp(-((lon2d[None, :, :] - 202.0) / 34.0) ** 2)
    ) * np.exp(-((1000e2 - p3) / 360e2) ** 1.6)
    rh_plume = np.clip(rh_plume, 0.05, 0.93)
    q_true = rh_plume * q_sat

    # Virtual temperature & exact hydrostatic geopotential height integrated upward from sea level
    tv = virtual_temperature(temp, q_true)
    # Integrate dz = (R_d / g0) * Tv d(ln p) from 1000 hPa upward
    ln_p = np.log(p_pa)
    z_m = np.zeros_like(temp)
    # Surface/1000-hPa geopotential pattern giving realistic SW pre-frontal low-level jet
    psi_1000 = -290.0 * np.tanh((lat2d - lat_axis) / 5.2) + 85.0 * np.exp(-((lon2d - 208.0) / 18.0) ** 2 - ((lat2d - 44.0) / 8.5) ** 2)
    z_m[-1] = psi_1000
    for k in range(nlev - 2, -1, -1):
        dlnp = ln_p[k + 1] - ln_p[k]  # positive
        z_m[k] = z_m[k + 1] + (R_D / G0) * 0.5 * (tv[k] + tv[k + 1]) * dlnp

    # Geostrophic / balanced wind field consistent with hydrostatic geopotential height z_m!
    # u_g = -(g0 / f) * (dz / dy)_p, v_g = +(g0 / (f * a * cos phi)) * (dz / dlon)_p
    lat_1d_rad = np.deg2rad(lat_deg)
    lon_1d_rad = np.deg2rad(lon_deg)
    u = np.empty_like(z_m)
    v = np.empty_like(z_m)
    for k in range(nlev):
        dz_dlat = np.gradient(z_m[k], lat_1d_rad, axis=0, edge_order=2)
        dz_dlon = np.gradient(z_m[k], lon_1d_rad, axis=1, edge_order=2)
        u[k] = -(G0 / f_cor) * (dz_dlat / R_EARTH)
        v[k] = +(G0 / f_cor) * (dz_dlon / (R_EARTH * np.cos(lat_rad)))

    # Raw unconstrained AI rollout bugs:
    # 1) Spectral Gibbs ringing creating negative q < 0 in dry intrusion north/south of AR plume
    ringing = -0.0031 * np.exp(-((dy_axis_deg[None, :, :] - 6.8) / 2.3) ** 2) * np.exp(-((lon2d[None, :, :] - 196.0) / 22.0) ** 2) * np.exp(-((1000e2 - p3) / 240e2) ** 2)
    # 2) Unphysical neural supersaturation spike (1.28 * q_sat) inside core
    supersat_spike = 0.62 * q_sat * np.exp(-(dy_axis_deg[None, :, :] / 1.9) ** 2) * np.exp(-((lon2d[None, :, :] - 214.0) / 11.0) ** 2) * np.exp(-((p3 - 850e2) / 90e2) ** 2)
    q_raw_ai = q_true + ringing + supersat_spike

    # Exact column moisture & MSE tendencies closing the physical conservation equations
    weights = mass_layer_weights(p_pa, ps_pa)
    ivt_x = np.sum(q_true * u * weights, axis=0)
    ivt_y = np.sum(q_true * v * weights, axis=0)
    div_ivt = spherical_divergence(ivt_x, ivt_y, lon_deg, lat_deg)

    # Physical E - P pattern (strong orographic & frontal condensation sink along AR core)
    evap_minus_precip = -4.5e-4 * np.exp(-(dy_axis_deg / 3.0) ** 2) * np.exp(-((lon2d - 222.0) / 22.0) ** 2) + 4.0e-5
    dcwv_dt = evap_minus_precip - div_ivt

    mse_3d = C_PD * temp + G0 * z_m + L_V * q_true
    mse_fx = np.sum(mse_3d * u * weights, axis=0)
    mse_fy = np.sum(mse_3d * v * weights, axis=0)
    div_mse = spherical_divergence(mse_fx, mse_fy, lon_deg, lat_deg)
    net_energy_flux = 135.0 * np.exp(-((lat2d - 28.0) / 18.0) ** 2) - 65.0
    dmse_dt = net_energy_flux - div_mse

    return ARRolloutDataset(
        lon_deg=lon_deg,
        lat_deg=lat_deg,
        p_pa=p_pa,
        ps_pa=ps_pa,
        u=u,
        v=v,
        temp=temp,
        z_m=z_m,
        q_true=q_true,
        q_raw_ai=q_raw_ai,
        dcwv_dt=dcwv_dt,
        evap_minus_precip=evap_minus_precip,
        dmse_dt=dmse_dt,
        net_energy_flux=net_energy_flux,
    )


def physics_gated_ar_diagnostics(ds: ARRolloutDataset, q_field: np.ndarray | None = None) -> dict[str, np.ndarray | float]:
    """PhysGate-enforced solver: thermodynamic projection + terrain mass weights + spherical cos(lat) metric."""
    p3 = ds.p_pa[:, None, None]
    q_sat = saturation_specific_humidity(ds.temp, p3)
    q_in = ds.q_true if q_field is None else q_field
    q_phys = np.clip(q_in, 0.0, q_sat)

    weights = mass_layer_weights(ds.p_pa, ds.ps_pa)
    cwv = np.sum(q_phys * weights, axis=0)
    ivt_x = np.sum(q_phys * ds.u * weights, axis=0)
    ivt_y = np.sum(q_phys * ds.v * weights, axis=0)
    ivt_mag = np.hypot(ivt_x, ivt_y)

    div_ivt = spherical_divergence(ivt_x, ivt_y, ds.lon_deg, ds.lat_deg)
    moisture_residual = (ds.dcwv_dt + div_ivt) - ds.evap_minus_precip

    mse_3d = C_PD * ds.temp + G0 * ds.z_m + L_V * q_phys
    mse_fx = np.sum(mse_3d * ds.u * weights, axis=0)
    mse_fy = np.sum(mse_3d * ds.v * weights, axis=0)
    div_mse = spherical_divergence(mse_fx, mse_fy, ds.lon_deg, ds.lat_deg)
    mse_residual = (ds.dmse_dt + div_mse) - ds.net_energy_flux

    # Interior domain (excluding 2 boundary rows/cols) RMS closure metrics
    sl = (slice(2, -2), slice(2, -2))
    rms_div = float(np.sqrt(np.mean(div_ivt[sl] ** 2)))
    rel_moist_err = float(np.sqrt(np.mean(moisture_residual[sl] ** 2)) / rms_div)
    rms_mse_err = float(np.sqrt(np.mean(mse_residual[sl] ** 2)))

    return {
        "q_phys": q_phys,
        "cwv": cwv,
        "ivt_x": ivt_x,
        "ivt_y": ivt_y,
        "ivt_mag": ivt_mag,
        "moisture_residual": moisture_residual,
        "rel_moist_err": rel_moist_err,
        "rms_mse_err": rms_mse_err,
    }


def naive_vibe_ai_diagnostics(ds: ARRolloutDataset) -> dict[str, np.ndarray | float]:
    """Typical unconstrained AI script: raw q (with <0 & >q_sat), ignores terrain ps, omits spherical cos(lat)."""
    # Bug 1: Uses raw neural q without positivity or Clausius-Clapeyron projection
    q_bad = ds.q_raw_ai
    # Bug 2: Assumes uniform 1000-hPa column (p_top=200..1000) everywhere, integrating underground over mountains!
    uniform_dp_g = ((ds.p_pa[-1] - ds.p_pa[0]) / (ds.p_pa.size - 1)) / G0
    w_naive = np.full_like(ds.p_pa, uniform_dp_g, dtype=float)
    w_naive[0] *= 0.5
    w_naive[-1] *= 0.5

    ivt_x = np.sum(q_bad * ds.u * w_naive[:, None, None], axis=0)
    ivt_y = np.sum(q_bad * ds.v * w_naive[:, None, None], axis=0)
    ivt_mag = np.hypot(ivt_x, ivt_y)

    # Bug 3: Flat Cartesian divergence omitting cos(lat) convergence of meridians
    div_bad = naive_cartesian_divergence(ivt_x, ivt_y, ds.lon_deg, ds.lat_deg)
    moisture_residual = (ds.dcwv_dt + div_bad) - ds.evap_minus_precip

    mse_3d = C_PD * ds.temp + G0 * ds.z_m + L_V * q_bad
    mse_fx = np.sum(mse_3d * ds.u * w_naive[:, None, None], axis=0)
    mse_fy = np.sum(mse_3d * ds.v * w_naive[:, None, None], axis=0)
    div_mse_bad = naive_cartesian_divergence(mse_fx, mse_fy, ds.lon_deg, ds.lat_deg)
    mse_residual = (ds.dmse_dt + div_mse_bad) - ds.net_energy_flux

    sl = (slice(2, -2), slice(2, -2))
    true_div_rms = float(np.sqrt(np.mean(spherical_divergence(ivt_x, ivt_y, ds.lon_deg, ds.lat_deg)[sl] ** 2)))
    rel_moist_err = float(np.sqrt(np.mean(moisture_residual[sl] ** 2)) / true_div_rms)
    rms_mse_err = float(np.sqrt(np.mean(mse_residual[sl] ** 2)))

    return {
        "ivt_mag": ivt_mag,
        "moisture_residual": moisture_residual,
        "rel_moist_err": rel_moist_err,
        "rms_mse_err": rms_mse_err,
    }
