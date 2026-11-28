"""Generate cute-premium Pixel-Mascot animated SVGs for PhysGate READMEs.

Mascot Cast (Exact 15x12 Pixel Matrices):
1. Clawd (#D97757 terracotta coral) — Official Claude Code style mascot (Main AI Executor)
2. Gemini Star-Bot (#4C83F6 royal sky + #A08FFD sparkle crown) — External Blind Reviewer A
3. Codex Bracket-Bot (#E7EAF1 ice silver + #0DA37E teal core) — External Blind Reviewer B
4. Physicist Human & Amber Clerk Bot — Human-in-the-loop Gatekeeper & Verbatim Clerk
"""

from __future__ import annotations

import argparse
from html import escape
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np

from cape_bolton1980 import compute_surface_cape_cin, load_sounding_csv
from test_physics_constraints import ALL_PHYSICS_TESTS, DATA_CSV

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ASSETS = ROOT / "assets"

FONT_SANS = "-apple-system, BlinkMacSystemFont, 'Inter', 'SF Pro Rounded', 'SF Pro Display', 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', sans-serif"
FONT_MONO = "'JetBrains Mono', 'SF Mono', 'Menlo', 'Consolas', 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', monospace"

# Exact 15x12 pixel grids extracted from user's uploaded sprites + matching-scale Clawd
WHITE_BOT_GRID = [
    "....#######....",
    "...#########...",
    "...#########...",
    "...##E###E##...",
    "##.#########.##",
    "#..#########..#",
    "#..####T####..#",
    "#..#########..#",
    "##.#########.##",
    "...#########...",
    "....##...##....",
    "...###...###...",
]

BLUE_BOT_GRID = [
    ".......P.......",
    "......###......",
    ".....#####.....",
    "....#######....",
    "...#########...",
    "..##E#####E##..",
    "###############",
    ".#############.",
    "...#########...",
    "...#########...",
    "...#.#...#.#...",
    "...#.#...#.#...",
]

CLAWD_BOT_GRID = [
    "...............",
    "..###########..",
    "..###########..",
    "..###E###E###..",
    "###############",
    "###############",
    "..###########..",
    "..###########..",
    "..###########..",
    "...#.#...#.#...",
    "...#.#...#.#...",
    "...............",
]

HUMAN_SCI_GRID = [
    "....#######....",
    "...#########...",
    "...##SSSSS##...",
    "...#SGSSSGSS...",
    "...#SSSSSSS#...",
    "....SSSSSSS....",
    "...WWWWWWWWW...",
    "..WWWWAAACWWW..",
    "..WWWWAAACWWW..",
    "...WWWWWWWWW...",
    "....DD...DD....",
    "...DDD...DDD...",
]

PALETTES = {
    "clawd": {"#": "#D97757", "E": "#111827"},
    "blue": {"#": "#4C83F6", "P": "#A08FFD", "E": "#090D16"},
    "white": {"#": "#E7EAF1", "T": "#0DA37E", "E": "#090D16"},
    "clerk": {"#": "#FBBF24", "T": "#0F172A", "E": "#090D16"},
    "human": {
        "#": "#334155",
        "S": "#FDBA74",
        "G": "#0F172A",
        "W": "#F8FAFC",
        "A": "#38BDF8",
        "C": "#E2E8F0",
        "D": "#475569",
    },
}


def render_pixel_sprite(grid: list[str], palette: dict[str, str], px: float = 5.0) -> str:
    """Convert an ASCII pixel matrix into crisp SVG <rect> elements merged row-wise."""
    rects: list[str] = []
    for r, row in enumerate(grid):
        c = 0
        n = len(row)
        while c < n:
            ch = row[c]
            if ch == "." or ch not in palette:
                c += 1
                continue
            c_end = c + 1
            while c_end < n and row[c_end] == ch:
                c_end += 1
            col = palette[ch]
            cls = ' class="px-eye"' if ch == "E" else ""
            rects.append(
                f'<rect{cls} x="{c * px:.1f}" y="{r * px:.1f}" width="{(c_end - c) * px + 0.25:.2f}" height="{px + 0.25:.2f}" fill="{col}"/>'
            )
            c = c_end
    return "".join(rects)


def get_live_summary() -> dict[str, float | int]:
    passed = 0
    for fn in ALL_PHYSICS_TESTS:
        fn()
        passed += 1
    p, t, td = load_sounding_csv(DATA_CSV)
    res_tv = compute_surface_cape_cin(p, t, td, use_virtual_temp=True, multi_layer=True)
    res_dry = compute_surface_cape_cin(p, t, td, use_virtual_temp=False, multi_layer=True)
    return {
        "n_pass": passed,
        "n_total": len(ALL_PHYSICS_TESTS),
        "cape_tv": res_tv.cape,
        "cin_tv": res_tv.cin,
        "boost": res_tv.cape - res_dry.cape,
        "boost_pct": 100.0 * (res_tv.cape - res_dry.cape) / res_dry.cape,
    }


def build_hero_svg(m: dict[str, float | int], lang: str) -> str:
    clawd_svg = render_pixel_sprite(CLAWD_BOT_GRID, PALETTES["clawd"], px=6.2)
    blue_svg = render_pixel_sprite(BLUE_BOT_GRID, PALETTES["blue"], px=6.0)
    white_svg = render_pixel_sprite(WHITE_BOT_GRID, PALETTES["white"], px=6.0)

    if lang == "en":
        pill = "MANUAL-ONLY SKILL  ·  /physgate  |  $physgate"
        subtitle = "Turn AI into a Physicist"
        line1 = "Ask open dual-register questions · Anchor physics in tests"
        line2 = "Slice in Git worktrees · Blind-audit across model families."
        tags = ["Zero Premature Code", "No A/B Guess Menus", "2–4 Git Worktrees", "3-Family Blind Review"]
        b1 = "? Pro + Plain Q&A"
        b2 = "* Read-Only Audit"
        b3 = "[OK] Anti-Watering"
        r1, r2, r3 = "Executor (Clawd)", "Reviewer A", "Reviewer B"
        crystal = f"VERIFIED: CAPE_Tv = {m['cape_tv']:.0f} J/kg (+{m['boost']:.0f} J/kg Tv boost)  ·  {m['n_pass']}/{m['n_total']} PASS"
    else:
        pill = "仅限手动唤醒  ·  /physgate  |  $physgate"
        subtitle = "让 AI 变成一个物理学家"
        line1 = "双版无选项追问对齐 · 底层物理守恒入测试"
        line2 = "Worktree 隔离切片 · 跨家族只读盲审闭环。"
        tags = ["零抢跑写码", "零预设诱导选项", "2–4 独立 Worktree", "三家族只读盲审"]
        b1 = "? 专业+浅显追问"
        b2 = "* 异构只读盲审"
        b3 = "[OK] 严查放水测试"
        r1, r2, r3 = "主执行 AI (Clawd)", "盲审员 A", "盲审员 B"
        crystal = f"实测核验: CAPE_Tv = {m['cape_tv']:.0f} J/kg (虚温增益 +{m['boost']:.0f} J/kg)  ·  {m['n_pass']}/{m['n_total']} PASS"

    tag_pills = []
    for i, tg in enumerate(tags):
        tx = 52 + (i % 2) * 246
        ty = 286 + (i // 2) * 42
        cols = [("#38BDF8", "#0E2238"), ("#F59E0B", "#291D0E"), ("#A78BFA", "#1E1638"), ("#22C55E", "#0D281E")][i]
        tag_pills.append(
            f'<g>'
            f'<rect x="{tx}" y="{ty}" width="234" height="32" rx="10" fill="{cols[1]}" stroke="{cols[0]}" stroke-opacity="0.55" stroke-width="1.2"/>'
            f'<circle cx="{tx + 16}" cy="{ty + 16}" r="4" fill="{cols[0]}"/>'
            f'<text x="{tx + 28}" y="{ty + 20.5}" fill="#F1F5F9" font-family="{FONT_SANS}" font-size="12.5" font-weight="600">{escape(tg)}</text>'
            f'</g>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 410" width="100%" role="img" aria-label="PhysGate — {escape(subtitle)}">
  <defs>
    <linearGradient id="hBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0B1020"/>
      <stop offset="52%" stop-color="#111930"/>
      <stop offset="100%" stop-color="#0E1729"/>
    </linearGradient>
    <radialGradient id="glowCoral" cx="67%" cy="46%" r="28%">
      <stop offset="0%" stop-color="#D97757" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="#0E1729" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="glowBlue" cx="84%" cy="44%" r="28%">
      <stop offset="0%" stop-color="#4C83F6" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="#0E1729" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="titleGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FFFFFF"/>
      <stop offset="60%" stop-color="#E2E8F0"/>
      <stop offset="100%" stop-color="#7DD3FC"/>
    </linearGradient>
    <linearGradient id="subGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FDBA74"/>
      <stop offset="50%" stop-color="#38BDF8"/>
      <stop offset="100%" stop-color="#4ADE80"/>
    </linearGradient>
    <style>
      @media (prefers-reduced-motion: no-preference) {{
        .bob-1 {{ animation: cuteBob 3.2s cubic-bezier(0.45, 0, 0.55, 1) infinite; }}
        .bob-2 {{ animation: cuteBob 3.2s cubic-bezier(0.45, 0, 0.55, 1) -1.05s infinite; }}
        .bob-3 {{ animation: cuteBob 3.2s cubic-bezier(0.45, 0, 0.55, 1) -2.1s infinite; }}
        .bub-1 {{ animation: floatBub 3.2s cubic-bezier(0.45, 0, 0.55, 1) infinite; }}
        .bub-2 {{ animation: floatBub 3.2s cubic-bezier(0.45, 0, 0.55, 1) -1.05s infinite; }}
        .bub-3 {{ animation: floatBub 3.2s cubic-bezier(0.45, 0, 0.55, 1) -2.1s infinite; }}
        .px-eye {{ transform-box: fill-box; transform-origin: center; animation: blinkEye 4.6s infinite; }}
        .twinkle {{ animation: starPulse 2.8s ease-in-out infinite; }}
        .twinkle-2 {{ animation: starPulse 2.8s ease-in-out -1.4s infinite; }}
      }}
      @keyframes cuteBob {{
        0%, 100% {{ transform: translateY(0px); }}
        50% {{ transform: translateY(-7px); }}
      }}
      @keyframes floatBub {{
        0%, 100% {{ transform: translateY(0px); }}
        50% {{ transform: translateY(-4px); }}
      }}
      @keyframes blinkEye {{
        0%, 92%, 100% {{ transform: scaleY(1); }}
        95% {{ transform: scaleY(0.15); }}
      }}
      @keyframes starPulse {{
        0%, 100% {{ opacity: 0.95; }}
        50% {{ opacity: 0.3; }}
      }}
    </style>
  </defs>

  <!-- Premium Rounded Stage -->
  <rect x="2" y="2" width="1196" height="406" rx="24" fill="url(#hBg)" stroke="#24324B" stroke-width="1.5"/>
  <rect x="2" y="2" width="1196" height="406" rx="24" fill="url(#glowCoral)"/>
  <rect x="2" y="2" width="1196" height="406" rx="24" fill="url(#glowBlue)"/>

  <!-- Decorative Pixel Stars -->
  <rect class="twinkle" x="626" y="48" width="5" height="5" fill="#FDE047"/>
  <rect class="twinkle-2" x="1142" y="64" width="5" height="5" fill="#A08FFD"/>
  <rect class="twinkle" x="908" y="34" width="4" height="4" fill="#38BDF8"/>
  <rect class="twinkle-2" x="646" y="310" width="4" height="4" fill="#4ADE80"/>

  <!-- Left Brand Column -->
  <g>
    <rect x="52" y="40" width="388" height="30" rx="15" fill="#16213A" stroke="#31466B" stroke-width="1"/>
    <circle class="twinkle" cx="70" cy="55" r="4.5" fill="#22C55E"/>
    <text x="84" y="59.5" fill="#93C5FD" font-family="{FONT_MONO}" font-size="11.5" font-weight="700">{escape(pill)}</text>

    <text x="52" y="138" fill="url(#titleGrad)" font-family="{FONT_SANS}" font-size="60" font-weight="800" letter-spacing="-1.6">PhysGate</text>
    <text x="52" y="184" fill="url(#subGrad)" font-family="{FONT_SANS}" font-size="28" font-weight="750" letter-spacing="-0.4">{escape(subtitle)}</text>

    <text x="52" y="226" fill="#CBD5E1" font-family="{FONT_SANS}" font-size="14.5" font-weight="500">{escape(line1)}</text>
    <text x="52" y="250" fill="#CBD5E1" font-family="{FONT_SANS}" font-size="14.5" font-weight="500">{escape(line2)}</text>

    {"".join(tag_pills)}
  </g>

  <!-- Right Mascot Lab Stage Card -->
  <g>
    <rect x="588" y="34" width="572" height="342" rx="20" fill="#0D1526" fill-opacity="0.86" stroke="#293B59" stroke-width="1.2"/>

    <!-- Mascot 1: Official Claude Clawd (#D97757) -->
    <g transform="translate(626, 70)">
      <g class="bub-1">
        <rect x="-8" y="0" width="136" height="28" rx="9" fill="#2B1A17" stroke="#D97757" stroke-width="1.3"/>
        <polygon points="54,28 62,36 68,28" fill="#2B1A17" stroke="#D97757" stroke-width="1.3"/>
        <rect x="55" y="26.5" width="12" height="3" fill="#2B1A17"/>
        <text x="60" y="18.5" text-anchor="middle" fill="#FED7AA" font-family="{FONT_MONO}" font-size="10.8" font-weight="700">{escape(b1)}</text>
      </g>
      <ellipse cx="60" cy="148" rx="46" ry="9" fill="#D97757" fill-opacity="0.22"/>
      <g transform="translate(14, 58)"><g class="bob-1">{clawd_svg}</g></g>
      <rect x="-4" y="166" width="128" height="24" rx="7" fill="#172136" stroke="#334155" stroke-width="1"/>
      <text x="60" y="182" text-anchor="middle" fill="#FDBA74" font-family="{FONT_SANS}" font-size="11.2" font-weight="700">{escape(r1)}</text>
    </g>

    <!-- Mascot 2: Gemini Star-Bot (#4C83F6 + #A08FFD) -->
    <g transform="translate(814, 70)">
      <g class="bub-2">
        <rect x="-8" y="0" width="136" height="28" rx="9" fill="#142242" stroke="#4C83F6" stroke-width="1.3"/>
        <polygon points="54,28 62,36 68,28" fill="#142242" stroke="#4C83F6" stroke-width="1.3"/>
        <rect x="55" y="26.5" width="12" height="3" fill="#142242"/>
        <text x="60" y="18.5" text-anchor="middle" fill="#BFDBFE" font-family="{FONT_MONO}" font-size="10.8" font-weight="700">{escape(b2)}</text>
      </g>
      <ellipse cx="60" cy="148" rx="46" ry="9" fill="#4C83F6" fill-opacity="0.22"/>
      <g transform="translate(15, 58)"><g class="bob-2">{blue_svg}</g></g>
      <rect x="-4" y="166" width="128" height="24" rx="7" fill="#172136" stroke="#334155" stroke-width="1"/>
      <text x="60" y="182" text-anchor="middle" fill="#93C5FD" font-family="{FONT_SANS}" font-size="11.2" font-weight="700">{escape(r2)}</text>
    </g>

    <!-- Mascot 3: Codex Bracket-Bot (#E7EAF1 + #0DA37E) -->
    <g transform="translate(1000, 70)">
      <g class="bub-3">
        <rect x="-8" y="0" width="136" height="28" rx="9" fill="#0F2925" stroke="#0DA37E" stroke-width="1.3"/>
        <polygon points="54,28 62,36 68,28" fill="#0F2925" stroke="#0DA37E" stroke-width="1.3"/>
        <rect x="55" y="26.5" width="12" height="3" fill="#0F2925"/>
        <text x="60" y="18.5" text-anchor="middle" fill="#A7F3D0" font-family="{FONT_MONO}" font-size="10.8" font-weight="700">{escape(b3)}</text>
      </g>
      <ellipse cx="60" cy="148" rx="46" ry="9" fill="#0DA37E" fill-opacity="0.22"/>
      <g transform="translate(15, 58)"><g class="bob-3">{white_svg}</g></g>
      <rect x="-4" y="166" width="128" height="24" rx="7" fill="#172136" stroke="#334155" stroke-width="1"/>
      <text x="60" y="182" text-anchor="middle" fill="#6EE7B7" font-family="{FONT_SANS}" font-size="11.2" font-weight="700">{escape(r3)}</text>
    </g>

    <!-- Connector Sparks Between Trio -->
    <line x1="744" y1="196" x2="818" y2="196" stroke="#475569" stroke-width="1.6" stroke-dasharray="4 4"/>
    <line x1="932" y1="196" x2="1006" y2="196" stroke="#475569" stroke-width="1.6" stroke-dasharray="4 4"/>
    <text x="781" y="191" text-anchor="middle" fill="#F59E0B" font-family="{FONT_MONO}" font-size="11" font-weight="700">≠</text>
    <text x="969" y="191" text-anchor="middle" fill="#F59E0B" font-family="{FONT_MONO}" font-size="11" font-weight="700">≠</text>

    <!-- Bottom Verified Physics Crystal Bar -->
    <rect x="614" y="316" width="520" height="38" rx="11" fill="#0B2920" stroke="#22C55E" stroke-width="1.3"/>
    <text x="874" y="339.5" text-anchor="middle" fill="#86EFAC" font-family="{FONT_MONO}" font-size="11.6" font-weight="700">{escape(crystal)}</text>
  </g>
</svg>
'''


def build_mascot_workflow_svg(m: dict[str, float | int], lang: str) -> str:
    human_s = render_pixel_sprite(HUMAN_SCI_GRID, PALETTES["human"], px=4.2)
    clawd_s = render_pixel_sprite(CLAWD_BOT_GRID, PALETTES["clawd"], px=4.2)
    clawd_mini = render_pixel_sprite(CLAWD_BOT_GRID, PALETTES["clawd"], px=2.9)
    blue_s = render_pixel_sprite(BLUE_BOT_GRID, PALETTES["blue"], px=4.1)
    white_s = render_pixel_sprite(WHITE_BOT_GRID, PALETTES["white"], px=4.1)
    clerk_s = render_pixel_sprite(WHITE_BOT_GRID, PALETTES["clerk"], px=3.1)

    if lang == "en":
        top_title = "HOW PHYSGATE WORKS  ·  VISUAL 4-ACT MASCOT PIPELINE"
        s1_tag, s1_t = "ACT 1 · GATES 1–3", "Ask & Anchor"
        s1_b1, s1_b2 = "? Pro + Plain (0 menus)", "[OK] Lock SPEC + PC-01..05"
        s1_foot = "SPEC.md + QA_RAW.md Frozen"

        s2_tag, s2_t = "ACT 2 · STAGE 4", "Worktree Slices"
        s2_b1 = "2–4 Isolated Git Worktrees"
        s2_foot = "Non-Circular Pytest V1 PASS"

        s3_tag, s3_t = "ACT 3 · STAGE 5", "Cross-Family Blind Audit"
        s3_ex = "Clawd Excluded!"
        s3_b1 = "Read-Only Raw Paths Only"
        s3_foot = "Clerk Quotes Verbatim -> REVIEW_BOARD"

        s4_tag, s4_t = "ACT 4 · STAGES 6–7", "Verified Physics!"
        s4_b1 = "Delta Audit + Human Gate 4"
        s4_foot = f"CAPE_Tv = {m['cape_tv']:.0f} J/kg · {m['n_pass']}/{m['n_total']} PASS"

        guard = "FAIL-CLOSED SAFETY RAIL: Reviewer Disconnect, Timeout, or Same/Unknown Model Family  ──▶  ABORT IMMEDIATELY (Zero Roleplay)"
    else:
        top_title = "PHYSGATE 全流程一图看懂  ·  三小只像素机器人物理门控剧场"
        s1_tag, s1_t = "第 1 幕 · GATES 1–3", "双版追问与定契约"
        s1_b1, s1_b2 = "? 专业+浅显（0诱导选项）", "[OK] 拍板 SPEC + PC-01..05"
        s1_foot = "当场冻结 SPEC.md + QA_RAW.md"

        s2_tag, s2_t = "第 2 幕 · STAGE 4", "Worktree 隔离切片"
        s2_b1 = "严格 2–4 个独立 Worktree 并发"
        s2_foot = "非自证物理测试首版 PASS"

        s3_tag, s3_t = "第 3 幕 · STAGE 5", "跨家族只读盲审"
        s3_ex = "主 AI 回避！"
        s3_b1 = "仅喂纯原始路径 · 严查放水"
        s3_foot = "书记员逐字原话汇总 REVIEW_BOARD"

        s4_tag, s4_t = "第 4 幕 · STAGES 6–7", "增量复核与终验交付"
        s4_b1 = "强制增量盲审 + 人类终审重跑"
        s4_foot = f"CAPE_Tv = {m['cape_tv']:.0f} J/kg · {m['n_pass']}/{m['n_total']} PASS"

        guard = "断连熔断红线：任一盲审席位未连接 / 超时 / 同家族或血统不明  ──▶  立即报错停机（绝对禁止主 AI 模拟扮演审稿人）"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 430" width="100%" role="img" aria-label="{escape(top_title)}">
  <defs>
    <linearGradient id="wfBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#090E1B"/>
      <stop offset="100%" stop-color="#0F172A"/>
    </linearGradient>
    <style>
      @media (prefers-reduced-motion: no-preference) {{
        .wbob-1 {{ animation: wBob 2.8s ease-in-out infinite; }}
        .wbob-2 {{ animation: wBob 2.8s ease-in-out -0.7s infinite; }}
        .wbob-3 {{ animation: wBob 2.8s ease-in-out -1.4s infinite; }}
        .wbob-4 {{ animation: wBob 2.2s ease-in-out infinite; }}
        .px-eye {{ transform-box: fill-box; transform-origin: center; animation: wBlink 4.4s infinite; }}
        .orb-1 {{ animation: hopOrb 4.8s cubic-bezier(0.77, 0, 0.175, 1) infinite; }}
        .orb-2 {{ animation: hopOrb 4.8s cubic-bezier(0.77, 0, 0.175, 1) -1.6s infinite; }}
        .orb-3 {{ animation: hopOrb 4.8s cubic-bezier(0.77, 0, 0.175, 1) -3.2s infinite; }}
      }}
      @keyframes wBob {{
        0%, 100% {{ transform: translateY(0px); }}
        50% {{ transform: translateY(-5px); }}
      }}
      @keyframes wBlink {{
        0%, 92%, 100% {{ transform: scaleY(1); }}
        95% {{ transform: scaleY(0.15); }}
      }}
      @keyframes hopOrb {{
        0% {{ transform: translateX(-8px); opacity: 0.25; }}
        50% {{ transform: translateX(8px); opacity: 1; }}
        100% {{ transform: translateX(-8px); opacity: 0.25; }}
      }}
    </style>
  </defs>

  <rect x="2" y="2" width="1196" height="426" rx="22" fill="url(#wfBg)" stroke="#23324C" stroke-width="1.5"/>
  <text x="600" y="34" text-anchor="middle" fill="#93C5FD" font-family="{FONT_MONO}" font-size="12" font-weight="700" letter-spacing="0.5">{escape(top_title)}</text>

  <!-- ================= ACT 1: SOCRATIC ALIGNMENT ================= -->
  <g transform="translate(26, 54)">
    <rect x="0" y="0" width="268" height="304" rx="18" fill="#101A2E" stroke="#38BDF8" stroke-opacity="0.55" stroke-width="1.4"/>
    <text x="18" y="28" fill="#38BDF8" font-family="{FONT_MONO}" font-size="10.8" font-weight="700">{escape(s1_tag)}</text>
    <text x="18" y="52" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="17" font-weight="750">{escape(s1_t)}</text>

    <!-- Speech Bubbles -->
    <rect x="16" y="68" width="236" height="26" rx="8" fill="#2A1916" stroke="#D97757" stroke-width="1.1"/>
    <text x="134" y="85" text-anchor="middle" fill="#FED7AA" font-family="{FONT_MONO}" font-size="10.2" font-weight="600">{escape(s1_b1)}</text>

    <rect x="16" y="102" width="236" height="26" rx="8" fill="#0F293A" stroke="#38BDF8" stroke-width="1.1"/>
    <text x="134" y="119" text-anchor="middle" fill="#BAE6FD" font-family="{FONT_MONO}" font-size="10.2" font-weight="600">{escape(s1_b2)}</text>

    <!-- Human + Clawd Facing Each Other -->
    <g transform="translate(42, 152)"><g class="wbob-1">{human_s}</g></g>
    <text x="134" y="188" text-anchor="middle" fill="#F59E0B" font-family="{FONT_MONO}" font-size="13" font-weight="800">&lt;-&gt;</text>
    <g transform="translate(162, 152)"><g class="wbob-2">{clawd_s}</g></g>
    <text x="73" y="226" text-anchor="middle" fill="#94A3B8" font-family="{FONT_SANS}" font-size="10.5" font-weight="600">Human</text>
    <text x="193" y="226" text-anchor="middle" fill="#FDBA74" font-family="{FONT_SANS}" font-size="10.5" font-weight="600">Clawd</text>

    <rect x="16" y="256" width="236" height="32" rx="9" fill="#0B1322" stroke="#38BDF8" stroke-opacity="0.45" stroke-width="1"/>
    <text x="134" y="276" text-anchor="middle" fill="#7DD3FC" font-family="{FONT_MONO}" font-size="10.5" font-weight="700">{escape(s1_foot)}</text>
  </g>

  <!-- Connector 1 -> 2 -->
  <line x1="296" y1="206" x2="318" y2="206" stroke="#475569" stroke-width="2" stroke-dasharray="3 3"/>
  <circle class="orb-1" cx="307" cy="206" r="5" fill="#38BDF8"/>

  <!-- ================= ACT 2: GIT WORKTREE SLICING ================= -->
  <g transform="translate(320, 54)">
    <rect x="0" y="0" width="268" height="304" rx="18" fill="#101A2E" stroke="#A78BFA" stroke-opacity="0.55" stroke-width="1.4"/>
    <text x="18" y="28" fill="#A78BFA" font-family="{FONT_MONO}" font-size="10.8" font-weight="700">{escape(s2_tag)}</text>
    <text x="18" y="52" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="17" font-weight="750">{escape(s2_t)}</text>

    <rect x="16" y="68" width="236" height="26" rx="8" fill="#1E1638" stroke="#A78BFA" stroke-width="1.1"/>
    <text x="134" y="85" text-anchor="middle" fill="#DDD6FE" font-family="{FONT_MONO}" font-size="10.3" font-weight="600">{escape(s2_b1)}</text>

    <!-- 3 Isolated Worktree Pods with Mini Clawds -->
    <g transform="translate(16, 114)">
      <rect x="0" y="0" width="72" height="106" rx="11" fill="#162238" stroke="#8B5CF6" stroke-width="1.1"/>
      <text x="36" y="18" text-anchor="middle" fill="#C4B5FD" font-family="{FONT_MONO}" font-size="9.5" font-weight="700">wt/t1</text>
      <g transform="translate(14, 30)"><g class="wbob-1">{clawd_mini}</g></g>
      <text x="36" y="92" text-anchor="middle" fill="#4ADE80" font-family="{FONT_MONO}" font-size="9.5" font-weight="700">OK Core</text>
    </g>
    <g transform="translate(98, 114)">
      <rect x="0" y="0" width="72" height="106" rx="11" fill="#162238" stroke="#8B5CF6" stroke-width="1.1"/>
      <text x="36" y="18" text-anchor="middle" fill="#C4B5FD" font-family="{FONT_MONO}" font-size="9.5" font-weight="700">wt/t2</text>
      <g transform="translate(14, 30)"><g class="wbob-2">{clawd_mini}</g></g>
      <text x="36" y="92" text-anchor="middle" fill="#4ADE80" font-family="{FONT_MONO}" font-size="9.5" font-weight="700">OK PC-XX</text>
    </g>
    <g transform="translate(180, 114)">
      <rect x="0" y="0" width="72" height="106" rx="11" fill="#162238" stroke="#8B5CF6" stroke-width="1.1"/>
      <text x="36" y="18" text-anchor="middle" fill="#C4B5FD" font-family="{FONT_MONO}" font-size="9.5" font-weight="700">wt/t3</text>
      <g transform="translate(14, 30)"><g class="wbob-3">{clawd_mini}</g></g>
      <text x="36" y="92" text-anchor="middle" fill="#4ADE80" font-family="{FONT_MONO}" font-size="9.5" font-weight="700">OK Plots</text>
    </g>

    <rect x="16" y="256" width="236" height="32" rx="9" fill="#0B1322" stroke="#A78BFA" stroke-opacity="0.45" stroke-width="1"/>
    <text x="134" y="276" text-anchor="middle" fill="#C4B5FD" font-family="{FONT_MONO}" font-size="10.5" font-weight="700">{escape(s2_foot)}</text>
  </g>

  <!-- Connector 2 -> 3 -->
  <line x1="590" y1="206" x2="612" y2="206" stroke="#475569" stroke-width="2" stroke-dasharray="3 3"/>
  <circle class="orb-2" cx="601" cy="206" r="5" fill="#A78BFA"/>

  <!-- ================= ACT 3: CROSS-FAMILY BLIND AUDIT ================= -->
  <g transform="translate(614, 54)">
    <rect x="0" y="0" width="268" height="304" rx="18" fill="#101A2E" stroke="#F59E0B" stroke-opacity="0.6" stroke-width="1.4"/>
    <text x="18" y="28" fill="#F59E0B" font-family="{FONT_MONO}" font-size="10.8" font-weight="700">{escape(s3_tag)}</text>
    <rect x="156" y="13" width="96" height="20" rx="6" fill="#2A1219" stroke="#EF4444" stroke-width="1"/>
    <text x="204" y="26.5" text-anchor="middle" fill="#FCA5A5" font-family="{FONT_MONO}" font-size="9.2" font-weight="700">{escape(s3_ex)}</text>
    <text x="18" y="52" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="17" font-weight="750">{escape(s3_t)}</text>

    <rect x="16" y="68" width="236" height="26" rx="8" fill="#271C0C" stroke="#F59E0B" stroke-width="1.1"/>
    <text x="134" y="85" text-anchor="middle" fill="#FDE68A" font-family="{FONT_MONO}" font-size="10.2" font-weight="600">{escape(s3_b1)}</text>

    <!-- Gemini Bot + Codex Bot + Mini Clerk -->
    <g transform="translate(18, 134)"><g class="wbob-1">{blue_s}</g></g>
    <g transform="translate(106, 134)"><g class="wbob-2">{white_s}</g></g>
    <g transform="translate(194, 146)"><g class="wbob-3">{clerk_s}</g></g>
    <text x="49" y="206" text-anchor="middle" fill="#93C5FD" font-family="{FONT_MONO}" font-size="9.8" font-weight="700">Gemini *</text>
    <text x="137" y="206" text-anchor="middle" fill="#6EE7B7" font-family="{FONT_MONO}" font-size="9.8" font-weight="700">Codex [ ]</text>
    <text x="216" y="206" text-anchor="middle" fill="#FDE047" font-family="{FONT_MONO}" font-size="9.8" font-weight="700">Clerk</text>
    <text x="92" y="166" text-anchor="middle" fill="#F59E0B" font-family="{FONT_MONO}" font-size="12" font-weight="800">!=</text>

    <rect x="16" y="256" width="236" height="32" rx="9" fill="#0B1322" stroke="#F59E0B" stroke-opacity="0.45" stroke-width="1"/>
    <text x="134" y="276" text-anchor="middle" fill="#FDE68A" font-family="{FONT_MONO}" font-size="10.0" font-weight="700">{escape(s3_foot)}</text>
  </g>

  <!-- Connector 3 -> 4 -->
  <line x1="884" y1="206" x2="906" y2="206" stroke="#475569" stroke-width="2" stroke-dasharray="3 3"/>
  <circle class="orb-3" cx="895" cy="206" r="5" fill="#22C55E"/>

  <!-- ================= ACT 4: VERIFIED FINALE ================= -->
  <g transform="translate(908, 54)">
    <rect x="0" y="0" width="266" height="304" rx="18" fill="#0E2024" stroke="#22C55E" stroke-opacity="0.7" stroke-width="1.5"/>
    <text x="18" y="28" fill="#4ADE80" font-family="{FONT_MONO}" font-size="10.8" font-weight="700">{escape(s4_tag)}</text>
    <text x="18" y="52" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="17" font-weight="750">{escape(s4_t)}</text>

    <rect x="16" y="68" width="234" height="26" rx="8" fill="#0B2D22" stroke="#22C55E" stroke-width="1.1"/>
    <text x="133" y="85" text-anchor="middle" fill="#A7F3D0" font-family="{FONT_MONO}" font-size="10.2" font-weight="600">{escape(s4_b1)}</text>

    <!-- Happy Trio Celebration -->
    <g transform="translate(22, 146)"><g class="wbob-4">{clawd_mini}</g></g>
    <g transform="translate(102, 132)"><g class="wbob-4">{blue_s}</g></g>
    <g transform="translate(194, 146)"><g class="wbob-4">{render_pixel_sprite(WHITE_BOT_GRID, PALETTES["white"], px=3.0)}</g></g>
    <rect x="40" y="124" width="5" height="5" fill="#FDE047"/>
    <rect x="218" y="124" width="5" height="5" fill="#4ADE80"/>
    <text x="133" y="218" text-anchor="middle" fill="#86EFAC" font-family="{FONT_MONO}" font-size="10.8" font-weight="700">PASS: Pytest Re-Run Logged</text>

    <rect x="16" y="256" width="234" height="32" rx="9" fill="#08241B" stroke="#22C55E" stroke-width="1.2"/>
    <text x="133" y="276" text-anchor="middle" fill="#4ADE80" font-family="{FONT_MONO}" font-size="10.3" font-weight="700">{escape(s4_foot)}</text>
  </g>

  <!-- Bottom Fail-Closed Safety Banner -->
  <rect x="26" y="374" width="1148" height="36" rx="11" fill="#231118" stroke="#EF4444" stroke-opacity="0.6" stroke-width="1.1"/>
  <text x="600" y="396.5" text-anchor="middle" fill="#FCA5A5" font-family="{FONT_MONO}" font-size="11.2" font-weight="700">{escape(guard)}</text>
</svg>
'''


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate cute-premium Pixel-Mascot animated SVGs for PhysGate.")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_ASSETS, help="Output directory for SVG files.")
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    m = get_live_summary()

    outputs = {
        "hero_banner.svg": build_hero_svg(m, "en"),
        "hero_banner_cn.svg": build_hero_svg(m, "zh"),
        "mascot_workflow.svg": build_mascot_workflow_svg(m, "en"),
        "mascot_workflow_cn.svg": build_mascot_workflow_svg(m, "zh"),
    }
    for name, svg_text in outputs.items():
        ET.fromstring(svg_text)
        (args.out_dir / name).write_text(svg_text, encoding="utf-8")

    print(f"Generated and XML-validated {len(outputs)} cute-premium mascot SVGs in {args.out_dir}")


if __name__ == "__main__":
    main()
