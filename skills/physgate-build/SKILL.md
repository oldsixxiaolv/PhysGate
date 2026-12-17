---
name: physgate-build
description: "Task 2: Surface physics conditions, human-lock tests (SHA-256) BEFORE coding -> SPEC.md + Solver (add 'c' for confidential). Manual command only."
disable-model-invocation: true
argument-hint: "[optional: c|confidential] [optional: task-slug] [target solver or DESIGN.md]"
---

# `/physgate-build` — Locked Physics Tests & Solver Build (Stages 3–4)

Capture `PAPER="$PWD"`, resolve `scripts/gate.py`, run `task list` and `packs` (`Read` matching `.pack.md`). Consume `<task_root>/DESIGN.md` if present. If confidential, confirm pre-read clearance before opening unpublished files.

1. **Stage 3a (`🛑 GATE 3a` — End Turn, Zero Code)**: Propose candidate `PC-01..N` (`Technical + Plain`, tagged `Code-Verif` / `Soln-Verif` / `Validation`) across 5 axes: (1) Units, bounds & stability/CFL, (2) Conservation & symmetries with exact Jacobians, (3) Analytical limits & per-operator checks, (4) MMS 3-grid refinement + Roache GCI & iterative residual separation, (5) Physical monotonicity signs. Invite private off-AI `.physgate_local/holdout/` tests. Ask the human to rule on `PC-01..N` and choose whether they write `tests/test_physics.py` or audit AI's draft line by line.
2. **Stage 3b (`🛑 GATE 3b` — End Turn, Zero Solver Code)**: Write `<task_root>/tests/test_physics.py` (at most a `NotImplementedError` solver stub), importing the live solver and annotating every test with `# physgate-tier: <analytical|quadrature|pde|validation>` + explicit tolerances + 1-line error-budget rationale. Wait for explicit approval before locking.
   On the next turn: run `python3 "$GATE" lock <task_root>/tests/test_physics.py --solver-absent <solver> --project "$PAPER"`, then write `<task_root>/SPEC.md` once (with `- **Locked Test Suite**: `<path>` | **SHA-256**: `<digest>``, governing rules `A-01..N`, and 6-column `PC-01..N` table naming every `test_*` function).
3. **Stage 4 (Build & Verify)**: Never edit locked `test_physics.py`. Implement a concise, single-sitting solver directly in `src/` (ask human before any rollback). Verify via `python3 "$GATE" test --canary <solver> --project "$PAPER"` (prevents stale-cache false greens) and `python3 "$GATE" audit-solver <solver> --project "$PAPER"`, then invite `/physgate-audit`. *(Fast 3-step alternative: author a 6-section `physics.yaml`, validate with `spec-validate`, and compile tests via `spec-compile` before locking.)*
