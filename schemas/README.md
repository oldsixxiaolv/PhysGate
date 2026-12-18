# PhysGate JSON Schemas

Canonical JSON Schema (Draft 2020-12) definitions for the PhysGate `physics.yaml` specification standard.

| File | Schema Version | Purpose |
| :--- | :--- | :--- |
| [`physics.v1.schema.json`](./physics.v1.schema.json) | `1.0` | Validates all 6 executable sections (`quantities`, `conventions`, `validity`, `invariants`, `limits`, `numerics`), single/multi-module Python (`target.module`, `target.modules`, `target.solver_files`) and polyglot CLI/compiled targets (`target.command`, `target.build_cmd`, `target.output_format`), `extends:` domain-pack composition, `custom_tests`, safe `raises` exception allowlists, `monotonicity` / `convergence` / `metamorphic` / `regime_shift` / `property` / `statistical` checks, tolerance-tier ceilings (`analytical`, `quadrature`, `pde`, `validation`, `stochastic`), and `additionalProperties: false` drift protection. |

## Executable Sections & `extends:` Composition

Every section of `physics.yaml` compiles into AST-audited pytest checks (or enforces static audit policy) with zero mandatory non-stdlib runtime dependencies:

1. **Composable Domain Packs (`extends:`)**: Inherit canonical quantities, conventions, validity assumptions, and library traps from built-in packs (`extends: ["physgate://atmosphere/atmospheric-physics@v1"]`) or relative YAML specs (`./base.yaml`). Lists merge by `name`/`id` (child overrides parent); `assumptions` and `library_traps` form deduplicated unions; cycles raise `ValueError`.
2. **Section 1 (`quantities`)**: Validates SI/CF/UDUNITS unit expressions and optionally compiles `check_expr` (plus `setup`) into `test_qty_<name>_contract` checking finiteness, bounds, `dtype`, `shape`, and optional `pint.Quantity` compatibility when Pint is installed.
3. **Section 2 (`conventions`)**: Supports pure-NumPy Buckingham-Pi `dimensional_scaling` (`scaled_expr ≈ scale_factor * base_expr`) and `xarray_contracts` (dims, coords, dtype, NaN policy via native xarray inspection and optional Pandera validation).
4. **Section 3 (`validity`)**: Compiles `boundary_rejects` out-of-domain checks with a strict exception allowlist.
5. **Sections 4 & 5 (`invariants`, `limits`)**: Supports `max_abs`, `max_rel`, `ref_expr`, strict `assert_true` anti-bypass (rejects loose `abs(...)`/`isclose(...)` exceeding tier ceilings), `monotonicity`, `convergence`, `metamorphic` (`equal`, `negated`, `scaled` as `expr_a ≈ scale * expr_b`, `greater`, `less`), `regime_shift` (`greater`, `less`, `ratio_min`, `ratio_max`, `diff_min`), `property` (Hypothesis when installed, deterministic seeded NumPy sweep fallback), and `statistical` (SE confidence interval `|mean - expected_mean| <= z_max * se` under `tier: stochastic` plus optional fixed-seed `seed_check`).
6. **Section 6 (`numerics`) & `custom_tests`**: Configures `tolerance_tier`, `allow_float32` solver-audit waivers, `library_traps`, and optional relative `.py` `custom_tests` locked alongside compiled `tests/test_physics.py`.

## Multi-Module Python & Polyglot Targets (`target`)

`target` must specify at least one of `module`, `modules`, or `command` (single-module `module` + `solver_file` remains 100% backward-compatible):

- **Multi-Module Python (`target.modules` + `target.solver_files`)**: Declares a non-empty list of dotted Python modules with unique leaf names (e.g. `modules: ["src.grid", "src.flux", "src.integrator"]`). Compiled tests emit explicit `import src.grid as grid` bindings so expressions call `grid.make_grid(32)` / `flux.step(u)` directly, and `physgate lock` checks every file listed in `solver_file` and `solver_files` during pre-code `--solver-absent` verification.
- **Polyglot CLI / Compiled Solvers (`target.command`, `target.build_cmd`, `target.output_format`)**: Declares a safe argv list executed with `shell=False` (shell operators such as `;`, `&&`, `|`, `` ` ``, `$(` and raw shell strings are rejected). Compiled tests expose `run_target(args=None, stdin_data=None, timeout=30)`:
  - Runs optional `build_cmd` lazily once before the first invocation.
  - Parses stdout via `json.loads` when `output_format: "json"` (default) or returns stripped stdout when `output_format: "text"`.
  - Raises `ValueError` on non-zero exit codes so `validity.boundary_rejects` with `raises: ValueError` works natively for C/C++/Fortran/Julia/Rust/CLI binaries.

```yaml
# Multi-module Python example
target:
  modules: ["src.grid", "src.flux"]
  solver_files: ["src/grid.py", "src/flux.py"]

# Polyglot compiled / CLI solver example
target:
  command: ["./build/solver"]
  build_cmd: ["gcc", "-O2", "-o", "build/solver", "src/solver.c", "-lm"]
  solver_file: "src/solver.c"
  output_format: "json"
```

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
