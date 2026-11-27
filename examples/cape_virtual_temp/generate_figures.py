"""Generate high-resolution scientific showcase figures for PhysGate README.

Grid & Benchmark Basis:
- Figure 1(a) and the three CSV bars in Figure 2(a) use the canonical 20-level
  `data/sounding.csv` grid (identical to pytest and README prose).
- Figure 1(b) and the two elevated-cap bars in Figure 2(a) include the 360-level
  synthetic subsidence-cap profile illustrating PC-05 multi-layer recovery.
- Figure 2(b) evaluates PC-03 formulation consistency from `PC03_SURFACE` using
  constants and the DOP853 ODE imported directly from `test_physics_constraints`.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from matplotlib.ticker import NullFormatter, ScalarFormatter
import matplotlib.pyplot as plt
import numpy as np

from cape_bolton1980 import (
    R_D,
    compute_surface_cape_cin,
    lcl_bolton1980,
    load_sounding_csv,
    parcel_ascent_profile,
)
from test_physics_constraints import (
    ALL_PHYSICS_TESTS,
    DATA_CSV,
    PC03_ACCEPTANCE_BAND_K,
    PC03_SURFACE,
    integrate_pseudoadiabat_ode_rk8,
)

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ASSETS = ROOT / "assets"


def run_live_physics_suite() -> tuple[int, int, list[str]]:
    """Execute each PC-01..PC-05 test function independently and record pass/failure counts."""
    passed = 0
    failures: list[str] = []
    for fn in ALL_PHYSICS_TESTS:
        try:
            fn()
            passed += 1
        except Exception as exc:
            failures.append(f"{fn.__name__}: {exc}")
    return passed, len(ALL_PHYSICS_TESTS), failures


def setup_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
            "axes.edgecolor": "#334155",
            "axes.linewidth": 1.0,
            "axes.grid": True,
            "grid.color": "#CBD5E1",
            "grid.linestyle": "--",
            "grid.alpha": 0.45,
            "figure.facecolor": "white",
            "axes.facecolor": "#F8FAFC",
        }
    )


def format_pressure_axis(ax: plt.Axes, ticks: list[int], ylim: tuple[float, float]) -> None:
    ax.set_yscale("log")
    ax.set_ylim(*ylim)
    ax.set_yticks(ticks)
    ax.yaxis.set_major_formatter(ScalarFormatter())
    ax.yaxis.set_minor_formatter(NullFormatter())


def make_figure_1_cape_diagnostics(out_dir: Path) -> dict[str, float]:
    # Canonical 20-level CSV sounding (single grid basis shared with pytest & README)
    p, t_env, td_env = load_sounding_csv(DATA_CSV)
    res_tv = compute_surface_cape_cin(p, t_env, td_env, use_virtual_temp=True, multi_layer=True)
    res_dry = compute_surface_cape_cin(p, t_env, td_env, use_virtual_temp=False, multi_layer=True)

    # Naive coarse 100-hPa uninterpolated forward-step sum with dry-bulb T (unguided baseline)
    p_coarse = np.array([1000, 900, 800, 700, 600, 500, 400, 300, 200, 120], dtype=float)
    t_coarse = np.interp(np.log(p_coarse)[::-1], np.log(p)[::-1], t_env[::-1])[::-1]
    td_coarse = np.interp(np.log(p_coarse)[::-1], np.log(p)[::-1], td_env[::-1])[::-1]
    tp_c, _, _, _ = parcel_ascent_profile(p_coarse, p_coarse[0], t_coarse[0], td_coarse[0])
    dt_c = tp_c - t_coarse
    dlnp_c = -np.diff(np.log(p_coarse))
    cape_naive_coarse = float(np.sum(R_D * np.maximum(dt_c[:-1], 0.0) * dlnp_c))

    # Synthetic 360-level elevated-cap sounding illustrating PC-05 multi-layer recovery
    ln_p_cap = np.linspace(np.log(float(p[0])), np.log(float(p[-1])), 360)
    p_cap = np.exp(ln_p_cap)
    t_cap_base = np.interp(ln_p_cap, np.log(p)[::-1], t_env[::-1])
    td_cap = np.interp(ln_p_cap, np.log(p)[::-1], td_env[::-1])
    t_env_cap = t_cap_base + 5.8 * np.exp(-((p_cap - 590.0) / 38.0) ** 2)
    res_cap_multi = compute_surface_cape_cin(p_cap, t_env_cap, td_cap, use_virtual_temp=True, multi_layer=True)
    res_cap_single = compute_surface_cape_cin(p_cap, t_env_cap, td_cap, use_virtual_temp=True, multi_layer=False)
    if len(res_cap_multi.positive_layers_hpa) < 2:
        raise RuntimeError("Expected at least 2 positive buoyancy layers in elevated-cap sounding.")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.6, 5.9), dpi=240)

    # --- Panel (a): Canonical 20-level Sounding & Pseudoadiabatic Ascent ---
    pg = res_tv.p_grid_hpa
    t_ve = res_tv.t_env_eff_k - 273.15
    t_vp = res_tv.t_parcel_eff_k - 273.15
    pg_d = res_dry.p_grid_hpa
    t_e = res_dry.t_env_eff_k - 273.15
    t_p = res_dry.t_parcel_eff_k - 273.15

    ax1.plot(t_e, pg_d, color="#64748B", lw=1.5, ls="--", label=r"Env Dry-Bulb $T_e$")
    ax1.plot(t_ve, pg, color="#0F172A", lw=2.2, label=r"Env Virtual $T_{ve}$")
    ax1.plot(t_p, pg_d, color="#F97316", lw=1.6, ls="--", label=r"Parcel Dry-Bulb $T_p$")
    ax1.plot(t_vp, pg, color="#DC2626", lw=2.4, label=r"Parcel Virtual $T_{vp}$")

    # Resample piecewise-linear ln(p) profile solely for clean fill_betweenx polygon shading
    pg_dense_vis = np.exp(np.linspace(np.log(float(p[0])), np.log(float(p[-1])), 300))
    t_ve_vis = np.interp(np.log(pg_dense_vis)[::-1], np.log(pg)[::-1], t_ve[::-1])[::-1]
    t_vp_vis = np.interp(np.log(pg_dense_vis)[::-1], np.log(pg)[::-1], t_vp[::-1])[::-1]
    pos_mask = t_vp_vis > t_ve_vis
    cin_mask = (pg_dense_vis >= (res_tv.p_lfc_hpa if res_tv.p_lfc_hpa is not None else 800.0)) & (t_vp_vis < t_ve_vis)
    ax1.fill_betweenx(pg_dense_vis, t_ve_vis, t_vp_vis, where=pos_mask, color="#FCA5A5", alpha=0.50, label=f"CAPE ($T_v$): {res_tv.cape:.0f} J/kg")
    ax1.fill_betweenx(pg_dense_vis, t_vp_vis, t_ve_vis, where=cin_mask, color="#60A5FA", alpha=0.70, label=f"CIN ($T_v$): {res_tv.cin:.0f} J/kg")

    level_markers: list[tuple[str, float | None, str, float, float]] = [
        ("LCL", res_tv.p_lcl_hpa, "#0284C7", -18.5, 0.985),
        ("LFC", res_tv.p_lfc_hpa, "#15803D", -18.5, 0.985),
        ("EL", res_tv.p_el_hpa, "#7C3AED", -42.0, 0.965),
    ]
    for name, p_lvl, col, x_txt, y_mult in level_markers:
        if p_lvl is not None and p_lvl > 0:
            ax1.axhline(p_lvl, color=col, lw=1.15, ls=":")
            ax1.text(x_txt, p_lvl * y_mult, f"{name} ({p_lvl:.0f} hPa)", fontsize=8.4, fontweight="bold", color=col)

    delta_cape = res_tv.cape - res_dry.cape
    pct_boost = 100.0 * delta_cape / res_dry.cape
    ax1.text(
        0.03,
        0.05,
        f"Virtual Temp Impact (20-lvl CSV, PC-04):\n"
        f"• $\\mathrm{{CAPE}}_{{T_v}}$ = {res_tv.cape:.0f} J kg$^{{-1}}$\n"
        f"• $\\mathrm{{CAPE}}_{{T}}$  = {res_dry.cape:.0f} J kg$^{{-1}}$\n"
        f"• Boost = +{delta_cape:.0f} J kg$^{{-1}}$ (+{pct_boost:.1f}%)\n"
        f"• $\\mathrm{{CIN}}_{{T_v}}$ = {res_tv.cin:.0f} vs $\\mathrm{{CIN}}_{{T}}$ = {res_dry.cin:.0f} J kg$^{{-1}}$",
        transform=ax1.transAxes,
        fontsize=8.5,
        bbox={"boxstyle": "round,pad=0.45", "facecolor": "#FFFBEB", "edgecolor": "#F59E0B", "lw": 1.2},
    )

    format_pressure_axis(ax1, [1000, 850, 700, 500, 400, 300, 200, 150, 120], (1000, 120))
    ax1.set_xlim(-66, 33)
    ax1.set_xlabel("Temperature / Virtual Temperature (°C)", fontsize=10.5, fontweight="bold")
    ax1.set_ylabel("Pressure $p$ (hPa, log scale)", fontsize=10.5, fontweight="bold")
    ax1.set_title("(a) 20-Level CSV Sounding & Ascent (Bolton 1980)", fontsize=11.3, fontweight="bold", pad=10)
    ax1.legend(loc="upper right", fontsize=8.1, framealpha=0.93)

    # --- Panel (b): Buoyancy Kernel & Illustrative Multi-Layer Inversion (PC-05) ---
    buoy_std_tv = R_D * (res_tv.t_parcel_eff_k - res_tv.t_env_eff_k)
    buoy_std_dry = R_D * (res_dry.t_parcel_eff_k - res_dry.t_env_eff_k)
    pg_cap = res_cap_multi.p_grid_hpa
    buoy_cap = R_D * (res_cap_multi.t_parcel_eff_k - res_cap_multi.t_env_eff_k)

    ax2.axvline(0.0, color="#0F172A", lw=1.2)
    ax2.plot(buoy_std_dry, pg_d, color="#EA580C", lw=1.5, ls="--", label="CSV Sounding: Dry-Bulb Kernel")
    ax2.plot(buoy_std_tv, pg, color="#DC2626", lw=2.0, alpha=0.85, label="CSV Sounding: Virtual-$T_v$ Kernel")
    ax2.plot(buoy_cap, pg_cap, color="#1D4ED8", lw=2.3, label="Illustrative PC-05: Elevated-Cap Sounding")

    p_bot2, p_top2 = res_cap_multi.positive_layers_hpa[1]
    layer2_mask = (pg_cap <= p_bot2) & (pg_cap >= p_top2) & (buoy_cap > 0)
    missed_cape = res_cap_multi.cape - res_cap_single.cape
    ax2.fill_betweenx(
        pg_cap,
        0.0,
        buoy_cap,
        where=layer2_mask,
        color="#93C5FD",
        alpha=0.55,
        hatch="//",
        edgecolor="#1D4ED8",
        label=f"Upper Layer Recovered by PC-05 (+{missed_cape:.0f} J/kg)",
    )
    ax2.annotate(
        "Mid-level subsidence cap\n(briefly $B < 0$ near 590 hPa)",
        xy=(-140.0, 590.0),
        xytext=(-1220.0, 410.0),
        arrowprops={"arrowstyle": "->", "color": "#1E3A8A", "lw": 1.3},
        fontsize=8.3,
        fontweight="bold",
        color="#1E3A8A",
        bbox={"boxstyle": "round,pad=0.3", "facecolor": "#EFF6FF", "edgecolor": "#93C5FD"},
    )

    trop_mask_std = pg_d >= 190.0
    trop_mask_cap = pg_cap >= 190.0
    x_min_dyn = min(float(np.min(buoy_std_dry[trop_mask_std])), float(np.min(buoy_cap[trop_mask_cap]))) * 1.35
    x_max_dyn = max(float(np.max(buoy_std_tv)), float(np.max(buoy_cap))) * 1.10
    format_pressure_axis(ax2, [1000, 850, 700, 500, 400, 300, 200, 150, 120], (1000, 120))
    ax2.set_xlim(min(-1320.0, x_min_dyn), x_max_dyn)
    ax2.set_xlabel(r"Specific Buoyancy Integrand $R_d (T_{vp} - T_{ve})$ (J kg$^{-1}$ per unit $\ln p$)", fontsize=10.2, fontweight="bold")
    ax2.set_title("(b) Buoyancy Integrand & Multi-Layer Recovery (PC-05)", fontsize=11.3, fontweight="bold", pad=10)
    ax2.legend(loc="lower left", fontsize=7.9, framealpha=0.94)

    fig.suptitle(
        "PhysGate Reference Demo — Verified CAPE/CIN & Virtual Temperature Diagnostics",
        fontsize=13,
        fontweight="bold",
        y=0.99,
    )
    fig.tight_layout()
    fig.savefig(out_dir / "cape_virtual_temp_demo.png", dpi=240, bbox_inches="tight")
    plt.close(fig)

    return {
        "cape_tv": res_tv.cape,
        "cin_tv": res_tv.cin,
        "cin_dry": res_dry.cin,
        "cape_dry": res_dry.cape,
        "cape_naive_coarse": cape_naive_coarse,
        "cape_cap_multi": res_cap_multi.cape,
        "cape_cap_single": res_cap_single.cape,
    }


def make_figure_2_physgate_audit(
    metrics: dict[str, float],
    live_counts: tuple[int, int, list[str]],
    out_dir: Path,
) -> None:
    p0, t0, td0 = PC03_SURFACE
    p_lcl, t_lcl, _ = lcl_bolton1980(p0, t0, td0)
    p_eval = np.linspace(p_lcl, 200.0, 80)
    t_bolton, _, _, _ = parcel_ascent_profile(p_eval, p0, t0, td0)
    t_ode = integrate_pseudoadiabat_ode_rk8(p_eval, p_lcl, t_lcl)
    residual_k = t_bolton - t_ode

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.6, 5.1), dpi=240)

    labels = [
        "Elevated-Cap (360-lvl):\n1st-EL Stop (No PC-05)",
        "Elevated-Cap (360-lvl):\nMulti-Layer Sum (PC-05)",
        "CSV Sounding (20-lvl):\nExact ln(p) + Dry-Bulb T",
        "CSV Sounding (20-lvl):\nCoarse Step + Dry-Bulb T",
        "CSV Sounding (20-lvl):\nPhysGate Verified (Tv)",
    ]
    values = [
        metrics["cape_cap_single"],
        metrics["cape_cap_multi"],
        metrics["cape_dry"],
        metrics["cape_naive_coarse"],
        metrics["cape_tv"],
    ]
    colors = ["#94A3B8", "#3B82F6", "#F59E0B", "#EF4444", "#10B981"]

    y_pos = np.arange(len(labels))
    bars = ax1.barh(y_pos, values, color=colors, height=0.58, edgecolor="#1E293B", lw=1.0)
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(labels, fontsize=8.7, fontweight="bold")
    ax1.set_xlabel("Computed CAPE (J kg$^{-1}$)", fontsize=10.5, fontweight="bold")
    ax1.set_xlim(0, max(values) * 1.62)
    ax1.set_title("(a) Silent AI Pitfalls Caught & Quantified by PhysGate", fontsize=11.2, fontweight="bold", pad=10)

    ref_tv = metrics["cape_tv"]
    for idx_b, (bar, val) in enumerate(zip(bars, values)):
        if idx_b == 0:
            diff_cap = val - metrics["cape_cap_multi"]
            pct_cap = 100.0 * diff_cap / metrics["cape_cap_multi"]
            tag = f"{val:.0f} J/kg ({diff_cap:+.0f}, {pct_cap:+.1f}%)"
        elif idx_b == 1:
            tag = f"{val:.0f} J/kg (Full 2-Layer)"
        elif idx_b == 2:
            diff = val - ref_tv
            pct = 100.0 * diff / ref_tv
            tag = f"{val:.0f} J/kg ({diff:+.0f}, {pct:+.1f}% vs Tv)"
        elif idx_b == 3:
            diff = val - ref_tv
            pct = 100.0 * diff / ref_tv
            tag = f"{val:.0f} J/kg ({diff:+.0f}, {pct:+.1f}% net vs Tv)"
        else:
            tag = f"{val:.0f} J/kg (Verified Baseline)"
        ax1.text(val + 30, bar.get_y() + bar.get_height() / 2, tag, va="center", fontsize=8.2, fontweight="bold", color="#0F172A")

    band = PC03_ACCEPTANCE_BAND_K
    ax2.axvline(0.0, color="#334155", lw=1.0)
    ax2.axvspan(-band, band, color="#DCFCE7", alpha=0.65, label=f"PC-03 Acceptance Band (±{band:.3f} K)")
    ax2.axvline(-band, color="#16A34A", lw=1.2, ls="--")
    ax2.axvline(band, color="#16A34A", lw=1.2, ls="--")
    ax2.plot(residual_k, p_eval, color="#0284C7", lw=2.4, label=r"$T_{\mathrm{Bolton43}}(p) - T_{\mathrm{ODE\text{-}RK8}}(p)$")

    max_err = float(np.max(np.abs(residual_k)))
    n_pass, n_total, failures = live_counts
    if not failures:
        box_text = (
            f"Live In-Process Suite (Per-Test Count):\n"
            f"• Smithsonian e_s + LCL + RK8 ODE\n"
            f"• Max |ΔT| (LCL→200 hPa): {max_err:.3f} K\n"
            f"• Test Functions Passed: {n_pass} / {n_total}"
        )
        box_fc, box_ec = "#F0FDF4", "#16A34A"
    else:
        box_text = (
            f"Live In-Process Suite FAILED:\n"
            f"• Test Functions Passed: {n_pass} / {n_total}\n"
            f"• First error: {failures[0][:42]}"
        )
        box_fc, box_ec = "#FEF2F2", "#DC2626"

    ax2.text(
        0.04,
        0.07,
        box_text,
        transform=ax2.transAxes,
        fontsize=8.6,
        bbox={"boxstyle": "round,pad=0.45", "facecolor": box_fc, "edgecolor": box_ec, "lw": 1.2},
    )

    format_pressure_axis(ax2, [900, 800, 700, 500, 400, 300, 200], (960, 200))
    ax2.set_xlim(-1.5 * band, 1.5 * band)
    ax2.set_xlabel(r"Moist-Adiabat Temperature Residual $\Delta T$ (K)", fontsize=10.5, fontweight="bold")
    ax2.set_ylabel("Pressure $p$ (hPa, log scale)", fontsize=10.5, fontweight="bold")
    ax2.set_title("(b) PC-03 Formulation Consistency & Smithsonian Check", fontsize=11.0, fontweight="bold", pad=10)
    ax2.legend(loc="upper right", fontsize=8.2, framealpha=0.93)

    fig.suptitle(
        "PhysGate Impact — Eliminating Silent Physical Assumptions & Watered-Down Tests",
        fontsize=13,
        fontweight="bold",
        y=1.01,
    )
    fig.tight_layout()
    fig.savefig(out_dir / "physgate_verification_summary.png", dpi=240, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate PhysGate showcase figures.")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_ASSETS, help="Output directory for PNG figures.")
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    live_counts = run_live_physics_suite()
    setup_style()
    m = make_figure_1_cape_diagnostics(args.out_dir)
    make_figure_2_physgate_audit(m, live_counts, args.out_dir)
    print(f"Live checks: {live_counts[0]}/{live_counts[1]} PASS | Metrics:", m)
    if live_counts[2]:
        raise RuntimeError("Physics constraint failures detected:\n" + "\n".join(live_counts[2]))


if __name__ == "__main__":
    main()
