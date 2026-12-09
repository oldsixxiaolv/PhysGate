# PhysGate — 让 AI 变成一个物理学家

<div align="center">

<img src="./assets/hero_banner.svg" width="100%" alt="PhysGate — 让 AI 变成一个物理学家" />

<br/>

[![CI](https://github.com/oldsixxiaolv/PhysGate/actions/workflows/ci.yml/badge.svg)](https://github.com/oldsixxiaolv/PhysGate/actions/workflows/ci.yml)
[![Release: v0.9.0](https://img.shields.io/badge/版本-v0.9.0-22C55E?style=flat-square&labelColor=0F172A)](https://github.com/oldsixxiaolv/PhysGate/releases/tag/v0.9.0)
[![License: MIT](https://img.shields.io/badge/License-MIT-0EA5E9?style=flat-square&labelColor=0F172A)](./LICENSE)
[![CLI与桌面端: /physgate-*](https://img.shields.io/badge/CLI与桌面端-%2Fphysgate--*-F59E0B?style=flat-square&labelColor=0F172A)](./skills/physgate-build/SKILL.md)

[English](./README.md) · **简体中文**

</div>

**PhysGate** 是一套同时适配 **终端 CLI 与桌面端应用（Antigravity、Claude Code、Codex）** 的科学计算手动唤醒工具包。它把**所有物理拍板权留给你**，要求在写求解代码**之前**先用 SHA-256 锁死物理测试，用独立考官做实证破壁，并坚持读完代码里的真实公式才结项。

---

## 12 秒概念短片

<div align="center">
  <img src="./assets/physgate_story.gif" width="100%" alt="PhysGate 12 秒概念短片" />
</div>

---

## 为什么需要 PhysGate？

1. **「跑得飞快，物理全错」**：普通 AI 会默默替你猜边界通量、正负号约定、坐标权重（$r$、$r^2\sin\theta$）或单位归一化，只为立刻吐出几百行代码。
2. **先写代码后补测试 = 走过场**：让 AI 写完代码再补测试，或者不逐行核对就放行，测试只会把代码里的错符号原样抄一遍。
3. **自己写题自己判卷抓不出真问题**：让写求解器的 AI 自己出考题或总结审查意见，极易出现自我辩护与盲区。

---

## 极速安装

```bash
npx skills@latest add oldsixxiaolv/PhysGate -g -a claude-code -a antigravity -a codex -y
```

> 需要 **Python 3**（运行锁死物理测试需安装 `pytest`：`pip install pytest numpy`）。

<details>
<summary><b>备选安装：零 Node 依赖软链接（macOS/Linux）与 Windows PowerShell 复制</b></summary>

```bash
# 若网络限制 HTTPS git clone，可改用 SSH：git clone git@github.com:oldsixxiaolv/PhysGate.git ~/Developer/PhysGate
git clone https://github.com/oldsixxiaolv/PhysGate.git ~/Developer/PhysGate
mkdir -p ~/.claude/skills ~/.gemini/config/skills ~/.agents/skills
for root in ~/.claude/skills ~/.gemini/config/skills ~/.agents/skills; do
  rm -f "$root/physgate"
  for s in physgate-init physgate-design physgate-build physgate-audit physgate-packs; do
    dst="$root/$s"
    [ -L "$dst" ] && rm "$dst"
    [ -e "$dst" ] && mv "$dst" "${dst}.bak.$(date +%s)"
    ln -s "$HOME/Developer/PhysGate/skills/$s" "$dst"
  done
done
```

```powershell
git clone https://github.com/oldsixxiaolv/PhysGate.git "$HOME\Developer\PhysGate"
New-Item -ItemType Directory -Force "$HOME\.claude\skills", "$HOME\.gemini\config\skills", "$HOME\.agents\skills" | Out-Null
foreach ($s in "physgate-init","physgate-design","physgate-build","physgate-audit","physgate-packs") {
  foreach ($root in "$HOME\.claude\skills", "$HOME\.gemini\config\skills", "$HOME\.agents\skills") {
    $dst = Join-Path $root $s
    if (Test-Path $dst) { Remove-Item -Recurse -Force $dst }
    Copy-Item -Recurse -Force "$HOME\Developer\PhysGate\skills\$s" $dst
  }
}
```

</details>

---

## 怎么使用

打开你的**论文文件夹**，直接敲 **`/physgate`**（Codex 里敲 **`$physgate`**），马上弹出 5 个命令，用 **方向键 `↑`/`↓` + `Enter`** 选中即可。不同论文文件夹天然隔离；在同一篇论文里也可以创建**多个彼此独立的小任务**（`physgate/<task>/`），互不覆盖、绝不串单位和假设。遇到未发表数据或论文需要保密，可以在 `/physgate-init` 中一次设为 `Confidential`，或在命令后加 **`c`**（如 `/physgate-build c`）开启**保密模式**（[`confidential-mode.md`](./skills/physgate-audit/references/confidential-mode.md)）。

<p align="center">
  <img src="./assets/mascot_workflow.svg" width="100%" alt="PhysGate 五项命令速查卡" />
</p>

| 命令 | 确认门 | 这一步具体做什么？ | 产出文件 |
| :--- | :---: | :--- | :--- |
| **[`/physgate-init`](./skills/physgate-init/SKILL.md)** | 论文初始化 | 选择中/英文、新手引导或老手跳过、公开/保密默认模式；后台自动**默认静音其他无关技能**（禁止自动抢戏，仅允许你显式点名调用），并可随时查看或切换论文内各个小任务。 | `AGENTS.md` / `CLAUDE.md` / `GEMINI.md` 专注护栏 + `.physgate_local/paper.json` |
| **[`/physgate-design`](./skills/physgate-design/SKILL.md)** | `STOP GATE 1 & 2` | 选择新建独立小任务（`physgate/<task>/`）或继续已有小任务*（自动附带实时进度）*，通过「专业版 + 大白话版」问答把单位、边界和模型假设全部聊透（**不写任何代码**）。 | **`DESIGN.md`** |
| **[`/physgate-build`](./skills/physgate-build/SKILL.md)** | `STOP GATE 3a / 3b` | 定好物理底线，由你亲手写或逐行审完 `tests/test_physics.py` 并通过 [`gate.py`](./skills/physgate-build/scripts/gate.py) 为该小任务单独锁死 SHA-256 **之后**，再让 AI 写出精简求解器。 | **`SPEC.md`** + 锁死的 **`tests/test_physics.py`** + **求解器** |
| **[`/physgate-audit`](./skills/physgate-audit/SKILL.md)** | `STOP GATE 4 / 5` | 找独立空白考官（绝不是写代码的 AI）埋雷测测试、出刁钻算例（可选多家族并发盲算）；修完后问你要不要复审；读完代码里的真实公式才结项。 | **`AUDIT_REPORT.md`** *（按需附 **`tests/test_adversarial_cases.py`**）* |
| **[`/physgate-packs`](./skills/physgate-packs/SKILL.md)** | 随时可用 | 运行 [`general/equation-xray`](./skills/physgate-packs/domain-packs/general/equation-xray.pack.md) 或 [`atmosphere/atmospheric-physics`](./skills/physgate-packs/domain-packs/atmosphere/atmospheric-physics.pack.md)，或手动把你验证过的领域坑沉淀成本地私有包 / 提 PR 共享（[`CONTRIBUTING.md`](./CONTRIBUTING.md)）。 | **`EQUATION_CHECK.md`** 或可移植 `.pack.md` |

- **做题人绝不自己判卷**：`/physgate-audit` 默认由零聊天记录的空白子 Agent 埋雷出题；也可以开启**多家族模式**，让其他 AI 家族并发背靠背盲算（`gate.py` 禁止它们看到你的求解器），再由独立考官同卷对账。*（保密模式下调用任何外部 AI 前必停 **`STOP GATE 4`** 审批清单与沙盒。）*
- **要不要回退全听你的**：不搞死板自动死循环——小修小补跑通 `gate.py verify` 与 `pytest` 就直接过，需要严查就让它回退复审。
- **30 秒看真实端到端示例**：直接查看 [`examples/grey-slab/`](./examples/grey-slab/physgate/grey-slab/AUDIT_REPORT.md)（含完整 `DESIGN.md`、`SPEC.md`、锁死的 `tests/test_physics.py`、`src/radiative_slab.py` 以及带实替变异体 diff 与 Stage 7 结项表的 `AUDIT_REPORT.md`）。

---

## 完整协议蓝图（7 阶段 · 5 道人工确认门）

<p align="center">
  <img src="./assets/protocol_flowchart.svg" width="100%" alt="PhysGate v0.9.0 7 阶段与 5 道人工确认门协议蓝图" />
</p>

---

## 写给读者的话

PhysGate 是写给真正懂自己物理模型、希望借助 AI 提速科学计算、但绝不接受“悄悄算错物理”的科研工作者和同学的。几句实在话供你参考：

1. **一个论文文件夹，装下多个互不干扰的小任务**：打开你的论文目录，先跑一次 `/physgate-init` 自动静音其他无关技能的打扰，之后用 `/physgate-design` 为每个可一次读完的核心物理模块建独立的 `physgate/<task>/`——完全不打乱你论文原有的 `src/` 和 `data/`，且不同小任务之间绝不互相覆盖或串假设。
2. **通过与 PhysGate 的长时间相处，让你的 AI 真正学会你的科研领域**：PhysGate **绝不会**背着你偷偷记录闲聊或把旧论文的单位、假设串进新课题；而随着你长期使用 PhysGate，把每次科研中亲手验证过的领域陷阱、经典极限和习惯通过 `/physgate-packs` 沉淀到本机私有库后，你的 AI 会逐步成长为真正懂你研究方向与专业领域的专属协作者——只记你亲手放行的真规律。
3. **你自己的眼睛永远是最后一道防线**：在 `gate.py lock` 锁死 SHA-256 之前花几分钟逐行核对 `tests/test_physics.py`（顺手在 `.physgate_local/holdout/` 留 1–2 个不给 AI 看的私密算例）。千万别跳过 **`STOP GATE 5`**——亲自看一遍存盘的「方程↔`file:line` 对照」与「7 列库函数行为表」，才是真正的科研底气。
4. **零额外订阅费也能开多家族盲算，欢迎共建领域包**：主 AI 之外，配合 **DeepSeek**、**MiniMax**、**Qwen**（通过 `cc-switch`）或 **OpenCode 内置免费异构模型**（`opencode/*-free`）即可零成本搭起跨家族考场；如果你的研究方向也总遇到 AI 反复踩的经典坑，欢迎随时提 PR（[`CONTRIBUTING.md`](./CONTRIBUTING.md)）分享给同行。

---

**设计灵感致谢**：*AlphaCodium* · [`mattpocock/skills`](https://github.com/mattpocock/skills) · [`ARIS`](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep)。基于 [MIT License](./LICENSE) 开源。
