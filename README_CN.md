# PhysGate — 让 AI 变成一个物理学家

<div align="center">

<img src="./assets/hero_banner.svg" width="100%" alt="PhysGate" />

[![CI](https://github.com/oldsixxiaolv/PhysGate/actions/workflows/ci.yml/badge.svg)](https://github.com/oldsixxiaolv/PhysGate/actions/workflows/ci.yml)
[![v0.11.0](https://img.shields.io/badge/版本-v0.11.0-22C55E?style=flat-square)](./.claude-plugin/plugin.json)
[![Python >= 3.10](https://img.shields.io/badge/Python-%3E%3D3.10-3B82F6?style=flat-square)](./pyproject.toml)
[![MIT](https://img.shields.io/badge/License-MIT-0EA5E9?style=flat-square)](./LICENSE)
[![引用](https://img.shields.io/badge/引用-CFF-F59E0B?style=flat-square)](./CITATION.cff)

[English](./README.md) · **简体中文**

[快速开始](#快速开始) · [physics.yaml](#physicsyaml-标准) · [生态集成](#生态集成) · [实证基准](#实证基准) · [示例](#跨学科示例) · [引用](#学术引用)

</div>

**PhysGate** 在写码前将 **`physics.yaml`** 编译为锁定测试。它拦截科研代码「零报错却算错」的静默物理与数据缺陷。

---

## 为什么需要 PhysGate？

科研 AI 很少崩溃——它常以返回码 `0` 跑完却算错物理。以下为本仓库真实结果：

<p align="center">
  <img src="./assets/examples_showcase.svg" width="100%" alt="普通 AI 静默错误对比 PhysGate" />
</p>

- **「零报错，物理却算错」**：AI 误选显式欧拉（漂移 `+84.1%`、量子范数 `>10x`）、写反符号，或 `day <= 30` 漏掉 7 月 31 日暴雨。
- **事后补测试与旧缓存**：写完再补测试易照抄错公式；读旧 `.nc`/`.npy`/`.csv` 时求解器改坏仍全绿。
- **先锁物理，再写代码**：在 `physics.yaml` 声明 6 类物理约束，编码前即编译并锁定测试。

<details>
<summary><b>观看 12 秒动画演示</b></summary>

<p align="center">
  <img src="./assets/physgate_story.gif" width="100%" alt="PhysGate 演示" />
</p>

</details>

---

## 快速开始

```bash
pip install git+https://github.com/oldsixxiaolv/PhysGate.git
# uvx --from git+https://github.com/oldsixxiaolv/PhysGate.git physgate demo
physgate demo
npx skills@latest add oldsixxiaolv/PhysGate -g -a claude-code -a antigravity -a codex -y
```

运行 `physgate doctor` 诊断环境。以下为 `demo` 与实测金丝雀校验输出：

```text
$ physgate demo
[demo] 3/7 Validate, compile & SHA-256 lock physics.yaml BEFORE solver exists: rc=0
[demo] 4/7 Verify SHA-256 lock, run compiled suite + NaN canary & audit-solver: rc=0
[demo] 6/7 Inject physics mutant (drop 1/4 factor) -> live KILLED: rc=0
[demo] Complete! Locked SHA-256=0de12bd40b97..., mutant verdict=killed. (...)

$ physgate test --canary src/climate_metrics.py --project examples/geoscience-data
15 passed in 0.13s
{"status": "ok", "canary": "killed", "solver": "src/climate_metrics.py",
 "message": "Canary saboteur KILLED (exit=1): tests genuinely exercise ..."}
```

<details>
<summary><b>备选安装：零 Node 软链接（macOS/Linux）与 PowerShell</b></summary>

```bash
d=~/Developer/PhysGate
git clone https://github.com/oldsixxiaolv/PhysGate.git "$d"
for r in ~/.claude/skills ~/.gemini/config/skills ~/.agents/skills; do
  mkdir -p "$r"
  for s in physgate-{init,design,build,audit,packs}; do
    t="$r/$s"; [ -L "$t" ] && rm "$t"; [ -e "$t" ] && mv "$t" "$t.bak"
    ln -s "$d/skills/$s" "$t"
  done
done
```

```powershell
$d = "$HOME\Developer\PhysGate"
git clone https://github.com/oldsixxiaolv/PhysGate.git $d
$rs = "$HOME\.claude\skills","$HOME\.gemini\config\skills","$HOME\.agents\skills"
$sk = "physgate-init","physgate-design","physgate-build",
      "physgate-audit","physgate-packs"
foreach ($r in $rs) { New-Item -ItemType Directory -Force $r | Out-Null
  foreach ($s in $sk) { $t = "$r\$s"; if (Test-Path $t) { rm -Recurse -Force $t }
    Copy-Item -Recurse -Force "$d\skills\$s" $t } }
```

</details>

---

## `physics.yaml` 标准

如同科研 OpenAPI，**`physics.yaml` v1** 在编码前将 6 个板块（`quantities`、`conventions`、`validity`、`invariants`、`limits`、`numerics`）编译为锁定测试（Schema、`extends:`、`custom_tests` 见 [`schemas/README.md`](./schemas/README.md)）。

```yaml
schema_version: "1.0"
extends: ["physgate://classical-mechanics/symplectic-dynamics@v1"]
name: "kepler-symplectic"
domain: "classical-mechanics"
target:
  module: "src.kepler_symplectic"
  solver_file: "src/kepler_symplectic.py"
quantities:
  - name: "mu"
    units: "m^3/s^2"
    bounds:
      strict_min: 0.0
conventions:
  coordinate_system: "2D Cartesian (x, y)"
  sign_conventions: "a = -mu*r/|r|^3; L_z = x*vy - y*vx"
validity:
  boundary_rejects:
    - id: "VR-01"
      call: "kepler_accel(np.array([0.0, 0.0]), mu=1.0)"
      raises: "ValueError"
invariants:
  - id: "INV-01"
    kind: "conservation"
    tier: "analytical"
    expr: "float(np.linalg.det(harmonic_verlet_step_matrix(1.5, 0.4))) - 1.0"
    max_abs: 1.0e-12
limits:
  - id: "LIM-01"
    kind: "analytical_limit"
    tier: "quadrature"
    setup: "r, v, E, Lz = integrate_kepler([1., 0.], [0., 1.], 2*math.pi/2000, 2000)"
    expr: "float(np.linalg.norm(r)) - 1.0"
    max_abs: 1.0e-6
numerics:
  tolerance_tier: "quadrature"
  stability_bounds: "omega * dt < 2"
```

```bash
physgate spec-init physics.yaml --pack classical-mechanics/symplectic-dynamics
physgate lock physics.yaml --solver-absent src/kepler_symplectic.py # 存量 --baseline
physgate test --canary src/kepler_symplectic.py
physgate audit-solver src/kepler_symplectic.py
physgate mutate --semantic src/kepler_symplectic.py --min-score 0.8
```

- **多模块与多语言**：多文件 Python（`target.modules`）与 C/C++/Fortran/Julia（`target.command`、`target.build_cmd`）。
- **校验与容差**：Buckingham-$\Pi$、`xarray_contracts`、收敛、蜕变、区制跃迁、属性、统计（`analytical <= 1e-12`、`quadrature <= 1e-6`、`pde <= 1e-3`、`validation|stochastic <= 1e-1`）。
- **可选扩展**：`pip install "physgate[pbt,units,data] @ git+https://github.com/oldsixxiaolv/PhysGate.git"` 集成 `Hypothesis`、`Pint`、`Pandera[xarray]`。

---

## PhysGate 与常见方案对比

| 方案 | 拦截 `exit 0` 错误？ | 防旧缓存与放宽测试？ | 多语言（`Py`/`C`/`F90`/`Jl`） |
| :--- | :---: | :---: | :---: |
| **裸 Prompt 直接生成** | 否（`21.7%` SER） | 否 | 是 |
| **事后单测 / 代码检查** | 易照抄错误公式 | 否（旧 `.nc`/`.npy` 仍过） | 手动编写 |
| **通用规格驱动（SDD）** | 仅文本（无分档） | 无 SHA-256 锁或金丝雀 | 不适用 |
| **PhysGate（`physics.yaml`）** | **是**（`3.3%` SER） | **是**（锁 + 金丝雀 + AST + 变异） | **是**（`target.command`） |

---

## 工作流与模式

在科研目录输入 `/physgate`（Codex 用 `$physgate`），选用 5 个手动触发命令：

| 模式 | 适用场景 | 流程 |
| :--- | :--- | :--- |
| **`default`** | 日常新建任务 | 1–2 轮 `/physgate-design` → `lock --solver-absent` → `test --canary` |
| **`--baseline`** | 存量仓库 | `lock --baseline` + `audit-solver` + CI 门禁 |
| **`--strict`** | 论文 / 关键代码 | `DESIGN.md`/`SPEC.md`、`/physgate-audit`、多家族、`bundle`/`replay`（`c` 为保密） |

<p align="center">
  <img src="./assets/mascot_workflow.svg" width="100%" alt="PhysGate 五项斜杠命令" />
</p>

| 命令 | 阶段 | 职责 | 产出 |
| :--- | :---: | :--- | :--- |
| **[`/physgate-init`](./skills/physgate-init/SKILL.md)** | 初始化 | 语言、模式、保密选项、任务面板。 | `paper.json` |
| **[`/physgate-design`](./skills/physgate-design/SKILL.md)** | `1–2 轮` | 对齐物理量、边界与不变量（不写代码）。 | `physics.yaml` |
| **[`/physgate-build`](./skills/physgate-build/SKILL.md)** | `锁定` | 锁定测试、写求解器，过金丝雀/AST/变异。 | 锁定测试 + 求解器 |
| **[`/physgate-audit`](./skills/physgate-audit/SKILL.md)** | `--strict` | 空白考官、多家族、`bundle`/`replay`。 | `AUDIT_REPORT.md` |
| **[`/physgate-packs`](./skills/physgate-packs/SKILL.md)** | 随时可用 | 接入领域包，或手动沉淀已验证陷阱。 | 规则 / `EQUATION_CHECK.md` |

<details>
<summary><b>查看完整协议蓝图（默认主路径 + --strict 7 阶段）</b></summary>

<p align="center">
  <img src="./assets/protocol_flowchart.svg" width="100%" alt="PhysGate v0.11.0 协议" />
</p>

</details>

---

## 内置 7 个领域防坑包

通过 `extends: ["<uri>"]` 或 `physgate spec-init physics.yaml --pack <topic>/<slug>` 使用（[`catalog.json`](./skills/physgate-packs/catalog.json)）：

| 领域包 URI（`physgate://` + `.pack.md`） | 覆盖范围 |
| :--- | :--- |
| [`physgate://atmosphere/atmospheric-physics@v1`](./skills/physgate-packs/domain-packs/atmosphere/atmospheric-physics.pack.md) | 静力平衡、$q$/$r_v$、科氏力、辐射 |
| [`physgate://geoscience-data/scientific-data-pipeline@v1`](./skills/physgate-packs/domain-packs/geoscience-data/scientific-data-pipeline.pack.md) | 31 天日历、面积、NaN、ERA5 纬度 |
| [`physgate://pde-numerics/pde-verification@v1`](./skills/physgate-packs/domain-packs/pde-numerics/pde-verification.pack.md) | MMS、GCI、刚性、CFL、数值抵消 |
| [`physgate://quantum-mechanics/quantum-mechanics@v1`](./skills/physgate-packs/domain-packs/quantum-mechanics/quantum-mechanics.pack.md) | 幺正 $\|\psi\|^2=1$、厄米、`2*pi` FFT |
| [`physgate://classical-mechanics/symplectic-dynamics@v1`](./skills/physgate-packs/domain-packs/classical-mechanics/symplectic-dynamics.pack.md) | Verlet、$\det(M)=1$、$L_z$、时间可逆 |
| [`physgate://sciml/surrogate-ml@v1`](./skills/physgate-packs/domain-packs/sciml/surrogate-ml.pack.md) | 经典基线、OOD、等变性、共形区间 |
| [`physgate://general/equation-xray@v1`](./skills/physgate-packs/domain-packs/general/equation-xray.pack.md) | 剥离注释后的代码—公式逆向核对 |

---

## 生态集成

**MCP（`physgate mcp` / `physgate-mcp`）**：零依赖 stdio 服务（8 个工具），支持 Claude Code（`claude mcp add physgate -- physgate mcp`）、Codex、Antigravity 与 Cursor：

```json
{
  "mcpServers": {
    "physgate": { "command": "physgate", "args": ["mcp"] }
  }
}
```

**GitHub Actions（[`action.yml`](./action.yml)）**：独立 CI 门禁，支持 SARIF 2.1.0：

```yaml
- uses: oldsixxiaolv/PhysGate@main
  with:
    spec: physics.yaml
    solver: src/my_solver.py
    run-canary: "true"
    sarif-file: physgate.sarif
```

<details>
<summary><b>Pre-Commit、Claude 插件与安全边界</b></summary>

```yaml
# .pre-commit-config.yaml（.pre-commit-hooks.yaml）
repos:
  - repo: https://github.com/oldsixxiaolv/PhysGate
    rev: main
    hooks:
      - id: physgate-spec-validate
      - id: physgate-verify-lock
      - id: physgate-audit-solver
      - id: physgate-audit-tolerances
```

- **Claude 钩子**（[`hooks/physgate-hooks.json`](./hooks/physgate-hooks.json)）：`claude plugin marketplace add oldsixxiaolv/PhysGate && claude plugin install physgate@physgate`。
- **信任边界**（[`SECURITY.md`](./SECURITY.md)）：本地钩子属同用户护栏；对抗隔离部署在 CI（`action.yml`）与 OS 沙盒。

</details>

---

## 实证基准

**PhysGate-Bench v1 Pilot**：10 题（8 道取自 `MetPy`、`xclim`、`xESMF`、`xarray`、`SciPy` + 2 道 PDE/辛几何；`300` 次实测，`60`/组）对比 5 条件，零 API 密钥复算：

```bash
python3 benchmark/grader.py --replay benchmark/results/pilot_v1_300trials_replay.tar.gz
```

| 组 | 说明 | **SER** ↓ | **Pass@1** ↑ | **$\text{pass}^3$** ↑ | 崩溃 ↓ | **耗时** ↓ |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **C0** | 裸 Prompt | **21.7%** (`13/60`) | 76.7% | 70.0% | 1.7% | 91.9s |
| **C1** | 通用清单（安慰剂） | **15.0%** (`9/60`) | 85.0% | 80.0% | 0.0% | 99.3s |
| **C2** | 未审自写规格 | **21.7%** (`13/60`) | 78.3% | 65.0% | 0.0% | 154.2s |
| **C3a** | 人审规格（纯文本） | **1.7%** (`1/60`) | 96.7% | 95.0% | 1.7% | 72.3s |
| **C3b** | **规格 + PhysGate** | **3.3%** (`2/60`) | **96.7%** | **95.0%** | **0.0%** | **55.0s**（`-40%`） |

- **核心收益**：`C3b` 将 SER 由 `21.7%` 降至 `3.3%`，比 `C0` 快 `40%`（零崩溃）；未审 `C2`（`21.7%`、比 `C3b` 慢 `2.8x`）证实人审必需。
- **短任务打平**：约 80 行单函数题 `C3a`/`C3b` 同为 `96.7%` Pass@1（`C3b` 快 `24%`；2 例因 `A04` CIN 偏宽；[`PILOT_V1_REPORT.md`](./benchmark/results/PILOT_V1_REPORT.md)）。
- **Bench v2（24 题，预注册）**：多模块、旧缓存、随机/蜕变、4 阴性对照，Miller (2024) 置换检验（`--self-test 24/24`、`0.0%` FPR；[`PREREGISTRATION_V2.md`](./benchmark/PREREGISTRATION_V2.md)）。

---

## 跨学科示例

8 个项目均可运行 `physgate test --project examples/<slug>`，CI 复验 **18 个变异体**：

| 示例（`physics.yaml`） | 静默错误（`exit 0`） | 验证结果 | 审计 |
| :--- | :--- | :--- | :--- |
| [**开普勒辛轨道**](./examples/kepler-symplectic/physics.yaml) | 欧拉 `+84.1%` 漂移 | Verlet `0.029%`、$L_z$ `1.6e-14`、$\det=1$ | [`AUDIT`](./examples/kepler-symplectic/physgate/kepler-symplectic/AUDIT_REPORT.md) |
| [**一维量子 TDSE**](./examples/quantum-1d/physics.yaml) | 欧拉 $\|\psi\|^2>10\times$；FFT $2\pi$ | CN $\|\psi\|^2=1$、$H=H^T$ | [`AUDIT`](./examples/quantum-1d/physgate/quantum-1d/AUDIT_REPORT.md) |
| [**大气灰体辐射**](./examples/grey-slab/physics.yaml) | $\omega$ 反号、$q$/$r_v$、$\Gamma\to 0$ | COESA $\le 0.01\%$、火星 $T_e$ | [`AUDIT`](./examples/grey-slab/physgate/grey-slab/AUDIT_REPORT.md) |
| [**一维刚性热扩散**](./examples/heat-1d-mms/physics.yaml) | 刚性欧拉；宽松 `rtol` | MMS $p_{L_2}=2.001$、GCI `1.247x` | [`AUDIT`](./examples/heat-1d-mms/physgate/heat-1d-mms/AUDIT_REPORT.md) |
| [**一维平流激波**](./examples/advection-1d/physics.yaml) | CFL `1.05`；吉布斯 | $\|\nu\|\le 1$、TVD、`1e-13` | [`AUDIT`](./examples/advection-1d/physgate/advection-1d/AUDIT_REPORT.md) |
| [**二维非线性泊松**](./examples/poisson-2d-nl/physics.yaml) | 错雅可比 | 雅可比 `1.02e-12`、MMS `2.0004` | [`AUDIT`](./examples/poisson-2d-nl/physgate/poisson-2d-nl/AUDIT_REPORT.md) |
| [**地学气候数据**](./examples/geoscience-data/physics.yaml) | `day<=30` 丢 31 日；NaN | `extends:`、$R^2$、ERA5、金丝雀 | [`code`](./examples/geoscience-data/src/climate_metrics.py) |
| [**SciML 代理模型**](./examples/sciml-surrogate/physics.yaml) | 弱欧拉；区间失准 | CN `<=1e-3`、OOD、检出 `11/12` | [`code`](./examples/sciml-surrogate/src/heat_surrogate.py) |

6 学科 24 组教学陷阱（非 LLM 评测）：`python3 examples/trap_catalog_demo.py`。

---

## 写给读者的话

面向懂物理、希望借助 AI 提速且绝不容忍静默科学错误的研究者与学生：

- **日常轻量，投稿开 `--strict`**：日常 `physics.yaml` + `lock` + `--canary`（存量 `--baseline`），投稿用 `/physgate-audit`。
- **AI 只记你放行的经验**：不私录闲聊；仅经你手动提炼的陷阱进入 `/physgate-packs`。
- **双眼与 CI 是最终闸门**：锁定前审阅 `physics.yaml`，配合 CI（[`SECURITY.md`](./SECURITY.md)），保留 `STOP GATE 5`。
- **零额外订阅多家族盲审**：搭配 DeepSeek、MiniMax、Qwen（`cc-switch`）或 OpenCode 免费模型（`opencode/*-free`）。

---

## 参与贡献与学术引用

欢迎提交领域包、示例规格与基准评测题 —— 见 [`CONTRIBUTING.md`](./CONTRIBUTING.md) 与 [Issues](https://github.com/oldsixxiaolv/PhysGate/issues)。

### 学术引用

请通过 [`CITATION.cff`](./CITATION.cff) 引用（Zenodo：[`.zenodo.json`](./.zenodo.json)）：

```bibtex
@software{physgate2026,
  author  = {oldsixxiaolv and {PhysGate Contributors}},
  title   = {PhysGate: Executable Physics Specification Standard and
             Verification Toolkit for Scientific AI Agents},
  version = {0.11.0},
  year    = {2026},
  url     = {https://github.com/oldsixxiaolv/PhysGate},
  license = {MIT}
}
```

致谢 *AlphaCodium* · [`mattpocock/skills`](https://github.com/mattpocock/skills) · [`ARIS`](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep)。[MIT License](./LICENSE)。
