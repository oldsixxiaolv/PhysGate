"""Render the crisp HD (1440x750) 12-second PhysGate visual story GIF (`assets/physgate_story.gif`).

Ultra-clean, large-type storytelling (zero dense paragraphs — scannable in 1.5s per scene).
"""

from __future__ import annotations

import math
import pathlib
import subprocess
import sys
import tempfile
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from generate_readme_svgs import SPRITES  # noqa: E402

SCALE = 1.5
W, H, FPS = int(960 * SCALE), int(500 * SCALE), 16


def S(v: float) -> int:
    return int(round(v * SCALE))


def B(x0: float, y0: float, x1: float, y1: float) -> tuple[int, int, int, int]:
    return (S(x0), S(y0), S(x1), S(y1))


@lru_cache(maxsize=32)
def get_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    px = S(size)
    for path, idx in [
        ("/System/Library/Fonts/PingFang.ttc", 2 if bold else 0),
        ("/System/Library/Fonts/STHeiti Medium.ttc", 0),
        ("/System/Library/Fonts/Helvetica.ttc", 1 if bold else 0),
    ]:
        p = pathlib.Path(path)
        if p.exists():
            try:
                return ImageFont.truetype(str(p), size=px, index=idx)
            except Exception:
                continue
    return ImageFont.load_default()


@lru_cache(maxsize=16)
def load_brand_icon(brand: str, size: int) -> Image.Image:
    sz = S(size)
    icons_dir = pathlib.Path(__file__).resolve().parents[1] / "assets" / "icons"
    im = Image.open(icons_dir / ("codex_badge.png" if brand == "codex" else f"{brand}.png")).convert("RGBA")
    if brand in ("claude", "gemini"):
        badge = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
        d = ImageDraw.Draw(badge)
        bg = (39, 23, 19, 245) if brand == "claude" else (17, 28, 53, 245)
        edge = (217, 119, 87, 195) if brand == "claude" else (96, 165, 250, 195)
        d.rounded_rectangle((0, 0, sz - 1, sz - 1), radius=max(6, sz // 4), fill=bg, outline=edge, width=2)
        pad = max(4, int(sz * 0.14))
        badge.alpha_composite(im.resize((sz - 2 * pad, sz - 2 * pad), Image.Resampling.LANCZOS), (pad, pad))
        return badge
    return im.resize((sz, sz), Image.Resampling.LANCZOS)


def draw_status_badge(img: Image.Image, ok: bool, x: float, y: float, size: int = 24) -> None:
    sz = S(size)
    hi = sz * 3
    tile = Image.new("RGBA", (hi, hi), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)
    w = max(6, int(hi * 0.14))
    if ok:
        d.rounded_rectangle((3, 3, hi - 4, hi - 4), radius=int(hi * 0.28), fill=(22, 163, 74, 255), outline=(134, 239, 172, 255), width=4)
        d.line([(hi * 0.23, hi * 0.53), (hi * 0.43, hi * 0.73), (hi * 0.78, hi * 0.29)], fill=(255, 255, 255, 255), width=w, joint="curve")
    else:
        d.rounded_rectangle((3, 3, hi - 4, hi - 4), radius=int(hi * 0.28), fill=(220, 38, 38, 255), outline=(252, 165, 165, 255), width=4)
        q1, q2 = hi * 0.28, hi * 0.72
        d.line([(q1, q1), (q2, q2)], fill=(255, 255, 255, 255), width=w)
        d.line([(q2, q1), (q1, q2)], fill=(255, 255, 255, 255), width=w)
    img.alpha_composite(tile.resize((sz, sz), Image.Resampling.LANCZOS), (S(x), S(y)))


def draw_sprite(draw: ImageDraw.ImageDraw, name: str, x: float, y: float, scale: int = 6, blink: bool = False) -> None:
    grid, palette = SPRITES[name]
    sc = S(scale)
    x0, y0 = S(x), S(y)
    for r, row in enumerate(grid):
        for c, ch in enumerate(row):
            if ch == ".":
                continue
            px, py = x0 + c * sc, y0 + r * sc
            if ch == "E" and blink:
                draw.rectangle([px, py + sc // 2, px + sc, py + sc // 2 + max(2, sc // 4)], fill=palette[ch])
            else:
                draw.rectangle([px, py, px + sc - 1, py + sc - 1], fill=palette[ch])


def draw_brand_nametag(img: Image.Image, draw: ImageDraw.ImageDraw, brand: str, label: str, x: float, y: float, color: str) -> None:
    img.alpha_composite(load_brand_icon(brand, 26), (S(x), S(y)))
    draw.text((S(x + 34), S(y + 3)), label, fill=color, font=get_font(16, bold=True))


def base_canvas(act_idx: int, title: str, progress: float) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGBA", (W, H), (10, 16, 30, 255))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle(B(12, 12, 948, 488), radius=S(22), fill=(14, 22, 40, 255), outline=(38, 56, 86, 255), width=3)
    for i in range(4):
        px = 28 + i * 52
        col = "#38BDF8" if i == act_idx else ("#22C55E" if i < act_idx else "#24344E")
        draw.rounded_rectangle(B(px, 26, px + 44, 34), radius=S(4), fill=col)
    draw.text((S(248), S(18)), title, fill="#F8FAFC", font=get_font(18, bold=True))
    bar_w = int(904 * progress)
    draw.rounded_rectangle(B(28, 476, 932, 482), radius=S(3), fill="#1E293B")
    if bar_w > 6:
        draw.rounded_rectangle(B(28, 476, 28 + bar_w, 482), radius=S(3), fill="#38BDF8")
    return img, draw


def scene_1_qa(t: float) -> Image.Image:
    """Before vs. After: Ordinary AI guesses blindly vs. PhysGate aligns physics first."""
    img, draw = base_canvas(0, "1 · Stop Guessing — Align Physics First (STOP GATE 1 & 2)", t * 0.25)
    bob, blink = 3 * math.sin(t * math.tau * 2), 0.46 < (t % 0.5)

    # LEFT: Ordinary AI
    draw.rounded_rectangle(B(28, 56, 434, 456), radius=S(18), fill=(28, 15, 23, 255), outline="#EF4444", width=3)
    draw_status_badge(img, False, 48, 72, 28)
    draw.text((S(86), S(75)), "Ordinary AI", fill="#FCA5A5", font=get_font(19, bold=True))

    draw.rounded_rectangle(B(48, 122, 414, 246), radius=S(14), fill=(44, 19, 28, 255), outline="#F87171", width=2)
    draw.text((S(66), S(142)), '"I\'ll guess the units & BCs', fill="#FECACA", font=get_font(17, bold=True))
    draw.text((S(66), S(178)), ' and write 500 lines now!"', fill="#FECACA", font=get_font(17, bold=True))

    for i, txt in enumerate(["Runs fine, physics is wrong", "Tests rubber-stamp wrong code"]):
        draw.rounded_rectangle(B(48, 276 + i * 74, 414, 336 + i * 74), radius=S(12), fill=(38, 14, 21, 255), outline="#DC2626", width=2)
        draw_status_badge(img, False, 64, 294 + i * 74, 24)
        draw.text((S(100), S(295 + i * 74)), txt, fill="#FCA5A5", font=get_font(15, bold=True))

    # RIGHT: PhysGate
    draw.rounded_rectangle(B(454, 56, 932, 456), radius=S(18), fill=(13, 29, 38, 255), outline="#22C55E", width=3)
    draw_status_badge(img, True, 474, 72, 28)
    draw.text((S(512), S(75)), "/physgate-init + /physgate-design", fill="#86EFAC", font=get_font(17, bold=True))
    draw_brand_nametag(img, draw, "claude", "physgate/<task>/ · YOU rule", 476, 118, "#FDBA74")
    draw_sprite(draw, "claude", 844, 102 + bob, scale=3.5, blink=blink)

    qs = [
        ("Q1", "Steady-state or transient?", "Instant balance, or evolving in time?", 0.08),
        ("Q2", "Boundary fluxes & units?", "What crosses the edges, in what units?", 0.36),
        ("Q3", "Which laws must hold?", "Conservation, bounds & symmetries", 0.64),
    ]
    for idx, (qtag, tech_s, plain_s, th) in enumerate(qs):
        qy = 166 + idx * 92
        if t >= th:
            draw.rounded_rectangle(B(474, qy, 912, qy + 78), radius=S(12), fill=(19, 36, 56, 255), outline="#38BDF8", width=3)
            draw.rounded_rectangle(B(488, qy + 14, 536, qy + 42), radius=S(8), fill="#0284C7")
            draw.text((S(499), S(qy + 18)), qtag, fill="#FFFFFF", font=get_font(15, bold=True))
            draw.text((S(550), S(qy + 14)), tech_s, fill="#F8FAFC", font=get_font(15, bold=True))
            draw.text((S(550), S(qy + 44)), plain_s, fill="#FDE68A", font=get_font(13, bold=True))
            if t >= th + 0.16:
                draw_status_badge(img, True, 874, qy + 24, 24)
        else:
            draw.rounded_rectangle(B(474, qy, 912, qy + 78), radius=S(12), fill=(15, 25, 42, 255), outline="#1E293B", width=2)
    return img


def scene_2_lock_and_build(t: float) -> Image.Image:
    """Lock tests BEFORE coding, then build directly and verify."""
    img, draw = base_canvas(1, "2 · Lock Physics Tests BEFORE Coding (STOP GATE 3a / 3b)", 0.25 + t * 0.25)
    bob = 3 * math.sin(t * math.tau * 2)

    draw.rounded_rectangle(B(28, 56, 424, 456), radius=S(18), fill=(16, 28, 46, 255), outline="#38BDF8", width=3)
    draw.text((S(48), S(74)), "Step 1: YOU Lock Tests First", fill="#7DD3FC", font=get_font(17, bold=True))
    draw_sprite(draw, "human", 84, 118 + bob, scale=5.5)
    draw_sprite(draw, "claude", 248, 124 - bob, scale=5.5)

    for i, (ft, fsub) in enumerate([
        ("Physics Contract (SPEC.md)", "Bounds, conservation & exact limits"),
        ("Human-Locked test_physics.py", "SHA-256 frozen BEFORE 1 line of code"),
    ]):
        fy = 248 + i * 94
        draw.rounded_rectangle(B(46, fy, 406, fy + 76), radius=S(12), fill=(11, 20, 36, 255), outline="#22C55E", width=2)
        draw_status_badge(img, True, 62, fy + 25, 26)
        draw.text((S(100), S(fy + 14)), ft, fill="#DCFCE7", font=get_font(15, bold=True))
        draw.text((S(100), S(fy + 42)), fsub, fill="#94A3B8", font=get_font(13))

    draw.rounded_rectangle(B(446, 56, 932, 456), radius=S(18), fill=(22, 24, 42, 255), outline="#F97316", width=3)
    draw_brand_nametag(img, draw, "claude", "Step 2: Direct Solver Build", 468, 72, "#FDBA74")

    for idx, (lname, ldesc) in enumerate([
        ("Implement Concise Solver", "Readable in one sitting"),
        ("Verify Zero Test Tampering", "gate.py verify (SHA-256 unchanged)"),
        ("Pass Locked Physics Suite", "Fresh pytest pass on live solver"),
    ]):
        ly = 132 + idx * 86
        prog = min(1.0, max(0.08, (t - idx * 0.14) / 0.62))
        draw.rounded_rectangle(B(466, ly, 912, ly + 72), radius=S(12), fill=(17, 26, 46, 255), outline="#D97757", width=2)
        draw_sprite(draw, "claude", 480, ly + 15 + (bob if idx % 2 == 0 else -bob), scale=3)
        draw.text((S(538), S(ly + 10)), lname, fill="#F8FAFC", font=get_font(15, bold=True))
        draw.text((S(538), S(ly + 32)), ldesc, fill="#94A3B8", font=get_font(12))
        draw.rounded_rectangle(B(538, ly + 53, 864, ly + 62), radius=S(4), fill="#0F172A")
        draw.rounded_rectangle(B(538, ly + 53, 538 + 326 * prog, ly + 62), radius=S(4), fill="#22C55E" if prog >= 0.99 else "#F97316")
        if prog >= 0.99:
            draw_status_badge(img, True, 874, ly + 22, 26)

    draw.rounded_rectangle(B(466, 396, 912, 440), radius=S(11), fill=(10, 38, 25, 255), outline="#22C55E", width=2)
    draw_status_badge(img, True, 480, 407, 22)
    draw.text((S(512), S(409)), "Saved: SPEC.md + Locked Tests + Solver", fill="#86EFAC", font=get_font(14, bold=True))
    return img


def scene_3_audit(t: float) -> Image.Image:
    """Solvers never grade themselves: Parallel Blind Solvers + Blank Examiner."""
    img, draw = base_canvas(2, "3 · Independent Exam — No Self-Grading (STOP GATE 4)", 0.50 + t * 0.25)
    bob = 3 * math.sin(t * math.tau * 2)

    draw.rounded_rectangle(B(28, 56, 250, 456), radius=S(18), fill=(36, 16, 24, 255), outline="#EF4444", width=3)
    draw_status_badge(img, False, 46, 72, 26)
    draw.text((S(82), S(75)), "No Self-Grade", fill="#FCA5A5", font=get_font(16, bold=True))
    draw_brand_nametag(img, draw, "claude", "Claude", 76, 126, "#FDBA74")
    draw_sprite(draw, "claude", 84, 174 + bob, scale=6)
    for i, ln in enumerate(["Solver-writers", "NEVER write or", "grade the exam!"]):
        draw.text((S(54), S(294 + i * 34)), ln, fill="#FECACA", font=get_font(15, bold=True))

    draw.rounded_rectangle(B(268, 56, 650, 456), radius=S(18), fill=(16, 26, 48, 255), outline="#60A5FA", width=3)
    draw.text((S(288), S(74)), "Parallel Blind Solvers (Optional)", fill="#93C5FD", font=get_font(16, bold=True))
    for bx, bg, st, brand, nm, tc, dy, role, rc in [
        (286, (20, 33, 61, 255), "#60A5FA", "gemini", "Gemini", "#93C5FD", -bob, "Blind Solver", "#DBEAFE"),
        (468, (18, 36, 46, 255), "#34D399", "codex", "Codex", "#6EE7B7", bob, "Blind / Exam", "#D1FAE5"),
    ]:
        draw.rounded_rectangle(B(bx, 114, bx + 164, 294), radius=S(14), fill=bg, outline=st, width=2)
        draw_brand_nametag(img, draw, brand, nm, bx + 26, 126, tc)
        draw_sprite(draw, brand, bx + 38, 168 + dy, scale=5)
        draw.text((S(bx + 30), S(258)), role, fill=rc, font=get_font(13, bold=True))

    draw.rounded_rectangle(B(286, 314, 632, 438), radius=S(12), fill=(11, 19, 35, 255), outline="#EF4444", width=2)
    draw_status_badge(img, True, 302, 332, 22)
    draw.text((S(334), S(333)), "STOP GATE 4: Sandbox if Confidential", fill="#FECACA", font=get_font(13, bold=True))
    draw_status_badge(img, True, 302, 384, 22)
    draw.text((S(334), S(385)), "After fix -> Ask Human: Re-audit?", fill="#FDE68A", font=get_font(13, bold=True))

    draw.rounded_rectangle(B(668, 56, 932, 456), radius=S(18), fill=(24, 19, 38, 255), outline="#A78BFA", width=3)
    draw.text((S(688), S(74)), "Neutral Examiner", fill="#DDD6FE", font=get_font(17, bold=True))
    draw_sprite(draw, "clerk", 756, 116 + bob, scale=5.5)
    draw.rounded_rectangle(B(686, 214, 914, 438), radius=S(12), fill=(15, 20, 32, 255), outline="#F59E0B", width=2)
    draw.text((S(704), S(228)), "AUDIT_REPORT.md", fill="#FDE68A", font=get_font(15, bold=True))
    for i, pt in enumerate(["1. Inject fake bugs", "2. Tricky exam cases", "3. Raw, zero filtering"]):
        if t >= i * 0.22:
            draw_status_badge(img, True, 704, 276 + i * 48, 22)
            draw.text((S(736), S(277 + i * 48)), pt, fill="#FEF3C7", font=get_font(14, bold=True))
    return img


def scene_4_delivery(t: float) -> Image.Image:
    """Human Sign-Off (STOP GATE 5) & Portable Subfield Packs."""
    img, draw = base_canvas(3, "4 · You Sign Off (STOP GATE 5) + Subfield Packs", 0.75 + t * 0.25)
    cast_y = 108 - abs(6 * math.sin(t * math.tau * 2))

    draw.rounded_rectangle(B(28, 56, 932, 246), radius=S(18), fill=(13, 33, 29, 255), outline="#22C55E", width=3)
    for bx, brand, nm, tc in [(88, "claude", "Claude", "#FDBA74"), (316, "gemini", "Gemini", "#93C5FD"), (544, "codex", "Codex", "#6EE7B7")]:
        draw_brand_nametag(img, draw, brand, nm, bx, 68, tc)
        draw_sprite(draw, brand, bx - 2, cast_y, scale=6)
    draw.text((S(782), S(72)), "You", fill="#7DD3FC", font=get_font(17, bold=True))
    draw_sprite(draw, "human", 764, cast_y, scale=6)

    for i, (ct, l1, l2) in enumerate([
        ("STOP GATE 5", "Read equations in code", "& run private holdouts"),
        ("Equation X-Ray", "Audit any existing script", "-> EQUATION_CHECK.md"),
        ("Subfield Packs", "Atmosphere + your field", "Keep local or open PR"),
    ]):
        cx = 28 + i * 306
        draw.rounded_rectangle(B(cx, 268, cx + 292, 456), radius=S(16), fill=(16, 27, 46, 255), outline="#22C55E", width=3)
        draw_status_badge(img, True, cx + 22, 290, 28)
        draw.text((S(cx + 62), S(292)), ct, fill="#86EFAC", font=get_font(18, bold=True))
        draw.text((S(cx + 24), S(350)), l1, fill="#F8FAFC", font=get_font(15, bold=True))
        draw.text((S(cx + 24), S(384)), l2, fill="#94A3B8", font=get_font(14, bold=True))
    return img


def render_story(gif_path: pathlib.Path) -> None:
    counts = [48, 48, 48, 48]
    funcs = [scene_1_qa, scene_2_lock_and_build, scene_3_audit, scene_4_delivery]
    with tempfile.TemporaryDirectory() as tmp:
        tdir = pathlib.Path(tmp)
        fidx = 0
        for count, fn in zip(counts, funcs):
            for k in range(count):
                fn(k / max(1, count - 1)).convert("RGB").save(tdir / f"frame_{fidx:04d}.png")
                fidx += 1
        pal = tdir / "palette.png"
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(tdir / "frame_%04d.png"), "-vf", "palettegen=max_colors=256:stats_mode=diff", str(pal)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        subprocess.run(
            [
                "ffmpeg", "-y", "-framerate", str(FPS), "-i", str(tdir / "frame_%04d.png"), "-i", str(pal),
                "-lavfi", "paletteuse=dither=none:diff_mode=rectangle", str(gif_path),
            ],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )


def main() -> None:
    out = pathlib.Path(__file__).resolve().parents[1] / "assets" / "physgate_story.gif"
    render_story(out)
    print(f"Rendered HD {W}x{H} {out.name}: {out.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
