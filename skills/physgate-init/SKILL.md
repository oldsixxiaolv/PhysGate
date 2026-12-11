---
name: physgate-init
description: "Initialize a paper workspace (language, beginner guide, default-mute other skills) & manage isolated tasks. Manual command only."
disable-model-invocation: true
argument-hint: "[optional: task-slug or 'settings']"
---

# `/physgate-init` — Paper Workspace Init & Isolated Task Panel

**Goal**: Turn the current **paper folder** into a distraction-free PhysGate workspace (default-muting non-`physgate-*` skills from auto-triggering while still allowing explicit manual invocation) and manage isolated per-task folders under `physgate/<task-slug>/` without altering your paper's `src/` or `data/` layout.

- **Manual-Only & UI Rule**: Run only when explicitly invoked (`/physgate-init` or `/physgate:physgate-init`). Never run blocking shell TTY prompts (`read`, `select`, `fzf`); use clickable choice cards (`ask_question` / `AskUserQuestion`) or numbered Markdown options.
- **Resolve `$GATE` Safely (CWD-Safe)**: Capture `PAPER="$PWD"` first. Resolve `GATE` to the installed sibling `physgate-build/scripts/gate.py` (from `${CLAUDE_SKILL_DIR}/../physgate-build/scripts/gate.py` on Claude, or this skill's catalog path elsewhere; use `py -3` on Windows if `python3` is missing). **Always** pass `--project "$PAPER"`—never `cd` into the skill directory without `--project "$PAPER"`. Refuse to proceed if `"$GATE"` does not exist.
- **Inspect First**: Run `python3 "$GATE" task list --project "$PAPER"` and `python3 "$GATE" probe-cli` synchronously before responding.

## 1. First-Time Paper Workspace Setup (`initialized: false`)
Ask **one concise combined turn** covering (then **end the turn** and wait for the reply):
1. **Language**: `中文` (`zh`) or `English` (`en`).
2. **Experience Level**: `新手 / Beginner` (show a concise 1-screen quick-start guide) or `老手 / Experienced` (skip tutorial).
3. **Default Paper Mode**: `Open Research` (`open`) or `Confidential` (`confidential` — unpublished/embargoed paper; automatically enforces `physgate-audit/references/confidential-mode.md` on every task in this paper).

On the next turn after the researcher answers:
1. Run `python3 "$GATE" init --lang <zh|en> --level <beginner|experienced> --mode <open|confidential> --project "$PAPER"` synchronously and inspect its JSON output.
   - Note clearly that it creates/updates delimited `<!-- PHYSGATE:START --> ... <!-- PHYSGATE:END -->` quiet-focus guardrails in `AGENTS.md`, `CLAUDE.md`, and `GEMINI.md` (preserving existing rules), ensures `.gitignore` excludes `.physgate_local/` and `.worktrees/`, and writes `.physgate_local/paper.json`.
   - If `probe-cli`'s `python_env` shows `pytest` or `numpy` missing, display a 1-line install tip (`pip install pytest numpy`).
2. **If Beginner (`beginner`)**, run `python3 "$GATE" guide --lang <zh|en>` (also runnable anytime via `./physgate guide --lang <zh|en>`) and display its **1-screen quick-start guide** covering:
   - **Layout & Imports**: Your code stays in `src/` (or paper root); each small task lives in `physgate/<task>/` (`DESIGN.md`, `SPEC.md`, `AUDIT_REPORT.md`, `tests/test_physics.py`) with its own SHA-256 lock, run via `PYTHONPATH="$PAPER" python3 -m pytest -v physgate/<task>/tests/test_physics.py`.
   - **Core Loop (5 Commands · 5 Gate Checkpoints / 6 Pause Turns)**: `/physgate-design` (`GATE 1 & 2`) → `/physgate-build` (`GATE 3a / 3b`: lock SHA-256 tests BEFORE coding) → `/physgate-audit` (`GATE 4 / 5`: independent Blank Examiner + human code reading) → `/physgate-packs` (manual distillation of verified pitfalls).
   - **Quiet Focus Active**: Unrelated skills will not auto-interrupt here unless you explicitly invoke them (e.g., `/arxiv`, `/paper-compile`).
3. **If Experienced (`experienced`)**, skip the tutorial and print a 2-line confirmation (`Paper initialized · Quiet focus active · Mode: <mode>`).
4. Invite the researcher to run `/physgate-design` (or optionally name Task 1 now via `python3 "$GATE" task new <slug> --project "$PAPER"`).

## 2. Re-Entering an Initialized Paper Folder (`initialized: true`)
Do **not** repeat the onboarding questionnaire. Display paper defaults (`language`, `mode`, `active_task`) and every task from `gate.py task list` **with its live progress label** (flagging any `Tampered ❌` or `dangling_active_task`), then offer:
- **`[1]` Create a new isolated small task** (`gate.py task new <kebab-slug> --project "$PAPER"`, then invite `/physgate-design`)
- **`[2]` Switch active task** (pick from the progress-annotated list → `gate.py task use <slug> --project "$PAPER"`)
- **`[3]` Update paper settings** (language, beginner/experienced, open/confidential, or refresh quiet-focus guardrails via `gate.py init`)
