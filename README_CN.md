# PhysGate — 让 AI 变成一个物理学家

<div align="center">

<img src="./assets/hero_banner.svg" width="100%" alt="PhysGate — 让 AI 变成一个物理学家" />

<br/>

[![CI](https://github.com/oldsixxiaolv/PhysGate/actions/workflows/ci.yml/badge.svg)](https://github.com/oldsixxiaolv/PhysGate/actions/workflows/ci.yml)
[![Release: v0.7.0](https://img.shields.io/badge/版本-v0.7.0-22C55E?style=flat-square&labelColor=0F172A)](https://github.com/oldsixxiaolv/PhysGate/releases/tag/v0.7.0)
[![License: MIT](https://img.shields.io/badge/License-MIT-0EA5E9?style=flat-square&labelColor=0F172A)](./LICENSE)
[![瞬时斜杠命令: /physgate-*](https://img.shields.io/badge/CLI与桌面端-%2Fphysgate--*-F59E0B?style=flat-square&labelColor=0F172A)](./skills/physgate-build/SKILL.md)

[English](./README.md) · **简体中文** · [`gate.py` 引擎](./skills/physgate-build/scripts/gate.py) · [学科与专题技能包](./skills/physgate-packs/SKILL.md)

</div>

**PhysGate** 是一套同时适配 **终端 CLI 与桌面端 GUI（Antigravity、Claude Code、Codex）** 的极简科学计算手动唤醒工具包。只需敲下 **`/physgate`**（Codex 输入 **`$physgate`**），客户端 **0 毫秒瞬间弹出原生下拉列表**，方向键 + Enter 直达四项核心命令；底层由零依赖标准库脚本 [`gate.py`](./skills/physgate-build/scripts/gate.py) 机械化兜底**写代码前 SHA-256 锁死物理测试、盲算隔离防泄漏、多家族并发盲算、询问人类的灵活回退、Stage 7 落盘人工终审与独立可移植学科专题包**。

---

## 12 秒概念动画短片

一眼看懂 **Claude**、**Gemini** 与 **Codex** 如何把容易物理失真的“凭感觉写代码”变成受物理定律严格约束的科研闭环：

<div align="center">
  <img src="./assets/physgate_story.gif" width="100%" alt="PhysGate 概念动画短片" />
</div>

---

## 为什么做科学计算需要 PhysGate？三个隐蔽翻车点

1. **「代码跑得飞快，物理全是错的」**：只给一句公式时，普通 AI 会悄悄替你猜边界通量、正负号约定、柱/球坐标体积元权重（$r$、$r^2\sin\theta$）或单位归一化，吐出几百行零报错却物理失真的代码。
2. **先写代码后补测试 = 顺着错逻辑盖章**：如果让 AI 写完求解器再自己补测试，或者人没有逐行严审测试就放行，测试只会把代码里的错符号原样抄一遍（满屏 `PASSED` 却违背守恒律）。
3. **「自己做题又自己出卷判卷」抓不出真问题**：如果让写求解器的模型自己出测试题、或者让主 AI 自己总结外部审查意见，极易出现放水与自我辩护偏见。

---

## 极速安装（CLI 与桌面端通用）

```bash
npx skills@latest add oldsixxiaolv/PhysGate -a claude-code -a antigravity -a codex -y
```

<details>
<summary><b>备选安装：零 Node 依赖软链接（macOS/Linux）与 Windows PowerShell 复制</b></summary>

```bash
# 若网络限制 HTTPS git clone，可改用 SSH：git clone git@github.com:oldsixxiaolv/PhysGate.git ~/Developer/PhysGate
git clone https://github.com/oldsixxiaolv/PhysGate.git ~/Developer/PhysGate
mkdir -p ~/.claude/skills ~/.gemini/config/skills ~/.agents/skills
for root in ~/.claude/skills ~/.gemini/config/skills ~/.agents/skills; do
  rm -f "$root/physgate"
  for s in physgate-design physgate-build physgate-audit physgate-packs; do
    dst="$root/$s"
    [ -L "$dst" ] && rm "$dst"
    [ -e "$dst" ] && mv "$dst" "${dst}.bak.$(date +%s)"
    ln -s "$HOME/Developer/PhysGate/skills/$s" "$dst"
  done
done
```

```powershell
New-Item -ItemType Directory -Force "$HOME\.claude\skills", "$HOME\.gemini\config\skills", "$HOME\.agents\skills" | Out-Null
foreach ($s in "physgate-design","physgate-build","physgate-audit","physgate-packs") {
  Copy-Item -Recurse -Force "$HOME\Developer\PhysGate\skills\$s" "$HOME\.claude\skills\$s"
  Copy-Item -Recurse -Force "$HOME\Developer\PhysGate\skills\$s" "$HOME\.gemini\config\skills\$s"
  Copy-Item -Recurse -Force "$HOME\Developer\PhysGate\skills\$s" "$HOME\.agents\skills\$s"
}
```

</details>

---

## 0 毫秒瞬时下拉（`/physgate`）：4 个同前缀命令与 `gate.py`

在输入框敲下 **`/physgate`**（Codex 输入 **`$physgate`**）立刻弹出原生下拉列表，上下方向键 + Enter 直达对应工作流，省去开场废话；涉及未发表手稿或涉密数据时只需在命令后加 **`c`**（如 `/physgate-build c`）立即开启保密防护（[`confidential-mode.md`](./skills/physgate-audit/references/confidential-mode.md)）：

<p align="center">
  <img src="./assets/mascot_workflow.svg" width="100%" alt="PhysGate 四项瞬时命令与专题包总览" />
</p>

| 瞬时命令 | 覆盖阶段与确认门 | 核心职责 | 工作区落盘交付文件 |
| :--- | :---: | :--- | :--- |
| **[`/physgate-design`](./skills/physgate-design/SKILL.md)** | Stage 1–2<br>*(`GATE 1`, `GATE 2`)* | 用「专业版 + 大白话版」开放追问揪出未声明的物理假设、边界与单位歧义（**不写任何业务代码**）。 | **`DESIGN.md`** |
| **[`/physgate-build`](./skills/physgate-build/SKILL.md)** | Stage 3–4<br>*(`GATE 3a`, `GATE 3b`)* | 挖掘值域正定、守恒律（$E, p, Q, \int\|\psi\|^2 dV=1$）、**简单特例手算核对**与**调输入看变化方向**（`gate.py packs` 自动融合学科包）；**写求解代码前由你亲手写或逐行严审 `tests/test_physics.py` 并由 `gate.py lock` 跨平台锁死 SHA-256**；砍掉多余的 `TICKETS.md` 与单文件 `git worktree` 折腾，直接编写精简求解器并用 `gate.py verify` 硬校验测试零篡改。 | **`SPEC.md`** + 锁死的 **`tests/test_physics.py`** + **求解器代码** |
| **[`/physgate-audit`](./skills/physgate-audit/SKILL.md)** | Stage 5–7<br>*(`GATE 4`, `STOP GATE 5`)* | 由 `gate.py stage` **从代码层强制隔离做题人与考官**；支持多家族并发盲算 + 中立空白考官；Stage 6 修完代码后**询问你是否回退 Stage 5 复审或直接通过**；最后在 **Stage 7（`🛑 STOP GATE 5`）** 将方程↔`file:line` 与 6 列库函数表落盘进 `AUDIT_REPORT.md`，运行私密算例并由你确认结项。 | **`AUDIT_REPORT.md`** *（按需附 **`tests/test_adversarial_cases.py`**）* |
| **[`/physgate-packs`](./skills/physgate-packs/SKILL.md)** | 便携专题包<br>*(`GATE X1 / P1–P3`)* | • **内置首发包**：[`general/equation-xray`](./skills/physgate-packs/domain-packs/general/equation-xray.pack.md)（盲读源码反推真实公式 $\to$ **`EQUATION_CHECK.md`**）与 [`atmosphere/atmospheric-physics`](./skills/physgate-packs/domain-packs/atmosphere/atmospheric-physics.pack.md)（大气科学物理约束包）；<br/>• **自生成 `.pack.md`**：由 `gate.py packs` 自动发现并校验可移植性——**可选私有存本机**（macOS `~/Library/Application Support/PhysGate/domain-packs/`，绝不弄乱家目录）或**提 PR 共享共建**（[`CONTRIBUTING.md`](./CONTRIBUTING.md)）。 | **`EQUATION_CHECK.md`** 或独立可移植 `<topic>/<slug>.pack.md` |

> **统一询问人类的灵活回退原则**：凡涉及「改完代码是否回退 Stage 5 复审」「发现矛盾是否回退上一阶段 / 上一任务」，**AI 一律展示实测状态询问你来决定**——需要严查就回退，清晰修复就直接放行。

### `/physgate-audit` 做题人与中立考官机械解耦机制

| 破壁引擎选项 | 谁负责按 `SPEC.md` 写求解器？（只做题、绝不出题） | 谁充当「空白考官兼书记员」？（只出题判卷、不写竞争求解器） |
| :--- | :--- | :--- |
| **`[1]` 本机空白考官子智能体** *(默认 · 零外部配置)* | 主 AI（`<solver_module>`） | **宿主客户端自带的「零上下文原生子 Agent」**（零主 AI 聊天历史）：往临时副本埋雷测 `tests/test_physics.py` 报警器、独立编写刁钻考卷查守恒残差、原样写出 `AUDIT_REPORT.md`。 |
| **`[2]` 多家族并发背靠背盲算 + 空白考官对账** *(增强可选 · 1–N 轮)* | 主 AI **+** `>= 1` 个异构家族盲算员**并发开工**——通过 `gate.py stage --for blind` **代码级拒绝放入求解器文件（只看 `SPEC.md` + 测试、绝不出题）**，各自交出 `ref_solver_<i>.py`。 | **配置 $\ge 2$ 个外部异构家族时，指派独立异构外部 CLI 当考官**（只配 1 个外部家族或涉密受限时由宿主零上下文子 Agent 当考官）：执行变异埋雷 + 独立出刁钻考卷同场对账，原样生成 `AUDIT_REPORT.md`。 |

---

## 完整 7 阶段与灵活回退协议流程图

<p align="center">
  <img src="./assets/protocol_flowchart.svg" width="100%" alt="PhysGate v0.7.0 瞬时命令、gate.py 锁死测试、解耦破壁与专题包流程图" />
</p>

---

## 实用建议

1. **聚焦一次能读完的单个科学计算模块**：把 PhysGate 用在边界清晰的单模块核心求解器上，不要直接套在庞大的业务工程仓库上。
2. **严审 `tests/test_physics.py` 并善用 1–2 个私密留出算例**：`gate.py lock` 锁死 SHA-256 前逐行核实公式与容差；可在 `.physgate_local/holdout/` 留存 1–2 个写代码时不给 AI 看的算例留到 Stage 7。
3. **零额外成本开启多家族并发盲算**：**DeepSeek**、**MiniMax**、**Qwen**（配合 **`cc-switch`**）或 **OpenCode 内置免费异构模型**（`opencode/*-free`）均可直接担任盲算或考官席位。
4. **绝不跳过 Stage 7（`🛑 STOP GATE 5`）亲自读代码**：亲自核对并落盘「方程↔`file:line` 映射」与「6 列外部库函数行为表」才是最终把关。

---

**设计灵感致谢**：*AlphaCodium*（流工程与测试锚点）· [`mattpocock/skills`](https://github.com/mattpocock/skills)（渐进式披露与苏格拉底式提问）· [`ARIS`](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep)（跨模型家族独立盲审）。基于 [MIT License](./LICENSE) 开源。
