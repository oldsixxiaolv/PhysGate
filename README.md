# PhysGate — Turn AI into a Physicist

<div align="center">

<img src="./assets/hero_banner.svg" width="100%" alt="PhysGate — Turn AI into a Physicist" />

<br/>

[![CI](https://github.com/oldsixxiaolv/PhysGate/actions/workflows/ci.yml/badge.svg)](https://github.com/oldsixxiaolv/PhysGate/actions/workflows/ci.yml)
[![Version: v0.10.0](https://img.shields.io/badge/Version-v0.10.0-22C55E?style=flat-square&labelColor=0F172A)](./.claude-plugin/plugin.json)
[![License: MIT](https://img.shields.io/badge/License-MIT-0EA5E9?style=flat-square&labelColor=0F172A)](./LICENSE)
[![CLI & Desktop: /physgate-*](https://img.shields.io/badge/CLI%20%26%20Desktop-%2Fphysgate--*-F59E0B?style=flat-square&labelColor=0F172A)](./skills/physgate-build/SKILL.md)

**English** · [简体中文](./README_CN.md)

</div>

**PhysGate** is a manual-only scientific computing toolkit for **CLI and Desktop apps** (Antigravity, Claude Code, Codex). It keeps **you** in charge of every physical assumption, locks your physics tests with SHA-256 **before** AI writes solver code, audits results with an independent examiner, and closes only after you read the real equations in the code.

---

## 12-Second Story

<div align="center">
  <img src="./assets/physgate_story.gif" width="100%" alt="PhysGate 12-Second Animated Story" />
</div>

---

## Why PhysGate?

1. **"Runs Fine, Physics Is Wrong"**: Ordinary AI silently guesses boundary fluxes, sign conventions, coordinate weights ($r$, $r^2\sin\theta$), or units just to output code fast.
2. **Tests Written After Buggy Code**: When AI writes tests *after* the solver—or when tests aren't read line by line—they simply copy the solver's own sign or factor bugs.
3. **Self-Grading Reviews**: Letting the solver-writer invent its own test cases or summarize its own review invites blind spots and confirmation bias.

---

## Quick Install

```bash
npx skills@latest add oldsixxiaolv/PhysGate -g -a claude-code -a antigravity -a codex -y
```

> Requires **Python 3** (`pip install pytest numpy`; run `./physgate doctor` for health checks or `./physgate demo` for a 2-second walkthrough). Verification-weakening bypass flags and `close-gate5` require a non-piped `stdin` TTY check across clients *(note: PTY-capable agents are gated by Claude `PreToolUse`/`Stop` runtime hooks, not `isatty()` alone)*; install as a **Claude Code plugin** (`claude plugin marketplace add oldsixxiaolv/PhysGate && claude plugin install physgate@physgate`) to enable [`hooks/physgate-hooks.json`](./hooks/physgate-hooks.json).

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

Open your **paper folder** and type **`/physgate`** (or **`$physgate`** in Codex). Five commands pop up immediately—pick with **`↑`/`↓` + `Enter`**. Each paper folder is isolated, and inside one paper you can run **many independent small tasks** (`physgate/<task>/`) without overwriting or leaking assumptions between them. Working on unpublished data? Set `Confidential` once in `/physgate-init` or add **`c`** (e.g., `/physgate-build c`) for **Confidential Mode** ([`confidential-mode.md`](./skills/physgate-audit/references/confidential-mode.md)).

<p align="center">
  <img src="./assets/mascot_workflow.svg" width="100%" alt="PhysGate 5 Instant Commands Cheat Sheet" />
</p>

| Command | Stop Gates | What You Do | Output |
| :--- | :---: | :--- | :--- |
| **[`/physgate-init`](./skills/physgate-init/SKILL.md)** | Setup | Pick language (`中文`/`English`), beginner guide or skip, and Open/Confidential default; writes quiet-focus workspace guardrails into `AGENTS.md` / `CLAUDE.md` / `GEMINI.md` instructing agents not to auto-trigger unrelated skills (still usable when explicitly invoked) and manages isolated tasks (`gate.py status`). | `AGENTS.md` / `CLAUDE.md` / `GEMINI.md` guardrails + `.physgate_local/paper.json` |
| **[`/physgate-design`](./skills/physgate-design/SKILL.md)** | `STOP GATE 1 & 2` | Create a new isolated small task (`physgate/<task>/`) or pick an existing task *(shown with live progress)*, then answer plain + technical questions on units, boundary conditions, and models (**zero code**). | **`DESIGN.md`** |
| **[`/physgate-build`](./skills/physgate-build/SKILL.md)** | `STOP GATE 3a / 3b` | Pick your physics checks, write or check `tests/test_physics.py` line by line, and lock its per-task SHA-256 via [`gate.py`](./skills/physgate-build/scripts/gate.py) **before** AI builds the solver. | **`SPEC.md`** + locked **`tests/test_physics.py`** + **Solver** |
| **[`/physgate-audit`](./skills/physgate-audit/SKILL.md)** | `STOP GATE 4 / 5` | Run an independent Blank Examiner (never the solver writer) + optional parallel blind solvers from other AI families, decide after fixes whether to re-audit, and sign off only after reading the equations in code. | **`AUDIT_REPORT.md`** *(+ **`tests/test_adversarial_cases.py`**)* |
| **[`/physgate-packs`](./skills/physgate-packs/SKILL.md)** | Anytime | Run [`atmosphere/atmospheric-physics`](./skills/physgate-packs/domain-packs/atmosphere/atmospheric-physics.pack.md), [`pde-numerics/pde-verification`](./skills/physgate-packs/domain-packs/pde-numerics/pde-verification.pack.md), [`quantum-mechanics/quantum-mechanics`](./skills/physgate-packs/domain-packs/quantum-mechanics/quantum-mechanics.pack.md), [`classical-mechanics/symplectic-dynamics`](./skills/physgate-packs/domain-packs/classical-mechanics/symplectic-dynamics.pack.md), or [`general/equation-xray`](./skills/physgate-packs/domain-packs/general/equation-xray.pack.md), or manually distill verified pitfalls into a local or PR `.pack.md` ([`CONTRIBUTING.md`](./CONTRIBUTING.md)). | **`EQUATION_CHECK.md`** or portable `.pack.md` |

- **Solvers never grade themselves**: By default (`/physgate-audit`), a blank Sub-Agent with zero chat history injects fake bugs and authors tricky test cases. Optionally, enable **Multi-Family Mode** so other AI families solve `SPEC.md` blindly in parallel (`gate.py` blocks them from seeing your solver) while a separate neutral examiner compares them head-to-head. *(Confidential Mode stops at **`STOP GATE 4`** before calling any external AI.)*
- **You decide every rollback**: Nothing loops automatically—if a fix is simple and passes `gate.py verify` + `pytest`, move straight forward; if you want a fresh re-audit or upstream edit, tell PhysGate to roll back.
- **See six real, CI-tested worked examples** *(all runnable directly on a fresh clone via `./physgate test --project examples/<slug>`, which verifies `SPEC.md` SHA-256 automatically; all 18 physics mutants across all 6 examples are replayed live in CI; `./physgate lock` enforces `--solver-absent`, AST `# physgate-tier:` ceilings, and loop-driven `pde` `log(e1/e2)` + data-flow GCI/residual checks; `./physgate audit-solver` scans Python/Fortran/C/Julia solvers for unseeded RNG, `float32`/`f4`, cancellation & bare `solve_ivp`; `audit-import` live-re-runs mutants & mandatory non-trivial staged tricky exams; `packs --validate` runs AST-allowlisted OS-sandboxed equation checks and fails closed without an OS sandbox)*:
  - **Algebraic + COESA 1976 benchmark & 1-layer $u_{\text{val}}$ consistency checks**: [`examples/grey-slab/`](./examples/grey-slab/physgate/grey-slab/AUDIT_REPORT.md) (`DESIGN.md`, `SPEC.md`, locked tests, literal+operator-checked `verify-xray` [`EQUATION_CHECK.md`](./examples/grey-slab/physgate/grey-slab/EQUATION_CHECK.md), Earth-calibrated $\varepsilon_{\text{eff}}=0.77$ — *not zero-tuning* — 1-layer forcing consistency check $+1.103\ \text{K}$ and Mars $T_e = 209.83\ \text{K}$ checked via discriminative $|E|\le u_{\text{val}}$ bars, COESA 1976 benchmark $\le 0.01\%$ geopotential vs. $0.242\%$ constant-$g$, 3 CI-replayed kills, and 256-bit `Closure-Digest`).
  - **1D Parabolic PDE + separated $h$/$\Delta t$ & joint MMS + Roache GCI ($F_s=1.25$)**: [`examples/heat-1d-mms/`](./examples/heat-1d-mms/physgate/heat-1d-mms/AUDIT_REPORT.md) (Crank–Nicolson diffusion with separated spatial $p_x \approx 2.00$ & temporal $p_t \approx 2.00$ plus joint 3-grid $h$-weighted $L_2$ MMS $p_{L_2} \approx 2.001$, exact-solution-free scalar-SRQ & field-$L_2$ Roache GCI calibrated at $1.247\times$ / $1.247\times$, algebraic residual $1.78\times 10^{-15}$, live `explicit-euler` vs. CN $r = 50$ stiffness contrast, 300 K copper eigenmode (`Code-Verif`) + synthetic ASTM E230 $u_{\text{num}}+u_{\text{in}}+u_D$ budget exercise (*not raw lab data*), 3 CI-replayed kills, and 256-bit `Closure-Digest`).
  - **1D Hyperbolic PDE + sharp CFL barrier + non-smooth TVD vs. Gibbs**: [`examples/advection-1d/`](./examples/advection-1d/physgate/advection-1d/AUDIT_REPORT.md) (periodic conservative upwind & Lax–Wendroff with 3-grid MMS $p_{\text{upw}}=0.978$ / $p_{\text{lw}}=2.001$ + Roache GCI $1.261\times$, sharp $|\nu|\le 1$ CFL barrier vs. $|\nu|=1.05$ Nyquist blow-up, mass conservation to $10^{-13}$, non-smooth top-hat Godunov TVD vs. Gibbs $[-0.20, 1.20]$, 3 CI-replayed kills, and 256-bit `Closure-Digest`).
  - **1D Quantum mechanics unitary propagator, Ehrenfest & stretched-grid**: [`examples/quantum-1d/`](./examples/quantum-1d/physgate/quantum-1d/AUDIT_REPORT.md) (CN Schrödinger + `build_box_hamiltonian` 3-grid $p \approx 2.000$ + stretched-grid symmetric finite-volume Hermitian $E_1$ rel err $7.3\times 10^{-6}$, spectral Heisenberg & moving Gaussian Ehrenfest to $10^{-12}$, 100-step CN unitarity, 3 CI-replayed kills, and 256-bit `Closure-Digest`).
  - **2D Nonlinear elliptic PDE + quadratic Newton–Raphson + 2D MMS & Roache GCI**: [`examples/poisson-2d-nl/`](./examples/poisson-2d-nl/physgate/poisson-2d-nl/AUDIT_REPORT.md) ($-\nabla^2 u + \beta u^3 = S$ on $[0,1]^2$ with exact analytical Jacobian, 2D 3-grid $h$-weighted $L_2$ MMS $p_{L_2}=2.0004$ & Roache GCI $1.248\times$, nonlinear Newton residual $\|F\|_\infty = 1.02\times 10^{-12}$ separated $>10^8\times$ from spatial error, anisotropic $17\times 25$ quadratic convergence, 3 CI-replayed kills, and 256-bit `Closure-Digest`).
  - **2D Classical symplectic Kepler integrator + Liouville Jacobian & time-reversibility**: [`examples/kepler-symplectic/`](./examples/kepler-symplectic/physgate/kepler-symplectic/AUDIT_REPORT.md) (Velocity-Verlet on eccentric $e=0.6$ orbit with 3-grid $p_{\text{sol}}=2.005$ & Roache GCI $1.246\times$, 20-orbit energy bound $2.93\times 10^{-4}$ vs. Explicit Euler $0.841$, exact $L_z$ to $1.6\times 10^{-14}$, 5-orbit position reversal $7.5\times 10^{-13}$ / velocity $2.3\times 10^{-12}$, harmonic $\det(M)=1$ & $\omega\Delta t < 2$ barrier, 3 CI-replayed kills, and 256-bit `Closure-Digest`).

---

## Protocol Blueprint (7 Stages · 5 Gate Checkpoints / 6 Pause Turns)

<p align="center">
  <img src="./assets/protocol_flowchart.svg" width="100%" alt="PhysGate v0.10.0 7-Stage Protocol & 5 Gate Checkpoints (6 Pause Turns)" />
</p>

---

## A Note to Readers

PhysGate was built for researchers and students who already know their equations and want AI to speed up scientific coding **without** quietly breaking the physics. A few honest thoughts to get the most out of it:

1. **One paper folder, many isolated small tasks**: Open your paper folder, run `/physgate-init` once to mute unrelated skills from interrupting, and use `/physgate-design` to spin up an isolated `physgate/<task>/` for each readable physics module—keeping your paper's `src/` and `data/` untouched and ensuring sibling tasks never overwrite each other or leak units/assumptions.
2. **Grow an AI that truly learns your field over time**: PhysGate will **never** silently record casual chat or carry stale assumptions across papers. Instead, through long-term work with PhysGate, as you manually distill verified pitfalls, analytical limits, and conventions from your research into your local pack library via `/physgate-packs`, your AI genuinely learns your discipline and ongoing research direction—remembering only the real physics you personally approved.
3. **Your own eyes are still the final gate**: Spend a few minutes auditing `tests/test_physics.py` before locking its SHA-256 (and optionally keep 1–2 unseen edge tests in `.physgate_local/holdout/`). Never skip **`STOP GATE 5`**—reading the saved Equation $\leftrightarrow$ `file:line` map and 7-column library table is what turns "tests passed" into real scientific confidence.
4. **No paid extra subscriptions needed for Multi-Family audits**: Pair your main assistant with **DeepSeek**, **MiniMax**, **Qwen** (via `cc-switch`), or **OpenCode's free models** (`opencode/*-free`) at zero extra cost—and if AI keeps tripping over classic traps in *your* branch of physics, feel free to open a PR ([`CONTRIBUTING.md`](./CONTRIBUTING.md)) so fellow researchers don't hit the same bug twice.

---

**Inspired by** *AlphaCodium* · [`mattpocock/skills`](https://github.com/mattpocock/skills) · [`ARIS`](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep). Released under the [MIT License](./LICENSE).
