---
name: physgate-audit
description: "Task 3 (--strict Publication Mode): Decoupled Blank Examiner + optional Multi-Family blind solve, replay bundle & Gate 5 closure -> AUDIT_REPORT.md. Manual command only."
disable-model-invocation: true
argument-hint: "[optional: c|confidential] [optional: engine1|engine2] [optional: task-slug] [target solver]"
---

# `/physgate-audit` — Publication Audit & Stage 7 Closure (`--strict` Stages 5–7)

**Solvers never write or grade their own exam.** Works directly on `physics.yaml` or `SPEC.md` tasks. Capture `PAPER="$PWD"`, resolve sibling `gate.py`, run `task list` and `packs` (`Read` matching `.pack.md`). Never run blocking shell TTY prompts.
- **Confidential Rule (`c` / `mode: confidential`)**: Ask pre-read clearance before opening unpublished files; log restricted paths only in `.physgate_local/withheld.md` (redact names in committed docs); pass `--confidential` to `gate.py stage`; stop at **`🛑 GATE 4`** before any external CLI dispatch via `gate.py exec-jailed`.

## 1. Stage 5: Decoupled Empirical Audit
Ask the researcher to pick **`[1]` Host Blank Examiner Sub-Agent** (default, zero-context, zero egress) or **`[2]` Multi-Family Blind Solve + Blank Examiner** (verify external CLIs via `gate.py probe-cli`; stage `physics.yaml` or `SPEC.md` + locked tests with `--for blind`, examiner with `--for examiner --solver <solver>`).
Inside `$STAGE_DIR`, the Blank Examiner executes:
1. **Mutation Alarm**: Author 3–5 physics mutants (sign flip, dropped factor/Jacobian, off-by-one BC, order drop) and run `gate.py mutate-check --stage-dir "$STAGE_DIR" --solver <solver> --mutant <m> --test-file <tests> --project "$PAPER"` for each.
2. **Tricky Exam & Cross-Check**: Author `exam_tricky_cases.py` testing 3–5 demanding legal regimes (cancellation, limits, stiffness/CFL, invalid inputs); in Engine `[2]`, run `gate.py cross-check`.
3. **Import, Seal & Cleanup**: Write Sections `1–3` to `$STAGE_DIR/AUDIT_REPORT.md`, run `gate.py audit-import --stage-dir "$STAGE_DIR" --dest <task_root>/AUDIT_REPORT.md --examiner-engine <host-subagent|distinct-cli> [--ack-same-family] --project "$PAPER"`, then `gate.py unstage "$STAGE_DIR" --project "$PAPER"`.

## 2. Stage 6: Human Ruling & Re-Audit Choice
Present `AUDIT_REPORT.md` and **end the turn** asking which findings to fix. After approved fixes (never touching locked `test_physics.py`), append `## 4. Stage 6`, run `gate.py test --canary <solver>` + `gate.py audit-seal --check`, show concise `git diff`, and **end the turn** asking: `[1]` proceed to Stage 7 (`🛑 GATE 5`), `[2]` re-audit Stage 5, or `[3]` roll back upstream.

## 3. Stage 7: Human Code-Reading & Sign-Off (`🛑 STOP GATE 5`)
1. Present in chat: (a) **Equation-to-`file:line` Map** for every `physics.yaml`/`SPEC.md` rule, (b) **7-Column Library Behavior Table** (`Call | file:line | Axis / Dim | Sign / Normalization | Boundary Stencil | dtype / Method & Defaults | NaN / Extrapolation Behavior` — explicit defaults, never bare `default`), (c) invite off-AI `.physgate_local/holdout/` check.
2. Run `gate.py gate5-challenge --project "$PAPER"`, **end the turn** at `🛑 STOP GATE 5` (never write `Human-Confirmed: YES` yourself).
3. After human confirms reading, persist `## 5. Stage 7` (with explicit same-family / `AGREE_NO_ORACLE` caveat if no external oracle PASS exists), optionally archive a portable replay bundle via `gate.py bundle --solver <solver> --project "$PAPER"` (re-verifiable anywhere with `gate.py replay`), and instruct the human to run `physgate close-gate5 <task_root>/AUDIT_REPORT.md --interactive --project "$PAPER"` in their own TTY.
