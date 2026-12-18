"""Generate 4 distinct, zero-repetition SVG visuals: Hero Hook, 5-Command Cheat Sheet, Live-Solver Examples Showcase, and Unified physics.yaml + --strict Blueprint."""

from __future__ import annotations

import importlib.util
import math
import pathlib
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

import numpy as np

FONT_SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', sans-serif"
FONT_MONO = "'JetBrains Mono', 'SFMono-Regular', Consolas, 'Liberation Mono', monospace"

CLAUDE_LOGO_PATH = (
    "M30.4,6.7L34.2,7.0L36.2,9.0L42.1,22.2L48.8,35.0L50.0,39.2L51.0,38.8L53.3,13.3L54.7,9.6L57.5,7.9"
    "L59.6,8.9L61.3,11.7L56.9,37.1L58.0,36.7L67.1,25.0L73.5,17.9L75.8,16.3L78.8,16.2L81.9,20.4L81.0,24.2"
    "L69.6,39.2L66.7,45.0L89.6,40.7L92.5,42.0L93.2,43.3L91.7,46.6L64.9,52.9L65.8,53.4L88.8,54.6L91.7,56.4"
    "L93.3,58.6L93.2,60.4L88.8,62.8L63.9,57.1L67.5,61.2L83.5,75.8L84.3,77.9L83.8,79.2L82.9,79.9L81.2,79.4"
    "L63.7,65.4L63.7,66.2L73.6,81.2L74.0,84.6L73.1,86.2L71.2,86.9L68.8,86.4L62.4,77.5L55.0,65.3L54.2,64.9"
    "L51.6,90.4L50.3,92.5L48.3,93.4L47.5,93.3L45.5,91.7L44.4,89.2L49.6,62.2L48.3,63.2L36.7,79.2L30.8,85.5"
    "L28.3,87.1L25.8,85.4L26.3,82.9L44.5,59.6L43.8,59.3L21.5,73.8L17.5,74.2L15.7,72.5L16.2,69.4L24.2,64.0"
    "L40.0,55.2L40.8,53.8L10.4,52.2L8.8,51.9L6.6,49.2L7.1,47.7L8.8,46.8L37.5,49.0L41.0,48.8L15.2,30.8"
    "L13.6,28.3L13.2,25.4L15.0,23.3L16.2,22.8L19.2,23.2L39.6,38.5L40.4,38.4L27.3,14.6L26.7,10.8L28.8,7.7L30.4,6.7Z"
)

GEMINI_LOGO_PATH = (
    "M49.2,7.1L51.2,7.7L54.6,16.6L57.9,22.9L61.7,28.4L66.5,33.8L76.7,41.7L82.9,45.0L91.5,48.3L92.4,49.6"
    "L91.5,51.2L83.0,54.6L75.8,58.5L65.8,66.5L61.7,71.2L57.9,76.7L50.5,92.5L49.2,92.6L48.3,91.8L45.0,83.0"
    "L41.7,76.7L37.9,71.2L32.9,65.7L22.9,57.9L16.5,54.6L7.9,51.5L6.8,50.0L7.9,48.1L16.7,45.0L24.2,40.9"
    "L33.8,33.2L41.7,22.9L45.0,16.7L48.3,7.9L49.1,7.1Z"
)

CODEX_LOGO_PATH = (
    "M41.7,7.0L46.7,6.8L52.1,7.8L58.1,10.8L61.7,13.9L65.0,13.5L68.8,13.7L75.4,15.5L78.3,17.3L81.9,20.4"
    "L84.7,24.2L87.3,30.4L87.7,35.8L86.8,42.1L89.3,45.8L90.8,48.9L91.8,52.1L92.3,55.4L91.7,61.7L90.3,65.8"
    "L86.2,71.8L83.1,74.6L75.0,78.3L72.2,83.8L68.3,87.9L65.4,90.1L60.4,92.3L54.6,93.2L49.2,92.5L43.8,90.4"
    "L37.9,85.9L34.6,86.4L31.2,86.3L27.5,85.5L23.8,84.1L20.1,81.7L16.2,77.8L14.0,74.2L12.4,70.0L11.7,64.6"
    "L12.8,57.9L10.2,54.2L8.6,50.8L7.3,45.0L7.7,38.8L8.7,35.4L10.8,31.2L15.0,26.5L19.6,23.5L24.6,21.5"
    "L27.2,16.2L30.4,12.5L36.2,8.6L41.3,7.1Z "
    "M43.3,12.5L39.7,13.3L34.6,16.4L31.2,20.5L29.5,24.6L29.1,28.3L29.1,48.3L31.8,50.4L36.2,52.7L36.7,27.5"
    "L37.5,26.6L55.1,16.2L55.0,15.6L50.4,13.2L46.2,12.3L43.8,12.4Z "
    "M62.5,19.5L57.9,21.2L40.7,31.2L40.4,39.2L41.2,39.5L62.5,27.4L64.6,28.0L81.7,37.7L82.0,34.6L81.6,30.8"
    "L80.1,27.5L76.9,23.3L73.8,21.1L70.4,19.8L67.9,19.3L62.9,19.5Z "
    "M22.5,28.2L17.2,32.1L14.0,37.1L13.0,42.5L13.2,45.8L13.9,48.8L16.5,53.3L19.0,55.8L37.5,66.8L38.8,67.1"
    "L45.0,63.5L45.4,62.9L24.0,50.0L23.4,47.9L23.4,28.8L22.9,28.1Z "
    "M60.8,32.8L55.4,35.8L54.2,36.7L54.3,37.1L72.5,47.7L75.6,50.0L76.1,51.2L76.0,70.8L76.7,71.7L81.7,68.3"
    "L84.0,65.4L85.6,62.5L86.6,57.1L86.4,53.8L85.4,50.4L83.3,46.9L80.0,43.5L61.2,32.7Z "
    "M49.2,39.4L40.6,44.6L40.4,54.6L41.2,55.8L50.0,60.6L59.1,55.0L59.2,45.4L59.0,44.6L57.9,43.7L49.6,39.2Z "
    "M63.3,47.1L62.8,72.1L61.2,73.8L44.2,83.8L48.3,86.3L53.3,87.4L58.3,87.0L64.2,84.1L68.3,79.3L69.9,75.4"
    "L70.3,72.5L70.2,51.2L63.8,47.2Z "
    "M58.3,60.4L37.1,72.4L35.8,72.2L32.9,70.7L17.9,62.1L17.4,64.6L18.0,69.2L20.3,73.8L23.4,77.1L27.1,79.4"
    "L29.6,80.2L33.3,80.7L38.3,80.0L44.6,76.9L58.8,68.5L59.1,60.8L58.8,60.2Z"
)

SPRITES: dict[str, tuple[list[str], dict[str, str]]] = {
    "claude": (
        [
            "...............",
            "....BBBBBBB....",
            "...BBBBBBBBB...",
            "...BBEBBBBEB...",
            "..BBBBBBBBBBB..",
            ".BBBBBBBBBBBBB.",
            ".BBBBBBBBBBBBB.",
            "..BBBBBBBBBBB..",
            "...BBBBBBBBBB..",
            "...BB.BB.BB.BB.",
            "...BB.BB.BB.BB.",
            "...............",
        ],
        {"B": "#D97757", "E": "#111827"},
    ),
    "codex": (
        [
            "....BBBBBBB....",
            "...BBBBBBBBB...",
            "...BBBBBBBBB...",
            "...BBEBBBBEB...",
            ".AA.BBBBBBB.AA.",
            ".A..BBBBBBB..A.",
            ".A..BBBCBBB..A.",
            ".A..BBBBBBB..A.",
            ".AA.BBBBBBB.AA.",
            "...BBBBBBBBB...",
            "....BB...BB....",
            "...BBB...BBB...",
        ],
        {"B": "#E7EAF1", "A": "#DCE1EC", "E": "#0B0F19", "C": "#0DA37E"},
    ),
    "gemini": (
        [
            ".......P.......",
            "......BBB......",
            ".....BBBBB.....",
            "....BBBBBBB....",
            "...BBBBBBBBB...",
            "..BBBEBBBBEBB..",
            "BBBBBBBBBBBBBBB",
            ".BBBBBBBBBBBBB.",
            "...BBBBBBBBB...",
            "...BBBBBBBBB...",
            "...B.B...B.B...",
            "...B.B...B.B...",
        ],
        {"B": "#4C83F6", "P": "#A08FFD", "E": "#0B0F19"},
    ),
    "human": (
        [
            "....HHHHHHH....",
            "...HHHHHHHHH...",
            "...HHSSSSSHH...",
            "...SSEESSEES...",
            "....SSSSSSS....",
            "....GGGGGGG....",
            "...GGGGGGGGG...",
            "..GGGCCCCGGGG..",
            "...GGGGGGGGG...",
            "....DDDDDDD....",
            "....DD...DD....",
            "....DD...DD....",
        ],
        {"H": "#38BDF8", "S": "#FDE68A", "E": "#0F172A", "G": "#F8FAFC", "C": "#38BDF8", "D": "#64748B"},
    ),
    "clerk": (
        [
            "....HHHHHHH....",
            "...BBBBBBBBB...",
            "...SSVVVVVSS...",
            "...BBEBBBBEB...",
            "..BBBBBBBBBBB..",
            ".BBBBPPPPPPBBB.",
            ".BBBBPPPPPPBBB.",
            "..BBBBBBBBBBB..",
            "...BBBBBBBBBB..",
            "...BB.BB.BB.BB.",
            "...BB.BB.BB.BB.",
            "...............",
        ],
        {"H": "#38BDF8", "B": "#8B5CF6", "S": "#C4B5FD", "V": "#38BDF8", "E": "#0F172A", "P": "#FDE68A"},
    ),
    "physicist": (
        [
            "..HH.HHHHH.HH..",
            ".HHHHHHHHHHHHH.",
            "..HHSSSSSSSHH..",
            "..SSGGGGGGGSS..",
            "..SSGEESGEESS..",
            "...SSSSSSSSS...",
            "....WWTTTWW....",
            "..WWWWTTTWWWW..",
            ".WWWWWRWWWWWWW.",
            ".WWWWWWWWWWWWW.",
            "..WWWWWWWWWWW..",
            "...DDDD.DDDD...",
            "...DDDD.DDDD...",
            "..KKKK...KKKK..",
        ],
        {"H": "#E2E8F0", "S": "#FDE68A", "G": "#0EA5E9", "E": "#0F172A", "W": "#F8FAFC", "T": "#22C55E", "R": "#F97316", "D": "#475569", "K": "#1E293B"},
    ),
}


def render_sprite(name: str, x: float, y: float, scale: float = 5.0, anim_cls: str = "") -> str:
    grid, palette = SPRITES[name]
    rects: list[str] = []
    for r, row in enumerate(grid):
        c = 0
        while c < len(row):
            ch = row[c]
            if ch == ".":
                c += 1
                continue
            run = 1
            while c + run < len(row) and row[c + run] == ch and ch != "E":
                run += 1
            cls_attr = ' class="px-eye"' if ch == "E" else ""
            rects.append(
                f'<rect x="{c * scale:.1f}" y="{r * scale:.1f}" width="{run * scale + 0.35:.2f}" height="{scale + 0.35:.2f}" fill="{palette[ch]}"{cls_attr}/>'
            )
            c += run
    inner = "".join(rects)
    return f'<g transform="translate({x:.1f},{y:.1f})"><g class="{anim_cls}">{inner}</g></g>' if anim_cls else f'<g transform="translate({x:.1f},{y:.1f})">{inner}</g>'


def brand_logo_defs(prefix: str) -> str:
    return (
        f'<linearGradient id="{prefix}GemGrad" x1="12%" y1="15%" x2="86%" y2="88%">'
        '<stop offset="0%" stop-color="#E65C65"/><stop offset="32%" stop-color="#D7BE38"/>'
        '<stop offset="65%" stop-color="#29B973"/><stop offset="100%" stop-color="#3B82F6"/></linearGradient>'
    )


def render_brand_icon(brand: str, x: float, y: float, size: float = 22.0, grad_prefix: str = "h") -> str:
    pad = size * 0.14
    s = (size - 2 * pad) / 100.0
    if brand == "claude":
        bg, stroke, path, fill, rule = "#271713", 'stroke="#D97757" stroke-opacity="0.65" stroke-width="1.1"', CLAUDE_LOGO_PATH, "#D97757", ""
    elif brand == "gemini":
        bg, stroke, path, fill, rule = "#111C35", 'stroke="#60A5FA" stroke-opacity="0.65" stroke-width="1.1"', GEMINI_LOGO_PATH, f"url(#{grad_prefix}GemGrad)", ""
    else:
        bg, stroke, path, fill, rule = "#F8FAFC", 'stroke="#94A3B8" stroke-width="1.0"', CODEX_LOGO_PATH, "#0F172A", ' fill-rule="evenodd"'
    return (
        f'<g transform="translate({x:.1f},{y:.1f})">'
        f'<rect width="{size:.1f}" height="{size:.1f}" rx="{size*0.26:.1f}" fill="{bg}" {stroke}/>'
        f'<g transform="translate({pad:.2f},{pad:.2f}) scale({s:.4f})"><path d="{path}" fill="{fill}"{rule}/></g></g>'
    )


def render_status_badge(ok: bool, x: float, y: float, size: float = 18.0) -> str:
    r = size * 0.28
    if ok:
        d = f"M{size*0.24:.1f},{size*0.53:.1f} L{size*0.43:.1f},{size*0.72:.1f} L{size*0.77:.1f},{size*0.30:.1f}"
        return (
            f'<g transform="translate({x:.1f},{y:.1f})"><rect width="{size:.1f}" height="{size:.1f}" rx="{r:.1f}" fill="#16A34A" stroke="#86EFAC" stroke-width="1.0"/>'
            f'<path d="{d}" fill="none" stroke="#FFFFFF" stroke-width="{size*0.13:.2f}" stroke-linecap="round" stroke-linejoin="round"/></g>'
        )
    q1, q2 = size * 0.28, size * 0.72
    return (
        f'<g transform="translate({x:.1f},{y:.1f})"><rect width="{size:.1f}" height="{size:.1f}" rx="{r:.1f}" fill="#DC2626" stroke="#FCA5A5" stroke-width="1.0"/>'
        f'<path d="M{q1:.1f},{q1:.1f} L{q2:.1f},{q2:.1f} M{q2:.1f},{q1:.1f} L{q1:.1f},{q2:.1f}" fill="none" stroke="#FFFFFF" stroke-width="{size*0.13:.2f}" stroke-linecap="round"/></g>'
    )


def render_icon(kind: str, x: float, y: float, color: str, size: float = 16.0) -> str:
    s = size / 16.0
    paths = {
        "lock": '<rect x="3" y="7.5" width="10" height="7" rx="1.8" fill="none" stroke="{c}" stroke-width="1.6"/><path d="M5.2 7.5V5.2a2.8 2.8 0 0 1 5.6 0v2.3" fill="none" stroke="{c}" stroke-width="1.6" stroke-linecap="round"/>',
        "shield": '<path d="M8 1.6L13.5 3.8v4.1c0 3.3-2.3 5.5-5.5 6.6C4.8 13.4 2.5 11.2 2.5 7.9V3.8L8 1.6z" fill="none" stroke="{c}" stroke-width="1.6" stroke-linejoin="round"/><path d="M5.7 8.1l1.6 1.6 3.1-3.3" fill="none" stroke="{c}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>',
        "eye": '<path d="M1.6 8s2.4-4.2 6.4-4.2S14.4 8 14.4 8s-2.4 4.2-6.4 4.2S1.6 8 1.6 8z" fill="none" stroke="{c}" stroke-width="1.5"/><circle cx="8" cy="8" r="2.1" fill="{c}"/>',
        "bolt": '<path d="M9.1 1.5L3.3 9h4.3l-.7 5.5L12.7 7H8.4l.7-5.5z" fill="none" stroke="{c}" stroke-width="1.5" stroke-linejoin="round"/>',
        "user": '<circle cx="8" cy="5.2" r="2.6" fill="none" stroke="{c}" stroke-width="1.5"/><path d="M3 13.8c.7-2.6 2.6-3.9 5-3.9s4.3 1.3 5 3.9" fill="none" stroke="{c}" stroke-width="1.5" stroke-linecap="round"/>',
        "cube": '<path d="M8 1.8L13.6 5v6L8 14.2 2.4 11V5L8 1.8z" fill="none" stroke="{c}" stroke-width="1.5" stroke-linejoin="round"/><path d="M8 8.1V14.2M8 8.1L13.6 5M8 8.1L2.4 5" fill="none" stroke="{c}" stroke-width="1.3"/>',
    }
    return f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})">{paths[kind].format(c=color)}</g>'


def build_hero_svg() -> str:
    """Visual 1 (Identity & Hook): Zero command clutter — just the 3 core promises + AI Physicist transformation."""
    pillars = [
        (0, 212, "lock", "#38BDF8", "#0C223A", "physics.yaml Spec", "Compile & SHA-256 lock first"),
        (224, 218, "shield", "#A78BFA", "#1F1638", "Canary & Cross-Audit", "Catch stale caches & silent bugs"),
        (454, 218, "eye", "#22C55E", "#0B261A", "Human Sign-Off", "Scale up to --strict audits"),
    ]
    pillar_svg = "".join(
        f'<g transform="translate({px}, 0)">'
        f'<rect x="0" y="0" width="{pw}" height="64" rx="13" fill="{bg}" stroke="{col}" stroke-opacity="0.65" stroke-width="1.3"/>'
        f'{render_icon(ic, 14, 14, col, 18)}'
        f'<text x="40" y="27" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="13.4" font-weight="800">{escape(t)}</text>'
        f'<text x="40" y="48" fill="#CBD5E1" font-family="{FONT_SANS}" font-size="11.4" font-weight="500">{escape(sub)}</text></g>'
        for px, pw, ic, col, bg, t, sub in pillars
    )
    agents = [
        ("claude", "Claude", 16, "#171E31", "#D97757", "#FDBA74", "bob-1", "Main AI"),
        ("gemini", "Gemini", 148, "#141F38", "#60A5FA", "#93C5FD", "bob-2", "Blind Solver"),
        ("codex", "Codex", 280, "#14222E", "#34D399", "#6EE7B7", "bob-3", "Neutral Examiner"),
    ]
    cards_svg = "".join(
        f'<g transform="translate({cx}, 38)"><rect x="0" y="0" width="118" height="132" rx="13" fill="{bg}" stroke="{st}" stroke-opacity="0.68"/>'
        f'{render_brand_icon(b, 12, 8, 20, "h")}<text x="38" y="23" fill="{tc}" font-family="{FONT_SANS}" font-size="12.8" font-weight="800">{nm}</text>'
        f'{render_sprite(b, 26, 40, scale=4.4, anim_cls=cls)}<text x="59" y="118" text-anchor="middle" fill="#CBD5E1" font-family="{FONT_SANS}" font-size="11.0" font-weight="600">{escape(role)}</text></g>'
        for b, nm, cx, bg, st, tc, cls, role in agents
    )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 396" width="100%" role="img" aria-label="PhysGate — Turn AI into a Physicist">
  <defs>
    <linearGradient id="bgGrad" x1="0%" y1="0%" x2="100%" y2="100%"><stop offset="0%" stop-color="#080E1C"/><stop offset="55%" stop-color="#101B32"/><stop offset="100%" stop-color="#0B1324"/></linearGradient>
    <radialGradient id="heroGlow" cx="78%" cy="50%" r="44%"><stop offset="0%" stop-color="#38BDF8" stop-opacity="0.16"/><stop offset="100%" stop-color="#080E1C" stop-opacity="0"/></radialGradient>
    <linearGradient id="titleGrad" x1="0%" y1="0%" x2="100%" y2="0%"><stop offset="0%" stop-color="#FFFFFF"/><stop offset="55%" stop-color="#BAE6FD"/><stop offset="100%" stop-color="#FDBA74"/></linearGradient>
    <pattern id="hDots" width="26" height="26" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1.0" fill="#64748B" opacity="0.15"/></pattern>
    {brand_logo_defs("h")}
    <style>
      @media (prefers-reduced-motion: no-preference) {{
        .bob-1 {{ animation: floatY 3.0s ease-in-out infinite; }}
        .bob-2 {{ animation: floatY 3.0s ease-in-out -1.0s infinite; }}
        .bob-3 {{ animation: floatY 3.0s ease-in-out -2.0s infinite; }}
        .bob-p {{ animation: floatY 2.6s ease-in-out -0.5s infinite; }}
        .beam-pulse {{ animation: pulseOp 2.4s ease-in-out infinite; }}
        .px-eye {{ transform-box: fill-box; transform-origin: center; animation: blink 4.6s infinite; }}
      }}
      @keyframes floatY {{ 0%, 100% {{ transform: translateY(0px); }} 50% {{ transform: translateY(-5px); }} }}
      @keyframes pulseOp {{ 0%, 100% {{ opacity: 0.45; }} 50% {{ opacity: 1.0; }} }}
      @keyframes blink {{ 0%, 93%, 100% {{ transform: scaleY(1); }} 96% {{ transform: scaleY(0.12); }} }}
    </style>
  </defs>
  <rect x="2" y="2" width="1196" height="392" rx="22" fill="url(#bgGrad)" stroke="#243452" stroke-width="1.5"/>
  <rect x="4" y="4" width="1192" height="388" rx="20" fill="url(#hDots)"/>
  <rect x="4" y="4" width="1192" height="388" rx="20" fill="url(#heroGlow)"/>

  <g transform="translate(48, 52)">
    <rect x="0" y="0" width="382" height="28" rx="14" fill="#0F2038" stroke="#38BDF8" stroke-opacity="0.5"/>
    {render_icon("bolt", 10, 6, "#38BDF8", 16)}
    <text x="32" y="18.5" fill="#BAE6FD" font-family="{FONT_MONO}" font-size="11.4" font-weight="700">CLI &amp; DESKTOP SKILL  ·  /physgate  |  $physgate</text>

    <text x="0" y="96" fill="url(#titleGrad)" font-family="{FONT_SANS}" font-size="56" font-weight="800" letter-spacing="-1">PhysGate</text>
    <text x="264" y="94" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="27" font-weight="700">— Turn AI into a Physicist</text>

    <text x="2" y="144" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="16.5" font-weight="700">AI writes fast. Physics demands proof.</text>
    <text x="2" y="172" fill="#94A3B8" font-family="{FONT_SANS}" font-size="14.0" font-weight="500">Stop "runs fine, physics is wrong" bugs — you rule the physics before AI codes.</text>

    <g transform="translate(0, 206)">{pillar_svg}</g>
  </g>

  <g transform="translate(756, 18)">
    <rect x="0" y="0" width="414" height="360" rx="20" fill="#0E172A" stroke="#2C4064" stroke-width="1.5"/>
    <text x="207" y="25" text-anchor="middle" fill="#93C5FD" font-family="{FONT_MONO}" font-size="11.2" font-weight="700" letter-spacing="0.6">PHYSICS-GATED AI COLLABORATION</text>
    {cards_svg}
    <g class="beam-pulse">
      <path d="M 75 172 L 170 202" stroke="#FDBA74" stroke-width="2.0" stroke-dasharray="4 3" fill="none"/>
      <path d="M 207 172 L 207 194" stroke="#60A5FA" stroke-width="2.2" stroke-dasharray="4 3" fill="none"/>
      <path d="M 339 172 L 244 202" stroke="#34D399" stroke-width="2.0" stroke-dasharray="4 3" fill="none"/>
      <path d="M 207 218 L 207 232" stroke="#22C55E" stroke-width="2.6" fill="none"/>
    </g>
    <rect x="116" y="191" width="182" height="24" rx="12" fill="#0A281A" stroke="#22C55E" stroke-width="1.3"/>
    <text x="207" y="207" text-anchor="middle" fill="#86EFAC" font-family="{FONT_MONO}" font-size="10.5" font-weight="800">▼  PHYSGATE  ▼</text>
    <g transform="translate(16, 232)">
      <rect x="0" y="0" width="382" height="114" rx="15" fill="#0D231E" stroke="#22C55E" stroke-opacity="0.82" stroke-width="1.5"/>
      <rect x="16" y="16" width="76" height="58" rx="4" fill="#14332B" stroke="#92400E" stroke-width="3"/>
      <text x="24" y="36" fill="#FDE68A" font-family="{FONT_MONO}" font-size="10.5" font-weight="700">∇·F = 0</text>
      <text x="24" y="53" fill="#7DD3FC" font-family="{FONT_MONO}" font-size="10.0" font-weight="700">δE  = 0</text>
      <line x1="24" y1="63" x2="78" y2="63" stroke="#86EFAC" stroke-width="2"/>
      <ellipse cx="132" cy="99" rx="28" ry="5" fill="#06120F" opacity="0.7"/>
      {render_sprite("physicist", 98, 18, scale=5.4, anim_cls="bob-p")}
      {render_status_badge(True, 182, 24, 20)}
      <text x="209" y="39" fill="#86EFAC" font-family="{FONT_SANS}" font-size="15.0" font-weight="800">AI Physicist</text>
      <text x="184" y="66" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="11.8" font-weight="600">• Verified against locked laws</text>
      <text x="184" y="88" fill="#BAE6FD" font-family="{FONT_SANS}" font-size="11.6" font-weight="600">• Human-audited equations</text>
    </g>
  </g>
</svg>'''


def build_workflow_svg() -> str:
    """Visual 3 (How to Use Cheat Sheet): Top paper-init bar + 4 core task cards — clean 5-command hierarchy."""
    connectors = "".join(
        f'<g transform="translate({cx}, 250)"><line x1="-6" y1="0" x2="10" y2="0" stroke="{col}" stroke-width="2.2"/><circle cx="2" cy="0" r="4.5" fill="{col}" class="{cls}"/></g>'
        for cx, col, cls in [(314, "#38BDF8", "orb-1"), (620, "#A78BFA", "orb-2"), (926, "#22C55E", "orb-3")]
    )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1240 446" width="100%" role="img" aria-label="PhysGate 5 Instant Commands Cheat Sheet">
  <defs>
    <linearGradient id="wfBg" x1="0%" y1="0%" x2="100%" y2="100%"><stop offset="0%" stop-color="#080D1A"/><stop offset="100%" stop-color="#0F172A"/></linearGradient>
    {brand_logo_defs("w")}
    <style>
      @media (prefers-reduced-motion: no-preference) {{
        .wbob-1 {{ animation: wBob 2.8s ease-in-out infinite; }}
        .wbob-2 {{ animation: wBob 2.8s ease-in-out -0.8s infinite; }}
        .wbob-3 {{ animation: wBob 2.8s ease-in-out -1.6s infinite; }}
        .wbob-4 {{ animation: wBob 2.3s ease-in-out infinite; }}
        .px-eye {{ transform-box: fill-box; transform-origin: center; animation: wBlink 4.4s infinite; }}
        .orb-1 {{ animation: hopOrb 4.5s ease-in-out infinite; }}
        .orb-2 {{ animation: hopOrb 4.5s ease-in-out -1.5s infinite; }}
        .orb-3 {{ animation: hopOrb 4.5s ease-in-out -3.0s infinite; }}
      }}
      @keyframes wBob {{ 0%, 100% {{ transform: translateY(0px); }} 50% {{ transform: translateY(-4px); }} }}
      @keyframes wBlink {{ 0%, 92%, 100% {{ transform: scaleY(1); }} 95% {{ transform: scaleY(0.15); }} }}
      @keyframes hopOrb {{ 0%, 100% {{ transform: translateX(-6px); opacity: 0.35; }} 50% {{ transform: translateX(6px); opacity: 1; }} }}
    </style>
  </defs>
  <rect x="2" y="2" width="1236" height="442" rx="22" fill="url(#wfBg)" stroke="#23324C" stroke-width="1.5"/>

  <!-- Top Bar: /physgate-init (Paper Workspace Setup) -->
  <g transform="translate(22, 20)">
    <rect x="0" y="0" width="1196" height="56" rx="14" fill="#0E1B30" stroke="#14B8A6" stroke-opacity="0.72" stroke-width="1.5"/>
    <rect x="14" y="16" width="126" height="24" rx="12" fill="#0B2E2B" stroke="#14B8A6" stroke-opacity="0.8"/>
    <text x="77" y="32" text-anchor="middle" fill="#5EEAD4" font-family="{FONT_MONO}" font-size="10.8" font-weight="800">/physgate-init</text>
    <text x="156" y="33" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="15.0" font-weight="800">Workspace Init</text>
    <text x="292" y="33" fill="#CBD5E1" font-family="{FONT_SANS}" font-size="12.4" font-weight="500">default physics.yaml vs --strict · opt-in quiet-focus · Isolated physgate/&lt;task&gt;/</text>
    <rect x="974" y="13" width="208" height="30" rx="9" fill="#0A2619" stroke="#14B8A6" stroke-opacity="0.55"/>
    {render_status_badge(True, 984, 19, 18)}
    <text x="1008" y="32" fill="#5EEAD4" font-family="{FONT_MONO}" font-size="10.8" font-weight="700">1 Paper -&gt; N Tasks</text>
  </g>

  <!-- Card 1: /physgate-design -->
  <g transform="translate(22, 92)">
    <rect x="0" y="0" width="282" height="282" rx="18" fill="#101A2E" stroke="#38BDF8" stroke-opacity="0.62" stroke-width="1.5"/>
    <rect x="16" y="16" width="144" height="24" rx="12" fill="#0C2D48" stroke="#38BDF8" stroke-opacity="0.72"/>
    <text x="88" y="32" text-anchor="middle" fill="#7DD3FC" font-family="{FONT_MONO}" font-size="10.8" font-weight="800">/physgate-design</text>
    <text x="16" y="68" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="18.0" font-weight="800">Spec Interview</text>
    <text x="16" y="90" fill="#94A3B8" font-family="{FONT_SANS}" font-size="12.4" font-weight="500">1-2 turn AI interview (+ Packs).</text>

    <rect x="14" y="108" width="254" height="108" rx="12" fill="#132038" stroke="#38BDF8" stroke-opacity="0.35"/>
    {render_sprite("human", 28, 128, scale=4.4, anim_cls="wbob-1")}
    <text x="61" y="196" text-anchor="middle" fill="#93C5FD" font-family="{FONT_SANS}" font-size="11.2" font-weight="700">You</text>
    <path d="M 108 156 L 164 156" stroke="#38BDF8" stroke-width="2" stroke-dasharray="4 3"/>
    <text x="136" y="148" text-anchor="middle" fill="#7DD3FC" font-family="{FONT_MONO}" font-size="10.5" font-weight="700">1-2x</text>
    {render_sprite("claude", 178, 132, scale=4.3, anim_cls="wbob-2")}
    <text x="210" y="196" text-anchor="middle" fill="#FDBA74" font-family="{FONT_SANS}" font-size="11.2" font-weight="700">Main AI</text>

    <rect x="14" y="232" width="254" height="34" rx="10" fill="#0A2619" stroke="#22C55E" stroke-opacity="0.55"/>
    {render_status_badge(True, 24, 240, 18)}
    <text x="50" y="253.5" fill="#86EFAC" font-family="{FONT_MONO}" font-size="11.2" font-weight="700">-&gt; physics.yaml (+ DESIGN)</text>
  </g>

  {connectors}

  <!-- Card 2: /physgate-build -->
  <g transform="translate(328, 92)">
    <rect x="0" y="0" width="282" height="282" rx="18" fill="#101A2E" stroke="#F97316" stroke-opacity="0.62" stroke-width="1.5"/>
    <rect x="16" y="16" width="136" height="24" rx="12" fill="#331A0C" stroke="#F97316" stroke-opacity="0.72"/>
    <text x="84" y="32" text-anchor="middle" fill="#FDBA74" font-family="{FONT_MONO}" font-size="10.8" font-weight="800">/physgate-build</text>
    <text x="16" y="68" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="18.0" font-weight="800">Lock &amp; Canary</text>
    <text x="16" y="90" fill="#94A3B8" font-family="{FONT_SANS}" font-size="12.4" font-weight="500">Atomic lock BEFORE coding (--baseline).</text>

    <rect x="14" y="108" width="254" height="50" rx="10" fill="#152238" stroke="#818CF8" stroke-opacity="0.55"/>
    {render_sprite("human", 24, 117, scale=2.7, anim_cls="wbob-1")}
    <text x="74" y="130" fill="#E0E7FF" font-family="{FONT_SANS}" font-size="12.2" font-weight="700">1. lock physics.yaml</text>
    <text x="74" y="147" fill="#94A3B8" font-family="{FONT_MONO}" font-size="10.2">Compile + SHA-256 frozen</text>

    <rect x="14" y="166" width="254" height="50" rx="10" fill="#1D192B" stroke="#F97316" stroke-opacity="0.55"/>
    {render_sprite("claude", 24, 176, scale=2.7, anim_cls="wbob-2")}
    <text x="74" y="188" fill="#FDBA74" font-family="{FONT_SANS}" font-size="12.2" font-weight="700">2. Build &amp; test --canary</text>
    <text x="74" y="205" fill="#94A3B8" font-family="{FONT_MONO}" font-size="10.2">Live solver + AST audit</text>

    <rect x="14" y="232" width="254" height="34" rx="10" fill="#0A2619" stroke="#22C55E" stroke-opacity="0.55"/>
    {render_status_badge(True, 24, 240, 18)}
    <text x="50" y="253.5" fill="#86EFAC" font-family="{FONT_MONO}" font-size="11.2" font-weight="700">-&gt; Locked Tests + Solver</text>
  </g>

  <!-- Card 3: /physgate-audit -->
  <g transform="translate(634, 92)">
    <rect x="0" y="0" width="282" height="282" rx="18" fill="#101A2E" stroke="#A78BFA" stroke-opacity="0.65" stroke-width="1.5"/>
    <rect x="16" y="16" width="136" height="24" rx="12" fill="#231642" stroke="#A78BFA" stroke-opacity="0.72"/>
    <text x="84" y="32" text-anchor="middle" fill="#DDD6FE" font-family="{FONT_MONO}" font-size="10.8" font-weight="800">/physgate-audit</text>
    <text x="16" y="68" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="18.0" font-weight="800">--strict Audit</text>
    <text x="16" y="90" fill="#94A3B8" font-family="{FONT_SANS}" font-size="12.4" font-weight="500">Publication exam + replay bundle.</text>

    <rect x="14" y="108" width="254" height="108" rx="12" fill="#141F36" stroke="#A78BFA" stroke-opacity="0.45"/>
    <g transform="translate(22, 118)">{render_brand_icon("gemini", 12, 0, 19, "w")}{render_sprite("gemini", 6, 26, scale=3.8, anim_cls="wbob-2")}<text x="34" y="88" text-anchor="middle" fill="#93C5FD" font-family="{FONT_SANS}" font-size="10.4" font-weight="700">Blind AI</text></g>
    <g transform="translate(104, 118)">{render_brand_icon("codex", 12, 0, 19, "w")}{render_sprite("codex", 6, 26, scale=3.8, anim_cls="wbob-3")}<text x="34" y="88" text-anchor="middle" fill="#6EE7B7" font-family="{FONT_SANS}" font-size="10.4" font-weight="700">Blind / Exam</text></g>
    <line x1="184" y1="118" x2="184" y2="206" stroke="#334155" stroke-dasharray="3 3"/>
    <g transform="translate(192, 118)">{render_sprite("clerk", 10, 22, scale=3.6, anim_cls="wbob-1")}<text x="36" y="88" text-anchor="middle" fill="#FDE68A" font-family="{FONT_SANS}" font-size="10.4" font-weight="700">Examiner</text></g>

    <rect x="14" y="232" width="254" height="34" rx="10" fill="#0A2619" stroke="#22C55E" stroke-opacity="0.55"/>
    {render_status_badge(True, 24, 240, 18)}
    <text x="50" y="253.5" fill="#86EFAC" font-family="{FONT_MONO}" font-size="11.0" font-weight="700">-&gt; AUDIT_REPORT + Bundle</text>
  </g>

  <!-- Card 4: /physgate-packs -->
  <g transform="translate(940, 92)">
    <rect x="0" y="0" width="278" height="282" rx="18" fill="#101A2E" stroke="#22C55E" stroke-opacity="0.65" stroke-width="1.5"/>
    <rect x="16" y="16" width="136" height="24" rx="12" fill="#0A2E1D" stroke="#22C55E" stroke-opacity="0.72"/>
    <text x="84" y="32" text-anchor="middle" fill="#86EFAC" font-family="{FONT_MONO}" font-size="10.8" font-weight="800">/physgate-packs</text>
    <text x="16" y="68" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="18.0" font-weight="800">Domain Packs</text>
    <text x="16" y="90" fill="#94A3B8" font-family="{FONT_SANS}" font-size="12.4" font-weight="500">Seed physics.yaml or save your own.</text>

    <rect x="14" y="108" width="250" height="50" rx="10" fill="#122428" stroke="#22C55E" stroke-opacity="0.4"/>
    {render_icon("eye", 26, 124, "#86EFAC", 18)}
    <text x="54" y="130" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="12.2" font-weight="700">Equation X-Ray</text>
    <text x="54" y="147" fill="#94A3B8" font-family="{FONT_SANS}" font-size="10.8">Code -&gt; real equations check</text>

    <rect x="14" y="166" width="250" height="50" rx="10" fill="#122428" stroke="#22C55E" stroke-opacity="0.4"/>
    {render_icon("cube", 26, 182, "#86EFAC", 18)}
    <text x="54" y="188" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="12.2" font-weight="700">7 Bundled + Custom</text>
    <text x="54" y="205" fill="#94A3B8" font-family="{FONT_SANS}" font-size="10.8">Attach to physics.yaml or PR</text>

    <rect x="14" y="232" width="250" height="34" rx="10" fill="#0A2619" stroke="#22C55E" stroke-opacity="0.55"/>
    {render_status_badge(True, 24, 240, 18)}
    <text x="50" y="253.5" fill="#86EFAC" font-family="{FONT_MONO}" font-size="11.0" font-weight="700">-&gt; physics.yaml / .pack.md</text>
  </g>

  <!-- Crisp 1-line trigger footer -->
  <g transform="translate(22, 390)">
    <rect x="0" y="0" width="1196" height="36" rx="11" fill="#0C2238" stroke="#38BDF8" stroke-opacity="0.6"/>
    {render_icon("bolt", 16, 10, "#38BDF8", 16)}
    <text x="42" y="22.5" fill="#BAE6FD" font-family="{FONT_MONO}" font-size="11.4" font-weight="700">Default: physics.yaml -&gt; lock -&gt; test --canary (--baseline for existing code)  ·  Add --strict for publication audit, 'c' for Confidential</text>
  </g>
</svg>'''


def _pf_step_card(
    x: int,
    y: int,
    w: int,
    h: int,
    step_num: str,
    cmd: str,
    doc: str,
    title: str,
    lines: tuple[str, str],
    gate: str,
    accent: str,
    pill_bg: str,
    pill_tc: str,
    icon_kind: str,
) -> str:
    return (
        f'<g transform="translate({x}, {y})">'
        f'<rect x="0" y="0" width="{w}" height="{h}" rx="15" fill="#0F1B31" stroke="{accent}" stroke-opacity="0.7" stroke-width="1.6"/>'
        f'<rect x="0" y="0" width="{w}" height="4" rx="2" fill="{accent}" opacity="0.9"/>'
        f'<circle cx="26" cy="28" r="13" fill="{pill_bg}" stroke="{accent}" stroke-width="1.4"/>'
        f'<text x="26" y="32" text-anchor="middle" fill="{pill_tc}" font-family="{FONT_MONO}" font-size="10.2" font-weight="800">{escape(step_num)}</text>'
        f'<rect x="46" y="17" width="130" height="22" rx="11" fill="{pill_bg}" stroke="{accent}" stroke-opacity="0.55"/>'
        f'<text x="111" y="31.5" text-anchor="middle" fill="{pill_tc}" font-family="{FONT_MONO}" font-size="10.2" font-weight="800">{escape(cmd)}</text>'
        f'<text x="{w - 14}" y="31.5" text-anchor="end" fill="{pill_tc}" font-family="{FONT_MONO}" font-size="10.8" font-weight="700">{escape(doc)}</text>'
        f'{render_icon(icon_kind, 16, 52, accent, 18)}'
        f'<text x="42" y="67" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="17.0" font-weight="800">{escape(title)}</text>'
        f'<text x="16" y="95" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="13.2" font-weight="500">• {escape(lines[0])}</text>'
        f'<text x="16" y="118" fill="#CBD5E1" font-family="{FONT_SANS}" font-size="13.0" font-weight="500">• {escape(lines[1])}</text>'
        f'<rect x="14" y="{h - 36}" width="{w - 28}" height="26" rx="8" fill="#2A1219" stroke="#EF4444" stroke-opacity="0.82"/>'
        f'<circle cx="27" cy="{h - 23}" r="4.5" fill="#EF4444"/>'
        f'<text x="38" y="{h - 19}" fill="#FECACA" font-family="{FONT_SANS}" font-size="11.6" font-weight="700">{escape(gate)}</text></g>'
    )


def build_protocol_flowchart_svg() -> str:
    """Visual 4 (Rigorous 7-Stage & 5-Gate Blueprint): Ultra-distilled essential wording, 100% rigor."""
    markers = "".join(
        f'<marker id="{mid}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7.5" markerHeight="7.5" orient="auto-start-reverse"><path d="M 1 1.5 L 8.5 5 L 1 8.5 z" fill="{col}"/></marker>'
        for mid, col in [
            ("arrSky", "#38BDF8"), ("arrBlue", "#60A5FA"), ("arrIndigo", "#818CF8"), ("arrOrange", "#F97316"),
            ("arrTeal", "#14B8A6"), ("arrGreen", "#22C55E"), ("arrAmber", "#F59E0B"),
        ]
    )
    legends = "".join(
        f'<rect x="{lx}" y="0" width="{lw}" height="26" rx="13" fill="{bg}" stroke="{st}" stroke-opacity="0.65"{dash}/>'
        f'{render_icon(ic, lx + 9, 5, st, 15)}'
        f'<text x="{lx + 30}" y="17" fill="{tc}" font-family="{FONT_SANS}" font-size="11.4" font-weight="700">{escape(lbl)}</text>'
        for lx, lw, bg, st, tc, dash, ic, lbl in [
            (0, 178, "#2A1219", "#EF4444", "#FECACA", "", "user", "STOP GATE 1–5"),
            (188, 174, "#0F1E36", "#38BDF8", "#BAE6FD", "", "shield", "gate.py Check"),
            (372, 166, "#1A1536", "#A78BFA", "#DDD6FE", ' stroke-dasharray="4 3"', "lock", "Isolated Temp"),
        ]
    )

    row1_cards = (
        _pf_step_card(
            44, 152, 366, 170, "1-2", "/physgate-design", "physics.yaml", "Spec Interview",
            ("1-2 turn AI interview (+ Packs)", "6 sections (+ DESIGN.md --strict)"),
            "STOP GATE 1 & 2 — Approve physics.yaml", "#38BDF8", "#0C2D48", "#7DD3FC", "user"
        )
        + _pf_step_card(
            457, 152, 366, 170, "3a", "/physgate-build", "spec-validate", "Verify Contract",
            ("Bounds, invariants, limits & tiers", "Private holdouts · --baseline ready"),
            "STOP GATE 3a — Human rules laws", "#60A5FA", "#112449", "#93C5FD", "shield"
        )
        + _pf_step_card(
            870, 152, 366, 170, "3b", "/physgate-build", "SHA-256 Lock", "lock physics.yaml",
            ("Atomic validate + compile + lock", "Freezes tests BEFORE coding"),
            "STOP GATE 3b — Frozen BEFORE coding", "#818CF8", "#1B1D4A", "#C7D2FE", "lock"
        )
    )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 996" width="100%" role="img" aria-label="PhysGate v0.11.0 physics.yaml Default and --strict 7-Stage Protocol Flowchart">
  <defs>
    <linearGradient id="pfBg" x1="0%" y1="0%" x2="100%" y2="100%"><stop offset="0%" stop-color="#060B16"/><stop offset="55%" stop-color="#0C1426"/><stop offset="100%" stop-color="#101C34"/></linearGradient>
    <linearGradient id="pfHeaderLine" x1="0%" y1="0%" x2="100%" y2="0%"><stop offset="0%" stop-color="#38BDF8" stop-opacity="0.8"/><stop offset="50%" stop-color="#A78BFA" stop-opacity="0.8"/><stop offset="100%" stop-color="#22C55E" stop-opacity="0.8"/></linearGradient>
    <linearGradient id="pfDoneGrad" x1="0%" y1="0%" x2="100%" y2="0%"><stop offset="0%" stop-color="#0A2E1D"/><stop offset="100%" stop-color="#14532D"/></linearGradient>
    <pattern id="pfDots" width="28" height="28" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1.1" fill="#64748B" opacity="0.16"/></pattern>
    {markers}
  </defs>

  <rect x="2" y="2" width="1276" height="992" rx="24" fill="url(#pfBg)" stroke="#243554" stroke-width="1.6"/>
  <rect x="4" y="4" width="1272" height="988" rx="22" fill="url(#pfDots)"/>

  <!-- ==================== CLEAN HEADER ==================== -->
  <rect x="36" y="20" width="166" height="24" rx="12" fill="#0C243D" stroke="#38BDF8" stroke-opacity="0.6"/>
  <text x="119" y="36" text-anchor="middle" fill="#7DD3FC" font-family="{FONT_MONO}" font-size="11.0" font-weight="800">PHYSGATE v0.11.0</text>
  <rect x="214" y="20" width="406" height="24" rx="12" fill="#0B2E2B" stroke="#14B8A6" stroke-opacity="0.6"/>
  <text x="417" y="36" text-anchor="middle" fill="#5EEAD4" font-family="{FONT_MONO}" font-size="10.4" font-weight="700">Default: physics.yaml 3-step  ·  --strict: 7-stage</text>
  <text x="36" y="76" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="24.0" font-weight="800">physics.yaml Default Path + --strict 7-Stage Protocol</text>
  <g transform="translate(706, 48)">{legends}</g>
  <line x1="36" y1="94" x2="1244" y2="94" stroke="url(#pfHeaderLine)" stroke-width="1.6"/>

  <!-- ==================== PHASE 1: PRE-CODE ==================== -->
  <rect x="26" y="108" width="1228" height="232" rx="18" fill="#0A1324" fill-opacity="0.92" stroke="#38BDF8" stroke-opacity="0.35" stroke-width="1.4"/>
  <rect x="44" y="120" width="278" height="22" rx="11" fill="#0C243D" stroke="#38BDF8" stroke-opacity="0.55"/>
  <text x="183" y="135" text-anchor="middle" fill="#7DD3FC" font-family="{FONT_MONO}" font-size="10.8" font-weight="800">PHASE 1 · PRE-CODE (STAGES 1-3)</text>
  <text x="1236" y="135" text-anchor="end" fill="#FDE68A" font-family="{FONT_SANS}" font-size="12.2" font-weight="700">Zero solver code before tests are locked</text>
  {row1_cards}
  <line x1="412" y1="237" x2="451" y2="237" stroke="#38BDF8" stroke-width="2.6" marker-end="url(#arrSky)"/>
  <line x1="825" y1="237" x2="864" y2="237" stroke="#60A5FA" stroke-width="2.6" marker-end="url(#arrBlue)"/>

  <!-- ==================== PHASE 2: BUILD & BREAKER ==================== -->
  <rect x="26" y="394" width="1228" height="284" rx="18" fill="#0A1324" fill-opacity="0.92" stroke="#A78BFA" stroke-opacity="0.4" stroke-width="1.4"/>
  <rect x="160" y="406" width="372" height="22" rx="11" fill="#221740" stroke="#A78BFA" stroke-opacity="0.6"/>
  <text x="346" y="421" text-anchor="middle" fill="#DDD6FE" font-family="{FONT_MONO}" font-size="10.8" font-weight="800">PHASE 2 · BUILD &amp; BREAKER (STAGES 4-5)</text>
  <text x="1236" y="421" text-anchor="end" fill="#FECACA" font-family="{FONT_SANS}" font-size="11.6" font-weight="700">Protocol: Blank Examiner (Eng 1) · Cross-Family CLI (Eng 2)</text>

  <!-- Stage 4 -->
  <g transform="translate(44, 438)">
    <rect x="0" y="0" width="322" height="224" rx="15" fill="#0F1B31" stroke="#F97316" stroke-opacity="0.72" stroke-width="1.6"/>
    <rect x="0" y="0" width="322" height="4" rx="2" fill="#F97316" opacity="0.9"/>
    <circle cx="26" cy="28" r="13" fill="#331A0C" stroke="#F97316" stroke-width="1.4"/>
    <text x="26" y="32" text-anchor="middle" fill="#FDBA74" font-family="{FONT_MONO}" font-size="10.6" font-weight="800">4</text>
    <rect x="46" y="17" width="126" height="22" rx="11" fill="#331A0C" stroke="#F97316" stroke-opacity="0.6"/>
    <text x="109" y="31.5" text-anchor="middle" fill="#FDBA74" font-family="{FONT_MONO}" font-size="10.2" font-weight="800">/physgate-build</text>
    <text x="308" y="31.5" text-anchor="end" fill="#FDBA74" font-family="{FONT_MONO}" font-size="10.4" font-weight="700">gate.py</text>

    {render_icon("shield", 16, 54, "#F97316", 18)}
    <text x="42" y="69" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="17.0" font-weight="800">Build &amp; Canary</text>
    <text x="16" y="100" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="13.0">• Concise solver in src/</text>
    <text x="16" y="124" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="13.0">• test --canary + audit-solver</text>
    <text x="16" y="148" fill="#FDE68A" font-family="{FONT_SANS}" font-size="12.6" font-weight="600">• Daily done! (--strict -&gt; Stage 5)</text>

    <rect x="14" y="184" width="294" height="26" rx="8" fill="#0A2619" stroke="#22C55E" stroke-opacity="0.65"/>
    {render_status_badge(True, 22, 188, 18)}
    <text x="47" y="201.5" fill="#86EFAC" font-family="{FONT_SANS}" font-size="11.6" font-weight="700">physics.yaml + Locked Tests + Solver</text>
  </g>

  <line x1="368" y1="550" x2="404" y2="550" stroke="#F97316" stroke-width="2.6" marker-end="url(#arrOrange)"/>

  <!-- Stage 5 -->
  <g transform="translate(410, 438)">
    <rect x="0" y="0" width="826" height="224" rx="15" fill="#12162E" stroke="#A78BFA" stroke-opacity="0.92" stroke-width="2" stroke-dasharray="7 4"/>
    <circle cx="26" cy="24" r="12" fill="#27194A" stroke="#A78BFA" stroke-width="1.4"/>
    <text x="26" y="28" text-anchor="middle" fill="#DDD6FE" font-family="{FONT_MONO}" font-size="10.4" font-weight="800">5</text>
    <rect x="44" y="13" width="128" height="22" rx="11" fill="#27194A" stroke="#A78BFA" stroke-opacity="0.75"/>
    <text x="108" y="27.5" text-anchor="middle" fill="#DDD6FE" font-family="{FONT_MONO}" font-size="10.2" font-weight="800">/physgate-audit</text>
    <text x="184" y="27.5" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="15.0" font-weight="800">Decoupled Breaker</text>
    <text x="812" y="27.5" text-anchor="end" fill="#C4B5FD" font-family="{FONT_MONO}" font-size="10.6" font-weight="700">Isolated Temp Copy (gate.py stage)</text>

    <!-- Engine [1] -->
    <rect x="16" y="44" width="320" height="134" rx="12" fill="#14213B" stroke="#38BDF8" stroke-opacity="0.62" stroke-width="1.3"/>
    <text x="28" y="66" fill="#7DD3FC" font-family="{FONT_SANS}" font-size="13.5" font-weight="800">Default [1] · Blank Sub-Agent</text>
    <text x="28" y="88" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="12.2">① Inject mutants -&gt; test alarm check</text>
    <text x="28" y="110" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="12.2">② Tricky exam -&gt; check invariants</text>
    <rect x="28" y="140" width="296" height="26" rx="7" fill="#0B162B" stroke="#38BDF8" stroke-opacity="0.45"/>
    <text x="176" y="157" text-anchor="middle" fill="#93C5FD" font-family="{FONT_MONO}" font-size="10.5" font-weight="700">Verbatim AUDIT_REPORT.md</text>

    <!-- Engine [2] -->
    <rect x="350" y="44" width="460" height="134" rx="12" fill="#1C1936" stroke="#F59E0B" stroke-opacity="0.68" stroke-width="1.3"/>
    <text x="364" y="66" fill="#FDE68A" font-family="{FONT_SANS}" font-size="13.5" font-weight="800">Multi-Family [2] · Parallel Blind + Exam</text>

    <rect x="362" y="78" width="200" height="88" rx="9" fill="#131F38" stroke="#60A5FA" stroke-opacity="0.65"/>
    {render_icon("bolt", 371, 86, "#60A5FA", 14)}
    <text x="389" y="97" fill="#93C5FD" font-family="{FONT_MONO}" font-size="10.6" font-weight="800">5a · BLIND SOLVERS</text>
    {render_icon("lock", 371, 110, "#FCA5A5", 13)}
    <text x="388" y="121" fill="#FCA5A5" font-family="{FONT_SANS}" font-size="11.4" font-weight="700">solver.py blocked</text>
    <text x="372" y="142" fill="#CBD5E1" font-family="{FONT_SANS}" font-size="11.4">physics.yaml / SPEC + tests</text>

    <line x1="564" y1="122" x2="588" y2="122" stroke="#F59E0B" stroke-width="2.2" marker-end="url(#arrAmber)"/>

    <rect x="594" y="78" width="204" height="88" rx="9" fill="#1C1536" stroke="#A78BFA" stroke-opacity="0.72"/>
    {render_icon("shield", 603, 86, "#A78BFA", 14)}
    <text x="621" y="97" fill="#DDD6FE" font-family="{FONT_MONO}" font-size="10.6" font-weight="800">5b · NEUTRAL EXAM</text>
    <text x="604" y="121" fill="#FDE68A" font-family="{FONT_SANS}" font-size="11.4" font-weight="700">solver vs ref_i + mutants</text>
    <text x="604" y="142" fill="#86EFAC" font-family="{FONT_MONO}" font-size="10.2" font-weight="700">Verbatim AUDIT_REPORT.md</text>

    <!-- Prominent Red STOP GATE 4 -->
    <rect x="16" y="186" width="794" height="27" rx="8" fill="#2A1219" stroke="#EF4444" stroke-opacity="0.9" stroke-width="1.3"/>
    <circle cx="30" cy="199.5" r="4.8" fill="#EF4444"/>
    <text x="42" y="203.5" fill="#FECACA" font-family="{FONT_SANS}" font-size="11.5" font-weight="800">STOP GATE 4 (Confidential 'c' + External AI) — Approve SHA-256 file list &amp; sandbox before dispatch</text>
  </g>

  <!-- ==================== PHASE 3: CLOSURE & PACKS ==================== -->
  <rect x="26" y="742" width="1228" height="234" rx="18" fill="#091620" fill-opacity="0.94" stroke="#22C55E" stroke-opacity="0.42" stroke-width="1.4"/>
  <rect x="457" y="754" width="372" height="22" rx="11" fill="#0A2E1D" stroke="#22C55E" stroke-opacity="0.6"/>
  <text x="643" y="769" text-anchor="middle" fill="#86EFAC" font-family="{FONT_MONO}" font-size="10.6" font-weight="800">PHASE 3 · HUMAN CLOSURE (STAGES 6-7) &amp; PACKS</text>
  <text x="1236" y="769" text-anchor="end" fill="#94A3B8" font-family="{FONT_SANS}" font-size="11.6" font-weight="600">You decide every rollback or re-audit</text>

  <!-- ==================== CLEAN CORRIDORS (TOP Z-ORDER) ==================== -->
  <path d="M 1053 322 L 1053 362 Q 1053 367 1048 367 L 125 367 Q 120 367 120 372 L 120 434" fill="none" stroke="#818CF8" stroke-width="2.5" marker-end="url(#arrIndigo)"/>
  <rect x="448" y="353" width="384" height="28" rx="14" fill="#161D3D" stroke="#818CF8" stroke-opacity="0.85" stroke-width="1.3"/>
  {render_icon("lock", 462, 359, "#C7D2FE", 15)}
  <text x="648" y="371.5" text-anchor="middle" fill="#E0E7FF" font-family="{FONT_MONO}" font-size="11.2" font-weight="700">SHA-256 Locked Tests  --&gt;  Coding Begins</text>

  <path d="M 990 662 L 990 706 Q 990 711 985 711 L 125 711 Q 120 711 120 716 L 120 782" fill="none" stroke="#14B8A6" stroke-width="2.5" marker-end="url(#arrTeal)"/>
  <rect x="650" y="697" width="300" height="26" rx="13" fill="#0D262B" stroke="#14B8A6" stroke-opacity="0.85" stroke-width="1.2"/>
  <text x="800" y="714" text-anchor="middle" fill="#99F6E4" font-family="{FONT_MONO}" font-size="10.8" font-weight="700">Raw AUDIT_REPORT.md --&gt; Stage 6</text>

  <path d="M 380 786 L 380 716 Q 380 711 385 711 L 499 711 Q 504 711 504 706 L 504 666" fill="none" stroke="#060B16" stroke-width="7"/>
  <path d="M 380 786 L 380 716 Q 380 711 385 711 L 499 711 Q 504 711 504 706 L 504 666" fill="none" stroke="#F59E0B" stroke-width="2.3" stroke-dasharray="5 4" marker-end="url(#arrAmber)"/>
  <rect x="316" y="697" width="270" height="26" rx="13" fill="#261A0E" stroke="#F59E0B" stroke-opacity="0.9" stroke-width="1.2"/>
  <text x="451" y="714" text-anchor="middle" fill="#FDE68A" font-family="{FONT_MONO}" font-size="10.4" font-weight="700">Ask Human: Re-Audit Stg 5?</text>

  <!-- Stage 6 -->
  <g transform="translate(44, 786)">
    <rect x="0" y="0" width="366" height="140" rx="15" fill="#0F1F2E" stroke="#14B8A6" stroke-opacity="0.7" stroke-width="1.6"/>
    <rect x="0" y="0" width="366" height="4" rx="2" fill="#14B8A6" opacity="0.9"/>
    <circle cx="26" cy="28" r="13" fill="#0D2E30" stroke="#14B8A6" stroke-width="1.4"/>
    <text x="26" y="32" text-anchor="middle" fill="#5EEAD4" font-family="{FONT_MONO}" font-size="10.6" font-weight="800">6</text>
    <rect x="46" y="17" width="128" height="22" rx="11" fill="#0D2E30" stroke="#14B8A6" stroke-opacity="0.6"/>
    <text x="110" y="31.5" text-anchor="middle" fill="#5EEAD4" font-family="{FONT_MONO}" font-size="10.2" font-weight="800">/physgate-audit</text>
    <text x="16" y="68" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="16.8" font-weight="800">Fix &amp; Ask Human</text>
    <text x="16" y="96" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="12.8">• Fix + save regression tests</text>
    <text x="16" y="119" fill="#FDE68A" font-family="{FONT_SANS}" font-size="12.6" font-weight="600">• Pass to Stg 7, Re-audit, or Roll back</text>
  </g>

  <line x1="412" y1="856" x2="451" y2="856" stroke="#14B8A6" stroke-width="2.6" marker-end="url(#arrTeal)"/>

  <!-- Stage 7 STOP GATE 5 -->
  <g transform="translate(457, 786)">
    <rect x="0" y="0" width="366" height="140" rx="15" fill="#1B1522" stroke="#F59E0B" stroke-opacity="0.82" stroke-width="1.7"/>
    <rect x="0" y="0" width="366" height="4" rx="2" fill="#EF4444" opacity="0.95"/>
    <circle cx="26" cy="28" r="13" fill="#3A151D" stroke="#EF4444" stroke-width="1.4"/>
    <text x="26" y="32" text-anchor="middle" fill="#FECACA" font-family="{FONT_MONO}" font-size="10.6" font-weight="800">7</text>
    <rect x="46" y="17" width="114" height="22" rx="11" fill="#3A151D" stroke="#EF4444" stroke-opacity="0.8"/>
    <text x="103" y="31.5" text-anchor="middle" fill="#FECACA" font-family="{FONT_MONO}" font-size="10.2" font-weight="800">STOP GATE 5</text>
    {render_icon("eye", 16, 53, "#F59E0B", 18)}
    <text x="42" y="68" fill="#FEF3C7" font-family="{FONT_SANS}" font-size="16.8" font-weight="800">Human Sign-Off</text>
    <text x="16" y="96" fill="#FDE68A" font-family="{FONT_SANS}" font-size="12.8" font-weight="600">• Read Eq&lt;-&gt;code &amp; 7-col table (saved)</text>
    <text x="16" y="119" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="12.6">• Run private holdouts · Tests != proof</text>
  </g>

  <line x1="825" y1="856" x2="864" y2="856" stroke="#22C55E" stroke-width="2.6" marker-end="url(#arrGreen)"/>

  <!-- Closed + Packs -->
  <g transform="translate(870, 786)">
    <rect x="0" y="0" width="366" height="140" rx="15" fill="#0B2118" stroke="#22C55E" stroke-opacity="0.85" stroke-width="1.8"/>
    <rect x="0" y="0" width="366" height="4" rx="2" fill="#22C55E" opacity="0.95"/>
    {render_icon("cube", 15, 19, "#86EFAC", 17)}
    <rect x="38" y="17" width="136" height="22" rx="11" fill="#14532D" stroke="#22C55E" stroke-opacity="0.8"/>
    <text x="106" y="31.5" text-anchor="middle" fill="#86EFAC" font-family="{FONT_MONO}" font-size="10.2" font-weight="800">/physgate-packs</text>
    <text x="352" y="31.5" text-anchor="end" fill="#86EFAC" font-family="{FONT_MONO}" font-size="10.4" font-weight="700">Local or PR</text>

    <rect x="14" y="48" width="338" height="28" rx="8" fill="url(#pfDoneGrad)" stroke="#22C55E" stroke-opacity="0.9"/>
    {render_status_badge(True, 22, 53, 18)}
    <text x="47" y="66.5" fill="#DCFCE7" font-family="{FONT_SANS}" font-size="11.6" font-weight="800">Signed &amp; Saved in AUDIT_REPORT.md</text>

    <text x="16" y="99" fill="#DCFCE7" font-family="{FONT_SANS}" font-size="9.6">• 7 Packs: atmo, geo-data, pde, quantum, symplectic, sciml, xray</text>
    <text x="16" y="122" fill="#BBF7D0" font-family="{FONT_SANS}" font-size="12.4" font-weight="600">• Save subfield pitfalls locally or via PR</text>
  </g>

  <!-- Bottom Return Rail -->
  <path d="M 640 926 L 640 950 Q 640 955 635 955 L 232 955 Q 227 955 227 950 L 227 932" fill="none" stroke="#F59E0B" stroke-width="2.0" stroke-dasharray="5 4" marker-end="url(#arrAmber)"/>
  <rect x="282" y="942" width="310" height="23" rx="11.5" fill="#261A0E" stroke="#F59E0B" stroke-opacity="0.85"/>
  <text x="437" y="957.5" text-anchor="middle" fill="#FDE68A" font-family="{FONT_MONO}" font-size="10.2" font-weight="700">Issue at Gate 5? Ask Human --&gt; Stg 6</text>
  <rect x="698" y="942" width="538" height="23" rx="11.5" fill="#1D1631" stroke="#A78BFA" stroke-opacity="0.72"/>
  <text x="967" y="957.5" text-anchor="middle" fill="#DDD6FE" font-family="{FONT_MONO}" font-size="10.2" font-weight="700">Unified Rule: Every Rollback or Re-Audit Asks Human First</text>
</svg>'''


def _load_example_module(mod_name: str, rel_path: str):
    repo_root = pathlib.Path(__file__).resolve().parents[1]
    target = repo_root / rel_path
    spec = importlib.util.spec_from_file_location(mod_name, target)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load example solver: {target}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def build_examples_showcase_svg() -> str:
    """Data-driven 3-panel SVG executing live solvers in examples/{kepler-symplectic,quantum-1d,geoscience-data}."""
    # --- Panel 1 data: live 2D Kepler orbit from examples/kepler-symplectic/src/kepler_symplectic.py ---
    kepler_mod = _load_example_module("pg_svg_kepler", "examples/kepler-symplectic/src/kepler_symplectic.py")

    def trace_kepler(method: str, n_steps: int, dt: float) -> list[tuple[float, float]]:
        r = np.array([0.4, 0.0], dtype=np.float64)
        v = np.array([0.0, 2.0], dtype=np.float64)
        pts = [(float(r[0]), float(r[1]))]
        for _ in range(n_steps):
            r, v, _, _ = kepler_mod.integrate_kepler(r, v, dt=dt, n_steps=1, mu=1.0, method=method)
            pts.append((float(r[0]), float(r[1])))
        return pts

    dt_k = 2.0 * math.pi / 180.0
    verlet_pts = trace_kepler("verlet", 220, dt_k)
    euler_pts = trace_kepler("euler", 540, dt_k)
    r0_k = np.array([0.4, 0.0], dtype=np.float64)
    v0_k = np.array([0.0, 2.0], dtype=np.float64)
    _, _, en_v20, lz_v20 = kepler_mod.integrate_kepler(r0_k, v0_k, dt=2.0 * math.pi / 1000.0, n_steps=20000, method="verlet")
    _, _, en_e20, _ = kepler_mod.integrate_kepler(r0_k, v0_k, dt=2.0 * math.pi / 1000.0, n_steps=20000, method="euler")
    verlet_drift_pct = float(np.max(np.abs(en_v20 - en_v20[0])) / abs(en_v20[0])) * 100.0
    euler_drift_pct = float(np.max(np.abs(en_e20 - en_e20[0])) / abs(en_e20[0])) * 100.0
    assert float(np.max(np.abs(lz_v20 - lz_v20[0]))) <= 1.0e-12
    assert abs(float(np.linalg.det(kepler_mod.harmonic_verlet_step_matrix(1.5, 0.4))) - 1.0) <= 1.0e-12

    # Map Kepler world coordinates [-2.4, 1.3] x [-1.7, 1.7] into panel 1 plot box (x in [24, 360], y in [94, 290])
    def k_map(px: float, py: float) -> str:
        sx = 24.0 + ((px - (-2.35)) / (1.30 - (-2.35))) * 336.0
        sy = 290.0 - ((py - (-1.65)) / (1.65 - (-1.65))) * 196.0
        sx = max(22.0, min(362.0, sx))
        sy = max(92.0, min(292.0, sy))
        return f"{sx:.1f},{sy:.1f}"

    verlet_poly = " ".join(k_map(px, py) for px, py in verlet_pts[::2])
    euler_poly = " ".join(k_map(px, py) for px, py in euler_pts[::3])
    sun_x, sun_y = k_map(0.0, 0.0).split(",")

    # --- Panel 2 data: live 1D TDSE probability norm ||psi||^2 from examples/quantum-1d/src/schrodinger_1d.py ---
    qm_mod = _load_example_module("pg_svg_quantum", "examples/quantum-1d/src/schrodinger_1d.py")
    xi_q, dx_q, H_q = qm_mod.build_harmonic_hamiltonian(-6.0, 6.0, 41, 1.0)
    psi0_q = np.exp(-2.0 * (xi_q ** 2)).astype(np.complex128)
    psi0_q /= math.sqrt(float(np.sum(np.abs(psi0_q) ** 2) * dx_q))
    steps = list(range(0, 26))
    cn_norms = [1.0]
    euler_norms = [1.0]
    psi_cn_cur = psi0_q.copy()
    psi_eu_cur = psi0_q.copy()
    for _ in range(25):
        psi_cn_cur = qm_mod.cn_tdse_steps(H_q, psi_cn_cur, 0.055, 1)
        psi_eu_cur = qm_mod.euler_tdse_steps(H_q, psi_eu_cur, 0.055, 1)
        cn_norms.append(float(np.sum(np.abs(psi_cn_cur) ** 2) * dx_q))
        euler_norms.append(min(12.0, float(np.sum(np.abs(psi_eu_cur) ** 2) * dx_q)))
    cn_final_norm = cn_norms[-1]
    euler_final_norm = float(np.sum(np.abs(psi_eu_cur) ** 2) * dx_q)
    assert euler_final_norm > 10.0

    def q_map(step: int, val: float) -> str:
        sx = 46.0 + (step / 25.0) * 310.0
        sy = 278.0 - (min(val, 12.0) / 12.0) * 176.0
        return f"{sx:.1f},{sy:.1f}"

    cn_poly = " ".join(q_map(s, v) for s, v in zip(steps, cn_norms))
    eu_q_poly = " ".join(q_map(s, v) for s, v in zip(steps, euler_norms))
    y_one = 278.0 - (1.0 / 12.0) * 176.0

    # --- Panel 3 data: live July 1-31 rainfall summary from examples/geoscience-data/src/climate_metrics.py ---
    geo_mod = _load_example_module("pg_svg_geoscience", "examples/geoscience-data/src/climate_metrics.py")
    rain_days = [
        3, 1, 0, 5, 8, 2, 0, 4, 11, 4,
        1, 0, 6, 9, 3, 1, 0, 4, 7, 3,
        2, 0, 4, 9, 5, 2, 3, 12, 16, 25,
        280,
    ]
    rain_arr = np.array(rain_days, dtype=np.float64)
    geo_summary = geo_mod.monthly_precip_summary(rain_arr, np.arange(1, 32), month_days=31)
    dropped_pct = int(round(100.0 * float(rain_arr[-1]) / geo_summary["total_mm"]))
    bars_svg: list[str] = []
    for idx, mm in enumerate(rain_days, start=1):
        bx = 34.0 + (idx - 1) * 10.6
        bh = max(2.0, (mm / 300.0) * 172.0)
        by = 278.0 - bh
        if idx == 31:
            # Show the true July 31 peak in green + red dashed "DROPPED BY day<=30" callout
            bars_svg.append(
                f'<rect x="{bx:.1f}" y="{by:.1f}" width="8.6" height="{bh:.1f}" rx="2" '
                f'fill="#22C55E" stroke="#86EFAC" stroke-width="1.2"/>'
            )
            bars_svg.append(
                f'<rect x="{bx - 2.0:.1f}" y="{by - 2.0:.1f}" width="12.6" height="{bh + 4.0:.1f}" rx="3" '
                f'fill="none" stroke="#EF4444" stroke-width="1.6" stroke-dasharray="4 3"/>'
            )
        else:
            fill = "#38BDF8" if idx >= 29 else "#334155"
            bars_svg.append(
                f'<rect x="{bx:.1f}" y="{by:.1f}" width="7.8" height="{bh:.1f}" rx="1.5" fill="{fill}" opacity="0.9"/>'
            )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 412" width="1280" height="412" role="img" aria-label="Ordinary AI Silent Bugs vs PhysGate Verified Physics and Data">
  <defs>
    <linearGradient id="exBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#070C18"/>
      <stop offset="55%" stop-color="#0B1325"/>
      <stop offset="100%" stop-color="#0D1930"/>
    </linearGradient>
    <pattern id="exDots" width="24" height="24" patternUnits="userSpaceOnUse">
      <circle cx="1.5" cy="1.5" r="0.9" fill="#94A3B8" opacity="0.10"/>
    </pattern>
  </defs>

  <rect width="1280" height="412" rx="22" fill="url(#exBg)"/>
  <rect width="1280" height="412" rx="22" fill="url(#exDots)"/>
  <rect x="1" y="1" width="1278" height="410" rx="21" fill="none" stroke="#334155" stroke-opacity="0.7" stroke-width="1.4"/>

  <!-- Header -->
  <text x="36" y="40" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="21" font-weight="800">What Ordinary AI Silently Breaks (Exit 0) vs. What PhysGate Catches</text>
  <rect x="910" y="18" width="166" height="28" rx="14" fill="#3B1219" stroke="#EF4444" stroke-opacity="0.75"/>
  <circle cx="928" cy="32" r="4.5" fill="#EF4444"/>
  <text x="940" y="36.5" fill="#FECACA" font-family="{FONT_MONO}" font-size="11.2" font-weight="700">Silent AI Bug (exit 0)</text>
  <rect x="1088" y="18" width="156" height="28" rx="14" fill="#0B2E1E" stroke="#22C55E" stroke-opacity="0.8"/>
  <circle cx="1106" cy="32" r="4.5" fill="#22C55E"/>
  <text x="1118" y="36.5" fill="#BBF7D0" font-family="{FONT_MONO}" font-size="11.2" font-weight="700">PhysGate Verified</text>

  <!-- PANEL 1: Kepler Orbit -->
  <g transform="translate(32, 62)">
    <rect x="0" y="0" width="388" height="322" rx="16" fill="#0D1628" stroke="#334155" stroke-width="1.3"/>
    <rect x="0" y="0" width="388" height="4" rx="2" fill="#38BDF8"/>
    <text x="18" y="30" fill="#38BDF8" font-family="{FONT_MONO}" font-size="11" font-weight="800">1 · CLASSICAL MECHANICS (kepler-symplectic)</text>
    <text x="18" y="54" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="16" font-weight="800">Kepler Orbit (e = 0.6, 20 Orbits)</text>
    <text x="18" y="75" fill="#94A3B8" font-family="{FONT_SANS}" font-size="12">Ordinary AI picks Explicit Euler → planet spirals away</text>

    <!-- Plot area -->
    <rect x="18" y="88" width="352" height="206" rx="10" fill="#080F1E" stroke="#1E293B"/>
    <polyline points="{euler_poly}" fill="none" stroke="#EF4444" stroke-width="1.8" stroke-dasharray="5 4" opacity="0.9"/>
    <polyline points="{verlet_poly}" fill="none" stroke="#22C55E" stroke-width="2.6"/>
    <circle cx="{sun_x}" cy="{sun_y}" r="5.5" fill="#F59E0B"/>
    <text x="{float(sun_x) + 10:.1f}" y="{float(sun_y) + 4:.1f}" fill="#FDE68A" font-family="{FONT_MONO}" font-size="10">Star</text>

    <!-- Callout pills inside plot -->
    <rect x="28" y="98" width="180" height="22" rx="6" fill="#3B1219" stroke="#EF4444" stroke-opacity="0.7"/>
    <text x="36" y="113" fill="#FCA5A5" font-family="{FONT_MONO}" font-size="10.2" font-weight="700">Euler: +{euler_drift_pct:.1f}% energy drift</text>
    <rect x="28" y="264" width="218" height="22" rx="6" fill="#0B2E1E" stroke="#22C55E" stroke-opacity="0.75"/>
    <text x="36" y="279" fill="#86EFAC" font-family="{FONT_MONO}" font-size="10.2" font-weight="700">Verlet: {verlet_drift_pct:.3f}% · Lz &lt; 1e-12</text>

    <text x="18" y="311" fill="#CBD5E1" font-family="{FONT_MONO}" font-size="10.2">physics.yaml INV-01..03: Lz&lt;=1e-12, det=1, |dE/E0|&lt;=5e-4</text>
  </g>

  <!-- PANEL 2: Quantum TDSE Norm -->
  <g transform="translate(446, 62)">
    <rect x="0" y="0" width="388" height="322" rx="16" fill="#0D1628" stroke="#334155" stroke-width="1.3"/>
    <rect x="0" y="0" width="388" height="4" rx="2" fill="#A78BFA"/>
    <text x="18" y="30" fill="#C4B5FD" font-family="{FONT_MONO}" font-size="11" font-weight="800">2 · QUANTUM MECHANICS (quantum-1d)</text>
    <text x="18" y="54" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="16" font-weight="800">1D Schrodinger Probability Norm ||psi||^2</text>
    <text x="18" y="75" fill="#94A3B8" font-family="{FONT_SANS}" font-size="12">Explicit Euler explodes total probability &gt; 1000%</text>

    <!-- Plot area -->
    <rect x="18" y="88" width="352" height="206" rx="10" fill="#080F1E" stroke="#1E293B"/>
    <line x1="46" y1="278" x2="356" y2="278" stroke="#334155" stroke-width="1"/>
    <line x1="46" y1="102" x2="46" y2="278" stroke="#334155" stroke-width="1"/>
    <line x1="46" y1="{y_one:.1f}" x2="356" y2="{y_one:.1f}" stroke="#22C55E" stroke-opacity="0.28" stroke-dasharray="3 3"/>
    <text x="40" y="{y_one + 4:.1f}" text-anchor="end" fill="#86EFAC" font-family="{FONT_MONO}" font-size="9.5">1.0</text>
    <text x="40" y="108" text-anchor="end" fill="#FCA5A5" font-family="{FONT_MONO}" font-size="9.5">12x</text>
    <text x="201" y="290" text-anchor="middle" fill="#64748B" font-family="{FONT_MONO}" font-size="9.5">Time step (0 → 25 steps)</text>

    <polyline points="{eu_q_poly}" fill="none" stroke="#EF4444" stroke-width="2.4" stroke-dasharray="5 3"/>
    <polyline points="{cn_poly}" fill="none" stroke="#22C55E" stroke-width="2.8"/>

    <rect x="56" y="102" width="194" height="22" rx="6" fill="#3B1219" stroke="#EF4444" stroke-opacity="0.7"/>
    <text x="64" y="117" fill="#FCA5A5" font-family="{FONT_MONO}" font-size="10.2" font-weight="700">Explicit Euler: ||psi||^2 &gt; 10x</text>
    <rect x="148" y="232" width="200" height="22" rx="6" fill="#0B2E1E" stroke="#22C55E" stroke-opacity="0.75"/>
    <text x="156" y="247" fill="#86EFAC" font-family="{FONT_MONO}" font-size="10.2" font-weight="700">Unitary CN: {cn_final_norm:.12f}</text>

    <text x="18" y="311" fill="#CBD5E1" font-family="{FONT_MONO}" font-size="10.2">physics.yaml INV-01..03 + LIM-01: unitarity, H=H^T, 2pi</text>
  </g>

  <!-- PANEL 3: Geoscience Data Pipeline (July 31 Drop) -->
  <g transform="translate(860, 62)">
    <rect x="0" y="0" width="388" height="322" rx="16" fill="#0D1628" stroke="#334155" stroke-width="1.3"/>
    <rect x="0" y="0" width="388" height="4" rx="2" fill="#22C55E"/>
    <text x="18" y="30" fill="#86EFAC" font-family="{FONT_MONO}" font-size="11" font-weight="800">3 · GEOSCIENCE DATA (examples/geoscience-data)</text>
    <text x="18" y="54" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="16" font-weight="800">July Daily Rainfall (mm/day)</text>
    <text x="18" y="75" fill="#94A3B8" font-family="{FONT_SANS}" font-size="12">`day &lt;= 30` filter silently drops July 31 storm peak!</text>

    <!-- Plot area -->
    <rect x="18" y="88" width="352" height="206" rx="10" fill="#080F1E" stroke="#1E293B"/>
    <line x1="30" y1="278" x2="364" y2="278" stroke="#334155" stroke-width="1"/>
    {''.join(bars_svg)}
    <text x="38" y="290" fill="#64748B" font-family="{FONT_MONO}" font-size="9.5">Jul 1</text>
    <text x="190" y="290" text-anchor="middle" fill="#64748B" font-family="{FONT_MONO}" font-size="9.5">Jul 15</text>
    <text x="358" y="290" text-anchor="end" fill="#86EFAC" font-family="{FONT_MONO}" font-size="9.5" font-weight="700">Jul 31</text>

    <rect x="30" y="100" width="214" height="22" rx="6" fill="#3B1219" stroke="#EF4444" stroke-opacity="0.7"/>
    <text x="38" y="115" fill="#FCA5A5" font-family="{FONT_MONO}" font-size="10.2" font-weight="700">day&lt;=30 bug: -{dropped_pct}% storm lost!</text>
    <rect x="30" y="128" width="232" height="22" rx="6" fill="#0B2E1E" stroke="#22C55E" stroke-opacity="0.75"/>
    <text x="38" y="143" fill="#86EFAC" font-family="{FONT_MONO}" font-size="10.2" font-weight="700">Verified: {int(geo_summary['valid_days'])} days ({int(round(geo_summary['total_mm']))} mm)</text>

    <text x="18" y="311" fill="#CBD5E1" font-family="{FONT_MONO}" font-size="10.2">physics.yaml INV-01..05: 4piR^2, NaN-safe PET, 31-day</text>
  </g>
</svg>'''


def main() -> None:
    assets = pathlib.Path(__file__).resolve().parents[1] / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    outputs = {
        assets / "hero_banner.svg": build_hero_svg(),
        assets / "mascot_workflow.svg": build_workflow_svg(),
        assets / "examples_showcase.svg": build_examples_showcase_svg(),
        assets / "protocol_flowchart.svg": build_protocol_flowchart_svg(),
    }
    for path, svg_text in outputs.items():
        ET.fromstring(svg_text)
        assert "clawd" not in svg_text.lower(), f"Forbidden 'Clawd' found in {path}"
        path.write_text(svg_text, encoding="utf-8")
    print(f"Generated and XML-validated {len(outputs)} SVGs in {assets}")


if __name__ == "__main__":
    main()
