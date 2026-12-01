# TICKETS.md — Lightweight Vertical Slicing & Worktree Isolation Plan (PhysGate Task Graph)

- **Linked Contract**: [`./SPEC.md`](./SPEC.md)
- **Integration Branch**: `<e.g., physgate/ar-moisture-audit>`
- **Frozen Baseline Commit**: `<commit SHA containing sanitized SPEC.md and TICKETS.md (keeping .physgate_local/ out of Git by default)>`

> **Slicing & Isolation Iron Rule**: Decompose strictly into **2–4** (2, 3, or 4—never more than 4, and never trivial config-only tickets) vertical slices with explicit blocking edges (`Blocked by`). Implement and verify each slice inside its own dedicated `git worktree` and branch created from the frozen baseline commit, keeping private transcripts, raw logs, and restricted datasets strictly out of Git.

---

## Dependency Topology (Task Graph — Fill for Actual 2–4 Slices)

```text
# Pattern A (Minimal 2-slice): [Ticket 01: Core physics solver + env deps] ──▶ [Ticket 02: Non-circular PC-01..N tests + local run/summary]
# Pattern B (Standard 3-slice): [Ticket 01: Core solver] & [Ticket 02: Independent physics tests] ──▶ [Ticket 03: Target run, plots & sanitized summary]
<Draw the actual 2–4 slice dependency graph for this task here>
```

---

## Ticket 01: `<Short slice title, e.g., Environment Spec, Input Standardization & Core Physics Solver>`

- **Blocked by**: `None (Ready to start immediately)`
- **Dedicated Worktree & Branch**: `.worktrees/t1-<slug>` / `physgate/t1-<slug>`
- **Contract References**: `SPEC.md` Section `<X>`; Assumptions `<A-01..>`
- **End-to-End Deliverable**:
  `<Declare reproducible dependencies (requirements.txt / pyproject.toml) and implement the callable slice from standardized inputs to physical outputs>`
- **Acceptance Criteria**:
  - [ ] Runtime dependencies explicitly declared; unit conversions, coordinate alignment, and edge/no-solution handling strictly match `SPEC.md` (never use `0` as a sentinel for undefined physical quantities)
  - [ ] Core physics module is independently callable and returns clearly unit-annotated outputs
  - [ ] Verified inside its isolated worktree and cleanly merged into the integration branch (no restricted data committed)

---

## Ticket 02: `<Short slice title, e.g., PC-01..PC-XX Non-Circular Automated Physics Test Suite>`

- **Blocked by**: `<None or Ticket 01>`
- **Dedicated Worktree & Branch**: `.worktrees/t2-<slug>` / `physgate/t2-<slug>`
- **Contract References**: `SPEC.md` Section 5, all constraints `<PC-01 .. PC-XX>`
- **End-to-End Deliverable**:
  `<Implement every frozen physical constraint from SPEC.md as an executable non-zero-exit test script in tests/test_physics_constraints.py using synthetic/public fixtures whenever real datasets are restricted>`
- **Acceptance Criteria**:
  - [ ] Every `PC-XX` in `SPEC.md` has a dedicated automated test function with tolerances exactly matching the frozen contract
  - [ ] All reference truths derive from independent analytical limits, conservation laws, published benchmarks, or independent differential checks (zero circular self-testing, zero vacuous passes)

---

## Ticket 03 (*Retain Ticket 03 / Ticket 04 as needed; total strictly 2–4*): `<Target Execution, Dynamic Plots & Local Empirical Verification>`

- **Blocked by**: `Ticket 01`, `Ticket 02`
- **Dedicated Worktree & Branch**: `.worktrees/t3-<slug>` / `physgate/t3-<slug>`
- **Contract References**: Full `SPEC.md` closure
- **End-to-End Deliverable**:
  `<Run target cases to produce results and diagnostic figures (test status/metrics on plots must be computed dynamically, never hardcoded), save full raw logs under .physgate_local/logs/, generate a sanitized test summary, and remove temporary worktrees>`
- **Acceptance Criteria**:
  - [ ] First-pass results/figures generated; all `PC-XX` automated physics tests empirically `PASS`; raw terminal log saved locally to `.physgate_local/logs/physics_test_stage4.log` (gitignored) and sanitized pass summary prepared
  - [ ] All slice branches merged back into the integration branch and all `.worktrees/*` directories cleanly removed
