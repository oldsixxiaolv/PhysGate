# Contributing to PhysGate

Thank you for your interest in contributing to **PhysGate**!

PhysGate is a **scientific workflow methodology & skill** (`skills/physgate/`). Contributions focus strictly on improving the methodology, protocol design, templates, and skill documentation:

- **Physics, Mathematics, or Computer Science backgrounds**: Pull Requests and Issues are warmly welcome—refining the 7-stage methodology, sharpening Socratic questioning and physics-constraint templates (`skills/physgate/templates/`), improving adversarial review rubrics (`skills/physgate/references/`), or strengthening cross-platform OS read-jail recipes.
- **Any other background**: Please feel free to open **Issues** to ask questions, share workflow feedback, or discuss ideas.

---

## Guidelines for Pull Requests

1. **Scope**: Keep PRs focused on `skills/physgate/` (`SKILL.md`, `references/`, `templates/`, `agents/openai.yaml`) and documentation (`README.md`, `README_CN.md`).
2. **Language**: Maintain English across `skills/physgate/` and `README.md`; keep `README_CN.md` synchronized when updating user-facing documentation.
3. **Core Guardrails**: Preserve manual-only invocation (`disable-model-invocation: true` / `allow_implicit_invocation: false`), human sign-off gates (`GATE 1`–`GATE 5`), SHA-256 hash-gated `GATE 4` approval, deny-default OS read-jail isolation, and mandatory human code-reading closure (`GATE 5`).
