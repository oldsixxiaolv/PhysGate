---
name: physgate-build
description: "Task 2: Validate, compile & SHA-256 lock physics.yaml BEFORE coding (or --baseline for existing code), then build & verify with --canary + audit-solver. Manual command only."
disable-model-invocation: true
argument-hint: "[optional: c|confidential] [optional: --strict|--baseline] [optional: task-slug] [physics.yaml or target solver]"
---

# `/physgate-build` — Lock `physics.yaml` & Build Verified Solver

Capture `PAPER="$PWD"`, resolve `scripts/gate.py` (or `physgate mcp` tools), run `task list` and `packs` (`Read` matching `.pack.md`). Consume `<task_root>/physics.yaml` (and `DESIGN.md` if present). If confidential, confirm pre-read clearance before opening unpublished files.
Tolerance ceilings (`# physgate-tier:`): `analytical <= 1e-12`, `quadrature <= 1e-6`, `pde <= 1e-3`, `validation|stochastic <= 1e-1`.

1. **Default 3-Step Path (`physics.yaml` -> Atomic Lock -> Build & Canary)**:
   - **Pre-Lock Review (`🛑 GATE 3` — End Turn, Zero Solver Code)**: If `physics.yaml` is missing, scaffold via `spec-init [--pack <slug>]` and get approval on its 6 sections (plus optional `custom_tests` or private `.physgate_local/holdout/`).
   - **Atomic Lock**: After approval, run `python3 "$GATE" lock <task_root>/physics.yaml --solver-absent <solver> --project "$PAPER"` — validates `physics.yaml`, compiles `<task_root>/tests/test_physics.py`, tolerance-audits `custom_tests`, and SHA-256-locks all before coding. For existing solvers, pass `--baseline`.
   - **Build & Verify**: Never edit locked tests or `physics.yaml`. Implement a concise solver in `src/` (ask before any rollback). Verify via `python3 "$GATE" test --canary <solver> --project "$PAPER"`, `audit-solver <solver>`, and `physgate mutate --semantic <solver>` (supports `--format sarif`). Done for daily research; invite `/physgate-audit` for publication rigor.
2. **`--strict` Publication Path (Handwritten Suite & `SPEC.md`)**:
   - **Stage 3a (`🛑 GATE 3a` — End Turn)**: Propose `PC-01..N` (`Code-Verif` / `Soln-Verif` / `Validation`) across bounds/CFL, conservation/Jacobians, analytical limits, 3-grid MMS + Roache GCI, and monotonicity; ask whether the human writes or audits `tests/test_physics.py`.
   - **Stage 3b (`🛑 GATE 3b` — End Turn)**: Draft `<task_root>/tests/test_physics.py` (with `# physgate-tier:` tags + error-budget rationale; at most a `NotImplementedError` stub), wait for explicit approval, run `gate.py lock <task_root>/tests/test_physics.py --solver-absent <solver> --project "$PAPER"`, write `<task_root>/SPEC.md` (`- **Locked Test Suite**: \`<path>\` | **SHA-256**: \`<digest>\`` + `PC-01..N`), then run Build & Verify above and invite `/physgate-audit`.
