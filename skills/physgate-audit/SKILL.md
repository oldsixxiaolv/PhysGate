---
name: physgate-audit
description: "Task 3: Decoupled Blank Examiner + optional parallel Multi-Family blind solve & Gate 5 closure -> AUDIT_REPORT.md. Manual command only."
disable-model-invocation: true
argument-hint: "[optional: c|confidential] [optional: engine1|engine2] [optional: task-slug] [target solver]"
---

# `/physgate-audit` — Task 3: Decoupled Breaker Audit & Stage 7 Closure (Stages 5–7)

**Goal**: Audit `<solver_module>` + physics tests via **strictly decoupled empirical experiments** (**solvers never write or grade the exam**; a **Neutral Blank Examiner-Clerk** writes Sections `1–3` of `AUDIT_REPORT.md`, which `gate.py audit-import` imports without Main AI filtering, enriches with machine-verified `### 1.1` / `### 2.1` receipts, and seals with SHA-256), ask the researcher whether Stage 6 fixes need a re-audit, and close at **Stage 7 (`🛑 STOP GATE 5`)** only after explicit human confirmation of code-reading & private holdouts.

- **Manual-Only & `$GATE` Resolution (CWD-Safe)**: Run only when explicitly invoked (`/physgate-audit` or `/physgate:physgate-audit`). Capture `PAPER="$PWD"` and resolve `GATE` to the installed sibling `physgate-build/scripts/gate.py` (`${CLAUDE_SKILL_DIR}/../physgate-build/scripts/gate.py` on Claude, or catalog path elsewhere; `py -3` on Windows if needed). Always pass `--project "$PAPER"`; refuse to proceed if `"$GATE"` is missing.
- **Task Scope**: Run `python3 "$GATE" task list --project "$PAPER"`. In an initialized paper workspace, honor `language` and `mode` (`confidential` auto-applies), automatically continue `active_task` (or let the researcher pick from the progress-annotated list), and scope `SPEC.md`, `AUDIT_REPORT.md`, and `tests/test_*.py` to `<task_root>` = `physgate/<slug>/` while keeping `gate.py stage --project "$PAPER"` pointed at the **entire paper root** so Confidential sandboxing blocks the whole paper folder. In standalone folders (`initialized: false`), `<task_root>` = `<project_root>`.
- **Confidentiality**: Default is Open Research (or `paper.json`'s `mode`). If `c`/`confidential` or restricted data is active, `Read` [`./references/confidential-mode.md`](./references/confidential-mode.md) first and pass `--confidential` to `gate.py stage`.
- **UI Rule**: Never run blocking shell TTY prompts; use clickable choice cards (`ask_question` / `AskUserQuestion`) or numbered Markdown options.

## 1. Breaker Engine Selection & Pack Lookup
1. Unless passed via `engine1|engine2`, ask the researcher to pick the **Breaker Engine** and wait for their reply:
   - **`[1] Host Blank Examiner Sub-Agent (Default · 0 External Setup)`** — Spawns **1 fresh, zero-context native Sub-Agent of the host client** given **only** `$STAGE_DIR` and **zero Main AI chat history**.
   - **`[2] Multi-Family Parallel Blind Solve + Blank Examiner (Enhanced · 1–N Rounds)`** — Run `python3 "$GATE" probe-cli` to verify $\ge 1$ distinct-family external CLI (`gemini`, `codex`, `claude`, `opencode`; if none available, report honestly and offer `[1]`, zero roleplay).
2. Run `python3 "$GATE" packs --project "$PAPER"`, match on `topic` / `keywords`, **`Read` any matching `.pack.md` at `path`**, and fold its *Tricky Regimes & Mutations* into Stage 5.

## 2. Stage 5: Strictly Decoupled Empirical Execution
- **Staging — Engine `[1]`**: Run `python3 "$GATE" stage --for examiner --project "$PAPER" --solver <solver_module> <task_root>/SPEC.md <task_root>/tests/test_physics.py [<task_root>/tests/test_adversarial_cases.py]` (repeat `--solver` for local helper modules; `gate.py` enforces a **positive allowlist** + `EXAMINER_CODE_EXTS` code-only filter refusing data, notes, `.physgate_local/`, `DESIGN.md`, `AUDIT_REPORT.md`, symlinks, and hardlinks). Dispatch the host zero-context Sub-Agent inside `$STAGE_DIR` to execute Steps `5.1–5.3` below.
- **Staging — Engine `[2]`**:
  - **Phase 5a (Parallel Blind Solvers Only)**: For each distinct-family external model `i`, run `python3 "$GATE" stage --for blind [--confidential] [--allow-network] --project "$PAPER" <task_root>/SPEC.md <task_root>/tests/test_physics.py` (`gate.py` mechanically blocks `<solver_module>`!). **If Confidential, print manifest + sandbox info, stop at `🛑 GATE 4`, and end the turn**; dispatch Blind Solvers **concurrently in parallel** (wrapped via `python3 "$GATE" exec-jailed --stage-dir "$STAGE_DIR" --project "$PAPER" -- <cmd...>` when Confidential) only on the subsequent turn after explicit approval to output `ref_solver_<i>.py` (**zero exam authoring**).
  - **Phase 5b (Neutral Blank Examiner-Clerk)**: Stage `<solver_module>` (+ local helpers) + `ref_solver_1..K.py` + `<task_root>/SPEC.md` + staged tests via `python3 "$GATE" stage --for examiner [--confidential] --project "$PAPER" --solver <solver_module> ...` (**if Confidential + external CLI, stop at `🛑 GATE 4` and end the turn** before dispatch via `gate.py exec-jailed`). Run on a **separate distinct-family stateless CLI** when $\ge 2$ external families exist—or on the **host zero-context Sub-Agent** otherwise—to execute Steps `5.1–5.3` below.

**Neutral Blank Examiner Steps `5.1–5.3` (Required for BOTH Engine `[1]` and Engine `[2]` inside `$STAGE_DIR`)**:
1. **Step 5.1 — Mutation Alarm Check**: Author 3–5 targeted physics mutants (sign flip, dropped coordinate weight, $2\times$ prefactor, off-by-one ghost/BC index, or order-reduction stencil; under read-only confidential jails, write mutants to `$TMPDIR` / `.sandbox_tmp` or host `.physgate_local/mutations/`) and run `python3 "$GATE" mutate-check --stage-dir "$STAGE_DIR" --solver <solver_module> --mutant <mutant_file> --test-file <task_root>/tests/test_physics.py --project "$PAPER"` for each. `gate.py mutate-check` mechanically swaps the mutant onto the staged solver, executes `pytest`, restores the backup, rejects crash-before-return mutants (`invalid_crash`), logs to a host-side ledger outside `$STAGE_DIR`, and emits the exact unified diff + `killed`/`survived` verdict.
2. **Step 5.2 — Tricky Exam & Mechanical Cross-Check**: Author `exam_tricky_cases.py` from `SPEC.md` (3–5 demanding legal regimes: near-zero bounds / cancellation, $\lambda \to 0$, $10^6:1$ stiffness or CFL limit for time-marchers, non-uniform grids, sharp pulses) and run with `PYTHONPATH="$STAGE_DIR"`. In Engine `[2]`, run `python3 "$GATE" cross-check --project "$PAPER" --tier <analytical|quadrature|pde|validation> --main <main.json> --ref <ref.json> [--oracle <oracle.json>] --rtol <r> --atol <a>` — it enforces PhysGate tolerance tier ceilings, rejects `NaN`/blow-up (`FAIL`), and emits `PASS` (oracle-backed) vs. **`AGREE_NO_ORACLE`** (no oracle; never treated as proof against correlated LLM mistakes).
3. **Step 5.3 — Live-Re-Verified Atomic Import, Write-Once Seal & Cleanup**: Examiner writes Sections `1–3` to `$STAGE_DIR/AUDIT_REPORT.md` (or `$TMPDIR/AUDIT_REPORT.md` under read-only OS jails). Run `python3 "$GATE" audit-import --stage-dir "$STAGE_DIR" --dest <task_root>/AUDIT_REPORT.md --examiner-engine <host-subagent|distinct-cli> [--ack-same-family] --project "$PAPER"` (`--examiner-engine` is required; `distinct-cli` mechanically verifies an `exec-jailed` execution receipt!) — it **live-re-executes** every saved mutant against the staged solver + tests (requiring $\ge 3$ verified kills; forged JSONL entries are rejected) and the mandatory staged tricky exam (`exam_*.py`), scans staged solvers via `audit-solver`, appends machine-verified `### 1.1` and `### 2.1` receipts to Sections `1–3`, and writes the write-once SHA-256 seal (re-sealing requires `--force-override-reason` logged to `audit_overrides.jsonl`), then clean up via `python3 "$GATE" unstage "$STAGE_DIR" --project "$PAPER"`.

```markdown
# Empirical Breaker Audit Report (`AUDIT_REPORT.md`)
> **Examiner**: <Host Blank Sub-Agent | Distinct-Family Stateless CLI> (Sections 1–3 Imported by `gate.py audit-import` + Machine-Verified Receipts, 0 Main AI Filtering)
> **Mode / Engine / Round**: <Open|Confidential> · <Engine [1]|[2]> · Round <k>
> **Solver & Locked Test SHA-256**: `<solver_module or redacted> (<sha>)` | `<task_root>/tests/test_physics.py (<sha>)`

## 1. Mutation Alarm Check (Swapped Staged Solver vs. Locked Tests)
| Mutant | Injected Physics Defect + Diff Summary | `pytest` | Verdict (`Killed` ✅ / `Survived` ❌) | Missing Check Exposed |
| :--- | :--- | :---: | :---: | :--- |

## 2. Neutral Examiner's Tricky Exam Cases (`exam_tricky_cases.py`)
| Exam ID | Demanding Legal Regime | Invariants Checked | Measured Residual | Status |
| :--- | :--- | :--- | :--- | :---: |

## 3. Multi-Family Blind Cross-Solve Comparison *(Engine `[2]` Only)*
| Case ID | Main AI (`<solver_module>`) | Blind `ref_solver_1..K` | Max Discrepancy (Tol) | Diagnosis (`PASS` / `AGREE_NO_ORACLE` / `FAIL`) |
| :--- | :---: | :---: | :---: | :---: |
```

## 3. Stage 6: Human Ruling, Fixes & Ask-Human Re-Audit Prompt
1. Present verbatim `<task_root>/AUDIT_REPORT.md` first and **end the turn** asking which findings to fix (`<task_root>/tests/test_adversarial_cases.py` + `<solver_module>`, **never** modifying locked `test_physics.py`), ignore, or address via upstream rollback.
2. After applying approved fixes, append **`## 4. Stage 6 Human Ruling & Post-Fix Choice`** to `AUDIT_REPORT.md`, run **both**: `python3 "$GATE" test --project "$PAPER"` (which mechanically verifies lock hashes AND runs `pytest -v` with automatic `PYTHONPATH="$PAPER"`) AND `python3 "$GATE" audit-seal <task_root>/AUDIT_REPORT.md --check --project "$PAPER"` (proving Sections `1–3` stayed verbatim!), show the concise `git diff` summary, and **end the turn** asking:
   - **`[1]` Pass directly to Stage 7 (`🛑 STOP GATE 5`)** · **`[2]` Roll back to Stage 5 for a fresh re-audit** · **`[3]` Roll back to `/physgate-build` or `/physgate-design`**.

## 4. Stage 7: Mandatory Human Code-Reading, Holdouts & Persisted Sign-Off (`🛑 STOP GATE 5`)
**Passing automated tests NEVER closes `Task 3`.** Only after the researcher selects `[1]` above:
1. Present directly in chat (do **not** write `## 5. Stage 7` or `Human-Confirmed: YES` yet!):
   - **Equation-to-`file:line` Map** covering every equation & BC in `SPEC.md`;
   - **7-Column Library Behavior Table**: `| Call | file:line | Axis / Dim | Sign / Normalization | Boundary Stencil | dtype / Method & Defaults | NaN / Extrapolation Behavior |` (write out implicit defaults like `solve_ivp` RK45 `rtol=1e-3` or `np.fft` `norm=None`—never write bare `"default"`).
   - Invite the researcher to run any private `.physgate_local/holdout/` tests off-AI (never open `holdout/` yourself).
2. Run `python3 "$GATE" gate5-challenge --project "$PAPER"` to write a one-time out-of-band challenge nonce (`PG5-...`) strictly to `0600` `.physgate_local/tasks/<slug>/gate5_challenge.txt` (plaintext is **withheld from stdout**), **stop at `🛑 STOP GATE 5` and end the turn**, asking the human to inspect the equations and run `./physgate close-gate5 <task_root>/AUDIT_REPORT.md --interactive --project "$PAPER"` directly in their own terminal TTY (after you persist the Stage 7 summary section).
3. **Only on the subsequent turn after the human confirms reading**, persist **`## 5. Stage 7 (STOP GATE 5) Human Closure Sign-Off`** (with the verified map, library table, and residual limitations, **never** writing `Human-Confirmed: YES` yourself) and instruct the human to run `./physgate close-gate5 <task_root>/AUDIT_REPORT.md --interactive --project "$PAPER"` in their own TTY (`close-gate5` mechanically requires a real human TTY, consumes the one-time nonce, verifies the lockfile, Sections `1–3` seal, and ±1-line semantic citations, then seals solvers + writes **`Closure-Digest`** and **`Human-Confirmed: YES`**).
