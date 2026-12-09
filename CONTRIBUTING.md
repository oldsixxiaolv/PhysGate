# Contributing to PhysGate

PhysGate pairs **five instant domain-neutral slash commands** (`/physgate-init`, `/physgate-design`, `/physgate-build`, `/physgate-audit`, `/physgate-packs`) backed by [`gate.py`](./skills/physgate-build/scripts/gate.py) with a community-extensible library of **Domain & Topic Packs** ([`skills/physgate-packs/domain-packs/`](./skills/physgate-packs/SKILL.md)), currently shipping [`general/equation-xray.pack.md`](./skills/physgate-packs/domain-packs/general/equation-xray.pack.md) and [`atmosphere/atmospheric-physics.pack.md`](./skills/physgate-packs/domain-packs/atmosphere/atmospheric-physics.pack.md).

## Ways to Contribute

1. **Contribute a Domain or Topic Pack (`skills/physgate-packs/domain-packs/<topic>/<slug>.pack.md`)**:
   - Run **`/physgate-packs`** → **`[2] Generate a New Pack`** (or follow the schema in [`skills/physgate-packs/SKILL.md`](./skills/physgate-packs/SKILL.md), using [`atmosphere/atmospheric-physics.pack.md`](./skills/physgate-packs/domain-packs/atmosphere/atmospheric-physics.pack.md) as a reference).
   - Keep packs **100% self-contained** (no `../` relative links, zero unpublished/private data or personal paths) and create new `<your-subfield>/` folders only with a real pack (zero empty placeholder folders).
   - Validate locally with `python3 skills/physgate-build/scripts/gate.py packs --validate <your.pack.md>` before opening a PR.
2. **Core Protocol & `gate.py`**: PRs improving `skills/physgate-*/SKILL.md`, [`gate.py`](./skills/physgate-build/scripts/gate.py), CLI + Desktop GUI UX, or container/`bwrap` isolation are welcome; open **Issues** for questions or ideas from any background.

## Guardrails for All PRs

1. **Domain-Neutral Core, Specialized Packs**: Keep core `SKILL.md` files, `gate.py`, and `README*.md` general-physics; place subfield rules under `skills/physgate-packs/domain-packs/<topic>/`.
2. **Bilingual README Sync**: Keep `README.md` and `README_CN.md` synchronized on user-facing changes.
3. **Non-Negotiable Safety Invariants**: Preserve manual-only invocation (`disable-model-invocation: true`, `allow_implicit_invocation: false`), CLI + Desktop GUI compatibility (zero blocking TTY prompts), `gate.py` SHA-256 test locking before solver code, decoupled Blank Examiner auditing, human-decided rollbacks, and persisted Stage 7 (`🛑 STOP GATE 5`) code-reading closure.
