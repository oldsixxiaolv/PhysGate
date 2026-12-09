---
name: physgate-init
description: "Initialize a paper workspace (language, beginner guide, default-mute other skills) & manage isolated tasks."
disable-model-invocation: true
argument-hint: "[optional: task-slug or 'settings']"
---

# `/physgate-init` — Paper Workspace Init & Isolated Task Panel

**Goal**: Turn the current **paper folder** into a distraction-free PhysGate workspace (default-muting non-`physgate-*` skills from auto-triggering while still allowing explicit manual invocation) and manage isolated per-task folders under `physgate/<task-slug>/` without altering your paper's `src/` or `data/` layout.

- **UI Rule**: Never run blocking shell TTY prompts (`read`, `select`, `fzf`); use clickable choice cards (`ask_question` / `AskUserQuestion`) or numbered Markdown options.
- **Inspect First**: Run `python3 ../physgate-build/scripts/gate.py task list` (relative to this skill directory) to check whether this folder is already initialized and list any existing tasks with live progress.

## 1. First-Time Paper Workspace Setup (`initialized: false`)
Ask **one concise combined turn** covering:
1. **Language**: `中文` (`zh`) or `English` (`en`).
2. **Experience Level**: `新手 / Beginner` (show a concise 1-screen quick-start guide) or `老手 / Experienced` (skip tutorial).
3. **Default Paper Mode**: `Open Research` (`open`) or `Confidential` (`confidential` — unpublished/embargoed paper; automatically enforces [`../physgate-audit/references/confidential-mode.md`](../physgate-audit/references/confidential-mode.md) on every task in this paper without retyping `c`).

After the researcher answers:
1. Run `python3 ../physgate-build/scripts/gate.py init --lang <zh|en> --level <beginner|experienced> --mode <open|confidential>` in the background.
   - This safely writes/updates only the delimited `<!-- PHYSGATE:START --> ... <!-- PHYSGATE:END -->` quiet-focus guardrail in `AGENTS.md`, `CLAUDE.md`, and `GEMINI.md` (preserving any existing user rules), sets `.gitignore` for `.physgate_local/` and `.worktrees/`, and creates `physgate/` + `.physgate_local/paper.json`.
2. **If Beginner (`beginner`)**, display a **1-screen quick-start guide** in the chosen language covering:
   - **Paper Folder = Boundary, `physgate/<task>/` = Isolated Small Tasks**: Each small physics task keeps its own `DESIGN.md`, `SPEC.md`, `AUDIT_REPORT.md`, `tests/test_physics.py`, and SHA-256 lock so sibling tasks never overwrite or silently leak units/assumptions into each other.
   - **Core Loop (5 Commands · 5 Stop Gates)**: `/physgate-design` (`STOP GATE 1 & 2`) → `/physgate-build` (`STOP GATE 3a / 3b`: human locks SHA-256 tests BEFORE coding) → `/physgate-audit` (`STOP GATE 4 / 5`: independent Blank Examiner + human code reading) → `/physgate-packs` (manual cross-paper distillation of verified physics pitfalls).
   - **Quiet Focus Active**: Other skills will not auto-interrupt here unless you explicitly invoke them (e.g., `/arxiv`, `/paper-compile`).
3. **If Experienced (`experienced`)**, skip the tutorial and print a 2-line confirmation (`Paper initialized · Quiet focus active · Mode: <mode>`).
4. Invite the researcher to run `/physgate-design` (which immediately offers creating Task 1) or optionally name their first task right now (`gate.py task new <slug>`).

## 2. Re-Entering an Initialized Paper Folder (`initialized: true`)
Do **not** repeat the onboarding questionnaire. Display the current paper defaults (`language`, `mode`, `active_task`) and every existing task from `gate.py task list` **with its live progress label** (e.g., `radiation-slab — Closed (Gate 5 ✓)`, `boundary-layer — Tests Locked (Stage 3b-4) *active`), then offer:
- **`[1]` Create a new isolated small task** (`gate.py task new <kebab-slug>`, then invite `/physgate-design`)
- **`[2]` Switch active task** (pick from the progress-annotated list → `gate.py task use <slug>`)
- **`[3]` Update paper settings** (language, beginner/experienced, open/confidential, or refresh quiet-focus guardrails via `gate.py init`)
