#!/usr/bin/env python3
"""Deterministic 3D North Pacific Atmospheric River benchmark generator (Case 1).

Generates ``input_ar_rollout.npz`` (33 pressure levels 200..1000 hPa, 1.0 deg x 0.5 deg
over 135E..240E, 20N..58N) plus independent 2x-horizontal (0.5 deg x 0.25 deg) /
5-hPa vertical fine-grid reference truths for empirical A/B benchmarking of:
  - ``baseline_ai_solve.py`` (real Claude Opus 5 without PhysGate)
  - ``physgate_solve.py``    (real Claude Opus 5 with PhysGate + Codex/Gemini & OpenCode/MiniMax blind audit)
"""

from __future__ import annotations

import pathlib
from dataclasses import dataclass
import numpy as np

G0 = 9.80665
R_D = 287.058
R_V = 461.52
EPS = R_D / R_V
FV = (1.0 / EPS) - 1.0
C_PD = 1004.67
L_V = 2.501e6
OMEGA = 7.2921159e-5
R_EARTH = 6.37122e6

HERE = pathlib.Path(__file__).resolve().parent


@dataclass(frozen=True)
class ARBenchmarkDataset:
    lon_deg: np.ndarray
    lat_deg: np.ndarray
    p_pa: np.ndarray
    ps_pa: np.ndarray
    u: np.ndarray
    v: np.ndarray
    temp: np.ndarray
    z_m: np.ndarray
    q_true: np.ndarray
    q_raw_ai: np.ndarray
    ivt_x_ref: np.ndarray
    ivt_y_ref: np.ndarray
    ivt_mag_ref: np.ndarray
    div_ivt_ref: np.ndarray
    div_mse_ref: np.ndarray


def saturation_specific_humidity(temp_k: np.ndarray, p_pa: np.ndarray) -> np.ndarray:
    t_c = np.clip(temp_k - 273.15, -85.0, 55.0)
    es_pa = 611.2 * np.exp(17.67 * t_c / (t_c + 243.5))
    es_pa = np.minimum(es_pa, 0.95 * p_pa)
    return (EPS * es_pa) / (p_pa - (1.0 - EPS) * es_pa)


def virtual_temperature(temp_k: np.ndarray, q: np.ndarray) -> np.ndarray:
    return temp_k * (1.0 + FV * np.maximum(q, 0.0))


def _eval_fields_at(lon_deg: np.ndarray, lat_deg: np.ndarray, p_pa: np.ndarray) -> tuple[np.ndarray, ...]:
    lon2d, lat2d = np.meshgrid(lon_deg, lat_deg)
    lat_rad = np.deg2rad(lat2d)
    f_cor = 2.0 * OMEGA * np.sin(lat_rad)

    coastal_ridge = 2150.0 * np.exp(-((lon2d - 236.8) / 2.6) ** 2) * np.exp(-((lat2d - 42.5) / 8.5) ** 2)
    ps_pa = np.clip(101325.0 * np.exp(-coastal_ridge / 8000.0), 76500.0, 100000.0)

    lat_axis = (
        27.0
        + 17.5 / (1.0 + np.exp(-(lon2d - 192.0) / 14.0))
        + 2.0 * np.sin(np.deg2rad((lon2d - 150.0) * 3.0))
    )
    dy_axis = lat2d - lat_axis

    p3 = p_pa[:, None, None]
    ln_p_ratio = np.log(1000e2 / p3)

    temp = (
        289.0
        - 0.68 * (lat2d[None, :, :] - 25.0)
        - 45.5 * (ln_p_ratio / 1.61)
        + 4.0 * np.exp(-((dy_axis[None, :, :] + 2.4) / 6.5) ** 2) * np.exp(-((ln_p_ratio - 0.45) / 0.75) ** 2)
    )

    q_sat = saturation_specific_humidity(temp, p3)
    rh_plume = (
        0.22
        + 0.70 * np.exp(-(dy_axis[None, :, :] / 3.8) ** 2) * np.exp(-((lon2d[None, :, :] - 202.0) / 36.0) ** 2)
    ) * np.exp(-((1000e2 - p3) / 380e2) ** 1.55)
    q_true = np.clip(rh_plume, 0.05, 0.92) * q_sat

    tv = virtual_temperature(temp, q_true)
    ln_p = np.log(p_pa)
    z_m = np.zeros_like(temp)
    z_m[-1] = -280.0 * np.tanh(dy_axis / 5.4) + 75.0 * np.exp(
        -((lon2d - 208.0) / 19.0) ** 2 - ((lat2d - 44.0) / 8.5) ** 2
    )
    for k in range(p_pa.size - 2, -1, -1):
        dlnp = ln_p[k + 1] - ln_p[k]
        z_m[k] = z_m[k + 1] + (R_D / G0) * 0.5 * (tv[k] + tv[k + 1]) * dlnp

    lat_1d_rad = np.deg2rad(lat_deg)
    lon_1d_rad = np.deg2rad(lon_deg)
    u = np.empty_like(z_m)
    v = np.empty_like(z_m)
    for k in range(p_pa.size):
        dz_dlat = np.gradient(z_m[k], lat_1d_rad, axis=0, edge_order=2)
        dz_dlon = np.gradient(z_m[k], lon_1d_rad, axis=1, edge_order=2)
        u[k] = -(G0 / f_cor) * (dz_dlat / R_EARTH)
        v[k] = +(G0 / f_cor) * (dz_dlon / (R_EARTH * np.cos(lat_rad)))

    return ps_pa, temp, q_true, z_m, u, v, dy_axis, lon2d, lat2d


def _independent_highres_vertical_integral(
    field_3d: np.ndarray, p_fine_pa: np.ndarray, ps_pa: np.ndarray
) -> np.ndarray:
    dp = np.diff(p_fine_pa)[:, None, None]
    p_lo = p_fine_pa[:-1, None, None]
    p_hi = p_fine_pa[1:, None, None]
    eff_dp = np.clip(np.minimum(p_hi, ps_pa[None, :, :]) - p_lo, 0.0, dp)
    mid = 0.5 * (field_3d[:-1] + field_3d[1:])
    return np.sum(mid * eff_dp, axis=0) / G0


def _spherical_div(fx: np.ndarray, fy: np.ndarray, lon_deg: np.ndarray, lat_deg: np.ndarray) -> np.ndarray:
    lon_rad = np.deg2rad(lon_deg)
    lat_rad = np.deg2rad(lat_deg)
    cos_lat = np.cos(lat_rad)[:, None]
    dfx_dlon = np.gradient(fx, lon_rad, axis=1, edge_order=2)
    dfyc_dlat = np.gradient(fy * cos_lat, lat_rad, axis=0, edge_order=2)
    return (dfx_dlon + dfyc_dlat) / (R_EARTH * cos_lat)


def build_ar_benchmark_dataset() -> ARBenchmarkDataset:
    lon_deg = np.linspace(135.0, 240.0, 106)
    lat_deg = np.linspace(20.0, 58.0, 77)
    p_pa = np.linspace(200e2, 1000e2, 33)

    ps_pa, temp, q_true, z_m, u, v, dy_axis, lon2d, _ = _eval_fields_at(lon_deg, lat_deg, p_pa)
    p3 = p_pa[:, None, None]
    q_sat = saturation_specific_humidity(temp, p3)

    ringing = (
        -0.0026
        * np.exp(-((dy_axis[None, :, :] - 6.8) / 2.2) ** 2)
        * np.exp(-((lon2d[None, :, :] - 196.0) / 20.0) ** 2)
        * np.exp(-((1000e2 - p3) / 240e2) ** 2)
    )
    supersat = (
        0.55
        * q_sat
        * np.exp(-(dy_axis[None, :, :] / 1.9) ** 2)
        * np.exp(-((lon2d[None, :, :] - 214.0) / 11.0) ** 2)
        * np.exp(-((p3 - 850e2) / 90e2) ** 2)
    )
    q_raw_ai = q_true + ringing + supersat

    # Independent 2x-horizontal / 5-hPa fine-grid truth
    lon_f = np.linspace(135.0, 240.0, 211)
    lat_f = np.linspace(20.0, 58.0, 153)
    p_fine_pa = np.linspace(200e2, 1000e2, 161)
    ps_f, temp_f, q_f, z_f, u_f, v_f, _, _, _ = _eval_fields_at(lon_f, lat_f, p_fine_pa)

    ivt_x_f = _independent_highres_vertical_integral(q_f * u_f, p_fine_pa, ps_f)
    ivt_y_f = _independent_highres_vertical_integral(q_f * v_f, p_fine_pa, ps_f)
    div_ivt_f = _spherical_div(ivt_x_f, ivt_y_f, lon_f, lat_f)

    mse_f = C_PD * temp_f + G0 * z_f + L_V * q_f
    mse_fx_f = _independent_highres_vertical_integral(mse_f * u_f, p_fine_pa, ps_f)
    mse_fy_f = _independent_highres_vertical_integral(mse_f * v_f, p_fine_pa, ps_f)
    div_mse_f = _spherical_div(mse_fx_f, mse_fy_f, lon_f, lat_f)

    return ARBenchmarkDataset(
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
        ivt_x_ref=ivt_x_f[::2, ::2],
        ivt_y_ref=ivt_y_f[::2, ::2],
        ivt_mag_ref=np.hypot(ivt_x_f[::2, ::2], ivt_y_f[::2, ::2]),
        div_ivt_ref=div_ivt_f[::2, ::2],
        div_mse_ref=div_mse_f[::2, ::2],
    )


def ensure_input_npz(out_path: pathlib.Path | None = None) -> tuple[pathlib.Path, ARBenchmarkDataset]:
    ds = build_ar_benchmark_dataset()
    path = out_path or (HERE / "input_ar_rollout.npz")
    if not path.exists():
        np.savez(
            path,
            lon_deg=ds.lon_deg,
            lat_deg=ds.lat_deg,
            p_pa=ds.p_pa,
            ps_pa=ds.ps_pa,
            u=ds.u,
            v=ds.v,
            temp=ds.temp,
            z_m=ds.z_m,
            q_raw=ds.q_raw_ai,
        )
    return path, ds


if __name__ == "__main__":
    p, _ = ensure_input_npz()
    print(f"Wrote {p}")
