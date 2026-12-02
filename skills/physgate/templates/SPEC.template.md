# SPEC.md — Frozen Physical Conditions & Test Contract (Task 2 Deliverable)

- **Task Title**: `<Scientific micro-task title>`
- **Confidentiality Mode**: `<Open Research | Confidential Sanitized>`
- **Locked Test File**: `tests/test_physics.py` *(SHA-256 recorded in `.physgate_local/test_physics.sha256` prior to solver coding)*
- **Frozen Timestamp**: `<YYYY-MM-DD HH:MM:SS>`

> **Test-First Iron Rule**: Every physical condition below was explicitly decided by the human researcher, and `tests/test_physics.py` was written or rigorously audited line-by-line by the human **before** solver implementation. AI is strictly prohibited from modifying locked tests while implementing the solver.

---

## 1. Public Solver Interface & Governing Equations

- **Solver Module & Function Signature**: `<e.g., solver.py :: solve_system(...) -> dict>`
- **Governing Equations & Constants (`A-01..N`)**:
  - `A-01`: `<Exact equation, constants, coordinate Jacobians, and units>`
  - `A-02`: `<Boundary conditions, discretization requirements, and NaN/no-solution rules>`

---

## 2. Human-Approved Physical Conditions & Locked Test Suite (`PC-01..N`)

| ID | Check Category | Physical Meaning (Technical + Plain-Language) | Exact Mathematical Criterion & Setup | Tolerance | Locked Test Function |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `PC-01` | `<Units, Bounds & Positivity>` | `<Technical + Plain>` | `<Input setup + physical inequality>` | `<e.g., >= 0, finite>` | `tests/test_physics.py::test_pc01_...` |
| `PC-02` | `<Conservation & Symmetries>` | `<Technical + Plain>` | `<Closed-domain conserved integral>` | `<e.g., rel_err < 1e-10>` | `tests/test_physics.py::test_pc02_...` |
| `PC-03` | `<Simple Special-Case Check [Analytical Limit]>` | `<Technical + Plain>` | `<Zero-coupling / uniform exact formula>` | `<e.g., max_err < 1e-12>` | `tests/test_physics.py::test_pc03_...` |
| `PC-04` | `<Grid / Step Convergence>` | `<Technical + Plain>` | `<Step halving O(h^p) or reference table>` | `<e.g., ratio >= 3.8>` | `tests/test_physics.py::test_pc04_...` |
| `PC-05` | `<Nudge-Input Direction Check [Physical Monotonicity]>` | `<Technical + Plain>` | `<Controlled parameter nudge -> sign>` | `<e.g., delta > 0>` | `tests/test_physics.py::test_pc05_...` |
