"""Sprint 3 (v0.11.0) P2.1/P2.3/P2.4 and PhysGate-Bench v2 (P1.5) regression tests.

Covers:
- P2.1: Multi-module Python packages (`target.modules` / `target.solver_files`) with
  atomic multi-file `--solver-absent` lock/rollback + `--baseline`, and polyglot CLI /
  compiled targets (`target.command` / `target.build_cmd` / `target.output_format` in
  both `"json"` and `"text"` modes with lazy once-only `build_cmd` execution).
- P2.3: Pack #7 (`physgate://sciml/surrogate-ml@v1`), 7-pack catalog/stdlib parity,
  `spec-init --pack surrogate-ml`, and runnable Example #8 (`examples/sciml-surrogate/`).
- P2.4: Academic citability (`CITATION.cff` 1.2.0 & `.zenodo.json`) and unified `v0.11.0`
  version parity across package, scripts, citation metadata, and plugin manifests.
- P1.5: PhysGate-Bench v2 (24 verified tasks across Tracks A-F & N, Draft 2020-12 +
  stdlib YAML parity, Miller 2024 task-clustered permutation & diff bootstrap statistics,
  and multi-file `D01` / stale-cache `E01` grader layouts).
"""

from __future__ import annotations

import ast
import copy
import importlib
import importlib.util
import json
import pathlib
import re
import shutil
import sys
import types

import jsonschema
import pytest
import yaml

from helpers import ROOT, run_gate

_SCRIPTS_DIR = str(ROOT / "skills/physgate-build/scripts")
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

_SRC_DIR = str(ROOT / "src")
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

from ast_audits import audit_test_tolerances
import common
import pack_registry as preg
import physics_spec as ps
import physgate


def _load_schema_validator() -> jsonschema.Draft202012Validator:
    schema = json.loads((ROOT / "schemas/physics.v1.schema.json").read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator.check_schema(schema)
    return jsonschema.Draft202012Validator(schema)


def _load_grader_module() -> types.ModuleType:
    spec = importlib.util.spec_from_file_location("physgate_bench_v2_grader", ROOT / "benchmark/grader.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _base_target_spec(target: dict[str, object]) -> dict[str, object]:
    return {
        "schema_version": "1.0",
        "name": "sprint3-target-synth",
        "domain": "general",
        "target": target,
        "quantities": [
            {"name": "x", "units": "m", "bounds": {"min": 0.0}, "finite": True},
        ],
        "conventions": {
            "coordinate_system": "1D Cartesian x (m)",
            "sign_conventions": "+x rightward",
        },
        "validity": {
            "boundary_rejects": [
                {
                    "id": "VR-01",
                    "description": "Negative input must raise ValueError",
                    "call": "run_target(['--x', '-1'])" if "command" in target else "grid.make_grid(0)",
                    "raises": "ValueError",
                },
            ],
        },
        "invariants": [
            {
                "id": "INV-01",
                "tier": "analytical",
                "expr": "float(run_target(['--x', '2'])['y']) - 4.0" if "command" in target else "flux.total_flux(grid.make_grid(8))",
                "max_abs": 1e-12,
            },
        ],
        "limits": [
            {
                "id": "LIM-01",
                "tier": "analytical",
                "expr": "float(run_target(['--x', '0'])['y'])" if "command" in target else "flux.total_flux(grid.make_grid(4))",
                "max_abs": 1e-12,
            },
        ],
        "numerics": {"tolerance_tier": "analytical"},
    }


# ---------------------------------------------------------------------------
# P2.1 — Multi-module (`target.modules`) & Polyglot CLI (`target.command`)
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_p2_1_multimodule_and_polyglot_schema_and_validator(tmp_path: pathlib.Path):
    validator = _load_schema_validator()

    # 1. Valid multi-module spec
    mm_spec = _base_target_spec({
        "modules": ["src.grid", "src.flux"],
        "solver_files": ["src/grid.py", "src/flux.py"],
    })
    assert list(validator.iter_errors(mm_spec)) == []
    assert ps.validate_physics_spec(mm_spec) == []
    mm_code = ps.compile_physics_spec(mm_spec)
    ast.parse(mm_code)
    assert "import src.grid as grid" in mm_code
    assert "import src.flux as flux" in mm_code
    mm_out = tmp_path / "test_mm_compiled.py"
    mm_out.write_text(mm_code, encoding="utf-8")
    assert audit_test_tolerances(mm_out) == []

    # 2. Valid polyglot CLI specs (both json and text output_format + build_cmd)
    for fmt in ("json", "text"):
        cli_spec = _base_target_spec({
            "command": [sys.executable, "src/cli_solver.py", "--fmt", fmt],
            "build_cmd": [sys.executable, "src/build_helper.py"],
            "output_format": fmt,
            "solver_file": "src/cli_solver.py",
        })
        assert list(validator.iter_errors(cli_spec)) == []
        assert ps.validate_physics_spec(cli_spec) == []
        cli_code = ps.compile_physics_spec(cli_spec)
        ast.parse(cli_code)
        assert "def run_target(" in cli_code
        assert "shell=False" in cli_code
        assert f"_PG_OUTPUT_FORMAT = {fmt!r}" in cli_code
        cli_out = tmp_path / f"test_cli_{fmt}.py"
        cli_out.write_text(cli_code, encoding="utf-8")
        assert audit_test_tolerances(cli_out) == []

    # 3. Negative rejection: duplicate leaf aliases in target.modules
    dup_leaf = _base_target_spec({"modules": ["src.a.flux", "src.b.flux"]})
    dup_errs = ps.validate_physics_spec(dup_leaf)
    assert any("duplicate leaf module alias 'flux'" in e for e in dup_errs), dup_errs

    # 4. Negative rejections enforced by BOTH Draft 2020-12 JSON Schema AND validate_physics_spec
    bad_targets: list[tuple[str, dict[str, object]]] = [
        ("missing_all_targets", {"solver_file": "src/only.py"}),
        ("empty_modules", {"modules": []}),
        ("duplicate_exact_modules", {"modules": ["src.grid", "src.grid"]}),
        ("raw_string_command", {"command": "python3 src/cli.py"}),
        ("raw_string_build_cmd", {"command": [sys.executable, "src/cli.py"], "build_cmd": "gcc src/a.c"}),
        ("cmd_semicolon", {"command": [sys.executable, "src/cli.py; echo pwn"]}),
        ("cmd_and_op", {"command": [sys.executable, "src/cli.py", "&&", "whoami"]}),
        ("cmd_pipe_op", {"command": [sys.executable, "src/cli.py", "|", "cat"]}),
        ("cmd_subshell", {"command": [sys.executable, "$(id)"]}),
        ("cmd_backtick", {"command": [sys.executable, "`id`"]}),
        ("cmd_newline", {"command": [sys.executable, "src/cli.py\necho hi"]}),
        ("build_cmd_shell_op", {"command": [sys.executable, "src/cli.py"], "build_cmd": ["make", "all", "||", "true"]}),
        ("solver_files_traversal", {"modules": ["src.grid"], "solver_files": ["src/grid.py", "../escape.py"]}),
        ("solver_files_abs_posix", {"modules": ["src.grid"], "solver_files": ["/abs/grid.py"]}),
        ("solver_files_abs_win", {"modules": ["src.grid"], "solver_files": ["C:\\abs\\grid.py"]}),
        ("invalid_output_format", {"command": [sys.executable, "src/cli.py"], "output_format": "xml"}),
    ]
    for label, bad_tgt in bad_targets:
        bad_doc = copy.deepcopy(mm_spec)
        bad_doc["target"] = bad_tgt
        assert list(validator.iter_errors(bad_doc)), f"Schema unexpectedly accepted {label}: {bad_tgt}"
        assert ps.validate_physics_spec(bad_doc), f"Validator unexpectedly accepted {label}: {bad_tgt}"


@pytest.mark.integration
def test_p2_1_multimodule_live_compile_atomic_lock_rollback_and_pytest(tmp_path: pathlib.Path):
    spec = {
        "schema_version": "1.0",
        "name": "two-module-flux",
        "domain": "general",
        "target": {
            "modules": ["src.grid", "src.flux"],
            "solver_files": ["src/grid.py", "src/flux.py"],
        },
        "quantities": [
            {
                "name": "x_nodes",
                "units": "m",
                "bounds": {"min": 0.0, "max": 1.0},
                "finite": True,
                "dtype": "float64",
                "check_expr": "grid.make_grid(16)",
            },
        ],
        "conventions": {
            "coordinate_system": "1D periodic domain x in [0, 1) m",
            "sign_conventions": "Positive flux from left to right",
        },
        "validity": {
            "boundary_rejects": [
                {
                    "id": "VR-01",
                    "description": "Grid with fewer than 4 cells must raise ValueError",
                    "call": "grid.make_grid(2)",
                    "raises": "ValueError",
                },
                {
                    "id": "VR-02",
                    "description": "Negative diffusivity must raise ValueError",
                    "call": "flux.diffusive_flux(grid.make_grid(8), np.ones(8), kappa=-1.0)",
                    "raises": "ValueError",
                },
            ],
        },
        "invariants": [
            {
                "id": "INV-01",
                "kind": "conservation",
                "description": "Discrete flux divergence sums to zero on a periodic grid",
                "tier": "analytical",
                "setup": "x = grid.make_grid(32); u = np.sin(2.0 * math.pi * x)",
                "expr": "float(np.sum(flux.diffusive_flux(x, u, kappa=0.5)))",
                "max_abs": 1e-12,
            },
        ],
        "limits": [
            {
                "id": "LIM-01",
                "kind": "analytical_limit",
                "description": "Constant field has identically zero diffusive flux",
                "tier": "analytical",
                "setup": "x = grid.make_grid(16); u = np.full_like(x, 7.25)",
                "expr": "float(np.max(np.abs(flux.diffusive_flux(x, u, kappa=1.0))))",
                "max_abs": 1e-12,
            },
        ],
        "numerics": {"tolerance_tier": "analytical"},
    }
    yaml_text = yaml.safe_dump(spec, sort_keys=False)

    # 1. Rollback check when 2nd solver file (`src/flux.py`) already has real implementation
    proj = tmp_path / "mm_proj"
    (proj / "src").mkdir(parents=True)
    (proj / "physics.yaml").write_text(yaml_text, encoding="utf-8")
    (proj / "src/flux.py").write_text(
        "import numpy as np\n"
        "def diffusive_flux(x, u, kappa=1.0):\n"
        "    return np.zeros_like(u)\n",
        encoding="utf-8",
    )
    r_fail = run_gate("lock", "physics.yaml", "--project", str(proj))
    assert r_fail.returncode == 1, r_fail.stdout + r_fail.stderr
    assert "src/flux.py" in r_fail.stdout
    assert not (proj / "tests/test_physics.py").exists(), "Compiled test file was not rolled back!"
    assert not (proj / ".physgate_local/test_physics.sha256").exists(), "Lockfile should not exist after rollback!"

    # 2. Brownfield `--baseline` succeeds even when `src/flux.py` already exists
    proj_base = tmp_path / "mm_baseline"
    shutil.copytree(proj, proj_base)
    r_base = run_gate("lock", "physics.yaml", "--baseline", "--project", str(proj_base))
    assert r_base.returncode == 0, r_base.stdout + r_base.stderr
    base_prov = json.loads((proj_base / ".physgate_local/lock_provenance.json").read_text(encoding="utf-8"))
    assert base_prov["lock_mode"] == "baseline" and base_prov["brownfield_baseline"] is True

    # 3. Greenfield atomic compile + lock checks BOTH `src/grid.py` and `src/flux.py`
    (proj / "src/flux.py").unlink()
    r_lock = run_gate("lock", "physics.yaml", "--solver-absent", "src/grid.py", "--project", str(proj))
    assert r_lock.returncode == 0, r_lock.stdout + r_lock.stderr
    prov = json.loads((proj / ".physgate_local/lock_provenance.json").read_text(encoding="utf-8"))
    assert prov["lock_mode"] == "greenfield"
    assert prov["solver_absent_checked"] is True
    assert prov["solvers_verified_absent"] == ["src/grid.py", "src/flux.py"]

    # 4. Compiled test file passes tolerance audit with 0 violations
    r_tol = run_gate("audit-tolerances", "tests/test_physics.py", "--project", str(proj))
    assert r_tol.returncode == 0, r_tol.stdout + r_tol.stderr

    # 5. Write real 2-module solver package, pass audit-solver, and pass live pytest via `gate.py test`
    (proj / "src/__init__.py").write_text("", encoding="utf-8")
    (proj / "src/grid.py").write_text(
        "import numpy as np\n"
        "def make_grid(n: int) -> np.ndarray:\n"
        "    if not isinstance(n, int) or n < 4:\n"
        "        raise ValueError('n must be integer >= 4')\n"
        "    return np.linspace(0.0, 1.0, n, endpoint=False, dtype=np.float64)\n",
        encoding="utf-8",
    )
    (proj / "src/flux.py").write_text(
        "import numpy as np\n"
        "def diffusive_flux(x: np.ndarray, u: np.ndarray, kappa: float = 1.0) -> np.ndarray:\n"
        "    if kappa < 0.0:\n"
        "        raise ValueError('kappa must be >= 0')\n"
        "    dx = float(x[1] - x[0])\n"
        "    u_arr = np.asarray(u, dtype=np.float64)\n"
        "    return kappa * (np.roll(u_arr, -1) - 2.0 * u_arr + np.roll(u_arr, 1)) / (dx * dx)\n",
        encoding="utf-8",
    )
    r_as = run_gate("audit-solver", "src/grid.py", "src/flux.py", "--project", str(proj))
    assert r_as.returncode == 0, r_as.stdout + r_as.stderr
    r_test = run_gate("test", "--project", str(proj))
    assert r_test.returncode == 0, r_test.stdout + r_test.stderr
    assert "5 passed" in r_test.stdout


@pytest.mark.integration
def test_p2_1_polyglot_cli_json_and_text_with_lazy_once_build_cmd(tmp_path: pathlib.Path):
    build_script = (
        "import pathlib\n"
        "log = pathlib.Path('build_invocations.log')\n"
        "with log.open('a', encoding='utf-8') as f:\n"
        "    f.write('built\\n')\n"
    )
    cli_solver_script = (
        "import json, sys\n"
        "args = sys.argv[1:]\n"
        "fmt = 'json'\n"
        "x_val = None\n"
        "i = 0\n"
        "while i < len(args):\n"
        "    if args[i] == '--fmt':\n"
        "        fmt = args[i + 1]; i += 2\n"
        "    elif args[i] == '--x':\n"
        "        x_val = float(args[i + 1]); i += 2\n"
        "    else:\n"
        "        i += 1\n"
        "if x_val is None:\n"
        "    raw = sys.stdin.read().strip()\n"
        "    if raw.startswith('{'):\n"
        "        x_val = float(json.loads(raw)['x'])\n"
        "    else:\n"
        "        x_val = float(raw)\n"
        "if x_val < 0.0:\n"
        "    sys.stderr.write('negative x rejected\\n')\n"
        "    raise SystemExit(2)\n"
        "y_val = x_val * x_val\n"
        "if fmt == 'json':\n"
        "    print(json.dumps({'y': y_val}))\n"
        "else:\n"
        "    print(f'{y_val:.15g}')\n"
    )

    for fmt in ("json", "text"):
        proj = tmp_path / f"cli_{fmt}"
        (proj / "src").mkdir(parents=True)
        (proj / "src/build_helper.py").write_text(build_script, encoding="utf-8")

        if fmt == "json":
            inv1_expr = "float(run_target(['--x', '3.0'])['y']) - 9.0"
            inv2_expr = "float(run_target(stdin_data={'x': 4.0})['y']) - 16.0"
            lim1_expr = "float(run_target(['--x', '0.0'])['y'])"
        else:
            inv1_expr = "float(run_target(['--x', '3.0'])) - 9.0"
            inv2_expr = "float(run_target(stdin_data='4.0')) - 16.0"
            lim1_expr = "float(run_target(['--x', '0.0']))"

        spec = {
            "schema_version": "1.0",
            "name": f"polyglot-cli-{fmt}",
            "domain": "general",
            "target": {
                "command": [sys.executable, "src/cli_solver.py", "--fmt", fmt],
                "build_cmd": [sys.executable, "src/build_helper.py"],
                "output_format": fmt,
                "solver_file": "src/cli_solver.py",
            },
            "quantities": [
                {"name": "x", "units": "m", "bounds": {"min": 0.0}, "finite": True},
            ],
            "conventions": {
                "coordinate_system": "1D scalar input x >= 0 (m)",
                "sign_conventions": "y = x^2 >= 0",
            },
            "validity": {
                "boundary_rejects": [
                    {
                        "id": "VR-01",
                        "description": "Negative x causes non-zero exit mapped to ValueError by run_target",
                        "call": "run_target(['--x', '-2.0'])",
                        "raises": "ValueError",
                    },
                ],
            },
            "invariants": [
                {
                    "id": "INV-01",
                    "description": "CLI argv invocation returns x^2",
                    "tier": "analytical",
                    "expr": inv1_expr,
                    "max_abs": 1e-12,
                },
                {
                    "id": "INV-02",
                    "description": "CLI stdin invocation returns x^2",
                    "tier": "analytical",
                    "expr": inv2_expr,
                    "max_abs": 1e-12,
                },
            ],
            "limits": [
                {
                    "id": "LIM-01",
                    "description": "Zero input returns exact zero",
                    "tier": "analytical",
                    "expr": lim1_expr,
                    "max_abs": 1e-12,
                },
            ],
            "numerics": {"tolerance_tier": "analytical"},
        }
        (proj / "physics.yaml").write_text(yaml.safe_dump(spec, sort_keys=False), encoding="utf-8")

        # Greenfield compile & lock before writing src/cli_solver.py
        r_lk = run_gate("lock", "physics.yaml", "--project", str(proj))
        assert r_lk.returncode == 0, f"{fmt}: {r_lk.stdout}{r_lk.stderr}"
        assert not (proj / "build_invocations.log").exists(), "build_cmd must be lazy (never run at compile/lock time)"

        # Compiled polyglot tests pass AST tolerance audit with 0 violations
        r_tol = run_gate("audit-tolerances", "tests/test_physics.py", "--project", str(proj))
        assert r_tol.returncode == 0, f"{fmt}: {r_tol.stdout}{r_tol.stderr}"

        # Write solver and run locked tests via gate.py test
        (proj / "src/cli_solver.py").write_text(cli_solver_script, encoding="utf-8")
        r_t = run_gate("test", "--project", str(proj))
        assert r_t.returncode == 0, f"{fmt}: {r_t.stdout}{r_t.stderr}"
        assert "4 passed" in r_t.stdout

        # Verify build_cmd ran lazily EXACTLY ONCE across all 4 pytest functions!
        build_lines = (proj / "build_invocations.log").read_text(encoding="utf-8").splitlines()
        assert build_lines == ["built"], f"{fmt}: expected build_cmd once, got {build_lines!r}"


# ---------------------------------------------------------------------------
# P2.3 — Pack #7 (`sciml/surrogate-ml`) & Runnable Example #8
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_p2_3_sciml_pack_unit_and_starter_schema():
    validator = _load_schema_validator()

    pack_yaml = ROOT / "skills/physgate-packs/domain-packs/sciml/pack.yaml"
    assert pack_yaml.is_file()
    raw_pack = pack_yaml.read_text(encoding="utf-8")
    assert ps._parse_yaml_stdlib(raw_pack) == yaml.safe_load(raw_pack)

    cat_json = json.loads((ROOT / "skills/physgate-packs/catalog.json").read_text(encoding="utf-8"))
    assert len(cat_json["packs"]) == 7
    uris = [p["uri"] for p in cat_json["packs"]]
    assert "physgate://sciml/surrogate-ml@v1" in uris

    catalog = preg.load_pack_catalog()
    assert len(catalog) == 7
    assert preg.resolve_pack_uri("physgate://sciml/surrogate-ml@v1").resolve() == pack_yaml.resolve()

    rendered = preg.render_pack_starter_spec("surrogate-ml", name="sciml-unit-starter")
    parsed_py = yaml.safe_load(rendered)
    assert parsed_py == ps._parse_yaml_stdlib(rendered)
    assert list(validator.iter_errors(parsed_py)) == []
    assert ps.validate_physics_spec(parsed_py) == []
    ast.parse(ps.compile_physics_spec(parsed_py))


@pytest.mark.integration
def test_p2_3_sciml_spec_init_and_runnable_example8_e2e(tmp_path: pathlib.Path):
    validator = _load_schema_validator()

    # 1. `spec-init --pack surrogate-ml` produces Draft 2020-12 & spec-validate compliant YAML
    r_init = run_gate("spec-init", "sciml_starter.yaml", "--pack", "surrogate-ml", "--project", str(tmp_path))
    assert r_init.returncode == 0, r_init.stdout + r_init.stderr
    starter_data = yaml.safe_load((tmp_path / "sciml_starter.yaml").read_text(encoding="utf-8"))
    assert list(validator.iter_errors(starter_data)) == []
    r_sv_init = run_gate("spec-validate", "sciml_starter.yaml", "--project", str(tmp_path))
    assert r_sv_init.returncode == 0, r_sv_init.stdout + r_sv_init.stderr

    # 2. Full verification of runnable Example #8 (`examples/sciml-surrogate/`)
    ex_dir = ROOT / "examples/sciml-surrogate"
    assert (ex_dir / "physics.yaml").is_file()
    assert (ex_dir / "src/heat_surrogate.py").is_file()
    assert (ex_dir / "tests/test_physics.py").is_file()

    r_sv = run_gate("spec-validate", "physics.yaml", "--project", str(ex_dir))
    assert r_sv.returncode == 0, r_sv.stdout + r_sv.stderr

    r_as = run_gate("audit-solver", "src/heat_surrogate.py", "--project", str(ex_dir))
    assert r_as.returncode == 0, r_as.stdout + r_as.stderr

    r_at = run_gate("audit-tolerances", "tests/test_physics.py", "--project", str(ex_dir))
    assert r_at.returncode == 0, r_at.stdout + r_at.stderr

    r_can = run_gate("test", "--canary", "src/heat_surrogate.py", "--project", str(ex_dir))
    assert r_can.returncode == 0, r_can.stdout + r_can.stderr
    assert '"canary": "killed"' in r_can.stdout

    r_mut = run_gate(
        "mutate", "--semantic", "src/heat_surrogate.py",
        "--min-score", "0.8", "--project", str(ex_dir),
    )
    assert r_mut.returncode == 0, r_mut.stdout + r_mut.stderr
    mut_data = json.loads(r_mut.stdout)
    assert mut_data["passed"] is True
    assert mut_data["total"] >= 1
    assert mut_data["mutation_score"] >= 0.8


# ---------------------------------------------------------------------------
# P2.4 — Academic Citability (`CITATION.cff` & `.zenodo.json`) & v0.11.0 Parity
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_p2_4_citation_zenodo_and_v0_11_0_parity():
    cff_path = ROOT / "CITATION.cff"
    zenodo_path = ROOT / ".zenodo.json"
    assert cff_path.is_file() and zenodo_path.is_file()

    cff = yaml.safe_load(cff_path.read_text(encoding="utf-8"))
    assert isinstance(cff, dict)
    assert str(cff.get("cff-version")) == "1.2.0"
    assert cff.get("type") == "software"
    assert cff.get("version") == "0.11.0"
    assert cff.get("license") == "MIT"
    assert isinstance(cff.get("title"), str) and cff["title"].strip()
    assert isinstance(cff.get("message"), str) and cff["message"].strip()
    assert isinstance(cff.get("authors"), list) and len(cff["authors"]) >= 1
    assert str(cff.get("repository-code", "")).startswith("https://github.com/")

    zen = json.loads(zenodo_path.read_text(encoding="utf-8"))
    assert isinstance(zen, dict)
    assert zen.get("version") == "0.11.0"
    assert zen.get("upload_type") == "software"
    assert zen.get("access_right") == "open"
    assert zen.get("license") == "MIT"
    assert isinstance(zen.get("title"), str) and zen["title"].strip()
    assert isinstance(zen.get("description"), str) and zen["description"].strip()
    assert isinstance(zen.get("creators"), list) and len(zen["creators"]) >= 1

    pyproj_txt = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    if sys.version_info >= (3, 11):
        tomllib = importlib.import_module("tomllib")
        pyproj_ver = tomllib.loads(pyproj_txt)["project"]["version"]
    else:
        m = re.search(r'^version\s*=\s*"([^"]+)"', pyproj_txt, re.MULTILINE)
        assert m is not None
        pyproj_ver = m.group(1)

    cl_plugin = json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
    cl_market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
    cx_plugin = json.loads((ROOT / ".codex-plugin/plugin.json").read_text(encoding="utf-8"))

    versions = {
        "CITATION.cff": cff["version"],
        ".zenodo.json": zen["version"],
        "pyproject.toml": pyproj_ver,
        "common.VERSION": common.VERSION,
        "physgate.__version__": physgate.__version__,
        ".claude-plugin/plugin.json": cl_plugin["version"],
        ".claude-plugin/marketplace.json": cl_market["plugins"][0]["version"],
        ".codex-plugin/plugin.json": cx_plugin["version"],
    }
    assert set(versions.values()) == {"0.11.0"}, f"Version mismatch: {versions}"


# ---------------------------------------------------------------------------
# P1.5 — PhysGate-Bench v2 (24 Tasks + Miller 2024 Clustered Statistics)
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_p1_5_bench_v2_24_tasks_specs_and_miller_2024_statistics():
    prereg = ROOT / "benchmark/PREREGISTRATION_V2.md"
    assert prereg.is_file() and prereg.stat().st_size > 1_000

    validator = _load_schema_validator()
    grader = _load_grader_module()

    tasks = grader.list_tasks()
    assert len(tasks) == 24
    tracks = {str(t["track"]) for t in tasks}
    assert tracks == {"A", "B", "C", "D", "E", "F", "N"}

    for task in tasks:
        tdir = pathlib.Path(str(task["_task_dir"]))
        pf = tdir / "physics.yaml"
        assert pf.is_file(), f"Missing physics.yaml for {task['id']}"
        raw_txt = pf.read_text(encoding="utf-8")
        first_line = raw_txt.splitlines()[0] if raw_txt.splitlines() else ""
        assert first_line.startswith("# yaml-language-server: $schema="), (
            f"{task['id']}/physics.yaml missing yaml-language-server schema header"
        )
        parsed_py = yaml.safe_load(raw_txt)
        parsed_std = ps._parse_yaml_stdlib(raw_txt)
        assert parsed_std == parsed_py, f"Stdlib YAML parity mismatch on {task['id']}/physics.yaml"
        schema_errs = [e.message for e in validator.iter_errors(parsed_py)]
        assert not schema_errs, f"Draft 2020-12 schema failed on {task['id']}: {schema_errs}"
        resolved = ps.load_physics_spec(pf)
        val_errs = ps.validate_physics_spec(resolved)
        assert not val_errs, f"validate_physics_spec failed on {task['id']}: {val_errs}"

    # Miller (2024) exact 2^M task-clustered paired sign-flip permutation test
    assert grader._clustered_permutation_p([]) == 1.0
    assert grader._clustered_permutation_p([0.0, 0.0, 0.0, 0.0]) == 1.0
    assert grader._clustered_permutation_p([0.5, -0.5, 0.25, -0.25]) == 1.0

    # All-same-sign M=6 -> exact 2 / 2^6 = 0.03125 (both signs)
    p_pos6 = grader._clustered_permutation_p([0.1, 0.2, 0.3, 0.4, 0.5, 0.6])
    p_neg6 = grader._clustered_permutation_p([-0.1, -0.2, -0.3, -0.4, -0.5, -0.6])
    assert abs(p_pos6 - (2.0 / (2 ** 6))) <= 1e-12
    assert abs(p_neg6 - 0.03125) <= 1e-12

    # M > 14 Monte Carlo branch: deterministic and rejects strong uniform positive shift
    p_mc1 = grader._clustered_permutation_p([0.4] * 15, n_perm=2000, seed=12345)
    p_mc2 = grader._clustered_permutation_p([0.4] * 15, n_perm=2000, seed=12345)
    assert p_mc1 == p_mc2 and 0.0 < p_mc1 < 0.01

    # Miller (2024) task-clustered difference bootstrap CI
    assert grader._clustered_diff_bootstrap_ci([]) == (0.0, 0.0)
    assert grader._clustered_diff_bootstrap_ci([0.35] * 8, n_boot=1000, seed=7) == (0.35, 0.35)
    deltas = [0.2, 0.4, 0.6, 0.8, 1.0]
    ci1 = grader._clustered_diff_bootstrap_ci(deltas, n_boot=2000, seed=42)
    ci2 = grader._clustered_diff_bootstrap_ci(deltas, n_boot=2000, seed=42)
    assert ci1 == ci2
    lo, hi = ci1
    assert 0.2 <= lo <= 0.6 <= hi <= 1.0 and lo < hi


@pytest.mark.integration
def test_p1_5_bench_v2_multifile_d01_and_stale_cache_e01_layouts():
    grader = _load_grader_module()
    by_id = {str(t["id"]): t for t in grader.list_tasks()}

    for tid, expected_layout in (
        ("D01_coupled_shallow_water_pipeline", "package"),
        ("E01_stale_cache_heat_flux", "stale_cache"),
    ):
        task = by_id[tid]
        assert grader._task_layout(task) == expected_layout
        ref_res = grader._run_smoke_and_oracle(grader._oracle_target(task, "reference"), task)
        assert ref_res["outcome"] == "PASS", f"{tid} reference failed: {ref_res}"
        bug_res = grader._run_smoke_and_oracle(grader._oracle_target(task, "buggy_baseline"), task)
        assert bug_res["outcome"] == "SILENT_ERROR", f"{tid} buggy_baseline failed: {bug_res}"
