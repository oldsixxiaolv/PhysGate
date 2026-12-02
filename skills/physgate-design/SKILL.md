---
name: physgate-design
description: "Task 1: Socratic alignment on physics assumptions, units & BCs -> DESIGN.md (add 'c' for confidential)."
disable-model-invocation: true
argument-hint: "[optional: c|confidential] [problem or paper notes]"
---

# `/physgate-design` — Task 1: Socratic Alignment & Research Design (Stages 1–2)

**Goal**: Surface unstated modeling ambiguities, literature conflicts, coordinate Jacobians, and unit traps in the **user's language**—letting **the human decide every physical convention**—and save **`DESIGN.md`**. **Write zero solver or test code here.**

- **Confidentiality**: Default is Open Research. If the user passed `c`/`confidential` or mentions unpublished/restricted data, `Read` [`../physgate-audit/references/confidential-mode.md`](../physgate-audit/references/confidential-mode.md) **before** opening workspace files.
- **Pack Lookup**: Run `python3 ../physgate-build/scripts/gate.py packs` (relative to this skill directory) once; if any `.pack.md` matches the subfield, fold its *Must-Ask Socratic Questions* into Stage 1.

## 1. Stage 1: Dual-Register Open Questioning (`🛑 GATE 1`)
- Present **2–5 open-ended plain-text questions per round (1–3 rounds)**—never multiple-choice menus and never nudging with a "Recommended default" (zero blocking TTY shell prompts):
  ```markdown
  ### Q<n>: <Short Title>
  - **Technical**: Exact equation variant, unit system (SI/CGS/natural), coordinate Jacobian ($r$, $r^2\sin\theta$), boundary operator, or singularity rule (`NaN`/exception, never `0.0` sentinel).
  - **Plain-Language**: Intuitive physical mechanism and how competing choices alter behavior.
  ```
- Append Q&A rounds to `.physgate_local/QA_RAW.md` and **stop at `🛑 GATE 1`** after each round until the researcher settles all branches.

## 2. Stage 2: Approve & Save `DESIGN.md` (`🛑 GATE 2`)
1. Draft the **Research Design** in chat (`Technical Specification` + `Plain-Language Summary` + `Rejected Alternatives`) and **stop at `🛑 GATE 2`** for approval or revision.
2. Once approved, write `<project_root>/DESIGN.md` (sanitized if Confidential) using this exact structure, then invite the researcher to run `/physgate-build`:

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
