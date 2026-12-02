---
topic: "<kebab-case-subfield-folder, e.g., atmosphere | general | your-physics-subfield>"
slug: "<kebab-case-pack-name>"
kind: "<constraint-pack | utility>"
title: "<Concise Subfield Physics Constraint or Utility Pack Title>"
summary: "<1-sentence description of when /physgate should offer or run this pack>"
keywords: ["<keyword1>", "<keyword2>", "<keyword3>"]
author: "<github-handle or local-private>"
---

# Domain Physics Pack: `<Title>`

## 1. Scope & Recurring AI Failure Modes in This Subfield
- **Applicable Physical Systems**: `<Equations, geometries, or regimes covered>`
- **Typical Silent AI Bugs**:
  1. `<e.g., Forgetting metric/volume weights or operator Hermiticity>`
  2. `<e.g., Mixing unit systems or Fourier/phase normalization factors>`
  3. `<e.g., Using non-conservative differencing across discontinuities>`

---

## 2. Must-Ask Socratic Questions for `Task 1` (Stages 1–2)
1. **Convention / Unit Question**:
   - *Technical*: `<Exact mathematical/unit convention that must be pinned down>`
   - *Plain-Language*: `<Intuitive physical meaning of choosing one convention vs. another>`
2. **Boundary / Regime Question**:
   - *Technical*: `<Boundary condition, gauge choice, or closure regime>`
   - *Plain-Language*: `<How edges or extreme regimes behave physically>`

---

## 3. Candidate Physical Conditions for `Task 2` (`SPEC.md` & `tests/test_physics.py`)
- **Hard Bounds & Positivity**: `<e.g., eigenvalues/probabilities/densities >= 0, causal bounds>`
- **Conservation Laws & Symmetries**: `<Exact integral/trace/symplectic/reciprocity invariant and coordinate weight>`
- **Simple Special-Case Checks *(Analytical Limits)***: `<Exact closed-form limit when coupling/potential/source -> 0>`
- **Nudge-Input Direction Checks *(Physical Monotonicity)***: `<Required response sign when nudging control parameter>`

```python
# Reusable pytest assertion skeleton (human must audit tolerances & formulas before locking!)
def test_subfield_invariant_example(solver_fn):
    ...
```

---

## 4. Must-Probe Tricky Regimes & Mutations for `Task 3` (Blank Examiner)
- **Recommended Code Mutants**: `<Realistic subfield bugs to inject into temp copies to verify tests fail>`
- **Demanding Legal Exam Inputs**: `<Stiff ratios, near-singular coordinates, degenerate eigenvalues, or boundary jumps>`

---

## 5. External Library & Discretization Gotchas for Stage 7 (`🛑 GATE 5`) & Equation X-Ray
| Library / Operator | Common Default Trap | Required Physical Check |
| :--- | :--- | :--- |
| `<e.g., FFT / eigh / solve_ivp>` | `<Hidden normalization, sorting, or rtol/atol default>` | `<How to verify against paper convention>` |
