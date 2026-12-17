# PhysGate — 让 AI 变成一个物理学家

<div align="center">

<img src="./assets/hero_banner.svg" width="100%" alt="PhysGate — 让 AI 变成一个物理学家" />

<br/>

[![CI](https://github.com/oldsixxiaolv/PhysGate/actions/workflows/ci.yml/badge.svg)](https://github.com/oldsixxiaolv/PhysGate/actions/workflows/ci.yml)
[![Version: v0.10.1](https://img.shields.io/badge/版本-v0.10.1-22C55E?style=flat-square&labelColor=0F172A)](./.claude-plugin/plugin.json)
[![License: MIT](https://img.shields.io/badge/License-MIT-0EA5E9?style=flat-square&labelColor=0F172A)](./LICENSE)
[![CLI与桌面端: /physgate-*](https://img.shields.io/badge/CLI与桌面端-%2Fphysgate--*-F59E0B?style=flat-square&labelColor=0F172A)](./skills/physgate-build/SKILL.md)

[English](./README.md) · **简体中文**

</div>

**PhysGate** 是一套面向 **终端 CLI 与桌面端 AI（Antigravity、Claude Code、Codex）** 的 **OpenAPI 风格可执行物理说明书标准与验货工具包**。你只需把懂的物理规律或数据口径填进一份 6 板块 `physics.yaml`（或让 AI 采访你填），工具就会在写代码**之前**把它编译成 SHA-256 锁死的自动抓错红线，用防旧缓存金丝雀校验防止“假通过”，并按需开启独立考官与可一键复算的审计归档包。

---

## 12 秒概念短片

<div align="center">
  <img src="./assets/physgate_story.gif" width="100%" alt="PhysGate 12 秒概念短片" />
</div>

---

## 为什么需要 PhysGate？真实“跑通但算错”现场对比

普通 AI 写科研代码很少直接报错——它经常 **返回码 `0` 一路绿灯**，却在暗地里把物理算歪、把极端天气数据丢掉。下面三张图全部由本仓库真实求解器与数据管线直接跑出：

<p align="center">
  <img src="./assets/examples_showcase.svg" width="100%" alt="普通 AI 静默翻车（Exit 0）对比 PhysGate 校验通过的真实物理与数据结果" />
</p>

1. **「程序零报错，物理全算歪」**：普通 AI 随手选显式欧拉（开普勒行星 20 圈能量炸飞 `+84.1%` 飞出轨道；量子概率归一化 25 步爆炸 `>10x`），把静力垂直速度正负号写反，或用 `day <= 30` 切片（直接把 7 月 31 日极端暴雨峰值悄悄丢掉！）。
2. **读旧缓存 & 事后补测试 = 假通过**：代码写完后让 AI 补测试只会照抄错公式；测试若直接读硬盘上的旧 `.csv`/`.npy`/`.nc` 文件，哪怕你把 `src/solver.py` 改坏，测试依然全绿。
3. **一份可执行物理标准（`physics.yaml`）**：10 分钟填完 6 个跨学科板块 → 既让 AI 真正按你的物理规矩干活，又直接编译成自动验货红线，违反任何一条当场打回。

---

## 一页纸《物理说明书标准》（`physics.yaml`）— 极速 3 步主路径

就像软件工程有 OpenAPI 让 AI 一看就懂接口、不会乱猜字段，**`physics.yaml` v1** 用固定的 6 个板块（`quantities`、`conventions`、`validity`、`invariants`、`limits`、`numerics`）把专家脑子里的隐性物理约束直接变成可执行 `pytest` 红线：

```yaml
schema_version: "1.0"
name: "kepler-symplectic"
domain: "classical-mechanics"
target: { module: "src.kepler_symplectic", solver_file: "src/kepler_symplectic.py" }
quantities:   [{ name: "mu", units: "m^3/s^2", bounds: { strict_min: 0.0 } }]
conventions:  { coordinate_system: "2D Cartesian", sign_conventions: "a = -mu*r/|r|^3; L_z = x*vy - y*vx" }
validity:     { boundary_rejects: [{ id: "VR-01", call: "kepler_accel(np.array([0.,0.]))", raises: "ValueError" }] }
invariants:   [{ id: "INV-01", kind: "conservation", tier: "analytical", expr: "float(np.linalg.det(harmonic_verlet_step_matrix(1.5, 0.4))) - 1.0", max_abs: 1.0e-12 }]
limits:       [{ id: "LIM-01", kind: "analytical_limit", tier: "quadrature", setup: "r,v,E,Lz=integrate_kepler(np.array([1.,0.]),np.array([0.,1.]),2*math.pi/2000,2000)", expr: "float(np.linalg.norm(r))-1.0", max_abs: 1.0e-6 }]
numerics:     { formal_order: 2, tolerance_tier: "quadrature", stability_bounds: "omega * dt < 2" }
```

```bash
./physgate spec-init physics.yaml --template physics          # 1. 一键生成物理或地学数据契约模板
./physgate spec-validate physics.yaml && ./physgate spec-compile physics.yaml --out tests/test_physics.py
./physgate test --canary src/kepler_symplectic.py --project examples/kepler-symplectic   # 3. 实跑 + 防旧缓存金丝雀校验！
```

---

## 极速安装

```bash
npx skills@latest add oldsixxiaolv/PhysGate -g -a claude-code -a antigravity -a codex -y
```

> 需要 **Python 3**（`pip install pytest numpy`，可运行 `./physgate doctor` 一键体检、`./physgate demo` 2 秒体验全流程，或 `python3 evals/physics_benchmark.py` 实跑 24 题静默翻车统考）。弱化校验的绕过参数与 `close-gate5` 要求非管道 `stdin` TTY 校验*（支持 PTY 的 Agent 依赖 Claude `PreToolUse`/`Stop` 运行时钩子）*；按 **Claude Code 插件**安装（`claude plugin marketplace add oldsixxiaolv/PhysGate && claude plugin install physgate@physgate`）即可启用 [`hooks/physgate-hooks.json`](./hooks/physgate-hooks.json)。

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

打开你的**论文文件夹**，直接敲 **`/physgate`**（Codex 里敲 **`$physgate`**），马上弹出 5 个命令，用 **方向键 `↑`/`↓` + `Enter`** 选中即可。日常科研走 **3 步轻量主路径**（填 `physics.yaml` → 锁死/编译红线 → `test --canary` 防旧缓存实跑）；论文终审时再按需加跑 `/physgate-audit` 与 `./physgate bundle` / `./physgate replay` 归档复算包。遇到未发表数据？在 `/physgate-init` 设一次 `Confidential`，或在命令后加 **`c`**（如 `/physgate-build c`）开启**保密模式**（[`/physgate-audit`](./skills/physgate-audit/SKILL.md)）。

<p align="center">
  <img src="./assets/mascot_workflow.svg" width="100%" alt="PhysGate 五项命令速查卡" />
</p>

| 命令 | 确认门 | 这一步具体做什么？ | 产出文件 |
| :--- | :---: | :--- | :--- |
| **[`/physgate-init`](./skills/physgate-init/SKILL.md)** | 论文初始化 | 选择中/英文、新手引导或老手跳过、公开/保密默认模式；在 `AGENTS.md` / `CLAUDE.md` / `GEMINI.md` 写入专注护栏并管理论文内多个独立小任务（`gate.py status`）。 | 专注护栏 + `.physgate_local/paper.json` |
| **[`/physgate-design`](./skills/physgate-design/SKILL.md)** | `STOP GATE 1 & 2` | 新建或选择独立小任务（`physgate/<task>/`），通过「专业版 + 大白话版」苏格拉底问答把单位、正负号、边界和数据口径聊透（**不写任何代码**）。 | **`DESIGN.md`** *（或 **`physics.yaml`**）* |
| **[`/physgate-build`](./skills/physgate-build/SKILL.md)** | `STOP GATE 3a / 3b` | 编译或逐行审定 `tests/test_physics.py`，写求解器**之前**锁死 SHA-256（`--solver-absent`），再用 `./physgate test --canary <solver>` 封杀读旧缓存假通过。 | **`SPEC.md`** + 锁死测试 + **求解器** |
| **[`/physgate-audit`](./skills/physgate-audit/SKILL.md)** | `STOP GATE 4 / 5` | 启用零上下文空白考官（绝非写码 AI）+ 可选多家族盲算，用 `./physgate bundle` / `replay` 打包可复算审计证据，读完代码真实公式后签字结项。 | **`AUDIT_REPORT.md`** + 可复算归档包 |
| **[`/physgate-packs`](./skills/physgate-packs/SKILL.md)** | 随时可用 | 运行 [`atmosphere/atmospheric-physics`](./skills/physgate-packs/domain-packs/atmosphere/atmospheric-physics.pack.md)、[`geoscience-data/scientific-data-pipeline`](./skills/physgate-packs/domain-packs/geoscience-data/scientific-data-pipeline.pack.md)、[`pde-numerics/pde-verification`](./skills/physgate-packs/domain-packs/pde-numerics/pde-verification.pack.md)、[`quantum-mechanics/quantum-mechanics`](./skills/physgate-packs/domain-packs/quantum-mechanics/quantum-mechanics.pack.md)、[`classical-mechanics/symplectic-dynamics`](./skills/physgate-packs/domain-packs/classical-mechanics/symplectic-dynamics.pack.md) 或 [`general/equation-xray`](./skills/physgate-packs/domain-packs/general/equation-xray.pack.md)，或手动沉淀本地/PR `.pack.md`（[`CONTRIBUTING.md`](./CONTRIBUTING.md)）。 | **`EQUATION_CHECK.md`** 或可移植 `.pack.md` |

---

## 跨学科真实样板与 24 题静默翻车 Benchmark

下面所有示例在全新克隆后均可直接一键复跑（`./physgate test --project examples/<slug>`），CI 中实跑复验 **18 个真实物理变异体**；运行 `python3 evals/physics_benchmark.py` 可一键实跑覆盖 6 大学科的 **24 题静默翻车 Benchmark（拦住 `24/24`，误杀 `0`）**：

| 样板 / 领域包 | 真实物理或科研数据问题 | 普通 AI 典型静默翻车（`exit 0`） | PhysGate 锁死验货结果 | 样板入口 |
| :--- | :--- | :--- | :--- | :--- |
| **开普勒辛几何轨道** | 二维偏心轨道（$e=0.6$，20 圈） | 显式欧拉让行星螺旋飞出（能量暴漂 `+84.1%`） | Velocity-Verlet 稳稳闭合 `0.029%`，角动量 `1.6e-14`，`det(M)=1` | [`physics.yaml`](./examples/kepler-symplectic/physics.yaml) · [`AUDIT`](./examples/kepler-symplectic/physgate/kepler-symplectic/AUDIT_REPORT.md) |
| **一维量子 TDSE** | 薛定谔幺正演化与拉伸网格 | 显式欧拉 25 步概率归一化炸到 `>10x`；FFT 漏 $2\pi$（错 `39.5x`） | 幺正 CN $\|\psi\|^2 = 1.000000000000$，厄米对称 $H=H^T$ | [`AUDIT`](./examples/quantum-1d/physgate/quantum-1d/AUDIT_REPORT.md) |
| **大气灰体与热力学** | 辐射平衡 + COESA 1976 + 科氏力 | $\omega=+\rho gw$ 正负号写反、比湿/混合比混用、$\Gamma\to 0$ 消相 | COESA $\le 0.01\%$，CN 科氏力精确保动能，火星 $T_e$ 验证通过 | [`physics.yaml`](./examples/grey-slab/physics.yaml) · [`AUDIT`](./examples/grey-slab/physgate/grey-slab/AUDIT_REPORT.md) |
| **一维刚性热扩散** | Crank–Nicolson 抛物型 PDE（$r=50$） | 显式欧拉在 $r=50$ 瞬间发散；宽松容差掩盖降阶 | 3 网格 MMS $p_{L_2}=2.001$，Roache GCI `1.247x`，残差 `1.78e-15` | [`AUDIT`](./examples/heat-1d-mms/physgate/heat-1d-mms/AUDIT_REPORT.md) |
| **一维平流激波** | 周期迎风与 Lax–Wendroff | CFL $|\nu|=1.05$ 发散；Lax–Wendroff 产生 `[-0.20, 1.20]` 振荡 | 严格 $|\nu|\le 1$ 边界，Godunov TVD 单调保形，质量守恒 `1e-13` | [`AUDIT`](./examples/advection-1d/physgate/advection-1d/AUDIT_REPORT.md) |
| **二维非线性泊松** | $-\nabla^2 u + \beta u^3 = S$ 牛顿求解 | 错写雅可比失去二次收敛；迭代残差污染离散误差 | 精确雅可比 `1.02e-12`，2D MMS $p_{L_2}=2.0004$，GCI `1.248x` | [`AUDIT`](./examples/poisson-2d-nl/physgate/poisson-2d-nl/AUDIT_REPORT.md) |
| **地学与科研数据包** | ERA5 格点与极端降水分析管线 | `day<=30` 悄悄丢掉 7 月 31 日暴雨峰值（`-65%`）；漏 `cos(lat)` / `_FillValue` | 31 天日历完整、球面加权精确 $\pi/4$、`NaN` 与防旧缓存红线 | [`scientific-data-pipeline.pack.md`](./skills/physgate-packs/domain-packs/geoscience-data/scientific-data-pipeline.pack.md) |

<details>
<summary><b>展开查看完整 V&amp;V 硬核审计指标与 CI 机制（6 示例 · 18 变异体实跑 · 24 题 Benchmark）</b></summary>

- **CI 实跑硬机制**：`./physgate lock` 强制校验 `--solver-absent`（持久化写入 `lock_provenance.json`）、全档位 AST `# physgate-tier:` 容差上限及网格细化循环驱动的 `pde` 档 `log(e1/e2)`；`./physgate test --canary <solver>` 在临时副本注入 `NaN` 破坏器封杀“读旧缓存假通过”；`./physgate audit-solver` 静态扫描 Python/Fortran/C/Julia 求解器；`./physgate bundle` 与 `./physgate replay` 封存并离线一键复算完整 SHA-256 审计包；`packs --validate` 强制校验语义章节与 OS 沙盒公式自检（无沙盒时 fail-closed）。
- **6 个工作示例硬核实测**：`grey-slab`（`verify-xray` 核验 `EQUATION_CHECK.md`、地球 $\varepsilon_{\text{eff}}=0.77$ 强迫 `+1.103 K`、火星 `209.83 K`、COESA `<=0.01%` 对比常重力 `0.242%`）；`heat-1d-mms`（$p_x\approx 2.00$、$p_t\approx 2.00$、$p_{L_2}=2.001$、GCI `1.247x`、合成 ASTM E230 不确定度）；`advection-1d`（$p_{\text{upw}}=0.978$、$p_{\text{lw}}=2.001$、GCI `1.261x`）；`quantum-1d`（拉伸网格对称有限体积 $E_1$ 相对误差 `7.3e-6`、Ehrenfest `1e-12`）；`poisson-2d-nl`（各向异性 `17x25` 二次收敛、残差分离 `>10^8x`）；`kepler-symplectic`（5 周期位置可逆 `7.5e-13`、速度 `2.3e-12`、GCI `1.246x`）。全部附 3 个 CI 复验击杀与 256-bit `Closure-Digest`。
- **24 题 Benchmark 分学科实测**（`python3 evals/physics_benchmark.py`）：地学数据 `4/4`、大气物理 `4/4`、PDE 与数值 `4/4`、辛几何力学 `4/4`、量子力学 `4/4`、流体与热力学 `4/4`（总计拦住 `24/24`，误杀 `0`）。

</details>

---

## 完整协议蓝图（7 阶段 · 5 组确认门 / 6 次暂停确认）

<p align="center">
  <img src="./assets/protocol_flowchart.svg" width="100%" alt="PhysGate v0.10.1 7 阶段与 5 组确认门（6 次暂停）协议蓝图" />
</p>

---

## 写给读者的话

PhysGate 写给真正懂自己物理模型或科研数据管线、希望借助 AI 提速科学计算、但绝不接受“悄悄算错物理”的科研工作者和同学：

1. **日常轻量用 `physics.yaml`，论文投稿开 5 道门深审**：日常小任务花 10 分钟把 6 块物理/数据规矩填进 `physics.yaml`，用 `spec-compile` + `test --canary` 立刻建立自动抓错红线；关键论文终审时再跑 `/physgate-audit` 和 `bundle`/`replay` 归档可复算证据包。
2. **通过长期相处，让 AI 真正学会你的科研领域**：PhysGate **绝不会**偷偷记录闲聊或跨论文串假设；随着你把科研里亲手踩过的真坑沉淀进 `/physgate-packs`（如 [`geoscience-data/scientific-data-pipeline`](./skills/physgate-packs/domain-packs/geoscience-data/scientific-data-pipeline.pack.md)），你的 AI 只记你亲手放行的真物理规律。
3. **你自己的眼睛永远是最后一道防线**：锁死 SHA-256 前花几分钟扫一眼 `physics.yaml` / `tests/test_physics.py`（顺手在 `.physgate_local/holdout/` 留 1–2 个私密算例），高风险求解器千万别跳过 **`STOP GATE 5`**。
4. **零额外订阅费也能开多家族盲算，欢迎共建领域包与真题库**：主 AI 之外，配合 **DeepSeek**、**MiniMax**、**Qwen**（通过 `cc-switch`）或 **OpenCode 免费模型**（`opencode/*-free`）即可零成本搭起跨家族考场；欢迎提 PR（[`CONTRIBUTING.md`](./CONTRIBUTING.md)）贡献你学科的防坑包与静默翻车真题。

---

**设计灵感致谢**：*AlphaCodium* · [`mattpocock/skills`](https://github.com/mattpocock/skills) · [`ARIS`](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep)。基于 [MIT License](./LICENSE) 开源。
