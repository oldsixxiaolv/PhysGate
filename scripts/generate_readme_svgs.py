"""Generate publication-grade SVG hero banner, 4-command workflow overview, and 7-stage protocol flowchart."""

from __future__ import annotations

import pathlib
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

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
    """Crisp 16x16 pure-SVG stroke icons (lock, shield, eye, bolt, user, cube)."""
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
    # Unified color language matching mascot_workflow.svg & protocol_flowchart.svg
    pills = [
        (0, 166, "/physgate-design", "Design · Stg 1-2", "#0D243B", "#38BDF8", "#7DD3FC"),
        (174, 166, "/physgate-build", "Lock & Build · 3-4", "#2B180D", "#F97316", "#FDBA74"),
        (348, 166, "/physgate-audit", "Audit & Close · 5-7", "#20153B", "#A78BFA", "#DDD6FE"),
        (522, 166, "/physgate-packs", "Subfield Packs", "#0B291B", "#22C55E", "#86EFAC"),
    ]
    pill_svg = "".join(
        f'<rect x="{px}" y="0" width="{pw}" height="52" rx="11" fill="{bg}" stroke="{st}" stroke-opacity="0.72" stroke-width="1.2"/>'
        f'<circle cx="{px + 15}" cy="18" r="4" fill="{st}"/>'
        f'<text x="{px + 26}" y="22" fill="#F8FAFC" font-family="{FONT_MONO}" font-size="11.0" font-weight="800">{escape(cmd)}</text>'
        f'<text x="{px + 14}" y="40" fill="{sub_c}" font-family="{FONT_SANS}" font-size="10.4" font-weight="600">{escape(sub)}</text>'
        for px, pw, cmd, sub, bg, st, sub_c in pills
    )
    agents = [
        ("claude", "Claude", 16, "#171E31", "#D97757", "#FDBA74", "bob-1", "Main AI (Solver)"),
        ("gemini", "Gemini", 148, "#141F38", "#60A5FA", "#93C5FD", "bob-2", "Blind Solver"),
        ("codex", "Codex", 280, "#14222E", "#34D399", "#6EE7B7", "bob-3", "Neutral Examiner"),
    ]
    cards_svg = "".join(
        f'<g transform="translate({cx}, 38)"><rect x="0" y="0" width="118" height="132" rx="13" fill="{bg}" stroke="{st}" stroke-opacity="0.68"/>'
        f'{render_brand_icon(b, 12, 8, 20, "h")}<text x="38" y="23" fill="{tc}" font-family="{FONT_SANS}" font-size="12.8" font-weight="800">{nm}</text>'
        f'{render_sprite(b, 26, 40, scale=4.4, anim_cls=cls)}<text x="59" y="118" text-anchor="middle" fill="#CBD5E1" font-family="{FONT_SANS}" font-size="10.8" font-weight="600">{escape(role)}</text></g>'
        for b, nm, cx, bg, st, tc, cls, role in agents
    )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 404" width="100%" role="img" aria-label="PhysGate — Turn AI into a Physicist">
  <defs>
    <linearGradient id="bgGrad" x1="0%" y1="0%" x2="100%" y2="100%"><stop offset="0%" stop-color="#080E1C"/><stop offset="55%" stop-color="#101B32"/><stop offset="100%" stop-color="#0B1324"/></linearGradient>
    <radialGradient id="heroGlow" cx="78%" cy="50%" r="42%"><stop offset="0%" stop-color="#38BDF8" stop-opacity="0.14"/><stop offset="100%" stop-color="#080E1C" stop-opacity="0"/></radialGradient>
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
  <rect x="2" y="2" width="1196" height="400" rx="22" fill="url(#bgGrad)" stroke="#243452" stroke-width="1.5"/>
  <rect x="4" y="4" width="1192" height="396" rx="20" fill="url(#hDots)"/>
  <rect x="4" y="4" width="1192" height="396" rx="20" fill="url(#heroGlow)"/>

  <g transform="translate(44, 44)">
    <rect x="0" y="0" width="540" height="28" rx="14" fill="#0F2038" stroke="#38BDF8" stroke-opacity="0.5"/>
    {render_icon("bolt", 10, 6, "#38BDF8", 16)}
    <text x="32" y="18.5" fill="#BAE6FD" font-family="{FONT_MONO}" font-size="11.2" font-weight="700">0ms INSTANT DROPDOWN (CLI &amp; DESKTOP)  ·  /physgate-* | $physgate-*</text>

    <text x="0" y="92" fill="url(#titleGrad)" font-family="{FONT_SANS}" font-size="54" font-weight="800" letter-spacing="-1">PhysGate</text>
    <text x="256" y="90" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="27" font-weight="700">— Turn AI into a Physicist</text>

    <text x="2" y="132" fill="#CBD5E1" font-family="{FONT_SANS}" font-size="14.5" font-weight="600">AI surfaces hidden physics; YOU rule &amp; SHA-256 lock tests BEFORE coding.</text>
    <text x="2" y="158" fill="#94A3B8" font-family="{FONT_SANS}" font-size="13.6" font-weight="500">Type /physgate -&gt; instant ↑/↓ + Enter picker · Zero-dep gate.py · Add 'c' for Confidential.</text>

    <g transform="translate(0, 184)">{pill_svg}</g>

    <g transform="translate(0, 258)">
      <rect x="0" y="0" width="688" height="36" rx="10" fill="#0E1A2E" stroke="#1E304D"/>
      {render_icon("shield", 12, 10, "#22C55E", 16)}
      <text x="35" y="22.5" fill="#CBD5E1" font-family="{FONT_SANS}" font-size="11.8" font-weight="600">gate.py SHA-256 Lock &amp; Blind Isolation  ·  STOP GATE 1–5  ·  Persisted Code-Read Table</text>
    </g>
  </g>

  <g transform="translate(756, 22)">
    <rect x="0" y="0" width="414" height="360" rx="20" fill="#0E172A" stroke="#2C4064" stroke-width="1.5"/>
    <text x="207" y="25" text-anchor="middle" fill="#93C5FD" font-family="{FONT_MONO}" font-size="11.2" font-weight="700" letter-spacing="0.6">DECOUPLED ROLES (3-FAMILY EXAMPLE)</text>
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
      {render_status_badge(True, 182, 20, 20)}
      <text x="209" y="35" fill="#86EFAC" font-family="{FONT_SANS}" font-size="14.2" font-weight="800">AI Physicist</text>
      <text x="184" y="61" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="11.3" font-weight="600">• Obeys SHA-256 locked tests</text>
      <text x="184" y="84" fill="#BAE6FD" font-family="{FONT_SANS}" font-size="11.1" font-weight="600">• Blank Examiner &amp; Gate 5 Read</text>
    </g>
  </g>
</svg>'''


def build_workflow_svg() -> str:
    top_title = "TYPE /physgate -> 0ms DROPDOWN  ·  /physgate-design  ·  /physgate-build  ·  /physgate-audit  ·  /physgate-packs"
    t2_rows = "".join(
        f'<rect x="0" y="{ry}" width="254" height="40" rx="9" fill="#152036" stroke="{st}" stroke-opacity="0.55"/>'
        f'{render_sprite(sp, 8, ry + 5, scale=2.5, anim_cls=cls)}'
        f'<text x="52" y="{ry + 24}" fill="#F8FAFC" font-family="{FONT_MONO}" font-size="10.3" font-weight="600">{lbl}</text>'
        f'{render_status_badge(True, 226, ry + 11, 18)}'
        for ry, st, sp, cls, lbl in [
            (0, "#38BDF8", "human", "wbob-1", "1. gate.py lock tests"),
            (48, "#D97757", "claude", "wbob-2", "2. Direct Solver Build"),
            (96, "#22C55E", "claude", "wbob-3", "3. gate.py verify &amp; pass"),
        ]
    )
    connectors = "".join(
        f'<g transform="translate({cx}, 222)"><line x1="-6" y1="0" x2="10" y2="0" stroke="{col}" stroke-width="2.2"/><circle cx="2" cy="0" r="4.5" fill="{col}" class="{cls}"/></g>'
        for cx, col, cls in [(314, "#38BDF8", "orb-1"), (620, "#A78BFA", "orb-2"), (926, "#22C55E", "orb-3")]
    )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1240 468" width="100%" role="img" aria-label="{escape(top_title)}">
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
  <rect x="2" y="2" width="1236" height="464" rx="22" fill="url(#wfBg)" stroke="#23324C" stroke-width="1.5"/>
  <text x="620" y="32" text-anchor="middle" fill="#93C5FD" font-family="{FONT_MONO}" font-size="12.0" font-weight="700" letter-spacing="0.4">{escape(top_title)}</text>

  <g transform="translate(22, 50)">
    <rect x="0" y="0" width="282" height="346" rx="18" fill="#101A2E" stroke="#38BDF8" stroke-opacity="0.6" stroke-width="1.5"/>
    <rect x="16" y="14" width="144" height="22" rx="11" fill="#0C2D48" stroke="#38BDF8" stroke-opacity="0.7"/>
    <text x="88" y="29" text-anchor="middle" fill="#7DD3FC" font-family="{FONT_MONO}" font-size="10.4" font-weight="800">/physgate-design</text>
    <text x="266" y="29" text-anchor="end" fill="#64748B" font-family="{FONT_MONO}" font-size="10.2" font-weight="700">STG 1-2</text>
    <text x="16" y="58" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="16.4" font-weight="800">Align Physics First</text>
    <rect x="14" y="72" width="254" height="58" rx="10" fill="#16243E" stroke="#38BDF8" stroke-opacity="0.45"/>
    <text x="24" y="92" fill="#BAE6FD" font-family="{FONT_SANS}" font-size="12" font-weight="700">Q1 · Q2 · Q3... (AI Surfaces, You Rule)</text>
    <text x="24" y="114" fill="#FDE68A" font-family="{FONT_SANS}" font-size="11.2" font-weight="600">Technical + Plain (+ Subfield Packs)</text>
    {render_sprite("human", 26, 144, scale=4.3, anim_cls="wbob-1")}
    <text x="58" y="210" text-anchor="middle" fill="#93C5FD" font-family="{FONT_SANS}" font-size="11" font-weight="700">Researcher</text>
    <path d="M 106 168 L 166 168" stroke="#38BDF8" stroke-width="2" stroke-dasharray="4 3"/>
    <text x="136" y="160" text-anchor="middle" fill="#7DD3FC" font-family="{FONT_MONO}" font-size="10.5" font-weight="700">Q1..Qn</text>
    {render_brand_icon("claude", 176, 138, 18, "w")}
    <text x="200" y="151" fill="#FDBA74" font-family="{FONT_SANS}" font-size="12" font-weight="800">Claude</text>
    {render_sprite("claude", 184, 156, scale=4.1, anim_cls="wbob-2")}
    <rect x="14" y="222" width="254" height="110" rx="11" fill="#0B1424" stroke="#22C55E" stroke-opacity="0.45"/>
    {render_status_badge(True, 24, 232, 16)}<text x="47" y="244" fill="#DCFCE7" font-family="{FONT_SANS}" font-size="11.2" font-weight="600">Stage 1: Open Q&amp;A (GATE 1)</text>
    {render_status_badge(True, 24, 264, 16)}<text x="47" y="276" fill="#DCFCE7" font-family="{FONT_SANS}" font-size="11.2" font-weight="600">Stage 2: Dual Design (GATE 2)</text>
    {render_status_badge(True, 24, 296, 16)}<text x="47" y="308" fill="#86EFAC" font-family="{FONT_SANS}" font-size="11.2" font-weight="700">Output: DESIGN.md</text>
  </g>

  {connectors}

  <g transform="translate(328, 50)">
    <rect x="0" y="0" width="282" height="346" rx="18" fill="#101A2E" stroke="#F97316" stroke-opacity="0.6" stroke-width="1.5"/>
    <rect x="16" y="14" width="136" height="22" rx="11" fill="#331A0C" stroke="#F97316" stroke-opacity="0.7"/>
    <text x="84" y="29" text-anchor="middle" fill="#FDBA74" font-family="{FONT_MONO}" font-size="10.4" font-weight="800">/physgate-build</text>
    <text x="266" y="29" text-anchor="end" fill="#64748B" font-family="{FONT_MONO}" font-size="10.2" font-weight="700">STG 3-4</text>
    <text x="16" y="58" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="16.4" font-weight="800">Lock Tests &amp; Build</text>
    <rect x="14" y="72" width="254" height="50" rx="10" fill="#1F1926" stroke="#D97757" stroke-opacity="0.6"/>
    {render_brand_icon("claude", 24, 83, 24, "w")}
    <text x="56" y="96" fill="#FDBA74" font-family="{FONT_SANS}" font-size="12.5" font-weight="800">Zero-Ceremony Build</text>
    <text x="56" y="113" fill="#CBD5E1" font-family="{FONT_MONO}" font-size="10.0">gate.py SHA-256 Lock</text>
    {render_sprite("claude", 216, 76, scale=3.2, anim_cls="wbob-1")}
    <text x="141" y="143" text-anchor="middle" fill="#FDE68A" font-family="{FONT_SANS}" font-size="11.4" font-weight="700">Lock Tests BEFORE Solver Code</text>
    <g transform="translate(14, 152)">{t2_rows}</g>
    <rect x="14" y="298" width="254" height="34" rx="9" fill="#0A2619" stroke="#22C55E" stroke-opacity="0.55"/>
    {render_status_badge(True, 24, 306, 18)}<text x="50" y="319.5" fill="#86EFAC" font-family="{FONT_SANS}" font-size="11.8" font-weight="700">Output: SPEC + Tests + Solver</text>
  </g>

  <g transform="translate(634, 50)">
    <rect x="0" y="0" width="282" height="346" rx="18" fill="#101A2E" stroke="#A78BFA" stroke-opacity="0.65" stroke-width="1.5"/>
    <rect x="16" y="14" width="136" height="22" rx="11" fill="#231642" stroke="#A78BFA" stroke-opacity="0.7"/>
    <text x="84" y="29" text-anchor="middle" fill="#DDD6FE" font-family="{FONT_MONO}" font-size="10.4" font-weight="800">/physgate-audit</text>
    <text x="266" y="29" text-anchor="end" fill="#64748B" font-family="{FONT_MONO}" font-size="10.2" font-weight="700">STG 5-7</text>
    <text x="16" y="58" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="16.4" font-weight="800">Break &amp; Sign Off</text>
    <rect x="14" y="72" width="254" height="38" rx="9" fill="#2A1219" stroke="#EF4444" stroke-opacity="0.65" stroke-dasharray="4 3"/>
    {render_status_badge(False, 23, 82, 18)}{render_brand_icon("claude", 47, 81, 20, "w")}
    <text x="74" y="95.5" fill="#FECACA" font-family="{FONT_SANS}" font-size="12" font-weight="700">Solvers Never Write Exam</text>
    <rect x="14" y="120" width="254" height="120" rx="11" fill="#141F36" stroke="#60A5FA" stroke-opacity="0.45"/>
    <g transform="translate(20, 128)">{render_brand_icon("gemini", 8, 0, 19, "w")}<text x="32" y="14.5" fill="#93C5FD" font-family="{FONT_SANS}" font-size="11.2" font-weight="800">Gemini</text>{render_sprite("gemini", 10, 25, scale=3.8, anim_cls="wbob-2")}</g>
    <g transform="translate(102, 128)">{render_brand_icon("codex", 8, 0, 19, "w")}<text x="32" y="14.5" fill="#6EE7B7" font-family="{FONT_SANS}" font-size="11.2" font-weight="800">Codex</text>{render_sprite("codex", 10, 25, scale=3.8, anim_cls="wbob-3")}</g>
    <line x1="184" y1="128" x2="184" y2="210" stroke="#334155" stroke-dasharray="3 3"/>
    <g transform="translate(190, 126)"><text x="36" y="11" text-anchor="middle" fill="#DDD6FE" font-family="{FONT_SANS}" font-size="9.6" font-weight="700">Blank</text><text x="36" y="22.5" text-anchor="middle" fill="#FDE68A" font-family="{FONT_SANS}" font-size="9.6" font-weight="700">Examiner</text>{render_sprite("clerk", 11, 28, scale=3.3, anim_cls="wbob-1")}</g>
    <text x="141" y="230" text-anchor="middle" fill="#CBD5E1" font-family="{FONT_SANS}" font-size="10.5" font-weight="600">[1] Blank Agent  |  [2] Parallel Multi-Family</text>
    <rect x="14" y="252" width="254" height="80" rx="10" fill="#0B1424" stroke="#F59E0B" stroke-opacity="0.5"/>
    {render_status_badge(True, 22, 263, 18)}
    <text x="46" y="274" fill="#FDE68A" font-family="{FONT_SANS}" font-size="10.8" font-weight="700">Stg 5: Mutants + Exam (GATE 4 if 'c')</text>
    <text x="46" y="292" fill="#FDE68A" font-family="{FONT_SANS}" font-size="10.8" font-weight="700">Stg 6 Ask Re-Audit -&gt; STOP GATE 5</text>
    <text x="46" y="316" fill="#86EFAC" font-family="{FONT_MONO}" font-size="10.2" font-weight="700">Output: AUDIT_REPORT.md</text>
  </g>

  <g transform="translate(940, 50)">
    <rect x="0" y="0" width="278" height="346" rx="18" fill="#101A2E" stroke="#22C55E" stroke-opacity="0.65" stroke-width="1.5"/>
    <rect x="16" y="14" width="136" height="22" rx="11" fill="#0A2E1D" stroke="#22C55E" stroke-opacity="0.7"/>
    <text x="84" y="29" text-anchor="middle" fill="#86EFAC" font-family="{FONT_MONO}" font-size="10.4" font-weight="800">/physgate-packs</text>
    <text x="262" y="29" text-anchor="end" fill="#64748B" font-family="{FONT_MONO}" font-size="10.2" font-weight="700">PORTABLE</text>
    <text x="16" y="58" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="16.4" font-weight="800">Subfield Packs</text>
    <rect x="14" y="72" width="250" height="108" rx="11" fill="#0D221E" stroke="#22C55E" stroke-opacity="0.45"/>
    {render_brand_icon("claude", 28, 80, 18, "w")}{render_brand_icon("gemini", 92, 80, 18, "w")}{render_brand_icon("codex", 156, 80, 18, "w")}
    {render_sprite("claude", 18, 106, scale=3.4, anim_cls="wbob-4")}{render_sprite("gemini", 82, 106, scale=3.4, anim_cls="wbob-4")}
    {render_sprite("codex", 146, 106, scale=3.4, anim_cls="wbob-4")}{render_sprite("human", 206, 104, scale=3.4, anim_cls="wbob-4")}
    <rect x="14" y="192" width="250" height="42" rx="9" fill="#132238" stroke="#334155"/>
    {render_status_badge(True, 24, 204, 18)}<text x="49" y="217.5" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="11.4" font-weight="600">Eq X-Ray -&gt; EQUATION_CHECK.md</text>
    <rect x="14" y="242" width="250" height="42" rx="9" fill="#132238" stroke="#334155"/>
    {render_status_badge(True, 24, 254, 18)}<text x="49" y="267.5" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="11.4" font-weight="600">Atmosphere + Custom .pack.md</text>
    <rect x="14" y="294" width="250" height="38" rx="9" fill="#0A2819" stroke="#22C55E" stroke-opacity="0.75"/>
    {render_status_badge(True, 24, 304, 18)}<text x="49" y="317.5" fill="#86EFAC" font-family="{FONT_SANS}" font-size="11.5" font-weight="800">Keep Local OR Share via PR</text>
  </g>

  <g transform="translate(22, 412)">
    <rect x="0" y="0" width="1196" height="38" rx="11" fill="#0C2238" stroke="#38BDF8" stroke-opacity="0.65"/>
    {render_icon("bolt", 16, 11, "#38BDF8", 16)}
    <text x="42" y="23.5" fill="#BAE6FD" font-family="{FONT_MONO}" font-size="11.4" font-weight="700">TYPE /physgate -&gt; 0ms DROPDOWN (↑/↓ + Enter):  /physgate-design | /physgate-build | /physgate-audit | /physgate-packs  (add 'c' for Confidential)</text>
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
    bullets: tuple[str, str, str],
    gate: str,
    accent: str,
    pill_bg: str,
    pill_tc: str,
    icon_kind: str,
) -> str:
    return (
        f'<g transform="translate({x}, {y})">'
        f'<rect x="0" y="0" width="{w}" height="{h}" rx="15" fill="#0F1B31" stroke="{accent}" stroke-opacity="0.68" stroke-width="1.6"/>'
        f'<rect x="0" y="0" width="{w}" height="4" rx="2" fill="{accent}" opacity="0.85"/>'
        f'<circle cx="26" cy="28" r="13" fill="{pill_bg}" stroke="{accent}" stroke-width="1.4"/>'
        f'<text x="26" y="32" text-anchor="middle" fill="{pill_tc}" font-family="{FONT_MONO}" font-size="10.2" font-weight="800">{escape(step_num)}</text>'
        f'<rect x="46" y="17" width="128" height="22" rx="11" fill="{pill_bg}" stroke="{accent}" stroke-opacity="0.55"/>'
        f'<text x="110" y="31.5" text-anchor="middle" fill="{pill_tc}" font-family="{FONT_MONO}" font-size="10.0" font-weight="800">{escape(cmd)}</text>'
        f'<text x="{w - 14}" y="31.5" text-anchor="end" fill="{pill_tc}" font-family="{FONT_MONO}" font-size="10.5" font-weight="700">{escape(doc)}</text>'
        f'{render_icon(icon_kind, 16, 51, accent, 17)}'
        f'<text x="40" y="65" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="16.2" font-weight="800">{escape(title)}</text>'
        f'<text x="16" y="90" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="12.5" font-weight="500">• {escape(bullets[0])}</text>'
        f'<text x="16" y="111" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="12.5" font-weight="500">• {escape(bullets[1])}</text>'
        f'<text x="16" y="132" fill="#CBD5E1" font-family="{FONT_SANS}" font-size="12.4" font-weight="500">• {escape(bullets[2])}</text>'
        f'<rect x="14" y="{h - 36}" width="{w - 28}" height="26" rx="8" fill="#2A1219" stroke="#EF4444" stroke-opacity="0.8"/>'
        f'<circle cx="27" cy="{h - 23}" r="4.5" fill="#EF4444"/>'
        f'<text x="38" y="{h - 19}" fill="#FECACA" font-family="{FONT_SANS}" font-size="11.3" font-weight="700">{escape(gate)}</text></g>'
    )


def build_protocol_flowchart_svg() -> str:
    """Publication-grade 1280x1020 visual blueprint: zero border overlaps, role icons & Stage 5 sub-pipeline."""
    markers = "".join(
        f'<marker id="{mid}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7.5" markerHeight="7.5" orient="auto-start-reverse"><path d="M 1 1.5 L 8.5 5 L 1 8.5 z" fill="{col}"/></marker>'
        for mid, col in [
            ("arrSky", "#38BDF8"), ("arrBlue", "#60A5FA"), ("arrIndigo", "#818CF8"), ("arrOrange", "#F97316"),
            ("arrPurple", "#A78BFA"), ("arrTeal", "#14B8A6"), ("arrGreen", "#22C55E"), ("arrAmber", "#F59E0B"),
        ]
    )
    legends = "".join(
        f'<rect x="{lx}" y="{ly}" width="{lw}" height="26" rx="13" fill="{bg}" stroke="{st}" stroke-opacity="0.6"{dash}/>'
        f'{render_icon(ic, lx + 9, ly + 5, st, 15)}'
        f'<text x="{lx + 30}" y="{ly + 17}" fill="{tc}" font-family="{FONT_SANS}" font-size="11.2" font-weight="700">{escape(lbl)}</text>'
        for lx, ly, lw, bg, st, tc, dash, ic, lbl in [
            (0, 0, 232, "#2A1219", "#EF4444", "#FECACA", "", "user", "STOP GATE (Human Rules)"),
            (242, 0, 236, "#0F1E36", "#38BDF8", "#BAE6FD", "", "shield", "gate.py Mechanical Check"),
            (0, 34, 232, "#1A1536", "#A78BFA", "#DDD6FE", ' stroke-dasharray="4 3"', "lock", "Isolated Temp ($STAGE_DIR)"),
            (242, 34, 236, "#0A281A", "#22C55E", "#86EFAC", "", "cube", "Saved Deliverable Files"),
        ]
    )

    row1_cards = (
        _pf_step_card(
            44, 166, 366, 184, "1-2", "/physgate-design", "DESIGN.md", "Align Physics First",
            ("Open Tech + Plain Q&A (+ Domain Packs)", "Pin down units, coordinate weights & BCs", "Write zero solver or test code here"),
            "STOP GATE 1 & 2 — Human approves DESIGN.md", "#38BDF8", "#0C2D48", "#7DD3FC", "user"
        )
        + _pf_step_card(
            457, 166, 366, 184, "3a", "/physgate-build", "SPEC.md", "Define Physics Laws",
            ("Bounds, conservation & analytical limits", "Nudge-input signs (+ matching Pack)", "Optional private off-AI holdout tests"),
            "STOP GATE 3a — Human rules conditions", "#60A5FA", "#112449", "#93C5FD", "shield"
        )
        + _pf_step_card(
            870, 166, 366, 184, "3b", "/physgate-build", "SHA-256 Lock", "Lock Tests BEFORE Code",
            ("Human writes OR audits tests line by line", "gate.py lock freezes SHA-256 (0 solver yet)", "AI forbidden to alter locked test bytes"),
            "STOP GATE 3b — Tests frozen before coding", "#818CF8", "#1B1D4A", "#C7D2FE", "lock"
        )
    )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 1048" width="100%" role="img" aria-label="PhysGate v0.7.2 End-to-End 7-Stage Protocol Flowchart">
  <defs>
    <linearGradient id="pfBg" x1="0%" y1="0%" x2="100%" y2="100%"><stop offset="0%" stop-color="#060B16"/><stop offset="55%" stop-color="#0C1426"/><stop offset="100%" stop-color="#101C34"/></linearGradient>
    <linearGradient id="pfHeaderLine" x1="0%" y1="0%" x2="100%" y2="0%"><stop offset="0%" stop-color="#38BDF8" stop-opacity="0.8"/><stop offset="50%" stop-color="#A78BFA" stop-opacity="0.8"/><stop offset="100%" stop-color="#22C55E" stop-opacity="0.8"/></linearGradient>
    <linearGradient id="pfDoneGrad" x1="0%" y1="0%" x2="100%" y2="0%"><stop offset="0%" stop-color="#0A2E1D"/><stop offset="100%" stop-color="#14532D"/></linearGradient>
    <pattern id="pfDots" width="28" height="28" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1.1" fill="#64748B" opacity="0.16"/></pattern>
    {markers}
  </defs>

  <rect x="2" y="2" width="1276" height="1044" rx="24" fill="url(#pfBg)" stroke="#243554" stroke-width="1.6"/>
  <rect x="4" y="4" width="1272" height="1040" rx="22" fill="url(#pfDots)"/>

  <!-- ==================== HEADER ==================== -->
  <rect x="36" y="18" width="446" height="24" rx="12" fill="#0C243D" stroke="#38BDF8" stroke-opacity="0.6"/>
  {render_icon("bolt", 46, 22, "#38BDF8", 15)}
  <text x="266" y="34" text-anchor="middle" fill="#7DD3FC" font-family="{FONT_MONO}" font-size="10.6" font-weight="700" letter-spacing="0.2">PHYSGATE v0.7.2  ·  0ms /physgate-* DROPDOWN + gate.py</text>
  <text x="36" y="72" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="24.5" font-weight="800">How PhysGate Prevents Silent Physics Bugs</text>
  <text x="36" y="94" fill="#94A3B8" font-family="{FONT_SANS}" font-size="12.4" font-weight="600">Type /physgate -&gt; 0ms arrow-key dropdown (CLI &amp; Desktop)  ·  Add 'c' for Confidential Mode</text>

  <g transform="translate(766, 22)">{legends}</g>
  <line x1="36" y1="108" x2="1244" y2="108" stroke="url(#pfHeaderLine)" stroke-width="1.6"/>

  <!-- ==================== ROW 1: PRE-CODE CONTRACT ==================== -->
  <rect x="26" y="122" width="1228" height="246" rx="18" fill="#0A1324" fill-opacity="0.92" stroke="#38BDF8" stroke-opacity="0.35" stroke-width="1.4"/>
  <rect x="44" y="134" width="388" height="22" rx="11" fill="#0C243D" stroke="#38BDF8" stroke-opacity="0.55"/>
  <text x="238" y="149" text-anchor="middle" fill="#7DD3FC" font-family="{FONT_MONO}" font-size="10.8" font-weight="800">PHASE 1 · PRE-CODE PHYSICS CONTRACT (STAGES 1-3)</text>
  <text x="1236" y="149" text-anchor="end" fill="#FDE68A" font-family="{FONT_SANS}" font-size="12.0" font-weight="700">Iron Rule: ZERO solver implementation before human locks tests/test_physics.py</text>
  {row1_cards}
  <line x1="412" y1="258" x2="451" y2="258" stroke="#38BDF8" stroke-width="2.6" marker-end="url(#arrSky)"/>
  <line x1="825" y1="258" x2="864" y2="258" stroke="#60A5FA" stroke-width="2.6" marker-end="url(#arrBlue)"/>

  <!-- ==================== ROW 2: DIRECT BUILD & DECOUPLED BREAKER ==================== -->
  <rect x="26" y="422" width="1228" height="292" rx="18" fill="#0A1324" fill-opacity="0.92" stroke="#A78BFA" stroke-opacity="0.4" stroke-width="1.4"/>
  <rect x="160" y="434" width="460" height="22" rx="11" fill="#221740" stroke="#A78BFA" stroke-opacity="0.6"/>
  <text x="390" y="449" text-anchor="middle" fill="#DDD6FE" font-family="{FONT_MONO}" font-size="10.8" font-weight="800">PHASE 2 · DIRECT BUILD &amp; DECOUPLED BREAKER (STAGES 4-5)</text>
  <text x="1236" y="449" text-anchor="end" fill="#FECACA" font-family="{FONT_SANS}" font-size="12.0" font-weight="700">Iron Rule: Solver-writers NEVER author exam cases or summarize their own audit</text>

  <!-- Stage 4: Direct Build -->
  <g transform="translate(44, 466)">
    <rect x="0" y="0" width="322" height="232" rx="15" fill="#0F1B31" stroke="#F97316" stroke-opacity="0.72" stroke-width="1.6"/>
    <rect x="0" y="0" width="322" height="4" rx="2" fill="#F97316" opacity="0.9"/>
    <circle cx="26" cy="28" r="13" fill="#331A0C" stroke="#F97316" stroke-width="1.4"/>
    <text x="26" y="32" text-anchor="middle" fill="#FDBA74" font-family="{FONT_MONO}" font-size="10.6" font-weight="800">4</text>
    <rect x="46" y="17" width="122" height="22" rx="11" fill="#331A0C" stroke="#F97316" stroke-opacity="0.6"/>
    <text x="107" y="31.5" text-anchor="middle" fill="#FDBA74" font-family="{FONT_MONO}" font-size="10.0" font-weight="800">/physgate-build</text>
    <text x="308" y="31.5" text-anchor="end" fill="#FDBA74" font-family="{FONT_MONO}" font-size="10.2" font-weight="700">gate.py verify</text>

    {render_icon("shield", 16, 54, "#F97316", 17)}
    <text x="40" y="68" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="16.2" font-weight="800">Direct Concise Build</text>
    <text x="16" y="96" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="12.4">• Single readable solver (no bloat)</text>
    <text x="16" y="119" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="12.4">• gate.py verify proves 0 test tamper</text>
    <text x="16" y="142" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="12.4">• Fresh pytest pass on live solver</text>
    <text x="16" y="165" fill="#FDE68A" font-family="{FONT_SANS}" font-size="12.0" font-weight="600">• Flaw found? Ask human to roll back</text>

    <rect x="14" y="192" width="294" height="26" rx="8" fill="#0A2619" stroke="#22C55E" stroke-opacity="0.65"/>
    {render_status_badge(True, 22, 196, 18)}
    <text x="47" y="209.5" fill="#86EFAC" font-family="{FONT_SANS}" font-size="11.4" font-weight="700">SPEC.md + Locked Tests + Solver</text>
  </g>

  <line x1="368" y1="582" x2="404" y2="582" stroke="#F97316" stroke-width="2.6" marker-end="url(#arrOrange)"/>

  <!-- Stage 5: Decoupled Breaker with Visual Sub-Pipeline + Prominent STOP GATE 4 Bar -->
  <g transform="translate(410, 466)">
    <rect x="0" y="0" width="826" height="232" rx="15" fill="#12162E" stroke="#A78BFA" stroke-opacity="0.92" stroke-width="2" stroke-dasharray="7 4"/>
    <circle cx="26" cy="24" r="12" fill="#27194A" stroke="#A78BFA" stroke-width="1.4"/>
    <text x="26" y="28" text-anchor="middle" fill="#DDD6FE" font-family="{FONT_MONO}" font-size="10.4" font-weight="800">5</text>
    <rect x="44" y="13" width="128" height="22" rx="11" fill="#27194A" stroke="#A78BFA" stroke-opacity="0.75"/>
    <text x="108" y="27.5" text-anchor="middle" fill="#DDD6FE" font-family="{FONT_MONO}" font-size="10.0" font-weight="800">/physgate-audit</text>
    <text x="184" y="27.5" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="14.2" font-weight="800">Decoupled Empirical Breaker</text>
    <text x="812" y="27.5" text-anchor="end" fill="#C4B5FD" font-family="{FONT_MONO}" font-size="10.4" font-weight="700">Isolated Temp Copy: gate.py stage ($STAGE_DIR)</text>

    <!-- Engine [1] Default -->
    <rect x="16" y="44" width="320" height="142" rx="12" fill="#14213B" stroke="#38BDF8" stroke-opacity="0.62" stroke-width="1.3"/>
    <text x="28" y="65" fill="#7DD3FC" font-family="{FONT_SANS}" font-size="13.0" font-weight="800">Engine [1] · Default (0 CLI Setup)</text>
    <text x="28" y="85" fill="#BAE6FD" font-family="{FONT_SANS}" font-size="11.6" font-weight="600">Host Blank Sub-Agent (0 Main AI history)</text>
    <text x="28" y="107" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="11.6">① Inject solver mutants -&gt; test alarm check</text>
    <text x="28" y="126" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="11.6">② Author tricky exam -&gt; check invariants</text>
    <rect x="26" y="148" width="300" height="26" rx="7" fill="#0B162B" stroke="#38BDF8" stroke-opacity="0.45"/>
    <text x="176" y="165" text-anchor="middle" fill="#93C5FD" font-family="{FONT_MONO}" font-size="10.2" font-weight="700">Writes AUDIT_REPORT.md verbatim</text>

    <!-- Engine [2] Visual 2-Stage Pipeline (5a -> 5b) -->
    <rect x="350" y="44" width="460" height="142" rx="12" fill="#1C1936" stroke="#F59E0B" stroke-opacity="0.68" stroke-width="1.3"/>
    <text x="364" y="65" fill="#FDE68A" font-family="{FONT_SANS}" font-size="13.0" font-weight="800">Engine [2] · Parallel Multi-Family + Blank Examiner</text>

    <!-- 5a Box -->
    <rect x="362" y="75" width="200" height="100" rx="9" fill="#131F38" stroke="#60A5FA" stroke-opacity="0.65"/>
    {render_icon("bolt", 371, 82, "#60A5FA", 14)}
    <text x="389" y="93" fill="#93C5FD" font-family="{FONT_MONO}" font-size="10.4" font-weight="800">5a · PARALLEL BLIND</text>
    <text x="372" y="112" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="11.2">Other families code ref_i</text>
    {render_icon("lock", 371, 119, "#FCA5A5", 13)}
    <text x="388" y="130" fill="#FCA5A5" font-family="{FONT_SANS}" font-size="11.0" font-weight="700">gate.py blocks solver.py</text>
    <text x="372" y="148" fill="#CBD5E1" font-family="{FONT_SANS}" font-size="11.0">Sees SPEC + tests ONLY</text>
    <text x="372" y="165" fill="#93C5FD" font-family="{FONT_MONO}" font-size="9.8" font-weight="700">(Zero exam authoring!)</text>

    <line x1="564" y1="125" x2="588" y2="125" stroke="#F59E0B" stroke-width="2.2" marker-end="url(#arrAmber)"/>

    <!-- 5b Box -->
    <rect x="594" y="75" width="204" height="100" rx="9" fill="#1C1536" stroke="#A78BFA" stroke-opacity="0.72"/>
    {render_icon("shield", 603, 82, "#A78BFA", 14)}
    <text x="621" y="93" fill="#DDD6FE" font-family="{FONT_MONO}" font-size="10.4" font-weight="800">5b · NEUTRAL EXAM</text>
    <text x="604" y="112" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="11.2">Distinct CLI / blank agent</text>
    <text x="604" y="130" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="11.2">Mutants + tricky exam</text>
    <text x="604" y="148" fill="#FDE68A" font-family="{FONT_SANS}" font-size="11.0" font-weight="700">Head-to-head solver vs ref_i</text>
    <text x="604" y="165" fill="#86EFAC" font-family="{FONT_MONO}" font-size="9.8" font-weight="700">Verbatim AUDIT_REPORT.md</text>

    <!-- Prominent Red STOP GATE 4 Bar (Matches STOP GATE 1-3b & STOP GATE 5!) -->
    <rect x="16" y="194" width="794" height="27" rx="8" fill="#2A1219" stroke="#EF4444" stroke-opacity="0.88" stroke-width="1.3"/>
    <circle cx="30" cy="207.5" r="4.8" fill="#EF4444"/>
    <text x="42" y="211.5" fill="#FECACA" font-family="{FONT_SANS}" font-size="11.1" font-weight="800">STOP GATE 4 (Confidential 'c' + External CLI) — Human approves staged SHA-256 files &amp; sandbox before dispatch</text>
  </g>

  <!-- ==================== ROW 3: CLOSURE & PORTABLE PACKS ==================== -->
  <rect x="26" y="778" width="1228" height="248" rx="18" fill="#091620" fill-opacity="0.94" stroke="#22C55E" stroke-opacity="0.42" stroke-width="1.4"/>
  <rect x="457" y="790" width="386" height="22" rx="11" fill="#0A2E1D" stroke="#22C55E" stroke-opacity="0.6"/>
  <text x="650" y="805" text-anchor="middle" fill="#86EFAC" font-family="{FONT_MONO}" font-size="10.4" font-weight="800">PHASE 3 · CLOSURE (STAGES 6-7) &amp; PORTABLE PACKS</text>
  <text x="1236" y="805" text-anchor="end" fill="#94A3B8" font-family="{FONT_SANS}" font-size="11.2" font-weight="600">All rollbacks &amp; re-audits ask human first</text>

  <!-- ==================== DEDICATED CORRIDORS (TOP Z-ORDER, CARD-TO-CARD, ZERO OVERLAP) ==================== -->
  <!-- Corridor 1 -> 2: Stage 3b -> Stage 4 -->
  <path d="M 1053 350 L 1053 390 Q 1053 395 1048 395 L 125 395 Q 120 395 120 400 L 120 462" fill="none" stroke="#818CF8" stroke-width="2.5" marker-end="url(#arrIndigo)"/>
  <rect x="424" y="381" width="432" height="28" rx="14" fill="#161D3D" stroke="#818CF8" stroke-opacity="0.85" stroke-width="1.3"/>
  {render_icon("lock", 438, 387, "#C7D2FE", 15)}
  <text x="648" y="399.5" text-anchor="middle" fill="#E0E7FF" font-family="{FONT_MONO}" font-size="11.0" font-weight="700">Locked tests/test_physics.py (SHA-256)  --&gt;  Coding Begins</text>

  <!-- Corridor 2 -> 3 Forward Teal Rail: Stage 5 -> Stage 6 -->
  <path d="M 990 698 L 990 742 Q 990 747 985 747 L 125 747 Q 120 747 120 752 L 120 818" fill="none" stroke="#14B8A6" stroke-width="2.5" marker-end="url(#arrTeal)"/>
  <rect x="650" y="733" width="320" height="26" rx="13" fill="#0D262B" stroke="#14B8A6" stroke-opacity="0.85" stroke-width="1.2"/>
  <text x="810" y="750" text-anchor="middle" fill="#99F6E4" font-family="{FONT_MONO}" font-size="10.6" font-weight="700">Verbatim AUDIT_REPORT.md --&gt; Stage 6</text>

  <!-- Corridor 3 -> 2 Optional Amber Return Loop: Stage 6 -> Stage 5 -->
  <path d="M 380 822 L 380 752 Q 380 747 385 747 L 499 747 Q 504 747 504 742 L 504 702" fill="none" stroke="#060B16" stroke-width="7"/>
  <path d="M 380 822 L 380 752 Q 380 747 385 747 L 499 747 Q 504 747 504 742 L 504 702" fill="none" stroke="#F59E0B" stroke-width="2.3" stroke-dasharray="5 4" marker-end="url(#arrAmber)"/>
  <rect x="308" y="733" width="286" height="26" rx="13" fill="#261A0E" stroke="#F59E0B" stroke-opacity="0.9" stroke-width="1.2"/>
  <text x="451" y="750" text-anchor="middle" fill="#FDE68A" font-family="{FONT_MONO}" font-size="10.2" font-weight="700">Ask Human: Re-Audit Stg 5? (If Yes)</text>

  <!-- Stage 6 -->
  <g transform="translate(44, 822)">
    <rect x="0" y="0" width="366" height="152" rx="15" fill="#0F1F2E" stroke="#14B8A6" stroke-opacity="0.7" stroke-width="1.6"/>
    <rect x="0" y="0" width="366" height="4" rx="2" fill="#14B8A6" opacity="0.9"/>
    <circle cx="26" cy="28" r="13" fill="#0D2E30" stroke="#14B8A6" stroke-width="1.4"/>
    <text x="26" y="32" text-anchor="middle" fill="#5EEAD4" font-family="{FONT_MONO}" font-size="10.6" font-weight="800">6</text>
    <rect x="46" y="17" width="128" height="22" rx="11" fill="#0D2E30" stroke="#14B8A6" stroke-opacity="0.6"/>
    <text x="110" y="31.5" text-anchor="middle" fill="#5EEAD4" font-family="{FONT_MONO}" font-size="10.0" font-weight="800">/physgate-audit</text>
    <text x="352" y="31.5" text-anchor="end" fill="#5EEAD4" font-family="{FONT_MONO}" font-size="10.3" font-weight="700">Fix &amp; Ruling</text>
    <text x="16" y="64" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="16.0" font-weight="800">Fix &amp; Ask Human: Re-Audit?</text>
    <text x="16" y="89" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="12.3">• Pin gaps in test_adversarial_cases.py</text>
    <text x="16" y="110" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="12.3">• Ask: [1] Pass to Stg 7  or  [2] Re-audit Stg 5</text>
    <text x="16" y="131" fill="#FDE68A" font-family="{FONT_SANS}" font-size="12.1" font-weight="600">• Or [3] Roll back to /physgate-build / design</text>
  </g>

  <line x1="412" y1="898" x2="451" y2="898" stroke="#14B8A6" stroke-width="2.6" marker-end="url(#arrTeal)"/>

  <!-- Stage 7 STOP GATE 5 -->
  <g transform="translate(457, 822)">
    <rect x="0" y="0" width="366" height="152" rx="15" fill="#1B1522" stroke="#F59E0B" stroke-opacity="0.82" stroke-width="1.7"/>
    <rect x="0" y="0" width="366" height="4" rx="2" fill="#EF4444" opacity="0.95"/>
    <circle cx="26" cy="28" r="13" fill="#3A151D" stroke="#EF4444" stroke-width="1.4"/>
    <text x="26" y="32" text-anchor="middle" fill="#FECACA" font-family="{FONT_MONO}" font-size="10.6" font-weight="800">7</text>
    <rect x="46" y="17" width="114" height="22" rx="11" fill="#3A151D" stroke="#EF4444" stroke-opacity="0.8"/>
    <text x="103" y="31.5" text-anchor="middle" fill="#FECACA" font-family="{FONT_MONO}" font-size="10.0" font-weight="800">STOP GATE 5</text>
    <text x="352" y="31.5" text-anchor="end" fill="#FDE68A" font-family="{FONT_MONO}" font-size="10.3" font-weight="700">Human Closure</text>
    {render_icon("eye", 16, 50, "#F59E0B", 17)}
    <text x="40" y="64" fill="#FEF3C7" font-family="{FONT_SANS}" font-size="16.0" font-weight="800">You Read Code &amp; Holdouts</text>
    <text x="16" y="89" fill="#FDE68A" font-family="{FONT_SANS}" font-size="12.2" font-weight="600">• Persist Eq-&gt;file:line &amp; 6-col library table</text>
    <text x="16" y="110" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="12.2">• Run private .physgate_local/holdout/ off-AI</text>
    <text x="16" y="131" fill="#CBD5E1" font-family="{FONT_SANS}" font-size="12.1">• "Tests passed" alone NEVER closes audit</text>
  </g>

  <line x1="825" y1="898" x2="864" y2="898" stroke="#22C55E" stroke-width="2.6" marker-end="url(#arrGreen)"/>

  <!-- Closed + Portable Packs -->
  <g transform="translate(870, 822)">
    <rect x="0" y="0" width="366" height="152" rx="15" fill="#0B2118" stroke="#22C55E" stroke-opacity="0.85" stroke-width="1.8"/>
    <rect x="0" y="0" width="366" height="4" rx="2" fill="#22C55E" opacity="0.95"/>
    {render_icon("cube", 15, 19, "#86EFAC", 17)}
    <rect x="38" y="17" width="136" height="22" rx="11" fill="#14532D" stroke="#22C55E" stroke-opacity="0.8"/>
    <text x="106" y="31.5" text-anchor="middle" fill="#86EFAC" font-family="{FONT_MONO}" font-size="10.0" font-weight="800">/physgate-packs</text>
    <text x="352" y="31.5" text-anchor="end" fill="#86EFAC" font-family="{FONT_MONO}" font-size="10.3" font-weight="700">Local or PR</text>

    <rect x="14" y="47" width="338" height="27" rx="8" fill="url(#pfDoneGrad)" stroke="#22C55E" stroke-opacity="0.9"/>
    {render_status_badge(True, 22, 51.5, 18)}
    <text x="47" y="65" fill="#DCFCE7" font-family="{FONT_SANS}" font-size="11.2" font-weight="800">Audit Signed &amp; Persisted in AUDIT_REPORT.md</text>

    <text x="16" y="95" fill="#86EFAC" font-family="{FONT_SANS}" font-size="12.4" font-weight="800">Portable Subfield Packs (Run Anytime):</text>
    <text x="16" y="116" fill="#DCFCE7" font-family="{FONT_SANS}" font-size="11.8">• Shipped: equation-xray &amp; atmospheric-physics</text>
    <text x="16" y="136" fill="#BBF7D0" font-family="{FONT_SANS}" font-size="11.8" font-weight="600">• gate.py packs validates -&gt; keep local OR PR</text>
  </g>

  <!-- Clean Bottom Return Rail inside Phase 3 -->
  <path d="M 640 974 L 640 998 Q 640 1003 635 1003 L 232 1003 Q 227 1003 227 998 L 227 980" fill="none" stroke="#F59E0B" stroke-width="2.0" stroke-dasharray="5 4" marker-end="url(#arrAmber)"/>
  <rect x="272" y="990" width="326" height="23" rx="11.5" fill="#261A0E" stroke="#F59E0B" stroke-opacity="0.85"/>
  <text x="435" y="1005.5" text-anchor="middle" fill="#FDE68A" font-family="{FONT_MONO}" font-size="10.1" font-weight="700">Issue at Gate 5? Ask Human --&gt; Loop to Stg 6</text>
  <rect x="688" y="990" width="548" height="23" rx="11.5" fill="#1D1631" stroke="#A78BFA" stroke-opacity="0.72"/>
  <text x="962" y="1005.5" text-anchor="middle" fill="#DDD6FE" font-family="{FONT_MONO}" font-size="10.1" font-weight="700">Unified Rule: Every Jump / Rollback Asks Human First (Pass or Roll Back)</text>
</svg>'''


def main() -> None:
    assets = pathlib.Path(__file__).resolve().parents[1] / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    outputs = {
        assets / "hero_banner.svg": build_hero_svg(),
        assets / "mascot_workflow.svg": build_workflow_svg(),
        assets / "protocol_flowchart.svg": build_protocol_flowchart_svg(),
    }
    for path, svg_text in outputs.items():
        ET.fromstring(svg_text)
        assert "clawd" not in svg_text.lower(), f"Forbidden 'Clawd' found in {path}"
        path.write_text(svg_text, encoding="utf-8")
    print(f"Generated and XML-validated {len(outputs)} SVGs in {assets}")


if __name__ == "__main__":
    main()
