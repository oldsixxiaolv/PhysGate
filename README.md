# PhysGate — Turn AI into a Physicist

<div align="center">

<img src="./assets/hero_banner.svg" width="100%" alt="PhysGate — Turn AI into a Physicist" />

<br/>

[![CI](https://github.com/oldsixxiaolv/PhysGate/actions/workflows/ci.yml/badge.svg)](https://github.com/oldsixxiaolv/PhysGate/actions/workflows/ci.yml)
[![Version: v0.10.1](https://img.shields.io/badge/Version-v0.10.1-22C55E?style=flat-square&labelColor=0F172A)](./.claude-plugin/plugin.json)
[![License: MIT](https://img.shields.io/badge/License-MIT-0EA5E9?style=flat-square&labelColor=0F172A)](./LICENSE)
[![CLI & Desktop: /physgate-*](https://img.shields.io/badge/CLI%20%26%20Desktop-%2Fphysgate--*-F59E0B?style=flat-square&labelColor=0F172A)](./skills/physgate-build/SKILL.md)

**English** · [简体中文](./README_CN.md)

</div>

**PhysGate** is an **OpenAPI-style executable physics standard & verification toolkit** for **CLI and Desktop AI agents** (Antigravity, Claude Code, Codex). Describe your domain's physical laws in one 6-section `physics.yaml` (or let AI interview you), compile it into SHA-256-locked redline tests **before** AI writes solver code, verify live execution with anti-stale-cache canary checks, and optionally run an independent examiner + reproducible replay bundle.

---

## 12-Second Story

<div align="center">
  <img src="./assets/physgate_story.gif" width="100%" alt="PhysGate 12-Second Animated Story" />
</div>

---

## Why PhysGate? Real Silent AI Bugs Caught Live

Ordinary AI rarely crashes—it exits with **code `0`** while quietly violating physics or dropping data. Every plot below is generated directly from real solvers and data pipelines in this repo:

<p align="center">
  <img src="./assets/examples_showcase.svg" width="100%" alt="Ordinary AI Silent Bugs (Exit 0) vs PhysGate Verified Physics and Data" />
</p>

1. **"Runs Fine, Physics Is Wrong"**: Ordinary AI picks Explicit Euler (planet drifts `+84.1%` out of orbit; quantum norm explodes `>10x`), flips hydrostatic signs, or writes `day <= 30` (silently dropping July 31 extreme storm peaks!).
2. **Stale Caches & Post-Hoc Tests**: Tests written *after* buggy code copy the bug, and tests reading old `.csv`/`.npy`/`.nc` outputs stay green even after you break `src/solver.py`.
3. **One Executable Standard (`physics.yaml`)**: Fill 6 cross-disciplinary sections in 10 minutes → PhysGate both tells AI your physics **and** compiles those rules into automatic redline checks that reject bad code on the spot.

---

## The 1-Page Physics Standard (`physics.yaml`) — 3-Step Fast Path

Just as OpenAPI lets any AI call an API without guessing fields, **`physics.yaml` v1** gives any researcher 6 fixed sections (`quantities`, `conventions`, `validity`, `invariants`, `limits`, `numerics`) that compile straight into executable `pytest` redlines:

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
./physgate spec-init physics.yaml --template physics          # 1. Scaffold physics or geoscience-data contract
./physgate spec-validate physics.yaml && ./physgate spec-compile physics.yaml --out tests/test_physics.py
./physgate test --canary src/kepler_symplectic.py --project examples/kepler-symplectic   # 3. Live + anti-stale-cache check!
```

---

## Quick Install

```bash
npx skills@latest add oldsixxiaolv/PhysGate -g -a claude-code -a antigravity -a codex -y
```

> Requires **Python 3** (`pip install pytest numpy`; run `./physgate doctor` for health checks, `./physgate demo` for a 2-second walkthrough, or `python3 evals/physics_benchmark.py` for the 24-case silent-bug benchmark). Verification-weakening bypass flags and `close-gate5` require a non-piped `stdin` TTY check across clients *(PTY-capable agents are gated by Claude `PreToolUse`/`Stop` runtime hooks)*; install as a **Claude Code plugin** (`claude plugin marketplace add oldsixxiaolv/PhysGate && claude plugin install physgate@physgate`) to enable [`hooks/physgate-hooks.json`](./hooks/physgate-hooks.json).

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

Open your **paper folder** and type **`/physgate`** (or **`$physgate`** in Codex). Five commands pop up immediately—pick with **`↑`/`↓` + `Enter`**. Use the **3-step default path** (`physics.yaml` → lock/compile → `test --canary`) for daily work, and run `/physgate-audit` + `./physgate bundle` / `./physgate replay` for publication-grade deep audits. Working on unpublished data? Set `Confidential` once in `/physgate-init` or add **`c`** (e.g., `/physgate-build c`) for **Confidential Mode** ([`/physgate-audit`](./skills/physgate-audit/SKILL.md)).

<p align="center">
  <img src="./assets/mascot_workflow.svg" width="100%" alt="PhysGate 5 Instant Commands Cheat Sheet" />
</p>

| Command | Stop Gates | What You Do | Output |
| :--- | :---: | :--- | :--- |
| **[`/physgate-init`](./skills/physgate-init/SKILL.md)** | Setup | Pick language (`中文`/`English`), beginner guide or skip, and Open/Confidential default; writes quiet-focus workspace guardrails into `AGENTS.md` / `CLAUDE.md` / `GEMINI.md` and manages isolated tasks (`gate.py status`). | Workspace guardrails + `.physgate_local/paper.json` |
| **[`/physgate-design`](./skills/physgate-design/SKILL.md)** | `STOP GATE 1 & 2` | Create/pick an isolated small task (`physgate/<task>/`), then answer plain + technical Socratic questions on units, signs, BCs, and data conventions (**zero code**). | **`DESIGN.md`** *(or **`physics.yaml`**)* |
| **[`/physgate-build`](./skills/physgate-build/SKILL.md)** | `STOP GATE 3a / 3b` | Compile or audit `tests/test_physics.py`, lock its SHA-256 (`--solver-absent`) **before** AI codes the solver, and run `./physgate test --canary <solver>` to prevent stale-cache false greens. | **`SPEC.md`** + locked tests + **Solver** |
| **[`/physgate-audit`](./skills/physgate-audit/SKILL.md)** | `STOP GATE 4 / 5` | Run a zero-context Blank Examiner (never the solver writer) + optional Multi-Family blind solvers, archive a portable replay bundle (`./physgate bundle` / `replay`), and sign off after reading code equations. | **`AUDIT_REPORT.md`** + replay bundle |
| **[`/physgate-packs`](./skills/physgate-packs/SKILL.md)** | Anytime | Run [`atmosphere/atmospheric-physics`](./skills/physgate-packs/domain-packs/atmosphere/atmospheric-physics.pack.md), [`geoscience-data/scientific-data-pipeline`](./skills/physgate-packs/domain-packs/geoscience-data/scientific-data-pipeline.pack.md), [`pde-numerics/pde-verification`](./skills/physgate-packs/domain-packs/pde-numerics/pde-verification.pack.md), [`quantum-mechanics/quantum-mechanics`](./skills/physgate-packs/domain-packs/quantum-mechanics/quantum-mechanics.pack.md), [`classical-mechanics/symplectic-dynamics`](./skills/physgate-packs/domain-packs/classical-mechanics/symplectic-dynamics.pack.md), or [`general/equation-xray`](./skills/physgate-packs/domain-packs/general/equation-xray.pack.md), or distill verified pitfalls into a local/PR `.pack.md` ([`CONTRIBUTING.md`](./CONTRIBUTING.md)). | **`EQUATION_CHECK.md`** or portable `.pack.md` |

---

## Cross-Disciplinary Worked Examples & 24-Case Benchmark

Every example below runs out of the box on a fresh clone (`./physgate test --project examples/<slug>`) and replays **18 live physics mutants** in CI; run `python3 evals/physics_benchmark.py` to execute the **24-case silent-bug benchmark (`24/24` caught, `0` false positives)** across 6 disciplines:

| Example / Pack | Physics or Data Problem | Classic Silent AI Bug (`exit 0`) | PhysGate Verified Result | Artifacts |
| :--- | :--- | :--- | :--- | :--- |
| **Kepler Symplectic** | 2D eccentric orbit ($e=0.6$, 20 orbits) | Explicit Euler spirals outward (`+84.1%` energy blow-up) | Velocity-Verlet bounded `0.029%`, $L_z$ to `1.6e-14`, `det(M)=1` | [`physics.yaml`](./examples/kepler-symplectic/physics.yaml) · [`AUDIT`](./examples/kepler-symplectic/physgate/kepler-symplectic/AUDIT_REPORT.md) |
| **Quantum 1D TDSE** | Schrödinger propagator & stretched box | Euler explodes $\|\psi\|^2 > 10\times$; FFT misses $2\pi$ (`39.5x` off) | Unitary CN $\|\psi\|^2 = 1.000000000000$, Hermitian $H=H^T$ | [`AUDIT`](./examples/quantum-1d/physgate/quantum-1d/AUDIT_REPORT.md) |
| **Grey-Slab Atmosphere** | Radiative balance + COESA 1976 + Coriolis | $\omega = +\rho gw$ sign flip, $q$ vs $r_v$, $\Gamma\to 0$ cancellation | COESA $\le 0.01\%$, CN Coriolis exact KE, Mars $T_e$ validated | [`physics.yaml`](./examples/grey-slab/physics.yaml) · [`AUDIT`](./examples/grey-slab/physgate/grey-slab/AUDIT_REPORT.md) |
| **1D Heat Diffusion** | Crank–Nicolson stiff PDE ($r=50$) | Explicit Euler explodes at $r=50$; loose tolerance hides bugs | 3-grid MMS $p_{L_2}=2.001$, Roache GCI `1.247x`, res `1.78e-15` | [`AUDIT`](./examples/heat-1d-mms/physgate/heat-1d-mms/AUDIT_REPORT.md) |
| **1D Advection Shock** | Periodic upwind & Lax–Wendroff | CFL $|\nu|=1.05$ blow-up; Lax–Wendroff Gibbs `[-0.20, 1.20]` | Sharp $|\nu|\le 1$ barrier, Godunov TVD monotone, mass `1e-13` | [`AUDIT`](./examples/advection-1d/physgate/advection-1d/AUDIT_REPORT.md) |
| **2D Nonlinear Poisson** | $-\nabla^2 u + \beta u^3 = S$ Newton solver | Wrong Jacobian breaks quadratic convergence; residual pollution | Exact Jacobian `1.02e-12`, 2D MMS $p_{L_2}=2.0004$, GCI `1.248x` | [`AUDIT`](./examples/poisson-2d-nl/physgate/poisson-2d-nl/AUDIT_REPORT.md) |
| **Geoscience Data Pack** | Gridded ERA5 / extreme rainfall pipelines | `day<=30` drops Jul 31 storm (`-65%`); missing `cos(lat)` / `_FillValue` | 31-day calendar, `cos(lat)` exact $\pi/4$, `NaN` & canary guards | [`scientific-data-pipeline.pack.md`](./skills/physgate-packs/domain-packs/geoscience-data/scientific-data-pipeline.pack.md) |

<details>
<summary><b>Full V&amp;V Audit Metrics &amp; CI Enforcement Details (6 Examples · 18 Live Mutants · 24-Case Benchmark)</b></summary>

- **Live CI Enforcement**: `./physgate lock` enforces `--solver-absent` (persisted in `lock_provenance.json`), AST `# physgate-tier:` ceilings, and loop-driven `pde` `log(e1/e2)` checks; `./physgate test --canary <solver>` injects a live `NaN` saboteur in a temp copy to catch stale-cache tests; `./physgate audit-solver` scans Python/Fortran/C/Julia solvers; `./physgate bundle` & `./physgate replay` archive and re-verify self-contained SHA-256 audit bundles; `packs --validate` enforces semantic stage headings + AST-allowlisted OS-sandboxed equation self-checks (fail-closed without `bwrap`/`sandbox-exec`).
- **Worked-Example Deep Metrics**: `grey-slab` (`EQUATION_CHECK.md` verified via `verify-xray`, Earth $\varepsilon_{\text{eff}}=0.77$ forcing `+1.103 K`, Mars `209.83 K`, COESA `<=0.01%` vs `0.242%` const-$g$); `heat-1d-mms` ($p_x\approx 2.00$, $p_t\approx 2.00$, $p_{L_2}=2.001$, GCI `1.247x`, ASTM E230 synthetic budget); `advection-1d` ($p_{\text{upw}}=0.978$, $p_{\text{lw}}=2.001$, GCI `1.261x`); `quantum-1d` (stretched-grid FV $E_1$ rel err `7.3e-6`, Ehrenfest `1e-12`); `poisson-2d-nl` (anisotropic `17x25` quadratic Newton, residual separated `>10^8x`); `kepler-symplectic` (5-orbit reversal `7.5e-13`, `2.3e-12`, GCI `1.246x`). All 6 include 3 CI-replayed mutant kills and a 256-bit `Closure-Digest`.
- **24-Case Benchmark Breakdown** (`python3 evals/physics_benchmark.py`): `4/4` Geoscience Data, `4/4` Atmosphere, `4/4` PDE & Numerics, `4/4` Symplectic Mechanics, `4/4` Quantum Mechanics, `4/4` Fluids & Thermo (`24/24` caught, `0` false positives).

</details>

---

## Protocol Blueprint (7 Stages · 5 Gate Checkpoints / 6 Pause Turns)

<p align="center">
  <img src="./assets/protocol_flowchart.svg" width="100%" alt="PhysGate v0.10.1 7-Stage Protocol & 5 Gate Checkpoints (6 Pause Turns)" />
</p>

---

## A Note to Readers

PhysGate was built for researchers and students who already know their physics or data pipeline and want AI to speed up scientific coding **without** quietly breaking the science:

1. **Start light with `physics.yaml`, scale up to 5-gate audits for publication**: Put your 6 core physical/data rules into one 1-page `physics.yaml`, run `spec-compile` + `test --canary` for instant daily guardrails, and invoke `/physgate-audit` + `bundle`/`replay` before submitting a paper.
2. **Grow an AI that truly learns your field over time**: PhysGate **never** silently records casual chat or carries stale assumptions across papers. As you manually distill verified pitfalls into `/physgate-packs` (like [`geoscience-data/scientific-data-pipeline`](./skills/physgate-packs/domain-packs/geoscience-data/scientific-data-pipeline.pack.md)), your AI learns only the real physics you personally approved.
3. **Your own eyes are still the final gate**: Audit `physics.yaml` / `tests/test_physics.py` before locking SHA-256 (keep 1–2 private holdout tests in `.physgate_local/holdout/`), and never skip **`STOP GATE 5`** on high-stakes solvers.
4. **Zero extra paid subscriptions for Multi-Family audits**: Pair your main assistant with **DeepSeek**, **MiniMax**, **Qwen** (via `cc-switch`), or **OpenCode's free models** (`opencode/*-free`), and open a PR ([`CONTRIBUTING.md`](./CONTRIBUTING.md)) to share domain packs or benchmark traps from your field.

---

**Inspired by** *AlphaCodium* · [`mattpocock/skills`](https://github.com/mattpocock/skills) · [`ARIS`](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep). Released under the [MIT License](./LICENSE).
