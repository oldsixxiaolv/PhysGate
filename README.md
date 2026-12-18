# PhysGate — Turn AI into a Physicist

<div align="center">

<img src="./assets/hero_banner.svg" width="100%" alt="PhysGate" />

[![CI](https://github.com/oldsixxiaolv/PhysGate/actions/workflows/ci.yml/badge.svg)](https://github.com/oldsixxiaolv/PhysGate/actions/workflows/ci.yml)
[![v0.11.0](https://img.shields.io/badge/Version-v0.11.0-22C55E?style=flat-square)](./.claude-plugin/plugin.json)
[![Python >= 3.10](https://img.shields.io/badge/Python-%3E%3D3.10-3B82F6?style=flat-square)](./pyproject.toml)
[![MIT](https://img.shields.io/badge/License-MIT-0EA5E9?style=flat-square)](./LICENSE)
[![Citation](https://img.shields.io/badge/Citation-CFF-F59E0B?style=flat-square)](./CITATION.cff)

**English** · [简体中文](./README_CN.md)

[Quickstart](#quickstart) · [physics.yaml](#the-physicsyaml-standard) · [Integrations](#integrations) · [Benchmarks](#empirical-benchmarks) · [Examples](#worked-examples) · [Cite](#citation)

</div>

**PhysGate** compiles a 1-page **`physics.yaml`** into SHA-256-locked tests before AI writes solver code. It catches silent `exit 0` physics and data bugs across Python, C/C++, Fortran, and Julia.

---

## Why PhysGate?

Scientific AI rarely crashes—it exits `0` while quietly breaking physics. Real outputs from this repo:

<p align="center">
  <img src="./assets/examples_showcase.svg" width="100%" alt="Silent AI Bugs vs PhysGate" />
</p>

- **"Exit 0, Wrong Physics"**: AI picks Explicit Euler (`+84.1%` orbit drift; quantum norm `>10x`), flips signs, or slices `day <= 30` (dropping Jul 31 storms).
- **Post-Hoc Tests & Stale Caches**: Tests written after code copy bugs; tests reading stale `.nc`/`.npy`/`.csv` files stay green when solvers break.
- **Lock Physics First**: Define 6 physical sections in `physics.yaml`; PhysGate compiles and locks redlines before coding.

<details>
<summary><b>Watch the 12-Second Animated Walkthrough</b></summary>

<p align="center">
  <img src="./assets/physgate_story.gif" width="100%" alt="PhysGate Walkthrough" />
</p>

</details>

---

## Quickstart

```bash
pip install git+https://github.com/oldsixxiaolv/PhysGate.git
# uvx --from git+https://github.com/oldsixxiaolv/PhysGate.git physgate demo
physgate demo
npx skills@latest add oldsixxiaolv/PhysGate -g -a claude-code -a antigravity -a codex -y
```

Run `physgate doctor` for diagnostics. Real output from `demo` and a live canary check:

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
<summary><b>Alternative: Zero-Node Symlink (macOS/Linux) &amp; PowerShell</b></summary>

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

## The `physics.yaml` Standard

Like OpenAPI for science, **`physics.yaml` v1** compiles 6 sections (`quantities`, `conventions`, `validity`, `invariants`, `limits`, `numerics`) into locked pytest suites before coding ([`schemas/README.md`](./schemas/README.md) for JSON Schema, `extends:`, `custom_tests`).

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
physgate lock physics.yaml --solver-absent src/kepler_symplectic.py # or --baseline
physgate test --canary src/kepler_symplectic.py
physgate audit-solver src/kepler_symplectic.py
physgate mutate --semantic src/kepler_symplectic.py --min-score 0.8
```

- **Polyglot & multi-module**: Multi-file Python (`target.modules`) and C/C++/Fortran/Julia (`target.command`, `target.build_cmd`).
- **Checks & ceilings**: Buckingham-$\Pi$, `xarray_contracts`, `convergence`, `metamorphic`, `regime_shift`, `property`, `statistical` (`analytical <= 1e-12`, `quadrature <= 1e-6`, `pde <= 1e-3`, `validation|stochastic <= 1e-1`).
- **Extras**: `pip install "physgate[pbt,units,data] @ git+https://github.com/oldsixxiaolv/PhysGate.git"` adds `Hypothesis`, `Pint`, `Pandera[xarray]`.

---

## PhysGate vs. Alternatives

| Approach | Catches `exit 0` Bugs? | Blocks Stale Caches & Weak Tests? | Polyglot (`Py`/`C`/`F90`/`Jl`) |
| :--- | :---: | :---: | :---: |
| **Bare AI Prompt** | No (`21.7%` SER) | No | Yes |
| **Post-Hoc Tests / Linters** | Copies solver bug | No (stale `.nc`/`.npy` passes) | Manual |
| **Generic SDD** (prose) | Prose only (no tiers) | No SHA-256 lock or canary | N/A |
| **PhysGate (`physics.yaml`)** | **Yes** (`3.3%` SER) | **Yes** (lock + canary + AST + mutants) | **Yes** (`target.command`) |

---

## Workflow and Modes

In your research folder, run `/physgate` (`$physgate` in Codex) for 5 manual-only commands:

| Mode | Best For | Flow |
| :--- | :--- | :--- |
| **`default`** | Daily greenfield | 1–2 turn `/physgate-design` → `lock --solver-absent` → `test --canary` |
| **`--baseline`** | Existing repos | `lock --baseline` + `audit-solver` + CI gate |
| **`--strict`** | Papers / critical | `DESIGN.md`/`SPEC.md`, `/physgate-audit`, multi-family, `bundle`/`replay` (`c` = Confidential) |

<p align="center">
  <img src="./assets/mascot_workflow.svg" width="100%" alt="PhysGate Slash Commands" />
</p>

| Command | Stage | Purpose | Output |
| :--- | :---: | :--- | :--- |
| **[`/physgate-init`](./skills/physgate-init/SKILL.md)** | Setup | Language, profile, Confidential Mode, tasks. | `paper.json` |
| **[`/physgate-design`](./skills/physgate-design/SKILL.md)** | `1–2 Turns` | Align quantities, bounds, invariants (no code). | `physics.yaml` |
| **[`/physgate-build`](./skills/physgate-build/SKILL.md)** | `Lock` | Lock tests, build solver, canary/AST/mutants. | Locked tests + Solver |
| **[`/physgate-audit`](./skills/physgate-audit/SKILL.md)** | `--strict` | Blank Examiner, multi-family, `bundle`/`replay`. | `AUDIT_REPORT.md` |
| **[`/physgate-packs`](./skills/physgate-packs/SKILL.md)** | Anytime | Attach packs or distill verified traps. | Rules / `EQUATION_CHECK.md` |

<details>
<summary><b>Full Protocol Blueprint (Default + --strict 7-Stage)</b></summary>

<p align="center">
  <img src="./assets/protocol_flowchart.svg" width="100%" alt="PhysGate v0.11.0 Protocol" />
</p>

</details>

---

## Built-In Domain Packs

Use via `extends: ["<uri>"]` or `physgate spec-init physics.yaml --pack <topic>/<slug>` ([`catalog.json`](./skills/physgate-packs/catalog.json)):

| Pack URI (`physgate://` + `.pack.md`) | Coverage |
| :--- | :--- |
| [`physgate://atmosphere/atmospheric-physics@v1`](./skills/physgate-packs/domain-packs/atmosphere/atmospheric-physics.pack.md) | Hydrostatics, $q$/$r_v$, Coriolis, radiation |
| [`physgate://geoscience-data/scientific-data-pipeline@v1`](./skills/physgate-packs/domain-packs/geoscience-data/scientific-data-pipeline.pack.md) | 31-day calendar, area, NaN, ERA5 lat |
| [`physgate://pde-numerics/pde-verification@v1`](./skills/physgate-packs/domain-packs/pde-numerics/pde-verification.pack.md) | MMS, GCI, stiffness, CFL, cancellation |
| [`physgate://quantum-mechanics/quantum-mechanics@v1`](./skills/physgate-packs/domain-packs/quantum-mechanics/quantum-mechanics.pack.md) | Unitarity $\|\psi\|^2=1$, Hermiticity, `2*pi` FFT |
| [`physgate://classical-mechanics/symplectic-dynamics@v1`](./skills/physgate-packs/domain-packs/classical-mechanics/symplectic-dynamics.pack.md) | Verlet, $\det(M)=1$, $L_z$, reversal |
| [`physgate://sciml/surrogate-ml@v1`](./skills/physgate-packs/domain-packs/sciml/surrogate-ml.pack.md) | Classical baselines, OOD, equivariance, UQ |
| [`physgate://general/equation-xray@v1`](./skills/physgate-packs/domain-packs/general/equation-xray.pack.md) | Comment-stripped code-to-equation audit |

---

## Integrations

**MCP (`physgate mcp` / `physgate-mcp`)**: Zero-dep stdio server with 8 tools for Claude Code (`claude mcp add physgate -- physgate mcp`), Codex, Antigravity, Cursor:

```json
{
  "mcpServers": {
    "physgate": { "command": "physgate", "args": ["mcp"] }
  }
}
```

**GitHub Actions ([`action.yml`](./action.yml))**: Out-of-band CI gate with SARIF 2.1.0 output:

```yaml
- uses: oldsixxiaolv/PhysGate@main
  with:
    spec: physics.yaml
    solver: src/my_solver.py
    run-canary: "true"
    sarif-file: physgate.sarif
```

<details>
<summary><b>Pre-Commit, Claude Plugin &amp; Security Boundary</b></summary>

```yaml
# .pre-commit-config.yaml (.pre-commit-hooks.yaml)
repos:
  - repo: https://github.com/oldsixxiaolv/PhysGate
    rev: main
    hooks:
      - id: physgate-spec-validate
      - id: physgate-verify-lock
      - id: physgate-audit-solver
      - id: physgate-audit-tolerances
```

- **Claude hooks** ([`hooks/physgate-hooks.json`](./hooks/physgate-hooks.json)): `claude plugin marketplace add oldsixxiaolv/PhysGate && claude plugin install physgate@physgate`.
- **Trust boundary** ([`SECURITY.md`](./SECURITY.md)): Local hooks are same-UID guardrails; use CI (`action.yml`) and OS sandboxes for isolation.

</details>

---

## Empirical Benchmarks

**PhysGate-Bench v1 Pilot**: 5 pre-registered conditions on 10 tasks (8 bugs from `MetPy`, `xclim`, `xESMF`, `xarray`, `SciPy` + 2 PDE/symplectic; `300` trials, `60`/cond). Zero-API-key replay:

```bash
python3 benchmark/grader.py --replay benchmark/results/pilot_v1_300trials_replay.tar.gz
```

| Cond | Description | **SER** ↓ | **Pass@1** ↑ | **$\text{pass}^3$** ↑ | Crash ↓ | **Time** ↓ |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **C0** | Bare prompt | **21.7%** (`13/60`) | 76.7% | 70.0% | 1.7% | 91.9s |
| **C1** | Generic checklist (Placebo) | **15.0%** (`9/60`) | 85.0% | 80.0% | 0.0% | 99.3s |
| **C2** | Unreviewed LLM Self-Spec | **21.7%** (`13/60`) | 78.3% | 65.0% | 0.0% | 154.2s |
| **C3a** | Human-reviewed spec (prose) | **1.7%** (`1/60`) | 96.7% | 95.0% | 1.7% | 72.3s |
| **C3b** | **Spec + PhysGate** | **3.3%** (`2/60`) | **96.7%** | **95.0%** | **0.0%** | **55.0s** (`-40%`) |

- **Headline**: `C3b` cut SER `21.7% -> 3.3%`, `40%` faster than `C0` (`0%` crash); unreviewed `C2` (`21.7%`, `2.8x` slower than `C3b`) proves human review matters.
- **Short-task tie**: On ~80-LOC functions, `C3a`/`C3b` tied at `96.7%` Pass@1 (`C3b` `24%` faster; 2 misses from loose CIN in `A04`; [`PILOT_V1_REPORT.md`](./benchmark/results/PILOT_V1_REPORT.md)).
- **Bench v2 (24 tasks, pre-registered)**: Multi-module, stale-cache, stochastic/metamorphic, 4 negative controls, Miller (2024) permutation (`--self-test 24/24`, `0.0%` FPR; [`PREREGISTRATION_V2.md`](./benchmark/PREREGISTRATION_V2.md)).

---

## Worked Examples

All 8 projects run via `physgate test --project examples/<slug>`; CI replays **18 mutants**:

| Example (`physics.yaml`) | Silent Bug (`exit 0`) | Verified Result | Audit |
| :--- | :--- | :--- | :--- |
| [**Kepler Symplectic**](./examples/kepler-symplectic/physics.yaml) | Euler `+84.1%` drift | Verlet `0.029%`, $L_z$ `1.6e-14`, $\det=1$ | [`AUDIT`](./examples/kepler-symplectic/physgate/kepler-symplectic/AUDIT_REPORT.md) |
| [**Quantum 1D TDSE**](./examples/quantum-1d/physics.yaml) | Euler $\|\psi\|^2>10\times$; FFT $2\pi$ | CN $\|\psi\|^2=1$, $H=H^T$ | [`AUDIT`](./examples/quantum-1d/physgate/quantum-1d/AUDIT_REPORT.md) |
| [**Grey-Slab Atmosphere**](./examples/grey-slab/physics.yaml) | $\omega$ sign, $q$/$r_v$, $\Gamma\to 0$ | COESA $\le 0.01\%$, Mars $T_e$ | [`AUDIT`](./examples/grey-slab/physgate/grey-slab/AUDIT_REPORT.md) |
| [**1D Heat Diffusion**](./examples/heat-1d-mms/physics.yaml) | Stiff Euler; loose `rtol` | MMS $p_{L_2}=2.001$, GCI `1.247x` | [`AUDIT`](./examples/heat-1d-mms/physgate/heat-1d-mms/AUDIT_REPORT.md) |
| [**1D Advection Shock**](./examples/advection-1d/physics.yaml) | CFL `1.05`; Gibbs | $\|\nu\|\le 1$, TVD, `1e-13` | [`AUDIT`](./examples/advection-1d/physgate/advection-1d/AUDIT_REPORT.md) |
| [**2D Nonlinear Poisson**](./examples/poisson-2d-nl/physics.yaml) | Wrong Jacobian | Jacobian `1.02e-12`, MMS `2.0004` | [`AUDIT`](./examples/poisson-2d-nl/physgate/poisson-2d-nl/AUDIT_REPORT.md) |
| [**Geoscience Data**](./examples/geoscience-data/physics.yaml) | `day<=30` Jul 31; NaN | `extends:`, $R^2$, ERA5, canary | [`code`](./examples/geoscience-data/src/climate_metrics.py) |
| [**SciML Surrogate**](./examples/sciml-surrogate/physics.yaml) | Weak Euler; bad UQ | CN `<=1e-3`, OOD, `11/12` kills | [`code`](./examples/sciml-surrogate/src/heat_surrogate.py) |

24-trap educational demo across 6 fields (not an LLM benchmark): `python3 examples/trap_catalog_demo.py`.

---

## A Note to Readers

Built for researchers who know their science and want AI speed without silent errors:

- **Start light, scale to `--strict`**: Use `physics.yaml` + `lock` + `--canary` daily (`--baseline` on legacy repos), `/physgate-audit` for papers.
- **AI learns only what you approve**: Never logs chat; verified traps enter `/physgate-packs` only when distilled manually.
- **Your eyes and CI stay final**: Review `physics.yaml` before locking, enforce CI ([`SECURITY.md`](./SECURITY.md)), keep `STOP GATE 5`.
- **Zero extra subscriptions**: Pair with DeepSeek, MiniMax, Qwen (`cc-switch`), or OpenCode free models (`opencode/*-free`).

---

## Contributing & Citation

PRs for domain packs, specs, and benchmark tasks are welcome — see [`CONTRIBUTING.md`](./CONTRIBUTING.md) and [Issues](https://github.com/oldsixxiaolv/PhysGate/issues).

### Citation

Cite PhysGate via [`CITATION.cff`](./CITATION.cff) (Zenodo: [`.zenodo.json`](./.zenodo.json)):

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

Inspired by *AlphaCodium* · [`mattpocock/skills`](https://github.com/mattpocock/skills) · [`ARIS`](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep). [MIT License](./LICENSE).
