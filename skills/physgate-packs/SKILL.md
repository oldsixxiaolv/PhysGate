---
name: physgate-packs
description: "Domain & Topic Packs: run Equation X-Ray / Atmosphere or create local/PR physics packs."
disable-model-invocation: true
argument-hint: "[optional: run|create] [pack name or target file]"
---

# `/physgate-packs` — Domain & Topic Packs

**Goal**: Run shipped or local `.pack.md` verification/constraint packs, or distill recurring pitfalls in your physics subfield into a **100% portable, self-contained** `.pack.md` saved privately on your machine or submitted via GitHub PR.

## 1. Shipped Packs & Automatic Discovery
Run `python3 ../physgate-build/scripts/gate.py packs` (relative to this skill directory) to list all `.pack.md` packs across:
1. **Project-Private** (`<project_root>/.physgate_local/domain_packs/<topic>/<slug>.pack.md`)
2. **User-Local Library** (clean `$HOME` — macOS `~/Library/Application Support/PhysGate/domain-packs/`, Linux `${XDG_DATA_HOME:-~/.local/share}/physgate/domain-packs/`, Windows `%APPDATA%\PhysGate\domain-packs\`, override via `${PHYSGATE_PACKS_DIR}`)
3. **Bundled Packs** (`./domain-packs/` — zero empty placeholder folders):
   - [`atmosphere/atmospheric-physics.pack.md`](./domain-packs/atmosphere/atmospheric-physics.pack.md) (`constraint-pack`) — Atmospheric psychrometrics ($w$ vs. $q$, pressure $p$), hydrostatic scale-height & Dines energetics, 3D/$f$-plane Coriolis & $\omega$ sign, radiative slab limits, and log-wind roughness bounds.
   - [`general/equation-xray.pack.md`](./domain-packs/general/equation-xray.pack.md) (`utility`) — Prompt-blind Code-to-Equation Reverse X-Ray writing `EQUATION_CHECK.md`.

## 2. Two Actions (Clickable UI Card or Numbered Choice — Zero TTY Prompts)
1. **`[1] Run or Attach an Existing Pack`**:
   - Show discovered packs from `gate.py packs`.
   - For `kind: "utility"` (e.g., `general/equation-xray.pack.md`), `Read` and execute it directly.
   - For `kind: "constraint-pack"` (e.g., `atmosphere/atmospheric-physics.pack.md`), load it and ask whether to continue with `/physgate-design`, `/physgate-build`, or `/physgate-audit`.
2. **`[2] Generate a New Pack From Recurring Subfield Pitfalls`**:
   - Ask 2–4 open questions (`🛑 GATE P1`) capturing kebab-case `<topic>/<slug>`, silent AI failure modes, analytical limits, conservation laws, and library traps—or, **when explicitly requested by the researcher**, distill general domain-level pitfalls from an already-approved `DESIGN.md` / `AUDIT_REPORT.md` in the current paper (stripping paper-specific units, datasets, and private paths; never auto-extracted silently).
   - Draft a **100% self-contained** `.pack.md` (zero relative `../` links, zero private data/paths) and ask the researcher to audit every formula (`🛑 GATE P2`).
   - Ask where to save (`🛑 GATE P3`): **`[1]` Keep Privately** (save to `user_packs_dir` from `gate.py packs` or `.physgate_local/domain_packs/`) OR **`[2]` Save to Repo for PR** (`skills/physgate-packs/domain-packs/<topic>/<slug>.pack.md`).
   - Run `python3 ../physgate-build/scripts/gate.py packs --validate <saved_path>` and confirm `status: "ok"`.

```markdown
---
topic: "<kebab-case-subfield>"
slug: "<kebab-case-pack-name>"
kind: "<constraint-pack | utility>"
title: "<Concise Pack Title>"
summary: "<1-sentence trigger summary>"
keywords: ["<kw1>", "<kw2>"]
author: "<github-handle or local-private>"
---
# Domain Physics Pack: <Title>
# For kind: "constraint-pack" (5 sections):
## 1. Scope & Recurring AI Failure Modes
## 2. Must-Ask Socratic Questions for `/physgate-design` (`Technical` + `Plain-Language`)
## 3. Candidate Physical Conditions for `/physgate-build` (Bounds, Conservation, Analytical Limits, Nudge Signs + runnable `def test_...()` example)
## 4. Must-Probe Tricky Regimes & Mutations for `/physgate-audit` (Blank Examiner)
## 5. External Library & Discretization Gotchas for Stage 7 (`🛑 STOP GATE 5`)
# (For kind: "utility", use: ## 1. Scope & Bugs | ## 2. Standalone Execution Protocol & Deliverable Schema)
```
