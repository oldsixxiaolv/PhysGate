# 03 — Task 3: Decoupled Empirical Breaker Audit, Human-Decided Re-Audit & Stage 7 Closure (Stages 5–7)

**Goal**: Audit existing solver code + physics tests via **strictly decoupled empirical experiments** (where **solver-writers never write or grade the exam**, and an isolated **Neutral Blank Examiner-Clerk** authors tricky inputs, injects mutations, runs comparisons, and writes `AUDIT_REPORT.md` verbatim), ask the researcher whether Stage 6 fixes need a Stage 5 re-audit or can pass directly forward, and complete **Stage 7 (`🛑 GATE 5`) mandatory human code-reading & private holdout closure**.

---

## 1. Entry Inputs, Who Runs the Neutral Examiner & Desktop/CLI Hygiene

- Runs seamlessly after `Task 2` (`SPEC.md` + `solver` + `tests/test_physics.py`), **or standalone on any existing solver + test suite** provided by the researcher.
- **Desktop & CLI Compatibility**: Prepend `export PATH="/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin:$PATH"` before checking external CLI binaries (`command -v`), and never run interactive TTY commands (`read`, `select`).
- **Isolated Scratch Directory**: All Stage 5 work runs inside external temporary directories (`STAGE_DIR="$(mktemp -d)"`, `cp -L` pure copies, zero symlinks) so `<project_root>` is never mutated during attacks.
- **Confidential Egress Gate (`🛑 GATE 4`)**: Whenever Confidential Mode `[2]` is active **and** external CLIs (Engine `[2]`) are used, enforce [`./05-confidential-mode.md`](./05-confidential-mode.md): stage only `Public`/`Sanitized` files, print the exact file + byte + SHA-256 manifest, **stop at `🛑 GATE 4` for human approval**, and run external CLIs strictly inside the verified read-only container / `bwrap` sandbox.
- **Exact Identity of the Neutral Blank Examiner-Clerk ("Whose Sub-Agent Is It?")**:
  - **In Engine `[1]` (Default Host Mode)**: Spawn **1 fresh, zero-context native Sub-Agent of the current host client** (e.g., Claude Code `Task` sub-agent, Antigravity `invoke_subagent`, or Codex isolated sub-session)—passing **only** the staged files in `$STAGE_DIR` and **zero Main AI conversation history**.
  - **In Engine `[2]` (Multi-Family Mode)**:
    - *When $\ge 2$ distinct external model families are available* (e.g., Main AI = Claude, External A = Gemini, External B = Codex): assign External A (or A + C) as **Blind Solver(s)** (`ref_solver_<i>.py`), and run the **Neutral Blank Examiner-Clerk as a stateless CLI invocation on External B**—so the Examiner shares **neither** Main AI's model-family blind spots **nor** any Blind Solver's authorship!
    - *When only $1$ external model family is configured*: assign that external family as the **Blind Solver** (`ref_solver_1.py`), and run the **Neutral Blank Examiner-Clerk on the host client's zero-context native Sub-Agent** executing objective comparison & mutation scripts verbatim.

---

## 2. Stage 5: Decoupled Empirical Breaker Execution

### Engine `[1]` (Default): Host Blank Examiner-Clerk Sub-Agent *(Zero External CLI Setup)*
The host client's zero-context Sub-Agent operates inside `$STAGE_DIR` (given only `SPEC.md`, `solver.py`, `tests/test_physics.py`, plus any matching Domain Pack's *Tricky Regimes*):

1. **Step 5.1 — Mutation Alarm Check *(Testing Whether `tests/test_physics.py` Actually Rings)***:
   - Create 3–5 temporary mutated copies of `solver.py` in `$STAGE_DIR/mutants/` (e.g., flip a flux/potential/coupling sign, drop a coordinate metric weight, multiply a physical prefactor by $2$, break boundary flux conservation).
   - Run `pytest tests/test_physics.py` against each mutant:
     - Mutant `FAILED` $\to$ **Killed** (your test suite caught the bug ✅);
     - Mutant `PASSED` $\to$ **Survived** (proves an exact missing physical assertion in `tests/test_physics.py` ❌).
2. **Step 5.2 — Neutral Tricky Exam Probes *(Hunting Missed Stage 3 Physical Conditions)***:
   - Author and run `exam_tricky_cases.py` containing 3–5 physically legal but demanding regimes not in `tests/test_physics.py` (e.g., near-boundary limits $T \to 0^+$, decoupling $\lambda \to 0$, $10^6:1$ stiff parameter ratios, non-uniform grids, sharp localized pulses, coordinate poles).
   - Measure physical invariants on every run (conservation residuals, positivity/maximum principles, symmetry, `NaN`/`Inf` freedom).
3. **Step 5.3 — Verbatim `AUDIT_REPORT.md` Generation**:
   - Write all raw exit codes, killed/survived mutants, and tricky-exam measurements directly to `<project_root>/AUDIT_REPORT.md` using [`../templates/AUDIT_REPORT.template.md`](../templates/AUDIT_REPORT.template.md).

---

### Engine `[2]` (Enhanced · 1–N Rounds): Multi-Family Blind Solve + Neutral Examiner Cross-Check
Requires **`>= 1` external CLI from a foundation model family distinct from Main AI** (e.g., `Gemini CLI`, `Codex CLI`, `Claude Code`, or `OpenCode` including free `opencode/*-free` models; if unavailable on Desktop/CLI, report honestly and offer instant switch to Engine `[1]`, **zero roleplay**).

1. **Phase 5a — Back-to-Back Blind Solving Only *(Blind Solvers Do NOT Write Exam Questions!)***:
   - Give each Blind Solver `i` its own isolated `$STAGE_DIR_i` containing **only** `SPEC.md` and `tests/test_physics.py` (**withhold Main AI's `solver.py` completely**!).
   - Each Blind Solver `i` independently writes a clean reference solver `ref_solver_<i>.py` from `SPEC.md` passing `tests/test_physics.py`, then exits. *(Zero access to `solver.py`, zero exam authoring!)*
2. **Phase 5b — Neutral Blank Examiner-Clerk Runs Unified Exam & Verbatim Report**:
   - In a clean harness directory `$EXAM_DIR`, the **Neutral Blank Examiner-Clerk** (distinct external family CLI when $\ge 2$ external families exist, otherwise host zero-context Sub-Agent):
     1. **Mutation Alarm Check**: Runs Step 5.1 mutants against `tests/test_physics.py` to measure exact mutant kill/survival rates.
     2. **Neutral Tricky Exam Authoring**: Without playing favorites to any solver, authors `exam_tricky_cases.py` from `SPEC.md` (3–5 demanding, physically legal inputs where no closed-form textbook formula exists).
     3. **Head-to-Head Multi-Solver Comparison**: Executes **Main AI's `solver.py` alongside every blind external `ref_solver_1..K.py`** on **both** Stage 3 standard cases **and** `exam_tricky_cases.py` (`max |y_main - y_ref_i|`).
     4. **Zero-Bias Verbatim `AUDIT_REPORT.md`**: Writes the raw multi-solver comparison table, invariant residuals, and mutant survival table directly to `<project_root>/AUDIT_REPORT.md` **without passing through Main AI for summarization**.

---

## 3. Stage 6: Human Ruling, Fixes & Human-Decided Re-Audit / Rollback Prompt

1. **Present Verbatim `AUDIT_REPORT.md` First**: Show the Neutral Examiner-Clerk's raw report before editing any file, and ask the researcher which findings to adopt, ignore as out-of-scope, or address via upstream rollback (`Task 2` / `Task 1`).
2. **Apply Researcher-Approved Fixes**:
   - For adopted test/condition gaps, add regression tests in **`<project_root>/tests/test_adversarial_cases.py`** (or update `SPEC.md` / `tests/test_physics.py` + refresh `.physgate_local/test_physics.sha256` with explicit human approval).
   - Fix `solver.py` and run `python -m pytest -v` freshly until all tests pass.
3. **Ask the Researcher Whether to Re-Audit in Stage 5 or Pass Forward**:
   - Whenever Stage 6 modifies code or tests, **do NOT rigidly force a Stage 5 re-run on trivial fixes**. Instead, present a concise `git diff` summary + fresh `pytest` passing output and **ask the researcher to choose** (via clickable card or numbered reply):
     - **`[1] Pass Through to Stage 7 Closure (`🛑 GATE 5`)`** — Fix is clear and verified by `pytest`; skip re-running Stage 5.
     - **`[2] Roll Back to Stage 5 for a Fresh Re-Audit`** — Re-run Stage 5 breaker verification on the updated code (re-confirming `🛑 GATE 4` SHA-256 hashes if Confidential Mode + external CLIs are active).
     - **`[3] Roll Back to Task 2 or Task 1`** — Re-open `SPEC.md` or `DESIGN.md` for deeper structural changes.

---

## 4. Stage 7: Mandatory Human Code-Reading Walkthrough, Private Holdouts & Signed Closure (`🛑 GATE 5`)

**Passing automated tests NEVER closes `Task 3` without human code inspection.** Present directly in chat (`🛑 GATE 5`):

1. **Equation-to-`file:line` Map**: Map every governing equation and boundary condition (`SPEC.md`) to exact `file:line` spans in the concise solver module;
2. **6-Column External Library & Built-In Behavior Table**:
   `| Call | file:line | Axis / Dim | Sign / Normalization | Boundary Stencil | NaN / Extrapolation Behavior |`
3. **Private Off-AI Holdout Check**: Invite the researcher to run any private holdout tests under `.physgate_local/holdout/` themselves (reporting failed invariants in words only);
4. **Ask Human for Final Sign-Off or Optional Rollback**:
   - If the researcher spots an issue while reading code or running private holdouts, **ask whether to roll back to Stage 6** (to fix it) **or record it under Residual Limitations**.
   - Close `Task 3` **only after** the researcher explicitly confirms reading the solver code and the 6-column library behavior table. *(Optionally mention `[4] Domain & Topic Packs` if they want to save any newly discovered subfield pitfall as a reusable pack!)*
