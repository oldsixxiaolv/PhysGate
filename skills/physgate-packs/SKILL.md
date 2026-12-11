---
name: physgate-packs
description: "Domain & Topic Packs: run 5 built-in packs (Atmosphere, PDE, Quantum, Symplectic, Equation X-Ray) or create local/PR physics packs. Manual command only."
disable-model-invocation: true
argument-hint: "[optional: run|create] [pack name or target file]"
---

# `/physgate-packs` — Domain & Topic Packs

**Goal**: Run shipped or local `.pack.md` verification/constraint packs, or distill recurring pitfalls in your physics subfield into a **100% portable, self-contained** `.pack.md` saved privately on your machine or submitted via GitHub PR.

- **Manual-Only & `$GATE` Resolution (CWD-Safe)**: Run only when explicitly invoked (`/physgate-packs` or `/physgate:physgate-packs`). Capture `PAPER="$PWD"` and resolve `GATE` to the installed sibling `physgate-build/scripts/gate.py` (`${CLAUDE_SKILL_DIR}/../physgate-build/scripts/gate.py` on Claude, or catalog path elsewhere; `py -3` on Windows if needed). Always pass `--project "$PAPER"`; refuse to proceed if `"$GATE"` is missing.

## 1. Shipped Packs & Automatic Discovery
Run `python3 "$GATE" packs --project "$PAPER"` (supports optional `--topic <topic>` and `--query <kw>` filters) to list deduplicated `.pack.md` packs across:
1. **Project-Private** (`<project_root>/.physgate_local/domain_packs/<topic>/<slug>.pack.md`)
2. **User-Local Library** (clean `$HOME` — macOS `~/Library/Application Support/PhysGate/domain-packs/`, Linux `${XDG_DATA_HOME:-~/.local/share}/physgate/domain-packs/`, Windows `%APPDATA%\PhysGate\domain-packs\`, override via `${PHYSGATE_PACKS_DIR}`)
3. **Bundled Packs** (`./domain-packs/` — zero empty placeholder folders):
   - [`atmosphere/atmospheric-physics.pack.md`](./domain-packs/atmosphere/atmospheric-physics.pack.md) (`constraint-pack`) — Atmospheric psychrometrics ($r_v$ vs. $q$, pressure $p$), hydrostatic scale-height & column energetics, 3D/$f$-plane Coriolis & $\omega$ sign, radiative slab limits, and log-wind roughness bounds.
   - [`pde-numerics/pde-verification.pack.md`](./domain-packs/pde-numerics/pde-verification.pack.md) (`constraint-pack`) — PhysGate Verification Tolerance Policy, MMS 3-grid convergence + ASME GCI ($p_{L_2}, p_{L_\infty}, p_{\text{bnd}}$), algebraic vs. discretization residual budgets, explicit-vs-implicit stiffness, `expm1`/`log1p` cancellation, `float64` broadcasting, and deterministic `default_rng`.
   - [`quantum-mechanics/quantum-mechanics.pack.md`](./domain-packs/quantum-mechanics/quantum-mechanics.pack.md) (`constraint-pack`) — Wavefunction continuum norm ($\Delta x$), Hamiltonian Hermiticity, unitary time evolution, 1D box & harmonic-oscillator spectra, and FFT $2\pi$ / `eigh` traps.
   - [`classical-mechanics/symplectic-dynamics.pack.md`](./domain-packs/classical-mechanics/symplectic-dynamics.pack.md) (`constraint-pack`) — Symplectic phase-space volume ($\det J = 1$), Velocity-Verlet vs. Explicit Euler energy bounds, exact central-force angular momentum $L_z$, and forward-backward time-reversibility.
   - [`general/equation-xray.pack.md`](./domain-packs/general/equation-xray.pack.md) (`utility`) — Prompt-blind Code-to-Equation Reverse X-Ray writing `EQUATION_CHECK.md`.

## 2. Two Actions (Clickable UI Card or Numbered Choice — Zero TTY Prompts)
1. **`[1] Run or Attach an Existing Pack`**:
   - Show discovered packs from `gate.py packs` (with `topic` and `keywords`).
   - For `kind: "utility"` (e.g., `general/equation-xray.pack.md`), check Confidential Mode (`paper.json` or `c` flag — enforcing pre-read clearance BEFORE opening legacy code!), then `Read` the pack at `path` and execute it directly.
   - For `kind: "constraint-pack"` (e.g., `atmosphere/atmospheric-physics.pack.md`), `Read` it and ask whether to continue with `/physgate-design`, `/physgate-build`, or `/physgate-audit`.
2. **`[2] Generate a New Pack From Recurring Subfield Pitfalls`**:
   - **Step P1 (`🛑 GATE P1` — End Turn)**: Ask 2–4 open questions capturing kebab-case `<topic>/<slug>`, silent AI failure modes, analytical/MMS limits, conservation laws, and library traps—or, **when explicitly requested by the researcher**, distill general domain-level pitfalls from an already-approved `DESIGN.md` / `AUDIT_REPORT.md` in the current paper (stripping paper-specific units, datasets, and private paths; never auto-extracted silently).
   - **Step P2 (`🛑 GATE P2` — End Turn)**: Draft a **100% self-contained** `.pack.md` (zero `../` relative links, zero `/Users/` or personal paths, solver-invoking example tests with error-budget comments) and ask the researcher to audit every formula.
   - **Step P3 (`🛑 GATE P3` — End Turn, Then Save)**: Ask where to save: **`[1]` Keep Privately** (`user_packs_dir` from `gate.py packs` or `.physgate_local/domain_packs/`) OR **`[2]` Save to Repo for PR** (`skills/physgate-packs/domain-packs/<topic>/<slug>.pack.md`). Only after confirmation, write the file and run `python3 "$GATE" packs --validate <saved_path>` confirming `status: "ok"`.

```markdown
---
topic: "<kebab-case-subfield>"
slug: "<kebab-case-pack-name>"
kind: "<constraint-pack | utility>"
title: "<Concise Pack Title>"
summary: "<1-sentence trigger summary>"
keywords: ["<kw1>", "<kw2>"]
author: "<github-handle or local-private>"
---
# Domain Physics Pack: <Title>
# For kind: "constraint-pack" (5 sections):
## 1. Scope & Recurring AI Failure Modes
## 2. Must-Ask Socratic Questions for `/physgate-design` (`Technical` + `Plain-Language`)
## 3. Candidate Physical Conditions for `/physgate-build` (Bounds, Conservation, Analytical Limits, MMS / Grid Convergence, Nudge Signs + solver-invoking `def test_...()` with error budget)
## 4. Must-Probe Tricky Regimes & Mutations for `/physgate-audit` (Blank Examiner)
## 5. External Library & Discretization Gotchas for Stage 7 (`🛑 STOP GATE 5`)
# (For kind: "utility", use: ## 1. Scope & Typical Silent AI Bugs | ## 2. Prompt-Blind Execution Protocol)
```
