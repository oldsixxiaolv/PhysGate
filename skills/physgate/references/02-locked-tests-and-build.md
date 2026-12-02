# 02 — Task 2: Physics Conditions, Human-Locked Tests & Worktree Build (Stages 3–4 Integrated)

**Goal**: Surface all underlying physical conditions for **human decision**, turn them into **human-written or rigorously human-audited `tests/test_physics.py` locked via SHA-256 BEFORE writing solver code**, and then drive AI in isolated **`git worktree` slices** to implement a clean solver that empirically passes those locked tests.

> **Why Stages 3 and 4 Form One Indivisible Task**: Uncovering physical conditions without enforcing them via executable tests against solver synthesis leaves the conditions toothless; conversely, letting AI write solver code first and generate tests afterward creates circular self-validation. `Task 2` locks the tests with the human first (Stage 3), then immediately constrains solver implementation against them (Stage 4).

---

## 1. Entry Inputs & Domain Physics Pack Lookup

- Automatically consume `<project_root>/DESIGN.md` if present from `Task 1`; otherwise start directly from the researcher's equations, problem description, or draft script. *(Ensure `.physgate_local/` and `.worktrees/` are gitignored; apply [`./05-confidential-mode.md`](./05-confidential-mode.md) if Confidential Mode is active.)*
- **Domain Physics Pack Lookup**: Check `${PHYSGATE_PACKS_DIR}` (macOS `~/Library/Application Support/PhysGate/domain-packs`, Linux `${XDG_DATA_HOME:-~/.local/share}/physgate/domain-packs`, Windows `%APPDATA%\PhysGate\domain-packs`), `<project_root>/.physgate_local/domain_packs/`, and [`../domain-packs/`](../domain-packs/README.md) for any pack matching the researcher's subfield (or explicitly selected by the researcher). When found, include its subfield-specific invariants and analytical limits as candidate `PC-XX` items in Stage 3a for human review.

---

## 2. Stage 3a: Uncover Physical Conditions Together, Human Decides (`🛑 GATE 3a`)

**Zero solver code and zero test code yet.** Help the researcher surface underlying physical conditions across **five plain-spoken general-physics axes** (plus any active Domain Physics Pack):

1. **Units, Physical Bounds & Positivity**: Dimensional homogeneity of every term, realistic orders of magnitude, hard bounds (e.g., $T > 0\ \text{K}$, density/probability/spectral power $\ge 0$, causal speed $|v| < c$), and `None`/`NaN`/exception handling instead of `0.0`.
2. **Conservation Laws & Symmetries**: Total energy, momentum, mass/particle number, charge, or wavefunction norm $\int |\psi|^2 dV = 1$ with exact coordinate volume weights ($r\,dr\,d\phi$, $r^2\sin\theta\,dr\,d\theta\,d\phi$), plus parity/Hermiticity/reciprocity/time-reversal symmetries.
3. **Simple Special-Case Checks *(Analytical Limits)***: Set a coupling constant, nonlinearity, or external potential to zero so the equations reduce to a textbook special case with an exact hand-calculable formula (e.g., $\lambda = 0 \Rightarrow$ free-particle / harmonic-oscillator exact solution; uniform field $\nabla u = 0 \Rightarrow$ zero flux), checking **both pointwise fields and integrals** to block trivial all-zero bugs.
4. **Grid / Step Convergence & Reference Benchmarks** *(when applicable)*: Halving $\Delta x$ or $\Delta t$ reduces error at theoretical order $O(h^p)$, or outputs match published benchmark values.
5. **Nudge-Input Direction Checks *(Physical Monotonicity)***: Slightly nudging a control parameter (e.g., increasing damping, barrier height, stiffness, or linear drive) moves outputs in the physically required sign (`+` or `-`) and scaling.

- Present candidate conditions (`PC-01..N`) in **Technical + Plain-Language** format.
- **Invite Private Off-AI Holdouts**: Remind the researcher they may optionally keep 1–2 private holdout tests under `.physgate_local/holdout/` (unopened by AI during Stage 4 coding to prevent reward hacking, verified by the human at Stage 7 `🛑 GATE 5`).
- **Stop immediately at `🛑 GATE 3a`** for the researcher's ruling. Once decided, write `<project_root>/SPEC.md` from [`../templates/SPEC.template.md`](../templates/SPEC.template.md), fixing the exact solver module path and function signature.

---

## 3. Stage 3b: Human-Authored or Human-Audited `tests/test_physics.py` & SHA-256 Lock (`🛑 GATE 3b`)

**Still zero solver implementation code allowed** (at most a 3-line `raise NotImplementedError` stub if needed for import syntax).

1. Ask whether the researcher prefers to:
   - **(Path 1) Write `tests/test_physics.py` themselves**, OR
   - **(Path 2) Have AI draft `tests/test_physics.py` first for rigorous line-by-line human audit**.
2. Enforce in `tests/test_physics.py`:
   - **Fresh Live Execution**: Every test invokes the live solver function into a fresh `tmp_path`—never reading pre-saved outputs on disk;
   - **Non-Circular Ground Truth**: Expected values come strictly from exact analytical formulas, conservation identities, symmetry relations, or published benchmarks—never from the solver itself;
   - **Line-by-Line Walkthrough**: Display every test function (`PC-01..N`), its exact mathematical assertion, and its tolerance (`rtol`/`atol`) directly in chat for human inspection.
3. **Stop immediately at `🛑 GATE 3b`** until the researcher explicitly approves `tests/test_physics.py`.
4. **SHA-256 Lock**: Run `shasum -a 256 tests/test_physics.py > .physgate_local/test_physics.sha256` and record the digest in `SPEC.md`.
   - **Hard Iron Rule**: During Stage 4 solver implementation, **AI is strictly forbidden to edit a single byte of `tests/test_physics.py`**!

---

## 4. Stage 4: `TICKETS.md` Slicing, `git worktree` Build & Prompted Rollback Guardrails

1. **Generate `TICKETS.md` (2–4 Vertical Slices)**:
   - Read [`../templates/TICKETS.template.md`](../templates/TICKETS.template.md) and write `<project_root>/TICKETS.md` decomposing implementation into **2–4 crisp slices**, keeping the **core physics solver concise enough to read in one sitting**.
2. **`git worktree` Slice Implementation**:
   - Check `git status --porcelain` (never clobber unrelated dirty user files or run `git add -A`; initialize `git init -b main` if needed).
   - On branch `physgate/<task-slug>`, commit `SPEC.md`, `TICKETS.md`, and locked `tests/test_physics.py` (never `.physgate_local/`).
   - Implement slices in `.worktrees/tN-<slug>`, auditing `git diff --name-only` before merging back and cleaning up worktrees.
3. **Ask-Human Rollback Policy (Never Auto-Jump or Auto-Edit Upstream Files!)**:
   - **Ask Before Rolling Back to `Task 1` (`DESIGN.md`)**: If Stage 3 or Stage 4 uncovers an ill-posed PDE/ODE, over-/under-determined boundary condition, or unviable discretization in `DESIGN.md`, present the mathematical contradiction and **ask the researcher** whether to roll back to `Task 1` to revise `DESIGN.md` or proceed with an alternative within Stage 4.
   - **Ask Before Rolling Back to `Stage 3b` (`tests/test_physics.py`)**: If a locked test fails and analytical calculation indicates a typo or overly tight discretization tolerance in `tests/test_physics.py`, show the exact discrepancy and **ask the researcher** whether to unlock/revise `tests/test_physics.py` (re-computing its SHA-256) or keep the test locked.
4. **Verify Locked Test Hash & Fresh `pytest` Pass**:
   - Verify `shasum -a 256 -c .physgate_local/test_physics.sha256` returns **`OK`**.
   - Run `python -m pytest -v tests/test_physics.py` freshly, save `.physgate_local/logs/stage4_pytest.log`, and report all saved deliverable paths (`SPEC.md`, `tests/test_physics.py`, `TICKETS.md`, and solver path) ready for **`Task 3`**.
