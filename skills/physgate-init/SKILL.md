---
name: physgate-init
description: "Initialize a paper workspace (language, beginner guide, default-mute other skills) & manage isolated tasks. Manual command only."
disable-model-invocation: true
argument-hint: "[optional: task-slug or 'settings']"
---

# `/physgate-init` — Paper Workspace Init & Task Panel

Capture `PAPER="$PWD"`; resolve `GATE` to sibling `physgate-build/scripts/gate.py` (pass `--project "$PAPER"` everywhere; never run blocking shell TTY prompts).
Run `python3 "$GATE" task list --project "$PAPER"` and `python3 "$GATE" probe-cli` first.

- **If `initialized: false`**: Ask in one combined turn (then end turn): (1) language (`zh`/`en`), (2) level (`beginner`/`experienced`), (3) mode (`open`/`confidential`). On reply, run `python3 "$GATE" init --lang <l> --level <lv> --mode <m> --project "$PAPER"`. If `beginner`, run `python3 "$GATE" guide --lang <l>` and display it; if `experienced`, print a 2-line summary. Invite `/physgate-design`.
- **If `initialized: true`**: Show defaults + every task's live progress label from `task list`, and offer `[1]` `task new <slug>`, `[2]` `task use <slug>`, `[3]` update settings via `gate.py init`.
