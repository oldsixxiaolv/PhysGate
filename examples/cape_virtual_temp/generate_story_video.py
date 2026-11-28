"""Generate cute, eye-catching animated short movie (GIF + MP4) for PhysGate READMEs.

Features the three official-style pixel mascots:
- Clawd (#D97757 terracotta coral) — Main AI Executor
- Gemini Star-Bot (#4C83F6 + #A08FFD) — External Blind Reviewer A
- Codex Bracket-Bot (#E7EAF1 + #0DA37E) — External Blind Reviewer B
Plus the Human Researcher in a 4-Scene 10.5-second 20fps widescreen loop!
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path
import subprocess
import tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from cape_bolton1980 import compute_surface_cape_cin, load_sounding_csv
from generate_readme_svgs import (
    BLUE_BOT_GRID,
    CLAWD_BOT_GRID,
    HUMAN_SCI_GRID,
    PALETTES,
    WHITE_BOT_GRID,
)
from test_physics_constraints import ALL_PHYSICS_TESTS, DATA_CSV

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ASSETS = ROOT / "assets"

W, H = 960, 480
FPS = 20


def load_font(size: int, mono: bool = False, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        [
            "/System/Library/Fonts/PingFang.ttc",
            "/System/Library/Fonts/Hiragino Sans GB.ttc",
            "/System/Library/Fonts/SFNSMono.ttf",
            "/System/Library/Fonts/Menlo.ttc",
        ]
        if not mono
        else [
            "/System/Library/Fonts/PingFang.ttc",
            "/System/Library/Fonts/Menlo.ttc",
            "/System/Library/Fonts/SFNSMono.ttf",
        ]
    )
    for path in candidates:
        if Path(path).exists():
            try:
                idx = 2 if (bold and path.endswith("PingFang.ttc")) else 0
                return ImageFont.truetype(path, size=size, index=idx)
            except Exception:
                try:
                    return ImageFont.truetype(path, size=size)
                except Exception:
                    continue
    return ImageFont.load_default()


def hex_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def draw_sprite(
    draw: ImageDraw.ImageDraw,
    grid: list[str],
    palette: dict[str, str],
    x: float,
    y: float,
    px: int = 7,
    blink: bool = False,
) -> None:
    for r, row in enumerate(grid):
        for c, ch in enumerate(row):
            if ch == "." or ch not in palette:
                continue
            if blink and ch == "E":
                # Cute closed happy eye line
                draw.rectangle(
                    [int(x + c * px), int(y + r * px + px * 0.55), int(x + (c + 1) * px - 1), int(y + (r + 1) * px - 1)],
                    fill=hex_rgb(palette[ch]),
                )
            else:
                draw.rectangle(
                    [int(x + c * px), int(y + r * px), int(x + (c + 1) * px - 1), int(y + (r + 1) * px - 1)],
                    fill=hex_rgb(palette[ch]),
                )


def ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def draw_pill(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    fill: str,
    outline: str,
    radius: int = 14,
    width: int = 2,
) -> None:
    draw.rounded_rectangle(box, radius=radius, fill=hex_rgb(fill), outline=hex_rgb(outline), width=width)


def render_frame(
    t: float,
    total_dur: float,
    lang: str,
    metrics: dict[str, float],
    fonts: dict[str, ImageFont.FreeTypeFont | ImageFont.ImageFont],
    sounding_pts: tuple[list[tuple[int, int]], list[tuple[int, int]]],
) -> Image.Image:
    im = Image.new("RGB", (W, H), hex_rgb("#0B1020"))
    draw = ImageDraw.Draw(im)

    # Outer cinema frame & header bar
    draw_pill(draw, (12, 12, W - 12, H - 12), "#0E1628", "#24344F", radius=22, width=2)
    draw_pill(draw, (28, 26, W - 28, 66), "#141F38", "#2B3E60", radius=12, width=1)

    # Traffic lights
    for idx, col in enumerate(["#EF4444", "#F59E0B", "#22C55E"]):
        cx = 50 + idx * 20
        draw.ellipse([cx - 5, 41, cx + 5, 51], fill=hex_rgb(col))

    # 4 Scene Progress Tabs in Header
    if lang == "en":
        tabs = ["1. /physgate Gate", "2. Worktree Slices", "3. 3-Family Audit", "4. 5/5 Verified!"]
    else:
        tabs = ["1. /physgate 追问", "2. Worktree 切片", "3. 三家族盲审", "4. 5/5 物理通关!"]

    scene_idx = min(3, int(t / (total_dur / 4.0)))
    local_t = (t - scene_idx * (total_dur / 4.0)) / (total_dur / 4.0)  # 0..1 within scene
    blink = (int(t * 4.0) % 11) == 5

    for i, tb in enumerate(tabs):
        tx0 = 136 + i * 198
        active = i == scene_idx
        bg = "#1E3A5F" if active else "#111A2E"
        bd = "#38BDF8" if active else "#22304A"
        fg = "#F8FAFC" if active else "#64748B"
        draw_pill(draw, (tx0, 32, tx0 + 188, 60), bg, bd, radius=9, width=2 if active else 1)
        draw.text((tx0 + 94, 46), tb, font=fonts["sm_b"], fill=hex_rgb(fg), anchor="mm")

    # Progress line along bottom of header
    prog_w = int((W - 64) * (t / total_dur))
    draw.rectangle([32, 65, 32 + prog_w, 67], fill=hex_rgb("#22C55E"))

    # Twinkling background pixel stars (kept clear of header text)
    for sx, sy, phase, col in [
        (56, 78, 0.0, "#FDE047"),
        (900, 78, 1.2, "#A08FFD"),
        (36, 448, 2.1, "#38BDF8"),
        (916, 448, 0.7, "#4ADE80"),
    ]:
        if math.sin(t * 3.2 + phase) > -0.2:
            draw.rectangle([sx, sy, sx + 5, sy + 5], fill=hex_rgb(col))

    bob_a = int(6 * math.sin(t * 5.2))
    bob_b = int(6 * math.sin(t * 5.2 + 1.6))
    bob_c = int(6 * math.sin(t * 5.2 + 3.1))

    # ==================== SCENE 0: VIBE-CODING FAIL vs /physgate GATE 1 ====================
    if scene_idx == 0:
        # Left Card: Unguided AI Crash
        draw_pill(draw, (36, 86, 464, 444), "#1B1118", "#EF4444", radius=18, width=2)
        t_left = "[X] Without PhysGate (Vibe-Coding)" if lang == "en" else "[X] 普通无门控 AI（盲猜凑公式）"
        draw.text((250, 114), t_left, font=fonts["md_b"], fill=hex_rgb("#FCA5A5"), anchor="mm")

        # Dizzy grey bot rushing & crashing
        shake = int(5 * math.sin(t * 24.0)) if local_t > 0.35 else 0
        rogue_pal = {"#": "#64748B", "T": "#EF4444", "E": "#090D16"}
        draw_sprite(draw, WHITE_BOT_GRID, rogue_pal, 198 + shake, 162, px=7, blink=False)

        b_bad1 = '"I\'ll just guess dry-bulb T & stop at 1st EL!"' if lang == "en" else '“我直接默认干球温度 + 遇到第1层就停！”'
        draw_pill(draw, (56, 266, 444, 304), "#2D141C", "#EF4444", radius=10, width=1)
        draw.text((250, 285), b_bad1, font=fonts["sm"], fill=hex_rgb("#FECACA"), anchor="mm")

        if local_t > 0.28:
            b_bad2 = "ERROR: Silent Bias -2666 J/kg (-93.4%)!" if lang == "en" else "ERROR: 静默漏算 -2666 J/kg (-93.4% 巨额偏差)!"
            draw_pill(draw, (56, 322, 444, 366), "#450A0A", "#F87171", radius=10, width=2)
            draw.text((250, 344), b_bad2, font=fonts["sm_b"], fill=hex_rgb("#FCA5A5"), anchor="mm")

        foot_l = "Looks clean, runs fast, physically WRONG." if lang == "en" else "代码表面跑通零报错，底层物理全错！"
        draw.text((250, 408), foot_l, font=fonts["sm"], fill=hex_rgb("#94A3B8"), anchor="mm")

        # Right Card: PhysGate Socratic Gate 1
        draw_pill(draw, (496, 86, 924, 444), "#0F1D2F", "#38BDF8", radius=18, width=2)
        t_right = "[OK] With /physgate (Socratic Gate 1)" if lang == "en" else "[OK] 手动唤醒 /physgate（双版追问门控）"
        draw.text((710, 114), t_right, font=fonts["md_b"], fill=hex_rgb("#7DD3FC"), anchor="mm")

        draw_sprite(draw, HUMAN_SCI_GRID, PALETTES["human"], 554, 170 + bob_a, px=6, blink=blink)
        draw_sprite(draw, CLAWD_BOT_GRID, PALETTES["clawd"], 762, 168 + bob_b, px=6, blink=blink)
        draw.text((598, 258), "Researcher" if lang == "en" else "科研工作者", font=fonts["xs_b"], fill=hex_rgb("#BAE6FD"), anchor="mm")
        draw.text((808, 258), "Clawd (Main AI)" if lang == "en" else "Clawd (主执行 AI)", font=fonts["xs_b"], fill=hex_rgb("#FDBA74"), anchor="mm")

        # Amber STOP gate badge between them
        draw_pill(draw, (664, 186, 752, 224), "#2B1D0E", "#F59E0B", radius=9, width=2)
        draw.text((708, 205), "GATE 1", font=fonts["xs_b"], fill=hex_rgb("#FDE047"), anchor="mm")

        q_txt = "Q1 [Pro + Plain]: Exact Tv & ln(p) root split? (0 menus)" if lang == "en" else "Q1【专业+浅显双版】：虚温有理式与对数气压切分？（0选项）"
        draw_pill(draw, (516, 280, 904, 320), "#2A1916", "#D97757", radius=10, width=1)
        draw.text((710, 300), q_txt, font=fonts["xs_b"], fill=hex_rgb("#FED7AA"), anchor="mm")

        if local_t > 0.32:
            a_txt = "LOCKED: SPEC.md + QA_RAW.md + PC-01..05!" if lang == "en" else "已拍板冻结：SPEC.md + QA_RAW.md + PC-01..05！"
            draw_pill(draw, (516, 334, 904, 376), "#0B2920", "#22C55E", radius=10, width=2)
            draw.text((710, 355), a_txt, font=fonts["sm_b"], fill=hex_rgb("#86EFAC"), anchor="mm")

        foot_r = "0 premature code · 100% human-ruled assumptions" if lang == "en" else "零抢跑写码 · 全部隐含假设由人类拍板"
        draw.text((710, 408), foot_r, font=fonts["sm"], fill=hex_rgb("#93C5FD"), anchor="mm")

    # ==================== SCENE 1: 3 ISOLATED GIT WORKTREE PODS ====================
    elif scene_idx == 1:
        hdr = (
            "Stage 4 · 3 Mini-Clawds Build in Isolated Git Worktrees & Run Non-Circular Pytest"
            if lang == "en"
            else "Stage 4 · 3 只迷你 Clawd 在各自独立 Git Worktree 并发切片并跑物理自检"
        )
        draw.text((W // 2, 104), hdr, font=fonts["md_b"], fill=hex_rgb("#DDD6FE"), anchor="mm")

        pod_specs = (
            [
                ("wt/t1-solver", "Bolton Eq. 10/21/43 + Tv", "#38BDF8"),
                ("wt/t2-pc-tests", "PC-01..05 Non-Circular Suite", "#A78BFA"),
                ("wt/t3-diagnostics", "20-Lvl CSV & Live Plots", "#22C55E"),
            ]
            if lang == "en"
            else [
                ("wt/t1-solver", "Bolton 方程 + 精确虚温算子", "#38BDF8"),
                ("wt/t2-pc-tests", "PC-01..05 非自证物理测试集", "#A78BFA"),
                ("wt/t3-diagnostics", "标准 20 层探空与动态出图", "#22C55E"),
            ]
        )

        for i, (branch, desc, col) in enumerate(pod_specs):
            enter = ease_out_cubic((local_t - i * 0.12) / 0.35)
            y_off = int((1.0 - enter) * 24)
            px0 = 54 + i * 294
            draw_pill(draw, (px0, 138 + y_off, px0 + 264, 344 + y_off), "#121D33", col, radius=18, width=2)
            draw.text((px0 + 132, 166 + y_off), branch, font=fonts["sm_b"], fill=hex_rgb(col), anchor="mm")
            b_off = [bob_a, bob_b, bob_c][i]
            draw_sprite(draw, CLAWD_BOT_GRID, PALETTES["clawd"], px0 + 86, 194 + y_off + b_off, px=6, blink=blink)
            draw.text((px0 + 132, 294 + y_off), desc, font=fonts["xs_b"], fill=hex_rgb("#E2E8F0"), anchor="mm")

            # Animated progress bar inside each worktree pod
            fill_frac = min(1.0, max(0.15, (local_t - 0.15) / 0.55))
            draw_pill(draw, (px0 + 28, 312 + y_off, px0 + 236, 326 + y_off), "#09101D", "#334155", radius=6, width=1)
            bar_w = int(204 * fill_frac)
            if bar_w > 8:
                draw.rounded_rectangle(
                    (px0 + 30, 314 + y_off, px0 + 30 + bar_w, 324 + y_off),
                    radius=5,
                    fill=hex_rgb(col),
                )

        # Bottom merge & pytest banner
        m_txt = (
            "PASS: Merged cleanly to physgate/cape -> pytest 5/5 Physics Anchors!"
            if lang == "en"
            else "PASS: 按依赖序干净合并回集成分支 -> pytest 实测 5/5 物理约束全通过！"
        )
        draw_pill(draw, (110, 374, 850, 426), "#0B2920", "#22C55E", radius=14, width=2)
        draw.text((W // 2, 400), m_txt, font=fonts["sm_b"], fill=hex_rgb("#86EFAC"), anchor="mm")

    # ==================== SCENE 2: 3-FAMILY READ-ONLY BLIND REVIEW ====================
    elif scene_idx == 2:
        hdr = (
            "Stage 5 · Pairwise-Distinct Read-Only Blind Audit (Main AI Excluded!)"
            if lang == "en"
            else "Stage 5 · 跨厂商基座家族显式只读盲审（主执行 AI 完全回避！）"
        )
        draw.text((W // 2, 104), hdr, font=fonts["md_b"], fill=hex_rgb("#FDE68A"), anchor="mm")

        # Left small box: Clawd waiting outside politely
        draw_pill(draw, (44, 142, 242, 356), "#1A1625", "#64748B", radius=16, width=1)
        draw.text((143, 168), "Main AI Excluded" if lang == "en" else "主 AI 场外回避", font=fonts["xs_b"], fill=hex_rgb("#FCA5A5"), anchor="mm")
        draw_sprite(draw, CLAWD_BOT_GRID, PALETTES["clawd"], 98, 200 + int(bob_a * 0.4), px=6, blink=blink)
        draw.text((143, 304), "No self-grading!" if lang == "en" else "严禁自审与总结污染", font=fonts["xs"], fill=hex_rgb("#94A3B8"), anchor="mm")
        draw.text((143, 328), "(anthropic)" if lang == "en" else "（anthropic 家族）", font=fonts["xs_b"], fill=hex_rgb("#FDBA74"), anchor="mm")

        # Center large arena: Gemini Star-Bot + Codex Bracket-Bot scanning raw files
        draw_pill(draw, (268, 142, 712, 356), "#101C33", "#F59E0B", radius=16, width=2)
        arena_t = "Pure Raw Paths -> SPEC.md · QA_RAW.md · test_physics.py" if lang == "en" else "仅投喂纯原始路径 -> SPEC.md · QA_RAW.md · 物理测试脚本"
        draw.text((490, 168), arena_t, font=fonts["xs_b"], fill=hex_rgb("#FDE68A"), anchor="mm")

        draw_sprite(draw, BLUE_BOT_GRID, PALETTES["blue"], 326, 198 + bob_b, px=7, blink=blink)
        draw.text((490, 242), "≠", font=fonts["lg_b"], fill=hex_rgb("#F59E0B"), anchor="mm")
        draw_sprite(draw, WHITE_BOT_GRID, PALETTES["white"], 550, 198 + bob_c, px=7, blink=blink)

        draw.text((378, 308), "Gemini * (google)" if lang == "en" else "Gemini * (google 家族)", font=fonts["xs_b"], fill=hex_rgb("#93C5FD"), anchor="mm")
        draw.text((602, 308), "Codex [ ] (openai/minimax)" if lang == "en" else "Codex [ ] (异构家族)", font=fonts["xs_b"], fill=hex_rgb("#6EE7B7"), anchor="mm")
        sub_check = "PASS: Audited circular tests & tolerances in Read-Only mode" if lang == "en" else "PASS: 显式只读模式专项严查“放水测试”与自证循环"
        draw.text((490, 336), sub_check, font=fonts["xs_b"], fill=hex_rgb("#A7F3D0"), anchor="mm")

        # Right box: Clerk Bot verbatim synthesis
        draw_pill(draw, (736, 142, 916, 356), "#1D1B14", "#FBBF24", radius=16, width=1)
        draw.text((826, 168), "Clerk Subagent" if lang == "en" else "独立书记员", font=fonts["xs_b"], fill=hex_rgb("#FDE047"), anchor="mm")
        draw_sprite(draw, WHITE_BOT_GRID, PALETTES["clerk"], 782, 202 + bob_a, px=6, blink=blink)
        draw.text((826, 304), "100% Verbatim" if lang == "en" else "100% 原话摘录", font=fonts["xs_b"], fill=hex_rgb("#FEF08A"), anchor="mm")
        draw.text((826, 328), "REVIEW_BOARD.md", font=fonts["xs"], fill=hex_rgb("#CBD5E1"), anchor="mm")

        # Fail-closed guard rail at bottom
        g_txt = (
            "Disconnect / Same Family -> FAIL-CLOSED ABORT (Zero Roleplay Allowed!)"
            if lang == "en"
            else "断连或同家族 -> 立即触发熔断报错（严禁主 AI 分饰两角模拟审稿！）"
        )
        draw_pill(draw, (110, 376, 850, 426), "#281119", "#EF4444", radius=14, width=2)
        draw.text((W // 2, 401), g_txt, font=fonts["sm_b"], fill=hex_rgb("#FCA5A5"), anchor="mm")

    # ==================== SCENE 3: VERIFIED CONVECTION FINALE ====================
    else:
        hdr = (
            "Verified Scientific Deliverable · Zero Silent Approximations!"
            if lang == "en"
            else "物理门控双闭环通关 · 交付经实测验证的可靠科研结果！"
        )
        draw.text((W // 2, 102), hdr, font=fonts["md_b"], fill=hex_rgb("#86EFAC"), anchor="mm")

        # Left side: Live Sounding Curve Mini-Plot
        draw_pill(draw, (46, 132, 456, 424), "#0C1729", "#22C55E", radius=18, width=2)
        p_lbl = "Bolton (1980) 20-Level Sounding" if lang == "en" else "Bolton (1980) 标准 20 层探空曲线"
        draw.text((251, 158), p_lbl, font=fonts["sm_b"], fill=hex_rgb("#93C5FD"), anchor="mm")

        env_pts, par_pts = sounding_pts
        for gy in [190, 245, 300, 355]:
            draw.line([(82, gy), (426, gy)], fill=hex_rgb("#1E293B"), width=1)
        # Shaded polygon between curves
        poly = par_pts + list(reversed(env_pts))
        draw.polygon(poly, fill=hex_rgb("#12382B"))
        draw.line(env_pts, fill=hex_rgb("#64748B"), width=3)
        n_draw = max(2, int(len(par_pts) * min(1.0, local_t / 0.45)))
        draw.line(par_pts[:n_draw], fill=hex_rgb("#22C55E"), width=4)

        c_lbl = f"CAPE_Tv = {metrics['cape_tv']:.0f} J/kg  (+{metrics['boost']:.0f} J/kg Tv Boost)"
        draw_pill(draw, (68, 376, 434, 410), "#0B2920", "#22C55E", radius=9, width=1)
        draw.text((251, 393), c_lbl, font=fonts["xs_b"], fill=hex_rgb("#86EFAC"), anchor="mm")

        # Right side: All 3 Mascots Celebrating Together!
        draw_pill(draw, (482, 132, 914, 424), "#101C32", "#38BDF8", radius=18, width=2)
        hop1 = -abs(int(12 * math.sin(t * 6.5)))
        hop2 = -abs(int(12 * math.sin(t * 6.5 + 1.1)))
        hop3 = -abs(int(12 * math.sin(t * 6.5 + 2.2)))

        draw_sprite(draw, CLAWD_BOT_GRID, PALETTES["clawd"], 518, 198 + hop1, px=7, blink=blink)
        draw_sprite(draw, BLUE_BOT_GRID, PALETTES["blue"], 650, 194 + hop2, px=7, blink=blink)
        draw_sprite(draw, WHITE_BOT_GRID, PALETTES["white"], 782, 198 + hop3, px=7, blink=blink)

        # Confetti pixels above mascots
        for cx, cy, ccol in [(555, 166, "#FDE047"), (698, 158, "#A08FFD"), (828, 166, "#4ADE80"), (622, 172, "#38BDF8"), (764, 170, "#FDBA74")]:
            draw.rectangle([cx, cy + int(4 * math.sin(t * 8 + cx)), cx + 6, cy + 6 + int(4 * math.sin(t * 8 + cx))], fill=hex_rgb(ccol))

        draw.text((570, 304), "Clawd", font=fonts["xs_b"], fill=hex_rgb("#FDBA74"), anchor="mm")
        draw.text((702, 304), "Gemini *", font=fonts["xs_b"], fill=hex_rgb("#93C5FD"), anchor="mm")
        draw.text((834, 304), "Codex [ ]", font=fonts["xs_b"], fill=hex_rgb("#6EE7B7"), anchor="mm")

        pass_t = "PASS: PC-01..PC-05 (5/5)  ·  Max |dT| = 0.025 K" if lang == "en" else "PASS: PC-01..PC-05 全量通过 (5/5) · 微分残差 0.025 K"
        draw_pill(draw, (506, 330, 890, 368), "#0B2920", "#22C55E", radius=10, width=2)
        draw.text((698, 349), pass_t, font=fonts["xs_b"], fill=hex_rgb("#86EFAC"), anchor="mm")

        cmd_t = "Try now:  /physgate   or   $physgate" if lang == "en" else "立即体验：手动输入  /physgate  或  $physgate"
        draw.text((698, 396), cmd_t, font=fonts["sm_b"], fill=hex_rgb("#F8FAFC"), anchor="mm")

    return im


def build_sounding_screen_pts() -> tuple[list[tuple[int, int]], list[tuple[int, int]]]:
    p, t, td = load_sounding_csv(DATA_CSV)
    res_tv = compute_surface_cape_cin(p, t, td, use_virtual_temp=True, multi_layer=True)
    pg = res_tv.p_grid_hpa
    tve = res_tv.t_env_eff_k - 273.15
    tvp = res_tv.t_parcel_eff_k - 273.15

    ln_b, ln_t = math.log(1000.0), math.log(120.0)

    def to_xy(arr_t: np.ndarray) -> list[tuple[int, int]]:
        pts = []
        for pv, tv in zip(pg, arr_t):
            fx = (float(tv) - (-65.0)) / (34.0 - (-65.0))
            fy = (ln_b - math.log(float(pv))) / (ln_b - ln_t)
            x = int(90 + max(0.0, min(1.0, fx)) * 330)
            y = int(364 - max(0.0, min(1.0, fy)) * 184)
            pts.append((x, y))
        return pts

    return to_xy(tve), to_xy(tvp)


def encode_video_and_gif(frames_dir: Path, mp4_out: Path, gif_out: Path) -> None:
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-framerate",
            str(FPS),
            "-i",
            str(frames_dir / "frame_%04d.png"),
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-crf",
            "20",
            "-movflags",
            "+faststart",
            str(mp4_out),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    palette = frames_dir / "palette.png"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-framerate",
            str(FPS),
            "-i",
            str(frames_dir / "frame_%04d.png"),
            "-vf",
            "palettegen=max_colors=192:stats_mode=full",
            str(palette),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-framerate",
            str(FPS),
            "-i",
            str(frames_dir / "frame_%04d.png"),
            "-i",
            str(palette),
            "-lavfi",
            "paletteuse=dither=sierra2_4a",
            "-loop",
            "0",
            str(gif_out),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Render cute animated MP4 and GIF short videos for PhysGate.")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_ASSETS, help="Output directory.")
    args = parser.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    for fn in ALL_PHYSICS_TESTS:
        fn()
    p, t, td = load_sounding_csv(DATA_CSV)
    res_tv = compute_surface_cape_cin(p, t, td, use_virtual_temp=True)
    res_dry = compute_surface_cape_cin(p, t, td, use_virtual_temp=False)
    metrics = {"cape_tv": res_tv.cape, "boost": res_tv.cape - res_dry.cape}
    sounding_pts = build_sounding_screen_pts()

    fonts = {
        "lg_b": load_font(24, bold=True),
        "md_b": load_font(17, bold=True),
        "sm_b": load_font(14, bold=True),
        "sm": load_font(13, bold=False),
        "xs_b": load_font(12, bold=True),
        "xs": load_font(11, bold=False),
    }

    total_dur = 10.4
    n_frames = int(total_dur * FPS)

    for lang, suffix in [("en", ""), ("zh", "_cn")]:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            for idx in range(n_frames):
                frame = render_frame(idx / FPS, total_dur, lang, metrics, fonts, sounding_pts)
                frame.save(tdir / f"frame_{idx:04d}.png")
            mp4_path = args.out_dir / f"physgate_story{suffix}.mp4"
            gif_path = args.out_dir / f"physgate_story{suffix}.gif"
            encode_video_and_gif(tdir, mp4_path, gif_path)
            print(
                f"Rendered {lang}: {gif_path.name} ({gif_path.stat().st_size / 1024:.0f} KB), "
                f"{mp4_path.name} ({mp4_path.stat().st_size / 1024:.0f} KB)"
            )


if __name__ == "__main__":
    main()
