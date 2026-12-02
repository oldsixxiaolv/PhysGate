# TICKETS.md — Vertical Worktree Slicing Plan (Task 2 Deliverable)

- **Linked Contract**: [`./SPEC.md`](./SPEC.md)
- **Locked Physics Test Suite**: `tests/test_physics.py` *(Read-Only / SHA-256 Locked — Do Not Modify!)*
- **Integration Branch**: `<e.g., physgate/hamiltonian-solver>`

> **Slicing Rule**: Decompose solver implementation into **2–4** vertical slices in dedicated `git worktree` branches (`.worktrees/tN-<slug>`). Keep the core physics solver concise and readable, and verify `tests/test_physics.py`'s SHA-256 hash remains untouched before and after merging.

---

## Dependency Graph (2–4 Slices)

```text
[Ticket 01: Core operators & unit standardization] ──▶ [Ticket 02: Full solver integration & pass locked test_physics.py]
```

---

## Ticket 01: `<Slice 1 Title>`
- **Blocked by**: `None`
- **Worktree / Branch**: `.worktrees/t1-<slug>` / `physgate/t1-<slug>`
- **Deliverable**: `<Implement core physical operators matching SPEC.md>`

---

## Ticket 02: `<Slice 2 Title>`
- **Blocked by**: `Ticket 01`
- **Worktree / Branch**: `.worktrees/t2-<slug>` / `physgate/t2-<slug>`
- **Deliverable**: `<Complete public solver interface, pass locked tests/test_physics.py freshly, verify test SHA-256 unchanged, and clean up worktrees>`
