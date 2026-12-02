# PhysGate — 让 AI 变成一个物理学家

<div align="center">

<img src="./assets/hero_banner.svg" width="100%" alt="PhysGate — 让 AI 变成一个物理学家" />

<br/>

[![CI](https://github.com/oldsixxiaolv/PhysGate/actions/workflows/ci.yml/badge.svg)](https://github.com/oldsixxiaolv/PhysGate/actions/workflows/ci.yml)
[![Release: v0.7.2](https://img.shields.io/badge/版本-v0.7.2-22C55E?style=flat-square&labelColor=0F172A)](https://github.com/oldsixxiaolv/PhysGate/releases/tag/v0.7.2)
[![License: MIT](https://img.shields.io/badge/License-MIT-0EA5E9?style=flat-square&labelColor=0F172A)](./LICENSE)
[![瞬时斜杠命令: /physgate-*](https://img.shields.io/badge/CLI与桌面端-%2Fphysgate--*-F59E0B?style=flat-square&labelColor=0F172A)](./skills/physgate-build/SKILL.md)

[English](./README.md) · **简体中文**

</div>

**PhysGate** 是一套同时适配 **终端 CLI 与桌面端应用（Antigravity、Claude Code、Codex）** 的科学计算手动唤醒工具包。它杜绝 AI 替你瞎猜物理假设、先写代码后补“走过场测试”、以及自己给自己判卷，把**所有物理拍板权交给你、写代码前锁死物理测试、找独立考官实证破壁，并坚持读完代码里的真实公式才结项**。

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

## 怎么使用

在输入框里直接敲 **`/physgate`**（Codex 里敲 **`$physgate`**），马上会弹出 4 个命令，用 **方向键 `↑`/`↓` + `Enter`** 选中就能直接开始。如果你的数据或论文还没发表、需要保密，在命令后面多敲一个 **`c`**（比如 `/physgate-build c`）就会开启**保密模式**（[`confidential-mode.md`](./skills/physgate-audit/references/confidential-mode.md)）。

<p align="center">
  <img src="./assets/mascot_workflow.svg" width="100%" alt="PhysGate 四项命令总览" />
</p>

| 命令 | 阶段与确认门 | 大白话说明：这一步具体干什么？ | 保存下来的文件 |
| :--- | :---: | :--- | :--- |
| **[`/physgate-design`](./skills/physgate-design/SKILL.md)** | Stage 1–2<br>*(`STOP GATE 1 & 2`)* | **动手写代码前，先把物理问题聊透。** AI 用「专业版 + 大白话版」问清单位、边界条件、坐标权重和近似假设，全由你拍板（不写任何代码）。 | **`DESIGN.md`** |
| **[`/physgate-build`](./skills/physgate-build/SKILL.md)** | Stage 3–4<br>*(`STOP GATE 3a`, `3b`)* | **先把物理测试锁死，再让 AI 写求解器。** 一起定好物理底线（值域正定、守恒律、简单特例手算核对、调输入看变化方向，并自动套用匹配的学科专题包）。**写求解代码前**由你亲手写或逐行审过 `tests/test_physics.py`，用 [`gate.py`](./skills/physgate-build/scripts/gate.py) 上 SHA-256 指纹锁；AI 写完简洁求解器后再用 `gate.py verify` 证明测试一个字节没动过。 | **`SPEC.md`** + 锁死的 **`tests/test_physics.py`** + **求解器代码** |
| **[`/physgate-audit`](./skills/physgate-audit/SKILL.md)** | Stage 5–7<br>*(`STOP GATE 4`, `STOP GATE 5`)* | **找独立考官挑毛病，最后你读完代码签字结项。** 独立空白考官（绝不是写代码的 AI）往代码副本里故意埋雷测你的测试灵不灵、出刁钻合法算例（可选让其他 AI 家族并发背靠背盲算；保密模式发外部 AI 前会在 **`STOP GATE 4`** 停下让你批文件清单和沙盒）。修完代码后**问你要不要复审**；最后在 **`STOP GATE 5`** 把方程↔代码行号和 6 列库函数表存进 `AUDIT_REPORT.md`，等你读完并跑完私密算例才结项。 | **`AUDIT_REPORT.md`** *（按需附 **`tests/test_adversarial_cases.py`**）* |
| **[`/physgate-packs`](./skills/physgate-packs/SKILL.md)** | 随时可用<br>*(`GATE X1 / P1–P3`)* | **挂载学科物理包，或直接反查现成代码。** 可运行内置的 [`general/equation-xray`](./skills/physgate-packs/domain-packs/general/equation-xray.pack.md)（不看注释盲读任意代码反推真实公式 $\to$ **`EQUATION_CHECK.md`**）和 [`atmosphere/atmospheric-physics`](./skills/physgate-packs/domain-packs/atmosphere/atmospheric-physics.pack.md)（大气科学包），也能把自己研究方向常踩的物理坑一键存成 `.pack.md` 留在自己电脑上（macOS `~/Library/Application Support/PhysGate/domain-packs/`）或提 PR 共享（[`CONTRIBUTING.md`](./CONTRIBUTING.md)）。 | **`EQUATION_CHECK.md`** 或可移植 `<topic>/<slug>.pack.md` |

> **不搞死板循环——要不要回退全由你说了算**：不管是在 Stage 6 修完代码，还是中途发现前面假设有矛盾，AI 都会把改动和实测证据摆出来，**问你是直接通过、回退复审还是改上游设计**。

### `/physgate-audit` 里谁写代码、谁当考官？（绝不自己给自己判卷）

| 模式 | 谁负责写求解器？ | 谁充当独立空白考官？ |
| :--- | :--- | :--- |
| **`[1]` 默认模式 *(零额外配置)*** | 主 AI（`<solver_module>`） | **不带聊天记录的空白子 Agent**：往代码临时副本里埋雷测 `tests/test_physics.py` 能不能报警、独立出刁钻考卷查守恒残差，原样写出 `AUDIT_REPORT.md`。 |
| **`[2]` 多家族模式 *(可选 · 1–N 轮)*** | 主 AI **+** 1 个或多个其他 AI 家族**同时盲算**（`gate.py stage --for blind` 从代码层禁止它们看到你的求解器，只看 `SPEC.md` + 测试、也绝不出考题）。 | **配了 $\ge 2$ 个外部家族时由另一个独立 AI 家族 CLI 当考官**（只配 1 个外部家族或涉密受限时由空白子 Agent 当考官）：跑埋雷检查 + 把你的求解器和盲算参考解拉到同一张刁钻考卷上对账，原样写出 `AUDIT_REPORT.md`。*（保密模式下调用外部 AI 前必停 **`STOP GATE 4`** 让你审批 SHA-256 清单与沙盒。）* |

---

## 完整 7 阶段与灵活回退协议流程图

<p align="center">
  <img src="./assets/protocol_flowchart.svg" width="100%" alt="PhysGate v0.7.2 完整 7 阶段与 STOP GATE 1-5 协议流程图" />
</p>

---

## 实用建议

1. **聚焦一次能读完的单个科学计算模块**：把 PhysGate 用在边界清晰的单模块核心求解器上，不要直接套在庞大的业务工程仓库上。
2. **严审 `tests/test_physics.py` 并善用 1–2 个私密留出算例**：`gate.py lock` 锁死 SHA-256 前逐行核实公式与容差；可在 `.physgate_local/holdout/` 留存 1–2 个写代码时不给 AI 看的算例留到 **`STOP GATE 5`**。
3. **零额外成本开启多家族并发盲算**：**DeepSeek**、**MiniMax**、**Qwen**（配合 **`cc-switch`**）或 **OpenCode 内置免费异构模型**（`opencode/*-free`）均可直接担任盲算或考官席位。
4. **绝不跳过 Stage 7（`🛑 STOP GATE 5`）亲自读代码**：亲自核对并落盘「方程↔`file:line` 映射」与「6 列外部库函数行为表」才是最终把关。

---

**设计灵感致谢**：*AlphaCodium*（流工程与测试锚点）· [`mattpocock/skills`](https://github.com/mattpocock/skills)（渐进式披露与苏格拉底式提问）· [`ARIS`](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep)（跨模型家族独立盲审）。基于 [MIT License](./LICENSE) 开源。
