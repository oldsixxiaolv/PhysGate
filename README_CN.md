# PhysGate — 让 AI 变成一个物理学家

<div align="center">

<img src="./assets/hero_banner.svg" width="100%" alt="PhysGate — 让 AI 变成一个物理学家" />

<br/>

[![CI](https://github.com/oldsixxiaolv/PhysGate/actions/workflows/ci.yml/badge.svg)](https://github.com/oldsixxiaolv/PhysGate/actions/workflows/ci.yml)
[![Release: v0.6.0](https://img.shields.io/badge/版本-v0.6.0-22C55E?style=flat-square&labelColor=0F172A)](https://github.com/oldsixxiaolv/PhysGate/releases/tag/v0.6.0)
[![License: MIT](https://img.shields.io/badge/License-MIT-0EA5E9?style=flat-square&labelColor=0F172A)](./LICENSE)
[![CLI & Desktop: /physgate](https://img.shields.io/badge/CLI与桌面端通用-%2Fphysgate-F59E0B?style=flat-square&labelColor=0F172A)](./skills/physgate/SKILL.md)

[English](./README.md) · **简体中文** · [完整协议文档](./docs/PROTOCOL_CN.md) · [学科与专题技能包](./skills/physgate/domain-packs/README.md)

</div>

**PhysGate** 是一个同时适配 **终端 CLI 与桌面端 GUI 应用**的科学计算模块化手动唤醒技能（Claude Code / Antigravity 输入 `/physgate` · Codex 输入 `$physgate`）。它把**写代码前人审锁死物理测试、做题人与中立考官彻底解耦的实证破壁、询问人类决定的灵活回退/复审机制、Stage 7 人工读代码终审、以及按专题组织的「学科物理约束与小技能包」**融为简洁清晰的四项菜单。

---

## 12 秒概念动画短片

一眼看懂 **Claude**、**Gemini** 与 **Codex** 如何把容易物理失真的“凭感觉写代码”变成受物理定律严格约束的科研闭环：

<div align="center">
  <img src="./assets/physgate_story.gif" width="100%" alt="PhysGate 概念动画短片" />
</div>

---

## 为什么做科学计算需要 PhysGate？三个最常见的隐蔽翻车点

1. **「代码跑得飞快，物理全是错的」**：只给一句公式时，普通 AI 会悄悄替你猜边界通量、正负号约定、柱/球坐标体积元权重（$r$、$r^2\sin\theta$）或单位归一化，吐出几百行零报错却物理失真的代码。
2. **先写代码后补测试 = 顺着错逻辑盖章**：如果让 AI 写完求解器再自己补测试，或者人没有逐行严审测试就放行，测试只会把代码里的错符号原样抄一遍（满屏 `PASSED` 却违背守恒律）。
3. **「自己做题又自己出卷判卷」抓不出真问题**：如果让写求解器的模型自己出测试题、或者让主 AI 自己总结外部审查意见，极易出现放水与自我辩护偏见。

---

## 极速安装（CLI 与桌面端通用）

```bash
npx skills@latest add oldsixxiaolv/PhysGate -s physgate -a claude-code -a antigravity -a codex -y
```

<details>
<summary><b>备选安装：零 Node 依赖软链接（macOS/Linux）与 Windows PowerShell 复制</b></summary>

```bash
# 若网络限制 HTTPS git clone，可改用 SSH：git clone git@github.com:oldsixxiaolv/PhysGate.git ~/Developer/PhysGate
git clone https://github.com/oldsixxiaolv/PhysGate.git ~/Developer/PhysGate
mkdir -p ~/.claude/skills ~/.gemini/config/skills ~/.agents/skills
for root in ~/.claude/skills ~/.gemini/config/skills ~/.agents/skills; do
  dst="$root/physgate"
  [ -L "$dst" ] && rm "$dst"
  [ -e "$dst" ] && mv "$dst" "${dst}.bak.$(date +%s)"
  ln -s ~/Developer/PhysGate/skills/physgate "$dst"
done
```

```powershell
New-Item -ItemType Directory -Force "$HOME\.claude\skills", "$HOME\.gemini\config\skills", "$HOME\.agents\skills" | Out-Null
Copy-Item -Recurse -Force "$HOME\Developer\PhysGate\skills\physgate" "$HOME\.claude\skills\physgate"
Copy-Item -Recurse -Force "$HOME\Developer\PhysGate\skills\physgate" "$HOME\.gemini\config\skills\physgate"
Copy-Item -Recurse -Force "$HOME\Developer\PhysGate\skills\physgate" "$HOME\.agents\skills\physgate"
```

</details>

---

## 唯一入口 `/physgate`：Task 1–3 与统一专题/学科技能包

输入 **`/physgate`**（Codex 输入 **`$physgate`**）后，在桌面端 GUI 与新版 CLI 中会直接弹出**可视化点选卡片**（纯文本环境自动切换为数字菜单，绝不使用任何会让桌面端卡死的后台终端阻塞命令）：

<p align="center">
  <img src="./assets/mascot_workflow.svg" width="100%" alt="PhysGate 模块化任务与专题包总览" />
</p>

### 第一步：先选保密模式（Open vs. Confidential）
- **`[1]` 公开研究模式（Open · 默认）** — 适合公开方程、教材/论文算例与非涉密代码，轻快直达。
- **`[2]` 保密防护模式（Confidential）** — 适合未发表手稿、受限实验/观测数据或涉密课题：`Private` 文件严禁出本机；外部模型 CLI 必须在你审批 SHA-256 文件白名单（`🛑 GATE 4`）后运行于只读容器 / `bwrap` 沙盒内（不通即阻断）。

### 第二步：按需选择 `Task 1 / 2 / 3` 或 `[4] 学科与专题技能包`

| 菜单选项 | 覆盖阶段与确认门 | 核心职责 | 工作区落盘交付文件 |
| :--- | :---: | :--- | :--- |
| **`[1]` Task 1 · 苏格拉底对齐与设计** | Stage 1–2<br>*(`GATE 1`, `GATE 2`)* | 用「专业版 + 大白话版」开放追问揪出未声明的物理假设、边界与单位歧义（**不写任何业务代码**）。 | **`DESIGN.md`** |
| **`[2]` Task 2 · 锁死测试与切块实现** | Stage 3–4 一体化<br>*(`GATE 3a`, `GATE 3b`)* | AI 协助挖掘值域正定、守恒律（$E, p, Q, \int\|\psi\|^2 dV=1$）、**简单特例手算核对**与**调输入看变化方向**（自动匹配**学科物理专题包**）供你拍板；**写求解代码前由你亲手写或逐行严审 `tests/test_physics.py` 并计算 SHA-256 锁死**（支持留存 `.physgate_local/holdout/` 私密算例）；随后在 `git worktree` 中实现求解器。 | **`SPEC.md`** + 锁死的 **`tests/test_physics.py`** + **`TICKETS.md`** + **求解器代码** |
| **`[3]` Task 3 · 实证破壁与人工终审** | Stage 5–7<br>*(`GATE 4`, `STOP GATE 5`)* | 执行**做题人与考官解耦**的实证破壁；Stage 6 修完代码后**询问你是否需要回退 Stage 5 复审或直接通过**；最后在 **Stage 7（`🛑 GATE 5`）** 展示方程↔`file:line` 与 6 列库函数表、运行私密算例并由你确认结项。 | **`AUDIT_REPORT.md`** *（按需附 **`tests/test_adversarial_cases.py`**）* |
| **`[4]` Domain & Topic Packs · 学科与专题技能包** | 按专题分类管理 | • **直接调用内置专题包**：包含 [`general/equation-xray`](./skills/physgate/domain-packs/general/equation-xray.pack.md)（盲读任意现成源码反推真实公式 $\to$ **`EQUATION_CHECK.md`**）与 [`atmosphere/atmospheric-physics`](./skills/physgate/domain-packs/atmosphere/atmospheric-physics.pack.md)（大气物理专题约束包）；<br/>• **自生成新专题包**：把本研究方向常见物理坑点一键生成 `.pack.md`，**可选仅存自己电脑或提 PR 共享到本仓库**！ | **`EQUATION_CHECK.md`** 或 [`domain-packs/<topic>/<slug>.pack.md`](./skills/physgate/domain-packs/README.md) |

> **全流程统一的灵活回退与复审原则**：凡是涉及「改完代码是否回退 Stage 5 复审」「发现矛盾是否回退上一阶段 / 上一 Task」等跳出当前流程的操作，**AI 一律展示实测状态并询问你来决定**——需要严查就回退复审，小修小补一眼看清就直接放行进入下一步，绝不死板折腾。

---

### 第三步：`Task 3` 的考官到底是谁？（做题人与考官彻底解耦）

| 破壁引擎选项 | 谁负责按 `SPEC.md` 写求解器？（只做题、绝不出题！） | 谁充当「空白考官兼书记员」？（只出题判卷记账、自己不写竞争求解器！） |
| :--- | :--- | :--- |
| **`[1]` 本机空白考官子智能体** *(默认 · 零外部配置)* | 主 AI（`Task 2` 写好的 `solver.py`） | **当前宿主客户端自带的「零上下文原生子 Agent」**（如 Claude Code 的 `Task` 子 Agent、Antigravity 的 `invoke_subagent`、Codex 的隔离子会话——不带主 AI 聊天历史）：<br/>① 往 `solver.py` 临时副本埋雷测 `tests/test_physics.py` 报警器；<br/>② 独立编写刁钻考卷查守恒残差与物理正定性；<br/>③ 原样写出 `AUDIT_REPORT.md`（不经主 AI 修饰）。 |
| **`[2]` 多家族背靠背盲算 + 空白考官对账** *(增强可选 · 1–N 轮)* | 主 AI（`solver.py`）**+** `>= 1` 个异构家族盲算员（如 Gemini、Codex、DeepSeek、Qwen 或 OpenCode 免费模型）——它们**只看 `SPEC.md` + `tests/test_physics.py`（绝不看 `solver.py`，也绝不自己出附加题！）**，各自交出 `ref_solver_<i>.py` 后退场。 | **当配了 $\ge 2$ 个外部异构家族时，直接指派另一个异构外部模型独立无状态进程当考官**（例如主 AI 是 Claude：让 Gemini 当盲算员写 `ref_solver`，让 Codex 当中立考官出卷对账，连主 AI 同源家族盲区都一并规避；若只配了 1 个外部家族，则由宿主零上下文子 Agent 当考官跑客观对账脚本）：<br/>① 执行埋雷测报警器；<br/>② 独立出刁钻考卷，让 `solver.py` 与 `ref_solver_<i>.py` 同卷比对数值；<br/>③ 原样生成 `AUDIT_REPORT.md` 直接呈交给你！ |

## 完整 7 阶段与灵活回退协议流程图

<p align="center">
  <img src="./assets/protocol_flowchart.svg" width="100%" alt="PhysGate v0.6.0 模块化任务、解耦破壁、询问式回退与专题包流程图" />
</p>

逐阶段协议细则、五大通用物理条件维度、专题包架构与保密沙盒规范，请参阅 **[`docs/PROTOCOL_CN.md`](./docs/PROTOCOL_CN.md)**。

---

## 学科与专题技能包（Domain & Topic Packs）：首发内置包与开源共建

[`skills/physgate/domain-packs/`](./skills/physgate/domain-packs/README.md) 现已内置两款开箱即用的专题包：
- **[`general/equation-xray.pack.md`](./skills/physgate/domain-packs/general/equation-xray.pack.md)** — **通用专题：代码逆向还原物理公式**（屏蔽注释盲读任意源码还原真实算式与 6 列外部库行为表，落盘 `EQUATION_CHECK.md`）。
- **[`atmosphere/atmospheric-physics.pack.md`](./skills/physgate/domain-packs/atmosphere/atmospheric-physics.pack.md)** — **Atmosphere（大气科学物理约束包）**（涵盖湿空气比湿 $q$ 与混合比 $w$ 及气压依赖、静力标高与 Dines 整层能量恒等式、三维与 $f$ 平面科氏力零做功及气压垂直速度 $\omega$ 符号、灰体辐射平衡极限与对数风速廓线粗糙度下界等）。

平时科研中遇到本方向常见物理坑点时，随时运行 **`/physgate` → `[4] Domain & Topic Packs`** 自生成 `.pack.md`：**既可私有保存在自己电脑上**（macOS `~/Library/Application Support/PhysGate/domain-packs/`，绝不弄乱家目录），**也可提 PR 共享到大仓库**——目前仓库仅发布实打实有内容的 `atmosphere/`（大气科学）与 `general/`（代码逆向公式核对）模块，不预建空壳文件夹；后续其他物理专业的同学提交 PR 时再按需创建对应专业目录，详见 [`CONTRIBUTING.md`](./CONTRIBUTING.md)。

---

## 实用建议

1. **聚焦一次能读完的单个科学计算模块**：请把 PhysGate 用在边界清晰的科学计算微任务（单模块核心求解器）上，不要直接套在庞大的软件工程仓库上。
2. **严审 `tests/test_physics.py` 并善用 1–2 个私密留出算例**：在 Stage 3 锁死 SHA-256 前逐行核实公式与容差；同时可在 `.physgate_local/holdout/` 放 1–2 个写代码时不给 AI 看的算例留到 Stage 7。
3. **开启多家族盲算无需额外订阅昂贵商业模型**：**DeepSeek**、**MiniMax**、**Qwen**（配合 **`cc-switch`**）或 **OpenCode 内置免费异构模型**（`opencode/*-free`）都能零成本充当异构盲算或考官席位。
4. **绝不跳过 Stage 7（`🛑 GATE 5`）亲自读代码**：任何测试与破壁审查都不能替代你亲自核对「方程↔`file:line` 映射」与「6 列外部库函数行为表」。

---

**设计灵感致谢**：*AlphaCodium*（流工程与测试锚点）· [`mattpocock/skills`](https://github.com/mattpocock/skills)（渐进式披露与苏格拉底式提问）· [`ARIS`](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep)（跨模型家族独立盲审）。基于 [MIT License](./LICENSE) 开源。
