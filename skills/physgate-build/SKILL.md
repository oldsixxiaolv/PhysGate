---
name: physgate-build
description: "Task 2: Surface physics conditions, human-lock tests (SHA-256) BEFORE coding -> SPEC.md + Solver (add 'c' for confidential). Manual command only."
disable-model-invocation: true
argument-hint: "[optional: c|confidential] [optional: task-slug] [target solver or DESIGN.md]"
---

# `/physgate-build` — Task 2: Physics Conditions, Human-Locked Tests & Direct Build (Stages 3–4)

**Goal**: Surface physical conditions for **human ruling**, lock **human-written or human line-by-line audited `tests/test_physics.py` via `gate.py lock` BEFORE any solver code**, and implement a clean single-sitting readable solver passing those locked tests.

- **Manual-Only & `$GATE` Resolution (CWD-Safe)**: Run only when explicitly invoked (`/physgate-build` or `/physgate:physgate-build`). Capture `PAPER="$PWD"` and resolve `GATE` to this skill's installed `scripts/gate.py` (`${CLAUDE_SKILL_DIR}/scripts/gate.py` on Claude, or catalog path elsewhere; `py -3` on Windows if needed). Always pass `--project "$PAPER"`; refuse to proceed if `"$GATE"` is missing.
- **Task Scope**: Run `python3 "$GATE" task list --project "$PAPER"`. In an initialized paper workspace, honor `language` and `mode`, automatically continue `active_task` (announcing it on line 1; or switch/create via `gate.py task use/new <slug> --project "$PAPER"` from the progress-annotated list), and scope artifacts to `<task_root>` = `physgate/<slug>/` (`DESIGN.md`, `SPEC.md`, `tests/test_physics.py`) while keeping solver code wherever the paper's codebase lives (e.g., `src/`). In standalone folders (`initialized: false`), `<task_root>` = `<project_root>`.
- **Confidentiality**: Default is Open Research (or `paper.json`'s `mode`). If `c`/`confidential` or restricted data is involved, `Read` [`../physgate-audit/references/confidential-mode.md`](../physgate-audit/references/confidential-mode.md) before opening workspace files.
- **Inputs & Packs**: Consume `<task_root>/DESIGN.md` if present. Run `python3 "$GATE" packs --project "$PAPER"`, match on `topic` / `keywords`, **`Read` any matching `.pack.md` at `path`**, and fold its invariants, limits, and convergence checks into Stage 3a.

## 1. Stage 3a: Uncover Physical Conditions & Choose Test Author (`🛑 GATE 3a` — Zero Code Yet)
Propose candidate `PC-01..N` (`Technical + Plain`), tagging each as **`Code-Verif`**, **`Soln-Verif`**, or **`Validation`**, across **five general-physics axes** (+ matching Domain Pack):
1. **Units, Bounds & Stability**: Dimensional homogeneity, $T > 0\ \text{K}$, densities/probabilities $\ge 0$, `NaN`/exception on unphysical domains (never fake `0.0`), cancellation-safe limits (`expm1`/`log1p`), and for time-marching/stiff ODE-PDEs: explicit stepper class + CFL / stability check.
2. **Conservation Laws & Symmetries**: Energy, momentum, mass/charge, or $\int |\psi|^2 dV = 1$ with exact coordinate weights ($r\,dr\,d\phi$, $r^2\sin\theta\,dr\,d\theta\,d\phi$), plus parity/Hermiticity/reciprocity.
3. **Analytical Limits & Operator Checks**: Zero-coupling / closed-form reductions on **both pointwise fields and integrals**; if `DESIGN.md` composes $\ge 2$ distinct operators, test each core operator independently before end-to-end tests.
4. **MMS, Order of Accuracy & Iterative Convergence** *(mandatory for discretized ODE/PDE or iterative solvers)*: When no closed-form solution exists, use **Method of Manufactured Solutions (MMS)** (symbolic source term) + $\ge 3$-level refinement checking observed order $p_{\text{obs}}$ (interior and boundary-adjacent) against formal order—do **not** substitute a single-grid published value for code verification. For iterative solvers, require algebraic residual $\|R_{\text{alg}}\| \ll \tau_{\text{disc}}$. *(Published/experimental validation benchmarks must carry uncertainty bars.)*
5. **Nudge-Input Direction Checks *(Physical Monotonicity)***: Required sign (`+`/`-`) when nudging damping, forcing, stiffness, or barrier parameters.

- Invite optional private off-AI holdouts under `.physgate_local/holdout/` (unopened by AI during Stage 4; run by human at Stage 7 `🛑 STOP GATE 5`).
- **Stop at `🛑 GATE 3a` (end the turn)** asking the researcher in **one combined turn** to: **(a)** rule on `PC-01..N`, and **(b)** choose whether they will **(1) write `<task_root>/tests/test_physics.py` themselves** or **(2) audit AI's draft line by line**.

## 2. Stage 3b: Human-Locked `tests/test_physics.py` & Single-Write `SPEC.md` (`🛑 GATE 3b` — Zero Solver Code)
1. **Still zero solver implementation** (at most a 3-line `raise NotImplementedError` import stub). Every test must import and invoke the live solver (from `src/` or paper root, compatible with `PYTHONPATH="$PAPER" python3 -m pytest`) against analytical/MMS/conservation truth—never pre-saved solver outputs. For stochastic code, pin `np.random.default_rng(seed)`.
2. Annotate each `test_pcXX` with `# physgate-tier: <analytical|quadrature|pde|validation>` plus explicit `rtol`/`atol` and a 1-line **error-budget rationale** (`gate.py lock` mechanically AST-scans all `isclose`/`allclose` calls against `TOLERANCE_TIER_CEILINGS` and rejects bare defaults), then **stop at `🛑 GATE 3b` (end the turn)** for explicit human approval. Do **not** run `gate.py lock` or write `SPEC.md` in the turn that asks.
3. On the subsequent turn after explicit approval, run `python3 "$GATE" lock <task_root>/tests/test_physics.py --solver-absent <solver_module> --project "$PAPER"` (`--solver-absent` AST-verifies the solver has not been implemented yet; pass extra test helper paths if any; `gate.py` auto-hashes sibling `conftest.py` too, which is also stageable via `gate.py stage`, and writes to `.physgate_local/tasks/<slug>/test_physics.sha256` or standalone `.physgate_local/test_physics.sha256`), then write `<task_root>/SPEC.md` **once** with the final SHA-256 digest:

```markdown
# SPEC.md — Frozen Physical Conditions & Test Contract (Task 2)
- **Task**: <title> | **Mode**: <Open | Confidential Sanitized> | **Approved**: <YYYY-MM-DD>
- **Solver Signature & Units**: `<module.py :: fn(inputs [units]) -> outputs [units]>`
- **Locked Test Suite**: `<task_root>/tests/test_physics.py` | **SHA-256**: `<digest from gate.py lock>`

## 1. Governing Equations & Boundary Rules (`A-01..N`)
- `A-01`: <Exact equations, constants, coordinate Jacobians, units, BCs, formal order, NaN rules>

## 2. Approved Physical Conditions (`PC-01..N`)
| ID | Class / Axis | Physical Meaning (Tech + Plain) | Exact Criterion & Setup | Tolerance (`rtol`/`atol` + Budget) | Test Function |
| :--- | :--- | :--- | :--- | :--- | :--- |
```

## 3. Stage 4: Direct Solver Build, Tamper Verification & Ask-Human Rollback
- **Hard Iron Rule**: AI is strictly forbidden to modify a single byte of `<task_root>/tests/test_physics.py` during Stage 4.
- **Direct Single-Module Build**: Implement the concise, single-sitting readable solver directly in the paper's source tree (e.g., `src/<module>.py`) without disposable `TICKETS.md` or unnecessary `git worktree` boilerplate. *(Use isolated `git worktree` branches only when genuinely spanning $\ge 3$ decoupled modules or explicitly requested.)*
- **Ask-Human Rollback**: If equations prove ill-posed or a locked test has a typo/tolerance defect, present analytical evidence and **end the turn** asking whether to roll back (`Task 1` / `Stage 3b`, re-running `gate.py lock` if unlocked) or stay in Stage 4.
- **Mechanical Verification**: Run `python3 "$GATE" test --project "$PAPER"` (which mechanically runs `gate.py verify` first and invokes `pytest -v` with automatic `PYTHONPATH="$PAPER"`; use `gate.py verify --all --project "$PAPER"` to check every task in the paper), then report deliverable paths (`<task_root>/SPEC.md`, `<task_root>/tests/test_physics.py`, `<solver_module>`) ready for `/physgate-audit`.
