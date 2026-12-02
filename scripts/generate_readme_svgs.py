"""Generate conceptual, data-free SVG hero banners and 4-act mascot workflow diagrams.

Key design guarantees:
  - Uses official brand icon vectors (Claude starburst, Gemini 4-point rainbow star,
    OpenAI/Codex blossom) paired with cute pixel mascots.
  - Strictly 'Claude' (never 'Clawd').
  - Green rounded checkmark badge [✓] vs. Red rounded cross badge [✕] everywhere (never OK/[X]).
  - Purely conceptual, domain-neutral workflow (zero case-study numbers in hero or workflow SVGs).
  - Spells out reusable deliverables: DESIGN.md, SPEC.md, test_physics.py, AUDIT_REPORT.md, EQUATION_CHECK.md.
  - Task 1 / Task 2 / Task 3 + X-Ray & Domain Packs headers with clean pixel mascots and zero overlap.
"""

from __future__ import annotations

import pathlib
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

FONT_SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', sans-serif"
FONT_MONO = "'JetBrains Mono', 'SFMono-Regular', Consolas, 'Liberation Mono', monospace"

# Traced 0..100 viewBox SVG vector paths from user-provided official brand logos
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

# 15x12 pixel sprites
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
        {
            "H": "#E2E8F0",  # Wild silver-white physicist hair
            "S": "#FDE68A",  # Warm skin
            "G": "#0EA5E9",  # Cyan physicist glasses frame
            "E": "#0F172A",  # Eyes
            "W": "#F8FAFC",  # Crisp white lab coat
            "T": "#22C55E",  # Emerald tie / conservation badge
            "R": "#F97316",  # Pocket pen
            "D": "#475569",  # Trousers
            "K": "#1E293B",  # Shoes
        },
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
            color = palette[ch]
            rx = c * scale
            ry = r * scale
            rw = run * scale
            rh = scale
            cls_attr = ' class="px-eye"' if ch == "E" else ""
            rects.append(
                f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{rw + 0.35:.2f}" height="{rh + 0.35:.2f}" fill="{color}"{cls_attr}/>'
            )
            c += run
    inner = "".join(rects)
    if anim_cls:
        return f'<g transform="translate({x:.1f},{y:.1f})"><g class="{anim_cls}">{inner}</g></g>'
    return f'<g transform="translate({x:.1f},{y:.1f})">{inner}</g>'


def brand_logo_defs(prefix: str) -> str:
    """Shared gradient definitions for Gemini's official 4-point star."""
    return f"""
    <linearGradient id="{prefix}GemGrad" x1="12%" y1="15%" x2="86%" y2="88%">
      <stop offset="0%" stop-color="#E65C65"/>
      <stop offset="32%" stop-color="#D7BE38"/>
      <stop offset="65%" stop-color="#29B973"/>
      <stop offset="100%" stop-color="#3B82F6"/>
    </linearGradient>"""


def render_brand_icon(brand: str, x: float, y: float, size: float = 22.0, grad_prefix: str = "h") -> str:
    """Render crisp pure-SVG official brand icon inside a soft rounded badge."""
    s = size / 100.0
    pad = size * 0.14
    inner_s = (size - 2 * pad) / 100.0
    if brand == "claude":
        return (
            f'<g transform="translate({x:.1f},{y:.1f})">'
            f'<rect width="{size:.1f}" height="{size:.1f}" rx="{size*0.26:.1f}" fill="#271713" stroke="#D97757" stroke-opacity="0.65" stroke-width="1.1"/>'
            f'<g transform="translate({pad:.2f},{pad:.2f}) scale({inner_s:.4f})"><path d="{CLAUDE_LOGO_PATH}" fill="#D97757"/></g>'
            f'</g>'
        )
    if brand == "gemini":
        return (
            f'<g transform="translate({x:.1f},{y:.1f})">'
            f'<rect width="{size:.1f}" height="{size:.1f}" rx="{size*0.26:.1f}" fill="#111C35" stroke="#60A5FA" stroke-opacity="0.65" stroke-width="1.1"/>'
            f'<g transform="translate({pad:.2f},{pad:.2f}) scale({inner_s:.4f})"><path d="{GEMINI_LOGO_PATH}" fill="url(#{grad_prefix}GemGrad)"/></g>'
            f'</g>'
        )
    # codex (OpenAI blossom: white fill on sleek dark-emerald/slate pill, or dark fill on white pill)
    return (
        f'<g transform="translate({x:.1f},{y:.1f})">'
        f'<rect width="{size:.1f}" height="{size:.1f}" rx="{size*0.26:.1f}" fill="#F8FAFC" stroke="#94A3B8" stroke-width="1.0"/>'
        f'<g transform="translate({pad:.2f},{pad:.2f}) scale({inner_s:.4f})"><path d="{CODEX_LOGO_PATH}" fill="#0F172A" fill-rule="evenodd"/></g>'
        f'</g>'
    )


def render_status_badge(ok: bool, x: float, y: float, size: float = 18.0) -> str:
    """Solid green rounded checkmark [✓] vs. solid red rounded cross [✕] — never 'OK' or '[X]'!"""
    r = size * 0.28
    if ok:
        # Checkmark coordinates scaled to `size`
        p1x, p1y = size * 0.24, size * 0.53
        p2x, p2y = size * 0.43, size * 0.72
        p3x, p3y = size * 0.77, size * 0.30
        return (
            f'<g transform="translate({x:.1f},{y:.1f})">'
            f'<rect width="{size:.1f}" height="{size:.1f}" rx="{r:.1f}" fill="#16A34A" stroke="#86EFAC" stroke-width="1.0"/>'
            f'<path d="M{p1x:.1f},{p1y:.1f} L{p2x:.1f},{p2y:.1f} L{p3x:.1f},{p3y:.1f}" fill="none" stroke="#FFFFFF" stroke-width="{size*0.13:.2f}" stroke-linecap="round" stroke-linejoin="round"/>'
            f'</g>'
        )
    q1, q2 = size * 0.28, size * 0.72
    return (
        f'<g transform="translate({x:.1f},{y:.1f})">'
        f'<rect width="{size:.1f}" height="{size:.1f}" rx="{r:.1f}" fill="#DC2626" stroke="#FCA5A5" stroke-width="1.0"/>'
        f'<path d="M{q1:.1f},{q1:.1f} L{q2:.1f},{q2:.1f} M{q2:.1f},{q1:.1f} L{q1:.1f},{q2:.1f}" fill="none" stroke="#FFFFFF" stroke-width="{size*0.13:.2f}" stroke-linecap="round"/>'
        f'</g>'
    )


def build_hero_svg() -> str:
    kicker = "CLI & DESKTOP GUI  ·  /physgate  |  $physgate"
    title = "PhysGate"
    subtitle = "Turn AI into a Physicist"
    tagline1 = "AI surfaces hidden physics; YOU decide & lock tests BEFORE coding."
    tagline2 = "Modular Tasks 1 / 2 / 3 & Topic Packs (Equation X-Ray & Atmosphere)."
    p1 = "[1] Task 1: Design"
    p2 = "[2] Task 2: Lock & Build"
    p3 = "[3] Task 3: Audit & Close"
    p4 = "[4] Domain/Topic Packs"
    stage_lbl = "DECOUPLED ROLES (EXAMPLE 3-FAMILY MODE)"
    c1_role = "Main AI (Solver)"
    c2_role = "Blind Solver"
    c3_role = "Neutral Examiner"
    gate_pill = "▼  PHYSGATE  ▼"
    phys_title = "AI Physicist"
    phys_sub1 = "Obeys SHA-256 locked tests"
    phys_sub2 = "Blank Examiner & Gate 5 Read"
    foot = "Default: Host Blank Examiner (0 Setup)  ·  Optional: Multi-Family + Examiner  ·  Local/PR Packs"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 404" width="100%" role="img" aria-label="{escape(title)} — {escape(subtitle)}">
  <defs>
    <linearGradient id="bgGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0B1120"/>
      <stop offset="55%" stop-color="#111C33"/>
      <stop offset="100%" stop-color="#0D1527"/>
    </linearGradient>
    <linearGradient id="titleGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FFFFFF"/>
      <stop offset="55%" stop-color="#BAE6FD"/>
      <stop offset="100%" stop-color="#FDBA74"/>
    </linearGradient>{brand_logo_defs("h")}
    <style>
      @media (prefers-reduced-motion: no-preference) {{
        .bob-1 {{ animation: floatY 3.0s ease-in-out infinite; }}
        .bob-2 {{ animation: floatY 3.0s ease-in-out -1.0s infinite; }}
        .bob-3 {{ animation: floatY 3.0s ease-in-out -2.0s infinite; }}
        .bob-p {{ animation: floatY 2.6s ease-in-out -0.5s infinite; }}
        .beam-pulse {{ animation: pulseOp 2.4s ease-in-out infinite; }}
        .px-eye {{ transform-box: fill-box; transform-origin: center; animation: blink 4.6s infinite; }}
      }}
      @keyframes floatY {{
        0%, 100% {{ transform: translateY(0px); }}
        50% {{ transform: translateY(-5px); }}
      }}
      @keyframes pulseOp {{
        0%, 100% {{ opacity: 0.45; }}
        50% {{ opacity: 1.0; }}
      }}
      @keyframes blink {{
        0%, 93%, 100% {{ transform: scaleY(1); }}
        96% {{ transform: scaleY(0.12); }}
      }}
    </style>
  </defs>

  <rect x="2" y="2" width="1196" height="400" rx="22" fill="url(#bgGrad)" stroke="#243452" stroke-width="1.5"/>

  <!-- Left Copy Column (strictly bounded inside x <= 730 so right stage at x=756 never overlaps) -->
  <g transform="translate(46, 56)">
    <rect x="0" y="0" width="525" height="28" rx="14" fill="#13213C" stroke="#38BDF8" stroke-opacity="0.45"/>
    <circle cx="16" cy="14" r="4.5" fill="#22C55E"/>
    <text x="30" y="18.5" fill="#BAE6FD" font-family="{FONT_MONO}" font-size="11.5" font-weight="600">{escape(kicker)}</text>

    <text x="0" y="88" fill="url(#titleGrad)" font-family="{FONT_SANS}" font-size="54" font-weight="800" letter-spacing="-1">{escape(title)}</text>
    <text x="256" y="86" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="27" font-weight="700">— {escape(subtitle)}</text>

    <text x="2" y="130" fill="#94A3B8" font-family="{FONT_SANS}" font-size="14.2" font-weight="600">{escape(tagline1)}</text>
    <text x="2" y="156" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="13.8" font-weight="600">{escape(tagline2)}</text>

    <!-- 4 Green Checkmark Feature Pills Matching Step 0 Choices [1]..[4] -->
    <g transform="translate(0, 184)">
      <rect x="0" y="0" width="154" height="36" rx="10" fill="#132238" stroke="#334155"/>
      {render_status_badge(True, 8, 10, 16)}
      <text x="30" y="22" fill="#F1F5F9" font-family="{FONT_SANS}" font-size="10.8" font-weight="600">{escape(p1)}</text>

      <rect x="160" y="0" width="174" height="36" rx="10" fill="#132238" stroke="#334155"/>
      {render_status_badge(True, 168, 10, 16)}
      <text x="190" y="22" fill="#F1F5F9" font-family="{FONT_SANS}" font-size="10.8" font-weight="600">{escape(p2)}</text>

      <rect x="340" y="0" width="176" height="36" rx="10" fill="#132238" stroke="#334155"/>
      {render_status_badge(True, 348, 10, 16)}
      <text x="370" y="22" fill="#F1F5F9" font-family="{FONT_SANS}" font-size="10.8" font-weight="600">{escape(p3)}</text>

      <rect x="522" y="0" width="172" height="36" rx="10" fill="#132238" stroke="#334155"/>
      {render_status_badge(True, 530, 10, 16)}
      <text x="552" y="22" fill="#F1F5F9" font-family="{FONT_SANS}" font-size="10.8" font-weight="600">{escape(p4)}</text>
    </g>

    <text x="2" y="268" fill="#94A3B8" font-family="{FONT_SANS}" font-size="12.2">{escape(foot)}</text>
  </g>

  <!-- Right Stage: 3 AI Agents Above -> Converging Through PhysGate -> AI Physicist Below -->
  <g transform="translate(756, 22)">
    <rect x="0" y="0" width="414" height="360" rx="20" fill="#0E172A" stroke="#293B5C" stroke-width="1.5"/>
    <text x="207" y="25" text-anchor="middle" fill="#93C5FD" font-family="{FONT_MONO}" font-size="11.2" font-weight="700" letter-spacing="0.6">{escape(stage_lbl)}</text>

    <!-- Top Row: 3 AI Agents -->
    <!-- Card 1: Claude -->
    <g transform="translate(16, 38)">
      <rect x="0" y="0" width="118" height="132" rx="13" fill="#171E31" stroke="#D97757" stroke-opacity="0.65"/>
      {render_brand_icon("claude", 12, 8, 20, "h")}
      <text x="38" y="23" fill="#FDBA74" font-family="{FONT_SANS}" font-size="12.8" font-weight="800">Claude</text>
      {render_sprite("claude", 26, 40, scale=4.4, anim_cls="bob-1")}
      <text x="59" y="118" text-anchor="middle" fill="#CBD5E1" font-family="{FONT_SANS}" font-size="10.8" font-weight="600">{escape(c1_role)}</text>
    </g>

    <!-- Card 2: Gemini -->
    <g transform="translate(148, 38)">
      <rect x="0" y="0" width="118" height="132" rx="13" fill="#141F38" stroke="#60A5FA" stroke-opacity="0.65"/>
      {render_brand_icon("gemini", 12, 8, 20, "h")}
      <text x="38" y="23" fill="#93C5FD" font-family="{FONT_SANS}" font-size="12.8" font-weight="800">Gemini</text>
      {render_sprite("gemini", 26, 40, scale=4.4, anim_cls="bob-2")}
      <text x="59" y="118" text-anchor="middle" fill="#CBD5E1" font-family="{FONT_SANS}" font-size="10.8" font-weight="600">{escape(c2_role)}</text>
    </g>

    <!-- Card 3: Codex -->
    <g transform="translate(280, 38)">
      <rect x="0" y="0" width="118" height="132" rx="13" fill="#14222E" stroke="#34D399" stroke-opacity="0.65"/>
      {render_brand_icon("codex", 12, 8, 20, "h")}
      <text x="38" y="23" fill="#6EE7B7" font-family="{FONT_SANS}" font-size="12.8" font-weight="800">Codex</text>
      {render_sprite("codex", 26, 40, scale=4.4, anim_cls="bob-3")}
      <text x="59" y="118" text-anchor="middle" fill="#CBD5E1" font-family="{FONT_SANS}" font-size="10.8" font-weight="600">{escape(c3_role)}</text>
    </g>

    <!-- Converging Physics-Gate Funnel Beams -->
    <g class="beam-pulse">
      <path d="M 75 172 L 170 202" stroke="#FDBA74" stroke-width="2.0" stroke-dasharray="4 3" fill="none"/>
      <path d="M 207 172 L 207 194" stroke="#60A5FA" stroke-width="2.2" stroke-dasharray="4 3" fill="none"/>
      <path d="M 339 172 L 244 202" stroke="#34D399" stroke-width="2.0" stroke-dasharray="4 3" fill="none"/>
      <path d="M 207 218 L 207 232" stroke="#22C55E" stroke-width="2.6" fill="none"/>
    </g>
    <rect x="116" y="191" width="182" height="24" rx="12" fill="#0A281A" stroke="#22C55E" stroke-width="1.3"/>
    <text x="207" y="207" text-anchor="middle" fill="#86EFAC" font-family="{FONT_MONO}" font-size="10.5" font-weight="800">{escape(gate_pill)}</text>

    <!-- Bottom Pedestal: AI Physicist + Pixel Chalkboard -->
    <g transform="translate(16, 232)">
      <rect x="0" y="0" width="382" height="114" rx="15" fill="#0D231E" stroke="#22C55E" stroke-opacity="0.8" stroke-width="1.5"/>

      <!-- Pixel Chalkboard behind/beside Physicist -->
      <rect x="16" y="16" width="76" height="58" rx="4" fill="#14332B" stroke="#92400E" stroke-width="3"/>
      <text x="24" y="36" fill="#FDE68A" font-family="{FONT_MONO}" font-size="10.5" font-weight="700">∇·F = 0</text>
      <text x="24" y="53" fill="#7DD3FC" font-family="{FONT_MONO}" font-size="10.0" font-weight="700">δE  = 0</text>
      <line x1="24" y1="63" x2="78" y2="63" stroke="#86EFAC" stroke-width="2"/>

      <!-- AI Physicist Sprite (Lab Coat + Cyan Glasses + Wild Silver Hair) -->
      <ellipse cx="132" cy="99" rx="28" ry="5" fill="#06120F" opacity="0.7"/>
      {render_sprite("physicist", 98, 18, scale=5.4, anim_cls="bob-p")}

      <!-- Transformation Callout -->
      {render_status_badge(True, 182, 20, 20)}
      <text x="209" y="35" fill="#86EFAC" font-family="{FONT_SANS}" font-size="14.2" font-weight="800">{escape(phys_title)}</text>
      <text x="184" y="61" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="11.3" font-weight="600">• {escape(phys_sub1)}</text>
      <text x="184" y="84" fill="#BAE6FD" font-family="{FONT_SANS}" font-size="11.1" font-weight="600">• {escape(phys_sub2)}</text>
    </g>
  </g>
</svg>
'''


def build_workflow_svg() -> str:
    top_title = "MODULAR /physgate (CLI & DESKTOP)  ·  [1] TASK 1  ·  [2] TASK 2  ·  [3] TASK 3  ·  [4] DOMAIN PACKS"
    a1_tag, a1_t = "[1] TASK 1", "Design (Stages 1-2)"
    q_hdr = "Q1 · Q2 · Q3... (AI Surfaces, You Rule)"
    q_sub = "Technical + Plain (+ Domain Packs)"
    a1_f1 = "Stage 1: Open Q&A (GATE 1)"
    a1_f2 = "Stage 2: Dual Design (GATE 2)"
    a1_f3 = "Output: DESIGN.md"

    a2_tag, a2_t = "[2] TASK 2", "Lock & Build (Stg 3-4)"
    a2_main = "Stages 3-4 Integrated"
    a2_sub_lbl = "Lock Tests BEFORE Solver Code"
    wt1, wt2, wt3 = "1. Human Locks Tests", "2. Worktree Solver", "3. Pass Locked Suite"
    a2_foot = "Output: SPEC + Tests + Solver"

    a3_tag, a3_t = "[3] TASK 3", "Audit & Close (Stg 5-7)"
    a3_ex = "Solvers Never Write Exam"
    a3_clerk_l1, a3_clerk_l2 = "Blank", "Examiner"
    a3_raw = "Engine [1] Blank Agent | [2] Multi-Family"
    a3_foot1 = "Stg 5: Mutants + Tricky Exam"
    a3_foot2 = "Stg 6 Ask Re-Audit -> Gate 5 Read"

    a4_tag, a4_t = "[4] DOMAIN PACKS", "Topic & Physics Packs"
    a4_b1 = "Eq X-Ray -> EQUATION_CHECK.md"
    a4_b2 = "Atmosphere + Custom .pack.md"
    a4_foot = "Keep Local OR Share via PR"

    guard = "STEP 0 (CLI & Desktop): Mode (Open | Confidential)  -->  [1] Task 1  |  [2] Task 2  |  [3] Task 3  |  [4] Domain & Topic Packs"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1240 468" width="100%" role="img" aria-label="{escape(top_title)}">
  <defs>
    <linearGradient id="wfBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#090E1B"/>
      <stop offset="100%" stop-color="#0F172A"/>
    </linearGradient>{brand_logo_defs("w")}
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
      @keyframes wBob {{
        0%, 100% {{ transform: translateY(0px); }}
        50% {{ transform: translateY(-4px); }}
      }}
      @keyframes wBlink {{
        0%, 92%, 100% {{ transform: scaleY(1); }}
        95% {{ transform: scaleY(0.15); }}
      }}
      @keyframes hopOrb {{
        0%, 100% {{ transform: translateX(-6px); opacity: 0.35; }}
        50% {{ transform: translateX(6px); opacity: 1; }}
      }}
    </style>
  </defs>

  <rect x="2" y="2" width="1236" height="464" rx="22" fill="url(#wfBg)" stroke="#23324C" stroke-width="1.5"/>
  <text x="620" y="32" text-anchor="middle" fill="#93C5FD" font-family="{FONT_MONO}" font-size="12.5" font-weight="700" letter-spacing="0.6">{escape(top_title)}</text>

  <!-- ================= ACT 1 ================= -->
  <g transform="translate(22, 50)">
    <rect x="0" y="0" width="282" height="346" rx="18" fill="#101A2E" stroke="#38BDF8" stroke-opacity="0.55" stroke-width="1.4"/>
    <rect x="16" y="14" width="98" height="22" rx="11" fill="#0C2D48" stroke="#38BDF8" stroke-opacity="0.6"/>
    <text x="65" y="29" text-anchor="middle" fill="#7DD3FC" font-family="{FONT_SANS}" font-size="10.8" font-weight="800">{escape(a1_tag)}</text>
    <text x="16" y="58" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="16.2" font-weight="800">{escape(a1_t)}</text>

    <!-- Q1 / Q2 / Q3 Dual-Register Card -->
    <rect x="14" y="72" width="254" height="58" rx="10" fill="#16243E" stroke="#38BDF8" stroke-opacity="0.45"/>
    <text x="24" y="92" fill="#BAE6FD" font-family="{FONT_SANS}" font-size="12" font-weight="700">{escape(q_hdr)}</text>
    <text x="24" y="114" fill="#FDE68A" font-family="{FONT_SANS}" font-size="11.2" font-weight="600">{escape(q_sub)}</text>

    <!-- Researcher <-> Claude -->
    {render_sprite("human", 26, 144, scale=4.3, anim_cls="wbob-1")}
    <text x="58" y="210" text-anchor="middle" fill="#93C5FD" font-family="{FONT_SANS}" font-size="11" font-weight="700">Researcher</text>

    <path d="M 106 168 L 166 168" stroke="#38BDF8" stroke-width="2" stroke-dasharray="4 3"/>
    <text x="136" y="160" text-anchor="middle" fill="#7DD3FC" font-family="{FONT_MONO}" font-size="10.5" font-weight="700">Q1..Qn</text>

    {render_brand_icon("claude", 176, 138, 18, "w")}
    <text x="200" y="151" fill="#FDBA74" font-family="{FONT_SANS}" font-size="12" font-weight="800">Claude</text>
    {render_sprite("claude", 184, 156, scale=4.1, anim_cls="wbob-2")}

    <!-- Frozen Full-Name Files -->
    <rect x="14" y="222" width="254" height="110" rx="11" fill="#0B1424" stroke="#22C55E" stroke-opacity="0.45"/>
    {render_status_badge(True, 24, 232, 16)}
    <text x="47" y="244" fill="#DCFCE7" font-family="{FONT_SANS}" font-size="11.2" font-weight="600">{escape(a1_f1)}</text>
    {render_status_badge(True, 24, 264, 16)}
    <text x="47" y="276" fill="#DCFCE7" font-family="{FONT_SANS}" font-size="11.2" font-weight="600">{escape(a1_f2)}</text>
    {render_status_badge(True, 24, 296, 16)}
    <text x="47" y="308" fill="#86EFAC" font-family="{FONT_SANS}" font-size="11.2" font-weight="700">{escape(a1_f3)}</text>
  </g>

  <!-- Connector 1 -> 2 -->
  <g transform="translate(314, 222)">
    <line x1="-6" y1="0" x2="10" y2="0" stroke="#38BDF8" stroke-width="2.2"/>
    <circle cx="2" cy="0" r="4.5" fill="#38BDF8" class="orb-1"/>
  </g>

  <!-- ================= ACT 2 ================= -->
  <g transform="translate(328, 50)">
    <rect x="0" y="0" width="282" height="346" rx="18" fill="#101A2E" stroke="#F97316" stroke-opacity="0.55" stroke-width="1.4"/>
    <rect x="16" y="14" width="98" height="22" rx="11" fill="#331A0C" stroke="#F97316" stroke-opacity="0.65"/>
    <text x="65" y="29" text-anchor="middle" fill="#FDBA74" font-family="{FONT_SANS}" font-size="10.8" font-weight="800">{escape(a2_tag)}</text>
    <text x="16" y="58" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="16.2" font-weight="800">{escape(a2_t)}</text>

    <!-- Main AI Claude Header -->
    <rect x="14" y="72" width="254" height="50" rx="10" fill="#1F1926" stroke="#D97757" stroke-opacity="0.6"/>
    {render_brand_icon("claude", 24, 83, 24, "w")}
    <text x="56" y="96" fill="#FDBA74" font-family="{FONT_SANS}" font-size="12.5" font-weight="800">{escape(a2_main)}</text>
    <text x="56" y="113" fill="#CBD5E1" font-family="{FONT_MONO}" font-size="10.0">SPEC.md + Locked pytest</text>
    {render_sprite("claude", 216, 76, scale=3.2, anim_cls="wbob-1")}

    <!-- Explicit Sub-Agent Label -->
    <text x="141" y="143" text-anchor="middle" fill="#FDE68A" font-family="{FONT_SANS}" font-size="11.4" font-weight="700">{escape(a2_sub_lbl)}</text>

    <!-- 3 Physics Check Rows -->
    <g transform="translate(14, 152)">
      <rect x="0" y="0" width="254" height="40" rx="9" fill="#152036" stroke="#38BDF8" stroke-opacity="0.5"/>
      {render_sprite("human", 8, 5, scale=2.5, anim_cls="wbob-1")}
      <text x="52" y="24" fill="#F8FAFC" font-family="{FONT_MONO}" font-size="11.0" font-weight="600">{escape(wt1)}</text>
      {render_status_badge(True, 226, 11, 18)}

      <rect x="0" y="48" width="254" height="40" rx="9" fill="#152036" stroke="#D97757" stroke-opacity="0.5"/>
      {render_sprite("claude", 8, 53, scale=2.5, anim_cls="wbob-2")}
      <text x="52" y="72" fill="#F8FAFC" font-family="{FONT_MONO}" font-size="11.0" font-weight="600">{escape(wt2)}</text>
      {render_status_badge(True, 226, 59, 18)}

      <rect x="0" y="96" width="254" height="40" rx="9" fill="#152036" stroke="#D97757" stroke-opacity="0.5"/>
      {render_sprite("claude", 8, 101, scale=2.5, anim_cls="wbob-3")}
      <text x="52" y="120" fill="#F8FAFC" font-family="{FONT_MONO}" font-size="11.0" font-weight="600">{escape(wt3)}</text>
      {render_status_badge(True, 226, 107, 18)}
    </g>

    <rect x="14" y="298" width="254" height="34" rx="9" fill="#0A2619" stroke="#22C55E" stroke-opacity="0.55"/>
    {render_status_badge(True, 24, 306, 18)}
    <text x="50" y="319.5" fill="#86EFAC" font-family="{FONT_SANS}" font-size="11.8" font-weight="700">{escape(a2_foot)}</text>
  </g>

  <!-- Connector 2 -> 3 -->
  <g transform="translate(620, 222)">
    <line x1="-6" y1="0" x2="10" y2="0" stroke="#A78BFA" stroke-width="2.2"/>
    <circle cx="2" cy="0" r="4.5" fill="#A78BFA" class="orb-2"/>
  </g>

  <!-- ================= ACT 3 ================= -->
  <g transform="translate(634, 50)">
    <rect x="0" y="0" width="282" height="346" rx="18" fill="#101A2E" stroke="#A78BFA" stroke-opacity="0.6" stroke-width="1.4"/>
    <rect x="16" y="14" width="98" height="22" rx="11" fill="#231642" stroke="#A78BFA" stroke-opacity="0.65"/>
    <text x="65" y="29" text-anchor="middle" fill="#DDD6FE" font-family="{FONT_SANS}" font-size="10.8" font-weight="800">{escape(a3_tag)}</text>
    <text x="16" y="58" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="16.2" font-weight="800">{escape(a3_t)}</text>

    <!-- Claude Excluded Red Badge Strip -->
    <rect x="14" y="72" width="254" height="38" rx="9" fill="#2A1219" stroke="#EF4444" stroke-opacity="0.65" stroke-dasharray="4 3"/>
    {render_status_badge(False, 23, 82, 18)}
    {render_brand_icon("claude", 47, 81, 20, "w")}
    <text x="74" y="95.5" fill="#FECACA" font-family="{FONT_SANS}" font-size="12" font-weight="700">{escape(a3_ex)}</text>

    <!-- Independent Auditors: Gemini + Codex + Neutral Blank Examiner -->
    <rect x="14" y="120" width="254" height="120" rx="11" fill="#141F36" stroke="#60A5FA" stroke-opacity="0.45"/>
    <g transform="translate(20, 128)">
      {render_brand_icon("gemini", 8, 0, 19, "w")}
      <text x="32" y="14.5" fill="#93C5FD" font-family="{FONT_SANS}" font-size="11.2" font-weight="800">Gemini</text>
      {render_sprite("gemini", 10, 25, scale=3.8, anim_cls="wbob-2")}
    </g>
    <g transform="translate(102, 128)">
      {render_brand_icon("codex", 8, 0, 19, "w")}
      <text x="32" y="14.5" fill="#6EE7B7" font-family="{FONT_SANS}" font-size="11.2" font-weight="800">Codex</text>
      {render_sprite("codex", 10, 25, scale=3.8, anim_cls="wbob-3")}
    </g>
    <line x1="184" y1="128" x2="184" y2="210" stroke="#334155" stroke-dasharray="3 3"/>
    <g transform="translate(190, 126)">
      <text x="36" y="11" text-anchor="middle" fill="#DDD6FE" font-family="{FONT_SANS}" font-size="9.6" font-weight="700">{escape(a3_clerk_l1)}</text>
      <text x="36" y="22.5" text-anchor="middle" fill="#FDE68A" font-family="{FONT_SANS}" font-size="9.6" font-weight="700">{escape(a3_clerk_l2)}</text>
      {render_sprite("clerk", 11, 28, scale=3.3, anim_cls="wbob-1")}
    </g>
    <text x="141" y="230" text-anchor="middle" fill="#CBD5E1" font-family="{FONT_SANS}" font-size="10.6" font-weight="600">{escape(a3_raw)}</text>

    <rect x="14" y="252" width="254" height="80" rx="10" fill="#0B1424" stroke="#F59E0B" stroke-opacity="0.5"/>
    {render_status_badge(True, 22, 263, 18)}
    <text x="46" y="274" fill="#FDE68A" font-family="{FONT_SANS}" font-size="11.0" font-weight="700">{escape(a3_foot1)}</text>
    <text x="46" y="292" fill="#FDE68A" font-family="{FONT_SANS}" font-size="10.8" font-weight="700">{escape(a3_foot2)}</text>
    <text x="46" y="316" fill="#86EFAC" font-family="{FONT_MONO}" font-size="10.2" font-weight="700">Output: AUDIT_REPORT.md</text>
  </g>

  <!-- Connector 3 -> 4 -->
  <g transform="translate(926, 222)">
    <line x1="-6" y1="0" x2="10" y2="0" stroke="#22C55E" stroke-width="2.2"/>
    <circle cx="2" cy="0" r="4.5" fill="#22C55E" class="orb-3"/>
  </g>

  <!-- ================= ACT 4 ================= -->
  <g transform="translate(940, 50)">
    <rect x="0" y="0" width="278" height="346" rx="18" fill="#101A2E" stroke="#22C55E" stroke-opacity="0.65" stroke-width="1.4"/>
    <rect x="16" y="14" width="128" height="22" rx="11" fill="#0A2E1D" stroke="#22C55E" stroke-opacity="0.7"/>
    <text x="80" y="29" text-anchor="middle" fill="#86EFAC" font-family="{FONT_SANS}" font-size="10.6" font-weight="800">{escape(a4_tag)}</text>
    <text x="16" y="58" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="16.2" font-weight="800">{escape(a4_t)}</text>

    <!-- Full Cast Celebration -->
    <rect x="14" y="72" width="250" height="108" rx="11" fill="#0D221E" stroke="#22C55E" stroke-opacity="0.45"/>
    {render_brand_icon("claude", 28, 80, 18, "w")}
    {render_brand_icon("gemini", 92, 80, 18, "w")}
    {render_brand_icon("codex", 156, 80, 18, "w")}
    {render_sprite("claude", 18, 106, scale=3.4, anim_cls="wbob-4")}
    {render_sprite("gemini", 82, 106, scale=3.4, anim_cls="wbob-4")}
    {render_sprite("codex", 146, 106, scale=3.4, anim_cls="wbob-4")}
    {render_sprite("human", 206, 104, scale=3.4, anim_cls="wbob-4")}

    <!-- Green Checkmark Verification Steps -->
    <rect x="14" y="192" width="250" height="42" rx="9" fill="#132238" stroke="#334155"/>
    {render_status_badge(True, 24, 204, 18)}
    <text x="49" y="217.5" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="11.4" font-weight="600">{escape(a4_b1)}</text>

    <rect x="14" y="242" width="250" height="42" rx="9" fill="#132238" stroke="#334155"/>
    {render_status_badge(True, 24, 254, 18)}
    <text x="49" y="267.5" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="11.4" font-weight="600">{escape(a4_b2)}</text>

    <rect x="14" y="294" width="250" height="38" rx="9" fill="#0A2819" stroke="#22C55E" stroke-opacity="0.75"/>
    {render_status_badge(True, 24, 304, 18)}
    <text x="49" y="317.5" fill="#86EFAC" font-family="{FONT_SANS}" font-size="11.5" font-weight="800">{escape(a4_foot)}</text>
  </g>

  <!-- Bottom Step 0 Cascading Menu Rail -->
  <g transform="translate(22, 412)">
    <rect x="0" y="0" width="1196" height="38" rx="11" fill="#0C2238" stroke="#38BDF8" stroke-opacity="0.65"/>
    {render_status_badge(True, 16, 10, 18)}
    <text x="44" y="23.5" fill="#BAE6FD" font-family="{FONT_MONO}" font-size="11.6" font-weight="700">{escape(guard)}</text>
  </g>
</svg>
'''


def build_protocol_flowchart_svg() -> str:
    """Build a crisp, large-type 7-stage end-to-end PhysGate v0.6.0 protocol flowchart."""
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1240 900" width="100%" role="img" aria-label="PhysGate v0.6.0 End-to-End 7-Stage Protocol Flowchart">
  <defs>
    <linearGradient id="pfBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#070C18"/>
      <stop offset="55%" stop-color="#0C1426"/>
      <stop offset="100%" stop-color="#101B32"/>
    </linearGradient>
    <linearGradient id="pfHeaderLine" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#38BDF8" stop-opacity="0.7"/>
      <stop offset="50%" stop-color="#A78BFA" stop-opacity="0.7"/>
      <stop offset="100%" stop-color="#22C55E" stop-opacity="0.7"/>
    </linearGradient>
    <linearGradient id="pfDoneGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#0A2E1D"/>
      <stop offset="100%" stop-color="#14532D"/>
    </linearGradient>
    <pattern id="pfDots" width="28" height="28" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="1.1" fill="#64748B" opacity="0.16"/>
    </pattern>
    <marker id="arrSky" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 1 1.5 L 8.5 5 L 1 8.5 z" fill="#38BDF8"/>
    </marker>
    <marker id="arrBlue" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 1 1.5 L 8.5 5 L 1 8.5 z" fill="#60A5FA"/>
    </marker>
    <marker id="arrIndigo" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 1 1.5 L 8.5 5 L 1 8.5 z" fill="#818CF8"/>
    </marker>
    <marker id="arrOrange" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 1 1.5 L 8.5 5 L 1 8.5 z" fill="#F97316"/>
    </marker>
    <marker id="arrPurple" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 1 1.5 L 8.5 5 L 1 8.5 z" fill="#A78BFA"/>
    </marker>
    <marker id="arrTeal" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 1 1.5 L 8.5 5 L 1 8.5 z" fill="#14B8A6"/>
    </marker>
    <marker id="arrGreen" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 1 1.5 L 8.5 5 L 1 8.5 z" fill="#22C55E"/>
    </marker>
    <marker id="arrAmber" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 1 1.5 L 8.5 5 L 1 8.5 z" fill="#F59E0B"/>
    </marker>
  </defs>

  <!-- Outer Canvas -->
  <rect x="2" y="2" width="1236" height="896" rx="24" fill="url(#pfBg)" stroke="#23324C" stroke-width="1.6"/>
  <rect x="4" y="4" width="1232" height="892" rx="22" fill="url(#pfDots)"/>

  <!-- ==================== HEADER ==================== -->
  <rect x="32" y="18" width="406" height="24" rx="12" fill="#0C243D" stroke="#38BDF8" stroke-opacity="0.55"/>
  <text x="235" y="34" text-anchor="middle" fill="#7DD3FC" font-family="{FONT_MONO}" font-size="10.8" font-weight="700" letter-spacing="0.2">PHYSGATE v0.6.0  ·  CLI &amp; DESKTOP (/physgate | $physgate)</text>
  <text x="32" y="70" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="22.5" font-weight="800">Tasks 1-3, Decoupled Breaker, Rollbacks &amp; Domain Packs</text>

  <!-- Header Legend Chips (2x2 clean right-aligned grid, zero overflow) -->
  <g transform="translate(706, 17)">
    <rect x="0" y="0" width="250" height="24" rx="12" fill="#0F1C33" stroke="#38BDF8" stroke-opacity="0.45"/>
    <circle cx="15" cy="12" r="4.5" fill="#38BDF8"/>
    <text x="27" y="16" fill="#BAE6FD" font-family="{FONT_SANS}" font-size="11.2" font-weight="700">Open (Default) or Confidential</text>

    <rect x="260" y="0" width="242" height="24" rx="12" fill="#2A1219" stroke="#EF4444" stroke-opacity="0.6"/>
    <circle cx="275" cy="12" r="4.5" fill="#EF4444"/>
    <text x="287" y="16" fill="#FECACA" font-family="{FONT_SANS}" font-size="11.2" font-weight="700">STOP GATE (Human Decides)</text>

    <rect x="0" y="31" width="250" height="24" rx="12" fill="#1A1536" stroke="#A78BFA" stroke-opacity="0.55" stroke-dasharray="4 3"/>
    <circle cx="15" cy="43" r="4.5" fill="#A78BFA"/>
    <text x="27" y="47" fill="#DDD6FE" font-family="{FONT_SANS}" font-size="11.2" font-weight="700">Isolated Temp Scratch ($STAGE_DIR)</text>

    <rect x="260" y="31" width="242" height="24" rx="12" fill="#0A281A" stroke="#22C55E" stroke-opacity="0.55"/>
    <circle cx="275" cy="43" r="4.5" fill="#22C55E"/>
    <text x="287" y="47" fill="#86EFAC" font-family="{FONT_SANS}" font-size="11.2" font-weight="700">Reusable Deliverable Files</text>
  </g>

  <line x1="32" y1="86" x2="1208" y2="86" stroke="url(#pfHeaderLine)" stroke-width="1.5"/>

  <!-- ==================== PHASE 1 BAND ==================== -->
  <rect x="24" y="100" width="1192" height="218" rx="18" fill="#0B1325" fill-opacity="0.88" stroke="#38BDF8" stroke-opacity="0.32" stroke-width="1.4"/>
  <rect x="42" y="112" width="448" height="22" rx="11" fill="#0C243D" stroke="#38BDF8" stroke-opacity="0.5"/>
  <text x="266" y="127" text-anchor="middle" fill="#7DD3FC" font-family="{FONT_MONO}" font-size="11" font-weight="700">PRE-CODE · TASK 1 (STG 1-2) &amp; TASK 2 TEST LOCK (STG 3)</text>
  <text x="1198" y="127" text-anchor="end" fill="#94A3B8" font-family="{FONT_SANS}" font-size="11.8" font-weight="600">Step 0 (CLI &amp; Desktop): Open vs Confidential  ·  Zero solver code before tests are locked</text>

  <!-- Box 1: Task 1 (Stages 1-2) -->
  <g transform="translate(42, 144)">
    <rect x="0" y="0" width="352" height="160" rx="14" fill="#101C33" stroke="#38BDF8" stroke-opacity="0.6" stroke-width="1.5"/>
    <rect x="14" y="12" width="104" height="22" rx="11" fill="#0C2D48" stroke="#38BDF8" stroke-opacity="0.7"/>
    <text x="66" y="27" text-anchor="middle" fill="#7DD3FC" font-family="{FONT_MONO}" font-size="10.6" font-weight="800">TASK 1 · 1-2</text>
    <text x="338" y="27" text-anchor="end" fill="#93C5FD" font-family="{FONT_MONO}" font-size="10.8" font-weight="600">DESIGN.md</text>

    <text x="14" y="56" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="16" font-weight="800">Socratic Alignment &amp; Design</text>
    <text x="14" y="79" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="12.5" font-weight="500">• Surface modeling &amp; unit ambiguities</text>
    <text x="14" y="98" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="12.5" font-weight="500">• Technical + Plain Q&amp;A (+ Domain Pack)</text>
    <text x="14" y="117" fill="#CBD5E1" font-family="{FONT_SANS}" font-size="12.4" font-weight="500">• Save reusable DESIGN.md on disk</text>

    <rect x="12" y="127" width="328" height="24" rx="8" fill="#2A1219" stroke="#EF4444" stroke-opacity="0.75"/>
    <circle cx="25" cy="139" r="4.5" fill="#EF4444"/>
    <text x="36" y="143" fill="#FECACA" font-family="{FONT_SANS}" font-size="11.4" font-weight="700">STOP GATE 1 &amp; 2 — Approve DESIGN.md</text>
  </g>

  <!-- Arrow 1 -> 2 -->
  <line x1="396" y1="224" x2="438" y2="224" stroke="#38BDF8" stroke-width="2.4" marker-end="url(#arrSky)"/>

  <!-- Box 2: Stage 3a Uncover Physical Conditions -->
  <g transform="translate(444, 144)">
    <rect x="0" y="0" width="352" height="160" rx="14" fill="#101C33" stroke="#60A5FA" stroke-opacity="0.6" stroke-width="1.5"/>
    <rect x="14" y="12" width="102" height="22" rx="11" fill="#112449" stroke="#60A5FA" stroke-opacity="0.7"/>
    <text x="65" y="27" text-anchor="middle" fill="#93C5FD" font-family="{FONT_MONO}" font-size="10.6" font-weight="800">TASK 2 · 3a</text>
    <text x="338" y="27" text-anchor="end" fill="#93C5FD" font-family="{FONT_MONO}" font-size="10.8" font-weight="600">SPEC.md</text>

    <text x="14" y="56" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="16" font-weight="800">Uncover Physical Conditions</text>
    <text x="14" y="79" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="12.5" font-weight="500">• Bounds, conservation &amp; symmetries</text>
    <text x="14" y="98" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="12.5" font-weight="500">• Simple special cases &amp; nudge signs</text>
    <text x="14" y="117" fill="#CBD5E1" font-family="{FONT_SANS}" font-size="12.4" font-weight="500">• Optional private holdouts + Domain Pack</text>

    <rect x="12" y="127" width="328" height="24" rx="8" fill="#2A1219" stroke="#EF4444" stroke-opacity="0.75"/>
    <circle cx="25" cy="139" r="4.5" fill="#EF4444"/>
    <text x="36" y="143" fill="#FECACA" font-family="{FONT_SANS}" font-size="11.4" font-weight="700">STOP GATE 3a — Human rules SPEC.md</text>
  </g>

  <!-- Arrow 2 -> 3 -->
  <line x1="798" y1="224" x2="840" y2="224" stroke="#60A5FA" stroke-width="2.4" marker-end="url(#arrBlue)"/>

  <!-- Box 3: Stage 3b Lock Physics Tests First -->
  <g transform="translate(846, 144)">
    <rect x="0" y="0" width="352" height="160" rx="14" fill="#101C33" stroke="#818CF8" stroke-opacity="0.65" stroke-width="1.5"/>
    <rect x="14" y="12" width="102" height="22" rx="11" fill="#1B1D4A" stroke="#818CF8" stroke-opacity="0.75"/>
    <text x="65" y="27" text-anchor="middle" fill="#C7D2FE" font-family="{FONT_MONO}" font-size="10.6" font-weight="800">TASK 2 · 3b</text>
    <text x="338" y="27" text-anchor="end" fill="#C7D2FE" font-family="{FONT_MONO}" font-size="10.8" font-weight="600">SHA-256 Lock</text>

    <text x="14" y="56" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="16" font-weight="800">Lock test_physics.py First</text>
    <text x="14" y="79" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="12.5" font-weight="500">• Human writes OR audits line by line</text>
    <text x="14" y="98" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="12.5" font-weight="500">• Zero solver code written yet</text>
    <text x="14" y="117" fill="#CBD5E1" font-family="{FONT_SANS}" font-size="12.4" font-weight="500">• Hash-locked (AI forbidden to edit)</text>

    <rect x="12" y="127" width="328" height="24" rx="8" fill="#2A1219" stroke="#EF4444" stroke-opacity="0.75"/>
    <circle cx="25" cy="139" r="4.5" fill="#EF4444"/>
    <text x="36" y="143" fill="#FECACA" font-family="{FONT_SANS}" font-size="11.4" font-weight="700">STOP GATE 3b — Rigorously lock tests</text>
  </g>

  <!-- Inter-Phase Connector 1 -> 2 -->
  <path d="M 1022 318 L 1022 338 Q 1022 342 1018 342 L 190 342 Q 186 342 186 346 L 186 361" fill="none" stroke="#818CF8" stroke-width="2.3" marker-end="url(#arrIndigo)"/>
  <rect x="430" y="330" width="380" height="24" rx="12" fill="#151C38" stroke="#818CF8" stroke-opacity="0.75"/>
  <text x="620" y="346" text-anchor="middle" fill="#C7D2FE" font-family="{FONT_MONO}" font-size="11" font-weight="700">Locked tests/test_physics.py  --&gt;  Stage 4 Build</text>

  <!-- ==================== PHASE 2 BAND ==================== -->
  <rect x="24" y="366" width="1192" height="244" rx="18" fill="#0B1325" fill-opacity="0.88" stroke="#A78BFA" stroke-opacity="0.38" stroke-width="1.4"/>
  <rect x="42" y="378" width="490" height="22" rx="11" fill="#221740" stroke="#A78BFA" stroke-opacity="0.55"/>
  <text x="287" y="393" text-anchor="middle" fill="#DDD6FE" font-family="{FONT_MONO}" font-size="11" font-weight="700">BUILD &amp; DECOUPLED BREAKER · TASK 2 (STG 4) &amp; TASK 3 (STG 5)</text>
  <text x="1198" y="393" text-anchor="end" fill="#94A3B8" font-family="{FONT_SANS}" font-size="11.8" font-weight="600">Solvers NEVER write or summarize the exam  ·  Blank Examiner writes AUDIT_REPORT.md verbatim</text>

  <!-- Stage 4 -->
  <g transform="translate(42, 410)">
    <rect x="0" y="0" width="310" height="186" rx="14" fill="#101C33" stroke="#F97316" stroke-opacity="0.65" stroke-width="1.5"/>
    <rect x="14" y="12" width="98" height="22" rx="11" fill="#331A0C" stroke="#F97316" stroke-opacity="0.75"/>
    <text x="63" y="27" text-anchor="middle" fill="#FDBA74" font-family="{FONT_MONO}" font-size="10.6" font-weight="800">TASK 2 · 4</text>
    <text x="296" y="27" text-anchor="end" fill="#FDBA74" font-family="{FONT_MONO}" font-size="10.8" font-weight="600">git worktree</text>

    <text x="14" y="55" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="15.6" font-weight="800">Worktree Solver Build</text>
    <text x="14" y="77" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="12.2" font-weight="500">• 2-4 concise slices (TICKETS.md)</text>
    <text x="14" y="96" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="12.2" font-weight="500">• Verify test SHA-256 untouched</text>
    <text x="14" y="115" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="12.2" font-weight="500">• Fresh pytest pass against solver</text>
    <text x="14" y="134" fill="#FDE68A" font-family="{FONT_SANS}" font-size="11.9" font-weight="600">• Flaw found? Ask human to roll back</text>

    <rect x="12" y="148" width="286" height="26" rx="8" fill="#0A2619" stroke="#22C55E" stroke-opacity="0.6"/>
    {render_status_badge(True, 20, 152, 18)}
    <text x="45" y="165" fill="#86EFAC" font-family="{FONT_SANS}" font-size="11.2" font-weight="700">SPEC + Tests + TICKETS + Solver</text>
  </g>

  <!-- Arrow 4 -> Stage 5 -->
  <line x1="354" y1="503" x2="394" y2="503" stroke="#F97316" stroke-width="2.4" marker-end="url(#arrOrange)"/>

  <!-- Stage 5 Breaker Engine Container (Engine 1 vs Engine 2) -->
  <g transform="translate(400, 410)">
    <rect x="0" y="0" width="798" height="186" rx="14" fill="#12162E" stroke="#A78BFA" stroke-opacity="0.9" stroke-width="2" stroke-dasharray="7 4"/>
    <rect x="14" y="11" width="194" height="22" rx="11" fill="#27194A" stroke="#A78BFA" stroke-opacity="0.8"/>
    <text x="111" y="26" text-anchor="middle" fill="#DDD6FE" font-family="{FONT_MONO}" font-size="10.6" font-weight="800">TASK 3 · STG 5 BREAKER</text>
    <text x="782" y="26" text-anchor="end" fill="#C4B5FD" font-family="{FONT_MONO}" font-size="10.4" font-weight="600">$STAGE_DIR Scratch  ·  STOP GATE 4 SHA-256 Sandbox if Confidential</text>

    <!-- Left Engine [1]: Default Host Blank Examiner -->
    <rect x="16" y="42" width="372" height="130" rx="11" fill="#16213A" stroke="#38BDF8" stroke-opacity="0.55"/>
    <text x="28" y="63" fill="#7DD3FC" font-family="{FONT_SANS}" font-size="13.0" font-weight="800">Engine [1] · Default: Host Blank Examiner</text>
    <text x="28" y="84" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="11.7">• Host 0-context sub-agent (0 CLI setup)</text>
    <text x="28" y="103" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="11.7">• 1. Inject solver mutants -&gt; test alarm check</text>
    <text x="28" y="122" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="11.7">• 2. Author tricky exam -&gt; check invariants</text>
    <text x="28" y="156" fill="#93C5FD" font-family="{FONT_MONO}" font-size="10.3" font-weight="700">Writes AUDIT_REPORT.md verbatim (0 Main AI bias)</text>

    <!-- Right Engine [2]: Multi-Family Blind Solve + Neutral Examiner -->
    <rect x="406" y="42" width="376" height="130" rx="11" fill="#1C1A36" stroke="#F59E0B" stroke-opacity="0.6"/>
    <text x="418" y="63" fill="#FDE68A" font-family="{FONT_SANS}" font-size="13.0" font-weight="800">Engine [2] · Multi-Family + Blank Examiner</text>
    <text x="418" y="84" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="11.7">• 5a: Blind families code ref_i ONLY (0 exam!)</text>
    <text x="418" y="103" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="11.7">• 5b: Distinct CLI / blank agent runs exam</text>
    <text x="418" y="122" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="11.7">• Runs solver vs ref_i head-to-head + Mutants</text>
    <text x="418" y="156" fill="#FDBA74" font-family="{FONT_MONO}" font-size="10.3" font-weight="700">Writes AUDIT_REPORT.md verbatim (0 self-grading)</text>
  </g>

  <!-- Inter-Phase Connector 2 -> 3 (shifted right so Stage 6 -> Stage 5 return arrow rises cleanly at x=486) -->
  <path d="M 983 610 L 983 630 Q 983 634 979 634 L 224 634 Q 220 634 220 638 L 220 653" fill="none" stroke="#14B8A6" stroke-width="2.3" marker-end="url(#arrTeal)"/>
  <rect x="546" y="622" width="420" height="24" rx="12" fill="#0F262C" stroke="#14B8A6" stroke-opacity="0.75"/>
  <text x="756" y="638" text-anchor="middle" fill="#99F6E4" font-family="{FONT_MONO}" font-size="10.8" font-weight="700">Verbatim AUDIT_REPORT.md  --&gt;  Stage 6 Fix &amp; Ruling</text>

  <!-- ==================== PHASE 3 BAND ==================== -->
  <rect x="24" y="658" width="1192" height="228" rx="18" fill="#091620" fill-opacity="0.9" stroke="#22C55E" stroke-opacity="0.38" stroke-width="1.4"/>
  <rect x="42" y="670" width="326" height="22" rx="11" fill="#0A2E1D" stroke="#22C55E" stroke-opacity="0.55"/>
  <text x="205" y="685" text-anchor="middle" fill="#86EFAC" font-family="{FONT_MONO}" font-size="10.6" font-weight="700">TASK 3 CLOSURE (STG 6-7) &amp; DOMAIN PACKS</text>
  <text x="1198" y="685" text-anchor="end" fill="#94A3B8" font-family="{FONT_SANS}" font-size="11.4" font-weight="600">All rollbacks &amp; re-audits ask the human first — re-run if needed, or pass straight through</text>

  <!-- Stage 6 -> Stage 5 Optional Re-Audit Return Arrow (dark bridge over Teal rail) -->
  <path d="M 398 722 L 416 722 Q 421 722 421 717 L 421 686 Q 421 681 426 681 L 481 681 Q 486 681 486 676 L 486 601" fill="none" stroke="#091122" stroke-width="6.5"/>
  <path d="M 398 722 L 416 722 Q 421 722 421 717 L 421 686 Q 421 681 426 681 L 481 681 Q 486 681 486 676 L 486 601" fill="none" stroke="#F59E0B" stroke-width="2" stroke-dasharray="5 4" marker-end="url(#arrAmber)"/>
  <rect x="380" y="670" width="246" height="22" rx="11" fill="#231910" stroke="#F59E0B" stroke-opacity="0.85"/>
  <text x="503" y="684.5" text-anchor="middle" fill="#FDE68A" font-family="{FONT_MONO}" font-size="9.9" font-weight="700">Ask Human: Re-Audit Stg 5? (If Yes)</text>

  <!-- Stage 6: Remediation & Human-Decided Re-Audit / Rollback -->
  <g transform="translate(42, 700)">
    <rect x="0" y="0" width="356" height="144" rx="14" fill="#101E2E" stroke="#14B8A6" stroke-opacity="0.65" stroke-width="1.5"/>
    <rect x="14" y="12" width="98" height="22" rx="11" fill="#0D2E30" stroke="#14B8A6" stroke-opacity="0.75"/>
    <text x="63" y="27" text-anchor="middle" fill="#5EEAD4" font-family="{FONT_MONO}" font-size="10.6" font-weight="800">TASK 3 · 6</text>
    <text x="342" y="27" text-anchor="end" fill="#5EEAD4" font-family="{FONT_MONO}" font-size="10.5" font-weight="600">AUDIT_REPORT.md</text>

    <text x="14" y="56" fill="#F8FAFC" font-family="{FONT_SANS}" font-size="15.6" font-weight="800">Fix &amp; Ask Human: Re-Audit?</text>
    <text x="14" y="79" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="12.1" font-weight="500">• Pin gaps in test_adversarial_cases.py</text>
    <text x="14" y="99" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="12.1" font-weight="500">• Ask human: re-run Stg 5 OR pass to Stg 7</text>
    <text x="14" y="119" fill="#FDE68A" font-family="{FONT_SANS}" font-size="12.0" font-weight="600">• Ask human if Task 2 / 1 rollback is needed</text>
  </g>

  <!-- Arrow 6 -> STOP GATE 5 (Stage 7) -->
  <line x1="400" y1="772" x2="438" y2="772" stroke="#14B8A6" stroke-width="2.4" marker-end="url(#arrTeal)"/>

  <!-- STOP GATE 5 (Stage 7): Mandatory Human Code-Reading & Holdouts -->
  <g transform="translate(444, 700)">
    <rect x="0" y="0" width="352" height="144" rx="14" fill="#1A1522" stroke="#F59E0B" stroke-opacity="0.75" stroke-width="1.6"/>
    <rect x="14" y="12" width="116" height="22" rx="11" fill="#3A151D" stroke="#EF4444" stroke-opacity="0.85"/>
    <text x="72" y="27" text-anchor="middle" fill="#FECACA" font-family="{FONT_MONO}" font-size="10.5" font-weight="800">STOP GATE 5 · 7</text>
    <text x="338" y="27" text-anchor="end" fill="#FDE68A" font-family="{FONT_MONO}" font-size="10.5" font-weight="700">Human Closure</text>

    <text x="14" y="56" fill="#FEF3C7" font-family="{FONT_SANS}" font-size="15.6" font-weight="800">You Read Code &amp; Holdouts</text>
    <text x="14" y="79" fill="#FDE68A" font-family="{FONT_SANS}" font-size="12.1" font-weight="600">• Read Eq-&gt;file:line &amp; 6-col library table</text>
    <text x="14" y="99" fill="#E2E8F0" font-family="{FONT_SANS}" font-size="12.1" font-weight="500">• Run private .physgate_local/holdout/ off-AI</text>
    <text x="14" y="119" fill="#CBD5E1" font-family="{FONT_SANS}" font-size="12.0" font-weight="500">• "Tests passed" alone NEVER closes Task 3</text>
  </g>

  <!-- Arrow STOP GATE 5 -> Done & Domain Packs -->
  <line x1="798" y1="772" x2="836" y2="772" stroke="#22C55E" stroke-width="2.4" marker-end="url(#arrGreen)"/>

  <!-- Final Signed Closure + Standalone/Pluggable [4] Domain & Topic Packs -->
  <g transform="translate(842, 700)">
    <rect x="0" y="0" width="356" height="144" rx="14" fill="#0C2119" stroke="#22C55E" stroke-opacity="0.8" stroke-width="1.8"/>
    <rect x="14" y="12" width="166" height="22" rx="11" fill="#14532D" stroke="#22C55E" stroke-opacity="0.85"/>
    <text x="97" y="27" text-anchor="middle" fill="#86EFAC" font-family="{FONT_MONO}" font-size="10.2" font-weight="800">CLOSED + [4] PACKS</text>
    <text x="342" y="27" text-anchor="end" fill="#86EFAC" font-family="{FONT_MONO}" font-size="10.5" font-weight="700">Local or PR</text>

    <rect x="12" y="42" width="332" height="26" rx="8" fill="url(#pfDoneGrad)" stroke="#22C55E" stroke-opacity="0.9"/>
    {render_status_badge(True, 20, 46, 18)}
    <text x="44" y="59.5" fill="#DCFCE7" font-family="{FONT_SANS}" font-size="10.9" font-weight="800">Task 3 Closed: Code &amp; 6-col table verified</text>

    <text x="14" y="88" fill="#86EFAC" font-family="{FONT_SANS}" font-size="12.2" font-weight="800">[4] Domain &amp; Topic Packs (Run Anytime):</text>
    <text x="14" y="108" fill="#DCFCE7" font-family="{FONT_SANS}" font-size="11.4" font-weight="500">• Shipped: general/equation-xray &amp; atmosphere</text>
    <text x="14" y="127" fill="#BBF7D0" font-family="{FONT_SANS}" font-size="11.4" font-weight="600">• Distill pitfalls -&gt; keep local OR open PR</text>
  </g>

  <!-- Stage 7 (STOP GATE 5) -> Stage 6 Optional Loopback Rail -->
  <path d="M 620 844 L 620 865 Q 620 869 616 869 L 224 869 Q 220 869 220 865 L 220 848" fill="none" stroke="#F59E0B" stroke-width="1.8" stroke-dasharray="5 4" marker-end="url(#arrAmber)"/>
  <rect x="256" y="857" width="332" height="21" rx="10.5" fill="#231910" stroke="#F59E0B" stroke-opacity="0.8"/>
  <text x="422" y="871" text-anchor="middle" fill="#FDE68A" font-family="{FONT_MONO}" font-size="10.0" font-weight="700">Issue at Gate 5? Ask Human --&gt; Loop to Stg 6</text>
  <rect x="652" y="857" width="546" height="21" rx="10.5" fill="#1E1630" stroke="#A78BFA" stroke-opacity="0.7"/>
  <text x="925" y="871" text-anchor="middle" fill="#DDD6FE" font-family="{FONT_MONO}" font-size="10.0" font-weight="700">Unified Rule: Every Jump / Rollback Asks Human First (Pass or Roll Back)</text>
</svg>
'''


def main() -> None:
    root = pathlib.Path(__file__).resolve().parents[1]
    assets = root / "assets"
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
    print(f"Generated and XML-validated {len(outputs)} conceptual SVGs in {assets}")


if __name__ == "__main__":
    main()
