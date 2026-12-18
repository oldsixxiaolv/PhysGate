# PhysGate JSON Schemas

Canonical JSON Schema (Draft 2020-12) definitions for the PhysGate `physics.yaml` specification standard.

| File | Schema Version | Purpose |
| :--- | :--- | :--- |
| [`physics.v1.schema.json`](./physics.v1.schema.json) | `1.0` | Validates all 6 required sections (`quantities`, `conventions`, `validity`, `invariants`, `limits`, `numerics`), safe `raises` exception allowlists, `monotonicity` / `convergence` checks, tolerance-tier ceilings, and `additionalProperties: false` drift protection. |

## VS Code / Cursor / JetBrains / Neovim YAML Autocomplete

Install the Red Hat YAML extension (`redhat.vscode-yaml`, powered by `yaml-language-server`) and add this comment on line 1 of any `physics.yaml`:

```yaml
# yaml-language-server: $schema=https://raw.githubusercontent.com/oldsixxiaolv/PhysGate/main/schemas/physics.v1.schema.json
```

For air-gapped or local-repo workflows, point `.vscode/settings.json` at your local checkout or installed wheel schema:

```json
{
  "yaml.schemas": {
    "./schemas/physics.v1.schema.json": [
      "physics.yaml",
      "physics.yml",
      "*.physics.yaml",
      "*.physics.yml"
    ]
  }
}
```

When installed via `pip install physgate` or `uvx physgate`, the bundled schema path is also accessible offline in Python:

```python
from physgate import find_schema_path
print(find_schema_path())
```

## Validating Locally via Python

```bash
python3 -c '
import json, pathlib, yaml
from jsonschema import Draft202012Validator

schema = json.loads(pathlib.Path("schemas/physics.v1.schema.json").read_text())
validator = Draft202012Validator(schema)
spec = yaml.safe_load(pathlib.Path("physics.yaml").read_text())
validator.validate(spec)
print("OK")
'
```

## SchemaStore Catalog Entry (Ready to Submit)

`physics.yaml` / `physics.yml` has zero collisions in [`SchemaStore/schemastore`](https://github.com/SchemaStore/schemastore). Submit the following entry to `src/api/json/catalog.json` (with positive fixtures from `examples/*/physics.yaml` and negative fixtures testing invalid tiers, ceiling violations, bare `TBD` placeholders, and unknown keys):

```json
{
  "name": "PhysGate Physics Spec",
  "description": "Machine-checkable scientific specification (physics.yaml) for physical quantities, coordinate/sign conventions, validity boundaries, invariants, degenerate limits, and numerical contracts.",
  "fileMatch": [
    "physics.yaml",
    "physics.yml",
    "*.physics.yaml",
    "*.physics.yml"
  ],
  "url": "https://raw.githubusercontent.com/oldsixxiaolv/PhysGate/main/schemas/physics.v1.schema.json"
}
```
