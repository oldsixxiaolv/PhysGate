"""Render full-width bilingual Before-vs-After showcase figures from live non-circular audit metrics."""

from __future__ import annotations

import pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.gridspec import GridSpec
import numpy as np

from examples.ar_ai_physics_audit.ar_physics_audit import (
    OMEGA,
    R_D,
    R_EARTH,
    build_ar_benchmark_dataset,
    run_physgate_diagnostics,
    run_unconstrained_ai_diagnostics,
    virtual_temperature,
)


def _configure_fonts(lang: str) -> None:
    if lang == "cn":
        plt.rcParams["font.sans-serif"] = ["PingFang HK", "Heiti TC", "Arial Unicode MS", "DejaVu Sans"]
    else:
        plt.rcParams["font.sans-serif"] = ["Helvetica Neue", "Arial", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False


def render_showcase(out_path: pathlib.Path, lang: str = "en") -> dict[str, float]:
    _configure_fonts(lang)
    ds = build_ar_benchmark_dataset()
    gated = run_physgate_diagnostics(ds)
    naive = run_unconstrained_ai_diagnostics(ds)

    peak_ivt = float(np.max(gated["ivt_mag"]))
    min_q_raw_gkg = float(np.min(ds.q_raw_ai) * 1e3)
    div_ivt_bad = float(naive["div_ivt_err_pct"])
    div_ivt_ok = float(gated["div_ivt_err_pct"])
    coastal_bad = float(naive["coastal_ivt_err_pct"])
    coastal_ok = float(abs(gated["coastal_ivt_err_pct"]))
    div_mse_bad = float(naive["div_mse_err_pct"])
    div_mse_ok = float(gated["div_mse_err_pct"])

    # Thermal-wind vertical profile at AR frontal core (lon ~ 202E, lat ~ 36N)
    j_lat = int(np.argmin(np.abs(ds.lat_deg - 36.0)))
    i_lon = int(np.argmin(np.abs(ds.lon_deg - 202.0)))
    lat_rad = np.deg2rad(ds.lat_deg)
    f_loc = 2.0 * OMEGA * np.sin(lat_rad[j_lat])
    ln_p = np.log(ds.p_pa)

    du_dlnp_actual = -np.gradient(ds.u[:, j_lat, i_lon], ln_p, edge_order=2)
    tv = virtual_temperature(ds.temp, ds.q_true)
    dtv_dy = np.gradient(tv[:, :, i_lon], lat_rad, axis=1, edge_order=2)[:, j_lat] / R_EARTH
    tw_physgate = -(R_D / f_loc) * dtv_dy
    # Authentic LLM thermal-wind bug: silently hardcodes constant mid-latitude f0 = 1e-4 s^-1 & uses dry T instead of Tv
    f0_const = 1.0e-4
    dt_dry_dy = np.gradient(ds.temp[:, :, i_lon], lat_rad, axis=1, edge_order=2)[:, j_lat] / R_EARTH
    tw_naive = -(R_D / f0_const) * dt_dry_dy

    sub_k = slice(1, -1)
    tw_ok_err_pct = float(
        np.linalg.norm(tw_physgate[sub_k] - du_dlnp_actual[sub_k]) / np.linalg.norm(du_dlnp_actual[sub_k]) * 100.0
    )
    tw_bad_err_pct = float(
        np.linalg.norm(tw_naive[sub_k] - du_dlnp_actual[sub_k]) / np.linalg.norm(du_dlnp_actual[sub_k]) * 100.0
    )

    bg = "#0B1120"
    panel_bg = "#111A2E"
    grid_col = "#24324B"
    txt_main = "#F8FAFC"
    txt_sub = "#94A3B8"
    green_ok = "#22C55E"
    red_bad = "#EF4444"
    cyan_hi = "#38BDF8"
    amber_hi = "#F59E0B"

    fig = plt.figure(figsize=(17.2, 7.9), dpi=200, facecolor=bg)
    gs = GridSpec(
        2, 2, figure=fig,
        width_ratios=[1.30, 1.0], height_ratios=[1.0, 1.08],
        wspace=0.33, hspace=0.38, left=0.05, right=0.975, top=0.855, bottom=0.095,
    )

    if lang == "en":
        sup_title = "Before vs. After PhysGate · Idealized 3D Atmospheric River Diagnostic Benchmark"
        sup_sub = "Verified against independent 2x-horizontal / 5-hPa fine-grid reference truth (zero circular self-checks)"
        p1_title = "A. Physics-Gated Moisture Transport (IVT) & Where Unconstrained AI Fails"
        cbar_lbl = "Integrated Vapor Transport IVT [kg / (m·s)]"
        q_ring_lbl = f"Without PhysGate:\nNegative q = {min_q_raw_gkg:.1f} g/kg unclipped"
        terr_lbl = f"Coastal Ridge (p_s = 765 hPa)\nWithout PhysGate: +{coastal_bad:.1f}% underground bias"
        core_lbl = f"With PhysGate (0 <= q <= q_sat)\nPeak IVT = {peak_ivt:.0f} kg/(m·s)"

        p2_title = "B. Error vs. Independent Ground Truth (Without vs. With PhysGate)"
        b_cats = [
            "Moisture Flux Divergence\n(flat Earth omits cos φ)",
            "Coastal Ridge IVT\n(integrates below p_s)",
            "Column MSE Divergence\n(flat Earth omits cos φ)",
        ]
        lbl_bad = "Without PhysGate (Unconstrained AI)"
        lbl_ok = "With PhysGate (PC-01..PC-05 Verified)"

        p3_title = "C. Jet-Front Thermal-Wind Shear Check (36°N, 158°W)"
        p3_xlbl = "Vertical Geostrophic Shear  -∂u / ∂(ln p)   [m / s]"
        p3_ylbl = "Pressure (hPa)"
        leg_exact = "Hydrostatic Ground Truth"
        leg_pg = f"With PhysGate (T_v + f(φ), err {tw_ok_err_pct:.2f}%)"
        leg_bad = f"Without PhysGate (dry T + f0=1e-4, err {tw_bad_err_pct:.1f}%)"
    else:
        sup_title = "不使用 vs. 使用 PhysGate 对比 · 三维理想化大气河水汽与能量诊断基准"
        sup_sub = "所有误差均对照独立 2 倍水平加密 / 5-hPa 细网格参考真值实测（严禁代码自证循环）"
        p1_title = "A. 物理门控后的整层水汽输送（IVT）与普通 AI 踩坑位置标注"
        cbar_lbl = "整层水汽输送通量 IVT [kg / (m·s)]"
        q_ring_lbl = f"不加物理约束：\n未拦截负比湿 q = {min_q_raw_gkg:.1f} g/kg"
        terr_lbl = f"海岸山脉（山顶 p_s = 765 hPa）\n不加约束多算地下层致 IVT 虚高 +{coastal_bad:.1f}%"
        core_lbl = f"使用 PhysGate 门控修正后\n峰值 IVT = {peak_ivt:.0f} kg/(m·s)"

        p2_title = "B. 相对独立真值的误差对比（不加物理约束 vs. 使用 PhysGate）"
        b_cats = [
            "水汽通量散度误差\n（漏算球面 cos φ 项）",
            "海岸山脉 IVT 偏差\n（未按地形 p_s 截断）",
            "湿静力能通量散度\n（漏算球面 cos φ 项）",
        ]
        lbl_bad = "不加物理约束（普通 AI 直接写）"
        lbl_ok = "使用 PhysGate（5 项物理判据通过）"

        p3_title = "C. 斜压急流锋区热成风垂直切变校核（36°N, 158°W）"
        p3_xlbl = "垂直地转风切变  -∂u / ∂(ln p)   [m / s]"
        p3_ylbl = "气压层 (hPa)"
        leg_exact = "静力地转真值"
        leg_pg = f"使用 PhysGate（虚温 T_v + 真实 f(φ)，误差 {tw_ok_err_pct:.2f}%）"
        leg_bad = f"不加约束（干球 T + 写死 f0=1e-4，误差 {tw_bad_err_pct:.1f}%）"

    fig.text(0.05, 0.942, sup_title, color=txt_main, fontsize=17.5, fontweight="bold")
    fig.text(0.05, 0.902, sup_sub, color=cyan_hi, fontsize=11.4, fontweight="bold")

    # ---------------- PANEL A: SPATIAL MAP ----------------
    ax1 = fig.add_subplot(gs[:, 0], facecolor=panel_bg)
    ar_cmap = LinearSegmentedColormap.from_list(
        "ar_plume",
        ["#0D1629", "#0F2D4A", "#0284C7", "#14B8A6", "#FACC15", "#F97316", "#EF4444"],
        N=256,
    )
    lon2d, lat2d = np.meshgrid(ds.lon_deg, ds.lat_deg)
    cf = ax1.contourf(lon2d, lat2d, gated["ivt_mag"], levels=np.linspace(80, 1120, 24), cmap=ar_cmap, extend="max")

    k300 = int(np.argmin(np.abs(ds.p_pa - 300e2)))
    speed300 = np.hypot(ds.u[k300], ds.v[k300])
    lw = 0.7 + 1.9 * (speed300 / np.max(speed300))
    ax1.streamplot(
        ds.lon_deg, ds.lat_deg, ds.u[k300], ds.v[k300],
        density=1.05, color=(1.0, 1.0, 1.0, 0.34), linewidth=lw, arrowsize=1.05,
    )

    min_q_gkg = np.min(ds.q_raw_ai, axis=0) * 1e3
    ax1.contour(lon2d, lat2d, min_q_gkg, levels=[-0.6], colors=[red_bad], linewidths=2.2, linestyles="--")
    ax1.contour(lon2d, lat2d, ds.ps_pa / 100.0, levels=[830.0], colors=[amber_hi], linewidths=2.2)

    bbox_bad = dict(boxstyle="round,pad=0.42", facecolor="#2A0F18", edgecolor=red_bad, lw=1.6, alpha=0.95)
    bbox_warn = dict(boxstyle="round,pad=0.42", facecolor="#291D09", edgecolor=amber_hi, lw=1.6, alpha=0.95)
    bbox_ok = dict(boxstyle="round,pad=0.42", facecolor="#0A281A", edgecolor=green_ok, lw=1.6, alpha=0.95)

    ax1.annotate(
        q_ring_lbl, xy=(196.0, 46.2), xytext=(141.0, 50.6),
        color="#FECACA", fontsize=10.3, fontweight="bold", bbox=bbox_bad,
        arrowprops=dict(arrowstyle="->", color=red_bad, lw=1.8, connectionstyle="arc3,rad=-0.15"),
    )
    ax1.annotate(
        terr_lbl, xy=(236.2, 42.5), xytext=(178.0, 23.0),
        color="#FDE68A", fontsize=10.3, fontweight="bold", bbox=bbox_warn,
        arrowprops=dict(arrowstyle="->", color=amber_hi, lw=1.8, connectionstyle="arc3,rad=0.18"),
    )
    ax1.text(194.0, 35.8, core_lbl, color="#BBF7D0", fontsize=10.5, fontweight="bold", bbox=bbox_ok, ha="center")

    ax1.set_title(p1_title, color=txt_main, fontsize=12.8, fontweight="bold", loc="left", pad=10)
    ax1.set_xlim(135, 240)
    ax1.set_ylim(20, 58)
    ax1.set_xticks([140, 160, 180, 200, 220, 240])
    ax1.set_xticklabels(["140°E", "160°E", "180°", "160°W", "140°W", "120°W"], color=txt_sub, fontsize=10.5)
    ax1.set_yticks([25, 35, 45, 55])
    ax1.set_yticklabels(["25°N", "35°N", "45°N", "55°N"], color=txt_sub, fontsize=10.5)
    for sp in ax1.spines.values():
        sp.set_color(grid_col)
    ax1.grid(color=grid_col, linestyle=":", alpha=0.45)

    cbar = fig.colorbar(cf, ax=ax1, orientation="horizontal", pad=0.085, fraction=0.048, aspect=34)
    cbar.set_label(cbar_lbl, color=txt_main, fontsize=10.8, fontweight="bold")
    cbar.ax.tick_params(colors=txt_sub, labelsize=9.8)
    cbar.outline.set_edgecolor(grid_col)

    # ---------------- PANEL B: HONEST NON-ZERO ERROR BARS ----------------
    ax2 = fig.add_subplot(gs[0, 1], facecolor=panel_bg)
    y_pos = np.arange(3)[::-1]
    bad_vals = [div_ivt_bad, coastal_bad, div_mse_bad]
    ok_vals = [div_ivt_ok, coastal_ok, div_mse_ok]
    bad_tags = [f"{div_ivt_bad:.1f}%", f"+{coastal_bad:.1f}%", f"{div_mse_bad:.1f}%"]
    ok_tags = [f"{div_ivt_ok:.2f}%", f"{coastal_ok:.2f}%", f"{div_mse_ok:.2f}%"]

    h = 0.34
    ax2.barh(y_pos + h / 2, bad_vals, height=h, color=red_bad, alpha=0.88, edgecolor="#FCA5A5", linewidth=1.0, label=lbl_bad)
    ax2.barh(y_pos - h / 2, np.maximum(ok_vals, 1.8), height=h, color=green_ok, alpha=0.95, edgecolor="#86EFAC", linewidth=1.0, label=lbl_ok)

    max_x = max(bad_vals) * 1.28
    ax2.set_xlim(0, max_x)
    ax2.set_ylim(-0.52, 3.05)
    for idx, yv in enumerate(y_pos):
        ax2.text(bad_vals[idx] + max_x * 0.02, yv + h / 2, bad_tags[idx], va="center", color="#FCA5A5", fontsize=10.8, fontweight="bold")
        ax2.text(max(ok_vals[idx], 1.8) + max_x * 0.02, yv - h / 2, ok_tags[idx], va="center", color="#86EFAC", fontsize=10.8, fontweight="bold")

    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(b_cats, color=txt_main, fontsize=10.2, fontweight="bold")
    ax2.set_xticks([])
    ax2.set_title(p2_title, color=txt_main, fontsize=12.4, fontweight="bold", loc="left", pad=10)
    for sp in ax2.spines.values():
        sp.set_color(grid_col)
    ax2.legend(loc="upper center", ncol=2, frameon=True, facecolor="#0B1120", edgecolor=grid_col, labelcolor=txt_main, fontsize=8.8)

    # ---------------- PANEL C: THERMAL-WIND VERTICAL PROFILE ----------------
    ax3 = fig.add_subplot(gs[1, 1], facecolor=panel_bg)
    p_hpa = ds.p_pa / 100.0
    ax3.plot(du_dlnp_actual[sub_k], p_hpa[sub_k], color=txt_main, lw=3.0, label=leg_exact, zorder=3)
    ax3.plot(tw_physgate[sub_k], p_hpa[sub_k], "o", color=green_ok, markersize=7.0, markeredgecolor="#052E16", label=leg_pg, zorder=4)
    ax3.plot(tw_naive[sub_k], p_hpa[sub_k], "--", color=red_bad, lw=2.4, label=leg_bad, zorder=2)

    ax3.invert_yaxis()
    ax3.set_ylim(970, 230)
    ax3.set_xlabel(p3_xlbl, color=txt_main, fontsize=10.6, fontweight="bold")
    ax3.set_ylabel(p3_ylbl, color=txt_main, fontsize=10.6, fontweight="bold")
    ax3.tick_params(colors=txt_sub, labelsize=10.0)
    ax3.set_title(p3_title, color=txt_main, fontsize=12.4, fontweight="bold", loc="left", pad=10)
    for sp in ax3.spines.values():
        sp.set_color(grid_col)
    ax3.grid(color=grid_col, linestyle=":", alpha=0.55)
    ax3.legend(loc="lower right", frameon=True, facecolor="#0B1120", edgecolor=grid_col, labelcolor=txt_main, fontsize=9.2)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=200, facecolor=bg)
    plt.close(fig)

    return {
        "peak_ivt": peak_ivt,
        "min_q_raw_gkg": min_q_raw_gkg,
        "div_ivt_bad": div_ivt_bad,
        "div_ivt_ok": div_ivt_ok,
        "coastal_bad": coastal_bad,
        "coastal_ok": coastal_ok,
        "div_mse_bad": div_mse_bad,
        "div_mse_ok": div_mse_ok,
        "tw_bad_err_pct": tw_bad_err_pct,
        "tw_ok_err_pct": tw_ok_err_pct,
    }


def main() -> None:
    root = pathlib.Path(__file__).resolve().parents[2]
    metrics = render_showcase(root / "assets" / "ar_physics_showcase.png", lang="en")
    render_showcase(root / "assets" / "ar_physics_showcase_cn.png", lang="cn")
    print("Measured non-circular metrics:", metrics)


if __name__ == "__main__":
    main()
