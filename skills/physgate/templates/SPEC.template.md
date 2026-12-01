# SPEC.md — Sanitized Frozen Task Specification Contract (PhysGate)

- **Task Title**: `<Scientific micro-task title>`
- **Frozen Timestamp**: `<YYYY-MM-DD HH:MM:SS>`
- **Approval Status**: `FROZEN AT STAGE 3c (Explicitly signed off by the human researcher)`

> **Immutability & Sanitization Clause**: This contract is frozen at Stage 3c with self-contained, sanitized scientific decisions (`Public` or `Sanitized` entries only—zero private chat dumps, zero credentials, zero restricted filenames, paths, or embargoed titles; any restricted source filenames stay strictly in local gitignored `.physgate_local/withheld.md`). Except for explicit human amendments appended to Section 6 during Stage 7, the executor AI is strictly prohibited from altering scope, swapping physical approximations, or loosening any a priori test tolerance after inspecting runtime results.

---

## 1. Scientific Micro-Task Scope

- **Core Scientific / Computational Question**: `<One-sentence precise definition of the micro-task>`
- **Public Solver Interface**: `<Single concise module name, public function signature, and exact output keys/units>`
- **In-Scope**:
  - `<In-scope deliverable 1>`
  - `<In-scope deliverable 2>`
- **Out-of-Scope**:
  - `<Explicitly excluded items to prevent scope creep>`

---

## 2. Sanitized Source Anchors (`Public` / `Sanitized` Only)

> **Zero-Leakage Rule**: Never place restricted file paths, private filenames, or embargoed manuscript titles in this table. Represent any restricted source with one anonymous placeholder line (e.g., `1 restricted input replaced by synthetic fixture F1`), keeping actual paths solely in local gitignored `.physgate_local/withheld.md`.

| Category | Public Citation or Anonymous Fixture Label | Key Equation Numbers / Schema | Units & Coordinate Conventions | Class (`Public` / `Sanitized`) |
| :--- | :--- | :--- | :--- | :---: |
| Reference 1 | `<Public citation, OR "1 restricted reference — equations transcribed below">` | `<e.g., Eq. (10), p. 1047>` | `<e.g., T: K, p: hPa>` | `<Public / Sanitized>` |
| Input Data 1 | `<Public dataset, OR "1 restricted input replaced by synthetic fixture F1">` | `<Variables, dimensions, resolution>` | `<Units & missing-value sentinel>` | `<Public / Sanitized>` |

---

## 3. Human-Approved Assumptions & Literature Conflict Rulings

| ID | Decision Point / Literature Conflict / Hidden Assumption | Sanitized Human Ruling (Round Ref) | Mathematical & Code Realization |
| :--- | :--- | :--- | :--- |
| `A-01` | `<e.g., Steady-state / hydrostatic balance / latent heat treatment>` | `<Sanitized ruling, e.g., Round 1 Q1>` | `<Exact equation term & parameter values>` |
| `A-02` | `<e.g., Grid resolution & cross-level interpolation scheme>` | `<Sanitized ruling, e.g., Round 1 Q2>` | `<e.g., linear interpolation in ln(p)>` |
| `A-03` | `<e.g., Unit conflict ruling / NaN & no-solution behavior>` | `<Sanitized ruling, e.g., Round 2 Q1>` | `<Exact conversion factor & None/NaN/exception rule>` |

---

## 4. Final Research Design (Dual Registers)

### 4.1 Technical Specification
`<Complete, rigorous scientific computation pipeline: input preprocessing & unit standardization -> core governing equations & discretization -> step-by-step solver algorithm -> boundary & singularity handling -> output quantities & diagnostics>`

### 4.2 Concise Plain-Language Summary
`<Crisp, intuition-first summary of "what inputs go in -> what core physical steps we compute -> what outputs come out" so domain intuition aligns 1-to-1 with technical details>`

### 4.3 Rejected Alternatives & Rationale
- **Alternative 1**: `<Brief description of rejected route>` — **Why rejected**: `<Rationale grounded in approved assumptions and verification requirements>`
- **Alternative 2** (if applicable): `<Brief description>` — **Why rejected**: `<Rationale>`

---

## 5. First-Principles Physics Constraints & Automated Test Anchors

> **Mandatory Enforcement & Anti-Rubber-Stamp Terms**:
> 1. Every `PC-XX` row below must be implemented as an executable, fresh-execution automated test returning a non-zero exit code on failure (default path: `tests/test_physics_constraints.py`), **mandating synthetic, analytical, or public fixtures whenever real inputs are restricted**;
> 2. Reference ground truths must derive from **independent analytical limits, idealized extreme regimes, convergence/symmetry checks (when applicable), conservation identities, physical inequalities, published benchmarks, or independent differential formulations**, with independence tier explicitly documented—never test the solver against its own output or reuse stale cached artifacts;
> 3. Re-run the entire table freshly after Stage 4, Stage 6, and Stage 7, and pair with researcher-held private holdout tests (`.physgate_local/holdout/`) plus human code reading at Stage 6.

| Constraint ID | Constraint Name & Independence Tier | Physical Meaning (Technical + Plain-Language) | Test Case Construction & Exact Mathematical Criterion | A Priori Strict Tolerance | Automated Test Script & Function |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `PC-01` | `<e.g., Units, Bounds & Order of Magnitude [Physical Inequality]>` | `<Technical + Plain-Language>` | `<Synthetic/public input + bounds inequality>` | `<e.g., 0 <= Y < Y_max, finite>` | `<tests/test_physics_constraints.py::test_pc01_...>` |
| `PC-02` | `<e.g., Known-Answer Extreme / Analytical Limit [Exact Truth]>` | `<Technical + Plain-Language>` | `<Both pointwise profile & integral assertions>` | `<e.g., max\|ΔT\| < 1e-12 K and \|err\| < 1e-10>` | `<tests/test_physics_constraints.py::test_pc02_...>` |
| `PC-03` | `<e.g., Published Benchmark / Independent ODE Check>` | `<Technical + Plain-Language; note shared vs. independent assumptions>` | `<Published reference table or independent solver comparison>` | `<A priori theoretical error bound>` | `<tests/test_physics_constraints.py::test_pc03_...>` |
| `PC-04` | `<e.g., Physical Perturbation Monotonicity [Thermodynamic Law]>` | `<Technical + Plain-Language>` | `<Sign and magnitude of response under controlled perturbation>` | `<e.g., ΔY > 0 within expected scale>` | `<tests/test_physics_constraints.py::test_pc04_...>` |

---

## 6. Stage 7 Human Amendments & Revision Log

> *At initial freeze (Stage 3c), this section is marked `None (Initial Freeze)`. Only when the human researcher introduces supplementary physical conditions or revisions in Stage 7 are sanitized entries appended here alongside matching fresh automated tests.*

| Timestamp | Amendment ID | Sanitized Human Supplementary Condition / Revision (Round Ref) | Added / Updated Test Criterion & Function |
| :--- | :--- | :--- | :--- |
| `<Initial Freeze>` | `—` | `None (Initial Freeze)` | `—` |
