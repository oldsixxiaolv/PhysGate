---
name: physgate-packs
description: "Domain & Topic Packs: attach 7 built-in packs (Atmosphere, Geoscience Data, PDE, Quantum, Symplectic, SciML, Equation X-Ray) to physics.yaml or create local/PR packs. Manual command only."
disable-model-invocation: true
argument-hint: "[optional: run|create] [pack name or target file]"
---

# `/physgate-packs` — Domain & Topic Packs

Capture `PAPER="$PWD"`, resolve sibling `gate.py`, run `python3 "$GATE" packs --project "$PAPER"` (supports `--topic`, `--query`).

## Bundled Packs (`./domain-packs/` + `catalog.json` composable `pack.yaml` mixins)
- [`atmosphere/atmospheric-physics.pack.md`](./domain-packs/atmosphere/atmospheric-physics.pack.md)
- [`geoscience-data/scientific-data-pipeline.pack.md`](./domain-packs/geoscience-data/scientific-data-pipeline.pack.md)
- [`pde-numerics/pde-verification.pack.md`](./domain-packs/pde-numerics/pde-verification.pack.md)
- [`quantum-mechanics/quantum-mechanics.pack.md`](./domain-packs/quantum-mechanics/quantum-mechanics.pack.md)
- [`classical-mechanics/symplectic-dynamics.pack.md`](./domain-packs/classical-mechanics/symplectic-dynamics.pack.md)
- [`sciml/surrogate-ml.pack.md`](./domain-packs/sciml/surrogate-ml.pack.md)
- [`general/equation-xray.pack.md`](./domain-packs/general/equation-xray.pack.md)

## Two Actions
1. **`[1]` Run / Attach Pack**: Pick from `gate.py packs`; inherit `pack.yaml` via `extends: ["physgate://<topic>/<slug>@v1"]` (or `spec-init --pack <slug>`), and `Read` `.pack.md` for traps (in Confidential Mode, confirm pre-read clearance before utility packs like Equation X-Ray).
2. **`[2]` Create Pack** (manual only, never auto-extracted):
   - **`🛑 GATE P1` (End Turn)**: Gather kebab-case `<topic>/<slug>`, silent AI bugs, analytical/MMS limits, invariants, and library traps (or sanitize an approved `physics.yaml`/`DESIGN.md`/`AUDIT_REPORT.md`).
   - **`🛑 GATE P2` (End Turn)**: Draft self-contained `.pack.md` (frontmatter `topic`, `slug`, `kind`, `title`, `summary`, `keywords`, `author`; `## 1.`..`## 5.` + `python physgate-pack-check` for `constraint-pack`) for human review.
   - **`🛑 GATE P3` (End Turn, Then Save)**: Ask to save privately or in `skills/physgate-packs/domain-packs/<topic>/` (pair `pack.yaml` + `catalog.json` for PRs), save, and run `python3 "$GATE" packs --validate <saved_path>`.
