---
name: physgate-design
description: "Task 1: Socratic alignment on physics assumptions, units & BCs -> DESIGN.md (add 'c' for confidential). Manual command only."
disable-model-invocation: true
argument-hint: "[optional: c|confidential] [optional: task-slug] [problem or paper notes]"
---

# `/physgate-design` — Task 1: Socratic Alignment & Research Design (Stages 1–2)

**Goal**: Surface unstated modeling ambiguities, literature conflicts, coordinate Jacobians, and unit traps in the **user's language**—letting **the human decide every physical convention**—and save **`DESIGN.md`**. **Write zero solver or test code here.**

- **Manual-Only & `$GATE` Resolution (CWD-Safe)**: Run only when explicitly invoked (`/physgate-design` or `/physgate:physgate-design`). Capture `PAPER="$PWD"` and resolve `GATE` to the installed sibling `physgate-build/scripts/gate.py` (via `${CLAUDE_SKILL_DIR}/../physgate-build/scripts/gate.py` or skill catalog path; `py -3` on Windows if needed). Always pass `--project "$PAPER"`; refuse to proceed if `"$GATE"` is missing.
- **Task Scope (Way A — Multi-Task Paper Isolation)**: Run `python3 "$GATE" task list --project "$PAPER"` first.
  - If `initialized: true`: honor saved `language` and `mode` (`confidential` auto-activates Confidential Mode). If the researcher passed `<task-slug>`, activate/create it (`gate.py task new/use <slug> --project "$PAPER"`). If `active_task` is already an `Empty (New)` task (e.g., just created in `/physgate-init`), announce and use it directly without re-asking. Otherwise present a 1-step choice card and wait: **`[1]` Create a new isolated small task** (`gate.py task new <slug> --project "$PAPER"`) OR **`[2]` Continue / revise an existing task** — **always listing every existing task with its live progress label** (e.g., `radiation-slab [Closed (Gate 5 ✓)]`, `boundary-layer [Tests Locked (Stage 3b-4) *active]`). Write `QA_RAW.md` to `.physgate_local/tasks/<slug>/QA_RAW.md` and `DESIGN.md` to `physgate/<slug>/DESIGN.md` (never silently copying assumptions or units from sibling tasks).
  - If `initialized: false` (standalone folder): `<task_root>` = `<project_root>` (`DESIGN.md` and `.physgate_local/QA_RAW.md`).
- **Confidentiality**: Default is Open Research (or `paper.json`'s `mode`). If `c`/`confidential` is active or unpublished/restricted data is mentioned, `Read` [`../physgate-audit/references/confidential-mode.md`](../physgate-audit/references/confidential-mode.md) **before** opening workspace files.
- **Pack Lookup**: Run `python3 "$GATE" packs --project "$PAPER"` once; match on `topic` / `keywords`, **`Read` any matching `.pack.md` at its `path`**, and fold its *Must-Ask Socratic Questions* into Stage 1.

## 1. Stage 1: Dual-Register Open Questioning (`🛑 GATE 1`)
- Present **2–5 open-ended plain-text questions per round (1–3 rounds)**—never multiple-choice menus and never nudging with a "Recommended default" (zero blocking TTY shell prompts):
  ```markdown
  ### Q<n>: <Short Title>
  - **Technical**: Exact equation variant, unit system (SI/CGS/natural), coordinate Jacobian ($r$, $r^2\sin\theta$), boundary operator, discretization/formal order (if ODE/PDE), or singularity rule (`NaN`/exception, never `0.0` sentinel).
  - **Plain-Language**: Intuitive physical mechanism and how competing choices alter behavior.
  ```
- Append Q&A rounds to the task's `QA_RAW.md` and **stop at `🛑 GATE 1` (end the turn)** after each round until the researcher settles all branches.

## 2. Stage 2: Approve & Save `DESIGN.md` (`🛑 GATE 2`)
1. Draft the **Research Design** in chat (`Technical Specification` + `Plain-Language Summary` + `Rejected Alternatives`) and **stop at `🛑 GATE 2` (end the turn)** for approval or revision. Do **not** write `DESIGN.md` in the turn that asks.
2. On the subsequent turn after explicit approval, write `<task_root>/DESIGN.md` (sanitized if Confidential) using this exact structure, then invite the researcher to run `/physgate-build`:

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
<Governing equations -> coordinate weights & BCs -> numerical scheme & formal order -> NaN/singularity handling>
### 3.2 Plain-Language Summary
<Intuitive physical mechanism from inputs to outputs>

## 4. Rejected Alternatives & Rationale
- <Alternative> — **Why rejected**: <physical or numerical reason>
```
