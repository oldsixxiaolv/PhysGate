# Contributing to PhysGate

Thank you for your interest in contributing to **PhysGate**!

- **Physics, Mathematics, or Computer Science backgrounds**: Pull Requests and Issues are warmly welcome—whether refining the 7-stage protocol, adding reproducible domain A/B benchmarks, tightening numerical verification templates, or improving OS read-jail recipes across macOS, Linux, and Windows.
- **Any other background**: Please feel free to open **Issues** to share questions, domain workflows, usability friction, or ideas for discussion.

---

## Local Verification Before Opening a PR

```bash
python -m pip install -e ".[metpy]"
python -m pytest -v
python examples/generate_all_showcases.py
```

If you edit SVG visuals in `scripts/generate_readme_svgs.py`, regenerate and XML-validate them:

```bash
python scripts/generate_readme_svgs.py
```

If you edit the animated story in `scripts/generate_story_video.py`, install the `visuals` extra (`python -m pip install -e ".[visuals]"`) and ensure `ffmpeg` is available on `PATH`, then run:

```bash
PYTHONPATH=. python scripts/generate_story_video.py
```

---

## Repository Conventions

1. **English-only outside `README_CN.md`**: All skill instructions (`skills/physgate/`), templates, scripts, SVG assets, and `README.md` are maintained in English; Chinese documentation lives in `README_CN.md`.
2. **Version Parity**: Keep `pyproject.toml`, `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `.codex-plugin/plugin.json`, `README.md`, `README_CN.md`, and `assets/protocol_flowchart.svg` aligned whenever bumping a release version.
3. **Never weaken safety or scientific honesty boundaries**: Any PR touching `skills/physgate/` must preserve manual-only invocation (`disable-model-invocation: true` / `allow_implicit_invocation: false`), hash-gated `GATE 4` approval, OS read-jail fail-closed protection for private/restricted workspaces, and human code-reading closure (`GATE 5`).
