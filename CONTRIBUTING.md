# Contributing to PhysGate

Thank you for your interest in contributing to **PhysGate**!

PhysGate combines a **domain-neutral physics-gated core engine** (`Task 1`, `Task 2`, and `Task 3`) with an open, topic-organized library of **Domain & Topic Packs** ([`skills/physgate/domain-packs/`](./skills/physgate/domain-packs/README.md))—starting with built-in [`general/equation-xray.pack.md`](./skills/physgate/domain-packs/general/equation-xray.pack.md) and [`atmosphere/atmospheric-physics.pack.md`](./skills/physgate/domain-packs/atmosphere/atmospheric-physics.pack.md)—contributed by students and researchers across different branches of physics.

---

## Ways to Contribute

### 1. Contribute a Physics Domain or Topic Pack (`skills/physgate/domain-packs/<topic>/<slug>.pack.md`) — *Warmly Encouraged!*
If you study or research any branch of physics, applied mathematics, or engineering—and you repeatedly notice AI making subtle physics mistakes in your subfield (forgetting coordinate metric weights, breaking operator Hermiticity or detailed balance, mis-scaling FFTs, violating entropy/positivity conditions)—you can turn that hard-won domain knowledge into a reusable **Domain Pack**:

1. Run **`/physgate` → `[4] Domain & Topic Packs` → `[2] Generate a New Pack`** (or copy [`skills/physgate/templates/PACK.template.md`](./skills/physgate/templates/PACK.template.md) manually, using the shipped [`atmosphere/atmospheric-physics.pack.md`](./skills/physgate/domain-packs/atmosphere/atmospheric-physics.pack.md) module as a live reference);
2. Add or improve a pack under [`skills/physgate/domain-packs/`](./skills/physgate/domain-packs/README.md) (currently shipping `atmosphere/` and `general/`—if you are contributing the first pack for your branch of physics, propose a clean kebab-case `<your-subfield>/<slug>.pack.md` path in your PR and we will open that subfield folder with your contribution, keeping zero empty placeholder folders in the repo);
3. Ensure your pack contains **zero** proprietary/unpublished research data or personal file paths, and expresses every conservation law, simple special-case limit, and nudge-direction check cleanly;
4. Open a Pull Request! Our lightweight Python script in [`.github/workflows/ci.yml`](./.github/workflows/ci.yml) automatically checks frontmatter fields and relative links on every PR, while human maintainers review the physics.

### 2. Core Protocol, Templates & Documentation
- **Physics, Mathematics, or Computer Science backgrounds**: Pull Requests improving `Task 1–3` protocols (`skills/physgate/references/`), templates (`skills/physgate/templates/`), CLI + Desktop GUI ergonomics, or container/`bwrap` confidential isolation recipes are very welcome.
- **Any other background**: Please feel free to open **Issues** to ask questions, share workflow feedback, or propose ideas.

---

## Core Guardrails to Preserve in All PRs

1. **Domain-Neutral Core, Specialized Packs**: Keep core protocol files (`SKILL.md`, `references/01..05`, `README*.md`, `docs/PROTOCOL*.md`) general-physics and domain-neutral; place subfield-specific physics rules inside `skills/physgate/domain-packs/<topic>/`.
2. **Bilingual Sync**: Maintain English across `skills/physgate/`, `README.md`, and `docs/PROTOCOL.md`; synchronize `README_CN.md` and `docs/PROTOCOL_CN.md` whenever user-facing workflows change.
3. **Safety & Scientific Rigor**: Preserve manual-only invocation (`disable-model-invocation: true` / `allow_implicit_invocation: false`), CLI + Desktop GUI compatibility (zero blocking shell TTY prompts), human-locked tests before solver synthesis, decoupled Blank Examiner-Clerk auditing, **human-decided optional rollbacks & re-audits**, and Stage 7 (`🛑 GATE 5`) mandatory human code-reading closure.
