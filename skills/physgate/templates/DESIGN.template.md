# DESIGN.md — Approved Physics Research Design (Task 1 Deliverable)

- **Task Title**: `<Concise scientific micro-task title>`
- **Confidentiality Mode**: `<Open Research | Confidential Sanitized>`
- **Approved Timestamp**: `<YYYY-MM-DD HH:MM:SS>`

> **Purpose**: Standalone research design artifact produced by `/physgate` **Task 1 (Stages 1–2)**. Ready for researcher use, manuscript notes, or direct handoff into **Task 2 (Stages 3–4)**.

---

## 1. Problem Definition & Target Outputs

- **Core Physical / Computational Question**: `<One-sentence definition>`
- **Inputs & Physical Units**: `<Variables, shapes, coordinate system, and exact units>`
- **Target Outputs & Physical Units**: `<Output quantities, shapes, and exact units>`

---

## 2. Human-Decided Modeling Assumptions (`A-01..N`)

| ID | Ambiguity / Literature Conflict / Regime Choice | Human Ruling | Exact Mathematical Realization |
| :--- | :--- | :--- | :--- |
| `A-01` | `<e.g., Steady-state vs. transient / linear vs. nonlinear>` | `<Decided by researcher>` | `<Exact equation term & constants>` |
| `A-02` | `<e.g., Coordinate metric/Jacobian & boundary conditions>` | `<Decided by researcher>` | `<Exact boundary & metric expression>` |

---

## 3. Dual-Register Research Design

### 3.1 Technical Specification
`<Step-by-step mathematical & numerical formulation: input standardization -> governing equations -> discretization / quadrature / ODE scheme -> singularity & missing-value handling -> outputs>`

### 3.2 Plain-Language Physical Summary
`<Intuitive physical narrative: what physical mechanism transforms the inputs into the outputs, stripped of heavy notation>`

---

## 4. Rejected Alternatives & Rationale

- **Alternative 1**: `<Competing approximation or numerical shortcut>` — **Why rejected**: `<Physical or accuracy reason>`
