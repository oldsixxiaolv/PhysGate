"""Render the conceptual 12-second PhysGate animated story GIF (`assets/physgate_story.gif`)."""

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

W, H, FPS = 960, 500, 20


@lru_cache(maxsize=32)
def get_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    for path, idx in [
        ("/System/Library/Fonts/PingFang.ttc", 2 if bold else 0),
        ("/System/Library/Fonts/STHeiti Medium.ttc", 0),
        ("/System/Library/Fonts/Helvetica.ttc", 1 if bold else 0),
    ]:
        p = pathlib.Path(path)
        if p.exists():
            try:
                return ImageFont.truetype(str(p), size=size, index=idx)
            except Exception:
                continue
    return ImageFont.load_default()


@lru_cache(maxsize=16)
def load_brand_icon(brand: str, size: int) -> Image.Image:
    icons_dir = pathlib.Path(__file__).resolve().parents[1] / "assets" / "icons"
    im = Image.open(icons_dir / ("codex_badge.png" if brand == "codex" else f"{brand}.png")).convert("RGBA")
    if brand in ("claude", "gemini"):
        badge = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        d = ImageDraw.Draw(badge)
        bg = (39, 23, 19, 245) if brand == "claude" else (17, 28, 53, 245)
        edge = (217, 119, 87, 180) if brand == "claude" else (96, 165, 250, 180)
        d.rounded_rectangle((0, 0, size - 1, size - 1), radius=max(4, size // 4), fill=bg, outline=edge, width=1)
        pad = max(3, int(size * 0.14))
        badge.alpha_composite(im.resize((size - 2 * pad, size - 2 * pad), Image.Resampling.LANCZOS), (pad, pad))
        return badge
    return im.resize((size, size), Image.Resampling.LANCZOS)


def draw_status_badge(img: Image.Image, ok: bool, x: int, y: int, size: int = 24) -> None:
    S = size * 3
    tile = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)
    w = max(5, int(S * 0.14))
    if ok:
        d.rounded_rectangle((2, 2, S - 3, S - 3), radius=int(S * 0.28), fill=(22, 163, 74, 255), outline=(134, 239, 172, 255), width=3)
        d.line([(S * 0.23, S * 0.53), (S * 0.43, S * 0.73), (S * 0.78, S * 0.29)], fill=(255, 255, 255, 255), width=w, joint="curve")
    else:
        d.rounded_rectangle((2, 2, S - 3, S - 3), radius=int(S * 0.28), fill=(220, 38, 38, 255), outline=(252, 165, 165, 255), width=3)
        q1, q2 = S * 0.28, S * 0.72
        d.line([(q1, q1), (q2, q2)], fill=(255, 255, 255, 255), width=w)
        d.line([(q2, q1), (q1, q2)], fill=(255, 255, 255, 255), width=w)
    img.alpha_composite(tile.resize((size, size), Image.Resampling.LANCZOS), (x, y))


def draw_sprite(draw: ImageDraw.ImageDraw, name: str, x: int, y: int, scale: int = 6, blink: bool = False) -> None:
    grid, palette = SPRITES[name]
    for r, row in enumerate(grid):
        for c, ch in enumerate(row):
            if ch == ".":
                continue
            px, py = x + c * scale, y + r * scale
            if ch == "E" and blink:
                draw.rectangle([px, py + scale // 2, px + scale, py + scale // 2 + max(1, scale // 4)], fill=palette[ch])
            else:
                draw.rectangle([px, py, px + scale - 1, py + scale - 1], fill=palette[ch])


def draw_brand_nametag(img: Image.Image, draw: ImageDraw.ImageDraw, brand: str, label: str, x: int, y: int, color: str) -> None:
    img.alpha_composite(load_brand_icon(brand, 24), (x, y))
    draw.text((x + 30, y + 2), label, fill=color, font=get_font(15, bold=True))


def base_canvas(act_idx: int, title: str, progress: float) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGBA", (W, H), (11, 17, 32, 255))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((12, 12, W - 12, H - 12), radius=22, fill=(15, 23, 42, 255), outline=(38, 56, 86, 255), width=2)
    for i in range(4):
        px = 28 + i * 52
        col = "#38BDF8" if i == act_idx else ("#22C55E" if i < act_idx else "#24344E")
        draw.rounded_rectangle((px, 26, px + 44, 34), radius=4, fill=col)
    draw.text((248, 19), title, fill="#F8FAFC", font=get_font(17, bold=True))
    bar_w = int((W - 56) * progress)
    draw.rounded_rectangle((28, H - 24, W - 28, H - 18), radius=3, fill="#1E293B")
    if bar_w > 6:
        draw.rounded_rectangle((28, H - 24, 28 + bar_w, H - 18), radius=3, fill="#38BDF8")
    return img, draw


def scene_1_qa(t: float) -> Image.Image:
    img, draw = base_canvas(0, "/physgate-design · Surface Physics & Save DESIGN.md", t * 0.25)
    bob, blink = int(3 * math.sin(t * math.tau * 2)), 0.46 < (t % 0.5)

    draw.rounded_rectangle((28, 52, 430, 460), radius=18, fill=(28, 16, 24, 255), outline="#EF4444", width=2)
    draw_status_badge(img, False, 44, 66, 26)
    draw.text((78, 68), "Ordinary AI: Guesses & Codes Blindly", fill="#FCA5A5", font=get_font(16, bold=True))
    draw.rounded_rectangle((44, 106, 414, 152), radius=10, fill=(19, 26, 43, 255), outline="#475569", width=1)
    draw.text((56, 120), 'Researcher: "Help me model this paper\'s equation..."', fill="#CBD5E1", font=get_font(13, bold=True))

    draw.rounded_rectangle((44, 168, 414, 306), radius=12, fill=(42, 20, 29, 255), outline="#F87171", width=1)
    for i, ln in enumerate([
        '"Got it! I will assume steady-state, guess the',
        ' missing boundary conditions & units myself,',
        ' and generate 500 lines of code right now!"',
    ]):
        draw.text((58, 186 + i * 28), ln, fill="#FECACA", font=get_font(14, bold=True))

    draw.rounded_rectangle((44, 332, 414, 438), radius=12, fill=(38, 14, 21, 255), outline="#DC2626", width=1)
    for i, wtxt in enumerate(["Hidden assumptions silently invented", "Self-written tests rubber-stamp wrong physics"]):
        draw_status_badge(img, False, 56, 348 + i * 44, 22)
        draw.text((86, 349 + i * 44), wtxt, fill="#FCA5A5", font=get_font(13, bold=True))

    draw.rounded_rectangle((450, 52, 932, 460), radius=18, fill=(14, 30, 38, 255), outline="#22C55E", width=2)
    draw_status_badge(img, True, 466, 66, 26)
    draw.text((500, 68), "/physgate-design (Stg 1-2) -> DESIGN.md", fill="#86EFAC", font=get_font(16, bold=True))
    draw_brand_nametag(img, draw, "claude", "Claude", 468, 104, "#FDBA74")
    draw_sprite(draw, "claude", 564, 96 + bob, scale=3, blink=blink)
    draw.text((622, 108), "AI surfaces ambiguities; YOU decide (Tech + Plain)", fill="#BAE6FD", font=get_font(12, bold=True))

    qs = [
        ("Q1", "Tech: Steady-state closure or transient evolution?", "Plain: Instant balance, or step-by-step change over time?", 0.06),
        ("Q2", "Tech: Boundary flux & SI unit conventions?", "Plain: What enters/leaves the edges, and in what units?", 0.34),
        ("Q3", "Tech: Which conservation laws & bounds must hold?", "Plain: Which physics restrictions must never be violated?", 0.62),
    ]
    for idx, (qtag, tech_s, plain_s, th) in enumerate(qs):
        qy = 142 + idx * 102
        if t >= th:
            draw.rounded_rectangle((466, qy, 916, qy + 90), radius=12, fill=(19, 36, 56, 255), outline="#38BDF8", width=2)
            draw.rounded_rectangle((478, qy + 12, 522, qy + 40), radius=8, fill="#0284C7")
            draw.text((487, qy + 16), qtag, fill="#FFFFFF", font=get_font(15, bold=True))
            draw.text((534, qy + 14), tech_s, fill="#F8FAFC", font=get_font(13, bold=True))
            draw.text((534, qy + 46), plain_s, fill="#FDE68A", font=get_font(13, bold=True))
            if t >= th + 0.16:
                draw_status_badge(img, True, 882, qy + 14, 22)
        else:
            draw.rounded_rectangle((466, qy, 916, qy + 90), radius=12, fill=(15, 25, 42, 255), outline="#1E293B", width=1)
    return img


def scene_2_worktrees(t: float) -> Image.Image:
    img, draw = base_canvas(1, "/physgate-build · gate.py Lock First, Direct Solver Build", 0.25 + t * 0.25)
    bob = int(3 * math.sin(t * math.tau * 2))

    draw.rounded_rectangle((28, 52, 412, 460), radius=18, fill=(16, 28, 46, 255), outline="#38BDF8", width=2)
    draw.text((46, 68), "Stage 3: Locked BEFORE Any Solver Code", fill="#7DD3FC", font=get_font(15, bold=True))
    draw_sprite(draw, "human", 64, 106 + bob, scale=5)
    draw_brand_nametag(img, draw, "claude", "Claude", 214, 102, "#FDBA74")
    draw_sprite(draw, "claude", 222, 134 - bob, scale=5)

    for i, (ft, fsub) in enumerate([
        ("Physics Contract (SPEC.md)", "Bounds, conservation, limits & nudge (+ Pack)"),
        ("Human-Locked test_physics.py", "Human writes or audits line by line (GATE 3b)"),
        ("gate.py SHA-256 Lock + Holdouts", "Cross-platform tamper block; private holdouts"),
    ]):
        fy = 224 + i * 72
        draw.rounded_rectangle((44, fy, 396, fy + 60), radius=11, fill=(11, 20, 36, 255), outline="#22C55E", width=1)
        draw_status_badge(img, True, 56, fy + 18, 22)
        draw.text((88, fy + 10), ft, fill="#DCFCE7", font=get_font(13, bold=True))
        draw.text((88, fy + 34), fsub, fill="#94A3B8", font=get_font(12))

    draw.rounded_rectangle((432, 52, 932, 460), radius=18, fill=(22, 24, 42, 255), outline="#F97316", width=2)
    draw_brand_nametag(img, draw, "claude", "Stage 4: Direct Build", 452, 68, "#FDBA74")
    draw.text((452, 102), "Zero Boilerplate Solver Build (Flaw? Ask Human to Roll Back)", fill="#FDE68A", font=get_font(12, bold=True))

    for idx, (lname, ldesc) in enumerate([
        ("Step 1 · Core Operators & Units", "Exact Jacobians, Signs & Boundary Fluxes"),
        ("Step 2 · Concise Single-Module Solver", "Readable in One Sitting (No Disposable TICKETS)"),
        ("Step 3 · gate.py verify + Fresh pytest", "Proves 0 Bytes Tampered in test_physics.py"),
    ]):
        ly = 138 + idx * 84
        prog = min(1.0, max(0.08, (t - idx * 0.14) / 0.62))
        draw.rounded_rectangle((450, ly, 914, ly + 72), radius=12, fill=(17, 26, 46, 255), outline="#D97757", width=1)
        draw_sprite(draw, "claude", 464, ly + 14 + (bob if idx % 2 == 0 else -bob), scale=3)
        draw.text((520, ly + 10), lname, fill="#F8FAFC", font=get_font(13, bold=True))
        draw.text((520, ly + 31), ldesc, fill="#94A3B8", font=get_font(12))
        draw.rounded_rectangle((520, ly + 52, 868, ly + 62), radius=5, fill="#0F172A")
        draw.rounded_rectangle((520, ly + 52, 520 + int(348 * prog), ly + 62), radius=5, fill="#22C55E" if prog >= 0.99 else "#F97316")
        if prog >= 0.99:
            draw_status_badge(img, True, 878, ly + 24, 24)

    draw.rounded_rectangle((450, 398, 914, 444), radius=11, fill=(10, 38, 25, 255), outline="#22C55E", width=1)
    draw_status_badge(img, True, 464, 409, 22)
    draw.text((496, 411), "/physgate-build Output: SPEC.md + Locked Tests + Solver", fill="#86EFAC", font=get_font(13, bold=True))
    return img


def scene_3_audit(t: float) -> Image.Image:
    img, draw = base_canvas(2, "/physgate-audit · Parallel Blind Solve & Blank Examiner", 0.50 + t * 0.25)
    bob = int(3 * math.sin(t * math.tau * 2))

    draw.rounded_rectangle((28, 52, 246, 460), radius=18, fill=(36, 16, 24, 255), outline="#EF4444", width=2)
    draw_status_badge(img, False, 44, 68, 24)
    draw.text((76, 70), "Solvers != Examiners", fill="#FCA5A5", font=get_font(15, bold=True))
    draw_brand_nametag(img, draw, "claude", "Claude", 76, 118, "#FDBA74")
    draw_sprite(draw, "claude", 82, 164 + bob, scale=6)
    for i, ln in enumerate(["Solver-writers NEVER", "write exam inputs or", "summarize the audit!", "Zero self-grading."]):
        draw.text((46, 276 + i * 30), ln, fill="#FECACA", font=get_font(13, bold=True))

    draw.rounded_rectangle((264, 52, 654, 460), radius=18, fill=(16, 26, 48, 255), outline="#60A5FA", width=2)
    draw.text((284, 68), "Engine [2]: Blind External Roles", fill="#93C5FD", font=get_font(15, bold=True))
    for bx, bg, st, brand, nm, tc, dy, role, rc in [
        (282, (20, 33, 61, 255), "#60A5FA", "gemini", "Gemini", "#93C5FD", -bob, "Blind ref_solver", "#DBEAFE"),
        (468, (18, 36, 46, 255), "#34D399", "codex", "Codex", "#6EE7B7", bob, "Examiner / ref_2", "#D1FAE5"),
    ]:
        draw.rounded_rectangle((bx, 106, bx + 168, 294), radius=14, fill=bg, outline=st, width=1)
        draw_brand_nametag(img, draw, brand, nm, bx + 30, 118, tc)
        draw_sprite(draw, brand, bx + 40, 158 + dy, scale=5)
        draw.text((bx + 26, 252), role, fill=rc, font=get_font(12, bold=True))

    draw.rounded_rectangle((282, 312, 636, 442), radius=12, fill=(11, 19, 35, 255), outline="#38BDF8", width=1)
    draw.text((298, 324), "Engine [1] Default & Stage 6 Rule:", fill="#7DD3FC", font=get_font(13, bold=True))
    for i, it in enumerate(["1. Engine [1]: Host Blank Agent (0 Setup)", "2. Stage 6 Fix -> Ask Human: Re-Audit or Pass"]):
        draw_status_badge(img, True, 298, 356 + i * 38, 20)
        draw.text((326, 356 + i * 38), it, fill="#E2E8F0", font=get_font(12, bold=True))

    draw.rounded_rectangle((672, 52, 932, 460), radius=18, fill=(24, 19, 38, 255), outline="#A78BFA", width=2)
    draw.text((690, 68), "Blank Examiner-Clerk", fill="#DDD6FE", font=get_font(15, bold=True))
    draw.text((690, 96), "[1] Host Agent or [2] Distinct CLI", fill="#FDE68A", font=get_font(11, bold=True))
    draw_sprite(draw, "clerk", 756, 126 + bob, scale=5)
    draw.rounded_rectangle((690, 214, 914, 442), radius=12, fill=(15, 20, 32, 255), outline="#F59E0B", width=1)
    draw.text((706, 228), "Verbatim Report\n(AUDIT_REPORT.md)", fill="#FDE68A", font=get_font(13, bold=True))
    for i, pt in enumerate(["1. Mutant alarm check", "2. Tricky exam & N-way", "3. Zero Main AI filtering"]):
        if t >= i * 0.22:
            draw_status_badge(img, True, 706, 294 + i * 44, 20)
            draw.text((734, 294 + i * 44), pt, fill="#FEF3C7", font=get_font(12, bold=True))
    return img


def scene_4_delivery(t: float) -> Image.Image:
    img, draw = base_canvas(3, "Stage 7 Closure (STOP GATE 5) & /physgate-packs", 0.75 + t * 0.25)
    cast_y = 108 - abs(int(6 * math.sin(t * math.tau * 2)))

    draw.rounded_rectangle((28, 52, 932, 246), radius=18, fill=(13, 33, 29, 255), outline="#22C55E", width=2)
    for bx, brand, nm, tc in [(88, "claude", "Claude", "#FDBA74"), (316, "gemini", "Gemini", "#93C5FD"), (544, "codex", "Codex", "#6EE7B7")]:
        draw_brand_nametag(img, draw, brand, nm, bx, 68, tc)
        draw_sprite(draw, brand, bx - 2, cast_y, scale=6)
    draw.text((776, 70), "Researcher", fill="#7DD3FC", font=get_font(15, bold=True))
    draw_sprite(draw, "human", 764, cast_y, scale=6)

    for i, (ct, l1, l2) in enumerate([
        ("STOP GATE 5 (Stage 7)", "Persist Eq->file:line & 6-col", "table into AUDIT_REPORT.md"),
        ("/physgate-packs (Shipped)", "general/equation-xray &", "atmosphere/atmospheric-physics"),
        ("Custom Subfield Packs", "gate.py packs validates ->", "keep local OR open PR!"),
    ]):
        cx = 28 + i * 306
        draw.rounded_rectangle((cx, 266, cx + 292, 456), radius=16, fill=(16, 27, 46, 255), outline="#22C55E", width=2)
        draw_status_badge(img, True, cx + 20, 286, 28)
        draw.text((cx + 58, 288), ct, fill="#86EFAC", font=get_font(15, bold=True))
        draw.text((cx + 22, 344), l1, fill="#E2E8F0", font=get_font(13, bold=True))
        draw.text((cx + 22, 376), l2, fill="#E2E8F0", font=get_font(13, bold=True))
    return img


def render_story(gif_path: pathlib.Path) -> None:
    counts = [70, 60, 60, 50]
    funcs = [scene_1_qa, scene_2_worktrees, scene_3_audit, scene_4_delivery]
    with tempfile.TemporaryDirectory() as tmp:
        tdir = pathlib.Path(tmp)
        fidx = 0
        for count, fn in zip(counts, funcs):
            for k in range(count):
                fn(k / max(1, count - 1)).convert("RGB").save(tdir / f"frame_{fidx:04d}.png")
                fidx += 1
        pal = tdir / "palette.png"
        subprocess.run(["ffmpeg", "-y", "-i", str(tdir / "frame_%04d.png"), "-vf", "palettegen=max_colors=256:stats_mode=diff", str(pal)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["ffmpeg", "-y", "-framerate", str(FPS), "-i", str(tdir / "frame_%04d.png"), "-i", str(pal), "-lavfi", "paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle", str(gif_path)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main() -> None:
    out = pathlib.Path(__file__).resolve().parents[1] / "assets" / "physgate_story.gif"
    render_story(out)
    print(f"Rendered {out.name}: {out.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
