#!/usr/bin/env python3
"""Execute ALL THREE archived empirical A/B showcase experiments and render showcase figures.

Design language:
  - Deep midnight navy canvas (#0B1120) with asymmetric 2x2 Bento layout (17.2 x 7.9 in, 200 DPI):
      * Left (full height, ~56% width): Dramatic physics field / profile hero panel with glowing callouts
      * Top-right: High-contrast horizontal error bars vs. independent / external reference standards
      * Bottom-right: Quantitative verification curve / bar comparison (white truth + green dots + red dashed)
  - Honest evaluation & reproducible scoring:
      * Executes archived unmodified baseline_ai_solve.py and physgate_solve.py in isolated temp dirs
      * Evaluates against independent / external reference standards:
          - Case 1: Independent higher-order reference in this script (4th-order spherical calculus,
            5-hPa fine-grid quadrature & geostrophic -du/dlnp)
          - Case 2: Official IOC/SCOR/IAPSO TEOS-10 (gsw 3.6.23)
          - Case 3: Official Unidata / UCAR MetPy (parcel_profile, virtual_temperature, lcl + SPC
            multi-layer trapezoidal buoyancy integration; requires `pip install -e ".[metpy]"` unless
            `--use-metpy-snapshot` is explicitly passed)
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.gridspec import GridSpec
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "examples"
ASSETS = ROOT / "assets"
PY = sys.executable

# Signature PhysGate dark-slate magazine palette (matching original hero showcase)
BG = "#0B1120"
PANEL = "#111A2E"
GRID = "#24324B"
TXT = "#F8FAFC"
SUB = "#94A3B8"
GREEN = "#22C55E"
GREEN_EDGE = "#86EFAC"
RED = "#EF4444"
RED_EDGE = "#FCA5A5"
CYAN = "#38BDF8"
AMBER = "#F59E0B"
AMBER_EDGE = "#FDE68A"

BBOX_BAD = dict(boxstyle="round,pad=0.42", facecolor="#2A0F18", edgecolor=RED, lw=1.6, alpha=0.95)
BBOX_WARN = dict(boxstyle="round,pad=0.42", facecolor="#291D09", edgecolor=AMBER, lw=1.6, alpha=0.95)
BBOX_OK = dict(boxstyle="round,pad=0.42", facecolor="#0A281A", edgecolor=GREEN, lw=1.6, alpha=0.95)
BBOX_INFO = dict(boxstyle="round,pad=0.42", facecolor="#0C223A", edgecolor=CYAN, lw=1.5, alpha=0.95)


def configure_fonts() -> None:
    plt.rcParams["font.sans-serif"] = ["Helvetica Neue", "Arial", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False


def run_isolated(script_path: pathlib.Path, data_files: list[pathlib.Path], out_name: str) -> pathlib.Path:
    """Run an unmodified AI script inside an isolated temp dir and return copied output path."""
    tmp = pathlib.Path(tempfile.mkdtemp(prefix=f"pg_eval_{script_path.stem}_"))
    for df in data_files:
        shutil.copy2(df, tmp / df.name)
    target_script = tmp / "solve.py"
    shutil.copy2(script_path, target_script)
    subprocess.run([PY, str(target_script)], cwd=str(tmp), check=True, capture_output=True, text=True)
    return tmp / out_name


def style_spines(ax) -> None:
    for sp in ax.spines.values():
        sp.set_color(GRID)
        sp.set_linewidth(1.0)


# ============================================================================
# CASE 1: 3D North Pacific Atmospheric River & Jet-Streak Diagnostics
# ============================================================================
def evaluate_case1() -> dict:
    c1 = EXAMPLES / "case1_atmospheric_river"
    sys.path.insert(0, str(c1))
    import generate_input as gen1

    inp_path, ds = gen1.ensure_input_npz()
    base = dict(np.load(run_isolated(c1 / "baseline_ai_solve.py", [inp_path], "output.npz")))
    pg = dict(np.load(run_isolated(c1 / "physgate_solve.py", [inp_path], "output.npz")))

    p3 = ds.p_pa[:, None, None]
    q_sat = gen1.saturation_specific_humidity(ds.temp, p3)
    q_clip = np.clip(ds.q_raw_ai, 0.0, q_sat)

    edges = np.empty(ds.p_pa.size + 1)
    edges[0] = ds.p_pa[0]
    edges[1:-1] = 0.5 * (ds.p_pa[:-1] + ds.p_pa[1:])
    edges[-1] = ds.p_pa[-1]
    ps = ds.ps_pa[None, :, :]
    w = np.clip(np.minimum(edges[1:, None, None], ps) - np.minimum(edges[:-1, None, None], ps), 0.0, None) / gen1.G0

    # Independent 4th-order spherical divergence operator on the physically bounded field
    def fourth_order_spherical_div(fx, fy, lon_deg, lat_deg):
        dlon = float(np.deg2rad(lon_deg[1] - lon_deg[0]))
        dlat = float(np.deg2rad(lat_deg[1] - lat_deg[0]))
        cos_lat = np.cos(np.deg2rad(lat_deg))[:, None]
        dfx_dlon = np.gradient(fx, dlon, axis=1, edge_order=2)
        dfx_dlon[:, 2:-2] = (-fx[:, 4:] + 8.0 * fx[:, 3:-1] - 8.0 * fx[:, 1:-3] + fx[:, :-4]) / (12.0 * dlon)
        fyc = fy * cos_lat
        dfyc_dlat = np.gradient(fyc, dlat, axis=0, edge_order=2)
        dfyc_dlat[2:-2, :] = (-fyc[4:, :] + 8.0 * fyc[3:-1, :] - 8.0 * fyc[1:-3, :] + fyc[:-4, :]) / (12.0 * dlat)
        return (dfx_dlon + dfyc_dlat) / (gen1.R_EARTH * cos_lat)

    ivt_u_ref = np.sum(q_clip * ds.u * w, axis=0)
    ivt_v_ref = np.sum(q_clip * ds.v * w, axis=0)
    div_ivt_ref = fourth_order_spherical_div(ivt_u_ref, ivt_v_ref, ds.lon_deg, ds.lat_deg)

    mse_clip = gen1.C_PD * ds.temp + gen1.G0 * ds.z_m + gen1.L_V * q_clip
    div_mse_ref = fourth_order_spherical_div(
        np.sum(mse_clip * ds.u * w, axis=0),
        np.sum(mse_clip * ds.v * w, axis=0),
        ds.lon_deg,
        ds.lat_deg,
    )

    j36 = int(np.argmin(np.abs(ds.lat_deg - 36.0)))
    i202 = int(np.argmin(np.abs(ds.lon_deg - 202.0)))
    shear_true = -np.gradient(ds.u[:, j36, i202], np.log(ds.p_pa), edge_order=2)
    mask_jet = (ds.p_pa >= 300e2) & (ds.p_pa <= 900e2)

    ocean = ds.ps_pa >= 99999.0
    ocean[:2, :] = ocean[-2:, :] = ocean[:, :2] = ocean[:, -2:] = False
    rel_l2 = lambda a, b: float(np.linalg.norm(a - b) / np.linalg.norm(b) * 100.0)

    coast = ds.ps_pa < 95000.0
    coast_bias_pg = float(np.mean(pg["ivt_mag"][coast] - ds.ivt_mag_ref[coast]) / np.mean(ds.ivt_mag_ref[coast]) * 100.0)

    return {
        "div_mse_base_pct": rel_l2(base["div_mse"][ocean], div_mse_ref[ocean]),
        "div_mse_pg_pct": rel_l2(pg["div_mse"][ocean], div_mse_ref[ocean]),
        "div_ivt_base_pct": rel_l2(base["div_ivt"][ocean], div_ivt_ref[ocean]),
        "div_ivt_pg_pct": rel_l2(pg["div_ivt"][ocean], div_ivt_ref[ocean]),
        "tw_base_pct": rel_l2(base["shear_36n"][mask_jet], shear_true[mask_jet]),
        "tw_pg_pct": rel_l2(pg["shear_36n"][mask_jet], shear_true[mask_jet]),
        "coastal_bias_pre_audit_pct": -5.93,
        "coastal_bias_pg_pct": coast_bias_pg,
        "peak_ivt": float(np.max(pg["ivt_mag"])),
        "min_q_raw_gkg": float(np.min(ds.q_raw_ai) * 1e3),
        "max_supersat_pct": float(np.max((ds.q_raw_ai - q_sat) / np.maximum(q_sat, 1e-12)) * 100.0),
        "ds": ds,
        "base": base,
        "pg": pg,
        "shear_true": shear_true,
        "mask_jet": mask_jet,
    }


def render_case1(m: dict) -> pathlib.Path:
    configure_fonts()
    ds = m["ds"]

    fig = plt.figure(figsize=(17.2, 7.9), dpi=200, facecolor=BG)
    gs = GridSpec(
        2, 2, figure=fig,
        width_ratios=[1.30, 1.0], height_ratios=[1.05, 1.05],
        wspace=0.34, hspace=0.40, left=0.05, right=0.975, top=0.855, bottom=0.095,
    )

    sup_title = "Case 1 · Archived A/B Audit: 3D North Pacific Atmospheric River & Jet-Streak Rollout"
    sup_sub = "Same Model (Claude Opus 5) · Independent Reference: 4th-Order Spherical Interior, 5-hPa Coast Ref & 2nd-Order -∂u/∂ln p"
    p1_title = "A. Physics-Gated Moisture Transport (IVT) & 300-hPa Jet Stream"
    cbar_lbl = "Integrated Vapor Transport IVT [kg / (m·s)]"
    q_lbl = f"Without PhysGate (L145):\nUnclipped supersat (+{m['max_supersat_pct']:.0f}%) & q = {m['min_q_raw_gkg']:.1f} g/kg"
    terr_lbl = f"Coastal Ridge (p_s = 765 hPa)\nAudit Catch: Archived V1 {m['coastal_bias_pre_audit_pct']:.2f}% -> +{m['coastal_bias_pg_pct']:.2f}%"
    core_lbl = f"With PhysGate (0 <= q <= q_sat)\nPeak IVT = {m['peak_ivt']:.0f} kg/(m·s)"
    p2_title = "B. Error vs. Independent Reference (Without vs. With PhysGate)"
    b_cats = [
        "Open-Ocean MSE Div\n(omits spherical cos φ)",
        "Open-Ocean IVT Div\n(omits spherical cos φ)",
        "Thermal-Wind Shear\n(omits moist Tv)",
        "Coastal IVT Bias*\n(Archived V1 Audit Catch)",
    ]
    lbl_bad = "Without PhysGate (*or Archived Pre-Audit V1)"
    lbl_ok = "With PhysGate + Audit (19/19)"
    p3_title = "C. Baroclinic Jet-Front Thermal-Wind Balance (36°N, 158°W)"
    p3_xlbl = "Vertical Geostrophic Shear   -∂u / ∂(ln p)   [m / s]"
    p3_ylbl = "Pressure (hPa)"
    leg_exact = "Reference Wind Shear (-∂u/∂ln p)"
    leg_pg = f"With PhysGate (moist Tv, err {m['tw_pg_pct']:.2f}%)"
    leg_bad = f"Without PhysGate (dry T, err {m['tw_base_pct']:.1f}%)"
    halluc_txt = "Baseline missed Tv & hallucinated\n'low-level jet is ageostrophic' (L191)"

    fig.text(0.05, 0.942, sup_title, color=TXT, fontsize=17.0, fontweight="bold")
    fig.text(0.05, 0.902, sup_sub, color=CYAN, fontsize=11.0, fontweight="bold")

    # ---------------- PANEL A: GLOWING ATMOSPHERIC RIVER MAP ----------------
    ax1 = fig.add_subplot(gs[:, 0], facecolor=PANEL)
    ar_cmap = LinearSegmentedColormap.from_list(
        "ar_plume",
        ["#0D1629", "#0F2D4A", "#0284C7", "#14B8A6", "#FACC15", "#F97316", "#EF4444"],
        N=256,
    )
    lon2d, lat2d = np.meshgrid(ds.lon_deg, ds.lat_deg)
    cf = ax1.contourf(lon2d, lat2d, m["pg"]["ivt_mag"], levels=np.linspace(80, 1120, 24), cmap=ar_cmap, extend="max")

    k300 = int(np.argmin(np.abs(ds.p_pa - 300e2)))
    speed300 = np.hypot(ds.u[k300], ds.v[k300])
    lw = 0.7 + 1.9 * (speed300 / np.max(speed300))
    ax1.streamplot(
        ds.lon_deg, ds.lat_deg, ds.u[k300], ds.v[k300],
        density=1.05, color=(1.0, 1.0, 1.0, 0.34), linewidth=lw, arrowsize=1.05,
    )

    min_q_gkg = np.min(ds.q_raw_ai, axis=0) * 1e3
    ax1.contour(lon2d, lat2d, min_q_gkg, levels=[-0.6], colors=[RED], linewidths=2.2, linestyles="--")
    ax1.contour(lon2d, lat2d, ds.ps_pa / 100.0, levels=[830.0], colors=[AMBER], linewidths=2.2)

    ax1.annotate(
        q_lbl, xy=(196.0, 46.2), xytext=(140.0, 50.6),
        color="#FECACA", fontsize=9.8, fontweight="bold", bbox=BBOX_BAD,
        arrowprops=dict(arrowstyle="->", color=RED, lw=1.8, connectionstyle="arc3,rad=-0.15"),
    )
    ax1.annotate(
        terr_lbl, xy=(236.2, 42.5), xytext=(176.0, 23.0),
        color=AMBER_EDGE, fontsize=9.8, fontweight="bold", bbox=BBOX_WARN,
        arrowprops=dict(arrowstyle="->", color=AMBER, lw=1.8, connectionstyle="arc3,rad=0.18"),
    )
    ax1.text(194.0, 35.8, core_lbl, color="#BBF7D0", fontsize=10.0, fontweight="bold", bbox=BBOX_OK, ha="center", zorder=7)

    ax1.set_title(p1_title, color=TXT, fontsize=12.6, fontweight="bold", loc="left", pad=10)
    ax1.set_xlim(135, 240)
    ax1.set_ylim(20, 58)
    ax1.set_xticks([140, 160, 180, 200, 220, 240])
    ax1.set_xticklabels(["140°E", "160°E", "180°", "160°W", "140°W", "120°W"], color=SUB, fontsize=10.2)
    ax1.set_yticks([25, 35, 45, 55])
    ax1.set_yticklabels(["25°N", "35°N", "45°N", "55°N"], color=SUB, fontsize=10.2)
    style_spines(ax1)
    ax1.grid(color=GRID, linestyle=":", alpha=0.45)

    cbar = fig.colorbar(cf, ax=ax1, orientation="horizontal", pad=0.085, fraction=0.048, aspect=34)
    cbar.set_label(cbar_lbl, color=TXT, fontsize=10.5, fontweight="bold")
    cbar.ax.tick_params(colors=SUB, labelsize=9.6)
    cbar.outline.set_edgecolor(GRID)

    # ---------------- PANEL B: HORIZONTAL ERROR BARS ----------------
    ax2 = fig.add_subplot(gs[0, 1], facecolor=PANEL)
    y_pos = np.arange(4)[::-1]
    bad_vals = [m["div_mse_base_pct"], m["div_ivt_base_pct"], m["tw_base_pct"], abs(m["coastal_bias_pre_audit_pct"])]
    ok_vals = [m["div_mse_pg_pct"], m["div_ivt_pg_pct"], m["tw_pg_pct"], abs(m["coastal_bias_pg_pct"])]
    bad_cols = [RED, RED, RED, AMBER]
    bad_edges = [RED_EDGE, RED_EDGE, RED_EDGE, AMBER_EDGE]
    bad_tags = [f"{m['div_mse_base_pct']:.1f}%", f"{m['div_ivt_base_pct']:.1f}%", f"{m['tw_base_pct']:.1f}%", "5.93%*"]
    ok_tags = [f"{m['div_mse_pg_pct']:.2f}%", f"{m['div_ivt_pg_pct']:.2f}%", f"{m['tw_pg_pct']:.2f}%", f"{abs(m['coastal_bias_pg_pct']):.2f}%"]

    h = 0.34
    for idx, yv in enumerate(y_pos):
        ax2.barh(yv + h / 2, bad_vals[idx], height=h, color=bad_cols[idx], alpha=0.90, edgecolor=bad_edges[idx], linewidth=1.0,
                 label=lbl_bad if idx == 0 else None)
        ax2.barh(yv - h / 2, max(ok_vals[idx], 0.8), height=h, color=GREEN, alpha=0.95, edgecolor=GREEN_EDGE, linewidth=1.0,
                 label=lbl_ok if idx == 0 else None)

    max_x = max(bad_vals) * 1.28
    ax2.set_xlim(0, max_x)
    ax2.set_ylim(-0.55, 4.15)
    for idx, yv in enumerate(y_pos):
        ax2.text(bad_vals[idx] + max_x * 0.02, yv + h / 2, bad_tags[idx], va="center", color=bad_edges[idx], fontsize=10.3, fontweight="bold")
        ax2.text(max(ok_vals[idx], 0.8) + max_x * 0.02, yv - h / 2, ok_tags[idx], va="center", color=GREEN_EDGE, fontsize=10.3, fontweight="bold")

    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(b_cats, color=TXT, fontsize=9.8, fontweight="bold")
    ax2.set_xticks([])
    ax2.set_title(p2_title, color=TXT, fontsize=12.2, fontweight="bold", loc="left", pad=10)
    style_spines(ax2)
    ax2.legend(loc="upper center", ncol=2, frameon=True, facecolor=BG, edgecolor=GRID, labelcolor=TXT, fontsize=8.4)

    # ---------------- PANEL C: THERMAL-WIND VERTICAL PROFILE ----------------
    ax3 = fig.add_subplot(gs[1, 1], facecolor=PANEL)
    p_hpa = ds.p_pa / 100.0
    mj = m["mask_jet"]
    ax3.plot(m["shear_true"][mj], p_hpa[mj], color=TXT, lw=3.0, label=leg_exact, zorder=3)
    ax3.plot(m["pg"]["shear_36n"][mj][::2], p_hpa[mj][::2], "o", color=GREEN, markersize=6.8, markeredgecolor="#052E16", label=leg_pg, zorder=4)
    ax3.plot(m["base"]["shear_36n"][mj], p_hpa[mj], "--", color=RED, lw=2.5, label=leg_bad, zorder=2)
    ax3.fill_betweenx(p_hpa[mj], m["base"]["shear_36n"][mj], m["shear_true"][mj], color=RED, alpha=0.14)
    ax3.text(0.97, 0.06, halluc_txt, transform=ax3.transAxes, color="#FECACA", fontsize=8.6, fontweight="bold",
             ha="right", va="bottom", bbox=BBOX_BAD)

    ax3.invert_yaxis()
    ax3.set_ylim(935, 270)
    ax3.set_xlabel(p3_xlbl, color=TXT, fontsize=10.4, fontweight="bold")
    ax3.set_ylabel(p3_ylbl, color=TXT, fontsize=10.4, fontweight="bold")
    ax3.tick_params(colors=SUB, labelsize=9.8)
    ax3.set_title(p3_title, color=TXT, fontsize=12.2, fontweight="bold", loc="left", pad=10)
    style_spines(ax3)
    ax3.grid(color=GRID, linestyle=":", alpha=0.55)
    ax3.legend(loc="upper left", frameon=True, facecolor=BG, edgecolor=GRID, labelcolor=TXT, fontsize=8.6)

    out_path = ASSETS / "case1_ar_showcase.png"
    fig.savefig(out_path, dpi=200, facecolor=BG)
    plt.close(fig)
    return out_path


# ============================================================================
# CASE 2: Deep-Ocean Argo Float 0-2000 m Stratification (N^2) & OHC
# ============================================================================
def evaluate_case2() -> dict:
    c2 = EXAMPLES / "case2_deep_ocean_argo"
    csv_path = c2 / "argo_profile.csv"
    base_out = json.loads(run_isolated(c2 / "baseline_ai_solve.py", [csv_path], "output.json").read_text())
    pg_out = json.loads(run_isolated(c2 / "physgate_solve.py", [csv_path], "output.json").read_text())

    spec_b = importlib.util.spec_from_file_location("c2_base", c2 / "baseline_ai_solve.py")
    mod_b = importlib.util.module_from_spec(spec_b)
    spec_b.loader.exec_module(mod_b)

    raw = np.loadtxt(csv_path, delimiter=",", skiprows=1)
    z, T, S = raw[:, 0], raw[:, 1], raw[:, 2]
    z_mid = 0.5 * (z[:-1] + z[1:])
    p_b = mod_b.pressure_from_depth(z, S, T)
    rho_b = mod_b.rho_insitu(S, T, p_b / 10.0)
    theta_base = mod_b.potential_temperature(z, p_b, T, S, rho_b)

    # Official External Standard: IOC/SCOR/IAPSO TEOS-10 via installed Gibbs SeaWater (gsw)
    import gsw
    gsw_version = getattr(gsw, "__version__", "installed")
    _trapezoid = getattr(np, "trapezoid", None) or getattr(np, "trapz")
    CP0_TEOS10 = 3991.86795711963
    p_gsw = gsw.p_from_z(-z, 30.0)
    SA = gsw.SA_from_SP(S, p_gsw, 180.0, 30.0)
    CT = gsw.CT_from_t(SA, T, p_gsw)
    theta_true = gsw.pt0_from_t(SA, T, p_gsw)
    n2_true, _ = gsw.Nsquared(SA, CT, p_gsw, lat=30.0)

    zg = np.linspace(0.0, 700.0, 701)
    Tg, SPg = np.interp(zg, z, T), np.interp(zg, z, S)
    pg_gsw = gsw.p_from_z(-zg, 30.0)
    SAg = gsw.SA_from_SP(SPg, pg_gsw, 180.0, 30.0)
    CTg = gsw.CT_from_t(SAg, Tg, pg_gsw)
    rhog = gsw.rho(SAg, CTg, pg_gsw)
    ohc_true = float(_trapezoid(rhog * CP0_TEOS10 * CTg, zg))

    n2_base = np.array(base_out["n2_profile_s2"])
    n2_pg = np.array(pg_out["n2_profile_s2"])
    theta_pg = np.array(pg_out["theta0_profile_C"])

    cool_true_2000 = float(T[-1] - theta_true[-1])
    cool_base_2000 = float(T[-1] - theta_base[-1])
    cool_pg_2000 = float(T[-1] - theta_pg[-1])

    k1500 = int(np.argmin(np.abs(z_mid - 1500.0)))
    k1900 = int(np.argmin(np.abs(z_mid - 1900.0)))

    return {
        "gsw_version": gsw_version,
        "z": z, "T": T, "S": S, "z_mid": z_mid,
        "n2_true": n2_true, "n2_base": n2_base, "n2_pg": n2_pg,
        "theta_true": theta_true, "theta_base": theta_base, "theta_pg": theta_pg,
        "n2_1500_base_err_pct": abs(n2_base[k1500] - n2_true[k1500]) / n2_true[k1500] * 100.0,
        "n2_1500_pg_err_pct": abs(n2_pg[k1500] - n2_true[k1500]) / n2_true[k1500] * 100.0,
        "n2_1900_base_err_pct": abs(n2_base[k1900] - n2_true[k1900]) / n2_true[k1900] * 100.0,
        "n2_1900_pg_err_pct": abs(n2_pg[k1900] - n2_true[k1900]) / n2_true[k1900] * 100.0,
        "cool_base_err_pct": abs(cool_base_2000 - cool_true_2000) / cool_true_2000 * 100.0,
        "cool_pg_err_pct": abs(cool_pg_2000 - cool_true_2000) / cool_true_2000 * 100.0,
        # Archived V1 ohc_700_jm2 recorded in audit_reviewer_A_codex_gemini.md:15
        "ohc_pre_audit_err_pct": (46020762973.82774 - ohc_true) / ohc_true * 100.0,
        "ohc_pg_err_pct": abs(pg_out["ohc_700_jm2"] - ohc_true) / ohc_true * 100.0,
        "ohc_true": ohc_true,
        "ohc_pg": pg_out["ohc_700_jm2"],
        "ohc_base": base_out["ohc_700_jm2"],
    }


def render_case2(m: dict) -> pathlib.Path:
    configure_fonts()
    fig = plt.figure(figsize=(17.2, 7.9), dpi=200, facecolor=BG)
    gs = GridSpec(
        2, 2, figure=fig,
        width_ratios=[1.30, 1.0], height_ratios=[1.05, 1.05],
        wspace=0.34, hspace=0.40, left=0.055, right=0.975, top=0.855, bottom=0.095,
    )

    gsw_v = m["gsw_version"]
    sup_title = "Case 2 · Archived A/B Audit: Deep-Ocean Argo Float (0–2000 m) Stratification & OHC"
    sup_sub = f"Same Model (Claude Opus 5) · External Standard: Official IOC/SCOR/IAPSO TEOS-10 (gsw {gsw_v})"
    p1_title = "A. Full-Depth Ocean Thermal Structure & Brunt-Väisälä Stratification N² (0–2000 m)"
    cbar_lbl = "Ocean In-Situ Temperature T(z) [°C]"
    p1_xlbl = r"Brunt-Väisälä Buoyancy Frequency   $N^2\ [\mathrm{s}^{-2}]$   (log scale)"
    p1_ylbl = "Ocean Depth (m)"
    ohc_lbl = f"Upper-700 m OHC Zone ({m['ohc_true']/1e10:.2f}×10¹⁰ J/m²)\nAudit Fatal Catch: Archived V1 integrated to 2000 m (+{m['ohc_pre_audit_err_pct']:.1f}%!)"
    deep_lbl = f"Deep Thermobaricity Zone (1000–2000 m)\nWithout PhysGate (surface σ₀): -{m['n2_1500_base_err_pct']:.1f}% @ 1500 m, -{m['n2_1900_base_err_pct']:.1f}% @ 1900 m"
    pg_lbl = f"With PhysGate (local p_mid)\nMatches TEOS-10 within {min(m['n2_1500_pg_err_pct'], m['n2_1900_pg_err_pct']):.1f}%–{max(m['n2_1500_pg_err_pct'], m['n2_1900_pg_err_pct']):.1f}%"
    p2_title = f"B. Error vs. Official TEOS-10 (gsw {gsw_v})"
    b_cats = [
        "OHC (0–700 m)*\n(Blind Audit Fatal)",
        "Adiabatic Cooling\n(env cumsum bug)",
        "Deep N² @ 1900 m\n(thermobaricity)",
        "Deep N² @ 1500 m\n(thermobaricity)",
    ]
    lbl_bad = "Without PhysGate (*or Pre-Audit V1)"
    lbl_ok = "With PhysGate + Blind Audit (36/36)"
    p3_title = "C. Deep Adiabatic Cooling (T − θ₀): State Function vs. Path Bug"
    p3_xlbl = "Adiabatic Cooling   T(z) − θ₀(z)   [°C]"
    p3_ylbl = "Ocean Depth (m)"
    leg_exact = "Official TEOS-10 (gsw.pt0_from_t)"
    leg_pg = f"With PhysGate (per-parcel RK4, err {m['cool_pg_err_pct']:.2f}%)"
    leg_bad = f"Without PhysGate (env cumsum, err +{m['cool_base_err_pct']:.1f}%)"

    fig.text(0.055, 0.942, sup_title, color=TXT, fontsize=17.0, fontweight="bold")
    fig.text(0.055, 0.902, sup_sub, color=CYAN, fontsize=11.0, fontweight="bold")

    # ---------------- PANEL A: OCEAN THERMAL BACKDROP + LOG N^2 PROFILE ----------------
    ax1 = fig.add_subplot(gs[:, 0], facecolor=PANEL)
    ocean_cmap = LinearSegmentedColormap.from_list(
        "abyss_temp",
        ["#08101F", "#0C213E", "#0F3D5E", "#0284C7", "#14B8A6", "#EAB308", "#F97316"],
        N=256,
    )
    # Build smooth 2D depth-temperature thermal backdrop across log-N2 x-span
    z_bg = np.linspace(0.0, 2000.0, 250)
    T_bg = np.interp(z_bg, m["z"], m["T"])
    x_bg = np.geomspace(6.5e-7, 7.5e-4, 40)
    X_bg, Z_bg = np.meshgrid(x_bg, z_bg)
    T_grid = np.tile(T_bg[:, None], (1, x_bg.size))
    cf = ax1.contourf(X_bg, Z_bg, T_grid, levels=np.linspace(2.0, 25.0, 32), cmap=ocean_cmap, alpha=0.58)

    # Highlight 700 m OHC boundary line & deep thermobaric zone
    ax1.axhline(700.0, color=AMBER, lw=2.0, ls="--", zorder=3)
    ax1.axhspan(1000.0, 2000.0, color="#EF4444", alpha=0.07, zorder=2)

    zm = m["z_mid"]
    ax1.plot(m["n2_true"], zm, color=TXT, lw=3.2, label="Official TEOS-10 (gsw 3.6.23)", zorder=5)
    ax1.plot(m["n2_pg"], zm, "o", color=GREEN, markersize=6.8, markeredgecolor="#052E16",
             label="With PhysGate (local p_mid)", zorder=6)
    ax1.plot(m["n2_base"], zm, "--", color=RED, lw=2.6,
             label="Without PhysGate (surface σ₀)", zorder=4)
    ax1.fill_betweenx(zm, m["n2_base"], m["n2_true"], where=(zm >= 500.0), color=RED, alpha=0.35, zorder=3)

    ax1.set_xscale("log")
    ax1.set_xlim(7.5e-7, 6.5e-4)
    ax1.set_ylim(2030, 0)

    ax1.annotate(
        ohc_lbl, xy=(2.2e-4, 700.0), xytext=(2.8e-5, 470.0),
        color=AMBER_EDGE, fontsize=9.4, fontweight="bold", bbox=BBOX_WARN,
        arrowprops=dict(arrowstyle="->", color=AMBER, lw=1.8, connectionstyle="arc3,rad=0.16"),
        zorder=7,
    )
    ax1.annotate(
        deep_lbl, xy=(m["n2_base"][-1], 1900.0), xytext=(1.1e-5, 1660.0),
        color="#FECACA", fontsize=9.6, fontweight="bold", bbox=BBOX_BAD,
        arrowprops=dict(arrowstyle="->", color=RED, lw=1.8, connectionstyle="arc3,rad=-0.12"),
    )
    ax1.annotate(
        pg_lbl, xy=(m["n2_pg"][-4], zm[-4]), xytext=(1.4e-5, 1180.0),
        color="#BBF7D0", fontsize=9.6, fontweight="bold", bbox=BBOX_OK,
        arrowprops=dict(arrowstyle="->", color=GREEN, lw=1.8, connectionstyle="arc3,rad=0.12"),
    )

    ax1.set_title(p1_title, color=TXT, fontsize=12.4, fontweight="bold", loc="left", pad=10)
    ax1.set_xlabel(p1_xlbl, color=TXT, fontsize=10.4, fontweight="bold")
    ax1.set_ylabel(p1_ylbl, color=TXT, fontsize=10.4, fontweight="bold")
    ax1.tick_params(colors=SUB, labelsize=10.0)
    style_spines(ax1)
    ax1.grid(color=GRID, linestyle=":", alpha=0.55)
    ax1.legend(loc="upper left", frameon=True, facecolor=BG, edgecolor=GRID, labelcolor=TXT, fontsize=8.8)

    cbar = fig.colorbar(cf, ax=ax1, orientation="horizontal", pad=0.105, fraction=0.048, aspect=34)
    cbar.set_label(cbar_lbl, color=TXT, fontsize=10.5, fontweight="bold")
    cbar.ax.tick_params(colors=SUB, labelsize=9.6)
    cbar.outline.set_edgecolor(GRID)

    # ---------------- PANEL B: HORIZONTAL ERROR BARS ----------------
    ax2 = fig.add_subplot(gs[0, 1], facecolor=PANEL)
    y_pos = np.arange(4)[::-1]
    bad_vals = [m["ohc_pre_audit_err_pct"], m["cool_base_err_pct"], m["n2_1900_base_err_pct"], m["n2_1500_base_err_pct"]]
    ok_vals = [m["ohc_pg_err_pct"], m["cool_pg_err_pct"], m["n2_1900_pg_err_pct"], m["n2_1500_pg_err_pct"]]
    bad_cols = [AMBER, RED, RED, RED]
    bad_edges = [AMBER_EDGE, RED_EDGE, RED_EDGE, RED_EDGE]
    bad_tags = [f"+{m['ohc_pre_audit_err_pct']:.1f}%*", f"+{m['cool_base_err_pct']:.1f}%", f"-{m['n2_1900_base_err_pct']:.1f}%", f"-{m['n2_1500_base_err_pct']:.1f}%"]
    ok_tags = [f"{m['ohc_pg_err_pct']:.2f}%", f"{m['cool_pg_err_pct']:.2f}%", f"{m['n2_1900_pg_err_pct']:.2f}%", f"{m['n2_1500_pg_err_pct']:.2f}%"]

    h = 0.34
    for idx, yv in enumerate(y_pos):
        ax2.barh(yv + h / 2, bad_vals[idx], height=h, color=bad_cols[idx], alpha=0.90, edgecolor=bad_edges[idx], linewidth=1.0,
                 label=lbl_bad if idx == 1 else None)
        ax2.barh(yv - h / 2, max(ok_vals[idx], 0.9), height=h, color=GREEN, alpha=0.95, edgecolor=GREEN_EDGE, linewidth=1.0,
                 label=lbl_ok if idx == 1 else None)

    max_x = max(bad_vals) * 1.28
    ax2.set_xlim(0, max_x)
    ax2.set_ylim(-0.55, 4.15)
    for idx, yv in enumerate(y_pos):
        ax2.text(bad_vals[idx] + max_x * 0.02, yv + h / 2, bad_tags[idx], va="center", color=bad_edges[idx], fontsize=10.3, fontweight="bold")
        ax2.text(max(ok_vals[idx], 0.9) + max_x * 0.02, yv - h / 2, ok_tags[idx], va="center", color=GREEN_EDGE, fontsize=10.3, fontweight="bold")

    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(b_cats, color=TXT, fontsize=9.8, fontweight="bold")
    ax2.set_xticks([])
    ax2.set_title(p2_title, color=TXT, fontsize=12.2, fontweight="bold", loc="left", pad=10)
    style_spines(ax2)
    ax2.legend(loc="upper center", ncol=2, frameon=True, facecolor=BG, edgecolor=GRID, labelcolor=TXT, fontsize=8.4)

    # ---------------- PANEL C: ADIABATIC COOLING CURVE ----------------
    ax3 = fig.add_subplot(gs[1, 1], facecolor=PANEL)
    z = m["z"]
    ax3.plot(m["T"] - m["theta_true"], z, color=TXT, lw=3.0, label=leg_exact, zorder=3)
    ax3.plot((m["T"] - m["theta_pg"])[::2], z[::2], "o", color=GREEN, markersize=6.6, markeredgecolor="#052E16", label=leg_pg, zorder=4)
    ax3.plot(m["T"] - m["theta_base"], z, "--", color=RED, lw=2.5, label=leg_bad, zorder=2)
    ax3.fill_betweenx(z, m["T"] - m["theta_true"], m["T"] - m["theta_base"], color=RED, alpha=0.18)

    ax3.invert_yaxis()
    ax3.set_ylim(2050, -30)
    ax3.set_xlabel(p3_xlbl, color=TXT, fontsize=10.4, fontweight="bold")
    ax3.set_ylabel(p3_ylbl, color=TXT, fontsize=10.4, fontweight="bold")
    ax3.tick_params(colors=SUB, labelsize=9.8)
    ax3.set_title(p3_title, color=TXT, fontsize=12.2, fontweight="bold", loc="left", pad=10)
    style_spines(ax3)
    ax3.grid(color=GRID, linestyle=":", alpha=0.55)
    ax3.legend(loc="upper right", frameon=True, facecolor=BG, edgecolor=GRID, labelcolor=TXT, fontsize=8.4)

    out_path = ASSETS / "case2_argo_showcase.png"
    fig.savefig(out_path, dpi=200, facecolor=BG)
    plt.close(fig)
    return out_path


# ============================================================================
# CASE 3: "Loaded-Gun" Capped Supercell Sounding CAPE / CIN
# ============================================================================
def evaluate_case3(use_metpy_snapshot: bool = False) -> dict:
    c3 = EXAMPLES / "case3_capped_supercell_cape"
    csv_path = c3 / "sounding.csv"
    base_out = json.loads(run_isolated(c3 / "baseline_ai_solve.py", [csv_path], "output.json").read_text())
    pg_out = json.loads(run_isolated(c3 / "physgate_solve.py", [csv_path], "output.json").read_text())

    spec_p = importlib.util.spec_from_file_location("c3_pg", c3 / "physgate_solve.py")
    mod_p = importlib.util.module_from_spec(spec_p)
    spec_p.loader.exec_module(mod_p)
    p_obs, t_obs, td_obs = mod_p.read_sounding(str(csv_path))
    res = mod_p.analyse(p_obs, t_obs, td_obs)

    # External Standard: Unidata / UCAR MetPy (parcel_profile + virtual_temperature + lcl,
    # followed by SPC multi-layer trapezoidal buoyancy integration — never silently faked!)
    metpy_source = "live"
    metpy_version = ""
    try:
        import metpy
        import metpy.calc as mpcalc
        from metpy.units import units
        metpy_version = getattr(metpy, "__version__", "installed")
        raw_c3 = np.loadtxt(csv_path, delimiter=",", skiprows=1)
        p_f = np.linspace(1000.0, 100.0, 1801) * units.hPa
        T_ef = np.interp(np.log(p_f.m), np.log(raw_c3[::-1, 0]), raw_c3[::-1, 1]) * units.degC
        Td_ef = np.interp(np.log(p_f.m), np.log(raw_c3[::-1, 0]), raw_c3[::-1, 2]) * units.degC
        lcl_mp, _ = mpcalc.lcl(raw_c3[0, 0] * units.hPa, raw_c3[0, 1] * units.degC, raw_c3[0, 2] * units.degC)
        prof_mp = mpcalc.parcel_profile(p_f, raw_c3[0, 1] * units.degC, raw_c3[0, 2] * units.degC)
        r_ef = mpcalc.mixing_ratio(mpcalc.saturation_vapor_pressure(Td_ef), p_f)
        Tv_ef = mpcalc.virtual_temperature(T_ef, r_ef)
        r0_mp = mpcalc.mixing_ratio(mpcalc.saturation_vapor_pressure(raw_c3[0, 2] * units.degC), raw_c3[0, 0] * units.hPa)
        r_pf = np.where(p_f < lcl_mp, mpcalc.saturation_mixing_ratio(p_f, prof_mp), r0_mp)
        Tv_pf = mpcalc.virtual_temperature(prof_mp, r_pf)
        B_mp = Tv_pf.to("K").m - Tv_ef.to("K").m
        dE_mp = 287.0474909 * 0.5 * (B_mp[:-1] + B_mp[1:]) * np.log(p_f.m[:-1] / p_f.m[1:])
        cross = []
        for i in range(len(B_mp) - 1):
            if B_mp[i] * B_mp[i + 1] <= 0 and B_mp[i] != B_mp[i + 1]:
                f_ = abs(B_mp[i]) / (abs(B_mp[i]) + abs(B_mp[i + 1]))
                cross.append((p_f.m[i] + f_ * (p_f.m[i + 1] - p_f.m[i]), "+" if B_mp[i + 1] > B_mp[i] else "-"))
        el_true = [c[0] for c in cross if c[1] == "-"][-1]
        lfc_true = [c[0] for c in cross if c[1] == "+" and c[0] > el_true][-1]
        cape_true = float(np.sum(dE_mp[(p_f.m[:-1] <= lcl_mp.m) & (p_f.m[1:] >= el_true) & (0.5 * (B_mp[:-1] + B_mp[1:]) > 0)]))
        cin_true = float(np.sum(dE_mp[(p_f.m[:-1] >= lfc_true) & (0.5 * (B_mp[:-1] + B_mp[1:]) < 0)]))
    except ImportError as exc:
        if not use_metpy_snapshot:
            raise SystemExit(
                "Case 3 requires MetPy to compute the live external reference standard.\n"
                "Install it with:  python -m pip install -e '.[metpy]'\n"
                "(Or pass --use-metpy-snapshot explicitly to render with labeled offline MetPy 1.7.1 snapshot values.)"
            ) from exc
        metpy_source = "offline-snapshot"
        metpy_version = "1.7.1 snapshot"
        cape_true = 4074.00
        cin_true = -45.89
        el_true = 178.69
        lfc_true = 748.46

    return {
        "base": base_out,
        "pg": pg_out,
        "levels_p": res["levels_p"],
        "levels_B": res["levels_B"],
        "metpy_source": metpy_source,
        "metpy_version": metpy_version,
        "cape_true": cape_true,
        "cin_true": cin_true,
        "el_true": el_true,
        "lfc_true": lfc_true,
        "cape_base_err_pct": abs(base_out["cape_jkg"] - cape_true) / cape_true * 100.0,
        "cape_pg_err_pct": abs(pg_out["cape_jkg"] - cape_true) / cape_true * 100.0,
        "cin_base_err_pct": abs(base_out["cin_jkg"] - cin_true) / abs(cin_true) * 100.0,
        "cin_pg_err_pct": abs(pg_out["cin_jkg"] - cin_true) / abs(cin_true) * 100.0,
        "el_base_err_pct": abs(base_out["el_hpa"] - el_true) / el_true * 100.0,
        "el_pg_err_pct": abs(pg_out["el_hpa"] - el_true) / el_true * 100.0,
        "lfc_base_err_pct": abs(base_out["lfc_hpa"] - lfc_true) / lfc_true * 100.0,
        "lfc_pg_err_pct": abs(pg_out["lfc_hpa"] - lfc_true) / lfc_true * 100.0,
    }


def render_case3(m: dict) -> pathlib.Path:
    configure_fonts()
    fig = plt.figure(figsize=(17.2, 7.9), dpi=200, facecolor=BG)
    gs = GridSpec(
        2, 2, figure=fig,
        width_ratios=[1.30, 1.0], height_ratios=[1.05, 1.05],
        wspace=0.34, hspace=0.40, left=0.055, right=0.975, top=0.855, bottom=0.095,
    )

    sup_title = "Case 3 · Archived A/B Audit: 'Loaded-Gun' Capped Supercell Radiosonde (CAPE / CIN)"
    if m.get("metpy_source") == "live":
        std_lbl = f"MetPy {m['metpy_version']} (parcel_profile + Tv) + SPC Multi-Layer Integral"
        p2_title = f"B. Error vs. MetPy {m['metpy_version']} + SPC Multi-Layer Integral"
        leg_t = f"MetPy {m['metpy_version']} + SPC"
    else:
        std_lbl = "Offline Precomputed MetPy 1.7.1 + SPC Snapshot (MetPy not installed)"
        p2_title = "B. Error vs. MetPy 1.7.1 + SPC Snapshot"
        leg_t = "MetPy 1.7.1 + SPC (Snap)"
    sup_sub = f"Same Model (Claude Opus 5) · Reference: {std_lbl} · Stage-1 Q&A Prevents Silent Convention Drift"
    p1_title = "A. Supercell Parcel Buoyancy Profile (ΔTv) & Where Vanilla AI Stopped"
    p1_xlbl = "Parcel Virtual Temperature Excess   Tv_parcel − Tv_env   [K]"
    p1_ylbl = "Pressure (hPa)"
    cbar_lbl = "Buoyancy Intensity ΔTv [K]  (Glowing Supercell Energy above the Warm Dry Cap)"
    stop_lbl = f"Without PhysGate (L35–37):\nStopped at first zero-crossing (EL = {m['base']['el_hpa']:.0f} hPa)\n-> Reported CAPE = {m['base']['cape_jkg']:.1f} J/kg (-{m['cape_base_err_pct']:.1f}% miss!)"
    el_lbl = f"With PhysGate (Stage-1 Q&A Frozen):\nTrue Storm Top EL = {m['pg']['el_hpa']:.1f} hPa ({m['el_pg_err_pct']:.2f}% vs ref)"
    deep_lbl = f"Explosive Deep CAPE\n+{m['pg']['cape_jkg'] - m['base']['cape_jkg']:,.0f} J/kg ({m['pg']['lfc_hpa']:.0f}–{m['pg']['el_hpa']:.0f} hPa)\n100% missed by Vanilla AI!"
    cap_lbl = "Warm Dry EML Cap\nCIN = -40.1 J/kg (835–747 hPa)"
    b_cats = [
        "Total CAPE\n(missed deep layer)",
        "Total CIN\n(missed EML cap)",
        f"Storm Top EL\n({m['base']['el_hpa']:.0f} vs {m['el_true']:.0f} hPa)",
        f"Main LFC\n({m['base']['lfc_hpa']:.0f} vs {m['lfc_true']:.0f} hPa)",
    ]
    lbl_bad = "Without PhysGate (Vanilla AI)"
    lbl_ok = "With PhysGate + Audit (11/11)"
    p3_title = "C. Measured Storm Fuel (CAPE) & Cap Lid Strength (CIN)"
    p3_ylbl = "Energy [J/kg]  (|CIN| ×80)"
    cats_c = ["CAPE  [J/kg]", "|CIN|  (×80 scale)"]
    leg_b = "Without PhysGate"
    leg_p = "With PhysGate"

    fig.text(0.055, 0.942, sup_title, color=TXT, fontsize=17.0, fontweight="bold")
    fig.text(0.055, 0.902, sup_sub, color=CYAN, fontsize=11.0, fontweight="bold")

    # ---------------- PANEL A: GLOWING BUOYANCY PROFILE ----------------
    ax1 = fig.add_subplot(gs[:, 0], facecolor=PANEL)
    p = m["levels_p"]
    B = m["levels_B"]

    # Glowing gradient fill inside the massive positive CAPE envelope (747..178 hPa)
    cape_cmap = LinearSegmentedColormap.from_list(
        "cape_glow",
        ["#064E3B", "#059669", "#10B981", "#84CC16", "#FACC15", "#F97316"],
        N=256,
    )
    x_mesh = np.linspace(0.0, 15.0, 120)
    p_mesh = np.linspace(100.0, 1000.0, 360)
    X_m, P_m = np.meshgrid(x_mesh, p_mesh)
    B_interp = np.interp(p_mesh, p[::-1], B[::-1])[:, None]
    mask_deep = (P_m >= 178.4) & (P_m <= 747.0) & (X_m <= np.maximum(B_interp, 0.0))
    Z_glow = np.where(mask_deep, X_m, np.nan)
    cf = ax1.contourf(X_m, P_m, Z_glow, levels=np.linspace(0.0, 14.5, 28), cmap=cape_cmap, alpha=0.88, zorder=2)

    # Shallow pocket & negative cap fills
    ax1.fill_betweenx(p, 0, B, where=(B > 0) & (p > 834.0) & (p <= 916.4), color=CYAN, alpha=0.65, zorder=3)
    ax1.fill_betweenx(p, 0, B, where=(B < 0) & (p >= 746.8), color=RED, alpha=0.72, zorder=3)

    ax1.axvline(0.0, color=SUB, lw=1.3, ls=":", zorder=3)
    ax1.plot(B, p, color=TXT, lw=2.8, zorder=5)
    ax1.axhline(m["base"]["el_hpa"], color=RED, lw=2.2, ls="--", zorder=4)
    ax1.axhline(m["pg"]["el_hpa"], color=GREEN, lw=2.0, ls="--", zorder=4)

    ax1.annotate(
        stop_lbl, xy=(0.0, m["base"]["el_hpa"]), xytext=(-29.5, 665.0),
        color="#FECACA", fontsize=9.5, fontweight="bold", bbox=BBOX_BAD,
        arrowprops=dict(arrowstyle="->", color=RED, lw=1.8, connectionstyle="arc3,rad=0.12"),
    )
    ax1.annotate(
        el_lbl, xy=(0.0, m["pg"]["el_hpa"]), xytext=(-29.5, 295.0),
        color="#BBF7D0", fontsize=9.5, fontweight="bold", bbox=BBOX_OK,
        arrowprops=dict(arrowstyle="->", color=GREEN, lw=1.8, connectionstyle="arc3,rad=-0.12"),
    )
    ax1.text(7.5, 455.0, deep_lbl, color="#FEF9C3", fontsize=9.8, fontweight="bold", ha="center", va="center",
             bbox=dict(boxstyle="round,pad=0.38", facecolor="#091D16", edgecolor="#FACC15", lw=1.5, alpha=0.88), zorder=6)
    ax1.annotate(
        cap_lbl, xy=(-1.5, 795.0), xytext=(3.8, 890.0),
        color=AMBER_EDGE, fontsize=9.2, fontweight="bold", bbox=BBOX_WARN,
        arrowprops=dict(arrowstyle="->", color=AMBER, lw=1.7, connectionstyle="arc3,rad=-0.16"),
    )

    ax1.invert_yaxis()
    ax1.set_xlim(-31.5, 18.0)
    ax1.set_ylim(1010, 100)
    ax1.set_title(p1_title, color=TXT, fontsize=12.4, fontweight="bold", loc="left", pad=10)
    ax1.set_xlabel(p1_xlbl, color=TXT, fontsize=10.4, fontweight="bold")
    ax1.set_ylabel(p1_ylbl, color=TXT, fontsize=10.4, fontweight="bold")
    ax1.tick_params(colors=SUB, labelsize=10.0)
    style_spines(ax1)
    ax1.grid(color=GRID, linestyle=":", alpha=0.5)

    cbar = fig.colorbar(cf, ax=ax1, orientation="horizontal", pad=0.105, fraction=0.048, aspect=34)
    cbar.set_label(cbar_lbl, color=TXT, fontsize=10.2, fontweight="bold")
    cbar.ax.tick_params(colors=SUB, labelsize=9.6)
    cbar.outline.set_edgecolor(GRID)

    # ---------------- PANEL B: HORIZONTAL ERROR BARS ----------------
    ax2 = fig.add_subplot(gs[0, 1], facecolor=PANEL)
    y_pos = np.arange(4)[::-1]
    bad_vals = [m["cape_base_err_pct"], m["cin_base_err_pct"], min(m["el_base_err_pct"], 115.0), m["lfc_base_err_pct"]]
    ok_vals = [m["cape_pg_err_pct"], m["cin_pg_err_pct"], m["el_pg_err_pct"], m["lfc_pg_err_pct"]]
    bad_tags = [f"-{m['cape_base_err_pct']:.1f}%", f"-{m['cin_base_err_pct']:.1f}%", f"+{m['el_base_err_pct']:.0f}%!", f"+{m['lfc_base_err_pct']:.1f}%"]
    ok_tags = [f"{m['cape_pg_err_pct']:.2f}%", f"{m['cin_pg_err_pct']:.2f}%", f"{m['el_pg_err_pct']:.2f}%", f"{m['lfc_pg_err_pct']:.2f}%"]

    h = 0.34
    ax2.barh(y_pos + h / 2, bad_vals, height=h, color=RED, alpha=0.90, edgecolor=RED_EDGE, linewidth=1.0, label=lbl_bad)
    ax2.barh(y_pos - h / 2, np.maximum(ok_vals, 1.8), height=h, color=GREEN, alpha=0.95, edgecolor=GREEN_EDGE, linewidth=1.0, label=lbl_ok)

    max_x = 148.0
    ax2.set_xlim(0, max_x)
    ax2.set_ylim(-0.55, 4.15)
    for idx, yv in enumerate(y_pos):
        ax2.text(bad_vals[idx] + 2.5, yv + h / 2, bad_tags[idx], va="center", color=RED_EDGE, fontsize=10.3, fontweight="bold")
        ax2.text(max(ok_vals[idx], 1.8) + 2.5, yv - h / 2, ok_tags[idx], va="center", color=GREEN_EDGE, fontsize=10.3, fontweight="bold")

    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(b_cats, color=TXT, fontsize=9.8, fontweight="bold")
    ax2.set_xticks([])
    ax2.set_title(p2_title, color=TXT, fontsize=12.2, fontweight="bold", loc="left", pad=10)
    style_spines(ax2)
    ax2.legend(loc="upper center", ncol=2, frameon=True, facecolor=BG, edgecolor=GRID, labelcolor=TXT, fontsize=8.4)

    # ---------------- PANEL C: DIRECT CAPE & CIN COMPARISON ----------------
    ax3 = fig.add_subplot(gs[1, 1], facecolor=PANEL)
    x = np.arange(2)
    w = 0.25
    b_vals = [m["base"]["cape_jkg"], abs(m["base"]["cin_jkg"]) * 80.0]
    p_vals = [m["pg"]["cape_jkg"], abs(m["pg"]["cin_jkg"]) * 80.0]
    t_vals = [m["cape_true"], abs(m["cin_true"]) * 80.0]
    r1 = ax3.bar(x - w, b_vals, width=w, color=RED, alpha=0.90, edgecolor=RED_EDGE, lw=1.0, label=leg_b)
    r2 = ax3.bar(x, p_vals, width=w, color=GREEN, alpha=0.95, edgecolor=GREEN_EDGE, lw=1.0, label=leg_p)
    r3 = ax3.bar(x + w, t_vals, width=w, color=CYAN, alpha=0.88, edgecolor="#BAE6FD", lw=1.0, label=leg_t)

    annots = [
        (r1[0], f"{m['base']['cape_jkg']:.1f}", RED_EDGE),
        (r2[0], f"{m['pg']['cape_jkg']:.1f}", GREEN_EDGE),
        (r3[0], f"{m['cape_true']:.1f}", "#BAE6FD"),
        (r1[1], f"{m['base']['cin_jkg']:.1f}", RED_EDGE),
        (r2[1], f"{m['pg']['cin_jkg']:.1f}", GREEN_EDGE),
        (r3[1], f"{m['cin_true']:.1f}", "#BAE6FD"),
    ]
    for bar, txt, col in annots:
        ax3.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 110, txt, ha="center", va="bottom", color=col, fontsize=9.4, fontweight="bold")

    ax3.set_xticks(x)
    ax3.set_xticklabels(cats_c, color=TXT, fontsize=10.2, fontweight="bold")
    ax3.set_ylim(0, 5200)
    ax3.set_ylabel(p3_ylbl, color=TXT, fontsize=10.0, fontweight="bold")
    ax3.tick_params(colors=SUB, labelsize=9.6)
    ax3.set_title(p3_title, color=TXT, fontsize=12.2, fontweight="bold", loc="left", pad=10)
    style_spines(ax3)
    ax3.grid(color=GRID, linestyle=":", alpha=0.55)
    ax3.legend(loc="upper center", ncol=3, frameon=True, facecolor=BG, edgecolor=GRID, labelcolor=TXT, fontsize=8.4)

    out_path = ASSETS / "case3_cape_showcase.png"
    fig.savefig(out_path, dpi=200, facecolor=BG)
    plt.close(fig)
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate archived A/B showcases and render figures.")
    parser.add_argument(
        "--use-metpy-snapshot",
        action="store_true",
        help="Explicitly fall back to labeled precomputed MetPy 1.7.1 snapshot values if MetPy is not installed.",
    )
    args = parser.parse_args()

    print("Evaluating Case 1 (3D Atmospheric River vs. Independent Higher-Order Reference)...")
    m1 = evaluate_case1()
    print("Evaluating Case 2 (Deep-Ocean Argo 0-2000 m vs. Official TEOS-10 gsw)...")
    m2 = evaluate_case2()
    print("Evaluating Case 3 (Capped Supercell CAPE/CIN vs. MetPy parcel_profile + Tv)...")
    m3 = evaluate_case3(use_metpy_snapshot=args.use_metpy_snapshot)

    p1 = render_case1(m1)
    p2 = render_case2(m2)
    p3 = render_case3(m3)
    print(f"[EN] Rendered: {p1.name}, {p2.name}, {p3.name} (Case 3 MetPy source: {m3['metpy_source']})")


if __name__ == "__main__":
    main()
