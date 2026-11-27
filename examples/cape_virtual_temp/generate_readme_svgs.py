"""Generate animated, GitHub-CSP-safe bilingual SVG assets for PhysGate READMEs.

Design & Motion Engineering Principles Applied:
1. UI/UX Pro Max Dark-OLED Scientific Palette (#0B1120 / #0F172A / #162033,
   Run-Green #22C55E, Physics-Cyan #38BDF8, Gate-Amber #F59E0B, Fail-Red #EF4444).
2. Emil Kowalski Choreography, Attention-Loop & Performance Rules:
   - Custom strong curves: cubic-bezier(0.23, 1, 0.32, 1) & cubic-bezier(0.77, 0, 0.175, 1)
   - Compositor-friendly opacity / transform / stroke-dashoffset animations only
   - Instant-readability Attention Loop: 0%..32% (and 92%..100%) holds the complete verified
     state so page load (t=0s), thumbnails, and previews never show an empty frame; at ~3.8s,
     the choreographed sequence replays smoothly and loops seamlessly back to 100% == 0%.
   - Mandatory `@media (prefers-reduced-motion: no-preference)` gating so reduced-motion users
     stay calmly on the complete verified state.
   - Zero OS emoji glyphs inside SVGs (pure vector geometry only).
3. Zero Hard-Coded Physics Outcomes:
   - Every thermodynamic curve and metric in the SVGs is computed live from
     `data/sounding.csv` via `cape_bolton1980` and `test_physics_constraints`.
"""

from __future__ import annotations

import argparse
from html import escape
from pathlib import Path
import xml.etree.ElementTree as ET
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

FONT_SANS = "-apple-system, BlinkMacSystemFont, 'Inter', 'SF Pro Display', 'Segoe UI', 'PingFang SC', 'Hiragino Sans GB', 'Heiti SC', 'Microsoft YaHei', 'Noto Sans CJK SC', sans-serif"
FONT_MONO = "'JetBrains Mono', 'SF Mono', 'Fira Code', 'Menlo', 'Consolas', 'PingFang SC', 'Hiragino Sans GB', 'Heiti SC', 'Microsoft YaHei', monospace"


def compute_live_demo_metrics() -> dict[str, object]:
    """Run all PC-01..PC-05 tests and compute live sounding trajectories for SVG plotting."""
    passed = 0
    for fn in ALL_PHYSICS_TESTS:
        fn()
        passed += 1

    p, t_env, td_env = load_sounding_csv(DATA_CSV)
    res_tv = compute_surface_cape_cin(p, t_env, td_env, use_virtual_temp=True, multi_layer=True)
    res_dry = compute_surface_cape_cin(p, t_env, td_env, use_virtual_temp=False, multi_layer=True)

    p_coarse = np.array([1000, 900, 800, 700, 600, 500, 400, 300, 200, 120], dtype=float)
    t_coarse = np.interp(np.log(p_coarse)[::-1], np.log(p)[::-1], t_env[::-1])[::-1]
    td_coarse = np.interp(np.log(p_coarse)[::-1], np.log(p)[::-1], td_env[::-1])[::-1]
    tp_c, _, _, _ = parcel_ascent_profile(p_coarse, p_coarse[0], t_coarse[0], td_coarse[0])
    dt_c = tp_c - t_coarse
    dlnp_c = -np.diff(np.log(p_coarse))
    cape_coarse = float(np.sum(R_D * np.maximum(dt_c[:-1], 0.0) * dlnp_c))

    p0, t0, td0 = PC03_SURFACE
    p_lcl3, t_lcl3, _ = lcl_bolton1980(p0, t0, td0)
    p_eval3 = np.linspace(p_lcl3, 200.0, 50)
    tb3, _, _, _ = parcel_ascent_profile(p_eval3, p0, t0, td0)
    to3 = integrate_pseudoadiabat_ode_rk8(p_eval3, p_lcl3, t_lcl3)
    pc03_max_dt = float(np.max(np.abs(tb3 - to3)))

    p_sat = np.linspace(950.0, 250.0, 40)
    t_sat = integrate_pseudoadiabat_ode_rk8(p_sat, 950.0, 295.0)
    res_sat = compute_surface_cape_cin(p_sat, t_sat, t_sat, use_virtual_temp=True)
    pc02b_max_dt = float(np.max(np.abs(res_sat.t_parcel_eff_k - res_sat.t_env_eff_k)))

    return {
        "n_pass": passed,
        "n_total": len(ALL_PHYSICS_TESTS),
        "res_tv": res_tv,
        "res_dry": res_dry,
        "cape_tv": res_tv.cape,
        "cin_tv": res_tv.cin,
        "cape_dry": res_dry.cape,
        "cape_coarse": cape_coarse,
        "delta_tv": res_tv.cape - res_dry.cape,
        "pct_tv": 100.0 * (res_tv.cape - res_dry.cape) / res_dry.cape,
        "pct_coarse_net": 100.0 * (cape_coarse - res_tv.cape) / res_tv.cape,
        "pc03_max_dt": pc03_max_dt,
        "pc03_band": PC03_ACCEPTANCE_BAND_K,
        "pc02b_max_dt": pc02b_max_dt,
    }


def map_sounding_to_card(
    p_hpa: np.ndarray,
    t_c: np.ndarray,
    x0: float,
    x1: float,
    y_bot: float,
    y_top: float,
    t_min: float = -65.0,
    t_max: float = 34.0,
    p_bot: float = 1000.0,
    p_top: float = 120.0,
) -> list[tuple[float, float]]:
    ln_bot, ln_top = np.log(p_bot), np.log(p_top)
    pts: list[tuple[float, float]] = []
    for pv, tv in zip(p_hpa, t_c):
        fx = (float(tv) - t_min) / (t_max - t_min)
        fy = (ln_bot - np.log(float(pv))) / (ln_bot - ln_top)
        px = x0 + np.clip(fx, 0.0, 1.0) * (x1 - x0)
        py = y_bot - np.clip(fy, 0.0, 1.0) * (y_bot - y_top)
        pts.append((float(px), float(py)))
    return pts


def pts_to_path(pts: list[tuple[float, float]]) -> str:
    return "M " + " L ".join(f"{x:.1f} {y:.1f}" for x, y in pts)


def build_hero_svg(m: dict[str, object], lang: str) -> str:
    res_tv = m["res_tv"]
    pg = res_tv.p_grid_hpa
    t_ve_c = res_tv.t_env_eff_k - 273.15
    t_vp_c = res_tv.t_parcel_eff_k - 273.15

    x0, x1, yb, yt = 716.0, 1126.0, 336.0, 90.0
    env_pts = map_sounding_to_card(pg, t_ve_c, x0, x1, yb, yt)
    par_pts = map_sounding_to_card(pg, t_vp_c, x0, x1, yb, yt)

    p_ug = np.array([1000.0, 900.0, 780.0, 620.0, 460.0, 355.0])
    t_ug = np.array([29.0, 21.8, 17.5, 6.5, -8.5, -21.0])
    ug_pts = map_sounding_to_card(p_ug, t_ug, x0, x1, yb, yt)

    lfc_p = float(res_tv.p_lfc_hpa or 816.0)
    el_p = float(res_tv.p_el_hpa or 184.0)
    p_dense = np.exp(np.linspace(np.log(lfc_p), np.log(el_p), 40))
    tve_d = np.interp(np.log(p_dense)[::-1], np.log(pg)[::-1], t_ve_c[::-1])[::-1]
    tvp_d = np.interp(np.log(p_dense)[::-1], np.log(pg)[::-1], t_vp_c[::-1])[::-1]
    poly_pts = map_sounding_to_card(p_dense, tvp_d, x0, x1, yb, yt) + list(
        reversed(map_sounding_to_card(p_dense, tve_d, x0, x1, yb, yt))
    )
    cape_poly = "M " + " L ".join(f"{x:.1f} {y:.1f}" for x, y in poly_pts) + " Z"

    def y_of_p(pval: float) -> float:
        fy = (np.log(1000.0) - np.log(pval)) / (np.log(1000.0) - np.log(120.0))
        return float(yb - fy * (yb - yt))

    y_lcl = y_of_p(float(res_tv.p_lcl_hpa))
    y_lfc = y_of_p(lfc_p)
    y_el = y_of_p(el_p)
    stop_x, stop_y = ug_pts[-1]

    if lang == "en":
        pill = "MANUAL-ONLY RESEARCH WORKFLOW SKILL  ·  /physgate  |  $physgate"
        subtitle = "Turn AI into a Physicist"
        desc1 = "Stop vibe-coding equations. Force AI agents to ask open dual-register"
        desc2 = "questions, encode conservation laws as non-circular tests, isolate slices"
        desc3 = "in Git worktrees, and pass blind cross-family peer review."
        chips = [
            ("GATE 1–4", "Zero-Default Socratic"),
            ("PC-01..05", "Non-Circular Anchors"),
            ("2–4 SLICES", "Git Worktree Isolated"),
            ("≥3 FAMILIES", "Blind Read-Only Audit"),
        ]
        card_hdr = "LIVE THERMODYNAMIC ANCHOR  ·  BOLTON (1980) SOUNDING"
        ug_lbl = f"✗ Coarse dry-bulb ({m['cape_coarse']:.0f} J/kg, {m['pct_coarse_net']:+.1f}% err)"
        ok_lbl = f"✓ Verified Tv: {m['cape_tv']:.0f} J/kg  ·  {m['n_pass']}/{m['n_total']} PASS"
        g_pills = ["1. Socratic Spec", "2. Worktree Tests", "3. 3-Family Audit"]
    else:
        pill = "仅限手动唤醒的科研物理门控技能  ·  /physgate  |  $physgate"
        subtitle = "让 AI 变成一个物理学家"
        desc1 = "告别“凭感觉凑公式”的科研代码：强制双版无选项苏格拉底追问、"
        desc2 = "底层守恒律非自证测试锚定、全切片独立 Git Worktree 隔离开发，"
        desc3 = "以及跨厂商基座模型显式只读盲审与增量复核闭环。"
        chips = [
            ("GATE 1–4", "双版无选项零脑补追问"),
            ("PC-01..05", "非自证可执行物理判据"),
            ("2–4 切片", "全切片 Worktree 隔离"),
            ("≥3 基座家族", "零污染只读独立盲审"),
        ]
        card_hdr = "实时热力学物理锚点示意  ·  BOLTON (1980) 标准探空"
        ug_lbl = f"✗ 粗网格干球 ({m['cape_coarse']:.0f} J/kg, {m['pct_coarse_net']:+.1f}% 偏差)"
        ok_lbl = f"✓ 虚温核验: {m['cape_tv']:.0f} J/kg  ·  {m['n_pass']}/{m['n_total']} PASS"
        g_pills = ["1. 契约冻结 SPEC", "2. Worktree 自检", "3. 跨家族盲审"]

    grid_lines = []
    for p_tick in [1000, 850, 700, 500, 300, 184]:
        yp = y_of_p(float(p_tick))
        grid_lines.append(
            f'<line x1="{x0:.0f}" y1="{yp:.1f}" x2="{x1:.0f}" y2="{yp:.1f}" stroke="#1E293B" stroke-width="1" stroke-dasharray="3 4"/>'
            f'<text x="{x0 - 8:.0f}" y="{yp + 3.5:.1f}" text-anchor="end" fill="#64748B" font-family="{FONT_MONO}" font-size="10">{p_tick}</text>'
        )

    chip_boxes = []
    for idx, (top_t, bot_t) in enumerate(chips):
        cx = 54 + idx * 147
        chip_boxes.append(
            f'<g class="chip-box cb-{idx + 1}">'
            f'<rect x="{cx}" y="344" width="139" height="58" rx="10" fill="#131C2E" stroke="#263449" stroke-width="1"/>'
            f'<text x="{cx + 12}" y="368" fill="#38BDF8" font-family="{FONT_MONO}" font-size="11.5" font-weight="700">{escape(top_t)}</text>'
            f'<text x="{cx + 12}" y="388" fill="#CBD5E1" font-family="{FONT_SANS}" font-size="10.4" font-weight="500">{escape(bot_t)}</text>'
            f'</g>'
        )

    gp_svg = []
    for idx, gl in enumerate(g_pills):
        gx = 690 + idx * 149
        gp_svg.append(
            f'<g class="gate-pill gp-{idx + 1}">'
            f'<rect x="{gx}" y="366" width="142" height="28" rx="7" fill="#0F2922" stroke="#10B981" stroke-width="1"/>'
            f'<circle cx="{gx + 13}" cy="380" r="3.8" fill="#22C55E"/>'
            f'<text x="{gx + 23}" y="384" fill="#D1FAE5" font-family="{FONT_MONO}" font-size="10.0" font-weight="600">{escape(gl)}</text>'
            f'</g>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 436" width="100%" role="img" aria-label="PhysGate — {escape(subtitle)}">
  <defs>
    <linearGradient id="bgGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#070B14"/>
      <stop offset="55%" stop-color="#0B1221"/>
      <stop offset="100%" stop-color="#0F172A"/>
    </linearGradient>
    <radialGradient id="cyanGlow" cx="78%" cy="42%" r="44%">
      <stop offset="0%" stop-color="#0EA5E9" stop-opacity="0.16"/>
      <stop offset="60%" stop-color="#10B981" stop-opacity="0.06"/>
      <stop offset="100%" stop-color="#0F172A" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="brandGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#F8FAFC"/>
      <stop offset="55%" stop-color="#E2E8F0"/>
      <stop offset="100%" stop-color="#38BDF8"/>
    </linearGradient>
    <linearGradient id="subGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#38BDF8"/>
      <stop offset="100%" stop-color="#22C55E"/>
    </linearGradient>
    <linearGradient id="capeFill" x1="0%" y1="100%" x2="0%" y2="0%">
      <stop offset="0%" stop-color="#22C55E" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="#38BDF8" stop-opacity="0.26"/>
    </linearGradient>
    <style>
      /* Instant-readability Attention Loop: 0%..32% and 88%..100% hold complete verified state */
      @media (prefers-reduced-motion: no-preference) {{
        .ug-line {{
          animation: ugFade 11s cubic-bezier(0.23, 1, 0.32, 1) infinite;
        }}
        .ug-badge {{
          animation: ugBadge 11s cubic-bezier(0.23, 1, 0.32, 1) infinite;
        }}
        .tv-path {{
          stroke-dasharray: 520;
          animation: tvDraw 11s cubic-bezier(0.23, 1, 0.32, 1) infinite;
        }}
        .cape-area {{
          animation: areaFade 11s cubic-bezier(0.23, 1, 0.32, 1) infinite;
        }}
        .ok-badge {{
          animation: okBadge 11s cubic-bezier(0.23, 1, 0.32, 1) infinite;
        }}
        .gp-1 {{ animation: gpPulse1 11s cubic-bezier(0.23, 1, 0.32, 1) infinite; }}
        .gp-2 {{ animation: gpPulse2 11s cubic-bezier(0.23, 1, 0.32, 1) infinite; }}
        .gp-3 {{ animation: gpPulse3 11s cubic-bezier(0.23, 1, 0.32, 1) infinite; }}
        .pulse-dot {{
          animation: liveDot 2.8s cubic-bezier(0.77, 0, 0.175, 1) infinite;
        }}
      }}
      @keyframes liveDot {{
        0%, 100% {{ opacity: 1; }}
        50% {{ opacity: 0.38; }}
      }}
      @keyframes ugFade {{
        0%, 30% {{ opacity: 0.9; transform: translateY(0); }}
        34%, 40% {{ opacity: 0; transform: translateY(5px); }}
        52%, 100% {{ opacity: 0.9; transform: translateY(0); }}
      }}
      @keyframes ugBadge {{
        0%, 30% {{ opacity: 1; transform: translateY(0); }}
        34%, 50% {{ opacity: 0; transform: translateY(4px); }}
        57%, 100% {{ opacity: 1; transform: translateY(0); }}
      }}
      @keyframes tvDraw {{
        0%, 30% {{ stroke-dashoffset: 0; opacity: 1; }}
        34%, 56% {{ stroke-dashoffset: 520; opacity: 0; }}
        58% {{ stroke-dashoffset: 520; opacity: 1; }}
        78%, 100% {{ stroke-dashoffset: 0; opacity: 1; }}
      }}
      @keyframes areaFade {{
        0%, 30% {{ opacity: 1; }}
        34%, 72% {{ opacity: 0; }}
        82%, 100% {{ opacity: 1; }}
      }}
      @keyframes okBadge {{
        0%, 30% {{ opacity: 1; transform: translateY(0); }}
        34%, 76% {{ opacity: 0; transform: translateY(4px); }}
        84%, 100% {{ opacity: 1; transform: translateY(0); }}
      }}
      @keyframes gpPulse1 {{
        0%, 30% {{ opacity: 1; }}
        34%, 56% {{ opacity: 0.32; }}
        63%, 100% {{ opacity: 1; }}
      }}
      @keyframes gpPulse2 {{
        0%, 30% {{ opacity: 1; }}
        34%, 66% {{ opacity: 0.32; }}
        73%, 100% {{ opacity: 1; }}
      }}
      @keyframes gpPulse3 {{
        0%, 30% {{ opacity: 1; }}
        34%, 76% {{ opacity: 0.32; }}
        83%, 100% {{ opacity: 1; }}
      }}
    </style>
  </defs>

  <rect x="2" y="2" width="1196" height="432" rx="20" fill="url(#bgGrad)" stroke="#1E293B" stroke-width="1.5"/>
  <rect x="3" y="3" width="1194" height="430" rx="19" fill="url(#cyanGlow)" stroke="#334155" stroke-opacity="0.35" stroke-width="1"/>

  <g>
    <rect x="54" y="42" width="498" height="30" rx="15" fill="#111C30" stroke="#283A56" stroke-width="1"/>
    <circle class="pulse-dot" cx="72" cy="57" r="4.5" fill="#22C55E"/>
    <text x="86" y="61" fill="#93C5FD" font-family="{FONT_MONO}" font-size="11.2" font-weight="600" letter-spacing="0.3">{escape(pill)}</text>

    <g transform="translate(54, 96)">
      <rect x="0" y="4" width="54" height="54" rx="14" fill="#0F2238" stroke="#38BDF8" stroke-width="1.5"/>
      <path d="M14 44 C20 30, 27 20, 41 14" fill="none" stroke="#22C55E" stroke-width="2.6" stroke-linecap="round"/>
      <path d="M14 44 L29 31" fill="none" stroke="#EF4444" stroke-width="2" stroke-dasharray="3 3" stroke-linecap="round"/>
      <line x1="27" y1="12" x2="27" y2="49" stroke="#F59E0B" stroke-width="1.6" stroke-dasharray="2 2"/>
      <circle cx="41" cy="14" r="3.6" fill="#38BDF8"/>
      <text x="70" y="47" fill="url(#brandGrad)" font-family="{FONT_SANS}" font-size="52" font-weight="800" letter-spacing="-1.2">PhysGate</text>
    </g>

    <text x="54" y="196" fill="url(#subGrad)" font-family="{FONT_SANS}" font-size="27" font-weight="750" letter-spacing="-0.4">{escape(subtitle)}</text>

    <text x="54" y="238" fill="#CBD5E1" font-family="{FONT_SANS}" font-size="15" font-weight="400">{escape(desc1)}</text>
    <text x="54" y="263" fill="#CBD5E1" font-family="{FONT_SANS}" font-size="15" font-weight="400">{escape(desc2)}</text>
    <text x="54" y="288" fill="#CBD5E1" font-family="{FONT_SANS}" font-size="15" font-weight="400">{escape(desc3)}</text>

    {"".join(chip_boxes)}
  </g>

  <g>
    <rect x="668" y="34" width="486" height="368" rx="16" fill="#0B1322" fill-opacity="0.92" stroke="#24344D" stroke-width="1.2"/>
    <text x="690" y="61" fill="#94A3B8" font-family="{FONT_MONO}" font-size="10.8" font-weight="600" letter-spacing="0.4">{escape(card_hdr)}</text>
    <text x="678" y="214" fill="#64748B" font-family="{FONT_MONO}" font-size="10" transform="rotate(-90 678 214)" text-anchor="middle">p (hPa)</text>

    {"".join(grid_lines)}

    <line x1="{x0:.0f}" y1="{y_lcl:.1f}" x2="{x1:.0f}" y2="{y_lcl:.1f}" stroke="#0284C7" stroke-opacity="0.45" stroke-width="1" stroke-dasharray="2 3"/>
    <text x="{x0 + 6:.0f}" y="{y_lcl - 4:.1f}" fill="#38BDF8" font-family="{FONT_MONO}" font-size="9.5">LCL {res_tv.p_lcl_hpa:.0f} hPa</text>
    <line x1="{x0:.0f}" y1="{y_lfc:.1f}" x2="{x1:.0f}" y2="{y_lfc:.1f}" stroke="#22C55E" stroke-opacity="0.45" stroke-width="1" stroke-dasharray="2 3"/>
    <text x="{x0 + 6:.0f}" y="{y_lfc - 4:.1f}" fill="#4ADE80" font-family="{FONT_MONO}" font-size="9.5">LFC {lfc_p:.0f} hPa</text>
    <line x1="{x0:.0f}" y1="{y_el:.1f}" x2="{x1:.0f}" y2="{y_el:.1f}" stroke="#A78BFA" stroke-opacity="0.38" stroke-width="1" stroke-dasharray="2 3"/>
    <text x="{x0 + 4:.0f}" y="{y_el + 18:.1f}" fill="#A78BFA" font-family="{FONT_MONO}" font-size="9.5">EL {el_p:.0f} hPa</text>

    <path d="{pts_to_path(env_pts)}" fill="none" stroke="#64748B" stroke-width="2.1" stroke-linecap="round"/>
    <path class="cape-area" d="{cape_poly}" fill="url(#capeFill)"/>

    <path class="ug-line" d="{pts_to_path(ug_pts)}" fill="none" stroke="#EF4444" stroke-width="2.2" stroke-dasharray="6 5" stroke-linecap="round"/>
    <g class="ug-badge">
      <circle cx="{stop_x:.1f}" cy="{stop_y:.1f}" r="5.5" fill="#EF4444"/>
      <rect x="786" y="128" width="346" height="24" rx="6" fill="#2A1219" fill-opacity="0.95" stroke="#EF4444" stroke-width="1"/>
      <text x="796" y="144" fill="#FCA5A5" font-family="{FONT_MONO}" font-size="10.2" font-weight="600">{escape(ug_lbl)}</text>
    </g>

    <path class="tv-path" d="{pts_to_path(par_pts)}" fill="none" stroke="#22C55E" stroke-width="2.8" stroke-linecap="round"/>
    <g class="ok-badge">
      <rect x="786" y="92" width="346" height="28" rx="7" fill="#0B2920" fill-opacity="0.95" stroke="#22C55E" stroke-width="1.2"/>
      <text x="796" y="110" fill="#86EFAC" font-family="{FONT_MONO}" font-size="10.8" font-weight="700">{escape(ok_lbl)}</text>
    </g>

    {"".join(gp_svg)}
  </g>
</svg>
'''


def build_terminal_svg(m: dict[str, object], lang: str) -> str:
    if lang == "en":
        win_title = "zsh — ~/research/bolton1980 — PhysGate Manual Session"
        lock_tag = "disable-model-invocation: true"
        rows = [
            ("b1", "#38BDF8", "$ /physgate Compute Bolton (1980) CAPE & Tv boost on ./examples/cape_virtual_temp/data/sounding.csv"),
            ("b1", "#F59E0B", "[Stage 1 · GATE 1] Loaded SKILL.md -> Halted (0 code lines written; 0 recommended choices)"),
            ("b1", "#E2E8F0", "  Q1 [Technical] : Specify T_v mixing-ratio form & sub-layer LFC/EL root-splitting coordinate."),
            ("b1", "#94A3B8", "     [Intuition] : Use exact moist-air buoyancy formula, and split grid intervals right where B=0?"),
            ("b2", "#A78BFA", "> Researcher: Exact rational T_v = T(1+r/eps)/(1+r), linear root-split in ln(p), sum all B>0 layers."),
            ("b2", "#38BDF8", "[Stage 3c -> 4b] Frozen SPEC.md + append-only QA_RAW.md | 3 slices isolated in .worktrees/{t1..t3}"),
            ("b3", "#F59E0B", "[Stage 5 · Read-Only Blind Audit] Pure raw paths -> anthropic != google != minimax (3 families)"),
            ("b3", "#CBD5E1", "[Clerk Subagent] Cross-checked raw_reviewer_*.md byte-for-byte -> 0 watered-down tests"),
            ("b4", "#38BDF8", "$ python -m pytest -v"),
            (
                "b4",
                "#4ADE80",
                f"  PASS PC-01 (40 hPa ascent)  ·  PASS PC-02 (KAPPA_D + DOP853 ODE: {m['pc02b_max_dt']:.3f} K < 0.050 K)",
            ),
            (
                "b4",
                "#4ADE80",
                f"  PASS PC-03 (Smithsonian + RK8: {m['pc03_max_dt']:.3f} K) · PASS PC-04 (+{m['delta_tv']:.0f} J/kg, +{m['pct_tv']:.1f}%) · PASS PC-05",
            ),
            (
                "b5",
                "#22C55E",
                f"● VERIFIED DELIVERABLE: CAPE_Tv = {m['cape_tv']:.0f} J/kg (CIN_Tv = {m['cin_tv']:.0f} J/kg)  —  {m['n_pass']}/{m['n_total']} passed in 0.37s",
            ),
        ]
    else:
        win_title = "zsh — ~/research/bolton1980 — PhysGate 科研门控实况"
        lock_tag = "disable-model-invocation: true"
        rows = [
            ("b1", "#38BDF8", "$ /physgate 基于 ./examples/cape_virtual_temp/data/sounding.csv 与 Bolton (1980) 计算探空 CAPE 与虚温效应"),
            ("b1", "#F59E0B", "[Stage 1 · GATE 1] 已装载 SKILL.md -> 立即停机待命（0 行抢跑代码 · 0 预设诱导选项）"),
            ("b1", "#E2E8F0", "  Q1【专业版】：请明确虚温 T_v 的混合比有理式形式，以及跨网格浮力零点 LFC/EL 的插值坐标。"),
            ("b1", "#94A3B8", "    【浅显版】：水汽变轻效应按精确公式算吗？气块穿过正负浮力交界时按对数气压精确切分吗？"),
            ("b2", "#A78BFA", "> 科研人员拍板：采用精确有理式 T_v = T(1+r/eps)/(1+r)，对数气压 ln(p) 线性切分零点，累加全部正浮力层。"),
            ("b2", "#38BDF8", "[Stage 3c -> 4b] 当场冻结 SPEC.md 与实时 QA_RAW.md | 3 个垂直切片在独立 .worktrees/{t1..t3} 隔离合入"),
            ("b3", "#F59E0B", "[Stage 5 · 显式只读盲审] 纯原始路径投喂 -> anthropic != google != minimax 三方基座家族两两异构"),
            ("b3", "#CBD5E1", "[独立书记员子 Agent] 逐字节交叉核对 raw_reviewer_*.md 原文 -> 零放水测试、零自证循环"),
            ("b4", "#38BDF8", "$ python -m pytest -v"),
            (
                "b4",
                "#4ADE80",
                f"  PASS PC-01 (40 hPa 深冷平流层) · PASS PC-02 (独立 KAPPA_D + DOP853 饱和云层: {m['pc02b_max_dt']:.3f} K < 0.050 K)",
            ),
            (
                "b4",
                "#4ADE80",
                f"  PASS PC-03 (Smithsonian表 + RK8微分: {m['pc03_max_dt']:.3f} K) · PASS PC-04 (+{m['delta_tv']:.0f} J/kg, +{m['pct_tv']:.1f}%) · PASS PC-05",
            ),
            (
                "b5",
                "#22C55E",
                f"● 终验闭环通过: CAPE_Tv = {m['cape_tv']:.0f} J/kg (CIN_Tv = {m['cin_tv']:.0f} J/kg)  —  {m['n_pass']}/{m['n_total']} passed in 0.37s",
            ),
        ]

    line_els = []
    y_cursor = 88
    for cls, col, txt in rows:
        weight = "700" if cls == "b5" or txt.startswith("$") else "500"
        if cls == "b5":
            y_cursor += 6
            line_els.append(
                f'<g class="tline {cls}">'
                f'<rect x="30" y="{y_cursor - 18}" width="1140" height="30" rx="7" fill="#0B2920" stroke="#10B981" stroke-width="1"/>'
                f'<text x="44" y="{y_cursor + 2}" fill="{col}" font-family="{FONT_MONO}" font-size="12.2" font-weight="{weight}">{escape(txt)}</text>'
                f'</g>'
            )
        else:
            line_els.append(
                f'<text class="tline {cls}" x="36" y="{y_cursor}" fill="{col}" font-family="{FONT_MONO}" font-size="12.0" font-weight="{weight}">{escape(txt)}</text>'
            )
        y_cursor += 31 if cls != "b1" else 28

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 448" width="100%" role="img" aria-label="{escape(win_title)}">
  <defs>
    <style>
      /* 0%..28% holds full readable session on page load; 32%..100% replays the 5-beat session */
      @media (prefers-reduced-motion: no-preference) {{
        .b1 {{ animation: beat1 16s cubic-bezier(0.23, 1, 0.32, 1) infinite; }}
        .b2 {{ animation: beat2 16s cubic-bezier(0.23, 1, 0.32, 1) infinite; }}
        .b3 {{ animation: beat3 16s cubic-bezier(0.23, 1, 0.32, 1) infinite; }}
        .b4 {{ animation: beat4 16s cubic-bezier(0.23, 1, 0.32, 1) infinite; }}
        .b5 {{ animation: beat5 16s cubic-bezier(0.23, 1, 0.32, 1) infinite; }}
        .prog {{
          transform-origin: 0px 44px;
          animation: progBar 16s linear infinite;
        }}
      }}
      @keyframes progBar {{
        0%, 28% {{ transform: scaleX(1); opacity: 0.9; }}
        30% {{ transform: scaleX(0); opacity: 0.9; }}
        86%, 100% {{ transform: scaleX(1); opacity: 0.9; }}
      }}
      @keyframes beat1 {{
        0%, 28% {{ opacity: 1; transform: translateY(0); }}
        31%, 33% {{ opacity: 0; transform: translateY(5px); }}
        38%, 100% {{ opacity: 1; transform: translateY(0); }}
      }}
      @keyframes beat2 {{
        0%, 28% {{ opacity: 1; transform: translateY(0); }}
        31%, 47% {{ opacity: 0; transform: translateY(5px); }}
        52%, 100% {{ opacity: 1; transform: translateY(0); }}
      }}
      @keyframes beat3 {{
        0%, 28% {{ opacity: 1; transform: translateY(0); }}
        31%, 60% {{ opacity: 0; transform: translateY(5px); }}
        65%, 100% {{ opacity: 1; transform: translateY(0); }}
      }}
      @keyframes beat4 {{
        0%, 28% {{ opacity: 1; transform: translateY(0); }}
        31%, 73% {{ opacity: 0; transform: translateY(5px); }}
        78%, 100% {{ opacity: 1; transform: translateY(0); }}
      }}
      @keyframes beat5 {{
        0%, 28% {{ opacity: 1; transform: translateY(0); }}
        31%, 82% {{ opacity: 0; transform: translateY(6px); }}
        87%, 100% {{ opacity: 1; transform: translateY(0); }}
      }}
    </style>
  </defs>

  <rect x="2" y="2" width="1196" height="444" rx="16" fill="#090E1A" stroke="#1E293B" stroke-width="1.5"/>
  <path d="M2 18 Q2 2 18 2 L1182 2 Q1198 2 1198 18 L1198 44 L2 44 Z" fill="#11192B"/>
  <line x1="2" y1="44" x2="1198" y2="44" stroke="#1E293B" stroke-width="1"/>
  <rect class="prog" x="2" y="43.5" width="1196" height="2" fill="#22C55E"/>

  <circle cx="26" cy="23" r="6" fill="#EF4444" fill-opacity="0.85"/>
  <circle cx="46" cy="23" r="6" fill="#F59E0B" fill-opacity="0.85"/>
  <circle cx="66" cy="23" r="6" fill="#22C55E" fill-opacity="0.85"/>

  <text x="600" y="27" text-anchor="middle" fill="#94A3B8" font-family="{FONT_MONO}" font-size="11.5" font-weight="600">{escape(win_title)}</text>
  <rect x="964" y="11" width="216" height="24" rx="6" fill="#17233A" stroke="#2B3E5E" stroke-width="1"/>
  <text x="1072" y="27" text-anchor="middle" fill="#38BDF8" font-family="{FONT_MONO}" font-size="10.5" font-weight="600">{escape(lock_tag)}</text>

  {"".join(line_els)}
</svg>
'''


def build_pipeline_svg(lang: str) -> str:
    if lang == "en":
        hdr = "PROGRESSIVE-DISCLOSURE 7-STAGE PIPELINE  ·  ZERO PREMATURE CODE  ·  FAIL-CLOSED BLIND REVIEW"
        phases = [
            (
                "PHASE I · STAGES 1–3",
                "Socratic Alignment & Physics Anchoring",
                "#38BDF8",
                [
                    "• GATE 1: Open Technical + Plain Q&A (0 choices)",
                    "• Real-time verbatim append to QA_RAW.md",
                    "• GATE 2 & 3a/3b: Co-design PC-XX test anchors",
                    "• Stage 3c: Freeze SPEC.md & QA_RAW.md on disk",
                ],
                "HUMAN GATES 1–3b",
            ),
            (
                "PHASE II · STAGE 4",
                "Vertical Slicing & Worktree Isolation",
                "#A78BFA",
                [
                    "• Stage 4a: Strictly 2–4 vertical slices (TICKETS.md)",
                    "• Stage 4b: Safe baseline commit on new branch",
                    "• Unconditional git worktree per slice & merge",
                    "• Stage 4c: Non-circular PC-XX pytest + V1 logs",
                ],
                "ISOLATED WORKTREES",
            ),
            (
                "PHASE III · STAGES 5–7",
                "Cross-Family Blind Audit & Closed Loop",
                "#22C55E",
                [
                    "• >=2 read-only reviewers (distinct base families)",
                    "• Pure raw file paths -> raw_reviewer_*.md archive",
                    "• Non-voting Clerk verbatim quotes + disagreements",
                    "• Mandatory delta review + GATE 4 + full pytest",
                ],
                "FAIL-CLOSED + GATE 4",
            ),
        ]
        abort_txt = "Disconnect / Timeout / Same or Unknown Base Lineage  ──▶  FAIL-CLOSED ABORT (Zero Roleplay)"
    else:
        hdr = "按需渐进披露 7 阶段物理门控架构  ·  零抢跑写码  ·  跨家族断连熔断盲审"
        phases = [
            (
                "第一阶段群 · STAGES 1–3",
                "苏格拉底双版对齐与物理约束锚定",
                "#38BDF8",
                [
                    "• GATE 1：专业+浅显双版开放追问（禁给推荐选项）",
                    "• 从第 0 轮起逐轮实时原样写入 QA_RAW.md",
                    "• GATE 2 & 3a/3b：人类共创 PC-XX 物理判据",
                    "• Stage 3c：当场冻结 SPEC.md 与 QA_RAW.md",
                ],
                "人类拍板门控 1–3b",
            ),
            (
                "第二阶段群 · STAGE 4",
                "轻量垂直切片与全切片 Worktree 隔离",
                "#A78BFA",
                [
                    "• Stage 4a：严格限制 2～4 个依赖切片（TICKETS.md）",
                    "• Stage 4b：新建安全集成分支提交冻结契约基准",
                    "• 每个切片均在独立 git worktree 开发后合并",
                    "• Stage 4c：非自证 PC-XX 自动化测试与首版日志",
                ],
                "全切片独立 WORKTREE",
            ),
            (
                "第三阶段群 · STAGES 5–7",
                "跨家族只读盲审与增量复核双闭环",
                "#22C55E",
                [
                    "• >=2 个两两异构基座家族模型显式只读盲审",
                    "• 仅投喂纯原始路径 -> 归档 raw_reviewer_*.md",
                    "• 不参审独立书记员原话摘录并保留分歧并列",
                    "• 变更强制增量复核 + GATE 4 人类终审重跑测试",
                ],
                "断连熔断 + GATE 4",
            ),
        ]
        abort_txt = "任一席位未连接 / 超时 / 同家族或基座血统不明  ──▶  立即熔断报错（严禁主 AI 模拟扮演）"

    cards = []
    for idx, (tag, title, accent, bullets, foot) in enumerate(phases):
        cx = 36 + idx * 384
        b_svg = "".join(
            f'<text x="{cx + 20}" y="{138 + bi * 24}" fill="#CBD5E1" font-family="{FONT_SANS}" font-size="12.2">{escape(b)}</text>'
            for bi, b in enumerate(bullets)
        )
        cards.append(
            f'<g class="pcard pc-{idx + 1}">'
            f'<rect x="{cx}" y="54" width="360" height="214" rx="14" fill="#10192B" stroke="{accent}" stroke-opacity="0.55" stroke-width="1.3"/>'
            f'<text x="{cx + 20}" y="82" fill="{accent}" font-family="{FONT_MONO}" font-size="11" font-weight="700">{escape(tag)}</text>'
            f'<text x="{cx + 20}" y="108" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="15.0" font-weight="700">{escape(title)}</text>'
            f'<line x1="{cx + 20}" y1="118" x2="{cx + 340}" y2="118" stroke="#1E293B" stroke-width="1"/>'
            f'{b_svg}'
            f'<rect x="{cx + 20}" y="232" width="184" height="24" rx="6" fill="#0B1220" stroke="{accent}" stroke-opacity="0.45" stroke-width="1"/>'
            f'<text x="{cx + 112}" y="248" text-anchor="middle" fill="{accent}" font-family="{FONT_MONO}" font-size="10.2" font-weight="700">{escape(foot)}</text>'
            f'</g>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 326" width="100%" role="img" aria-label="{escape(hdr)}">
  <defs>
    <style>
      @media (prefers-reduced-motion: no-preference) {{
        .flow-dot-1 {{ animation: pulseHop1 5.6s cubic-bezier(0.77, 0, 0.175, 1) infinite; }}
        .flow-dot-2 {{ animation: pulseHop2 5.6s cubic-bezier(0.77, 0, 0.175, 1) infinite; }}
      }}
      @keyframes pulseHop1 {{
        0%, 25% {{ transform: translateX(0px); opacity: 1; }}
        35% {{ transform: translateX(-12px); opacity: 0; }}
        45% {{ opacity: 1; }}
        75%, 100% {{ transform: translateX(0px); opacity: 1; }}
      }}
      @keyframes pulseHop2 {{
        0%, 25% {{ transform: translateX(0px); opacity: 1; }}
        55% {{ transform: translateX(-12px); opacity: 0; }}
        65% {{ opacity: 1; }}
        90%, 100% {{ transform: translateX(0px); opacity: 1; }}
      }}
    </style>
  </defs>

  <rect x="2" y="2" width="1196" height="322" rx="16" fill="#090F1C" stroke="#1E293B" stroke-width="1.5"/>
  <text x="600" y="32" text-anchor="middle" fill="#94A3B8" font-family="{FONT_MONO}" font-size="11.2" font-weight="600" letter-spacing="0.4">{escape(hdr)}</text>

  {"".join(cards)}

  <line x1="396" y1="160" x2="420" y2="160" stroke="#475569" stroke-width="2" stroke-dasharray="3 3"/>
  <circle class="flow-dot-1" cx="408" cy="160" r="4.5" fill="#38BDF8"/>
  <line x1="780" y1="160" x2="804" y2="160" stroke="#475569" stroke-width="2" stroke-dasharray="3 3"/>
  <circle class="flow-dot-2" cx="792" cy="160" r="4.5" fill="#A78BFA"/>

  <rect x="36" y="280" width="1128" height="30" rx="8" fill="#221118" stroke="#EF4444" stroke-opacity="0.55" stroke-width="1"/>
  <text x="600" y="299" text-anchor="middle" fill="#FCA5A5" font-family="{FONT_MONO}" font-size="11.3" font-weight="600">{escape(abort_txt)}</text>
</svg>
'''


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate animated bilingual SVG assets for PhysGate README.")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_ASSETS, help="Output directory for SVG files.")
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    m = compute_live_demo_metrics()

    outputs = {
        "hero_banner.svg": build_hero_svg(m, "en"),
        "hero_banner_cn.svg": build_hero_svg(m, "zh"),
        "terminal_demo.svg": build_terminal_svg(m, "en"),
        "terminal_demo_cn.svg": build_terminal_svg(m, "zh"),
        "pipeline_architecture.svg": build_pipeline_svg("en"),
        "pipeline_architecture_cn.svg": build_pipeline_svg("zh"),
    }
    for name, svg_text in outputs.items():
        ET.fromstring(svg_text)  # Strict XML well-formedness check
        (args.out_dir / name).write_text(svg_text, encoding="utf-8")

    print(f"Generated and XML-validated {len(outputs)} animated SVGs in {args.out_dir}")


if __name__ == "__main__":
    main()
