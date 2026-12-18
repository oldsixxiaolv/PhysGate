---
name: physgate-init
description: "Initialize a research workspace for the default 3-step physics.yaml workflow (or --strict publication mode) & manage isolated tasks. Manual command only."
disable-model-invocation: true
argument-hint: "[optional: task-slug or 'settings']"
---

# `/physgate-init` — Workspace Init & Task Panel

Capture `PAPER="$PWD"`; resolve `GATE` to sibling `physgate-build/scripts/gate.py` (or `physgate` on `$PATH`; pass `--project "$PAPER"` everywhere; never run blocking shell TTY prompts).
Run `python3 "$GATE" task list --project "$PAPER"` and `python3 "$GATE" probe-cli` first.

- **If `initialized: false`**: Ask in one combined turn (then end turn): (1) language (`zh`/`en`), (2) level (`beginner`/`experienced`), (3) profile (`default` = fast 3-step `physics.yaml` workflow, or `strict` = 7-stage publication audit), (4) mode (`open`/`confidential`), and whether to opt in to `--quiet-focus` workspace skill-muting (default OFF). On reply, run `python3 "$GATE" init --lang <l> --level <lv> --profile <p> --mode <m> [--quiet-focus] --project "$PAPER"`. If `beginner`, run `python3 "$GATE" guide --lang <l>` and display it; if `experienced`, print a 2-line summary. Invite `/physgate-design` (or `physgate spec-init physics.yaml`).
- **If `initialized: true`**: Show defaults + every task's live progress label from `task list`, and offer `[1]` `task new <slug>`, `[2]` `task use <slug>`, `[3]` update settings via `gate.py init`.
