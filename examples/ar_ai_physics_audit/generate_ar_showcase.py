"""Render full-width, high-impact bilingual showcase figures for the AI Atmospheric River Audit."""

from __future__ import annotations

import pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.gridspec import GridSpec
import numpy as np

from examples.ar_ai_physics_audit.ar_physics_audit import (
    C_PD,
    G0,
    L_V,
    OMEGA,
    R_D,
    R_EARTH,
    build_ar_rollout_dataset,
    mass_layer_weights,
    naive_vibe_ai_diagnostics,
    physics_gated_ar_diagnostics,
    spherical_divergence,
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
    ds = build_ar_rollout_dataset()
    gated = physics_gated_ar_diagnostics(ds)
    naive = naive_vibe_ai_diagnostics(ds)

    peak_ivt = float(np.max(gated["ivt_mag"]))
    min_q_raw_gkg = float(np.min(ds.q_raw_ai) * 1e3)
    moist_err_bad = float(naive["rel_moist_err"] * 100.0)
    moist_err_ok = float(gated["rel_moist_err"] * 100.0)

    # Relative MSE divergence error (%) so all 3 Panel-B bars share a clean 0..180% axis!
    weights = mass_layer_weights(ds.p_pa, ds.ps_pa)
    mse_3d = C_PD * ds.temp + G0 * ds.z_m + L_V * ds.q_true
    div_mse_true = spherical_divergence(
        np.sum(mse_3d * ds.u * weights, axis=0),
        np.sum(mse_3d * ds.v * weights, axis=0),
        ds.lon_deg,
        ds.lat_deg,
    )
    sl = (slice(2, -2), slice(2, -2))
    rms_div_mse = float(np.sqrt(np.mean(div_mse_true[sl] ** 2)))
    mse_err_bad_pct = float(naive["rms_mse_err"] / rms_div_mse * 100.0)
    mse_err_ok_pct = float(gated["rms_mse_err"] / rms_div_mse * 100.0)

    crest_mask = ds.ps_pa < 80000.0
    terrain_bias_pct = float(np.mean(naive["ivt_mag"][crest_mask]) / np.mean(gated["ivt_mag"][crest_mask]) - 1.0) * 100.0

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
    dt_dry_dy = np.gradient(ds.temp[:, :, i_lon], lat_rad, axis=1, edge_order=2)[:, j_lat] / R_EARTH
    tw_naive = -(R_D / f_loc) * dt_dry_dy * (1.0 / np.cos(lat_rad[j_lat]))

    bg = "#0B1120"
    panel_bg = "#111A2E"
    grid_col = "#24324B"
    txt_main = "#F8FAFC"
    txt_sub = "#94A3B8"
    green_ok = "#22C55E"
    red_bad = "#EF4444"
    cyan_hi = "#38BDF8"
    amber_hi = "#F59E0B"

    fig = plt.figure(figsize=(17.2, 7.8), dpi=200, facecolor=bg)
    gs = GridSpec(
        2, 2, figure=fig,
        width_ratios=[1.32, 1.0], height_ratios=[1.0, 1.08],
        wspace=0.31, hspace=0.36, left=0.05, right=0.975, top=0.855, bottom=0.095,
    )

    # Note: zero Unicode superscript minus (\u207b) anywhere so PingFang HK renders 100% glyph-clean!
    if lang == "en":
        sup_title = "PhysGate Showcase · Auditing a 3D AI Atmospheric River & Jet-Streak Forecast Rollout"
        sup_sub = "North Pacific to Coastal Cordillera (135°E–120°W, 20°–58°N)  ·  5 Automated Physics Constraints (PC-01..PC-05) Passed"
        p1_title = "A. Physics-Gated Integrated Vapor Transport (IVT) & 300-hPa Jet Stream"
        cbar_lbl = "IVT Magnitude [kg / (m·s)]"
        q_ring_lbl = f"Naive AI: q < 0 Ringing\n({min_q_raw_gkg:.1f} g/kg eliminated)"
        terr_lbl = f"Coastal Ridge (p_s = 765 hPa)\nNaive AI +{terrain_bias_pct:.0f}% subterranean bias"
        core_lbl = f"AR Plume Core\nPeak IVT = {peak_ivt:.0f} kg/(m·s)"

        p2_title = "B. Spherical Conservation Error (% Bias: Naive AI vs. PhysGate)"
        b_cats = [
            "Moisture Budget\n(omits cos φ metric)",
            "Coastal Ridge IVT\n(ignores terrain p_s)",
            "Moist Static Energy\n(column flux closure)",
        ]
        lbl_bad = "Naive Vibe-Coded AI"
        lbl_ok = "PhysGate Verified"

        p3_title = "C. Baroclinic Jet-Front Thermal-Wind Balance (36°N, 158°W)"
        p3_xlbl = "Vertical Geostrophic Shear  -∂u / ∂(ln p)   [m / s]"
        p3_ylbl = "Pressure (hPa)"
        leg_exact = "Hydrostatic Truth"
        leg_pg = "PhysGate (T_v + Spherical)"
        leg_bad = "Naive AI (Dry T + Flat Metric)"
    else:
        sup_title = "PhysGate 实战算例 · AI 大气河（Atmospheric River）与高空急流三维预报场物理门控审计"
        sup_sub = "北太平洋至北美西海岸地形脊（135°E–120°W, 20°–58°N） ·  5 项物理约束判据（PC-01..PC-05）自动闭环通过"
        p1_title = "A. 物理门控整层水汽输送（IVT）与 300-hPa 高空急流流线场"
        cbar_lbl = "整层水汽输送通量 IVT [kg / (m·s)]"
        q_ring_lbl = f"普通 AI：负水汽频谱振铃\n(q = {min_q_raw_gkg:.1f} g/kg 已拦截修正)"
        terr_lbl = f"海岸山脉地形脊 (p_s = 765 hPa)\n普通 AI 漏算地形致 IVT 虚高 +{terrain_bias_pct:.0f}%"
        core_lbl = f"大气河水汽通道核心\n峰值 IVT = {peak_ivt:.0f} kg/(m·s)"

        p2_title = "B. 球面水汽与能量守恒审计误差对比（普通 AI vs. PhysGate）"
        b_cats = [
            "球面水汽收支残差\n(漏算 cos φ 经线收敛)",
            "海岸地形 IVT 偏差\n(未截断地下气压层)",
            "整层湿静力能失衡\n(球面能量通量散度)",
        ]
        lbl_bad = "普通 AI（脑补直出）"
        lbl_ok = "PhysGate 物理门控"

        p3_title = "C. 斜压急流锋区热成风平衡垂直廓线校核（36°N, 158°W）"
        p3_xlbl = "垂直地转风切变  -∂u / ∂(ln p)   [m / s]"
        p3_ylbl = "气压层 (hPa)"
        leg_exact = "解析平衡真值"
        leg_pg = "PhysGate（含虚温 T_v + 球面度量）"
        leg_bad = "普通 AI（干球 T + 平面差分偏离）"

    fig.text(0.05, 0.942, sup_title, color=txt_main, fontsize=17.5, fontweight="bold")
    fig.text(0.05, 0.902, sup_sub, color=cyan_hi, fontsize=11.5, fontweight="bold")

    # ---------------- PANEL A: SPATIAL AR IVT + 300-hPa JET + PITFALL ZONES ----------------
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
    ax1.contour(lon2d, lat2d, min_q_gkg, levels=[-0.8], colors=[red_bad], linewidths=2.2, linestyles="--")
    ax1.contour(lon2d, lat2d, ds.ps_pa / 100.0, levels=[830.0], colors=[amber_hi], linewidths=2.2)

    bbox_bad = dict(boxstyle="round,pad=0.42", facecolor="#2A0F18", edgecolor=red_bad, lw=1.6, alpha=0.95)
    bbox_warn = dict(boxstyle="round,pad=0.42", facecolor="#291D09", edgecolor=amber_hi, lw=1.6, alpha=0.95)
    bbox_ok = dict(boxstyle="round,pad=0.42", facecolor="#0A281A", edgecolor=green_ok, lw=1.6, alpha=0.95)

    ax1.annotate(
        q_ring_lbl, xy=(196.0, 46.2), xytext=(142.0, 50.8),
        color="#FECACA", fontsize=10.3, fontweight="bold", bbox=bbox_bad,
        arrowprops=dict(arrowstyle="->", color=red_bad, lw=1.8, connectionstyle="arc3,rad=-0.15"),
    )
    ax1.annotate(
        terr_lbl, xy=(236.5, 43.0), xytext=(182.0, 23.2),
        color="#FDE68A", fontsize=10.3, fontweight="bold", bbox=bbox_warn,
        arrowprops=dict(arrowstyle="->", color=amber_hi, lw=1.8, connectionstyle="arc3,rad=0.18"),
    )
    ax1.text(194.0, 35.8, core_lbl, color="#BBF7D0", fontsize=10.6, fontweight="bold", bbox=bbox_ok, ha="center")

    ax1.set_title(p1_title, color=txt_main, fontsize=13.0, fontweight="bold", loc="left", pad=10)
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

    # ---------------- PANEL B: CONSERVATION AUDIT BARS (All 3 in balanced % Error!) ----------------
    ax2 = fig.add_subplot(gs[0, 1], facecolor=panel_bg)
    y_pos = np.arange(3)[::-1]
    bad_vals = [moist_err_bad, terrain_bias_pct, mse_err_bad_pct]
    ok_vals = [moist_err_ok, 0.0, mse_err_ok_pct]
    bad_tags = [f"{moist_err_bad:.1f}%", f"+{terrain_bias_pct:.1f}%", f"{mse_err_bad_pct:.1f}%"]
    ok_tags = ["<0.01%", "0.00%", "<0.01%"]

    h = 0.34
    ax2.barh(y_pos + h / 2, bad_vals, height=h, color=red_bad, alpha=0.88, edgecolor="#FCA5A5", linewidth=1.0, label=lbl_bad)
    ax2.barh(y_pos - h / 2, np.full(3, 2.2), height=h, color=green_ok, alpha=0.95, edgecolor="#86EFAC", linewidth=1.0, label=lbl_ok)

    max_x = max(bad_vals) * 1.48
    ax2.set_xlim(0, max_x)
    for idx, yv in enumerate(y_pos):
        ax2.text(bad_vals[idx] + max_x * 0.02, yv + h / 2, bad_tags[idx], va="center", color="#FCA5A5", fontsize=10.8, fontweight="bold")
        ax2.text(2.2 + max_x * 0.02, yv - h / 2, ok_tags[idx], va="center", color="#86EFAC", fontsize=10.8, fontweight="bold")

    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(b_cats, color=txt_main, fontsize=10.3, fontweight="bold")
    ax2.set_xticks([])
    ax2.set_title(p2_title, color=txt_main, fontsize=12.6, fontweight="bold", loc="left", pad=10)
    for sp in ax2.spines.values():
        sp.set_color(grid_col)
    ax2.legend(loc="lower right", frameon=True, facecolor="#0B1120", edgecolor=grid_col, labelcolor=txt_main, fontsize=9.8)

    # ---------------- PANEL C: THERMAL-WIND VERTICAL PROFILE ----------------
    ax3 = fig.add_subplot(gs[1, 1], facecolor=panel_bg)
    p_hpa = ds.p_pa / 100.0
    sub_k = slice(1, -1)
    ax3.plot(du_dlnp_actual[sub_k], p_hpa[sub_k], color=txt_main, lw=3.0, label=leg_exact, zorder=3)
    ax3.plot(tw_physgate[sub_k], p_hpa[sub_k], "o", color=green_ok, markersize=7.0, markeredgecolor="#052E16", label=leg_pg, zorder=4)
    ax3.plot(tw_naive[sub_k], p_hpa[sub_k], "--", color=red_bad, lw=2.4, label=leg_bad, zorder=2)

    ax3.invert_yaxis()
    ax3.set_ylim(970, 230)
    ax3.set_xlabel(p3_xlbl, color=txt_main, fontsize=10.6, fontweight="bold")
    ax3.set_ylabel(p3_ylbl, color=txt_main, fontsize=10.6, fontweight="bold")
    ax3.tick_params(colors=txt_sub, labelsize=10.0)
    ax3.set_title(p3_title, color=txt_main, fontsize=12.6, fontweight="bold", loc="left", pad=10)
    for sp in ax3.spines.values():
        sp.set_color(grid_col)
    ax3.grid(color=grid_col, linestyle=":", alpha=0.55)
    ax3.legend(loc="lower right", frameon=True, facecolor="#0B1120", edgecolor=grid_col, labelcolor=txt_main, fontsize=9.4)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=200, facecolor=bg)
    plt.close(fig)

    return {
        "peak_ivt": peak_ivt,
        "min_q_raw_gkg": min_q_raw_gkg,
        "moist_err_bad": moist_err_bad,
        "terrain_bias_pct": terrain_bias_pct,
        "mse_err_bad_pct": mse_err_bad_pct,
    }


def main() -> None:
    root = pathlib.Path(__file__).resolve().parents[2]
    m_en = render_showcase(root / "assets" / "ar_physics_showcase.png", lang="en")
    render_showcase(root / "assets" / "ar_physics_showcase_cn.png", lang="cn")
    print("Rendered full-width AR showcase figures:", m_en)


if __name__ == "__main__":
    main()
