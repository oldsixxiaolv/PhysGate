---
name: physgate-design
description: "Task 1: 1-2 turn AI-interviewed physics spec -> physics.yaml (default) or DESIGN.md (--strict). Add 'c' for confidential. Manual command only."
disable-model-invocation: true
argument-hint: "[optional: c|confidential] [optional: --strict] [optional: task-slug] [problem or paper notes]"
---

# `/physgate-design` — AI-Interviewed `physics.yaml` Spec (Default) & `--strict` Design

**Zero solver or test code here.** Capture `PAPER="$PWD"`, resolve sibling `gate.py`, run `task list --project "$PAPER"` and `packs --project "$PAPER"` (`Read` any matching `.pack.md`).
In initialized workspaces, scope to `physgate/<slug>/` (create/select task if needed, listing live progress); standalone uses project root. If confidential, ask pre-read clearance before opening unpublished workspace files.

1. **Default Mode — Fast 1–2 Turn Interview -> `physics.yaml`**:
   - **Turn 1 (`🛑 GATE 1` — End Turn)**: Seed with matching domain-pack defaults and ask 2–4 concise **Technical + Plain-Language** questions (structured defaults welcome for standard units, signs, BCs, tolerance tier, and data conventions; log Q&A in `.physgate_local/tasks/<slug>/QA_RAW.md` if task-scoped).
   - **Turn 2 (`🛑 GATE 2` — End Turn)**: Draft a 6-section `physics.yaml` (`$schema` header, `schema_version: "1.0"`, `target`, `quantities`, `conventions`, `validity.boundary_rejects` using `raises:`, `invariants`, `limits`, `numerics` with `tolerance_tier` & `library_traps`) plus a plain-language summary. Only on the next turn after explicit approval, write `<task_root>/physics.yaml`, run `python3 "$GATE" spec-validate <task_root>/physics.yaml --project "$PAPER"`, and invite `/physgate-build`.
2. **`--strict` Publication Mode**: Conduct 1–3 rounds of open-ended Socratic Q&A (`GATE 1`), also save `<task_root>/DESIGN.md` (Problem & Units, `A-01..N`, Technical + Plain Design, Rejected Alternatives) after `GATE 2` approval alongside `physics.yaml`, then invite `/physgate-build`.
