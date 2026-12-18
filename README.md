# PhysGate — Turn AI into a Physicist

<div align="center">

<img src="./assets/hero_banner.svg" width="100%" alt="PhysGate — Turn AI into a Physicist" />

<br/>

[![CI](https://github.com/oldsixxiaolv/PhysGate/actions/workflows/ci.yml/badge.svg)](https://github.com/oldsixxiaolv/PhysGate/actions/workflows/ci.yml)
[![Version: v0.11.0](https://img.shields.io/badge/Version-v0.11.0-22C55E?style=flat-square&labelColor=0F172A)](./.claude-plugin/plugin.json)
[![License: MIT](https://img.shields.io/badge/License-MIT-0EA5E9?style=flat-square&labelColor=0F172A)](./LICENSE)
[![CLI & Desktop: /physgate-*](https://img.shields.io/badge/CLI%20%26%20Desktop-%2Fphysgate--*-F59E0B?style=flat-square&labelColor=0F172A)](./skills/physgate-build/SKILL.md)

**English** · [简体中文](./README_CN.md)

</div>

**PhysGate** is an **OpenAPI-style executable physics standard (`physics.yaml`) & verification toolkit** for **CLI and Desktop AI agents** (Antigravity, Claude Code, Codex, Cursor via `physgate mcp`). Define your domain's physical laws in one 6-section `physics.yaml` (or let AI interview you in 1–2 turns), atomically validate, compile, and SHA-256-lock redline tests **before** AI writes solver code, verify live execution with anti-stale-cache canary checks & semantic mutations, and scale up to `--strict` multi-family audits + portable replay bundles for publication.

---

## 12-Second Story

<div align="center">
  <img src="./assets/physgate_story.gif" width="100%" alt="PhysGate 12-Second Animated Story" />
</div>

---

## Why PhysGate? Real Silent AI Bugs Caught Live

Ordinary AI rarely crashes—it exits with **code `0`** while quietly violating physics or dropping data. Every plot below is generated directly from real solvers and data pipelines in this repo (`examples/kepler-symplectic`, `examples/quantum-1d`, `examples/geoscience-data`):

<p align="center">
  <img src="./assets/examples_showcase.svg" width="100%" alt="Ordinary AI Silent Bugs (Exit 0) vs PhysGate Verified Physics and Data" />
</p>

1. **"Runs Fine, Physics Is Wrong"**: Ordinary AI picks Explicit Euler (planet drifts `+84.1%` out of orbit; quantum norm explodes `>10x`), flips hydrostatic signs, or writes `day <= 30` (silently dropping July 31 extreme storm peaks!).
2. **Stale Caches & Post-Hoc Tests**: Tests written *after* buggy code copy the bug, and tests reading old `.csv`/`.npy`/`.nc` outputs stay green even after you break `src/solver.py`.
3. **One Executable Standard (`physics.yaml`)**: Fill 6 cross-disciplinary sections in 10 minutes → PhysGate both tells AI your physics **and** compiles those rules into locked redline checks that reject bad code on the spot.

---

## The 1-Page Physics Standard (`physics.yaml`) — 3-Step Default Path

Just as OpenAPI lets any AI call an API without guessing fields, **`physics.yaml` v1** compiles **all 6 sections** (`quantities` bounds/units/contracts, Buckingham-$\Pi$ `dimensional_scaling` & `xarray_contracts`, `validity`, `invariants`, `limits`, `numerics`) for single-module Python, multi-module pipelines (`target.modules`), and polyglot CLI/compiled solvers (`target.command` for C/C++/Fortran/Julia) with JSON Schema IDE autocomplete, composable `extends: ["physgate://..."]` pack inheritance, `custom_tests`, `max_rel`, rich check kinds (`metamorphic`, `regime_shift`, `property`, `statistical`), and strict tolerance-tier ceilings (`analytical <= 1e-12`, `quadrature <= 1e-6`, `pde <= 1e-3`, `validation|stochastic <= 1e-1`):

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
physgate spec-init physics.yaml --pack geoscience-data             # 1. Scaffold physics.yaml extending a pack (or --template physics)
physgate lock physics.yaml --solver-absent src/my_solver.py        # 2. Validate, compile tests/test_physics.py (+ custom_tests) & SHA-256 lock (--baseline for existing code)
physgate test --canary src/my_solver.py && physgate audit-solver src/my_solver.py   # 3. Live tests + anti-stale-cache canary + AST safety audit!
physgate mutate --semantic src/my_solver.py --min-score 0.8        # Optional: domain physics semantic mutation score (+ --format sarif)
```

---

## Quick Install

```bash
# 1. Install the PhysGate CLI (Python >= 3.10) — or run ad-hoc via `uvx --from git+https://github.com/oldsixxiaolv/PhysGate.git physgate`
pip install git+https://github.com/oldsixxiaolv/PhysGate.git

# 2. Install AI Agent Skills for Claude Code, Antigravity/Gemini & Codex
npx skills@latest add oldsixxiaolv/PhysGate -g -a claude-code -a antigravity -a codex -y
```

> Run `physgate doctor` for environment health checks or `physgate demo` for a 2-second live walkthrough (or `pip install -e .` from a local clone). For Claude Code runtime hooks (`hooks/physgate-hooks.json`), install as a Claude plugin (`claude plugin marketplace add oldsixxiaolv/PhysGate && claude plugin install physgate@physgate`). See [`SECURITY.md`](./SECURITY.md) for the security & trust-boundary model (local workflow guardrails vs. CI/OS adversarial isolation).

- **Cross-Client MCP Server (`physgate mcp`)**: Zero-dependency stdio server exposing **8 structured MCP tools** (`spec_validate`, `lock`, `test_canary`, `audit_solver`, `audit_tolerances`, `semantic_mutate`, `status`, `packs`) for Claude Code, Codex, Antigravity, and Cursor.
- **CI, SARIF & Pre-Commit**: Drop-in composite GitHub Action (`action.yml`) with `--format sarif` PR code-scanning annotations and `.pre-commit-hooks.yaml` for local commit guardrails.

<details>
<summary><b>Alternative: Zero-Node Symlink (macOS/Linux) &amp; Windows PowerShell Copy</b></summary>

```bash
# Directories: ~/.claude/skills (Claude Code), ~/.gemini/config/skills (Antigravity/Gemini), ~/.agents/skills (Codex)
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

## How to Use

Open your **research folder** and type **`/physgate`** (or **`$physgate`** in Codex). Five commands pop up—pick with **`↑`/`↓` + `Enter`**. Daily research uses the **3-step default path** (1–2 turn `/physgate-design` → atomic `lock physics.yaml` & `--canary` in `/physgate-build`; existing codebases use `--baseline`). Add **`--strict`** (or `/physgate-audit` + `bundle`/`replay`) for publication-grade 7-stage audits, or add **`c`** for **Confidential Mode** ([`/physgate-audit`](./skills/physgate-audit/SKILL.md)).

<p align="center">
  <img src="./assets/mascot_workflow.svg" width="100%" alt="PhysGate 5 Instant Commands Cheat Sheet" />
</p>

| Command | Profile & Gates | What You Do | Output |
| :--- | :---: | :--- | :--- |
| **[`/physgate-init`](./skills/physgate-init/SKILL.md)** | Setup | Pick language, beginner guide, `default` vs `--strict` profile, Open/Confidential mode, and opt-in `--quiet-focus` guardrails; manage isolated tasks (`physgate status`). | `.physgate_local/paper.json` + task panel |
| **[`/physgate-design`](./skills/physgate-design/SKILL.md)** | `Default: 1–2 Turns`<br>`--strict: GATE 1 & 2` | Run a 1–2 turn AI interview seeded by `spec-init --pack` / `extends: ["physgate://..."]` to align quantities, scaling/xarray contracts, bounds, and invariants (**zero code**). | **`physics.yaml`** *(+ `DESIGN.md` in `--strict`)* |
| **[`/physgate-build`](./skills/physgate-build/SKILL.md)** | `Default: Atomic Lock`<br>`--strict: GATE 3a/3b` | Run `physgate lock physics.yaml` (`--solver-absent` or `--baseline`, including `custom_tests`) to validate, compile & SHA-256-lock tests, then verify with `--canary`, `audit-solver`, and `mutate --semantic` (`--format sarif`). | Locked `tests/test_physics.py` + **Solver** *(+ `SPEC.md` in `--strict`)* |
| **[`/physgate-audit`](./skills/physgate-audit/SKILL.md)** | `--strict`<br>`STOP GATE 4 / 5` | Run a zero-context Blank Examiner (never the solver writer) + optional Multi-Family blind solvers on `physics.yaml`/`SPEC.md`, archive a portable replay bundle, and sign off after code-reading. | **`AUDIT_REPORT.md`** + replay bundle |
| **[`/physgate-packs`](./skills/physgate-packs/SKILL.md)** | Anytime | Compose `pack.yaml` mixins (`catalog.json`, `extends: ["physgate://..."]`) from [`atmosphere/atmospheric-physics`](./skills/physgate-packs/domain-packs/atmosphere/atmospheric-physics.pack.md), [`geoscience-data/scientific-data-pipeline`](./skills/physgate-packs/domain-packs/geoscience-data/scientific-data-pipeline.pack.md), [`pde-numerics/pde-verification`](./skills/physgate-packs/domain-packs/pde-numerics/pde-verification.pack.md), [`quantum-mechanics/quantum-mechanics`](./skills/physgate-packs/domain-packs/quantum-mechanics/quantum-mechanics.pack.md), [`classical-mechanics/symplectic-dynamics`](./skills/physgate-packs/domain-packs/classical-mechanics/symplectic-dynamics.pack.md), [`sciml/surrogate-ml`](./skills/physgate-packs/domain-packs/sciml/surrogate-ml.pack.md), or [`general/equation-xray`](./skills/physgate-packs/domain-packs/general/equation-xray.pack.md), or distill new packs ([`CONTRIBUTING.md`](./CONTRIBUTING.md)). | `physics.yaml` rules, **`EQUATION_CHECK.md`**, or `.pack.md`/`pack.yaml` |

---

## Empirical Evaluation — PhysGate-Bench v1 Pilot (300 Trials)

We evaluated **5 pre-registered conditions** across **10 real-world scientific computing tasks** (8 silent bugs mined from `MetPy`, `xclim`, `xESMF`, `xarray`, and `SciPy` + 2 PDE/symplectic tasks, `300` isolated trials across `gemini:flash_lite` & `gemini:flash`, `60` paired runs/condition). Anyone can verify the full scorecard offline with **zero API keys** ([`PILOT_V1_REPORT.md`](./benchmark/results/PILOT_V1_REPORT.md)):

```bash
python3 benchmark/grader.py --replay benchmark/results/pilot_v1_300trials_replay.tar.gz
```

| Condition | Description | **SER (Silent Error Rate)** ↓ | **Pass@1** ↑ | **$\text{pass}^3$** ↑ | Crash ↓ | **Median Time** ↓ |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **C0** | Bare scientist prompt | **21.7%** (`13/60`) | 76.7% | 70.0% | 1.7% | 91.9s |
| **C1** | Matched-length generic checklist (Placebo) | **15.0%** (`9/60`) | 85.0% | 80.0% | 0.0% | 99.3s |
| **C2** | Unreviewed LLM Self-Spec + PhysGate | **21.7%** (`13/60`) | 78.3% | 65.0% | 0.0% | 154.2s |
| **C3a** | Human-reviewed 1-page `physics.yaml` (prose only) | **1.7%** (`1/60`) | 96.7% | 95.0% | 1.7% | 72.3s |
| **C3b** | **Same `physics.yaml` + PhysGate (locked tests + canary + AST)** | **3.3%** (`2/60`) | **96.7%** | **95.0%** | **0.0%** | **55.0s** (`40%` faster vs C0) |

- **Key Findings & Transparent Limitations**: (1) **`C3b` cut silent errors from `21.7% -> 3.3%` while running `40%` faster than bare `C0`** (`55.0s` vs `91.9s`, `0%` crashes). (2) **Unreviewed LLM Self-Spec (`C2`) gave zero SER reduction** (`21.7% == C0`, `2.8×` slower), proving human review of `physics.yaml` is essential. (3) **Honest `C3b` vs `C3a` tie on short single-function (~80 LOC) tasks**: `C3a` and `C3b` tied at `96.7%` Pass@1 (`C3b` was `24%` faster with `0%` crashes, while `C3b`'s 2 misses reflected an under-constrained CIN check in `A04`); retrospective replay also fixed two P0 false-positive bugs (one-sided `min_order` convergence + spec-scoped `allow_float32`).
- **PhysGate-Bench v2 (`24` Verified Tasks, Pre-Registered)**: Expands to multi-file 3-module pipelines (Track D), stale-cache canary & brownfield regression tracks (Track E), quantitative stochastic/metamorphic tracks (Track F), and `4` clean negative controls (`0.0%` FPR), paired with **Miller (2024) task-clustered permutation & bootstrap inference** in `benchmark/grader.py` (`24/24` `--self-test` PASS; see [`PREREGISTRATION_V2.md`](./benchmark/PREREGISTRATION_V2.md)).

---

## Cross-Disciplinary Worked Examples (All 8 with `physics.yaml`)

Every example below ships a schema-validated `physics.yaml` and runs out of the box (`physgate test --project examples/<slug>`); CI also replays **18 live physics mutants** and `benchmark/grader.py --self-test` (`24/24` tasks; for an interactive 24-trap educational demo across 6 fields — not an LLM benchmark — run `python3 examples/trap_catalog_demo.py`):

| Example | Physics or Data Problem | Classic Silent AI Bug (`exit 0`) | PhysGate Verified Result | Artifacts |
| :--- | :--- | :--- | :--- | :--- |
| **Kepler Symplectic** | 2D eccentric orbit ($e=0.6$, 20 orbits) | Explicit Euler spirals outward (`+84.1%` energy blow-up) | Velocity-Verlet bounded `0.029%`, $L_z$ to `1.6e-14`, `det(M)=1` | [`physics.yaml`](./examples/kepler-symplectic/physics.yaml) · [`AUDIT`](./examples/kepler-symplectic/physgate/kepler-symplectic/AUDIT_REPORT.md) |
| **Quantum 1D TDSE** | Schrödinger propagator & stretched box | Euler explodes $\|\psi\|^2 > 10\times$; FFT misses $2\pi$ (`39.5x` off) | Unitary CN $\|\psi\|^2 = 1.000000000000$, Hermitian $H=H^T$ | [`physics.yaml`](./examples/quantum-1d/physics.yaml) · [`AUDIT`](./examples/quantum-1d/physgate/quantum-1d/AUDIT_REPORT.md) |
| **Grey-Slab Atmosphere** | Radiative balance + COESA 1976 + Coriolis | $\omega = +\rho gw$ sign flip, $q$ vs $r_v$, $\Gamma\to 0$ cancellation | COESA $\le 0.01\%$, CN Coriolis exact KE, Mars $T_e$ validated | [`physics.yaml`](./examples/grey-slab/physics.yaml) · [`AUDIT`](./examples/grey-slab/physgate/grey-slab/AUDIT_REPORT.md) |
| **1D Heat Diffusion** | Crank–Nicolson stiff PDE ($r=50$) | Explicit Euler explodes at $r=50$; loose tolerance hides bugs | 3-grid MMS $p_{L_2}=2.001$, Roache GCI `1.247x`, res `1.78e-15` | [`physics.yaml`](./examples/heat-1d-mms/physics.yaml) · [`AUDIT`](./examples/heat-1d-mms/physgate/heat-1d-mms/AUDIT_REPORT.md) |
| **1D Advection Shock** | Periodic upwind & Lax–Wendroff | CFL $|\nu|=1.05$ blow-up; Lax–Wendroff Gibbs `[-0.20, 1.20]` | Sharp $|\nu|\le 1$ barrier, Godunov TVD monotone, mass `1e-13` | [`physics.yaml`](./examples/advection-1d/physics.yaml) · [`AUDIT`](./examples/advection-1d/physgate/advection-1d/AUDIT_REPORT.md) |
| **2D Nonlinear Poisson** | $-\nabla^2 u + \beta u^3 = S$ Newton solver | Wrong Jacobian breaks quadratic convergence; residual pollution | Exact Jacobian `1.02e-12`, 2D MMS $p_{L_2}=2.0004$, GCI `1.248x` | [`physics.yaml`](./examples/poisson-2d-nl/physics.yaml) · [`AUDIT`](./examples/poisson-2d-nl/physgate/poisson-2d-nl/AUDIT_REPORT.md) |
| **Geoscience Data** | Pole-safe spherical area, PET & ERA5 metrics | `day<=30` drops Jul 31 storm (`-65%`); NaN zero-fill; ERA5 descending lat | Live `extends:` pack + `check_expr`, $R^2$ scaling, metamorphic ERA5/linearity & canary | [`physics.yaml`](./examples/geoscience-data/physics.yaml) · [`climate_metrics.py`](./examples/geoscience-data/src/climate_metrics.py) |
| **SciML Surrogate** | 1D spectral heat surrogate vs CN baseline & split conformal UQ | Weak Euler baseline illusion (McGreivy & Hakim 2024); OOD residual & uncalibrated UQ | Locked CN baseline `<=1e-3`, OOD FD residual, scaling/reflection equivariance, 90% conformal coverage, **`8/8` semantic mutants killed** | [`physics.yaml`](./examples/sciml-surrogate/physics.yaml) · [`heat_surrogate.py`](./examples/sciml-surrogate/src/heat_surrogate.py) |

<details>
<summary><b>Full V&amp;V Audit Metrics &amp; CI Enforcement Details (8 Examples · 18 Live Mutants · Bench v2 24-Task Self-Test)</b></summary>

- **Live CI Enforcement**: `physgate lock physics.yaml` atomically validates, compiles all 6 sections + `extends:` + `custom_tests` (for single-module Python, multi-module `target.modules`, or polyglot CLI `target.command`), and locks (`--solver-absent` or `--baseline`, persisted in `lock_provenance.json`) with AST `# physgate-tier:` ceilings (including `stochastic`); `physgate test --canary <solver>` catches stale-cache tests; `physgate mutate --semantic` scores domain physics mutations; `physgate audit-solver` / `--format sarif` / `action.yml` / `.pre-commit-hooks.yaml` / `physgate mcp` integrate across editors & GitHub PRs; `physgate bundle` & `replay` archive SHA-256 bundles; `packs --validate` runs OS-sandboxed checks; CI runs `benchmark/grader.py --self-test` (`24/24`).
- **Worked-Example Deep Metrics**: `grey-slab` (`EQUATION_CHECK.md` verified via `verify-xray`, Earth $\varepsilon_{\text{eff}}=0.77$ forcing `+1.103 K`, Mars `209.83 K`, COESA `<=0.01%` vs `0.242%` const-$g$); `heat-1d-mms` ($p_x\approx 2.00$, $p_t\approx 2.00$, $p_{L_2}=2.001$, GCI `1.247x`); `advection-1d` ($p_{\text{upw}}=0.978$, $p_{\text{lw}}=2.001$, GCI `1.261x`); `quantum-1d` (stretched-grid FV $E_1$ rel err `7.3e-6`, Ehrenfest `1e-12`); `poisson-2d-nl` (anisotropic `17x25` quadratic Newton, residual separated `>10^8x`); `kepler-symplectic` (5-orbit reversal `7.5e-13`, `2.3e-12`, GCI `1.246x`); `geoscience-data` (`extends:` mixin, `cell_area` `check_expr`, $R^2$ `dimensional_scaling`, `metamorphic` ERA5 flip & 3.5× scaling, exact $4\pi R^2$, $0.25^\circ$ `cos(lat)` to `6.2e-7`, NaN PET, 31-day storm guard); `sciml-surrogate` (`extends: physgate://sciml/surrogate-ml@v1`, `23/23` tests + canary killed, `8/8` semantic mutants killed, OOD CN baseline & FD residual `<= 1e-3`, scaling/reflection equivariance `<= 1e-12`, 90% split conformal coverage + `seed_check`).
- **Interactive Educational Trap Catalog** (`python3 examples/trap_catalog_demo.py`, illustrative only — not an LLM benchmark): 24 paired buggy-vs-verified domain traps across Geoscience Data, Atmosphere, PDE & Numerics, Symplectic Mechanics, Quantum Mechanics, and Fluids & Thermo.

</details>

---

## Protocol Blueprint (`physics.yaml` Default Path + `--strict` 7-Stage Publication Mode)

<p align="center">
  <img src="./assets/protocol_flowchart.svg" width="100%" alt="PhysGate v0.11.0 physics.yaml Default & --strict 7-Stage Protocol Blueprint" />
</p>

---

## A Note to Readers

PhysGate was built for researchers and students who already know their physics or data pipeline and want AI to speed up scientific coding **without** quietly breaking the science:

1. **Start light with `physics.yaml`, scale up to `--strict` audits for publication**: Put your 6 core physical/data rules into one 1-page `physics.yaml`, run `physgate lock physics.yaml` + `test --canary` for daily guardrails (or `--baseline` on existing code), and invoke `/physgate-audit` + `bundle`/`replay` before submitting a paper.
2. **Grow an AI that truly learns your field over time**: PhysGate **never** silently records casual chat or carries stale assumptions across papers. As you manually distill verified pitfalls into `/physgate-packs` (like [`geoscience-data/scientific-data-pipeline`](./skills/physgate-packs/domain-packs/geoscience-data/scientific-data-pipeline.pack.md)), your AI learns only the real physics you personally approved.
3. **Your own eyes (and CI) are still the final gate**: Audit `physics.yaml` / `tests/test_physics.py` before locking SHA-256, run PhysGate checks in CI for adversarial isolation ([`SECURITY.md`](./SECURITY.md)), and never skip **`STOP GATE 5`** on high-stakes publication solvers.
4. **Zero extra paid subscriptions for Multi-Family audits**: Pair your main assistant with **DeepSeek**, **MiniMax**, **Qwen** (via `cc-switch`), or **OpenCode's free models** (`opencode/*-free`), and open a PR ([`CONTRIBUTING.md`](./CONTRIBUTING.md)) to share domain packs or benchmark tasks from your field.

---

**Citation**: Cite PhysGate in academic work via [`CITATION.cff`](./CITATION.cff) (GitHub *"Cite this repository"* · Zenodo metadata in [`.zenodo.json`](./.zenodo.json)). **Inspired by** *AlphaCodium* · [`mattpocock/skills`](https://github.com/mattpocock/skills) · [`ARIS`](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep). Released under the [MIT License](./LICENSE).
