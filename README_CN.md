# PhysGate — 让 AI 变成一个物理学家

<div align="center">

<img src="./assets/hero_banner.svg" width="100%" alt="PhysGate — 让 AI 变成一个物理学家" />

<br/>

[![CI](https://github.com/oldsixxiaolv/PhysGate/actions/workflows/ci.yml/badge.svg)](https://github.com/oldsixxiaolv/PhysGate/actions/workflows/ci.yml)
[![Version: v0.10.0](https://img.shields.io/badge/版本-v0.10.0-22C55E?style=flat-square&labelColor=0F172A)](./.claude-plugin/plugin.json)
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

> 需要 **Python 3**（`pip install pytest numpy`，可运行 `./physgate doctor` 一键体检或 `./physgate demo` 2 秒体验全流程）。弱化校验的绕过参数与 `close-gate5` 在各客户端均要求非管道 `stdin` TTY 校验*（注：支持 PTY 的 Agent 需依赖 Claude `PreToolUse`/`Stop` 运行时钩子，而非仅靠 `isatty()`）*；按 **Claude Code 插件**安装（`claude plugin marketplace add oldsixxiaolv/PhysGate && claude plugin install physgate@physgate`）即可启用 [`hooks/physgate-hooks.json`](./hooks/physgate-hooks.json)。

<details>
<summary><b>备选安装：零 Node 依赖软链接（macOS/Linux）与 Windows PowerShell 复制</b></summary>

```bash
# 目录映射：~/.claude/skills（Claude Code）、~/.gemini/config/skills（Antigravity/Gemini）、~/.agents/skills（Codex）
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
| **[`/physgate-init`](./skills/physgate-init/SKILL.md)** | 论文初始化 | 选择中/英文、新手引导或老手跳过、公开/保密默认模式；在 `AGENTS.md` / `CLAUDE.md` / `GEMINI.md` 写入专注护栏，指示 AI 不自动触发无关技能（仍允许你显式点名调用），并可通过 `gate.py status` 查看或切换论文内各小任务。 | `AGENTS.md` / `CLAUDE.md` / `GEMINI.md` 专注护栏 + `.physgate_local/paper.json` |
| **[`/physgate-design`](./skills/physgate-design/SKILL.md)** | `STOP GATE 1 & 2` | 选择新建独立小任务（`physgate/<task>/`）或继续已有小任务*（自动附带实时进度）*，通过「专业版 + 大白话版」问答把单位、边界和模型假设全部聊透（**不写任何代码**）。 | **`DESIGN.md`** |
| **[`/physgate-build`](./skills/physgate-build/SKILL.md)** | `STOP GATE 3a / 3b` | 定好物理底线，由你亲手写或逐行审完 `tests/test_physics.py` 并通过 [`gate.py`](./skills/physgate-build/scripts/gate.py) 为该小任务单独锁死 SHA-256 **之后**，再让 AI 写出精简求解器。 | **`SPEC.md`** + 锁死的 **`tests/test_physics.py`** + **求解器** |
| **[`/physgate-audit`](./skills/physgate-audit/SKILL.md)** | `STOP GATE 4 / 5` | 找独立空白考官（绝不是写代码的 AI）埋雷测测试、出刁钻算例（可选多家族并发盲算）；修完后问你要不要复审；读完代码里的真实公式才结项。 | **`AUDIT_REPORT.md`** *（按需附 **`tests/test_adversarial_cases.py`**）* |
| **[`/physgate-packs`](./skills/physgate-packs/SKILL.md)** | 随时可用 | 运行 [`atmosphere/atmospheric-physics`](./skills/physgate-packs/domain-packs/atmosphere/atmospheric-physics.pack.md)、[`pde-numerics/pde-verification`](./skills/physgate-packs/domain-packs/pde-numerics/pde-verification.pack.md)、[`quantum-mechanics/quantum-mechanics`](./skills/physgate-packs/domain-packs/quantum-mechanics/quantum-mechanics.pack.md)、[`classical-mechanics/symplectic-dynamics`](./skills/physgate-packs/domain-packs/classical-mechanics/symplectic-dynamics.pack.md) 或 [`general/equation-xray`](./skills/physgate-packs/domain-packs/general/equation-xray.pack.md)，或手动沉淀本地私有包 / 提 PR 共享（[`CONTRIBUTING.md`](./CONTRIBUTING.md)）。 | **`EQUATION_CHECK.md`** 或可移植 `.pack.md` |

- **做题人绝不自己判卷**：`/physgate-audit` 默认由零聊天记录的空白子 Agent 埋雷出题；也可以开启**多家族模式**，让其他 AI 家族并发背靠背盲算（`gate.py` 禁止它们看到你的求解器），再由独立考官同卷对账。*（保密模式下调用任何外部 AI 前必停 **`STOP GATE 4`** 审批清单与沙盒。）*
- **要不要回退全听你的**：不搞死板自动死循环——小修小补跑通 `gate.py verify` 与 `pytest` 就直接过，需要严查就让它回退复审。
- **六个 CI 实跑的真实端到端示例** *（全新克隆后直接运行 `./physgate test --project examples/<slug>` 即可自动校验 `SPEC.md` SHA-256 并运行全套物理测试；6 个示例共 18 个物理变异体全部在 CI 实跑复验；`./physgate lock` 强制检查 `--solver-absent`、全档位 AST `# physgate-tier:` 容差上限及由网格细化循环驱动的 `pde` 档 `log(e1/e2)` 与数据流 GCI/残差检验；`./physgate audit-solver` 静态扫描 Python/Fortran/C/Julia 求解器未设种子 RNG/`float32`/`f4`/相消/默认 `solve_ivp`；`audit-import` 实跑复验变异体与必填非平凡刁钻算例；`packs --validate` 在 AST 白名单与系统沙盒内实跑公式自检，无系统沙盒时 fail-closed）*：
  - **代数标量 + COESA 1976 基准与单层 $u_{\text{val}}$ 一致性检验**：[`examples/grey-slab/`](./examples/grey-slab/physgate/grey-slab/AUDIT_REPORT.md)（完整 `DESIGN.md`、`SPEC.md`、锁死测试、经字面量与运算符核验的 `verify-xray` [`EQUATION_CHECK.md`](./examples/grey-slab/physgate/grey-slab/EQUATION_CHECK.md)、地球标定 $\varepsilon_{\text{eff}}=0.77$（*非零调参*）单层强迫一致性检验 $+1.103\ \text{K}$ 与火星 $T_e = 209.83\ \text{K}$ 以具区分力 $|E|\le u_{\text{val}}$ 检验、COESA 1976 基准 $\le 0.01\%$ 对比常重力 $0.242\%$、3 个 CI 复验击杀及 256-bit `Closure-Digest`）。
  - **一维抛物型 PDE + 独立空间/时间阶与联合 MMS + Roache GCI（$F_s=1.25$）**：[`examples/heat-1d-mms/`](./examples/heat-1d-mms/physgate/heat-1d-mms/AUDIT_REPORT.md)（Crank–Nicolson 扩散求解器，实测独立空间阶 $p_x \approx 2.00$、时间阶 $p_t \approx 2.00$ 与联合 3 网格 $h$-加权 $L_2$ MMS $p_{L_2} \approx 2.001$、无解析解标量 SRQ 与场 $L_2$ Roache GCI 均以 $1.247\times$ 包络真值、代数残差 $1.78\times 10^{-15}$、`explicit-euler` 刚性对比、300 K 铜本征模（`Code-Verif`）与合成 ASTM E230 $u_{\text{num}}+u_{\text{in}}+u_D$ 不确定度传递练习（*非真实实验室数据*）、3 个 CI 复验击杀及 256-bit `Closure-Digest`）。
  - **一维双曲型 PDE + 严格 CFL 边界 + 非光滑 TVD 与 Gibbs 对比**：[`examples/advection-1d/`](./examples/advection-1d/physgate/advection-1d/AUDIT_REPORT.md)（周期守恒迎风与 Lax–Wendroff，3 网格 MMS $p_{\text{upw}}=0.978$ / $p_{\text{lw}}=2.001$ + Roache GCI $1.261\times$、严格 $|\nu|\le 1$ CFL 边界对比 $|\nu|=1.05$ Nyquist 发散、质量守恒 $10^{-13}$、非光滑方波 Godunov TVD 对比 Gibbs $[-0.20, 1.20]$、3 个 CI 复验击杀及 256-bit `Closure-Digest`）。
  - **一维量子力学幺正演化、Ehrenfest 与拉伸网格**：[`examples/quantum-1d/`](./examples/quantum-1d/physgate/quantum-1d/AUDIT_REPORT.md)（CN 薛定谔与 `build_box_hamiltonian` 3 网格 $p\approx 2.000$、拉伸网格对称有限体积厄米算子 $E_1$ 相对误差 $7.3\times 10^{-6}$、频谱海森堡与运动高斯 Ehrenfest 达 $10^{-12}$、100 步幺正守恒、3 个 CI 复验击杀及 256-bit `Closure-Digest`）。
  - **二维非线性椭圆 PDE + 二次收敛 Newton–Raphson + 2D MMS 与 Roache GCI**：[`examples/poisson-2d-nl/`](./examples/poisson-2d-nl/physgate/poisson-2d-nl/AUDIT_REPORT.md)（$[0,1]^2$ 上 $-\nabla^2 u + \beta u^3 = S$ 精确雅可比求解器，2D 3 网格 $h$-加权 $L_2$ MMS $p_{L_2}=2.0004$ 与 Roache GCI $1.248\times$、非线性残差 $\|F\|_\infty=1.02\times 10^{-12}$ 与离散误差分离 $>10^8\times$、各向异性 $17\times 25$ 二次收敛、3 个 CI 复验击杀及 256-bit `Closure-Digest`）。
  - **二维经典辛几何开普勒积分器 + Liouville 雅可比与时间可逆性**：[`examples/kepler-symplectic/`](./examples/kepler-symplectic/physgate/kepler-symplectic/AUDIT_REPORT.md)（离心率 $e=0.6$ 轨道 Velocity-Verlet 3 网格 $p_{\text{sol}}=2.005$ 与 Roache GCI $1.246\times$、20 周期能量界 $2.93\times 10^{-4}$ 对比显式欧拉 $0.841$、角动量 $L_z$ 守恒至 $1.6\times 10^{-14}$、5 周期位置可逆误差 $7.5\times 10^{-13}$ / 速度 $2.3\times 10^{-12}$、谐振子 $\det(M)=1$ 与 $\omega\Delta t < 2$ 稳定界、3 个 CI 复验击杀及 256-bit `Closure-Digest`）。

---

## 完整协议蓝图（7 阶段 · 5 组确认门 / 6 次暂停确认）

<p align="center">
  <img src="./assets/protocol_flowchart.svg" width="100%" alt="PhysGate v0.10.0 7 阶段与 5 组确认门（6 次暂停）协议蓝图" />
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
