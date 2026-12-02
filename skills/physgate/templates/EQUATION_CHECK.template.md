# EQUATION_CHECK.md — Code-to-Equation Reverse X-Ray (`general/equation-xray` Pack Deliverable)

- **Inspected Code File(s)**: `<e.g., solver.py>`
- **Compared Theoretical Target**: `<SPEC.md / paper citation / user equations, or "Standalone code inspection">`
- **Timestamp**: `<YYYY-MM-DD HH:MM:SS>`

> **Method**: Reconstructed strictly from the actual array arithmetic, index stencils, constants, and library calls in the code—ignoring comments and variable-name claims.

---

## 1. Reconstructed Governing Equations (`Code -> Mathematics`)

| Code Span (`file:line`) | Actual Mathematical Expression Computed by Code | Intended Physical Term | Fidelity Verdict |
| :--- | :--- | :--- | :---: |
| `<solver.py:L..-L..>` | `$<Exact LaTeX reconstructed from code>$` | `<Physical meaning>` | `<EXACT / DISCREPANCY>` |

---

## 2. Constants & Dimensional Consistency Table

| Identifier / Literal (`file:line`) | Numerical Value in Code | Inferred Physical Unit | Term Dimensional Check |
| :--- | :---: | :---: | :---: |
| `<e.g., HBAR (L12)>` | `<value>` | `<unit>` | `<Consistent / Mismatch>` |

---

## 3. Silent Approximations & Discretization Assumptions Found in Code

- `<e.g., Assumes uniform grid spacing dx in finite difference at L48>`
- `<e.g., Explicit forward step requires CFL dt <= ... not checked at runtime>`

---

## 4. External Library & Built-In Call Behavior Table

| Call | `file:line` | Axis / Dim | Sign / Normalization Convention | Boundary Stencil | NaN / Extrapolation Behavior |
| :--- | :---: | :---: | :--- | :--- | :--- |
| `<e.g., np.fft.rfft>` | `<L..>` | `<axis=-1>` | `<Unnormalized forward, 1/N on irfft>` | `<Periodic>` | `<Propagates NaN>` |
