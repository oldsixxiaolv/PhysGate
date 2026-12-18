# Contributing to PhysGate

## 1. Adding a Domain Pack or Example `physics.yaml`
Place new packs at `skills/physgate-packs/domain-packs/<topic>/<slug>.pack.md` with an optional composable `pack.yaml` mixin registered in [`skills/physgate-packs/catalog.json`](./skills/physgate-packs/catalog.json) (`extends: ["physgate://<topic>/<slug>@v1"]`), list them in [`skills/physgate-packs/SKILL.md`](./skills/physgate-packs/SKILL.md), [`README.md`](./README.md), and [`README_CN.md`](./README_CN.md), and run `./physgate packs --validate <path>` (enforces YAML schema, `## 1.`–`## 5.` headings, self-contained paths, AST allowlist, and sandboxed `python physgate-pack-check`). New examples should ship a schema-valid `physics.yaml` verified with `./physgate spec-validate physics.yaml`.

## 2. Local Verification Before Opening a PR
```bash
./physgate packs --validate skills/physgate-packs/domain-packs/
python3 -m pytest -v tests/  # 6 examples, 18 live mutant replays
python3 benchmark/grader.py --self-test && python3 evals/eval_protocol.py --self-test && ./physgate doctor && ./physgate demo
```

## 3. Core Design Guardrails
1. Keep core `skills/physgate-{init,design,build,audit}/SKILL.md` domain-neutral and concise; put subfield physics in `domain-packs/<topic>/`.
2. Preserve manual-only invocation, pre-code `lock physics.yaml` (`--solver-absent` for greenfield, `--baseline` for brownfield), live-re-executed mutation kills, and honest client security boundaries ([`SECURITY.md`](./SECURITY.md)).
