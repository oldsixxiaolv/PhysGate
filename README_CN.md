# PhysGate — 让 AI 变成一个物理学家

<div align="center">

<img src="./assets/hero_banner.svg" width="100%" alt="PhysGate — 让 AI 变成一个物理学家" />

<br/>

[![CI](https://github.com/oldsixxiaolv/PhysGate/actions/workflows/ci.yml/badge.svg)](https://github.com/oldsixxiaolv/PhysGate/actions/workflows/ci.yml)
[![Version: v0.11.0](https://img.shields.io/badge/版本-v0.11.0-22C55E?style=flat-square&labelColor=0F172A)](./.claude-plugin/plugin.json)
[![License: MIT](https://img.shields.io/badge/License-MIT-0EA5E9?style=flat-square&labelColor=0F172A)](./LICENSE)
[![CLI与桌面端: /physgate-*](https://img.shields.io/badge/CLI与桌面端-%2Fphysgate--*-F59E0B?style=flat-square&labelColor=0F172A)](./skills/physgate-build/SKILL.md)

[English](./README.md) · **简体中文**

</div>

**PhysGate** 是一套面向 **终端 CLI 与桌面端 AI（Antigravity、Claude Code、Codex、Cursor via `physgate mcp`）** 的 **OpenAPI 风格可执行物理标准（`physics.yaml`）与验货工具包**。你只需把懂的物理规律或数据口径填进一份 6 板块 `physics.yaml`（或让 AI 用 1–2 轮采访帮你生成），一条命令即可在写代码**之前**完成校验、编译并 SHA-256 锁死红线测试，用防旧缓存金丝雀与语义变异测试验证真跑且抗退化，并在论文投稿前一键升级到 `--strict` 多家族盲审与离线复算包。

---

## 12 秒概念短片

<div align="center">
  <img src="./assets/physgate_story.gif" width="100%" alt="PhysGate 12 秒概念短片" />
</div>

---

## 为什么需要 PhysGate？真实“跑通但算错”现场对比

普通 AI 写科研代码很少直接报错——它经常 **返回码 `0` 一路绿灯**，却在暗地里把物理算歪、把极端天气数据丢掉。下面三张图全部由本仓库真实求解器与数据管线直接跑出（`examples/kepler-symplectic`、`examples/quantum-1d`、`examples/geoscience-data`）：

<p align="center">
  <img src="./assets/examples_showcase.svg" width="100%" alt="普通 AI 静默翻车（Exit 0）对比 PhysGate 校验通过的真实物理与数据结果" />
</p>

1. **「程序零报错，物理全算歪」**：普通 AI 随手选显式欧拉（开普勒行星 20 圈能量炸飞 `+84.1%` 飞出轨道；量子概率归一化 25 步爆炸 `>10x`），把静力垂直速度正负号写反，或用 `day <= 30` 切片（直接把 7 月 31 日极端暴雨峰值悄悄丢掉！）。
2. **读旧缓存 & 事后补测试 = 假通过**：代码写完后让 AI 补测试只会照抄错公式；测试若直接读硬盘上的旧 `.csv`/`.npy`/`.nc` 文件，哪怕你把 `src/solver.py` 改坏，测试依然全绿。
3. **一份可执行物理标准（`physics.yaml`）**：10 分钟填完 6 个跨学科板块 → 既让 AI 真正按你的物理规矩干活，又直接编译并锁死自动验货红线，违反任何一条当场打回。

---

## 一页纸《物理说明书标准》（`physics.yaml`）— 默认 3 步主路径

就像软件工程有 OpenAPI 让 AI 一看就懂接口、不会乱猜字段，**`physics.yaml` v1** 现已**全量编译全部 6 个板块**（`quantities` 边界/单位/契约、Buckingham-$\Pi$ `dimensional_scaling` 与 `xarray_contracts`、`validity`、`invariants`、`limits`、`numerics`），支持单模块 Python、多模块管线（`target.modules`）与 C/C++/Fortran/Julia 多语言 CLI/编译型求解器（`target.command`），配合 JSON Schema IDE 补全、可组合 `extends: ["physgate://..."]` 领域包继承、`custom_tests`、`max_rel`、多种校验类型（`metamorphic`、`regime_shift`、`property`、`statistical`）与分档容差上限（`analytical <= 1e-12`、`quadrature <= 1e-6`、`pde <= 1e-3`、`validation|stochastic <= 1e-1`）把专家物理约束直接变成可执行红线：

```yaml
# yaml-language-server: $schema=https://raw.githubusercontent.com/oldsixxiaolv/PhysGate/main/schemas/physics.v1.schema.json
schema_version: "1.0"
name: "kepler-symplectic"
domain: "classical-mechanics"
target: { module: "src.kepler_symplectic", solver_file: "src/kepler_symplectic.py" }
quantities:   [{ name: "mu", units: "m^3/s^2", bounds: { strict_min: 0.0 } }]
conventions:  { coordinate_system: "2D Cartesian", sign_conventions: "a = -mu*r/|r|^3; L_z = x*vy - y*vx" }
validity:     { boundary_rejects: [{ id: "VR-01", call: "kepler_accel(np.array([0.,0.]))", raises: "ValueError" }] }
invariants:   [{ id: "INV-02", kind: "conservation", tier: "analytical", expr: "float(np.linalg.det(harmonic_verlet_step_matrix(1.5, 0.4))) - 1.0", max_abs: 1.0e-12 }]
limits:       [{ id: "LIM-01", kind: "analytical_limit", tier: "quadrature", setup: "r,v,E,Lz=integrate_kepler(np.array([1.,0.]),np.array([0.,1.]),2*math.pi/2000,2000)", expr: "float(np.linalg.norm(r))-1.0", max_abs: 1.0e-6 }]
numerics:     { formal_order: 2, tolerance_tier: "quadrature", stability_bounds: "omega * dt < 2" }
```

```bash
physgate spec-init physics.yaml --pack geoscience-data             # 1. 生成继承领域包的 physics.yaml（或用 --template physics）
physgate lock physics.yaml --solver-absent src/my_solver.py        # 2. 原子校验、编译 tests/test_physics.py（含 custom_tests）并锁死 SHA-256（存量代码用 --baseline）
physgate test --canary src/my_solver.py && physgate audit-solver src/my_solver.py   # 3. 实跑测试 + 防旧缓存金丝雀 + AST 数值安全扫描！
physgate mutate --semantic src/my_solver.py --min-score 0.8        # 可选：领域物理语义变异得分（支持 --format sarif）
```

---

## 极速安装

```bash
# 1. 安装 PhysGate 命令行工具（Python >= 3.10）—— 或用 `uvx --from git+https://github.com/oldsixxiaolv/PhysGate.git physgate` 免安装运行
pip install git+https://github.com/oldsixxiaolv/PhysGate.git

# 2. 为 Claude Code、Antigravity/Gemini、Codex 安装 AI Agent 技能包
npx skills@latest add oldsixxiaolv/PhysGate -g -a claude-code -a antigravity -a codex -y
```

> 运行 `physgate doctor` 一键体检，或 `physgate demo` 2 秒体验全流程（本地克隆仓库也可 `pip install -e .`）。如需启用 Claude Code 运行时钩子（`hooks/physgate-hooks.json`），按插件安装即可（`claude plugin marketplace add oldsixxiaolv/PhysGate && claude plugin install physgate@physgate`）。关于安全与信任边界（本地流程护栏 vs. CI/OS 对抗隔离），详见 [`SECURITY.md`](./SECURITY.md)。

- **跨客户端 MCP 服务（`physgate mcp`）**：零外部依赖 stdio MCP 服务，向 Claude Code、Codex、Antigravity 与 Cursor 暴露 **8 个结构化工具**（`spec_validate`、`lock`、`test_canary`、`audit_solver`、`audit_tolerances`、`semantic_mutate`、`status`、`packs`）。
- **CI、SARIF 与 Pre-Commit**：内置复合 GitHub Action（`action.yml`）、`--format sarif` PR 代码扫描批注，以及本地提交护栏 `.pre-commit-hooks.yaml`。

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

打开你的**科研文件夹**，直接敲 **`/physgate`**（Codex 里敲 **`$physgate`**），马上弹出 5 个命令，用 **方向键 `↑`/`↓` + `Enter`** 选中即可。日常科研走 **默认 3 步主路径**（`/physgate-design` 1–2 轮采访生成 `physics.yaml` → `/physgate-build` 原子 `lock physics.yaml` 与 `--canary`；存量项目用 `--baseline`）。论文投稿可加 **`--strict`**（或 `/physgate-audit` + `bundle`/`replay`）开启 7 阶段深度审计；涉及未发表数据加 **`c`** 开启**保密模式**（[`/physgate-audit`](./skills/physgate-audit/SKILL.md)）。

<p align="center">
  <img src="./assets/mascot_workflow.svg" width="100%" alt="PhysGate 五项命令速查卡" />
</p>

| 命令 | 模式与确认门 | 这一步具体做什么？ | 产出文件 |
| :--- | :---: | :--- | :--- |
| **[`/physgate-init`](./skills/physgate-init/SKILL.md)** | 工作区初始化 | 选择中/英文、新手引导、`default` 与 `--strict` 模式、公开/保密默认项及可选 `--quiet-focus` 专注护栏；管理论文内多个独立小任务（`physgate status`）。 | `.physgate_local/paper.json` + 任务面板 |
| **[`/physgate-design`](./skills/physgate-design/SKILL.md)** | `默认：1–2 轮采访`<br>`--strict: GATE 1 & 2` | 结合 `spec-init --pack` / `extends: ["physgate://..."]` 领域包，用 1–2 轮问答把物理量、标度/xarray 契约、边界与不变量定透（**不写任何代码**）。 | **`physics.yaml`** *（`--strict` 同步产出 `DESIGN.md`）* |
| **[`/physgate-build`](./skills/physgate-build/SKILL.md)** | `默认：原子锁死`<br>`--strict: GATE 3a/3b` | 执行 `physgate lock physics.yaml`（`--solver-absent` 或 `--baseline`，含 `custom_tests`）一键校验编译并锁死 SHA-256，写完后跑 `--canary`、`audit-solver` 与 `mutate --semantic`（`--format sarif`）。 | 锁死 `tests/test_physics.py` + **求解器** *（`--strict` 附 `SPEC.md`）* |
| **[`/physgate-audit`](./skills/physgate-audit/SKILL.md)** | `--strict`<br>`STOP GATE 4 / 5` | 针对 `physics.yaml`/`SPEC.md` 启用零上下文空白考官（绝非写码 AI）+ 可选多家族盲算，打包可复算归档包，并在读完代码真实公式后签字结项。 | **`AUDIT_REPORT.md`** + 可复算归档包 |
| **[`/physgate-packs`](./skills/physgate-packs/SKILL.md)** | 随时可用 | 通过 `pack.yaml` 混入（`catalog.json`、`extends: ["physgate://..."]`）接入 [`atmosphere/atmospheric-physics`](./skills/physgate-packs/domain-packs/atmosphere/atmospheric-physics.pack.md)、[`geoscience-data/scientific-data-pipeline`](./skills/physgate-packs/domain-packs/geoscience-data/scientific-data-pipeline.pack.md)、[`pde-numerics/pde-verification`](./skills/physgate-packs/domain-packs/pde-numerics/pde-verification.pack.md)、[`quantum-mechanics/quantum-mechanics`](./skills/physgate-packs/domain-packs/quantum-mechanics/quantum-mechanics.pack.md)、[`classical-mechanics/symplectic-dynamics`](./skills/physgate-packs/domain-packs/classical-mechanics/symplectic-dynamics.pack.md)、[`sciml/surrogate-ml`](./skills/physgate-packs/domain-packs/sciml/surrogate-ml.pack.md) 或 [`general/equation-xray`](./skills/physgate-packs/domain-packs/general/equation-xray.pack.md)，或手动沉淀新包（[`CONTRIBUTING.md`](./CONTRIBUTING.md)）。 | `physics.yaml` 规则、**`EQUATION_CHECK.md`** 或 `.pack.md`/`pack.yaml` |

---

## 实证评测 — PhysGate-Bench v1 Pilot（300 次隔离实测）

我们在 **10 道真实科研计算题**（8 道取自 `MetPy`、`xclim`、`xESMF`、`xarray`、`SciPy` 的真实静默物理 bug + 2 道 PDE/辛几何题，跨 `gemini:flash_lite` 与 `gemini:flash` 共 `300` 次隔离实测、每组 `60` 次配对运行）上评测了 **5 组预注册对照条件**。任何人均可**零 API 密钥**离线一键复算全部成绩单（[`PILOT_V1_REPORT.md`](./benchmark/results/PILOT_V1_REPORT.md)）：

```bash
python3 benchmark/grader.py --replay benchmark/results/pilot_v1_300trials_replay.tar.gz
```

| 对照组 | 条件说明 | **SER（静默物理错误率）** ↓ | **Pass@1** ↑ | **$\text{pass}^3$** ↑ | 崩溃率 ↓ | **中位耗时** ↓ |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **C0** | 裸 Prompt（直接让 AI 写） | **21.7%** (`13/60`) | 76.7% | 70.0% | 1.7% | 91.9s |
| **C1** | 等长通用核查清单（安慰剂） | **15.0%** (`9/60`) | 85.0% | 80.0% | 0.0% | 99.3s |
| **C2** | 未经人工审核的 AI 自写 `physics.yaml` | **21.7%** (`13/60`) | 78.3% | 65.0% | 0.0% | 154.2s |
| **C3a** | 专家审核的 1 页 `physics.yaml`（纯文本） | **1.7%** (`1/60`) | 96.7% | 95.0% | 1.7% | 72.3s |
| **C3b** | **同一 `physics.yaml` + PhysGate（锁测试 + 金丝雀 + AST）** | **3.3%** (`2/60`) | **96.7%** | **95.0%** | **0.0%** | **55.0s**（比 C0 快 `40%`） |

- **核心结论与坦诚局限**：(1) **`C3b` 将静默物理错误率从 `21.7%` 降至 `3.3%`，且中位耗时比裸跑 `C0` 还快 `40%`**（`55.0s` vs `91.9s`，零崩溃）。(2) **AI 自写不审核（`C2`）带来零收益**（`21.7% == C0`、耗时反而慢 `2.8×`），实证人工审签 `physics.yaml` 不可或缺。(3) **坦诚报告单函数（~80 行）任务上 `C3b` 与 `C3a` 的 Pass@1 打平**：两者同为 `96.7%`（`C3b` 快 `24%` 且零崩溃，其仅有的 2 次失误源于 `A04` 中 CIN 约束写得过宽）；回放复盘还修复了 2 处 P0 误杀（单侧 `min_order` 收敛阶与按需豁免 `allow_float32`）。
- **PhysGate-Bench v2（`24` 道预注册已验真题）**：扩展覆盖多文件三模块管线（Track D）、旧缓存金丝雀与存量回归（Track E）、随机/蜕变定量检验（Track F）及 `4` 组洁净阴性对照（`0.0%` 误报率），并在 `benchmark/grader.py` 集成 **Miller (2024) 任务聚类置换与自助法显著性检验**（`24/24` `--self-test` 通过，详见 [`PREREGISTRATION_V2.md`](./benchmark/PREREGISTRATION_V2.md)）。

---

## 跨学科真实样板（8 个可运行项目均配 `physics.yaml`）

下面 8 个示例均自带通过 Schema 校验的 `physics.yaml` 且克隆后即可一键复跑（`physgate test --project examples/<slug>`），CI 同步复验 **18 个真实物理变异体**与 `benchmark/grader.py --self-test`（`24/24` 题；如需浏览覆盖 6 大学科的 24 个经典陷阱交互演示——非 LLM 评测——可运行 `python3 examples/trap_catalog_demo.py`）：

| 样板项目 | 真实物理或科研数据问题 | 普通 AI 典型静默翻车（`exit 0`） | PhysGate 锁死验货结果 | 样板入口 |
| :--- | :--- | :--- | :--- | :--- |
| **开普勒辛几何轨道** | 二维偏心轨道（$e=0.6$，20 圈） | 显式欧拉让行星螺旋飞出（能量暴漂 `+84.1%`） | Velocity-Verlet 稳稳闭合 `0.029%`，角动量 `1.6e-14`，`det(M)=1` | [`physics.yaml`](./examples/kepler-symplectic/physics.yaml) · [`AUDIT`](./examples/kepler-symplectic/physgate/kepler-symplectic/AUDIT_REPORT.md) |
| **一维量子 TDSE** | 薛定谔幺正演化与拉伸网格 | 显式欧拉 25 步概率归一化炸到 `>10x`；FFT 漏 $2\pi$（错 `39.5x`） | 幺正 CN $\|\psi\|^2 = 1.000000000000$，厄米对称 $H=H^T$ | [`physics.yaml`](./examples/quantum-1d/physics.yaml) · [`AUDIT`](./examples/quantum-1d/physgate/quantum-1d/AUDIT_REPORT.md) |
| **大气灰体与热力学** | 辐射平衡 + COESA 1976 + 科氏力 | $\omega=+\rho gw$ 正负号写反、比湿/混合比混用、$\Gamma\to 0$ 消相 | COESA $\le 0.01\%$，CN 科氏力精确保动能，火星 $T_e$ 验证通过 | [`physics.yaml`](./examples/grey-slab/physics.yaml) · [`AUDIT`](./examples/grey-slab/physgate/grey-slab/AUDIT_REPORT.md) |
| **一维刚性热扩散** | Crank–Nicolson 抛物型 PDE（$r=50$） | 显式欧拉在 $r=50$ 瞬间发散；宽松容差掩盖降阶 | 3 网格 MMS $p_{L_2}=2.001$，Roache GCI `1.247x`，残差 `1.78e-15` | [`physics.yaml`](./examples/heat-1d-mms/physics.yaml) · [`AUDIT`](./examples/heat-1d-mms/physgate/heat-1d-mms/AUDIT_REPORT.md) |
| **一维平流激波** | 周期迎风与 Lax–Wendroff | CFL $|\nu|=1.05$ 发散；Lax–Wendroff 产生 `[-0.20, 1.20]` 振荡 | 严格 $|\nu|\le 1$ 边界，Godunov TVD 单调保形，质量守恒 `1e-13` | [`physics.yaml`](./examples/advection-1d/physics.yaml) · [`AUDIT`](./examples/advection-1d/physgate/advection-1d/AUDIT_REPORT.md) |
| **二维非线性泊松** | $-\nabla^2 u + \beta u^3 = S$ 牛顿求解 | 错写雅可比失去二次收敛；迭代残差污染离散误差 | 精确雅可比 `1.02e-12`，2D MMS $p_{L_2}=2.0004$，GCI `1.248x` | [`physics.yaml`](./examples/poisson-2d-nl/physics.yaml) · [`AUDIT`](./examples/poisson-2d-nl/physgate/poisson-2d-nl/AUDIT_REPORT.md) |
| **地学与气候数据** | 极区安全球面面积、PET 与 ERA5 指标 | `day<=30` 丢 7 月 31 日暴雨（`-65%`）；NaN 填零；ERA5 降序纬度 | 实时 `extends:` 继承 + `check_expr`、$R^2$ 标度律、蜕变 ERA5/线性检验与金丝雀 | [`physics.yaml`](./examples/geoscience-data/physics.yaml) · [`climate_metrics.py`](./examples/geoscience-data/src/climate_metrics.py) |
| **SciML 物理代理模型** | 一维谱热传导代理 vs CN 基线与分裂共形区间 | 弱显式欧拉基线假加速（McGreivy & Hakim 2024）；OOD 残差与未校准置信区间 | 锁死 CN 基线 `<=1e-3`、OOD 差分残差、标度/反射等变、90% 共形覆盖、**`8/8` 语义变异全杀** | [`physics.yaml`](./examples/sciml-surrogate/physics.yaml) · [`heat_surrogate.py`](./examples/sciml-surrogate/src/heat_surrogate.py) |

<details>
<summary><b>展开查看完整 V&amp;V 硬核审计指标与 CI 机制（8 示例 · 18 变异体实跑 · Bench v2 24 题自检）</b></summary>

- **CI 实跑硬机制**：`physgate lock physics.yaml` 原子完成 6 板块全量编译、`extends:` 与 `custom_tests` 锁死（支持单模块 Python、多模块 `target.modules` 及多语言 CLI `target.command`；`--solver-absent` 或 `--baseline`，写入 `lock_provenance.json`）并卡死含 `stochastic` 在内的全档位 AST 容差上限；`physgate test --canary <solver>` 封杀读旧缓存假通过；`physgate mutate --semantic` 计算领域物理语义变异得分；`audit-solver`、`--format sarif`、`action.yml`、`.pre-commit-hooks.yaml` 与 `physgate mcp` 打通编辑器与 GitHub PR；`bundle`/`replay` 归档可复算包；`packs --validate` 执行 OS 沙盒自检；CI 同步运行 `benchmark/grader.py --self-test`（`24/24`）。
- **8 个工作示例硬核实测**：`grey-slab`（`verify-xray` 核验 `EQUATION_CHECK.md`、地球 $\varepsilon_{\text{eff}}=0.77$ 强迫 `+1.103 K`、火星 `209.83 K`、COESA `<=0.01%` 对比常重力 `0.242%`）；`heat-1d-mms`（$p_x\approx 2.00$、$p_t\approx 2.00$、$p_{L_2}=2.001$、GCI `1.247x`）；`advection-1d`（$p_{\text{upw}}=0.978$、$p_{\text{lw}}=2.001$、GCI `1.261x`）；`quantum-1d`（拉伸网格有限体积 $E_1$ 相对误差 `7.3e-6`、Ehrenfest `1e-12`）；`poisson-2d-nl`（各向异性 `17x25` 二次收敛、残差分离 `>10^8x`）；`kepler-symplectic`（5 周期可逆 `7.5e-13`、`2.3e-12`、GCI `1.246x`）；`geoscience-data`（`extends:` 混入、`cell_area` `check_expr`、$R^2$ `dimensional_scaling`、ERA5 翻转与 3.5× 线性 `metamorphic`、精确 $4\pi R^2$、$0.25^\circ$ 球面均值 `6.2e-7`、NaN PET、31 天暴雨红线）；`sciml-surrogate`（`extends: physgate://sciml/surrogate-ml@v1`、`23/23` 测试 + 金丝雀全杀、`8/8` 语义变异全杀、OOD CN 基线与差分残差 `<= 1e-3`、标度/反射等变 `<= 1e-12`、90% 分裂共形覆盖与 `seed_check`）。
- **交互式教学陷阱目录**（`python3 examples/trap_catalog_demo.py`，仅作教学演示，非 LLM 基准评测）：覆盖地学数据、大气物理、PDE 与数值、辛几何力学、量子力学、流体与热力学共 24 组“静默翻车 vs. 正确公式”现场对比。

</details>

---

## 协议蓝图（`physics.yaml` 默认主路径 + `--strict` 7 阶段投稿审计）

<p align="center">
  <img src="./assets/protocol_flowchart.svg" width="100%" alt="PhysGate v0.11.0 physics.yaml 默认主路径与 --strict 7 阶段协议蓝图" />
</p>

---

## 写给读者的话

PhysGate 写给真正懂自己物理模型或科研数据管线、希望借助 AI 提速科学计算、但绝不接受“悄悄算错物理”的科研工作者和同学：

1. **日常轻量用 `physics.yaml`，论文投稿开 `--strict` 深审**：日常小任务花 10 分钟把 6 块物理/数据规矩填进 `physics.yaml`，用 `physgate lock physics.yaml` + `test --canary` 立刻建立自动抓错红线（存量代码用 `--baseline`）；关键论文终审时再跑 `/physgate-audit` 和 `bundle`/`replay` 归档可复算证据包。
2. **通过长期相处，让 AI 真正学会你的科研领域**：PhysGate **绝不会**偷偷记录闲聊或跨论文串假设；随着你把科研里亲手踩过的真坑沉淀进 `/physgate-packs`（如 [`geoscience-data/scientific-data-pipeline`](./skills/physgate-packs/domain-packs/geoscience-data/scientific-data-pipeline.pack.md)），你的 AI 只记你亲手放行的真物理规律。
3. **你自己的眼睛（与 CI）永远是最后一道防线**：锁死 SHA-256 前花几分钟扫一眼 `physics.yaml` / `tests/test_physics.py`，高风险仓库建议在 CI 中运行对抗隔离校验（[`SECURITY.md`](./SECURITY.md)），投稿前千万别跳过 **`STOP GATE 5`**。
4. **零额外订阅费也能开多家族盲算，欢迎共建领域包与评测题库**：主 AI 之外，配合 **DeepSeek**、**MiniMax**、**Qwen**（通过 `cc-switch`）或 **OpenCode 免费模型**（`opencode/*-free`）即可零成本搭起跨家族考场；欢迎提 PR（[`CONTRIBUTING.md`](./CONTRIBUTING.md)）贡献你学科的防坑包与静默翻车真题。

---

**学术引用**：科研论文中使用 PhysGate 请通过 [`CITATION.cff`](./CITATION.cff) 引用（支持 GitHub *"Cite this repository"* 与 [`.zenodo.json`](./.zenodo.json)）。**设计灵感致谢**：*AlphaCodium* · [`mattpocock/skills`](https://github.com/mattpocock/skills) · [`ARIS`](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep)。基于 [MIT License](./LICENSE) 开源。
