---
name: physgate-design
description: "Task 1: Socratic alignment on physics assumptions, units & BCs -> DESIGN.md (add 'c' for confidential). Manual command only."
disable-model-invocation: true
argument-hint: "[optional: c|confidential] [optional: task-slug] [problem or paper notes]"
---

# `/physgate-design` — Socratic Alignment & `DESIGN.md` (Stages 1–2)

**Zero solver or test code here.** Capture `PAPER="$PWD"`, resolve sibling `gate.py`, run `task list --project "$PAPER"` and `packs --project "$PAPER"` (`Read` any matching `.pack.md`).
In initialized papers, scope to `physgate/<slug>/` (create/select task if needed, listing live progress); standalone uses project root. If confidential, ask pre-read clearance before opening unpublished workspace files.

1. **Stage 1 (`🛑 GATE 1` — End Turn)**: Ask 2–5 open-ended plain-text questions per round (1–3 rounds, never multiple-choice menus or nudged defaults), each with **Technical** (equations, units, Jacobians, BCs, formal order, singularity rules) + **Plain-Language** (physical mechanism). Append Q&A to `.physgate_local/tasks/<slug>/QA_RAW.md`.
2. **Stage 2 (`🛑 GATE 2` — End Turn)**: Draft `DESIGN.md` in chat (Problem & Units, Human-Decided Assumptions `A-01..N`, Technical + Plain-Language Design, Rejected Alternatives). Only on the next turn after explicit approval, write `<task_root>/DESIGN.md` and invite `/physgate-build`.
