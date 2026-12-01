# Contributing to PhysGate

Thank you for your interest in contributing to **PhysGate**!

PhysGate is a **methodology & workflow skill** (`skills/physgate/`). The bundled `examples/` exist solely to demonstrate how the skill performs—contributions should focus on strengthening the **skill and protocol itself**:

- **Physics, Mathematics, or Computer Science backgrounds**: Pull Requests and Issues are warmly welcome—especially for refining the 7-stage protocol, sharpening Socratic/physics-constraint templates, improving adversarial review rubrics, or strengthening OS read-jail recipes across macOS, Linux, and Windows.
- **Any other background**: Please feel free to open **Issues** to share questions, workflow feedback, or ideas for discussion.

---

## Local Verification Before Opening a PR

```bash
python -m pip install -e ".[metpy]"
python -m pytest -v
```

If you edit SVG visuals in `scripts/generate_readme_svgs.py`, regenerate and XML-validate them:

```bash
python scripts/generate_readme_svgs.py
```

---

## Repository Conventions

1. **English-only outside `README_CN.md`**: All skill instructions (`skills/physgate/`), templates, scripts, SVG assets, and `README.md` are maintained in English; Chinese documentation lives in `README_CN.md`.
2. **Version Parity**: Keep `pyproject.toml`, `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `.codex-plugin/plugin.json`, `README.md`, `README_CN.md`, and `assets/protocol_flowchart.svg` aligned whenever bumping a release version.
3. **Never weaken safety or scientific honesty boundaries**: Any PR touching `skills/physgate/` must preserve manual-only invocation (`disable-model-invocation: true` / `allow_implicit_invocation: false`), hash-gated `GATE 4` approval, OS read-jail fail-closed protection, and human code-reading closure (`GATE 5`).
