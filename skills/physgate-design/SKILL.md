---
name: physgate-design
description: "Task 1: Socratic alignment on physics assumptions, units & BCs -> DESIGN.md (add 'c' for confidential)."
disable-model-invocation: true
argument-hint: "[optional: c|confidential] [problem or paper notes]"
---

# `/physgate-design` — Task 1: Socratic Alignment & Research Design (Stages 1–2)

**Goal**: Surface unstated modeling ambiguities, literature conflicts, coordinate Jacobians, and unit traps in the **user's language**—letting **the human decide every physical convention**—and save **`DESIGN.md`**. **Write zero solver or test code here.**

- **Task Scope (Way A — Paper Workspace Multi-Task Isolation)**: Run `python3 ../physgate-build/scripts/gate.py task list` (relative to this skill directory) first.
  - If `initialized: true` (a paper workspace): honor its saved `language` and `mode` (`confidential` auto-activates Confidential Mode). If the researcher passed a `<task-slug>`, activate/create it (`gate.py task new/use <slug>`). Otherwise present a 1-step choice card: **`[1]` Create a new isolated small task** (propose a kebab-case slug from their problem and run `gate.py task new <slug>`) OR **`[2]` Continue / revise an existing task** — **always listing every existing task together with its live progress label from `gate.py task list`** (e.g., `radiation-slab [Closed (Gate 5 ✓)]`, `boundary-layer [Tests Locked (Stage 3b-4) *active]`). Write this task's `QA_RAW.md` to `.physgate_local/tasks/<slug>/QA_RAW.md` and `DESIGN.md` to `physgate/<slug>/DESIGN.md` (never silently copying assumptions or units from sibling tasks).
  - If `initialized: false` (standalone single-task folder): operate directly at `<project_root>/DESIGN.md` and `.physgate_local/QA_RAW.md` with zero extra ceremony.
- **Confidentiality**: Default is Open Research (or `paper.json`'s `mode`). If `c`/`confidential` is active or unpublished/restricted data is mentioned, `Read` [`../physgate-audit/references/confidential-mode.md`](../physgate-audit/references/confidential-mode.md) **before** opening workspace files.
- **Pack Lookup**: Run `python3 ../physgate-build/scripts/gate.py packs` once; if any `.pack.md` matches the subfield, fold its *Must-Ask Socratic Questions* into Stage 1.

## 1. Stage 1: Dual-Register Open Questioning (`🛑 GATE 1`)
- Present **2–5 open-ended plain-text questions per round (1–3 rounds)**—never multiple-choice menus and never nudging with a "Recommended default" (zero blocking TTY shell prompts):
  ```markdown
  ### Q<n>: <Short Title>
  - **Technical**: Exact equation variant, unit system (SI/CGS/natural), coordinate Jacobian ($r$, $r^2\sin\theta$), boundary operator, or singularity rule (`NaN`/exception, never `0.0` sentinel).
  - **Plain-Language**: Intuitive physical mechanism and how competing choices alter behavior.
  ```
- Append Q&A rounds to the task's `QA_RAW.md` (`.physgate_local/tasks/<slug>/QA_RAW.md`, or `.physgate_local/QA_RAW.md` in standalone mode) and **stop at `🛑 GATE 1`** after each round until the researcher settles all branches.

## 2. Stage 2: Approve & Save `DESIGN.md` (`🛑 GATE 2`)
1. Draft the **Research Design** in chat (`Technical Specification` + `Plain-Language Summary` + `Rejected Alternatives`) and **stop at `🛑 GATE 2`** for approval or revision.
2. Once approved, write `<task_root>/DESIGN.md` (`physgate/<slug>/DESIGN.md`, or `<project_root>/DESIGN.md` in standalone mode; sanitized if Confidential) using this exact structure, then invite the researcher to run `/physgate-build`:

```markdown
# DESIGN.md — Approved Physics Research Design (Task 1)
- **Task**: <title> | **Mode**: <Open | Confidential Sanitized> | **Approved**: <YYYY-MM-DD>

## 1. Problem & Units
- **Question**: <one-sentence physical goal>
- **Inputs & Units**: <variables, shapes, coordinates, exact units>
- **Outputs & Units**: <quantities, shapes, exact units>

## 2. Human-Decided Assumptions (`A-01..N`)
| ID | Ambiguity / Regime Choice | Human Ruling | Exact Mathematical Realization |
| :--- | :--- | :--- | :--- |

## 3. Dual-Register Design
### 3.1 Technical Specification
<Governing equations -> coordinate weights & BCs -> numerical scheme -> NaN/singularity handling>
### 3.2 Plain-Language Summary
<Intuitive physical mechanism from inputs to outputs>

## 4. Rejected Alternatives & Rationale
- <Alternative> — **Why rejected**: <physical or numerical reason>
```
