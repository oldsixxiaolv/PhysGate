"""Render the conceptual, data-free 12-second PhysGate animated story (GIF + H.264 MP4).

Strict design rules per user feedback:
  - Strictly 'Claude' (never 'Clawd').
  - Composites official uploaded brand icons (Claude, Gemini, Codex) right onto character cards.
  - Red background + white cross [✕] vs. Green background + white checkmark [✓] everywhere (never OK/[X]).
  - Scene 1 Left: Logical 'Ordinary AI guesses missing assumptions & writes code blindly' [✕].
  - Scene 1 Right: Animated Q1 -> Q2 -> Q3 cards, each explicitly showing BOTH 'Technical + Plain'
    ('专业版 + 浅显版') versions so researchers immediately understand every question [✓].
  - Purely conceptual workflow (zero case-study numbers like 3018 J/kg or dry-bulb temperature).
  - Spells out full names for SPEC.md, QA_RAW.md, PC-01/PC-02..., and REVIEW_BOARD.md.
  - Scene 2 explicitly shows & labels Main AI (Claude)'s Sub-Agents in isolated git worktrees.
"""

from __future__ import annotations

import math
import pathlib
import subprocess
import tempfile
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont

from examples.cape_virtual_temp.generate_readme_svgs import SPRITES

W, H = 960, 500
FPS = 20


@lru_cache(maxsize=32)
def get_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = [
        ("/System/Library/Fonts/PingFang.ttc", 2 if bold else 0),
        ("/System/Library/Fonts/STHeiti Medium.ttc", 0),
        ("/System/Library/Fonts/Helvetica.ttc", 1 if bold else 0),
    ]
    for path, idx in candidates:
        p = pathlib.Path(path)
        if p.exists():
            try:
                return ImageFont.truetype(str(p), size=size, index=idx)
            except Exception:
                continue
    return ImageFont.load_default()


@lru_cache(maxsize=16)
def load_brand_icon(brand: str, size: int) -> Image.Image:
    icons_dir = pathlib.Path(__file__).resolve().parents[2] / "assets" / "icons"
    fname = "codex_badge.png" if brand == "codex" else f"{brand}.png"
    im = Image.open(icons_dir / fname).convert("RGBA")
    if brand in ("claude", "gemini"):
        # Place on sleek dark rounded pill so icon pops cleanly
        badge = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        d = ImageDraw.Draw(badge)
        bg = (39, 23, 19, 245) if brand == "claude" else (17, 28, 53, 245)
        edge = (217, 119, 87, 180) if brand == "claude" else (96, 165, 250, 180)
        d.rounded_rectangle((0, 0, size - 1, size - 1), radius=max(4, size // 4), fill=bg, outline=edge, width=1)
        pad = max(3, int(size * 0.14))
        inner = im.resize((size - 2 * pad, size - 2 * pad), Image.Resampling.LANCZOS)
        badge.alpha_composite(inner, (pad, pad))
        return badge
    return im.resize((size, size), Image.Resampling.LANCZOS)


def draw_status_badge(img: Image.Image, ok: bool, x: int, y: int, size: int = 24) -> None:
    """Anti-aliased solid Green [✓] badge vs. solid Red [✕] badge (supersampled 3x)."""
    ss = 3
    S = size * ss
    tile = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)
    rad = int(S * 0.28)
    if ok:
        d.rounded_rectangle((2, 2, S - 3, S - 3), radius=rad, fill=(22, 163, 74, 255), outline=(134, 239, 172, 255), width=3)
        pts = [(S * 0.23, S * 0.53), (S * 0.43, S * 0.73), (S * 0.78, S * 0.29)]
        d.line(pts, fill=(255, 255, 255, 255), width=max(5, int(S * 0.14)), joint="curve")
    else:
        d.rounded_rectangle((2, 2, S - 3, S - 3), radius=rad, fill=(220, 38, 38, 255), outline=(252, 165, 165, 255), width=3)
        q1, q2 = S * 0.28, S * 0.72
        w = max(5, int(S * 0.14))
        d.line([(q1, q1), (q2, q2)], fill=(255, 255, 255, 255), width=w)
        d.line([(q2, q1), (q1, q2)], fill=(255, 255, 255, 255), width=w)
    img.alpha_composite(tile.resize((size, size), Image.Resampling.LANCZOS), (x, y))


def draw_sprite(draw: ImageDraw.ImageDraw, name: str, x: int, y: int, scale: int = 6, blink: bool = False) -> None:
    grid, palette = SPRITES[name]
    for r, row in enumerate(grid):
        for c, ch in enumerate(row):
            if ch == ".":
                continue
            color = palette[ch]
            px = x + c * scale
            py = y + r * scale
            if ch == "E" and blink:
                draw.rectangle([px, py + scale // 2, px + scale, py + scale // 2 + max(1, scale // 4)], fill=color)
            else:
                draw.rectangle([px, py, px + scale - 1, py + scale - 1], fill=color)


def draw_brand_nametag(img: Image.Image, draw: ImageDraw.ImageDraw, brand: str, label: str, x: int, y: int, color: str) -> None:
    icon = load_brand_icon(brand, 24)
    img.alpha_composite(icon, (x, y))
    draw.text((x + 30, y + 2), label, fill=color, font=get_font(15, bold=True))


def base_canvas(act_idx: int, title: str, progress: float) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGBA", (W, H), (11, 17, 32, 255))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((12, 12, W - 12, H - 12), radius=22, fill=(15, 23, 42, 255), outline=(38, 56, 86, 255), width=2)

    # Top progress pills (4 Acts)
    for i in range(4):
        px = 28 + i * 52
        col = "#38BDF8" if i == act_idx else ("#22C55E" if i < act_idx else "#24344E")
        draw.rounded_rectangle((px, 26, px + 44, 34), radius=4, fill=col)

    draw.text((248, 19), title, fill="#F8FAFC", font=get_font(17, bold=True))
    # Subtle bottom timeline progress bar
    bar_w = int((W - 56) * progress)
    draw.rounded_rectangle((28, H - 24, W - 28, H - 18), radius=3, fill="#1E293B")
    if bar_w > 6:
        draw.rounded_rectangle((28, H - 24, 28 + bar_w, H - 18), radius=3, fill="#38BDF8")
    return img, draw


def scene_1_qa(t: float, lang: str) -> Image.Image:
    """t in [0, 1]: Left [✕] Ordinary AI guesses blindly vs. Right [✓] Claude throws Q1, Q2, Q3 (Tech + Plain)."""
    hdr = "Act 1 · Stop Guessing: Throw Dual-Version Q1, Q2, Q3..." if lang == "en" else "第一幕 · 拒绝盲猜：抛出「专业+浅显」Q1、Q2、Q3…"
    img, draw = base_canvas(0, hdr, t * 0.25)
    bob = int(3 * math.sin(t * math.tau * 2))
    blink = 0.46 < (t % 0.5)

    # LEFT CARD: Ordinary AI (Red Cross Badge)
    draw.rounded_rectangle((28, 52, 430, 460), radius=18, fill=(28, 16, 24, 255), outline="#EF4444", width=2)
    draw_status_badge(img, False, 44, 66, 26)
    l_title = "Ordinary AI: Guesses & Codes Blindly" if lang == "en" else "普通 AI：不问前提，直接脑补写代码"
    draw.text((78, 68), l_title, fill="#FCA5A5", font=get_font(16, bold=True))

    # Task prompt box
    draw.rounded_rectangle((44, 106, 414, 152), radius=10, fill=(19, 26, 43, 255), outline="#475569", width=1)
    u_prompt = 'Researcher: "Help me model this paper\'s equation..."' if lang == "en" else '科研人员：“参考这篇文献，帮我算一下这个物理过程…”'
    draw.text((56, 120), u_prompt, fill="#CBD5E1", font=get_font(13, bold=True))

    # Gray generic bot blurting assumptions
    draw.rounded_rectangle((44, 168, 414, 306), radius=12, fill=(42, 20, 29, 255), outline="#F87171", width=1)
    if lang == "en":
        b1 = '"Got it! I will assume steady-state, guess the'
        b2 = ' missing boundary conditions & units myself,'
        b3 = ' and generate 500 lines of code right now!"'
        w1 = "Hidden assumptions silently invented"
        w2 = "Unit / boundary mismatches & self-passing tests"
    else:
        b1 = '“收到！你没说的稳态假设、边界条件和单位制，'
        b2 = ' 我全都自己默认猜好了，现在直接给你生成'
        b3 = ' 500 行完整代码和自测脚本！”'
        w1 = "隐含假设全靠脑补，物理前提悄悄跑偏"
        w2 = "量纲/边界条件错配，测试脚本自说自话"
    draw.text((58, 186), b1, fill="#FECACA", font=get_font(14, bold=True))
    draw.text((58, 214), b2, fill="#FECACA", font=get_font(14, bold=True))
    draw.text((58, 242), b3, fill="#FECACA", font=get_font(14, bold=True))

    # Bottom red failure summary
    draw.rounded_rectangle((44, 332, 414, 438), radius=12, fill=(38, 14, 21, 255), outline="#DC2626", width=1)
    draw_status_badge(img, False, 56, 348, 22)
    draw.text((86, 349), w1, fill="#FCA5A5", font=get_font(13, bold=True))
    draw_status_badge(img, False, 56, 392, 22)
    draw.text((86, 393), w2, fill="#FCA5A5", font=get_font(13, bold=True))

    # RIGHT CARD: PhysGate Claude throwing Q1, Q2, Q3 (Green Checkmark Badge)
    draw.rounded_rectangle((450, 52, 932, 460), radius=18, fill=(14, 30, 38, 255), outline="#22C55E", width=2)
    draw_status_badge(img, True, 466, 66, 26)
    r_title = "PhysGate · Main AI (Claude): Throws Q1, Q2, Q3..." if lang == "en" else "PhysGate · 主 AI (Claude)：连抛 Q1, Q2, Q3…"
    draw.text((500, 68), r_title, fill="#86EFAC", font=get_font(16, bold=True))

    # Mini Claude + Brand icon + Researcher header strip
    draw_brand_nametag(img, draw, "claude", "Claude", 468, 104, "#FDBA74")
    draw_sprite(draw, "claude", 564, 96 + bob, scale=3, blink=blink)
    sub_note = "Each Q has Technical + Plain (0 choice menus!)" if lang == "en" else "每道题均附「专业+浅显」双版，研究者逐题拍板"
    draw.text((622, 108), sub_note, fill="#BAE6FD", font=get_font(12, bold=True))

    if lang == "en":
        qs = [
            ("Q1", "Tech: Steady-state closure or transient evolution?", "Plain: Instant balance, or step-by-step change over time?"),
            ("Q2", "Tech: Boundary flux & input unit conventions?", "Plain: What enters/leaves the edges, and in what units?"),
            ("Q3", "Tech: Which conservation laws & bounds must hold?", "Plain: Which physical red lines must never be broken?"),
        ]
    else:
        qs = [
            ("Q1", "专业：控制方程取稳态闭合还是含时非定常演化？", "浅显：系统算瞬间平衡，还是要算随时间一步步变化？"),
            ("Q2", "专业：边界通量形式与输入物理量的单位制如何约定？", "浅显：边缘进出的量怎么算？输入数据各自是什么单位？"),
            ("Q3", "专业：结果须满足哪些守恒律与极端物理上下界？", "浅显：哪些物理底线（如守恒/非负）绝对不能破？"),
        ]

    thresholds = [0.06, 0.34, 0.62]
    for idx, ((qtag, tech_s, plain_s), th) in enumerate(zip(qs, thresholds)):
        qy = 142 + idx * 102
        if t >= th:
            draw.rounded_rectangle((466, qy, 916, qy + 90), radius=12, fill=(19, 36, 56, 255), outline="#38BDF8", width=2)
            # Q badge
            draw.rounded_rectangle((478, qy + 12, 522, qy + 40), radius=8, fill="#0284C7")
            draw.text((487, qy + 16), qtag, fill="#FFFFFF", font=get_font(15, bold=True))
            draw.text((534, qy + 14), tech_s, fill="#F8FAFC", font=get_font(13, bold=True))
            draw.text((534, qy + 46), plain_s, fill="#FDE68A", font=get_font(13, bold=True))
            if t >= th + 0.16:
                draw_status_badge(img, True, 882, qy + 14, 22)
        else:
            draw.rounded_rectangle((466, qy, 916, qy + 90), radius=12, fill=(15, 25, 42, 255), outline="#1E293B", width=1)

    return img


def scene_2_worktrees(t: float, lang: str) -> Image.Image:
    """t in [0, 1]: Lock full-name contract files + Main AI (Claude) dispatches Claude Sub-Agents."""
    hdr = "Act 2 · Lock Contract & Dispatch Claude's Sub-Agents" if lang == "en" else "第二幕 · 冻结契约 + 主 AI (Claude) 派出子 Agent 切片"
    img, draw = base_canvas(1, hdr, 0.25 + t * 0.25)
    bob = int(3 * math.sin(t * math.tau * 2))

    # Left Card: Frozen Contract & Full-Name Files
    draw.rounded_rectangle((28, 52, 412, 460), radius=18, fill=(16, 28, 46, 255), outline="#38BDF8", width=2)
    c_hdr = "Frozen Before Any Code Is Written" if lang == "en" else "写代码前当场固化三份基准文件"
    draw.text((46, 68), c_hdr, fill="#7DD3FC", font=get_font(16, bold=True))

    draw_sprite(draw, "human", 64, 106 + bob, scale=5)
    draw_brand_nametag(img, draw, "claude", "Claude", 214, 102, "#FDBA74")
    draw_sprite(draw, "claude", 222, 134 - bob, scale=5)

    if lang == "en":
        files = [
            ("Final Task Contract (SPEC.md)", "Research design & rejected alternatives"),
            ("Raw Verbatim Q&A Log (QA_RAW.md)", "Every Q&A recorded word-for-word"),
            ("Physics Constraints (PC-01, PC-02...)", "Executable conservation & bound tests"),
        ]
    else:
        files = [
            ("最终任务契约 (SPEC.md)", "敲定的研究思路与排除的备选路线"),
            ("原始问答逐字记录 (QA_RAW.md)", "全部问答一字不改原样落盘"),
            ("物理约束判据 (PC-01, PC-02…)", "可自动运行检验的底层物理测试"),
        ]

    for i, (ft, fsub) in enumerate(files):
        fy = 224 + i * 72
        draw.rounded_rectangle((44, fy, 396, fy + 60), radius=11, fill=(11, 20, 36, 255), outline="#22C55E", width=1)
        draw_status_badge(img, True, 56, fy + 18, 22)
        draw.text((88, fy + 10), ft, fill="#DCFCE7", font=get_font(13, bold=True))
        draw.text((88, fy + 34), fsub, fill="#94A3B8", font=get_font(12, bold=False))

    # Right Card: Main AI (Claude) dispatching Sub-Agents in isolated git worktrees
    draw.rounded_rectangle((432, 52, 932, 460), radius=18, fill=(22, 24, 42, 255), outline="#F97316", width=2)
    draw_brand_nametag(img, draw, "claude", "Main AI: Claude" if lang == "en" else "主 AI：Claude 统筹切分", 452, 68, "#FDBA74")
    sub_hdr = "Main AI (Claude)'s Sub-Agents in Isolated git worktrees (2-4 Slices)" if lang == "en" else "主 AI (Claude) 派出的子 Agent（独立 git worktree 并发，防互改覆盖）"
    draw.text((452, 102), sub_hdr, fill="#FDE68A", font=get_font(13, bold=True))

    lanes = (
        [
            ("Claude Sub-Agent 1 · worktree/slice-1", "Core Equations & Units"),
            ("Claude Sub-Agent 2 · worktree/slice-2", "Boundary & Solver Coupling"),
            ("Claude Sub-Agent 3 · worktree/slice-3", "Executable PC-01, PC-02... Tests"),
        ]
        if lang == "en"
        else [
            ("Claude 子 Agent 1 · worktree/slice-1", "核心控制方程与量纲实现"),
            ("Claude 子 Agent 2 · worktree/slice-2", "边界条件与数值求解耦合"),
            ("Claude 子 Agent 3 · worktree/slice-3", "编写 PC-01, PC-02… 自动物理测试"),
        ]
    )

    for idx, (lname, ldesc) in enumerate(lanes):
        ly = 138 + idx * 84
        prog = min(1.0, max(0.08, (t - idx * 0.14) / 0.62))
        draw.rounded_rectangle((450, ly, 914, ly + 72), radius=12, fill=(17, 26, 46, 255), outline="#D97757", width=1)
        draw_sprite(draw, "claude", 464, ly + 14 + (bob if idx % 2 == 0 else -bob), scale=3)
        draw.text((520, ly + 10), lname, fill="#F8FAFC", font=get_font(13, bold=True))
        draw.text((520, ly + 31), ldesc, fill="#94A3B8", font=get_font(12))
        # Progress bar
        draw.rounded_rectangle((520, ly + 52, 868, ly + 62), radius=5, fill="#0F172A")
        fill_w = int(348 * prog)
        bar_col = "#22C55E" if prog >= 0.99 else "#F97316"
        draw.rounded_rectangle((520, ly + 52, 520 + fill_w, ly + 62), radius=5, fill=bar_col)
        if prog >= 0.99:
            draw_status_badge(img, True, 878, ly + 24, 24)

    # Merge footer
    draw.rounded_rectangle((450, 398, 914, 444), radius=11, fill=(10, 38, 25, 255), outline="#22C55E", width=1)
    draw_status_badge(img, True, 464, 409, 22)
    m_txt = "Worktrees Merged · First-Pass Physics Constraint Self-Check Passed" if lang == "en" else "独立分支合并完成 · 首版物理约束判据自检全部通过"
    draw.text((496, 411), m_txt, fill="#86EFAC", font=get_font(13, bold=True))
    return img


def scene_3_audit(t: float, lang: str) -> Image.Image:
    """t in [0, 1]: Claude excluded [✕]; Gemini + Codex blind-audit raw paths; Clerk quotes verbatim."""
    hdr = "Act 3 · 3-Family Read-Only Blind Audit (Zero Self-Review)" if lang == "en" else "第三幕 · 三大家族跨模型只读盲审（主 AI 严格回避）"
    img, draw = base_canvas(2, hdr, 0.50 + t * 0.25)
    bob = int(3 * math.sin(t * math.tau * 2))

    # Left Quarantine Box: Claude Excluded
    draw.rounded_rectangle((28, 52, 246, 460), radius=18, fill=(36, 16, 24, 255), outline="#EF4444", width=2)
    draw_status_badge(img, False, 44, 68, 24)
    ex_t = "Main AI Excluded" if lang == "en" else "主 AI 强制回避"
    draw.text((76, 70), ex_t, fill="#FCA5A5", font=get_font(15, bold=True))
    draw_brand_nametag(img, draw, "claude", "Claude", 76, 118, "#FDBA74")
    draw_sprite(draw, "claude", 82, 164 + bob, scale=6)
    ex_lines = (
        ["No self-review!", "No summaries!", "Forwards pure raw", "file paths only."]
        if lang == "en"
        else ["严禁参与自审！", "严禁夹带总结解释！", "仅机械转发纯原始", "文件路径清单。"]
    )
    for i, ln in enumerate(ex_lines):
        draw.text((48, 276 + i * 30), ln, fill="#FECACA", font=get_font(13, bold=True))

    # Center Box: Gemini + Codex Read-Only Blind Audit
    draw.rounded_rectangle((264, 52, 654, 460), radius=18, fill=(16, 26, 48, 255), outline="#60A5FA", width=2)
    c_t = "Independent Read-Only Blind Auditors" if lang == "en" else "异构家族并行独立只读盲审"
    draw.text((284, 68), c_t, fill="#93C5FD", font=get_font(16, bold=True))

    # Gemini Card
    draw.rounded_rectangle((282, 106, 450, 294), radius=14, fill=(20, 33, 61, 255), outline="#60A5FA", width=1)
    draw_brand_nametag(img, draw, "gemini", "Gemini", 312, 118, "#93C5FD")
    draw_sprite(draw, "gemini", 322, 158 - bob, scale=5)
    g_sub = "Checks Physics & Units" if lang == "en" else "核查物理方程与边界"
    draw.text((296, 252), g_sub, fill="#DBEAFE", font=get_font(12, bold=True))

    # Codex Card
    draw.rounded_rectangle((468, 106, 636, 294), radius=14, fill=(18, 36, 46, 255), outline="#34D399", width=1)
    draw_brand_nametag(img, draw, "codex", "Codex", 502, 118, "#6EE7B7")
    draw_sprite(draw, "codex", 508, 158 + bob, scale=5)
    c_sub = "Checks for Weak Tests" if lang == "en" else "严查测试有无人为放水"
    draw.text((482, 252), c_sub, fill="#D1FAE5", font=get_font(12, bold=True))

    # Raw input manifest strip
    draw.rounded_rectangle((282, 312, 636, 442), radius=12, fill=(11, 19, 35, 255), outline="#38BDF8", width=1)
    r_hdr = "Pure Raw Inputs Audited Directly:" if lang == "en" else "盲审员直接读取纯原始文件："
    draw.text((298, 324), r_hdr, fill="#7DD3FC", font=get_font(13, bold=True))
    r_items = (
        ["Paper + QA_RAW.md + SPEC.md", "Code + Physics Constraint Test Scripts"]
        if lang == "en"
        else ["原始文献 + 原始问答(QA_RAW) + 契约(SPEC)", "实现代码 + 物理约束自动测试脚本本身"]
    )
    for i, it in enumerate(r_items):
        draw_status_badge(img, True, 298, 356 + i * 38, 20)
        draw.text((326, 356 + i * 38), it, fill="#E2E8F0", font=get_font(12, bold=True))

    # Right Box: Verbatim Clerk -> REVIEW_BOARD.md
    draw.rounded_rectangle((672, 52, 932, 460), radius=18, fill=(28, 24, 16, 255), outline="#F59E0B", width=2)
    k_t = "Non-Voting Clerk" if lang == "en" else "独立书记员子 Agent"
    draw.text((692, 68), k_t, fill="#FDE047", font=get_font(16, bold=True))
    draw_sprite(draw, "clerk", 756, 112 + bob, scale=5)
    draw.rounded_rectangle((690, 214, 914, 442), radius=12, fill=(15, 20, 32, 255), outline="#F59E0B", width=1)
    rb_hdr = "Review Board\n(REVIEW_BOARD.md)" if lang == "en" else "独立盲审看板\n(REVIEW_BOARD.md)"
    draw.text((706, 228), rb_hdr, fill="#FDE68A", font=get_font(13, bold=True))
    rb_pts = (
        ["Quotes verbatim", "Zero watering-down", "Preserves disagreements"]
        if lang == "en"
        else ["原话照录、零删减弱化", "不替主 AI 辩护", "审稿分歧并列保留原话"]
    )
    for i, pt in enumerate(rb_pts):
        if t >= i * 0.22:
            draw_status_badge(img, True, 706, 294 + i * 44, 20)
            draw.text((734, 294 + i * 44), pt, fill="#FEF3C7", font=get_font(12, bold=True))
    return img


def scene_4_delivery(t: float, lang: str) -> Image.Image:
    """t in [0, 1]: Fix + Delta Re-Audit + Researcher Final Check + Physics Constraints Re-Run [✓]."""
    hdr = "Act 4 · Delta Audit, Researcher Sign-Off & Physics Verified" if lang == "en" else "第四幕 · 联合整改、人类补充边界与物理测试终验闭环"
    img, draw = base_canvas(3, hdr, 0.75 + t * 0.25)
    hop = abs(int(6 * math.sin(t * math.tau * 2)))

    # Top Stage: All 3 Official-Icon Mascots + Researcher Celebrating
    draw.rounded_rectangle((28, 52, 932, 246), radius=18, fill=(13, 33, 29, 255), outline="#22C55E", width=2)
    cast_y = 108 - hop

    draw_brand_nametag(img, draw, "claude", "Claude", 88, 68, "#FDBA74")
    draw_sprite(draw, "claude", 86, cast_y, scale=6)

    draw_brand_nametag(img, draw, "gemini", "Gemini", 316, 68, "#93C5FD")
    draw_sprite(draw, "gemini", 314, cast_y, scale=6)

    draw_brand_nametag(img, draw, "codex", "Codex", 544, 68, "#6EE7B7")
    draw_sprite(draw, "codex", 542, cast_y, scale=6)

    r_lbl = "Researcher" if lang == "en" else "科研人员"
    draw.text((776, 70), r_lbl, fill="#7DD3FC", font=get_font(15, bold=True))
    draw_sprite(draw, "human", 764, cast_y, scale=6)

    # Bottom 3 Green-Badge Conceptual Completion Cards (Zero case-study data!)
    cards = (
        [
            ("Cross-Family Remediation", "Claude fixes issues & passes", "mandatory delta blind review"),
            ("Researcher Final Sign-Off", "Human inspects full process &", "adds any missed edge conditions"),
            ("Physics Tests Verified", "All PC-01, PC-02... tests re-run", "with real pass logs attached"),
        ]
        if lang == "en"
        else [
            ("跨家族联合整改与复核", "Claude 按《联合整改意见》修复", "并通过盲审员强制增量复核"),
            ("科研人员终审补充边界", "人结合完整过程提出修改意见", "补充遗漏的物理前提与边界条件"),
            ("物理约束重跑闭环交付", "强制重跑 PC-01, PC-02… 全部", "自动物理测试并贴出实测日志"),
        ]
    )

    for i, (ct, l1, l2) in enumerate(cards):
        cx = 28 + i * 306
        draw.rounded_rectangle((cx, 266, cx + 292, 456), radius=16, fill=(16, 27, 46, 255), outline="#22C55E", width=2)
        draw_status_badge(img, True, cx + 20, 286, 28)
        draw.text((cx + 58, 288), ct, fill="#86EFAC", font=get_font(15, bold=True))
        draw.text((cx + 22, 344), l1, fill="#E2E8F0", font=get_font(13, bold=True))
        draw.text((cx + 22, 376), l2, fill="#E2E8F0", font=get_font(13, bold=True))

    return img


def render_story(lang: str, gif_path: pathlib.Path, mp4_path: pathlib.Path) -> None:
    # 4 scenes: 3.5s + 3.0s + 3.0s + 2.5s = 12.0s @ 20fps (240 frames) so text is super comfortable to read
    counts = [70, 60, 60, 50]
    funcs = [scene_1_qa, scene_2_worktrees, scene_3_audit, scene_4_delivery]

    with tempfile.TemporaryDirectory() as tmp:
        tdir = pathlib.Path(tmp)
        fidx = 0
        for count, fn in zip(counts, funcs):
            for k in range(count):
                frame = fn(k / max(1, count - 1), lang).convert("RGB")
                frame.save(tdir / f"frame_{fidx:04d}.png")
                fidx += 1

        # High-definition H.264 MP4
        subprocess.run(
            [
                "ffmpeg", "-y", "-framerate", str(FPS), "-i", str(tdir / "frame_%04d.png"),
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-movflags", "+faststart",
                str(mp4_path),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        # Crisp 256-color palette GIF for instant GitHub README autoplay
        pal = tdir / "palette.png"
        subprocess.run(
            [
                "ffmpeg", "-y", "-i", str(tdir / "frame_%04d.png"),
                "-vf", "palettegen=max_colors=256:stats_mode=diff", str(pal),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        subprocess.run(
            [
                "ffmpeg", "-y", "-framerate", str(FPS), "-i", str(tdir / "frame_%04d.png"), "-i", str(pal),
                "-lavfi", "paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle",
                str(gif_path),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )


def main() -> None:
    root = pathlib.Path(__file__).resolve().parents[2]
    assets = root / "assets"
    render_story("en", assets / "physgate_story.gif", assets / "physgate_story.mp4")
    render_story("cn", assets / "physgate_story_cn.gif", assets / "physgate_story_cn.mp4")
    for fn in ["physgate_story.gif", "physgate_story.mp4", "physgate_story_cn.gif", "physgate_story_cn.mp4"]:
        p = assets / fn
        print(f"Rendered {fn}: {p.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
