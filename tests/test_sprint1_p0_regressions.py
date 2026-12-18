"""Sprint 1 P0 regression tests: holdout, stdlib YAML parser, spec compiler security & convergence,
float32 waiver, atomic lock physics.yaml + --baseline, init profiles, macOS SBPL, hook hardening,
JSON Schema Draft 2020-12, and PEP 621 package + geoscience-data example."""

from __future__ import annotations

import ast
import copy
import json
import os
import pathlib
import platform
import shutil
import subprocess
import sys

import jsonschema
import yaml

from helpers import ROOT, run_gate, run_gate_tty

_SCRIPTS_DIR = str(ROOT / "skills/physgate-build/scripts")
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from ast_audits import (
    audit_pde_multigrid_ast,
    audit_solver_safety,
    audit_test_tolerances,
    count_real_test_assertions,
)
import physics_spec as ps


def _repo_physics_yaml_files() -> list[pathlib.Path]:
    return sorted(
        p for p in ROOT.rglob("physics.yaml")
        if not any(part in {".git", ".venv", "venv", "build", "dist", "_bundled"} for part in p.parts)
    )


def _minimal_spec() -> dict[str, object]:
    return {
        "schema_version": "1.0",
        "name": "reg-test",
        "domain": "general",
        "target": {"module": "src.solver", "solver_file": "src/solver.py"},
        "quantities": [{"name": "x", "units": "m", "finite": True}],
        "conventions": {"coordinate_system": "1D x (m)", "sign_conventions": "+x right"},
        "validity": {
            "boundary_rejects": [
                {"id": "VR-01", "description": "reject negative", "call": "solve(-1.0)", "raises": "ValueError"},
            ],
        },
        "invariants": [
            {"id": "INV-01", "tier": "analytical", "expr": "solve(2.0) - 4.0", "max_abs": 1e-12},
        ],
        "limits": [
            {"id": "LIM-01", "tier": "analytical", "expr": "solve(0.0)", "max_abs": 1e-12},
        ],
        "numerics": {"tolerance_tier": "analytical"},
    }


def test_cmd_holdout_no_name_error_and_top_level_oserror_json(tmp_path: pathlib.Path):
    proj = tmp_path / "holdout_proj"
    hdir = proj / ".physgate_local/holdout"
    hdir.mkdir(parents=True)
    (hdir / "test_secret.py").write_text("def test_secret():\n    assert 2 + 2 == 4\n", encoding="utf-8")

    # Non-TTY invocation MUST return clean JSON error (exit 1) and NEVER raise NameError!
    r_nt = run_gate("holdout", "--project", str(proj))
    assert r_nt.returncode == 1
    assert "NameError" not in r_nt.stderr and "Traceback" not in r_nt.stderr
    payload = json.loads(r_nt.stdout)
    assert payload["status"] == "error" and "non-TTY" in payload["message"]

    # Real TTY invocation executes private holdout tests cleanly
    if hasattr(os, "openpty"):
        r_tty = run_gate_tty("holdout", "--project", str(proj))
        assert r_tty.returncode == 0, r_tty.stdout + r_tty.stderr
        assert "1 passed" in r_tty.stdout

    # Top-level main() catches FileNotFoundError/OSError cleanly as JSON (no raw Python traceback)
    r_missing = run_gate("spec-validate", "does_not_exist.yaml", "--project", str(proj))
    assert r_missing.returncode == 1
    assert "Traceback" not in r_missing.stderr
    assert json.loads(r_missing.stdout)["status"] == "error"


def test_parse_yaml_stdlib_all_repo_specs_without_pyyaml():
    yaml_files = _repo_physics_yaml_files()
    assert len(yaml_files) >= 19, f"Expected >= 19 repo physics.yaml files (7 examples + 12 benchmark), got {len(yaml_files)}"

    # 1. Exact dict parity between _parse_yaml_stdlib and PyYAML safe_load across ALL repo physics.yaml files
    for yf in yaml_files:
        raw = yf.read_text(encoding="utf-8")
        assert raw.startswith("# yaml-language-server: $schema="), f"Missing $schema header in {yf.relative_to(ROOT)}"
        py_data = yaml.safe_load(raw)
        std_data = ps._parse_yaml_stdlib(raw)
        assert std_data == py_data, f"_parse_yaml_stdlib mismatch on {yf.relative_to(ROOT)}"
        assert ps.validate_physics_spec(std_data) == [], f"Validation failed on {yf.relative_to(ROOT)}"
        compiled = ps.compile_physics_spec(std_data)
        ast.parse(compiled)

    # 2. Subprocess with PyYAML hard-blocked via sys.modules['yaml'] = None
    probe = (
        "import pathlib, sys\n"
        "sys.modules['yaml'] = None\n"
        f"sys.path.insert(0, {str(ROOT / 'skills/physgate-build/scripts')!r})\n"
        "import physics_spec as ps\n"
        f"root = pathlib.Path({str(ROOT)!r})\n"
        "files = sorted(p for p in root.rglob('physics.yaml') if not any(x in {'.git','.venv','venv','build','dist','_bundled'} for x in p.parts))\n"
        "assert len(files) >= 19\n"
        "for yf in files:\n"
        "    data = ps.load_physics_spec(yf)\n"
        "    errs = ps.validate_physics_spec(data)\n"
        "    assert errs == [], (yf, errs)\n"
        "    code = ps.compile_physics_spec(data)\n"
        "    compile(code, str(yf), 'exec')\n"
        "print(len(files))\n"
    )
    r_sub = subprocess.run(
        [sys.executable, "-B", "-c", probe],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert r_sub.returncode == 0, r_sub.stdout + r_sub.stderr
    assert int(r_sub.stdout.strip()) == len(yaml_files)

    # 3. Direct block scalar (|, |-, |+, >, >-, >+) and inline comment edge cases
    sample = (
        "literal_clip: |  # comment after header\n"
        "  line 1 # not a comment\n"
        "  line 2\n"
        "literal_strip: |-\n"
        "  a = 1\n"
        "  b = 2\n"
        "folded_clip: >\n"
        "  hello\n"
        "  world\n"
        "folded_strip: >-\n"
        "  alpha\n"
        "  beta\n"
        "quoted_hash: 'keep # hash'  # strip trailing comment\n"
    )
    assert ps._parse_yaml_stdlib(sample) == yaml.safe_load(sample)


def test_compile_physics_spec_security_builtins_and_convergence(tmp_path: pathlib.Path):
    # 1. Code injection blocked in target.module and raises
    bad_mod = _minimal_spec()
    bad_mod["target"] = {"module": "src.solver; import os; os.system('id')", "solver_file": "src/solver.py"}
    assert ps.validate_physics_spec(bad_mod), "Injection in target.module must fail validation"
    try:
        ps.compile_physics_spec(bad_mod)
        raise AssertionError("compile_physics_spec must reject injected target.module")
    except ValueError:
        pass

    kw_mod = _minimal_spec()
    kw_mod["target"] = {"module": "src.import", "solver_file": "src/solver.py"}
    assert ps.validate_physics_spec(kw_mod), "Python keyword in target.module must fail validation"

    bad_raises = _minimal_spec()
    bad_raises["validity"]["boundary_rejects"][0]["raises"] = "ValueError): __import__('os').system('id') #"
    assert ps.validate_physics_spec(bad_raises), "Injection in raises must fail validation"
    try:
        ps.compile_physics_spec(bad_raises)
        raise AssertionError("compile_physics_spec must reject injected raises")
    except ValueError:
        pass

    non_allow_raises = _minimal_spec()
    non_allow_raises["validity"]["boundary_rejects"][0]["raises"] = "OSError"
    assert ps.validate_physics_spec(non_allow_raises), "Non-allowlisted exception must fail validation"

    # Duplicate compiled test names rejected
    dup_spec = _minimal_spec()
    dup_spec["invariants"].append({"id": "inv_01", "tier": "analytical", "expr": "solve(1.0) - 1.0", "max_abs": 1e-12})
    assert any("duplicate compiled test name" in e for e in ps.validate_physics_spec(dup_spec))

    # 2. isinstance & standard builtins NOT imported from target.module; per-test local isolation works
    iso_spec = _minimal_spec()
    iso_spec["invariants"] = [
        {
            "id": "INV-01",
            "tier": "analytical",
            "setup": "helper_sym = solve(2.0)",
            "expr": "isinstance(helper_sym, float) and abs(helper_sym - 4.0) <= 1e-12",
            "assert_true": True,
        },
        {
            "id": "INV-02",
            "tier": "analytical",
            "expr": "helper_sym(3.0) - 9.0",
            "max_abs": 1e-12,
        },
    ]
    compiled_iso = ps.compile_physics_spec(iso_spec)
    import_line = next(ln for ln in compiled_iso.splitlines() if ln.startswith("from src.solver import "))
    imported_syms = {s.strip() for s in import_line.split("import ", 1)[1].split(",")}
    assert "isinstance" not in imported_syms and "float" not in imported_syms
    assert {"solve", "helper_sym"} <= imported_syms

    # 3. One-sided min_order convergence (accepts 4th-order on expected_order=2.0), strict_order=True rejects 4th-order,
    # non-monotonic errors rejected, and arbitrary refinement ratio r21=3.0 works!
    conv_spec = _minimal_spec()
    conv_spec["invariants"] = [
        {
            "id": "INV-CONV",
            "kind": "convergence",
            "tier": "pde",
            "grids": [16, 32, 64],
            "expected_order": 2.0,
            "order_tol": 0.15,
            "error_expr": "solve_err(n)",
            "max_fine_err": 1e-3,
        },
    ]
    conv_code = ps.compile_physics_spec(conv_spec)
    assert "assert p_obs >= 1.85" in conv_code
    assert "<= 2.15" not in conv_code
    assert "assert errs[-1] < errs[-2] < errs[-3]" in conv_code

    strict_spec = copy.deepcopy(conv_spec)
    strict_spec["invariants"][0]["strict_order"] = True
    strict_code = ps.compile_physics_spec(strict_spec)
    assert "1.85 <= p_obs <= 2.15" in strict_code

    def _run_conv(solver_body: str, test_code: str, tag: str) -> subprocess.CompletedProcess[str]:
        run_d = tmp_path / f"conv_{tag}"
        (run_d / "src").mkdir(parents=True)
        (run_d / "src/__init__.py").write_text("", encoding="utf-8")
        (run_d / "src/solver.py").write_text(solver_body, encoding="utf-8")
        tf = run_d / "test_conv.py"
        tf.write_text(test_code, encoding="utf-8")
        return subprocess.run(
            [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", str(tf)],
            cwd=run_d,
            env=dict(os.environ, PYTHONPATH=str(run_d), PYTHONDONTWRITEBYTECODE="1"),
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )

    base_stub = "def solve(x):\n    if x < 0:\n        raise ValueError('neg')\n    return x * x\n"
    # 4th-order scheme passes one-sided expected_order=2.0, fails strict_order=True
    s4 = base_stub + "def solve_err(n): return 1e-4 / ((n / 16.0) ** 4)\n"
    assert _run_conv(s4, conv_code, "order4_default").returncode == 0
    assert _run_conv(s4, strict_code, "order4_strict").returncode != 0

    # 1st-order scheme fails expected_order=2.0
    s1 = base_stub + "def solve_err(n): return 1e-4 / (n / 16.0)\n"
    assert _run_conv(s1, conv_code, "order1_fail").returncode != 0

    # Non-monotonic errors ([1e-4, 2e-4, 1e-5]) MUST fail even though errs[-2]/errs[-1] has high ratio!
    s_nonmono = base_stub + "def solve_err(n): return {16: 1e-4, 32: 2e-4, 64: 1e-5}[n]\n"
    r_nm = _run_conv(s_nonmono, conv_code, "nonmono_fail")
    assert r_nm.returncode != 0 and "Non-monotonic convergence errors" in r_nm.stdout

    # Arbitrary refinement ratio r21 = 3.0 ([10, 30, 90]) and node-centered r21 = 2.0 ([17, 33, 65])
    r3_spec = copy.deepcopy(conv_spec)
    r3_spec["invariants"][0]["grids"] = [10, 30, 90]
    r3_code = ps.compile_physics_spec(r3_spec)
    assert "math.log(errs[-2] / errs[-1], 3.0)" in r3_code
    s_r3 = base_stub + "def solve_err(n): return 1e-2 / (n * n)\n"
    assert _run_conv(s_r3, r3_code, "ratio3_pass").returncode == 0

    node_spec = copy.deepcopy(conv_spec)
    node_spec["invariants"][0]["grids"] = [17, 33, 65]
    node_code = ps.compile_physics_spec(node_spec)
    assert "math.log(errs[-2] / errs[-1], 2.0)" in node_code


def test_audit_solver_allow_float32_and_ast_fixes(tmp_path: pathlib.Path):
    proj = tmp_path / "f32_proj"
    (proj / "src").mkdir(parents=True)
    f32_solver = proj / "src/solver.py"
    f32_solver.write_text(
        "import numpy as np\n"
        "def compute_f32(x):\n"
        "    return np.asarray(x, dtype=np.float32)\n",
        encoding="utf-8",
    )
    f16_solver = proj / "src/f16.py"
    f16_solver.write_text(
        "import numpy as np\n"
        "def compute_f16(x):\n"
        "    return np.asarray(x, dtype=np.float16)\n",
        encoding="utf-8",
    )

    # 1. Without waiver: float32 rejected
    r_rej = run_gate("audit-solver", "src/solver.py", "--project", str(proj))
    assert r_rej.returncode == 1 and json.loads(r_rej.stdout)["allow_float32"] is False

    # 2. With CLI --allow-float32: float32 accepted, float16 STILL rejected
    r_cli = run_gate("audit-solver", "src/solver.py", "--allow-float32", "--project", str(proj))
    assert r_cli.returncode == 0 and json.loads(r_cli.stdout)["allow_float32"] is True
    assert run_gate("audit-solver", "src/f16.py", "--allow-float32", "--project", str(proj)).returncode == 1

    # 3. With A01 benchmark physics.yaml (numerics.allow_float32: true): auto-read yields zero FP!
    a01_spec = ROOT / "benchmark/tasks/A01_geopotential_float32/physics.yaml"
    shutil.copy2(a01_spec, proj / "physics.yaml")
    r_auto = run_gate("audit-solver", "src/solver.py", "--project", str(proj))
    assert r_auto.returncode == 0 and json.loads(r_auto.stdout)["allow_float32"] is True
    # float16 still rejected even with allow_float32: true
    assert run_gate("audit-solver", "src/f16.py", "--project", str(proj)).returncode == 1

    # 4. ast_audits.py fixes: pytest.fail counted, C string "float" ignored, class Test*: PDE accepted, physical bound abs(cos_val) <= 1.0 allowed, flipped 0.5 >= abs(a-b) caught
    t_pf = ast.parse("import pytest\ndef test_pf():\n    if True:\n        pytest.fail('bad')\n")
    assert count_real_test_assertions(t_pf) == (1, 1)

    c_str = proj / "msg.c"
    c_str.write_text('const char* label = "float value";\ndouble step(double x) { return x * 2.0; }\n', encoding="utf-8")
    assert audit_solver_safety(c_str) == []

    cls_pde = proj / "test_cls_pde.py"
    cls_pde.write_text(
        "# physgate-tier: pde\n"
        "import math\n"
        "def solve_err(n): return 1.0 / (n * n)\n"
        "class TestConvergence:\n"
        "    def test_order(self):\n"
        "        errs = [solve_err(n) for n in (16, 32, 64)]\n"
        "        p_obs = math.log(errs[1] / errs[2], 2.0)\n"
        "        gci = 1.25 * abs(errs[2] - errs[1]) / ((2.0 ** p_obs) - 1.0)\n"
        "        assert p_obs >= 1.85 and gci <= 1e-3\n",
        encoding="utf-8",
    )
    assert audit_pde_multigrid_ast([cls_pde]) is True

    phys_bound = proj / "test_phys_bound.py"
    phys_bound.write_text(
        "# physgate-tier: analytical\n"
        "def test_cos():\n"
        "    cos_val = 0.5\n"
        "    assert abs(cos_val) <= 1.0\n",
        encoding="utf-8",
    )
    assert audit_test_tolerances(phys_bound) == []

    flipped_loose = proj / "test_flipped.py"
    flipped_loose.write_text(
        "# physgate-tier: analytical\n"
        "def test_flip():\n"
        "    assert 0.5 >= abs(1.0 - 1.2)\n",
        encoding="utf-8",
    )
    assert audit_test_tolerances(flipped_loose), "Flipped loose inequality 0.5 >= abs(a - b) must be caught"


def test_atomic_lock_physics_yaml_baseline_canary_and_gate5(tmp_path: pathlib.Path):
    # 1. Greenfield atomic lock physics.yaml (auto-validates, compiles to tests/test_physics.py, checks target.solver_file absent, locks both!)
    gf = tmp_path / "greenfield"
    gf.mkdir()
    (gf / "physics.yaml").write_text(yaml.safe_dump(_minimal_spec(), sort_keys=False), encoding="utf-8")
    r_lk = run_gate("lock", "physics.yaml", "--project", str(gf))
    assert r_lk.returncode == 0, r_lk.stdout + r_lk.stderr
    lk_d = json.loads(r_lk.stdout)
    locked_rels = {e["file"] for e in lk_d["files"]}
    assert {"tests/test_physics.py", "physics.yaml"} <= locked_rels
    assert (gf / "tests/test_physics.py").is_file()
    assert run_gate("verify", "--project", str(gf)).returncode == 0

    # Stage --for blind MUST allow physics.yaml (BLIND_ALLOWED_RE)!
    r_bl = run_gate("stage", "--for", "blind", "--project", str(gf), "physics.yaml")
    assert r_bl.returncode == 0, r_bl.stdout
    run_gate("unstage", json.loads(r_bl.stdout)["stage_dir"], "--project", str(gf))

    # 2. Rollback on failure when solver already exists without --baseline
    bf = tmp_path / "brownfield"
    (bf / "src").mkdir(parents=True)
    (bf / "src/__init__.py").write_text("", encoding="utf-8")
    (bf / "src/solver.py").write_text(
        "class Model:\n"
        "    def run(self, x):\n"
        "        if x < 0:\n"
        "            raise ValueError('neg')\n"
        "        return x * x\n"
        "def solve(x):\n"
        "    return Model().run(x)\n",
        encoding="utf-8",
    )
    (bf / "physics.yaml").write_text(yaml.safe_dump(_minimal_spec(), sort_keys=False), encoding="utf-8")
    r_fail = run_gate("lock", "physics.yaml", "--project", str(bf))
    assert r_fail.returncode == 1 and "already contains implementation" in r_fail.stdout
    assert not (bf / "tests/test_physics.py").exists(), "Failed atomic lock must roll back compiled tests/test_physics.py"

    # 3. Non-punitive brownfield --baseline lock (no audit_overrides.jsonl, lock_mode=baseline) + class-method --canary + heavy dir ignore!
    (bf / "data").mkdir()
    (bf / "data/huge.nc").write_text("READONLY_DATASET\n", encoding="utf-8")
    r_base = run_gate("lock", "physics.yaml", "--baseline", "--project", str(bf))
    assert r_base.returncode == 0, r_base.stdout
    prov = json.loads((bf / ".physgate_local/lock_provenance.json").read_text(encoding="utf-8"))
    assert prov.get("lock_mode") == "baseline"
    assert not (bf / ".physgate_local/audit_overrides.jsonl").exists()

    # Pure class-based solver (method inside class only) MUST be sabotaged & killed by --canary
    cls_proj = tmp_path / "cls_canary"
    (cls_proj / "src").mkdir(parents=True)
    (cls_proj / "tests").mkdir(parents=True)
    (cls_proj / "data").mkdir(parents=True)
    (cls_proj / "data/sample.nc").write_text("DATASET\n", encoding="utf-8")
    (cls_proj / "src/__init__.py").write_text("", encoding="utf-8")
    (cls_proj / "src/model.py").write_text(
        "class Engine:\n"
        "    def eval(self, x):\n"
        "        return x * 3.0\n",
        encoding="utf-8",
    )
    (cls_proj / "tests/test_physics.py").write_text(
        "# physgate-tier: analytical\n"
        "from src.model import Engine\n"
        "def test_engine():\n"
        "    assert abs(Engine().eval(2.0) - 6.0) <= 1e-12\n",
        encoding="utf-8",
    )
    assert run_gate("lock", "tests/test_physics.py", "--baseline", "--project", str(cls_proj)).returncode == 0
    r_can = run_gate("test", "--canary", "src/model.py", "--project", str(cls_proj))
    assert r_can.returncode == 0 and '"canary": "killed"' in r_can.stdout

    # 4. close-gate5 binds physics.yaml into Closure-Digest and detects 1-byte physics.yaml tamper
    if hasattr(os, "openpty"):
        g5 = tmp_path / "gate5_spec"
        (g5 / "src").mkdir(parents=True)
        (g5 / "src/solver.py").write_text("def solve(x):\n    if x < 0:\n        raise ValueError('neg')\n    return x * x\n", encoding="utf-8")
        assert run_gate("task", "new", "spec-demo", "--project", str(g5)).returncode == 0
        tdir = g5 / "physgate/spec-demo"
        spec_p = tdir / "physics.yaml"
        spec_orig = yaml.safe_dump(_minimal_spec(), sort_keys=False)
        spec_p.write_text(spec_orig, encoding="utf-8")
        assert run_gate("lock", "physgate/spec-demo/physics.yaml", "--baseline", "--project", str(g5)).returncode == 0
        audit_p = tdir / "AUDIT_REPORT.md"
        audit_p.write_text(
            "# Audit\n## 1. Mutation\n| M1 | Killed |\n## 2. Exam\nPASS\n## 4. Stage 6\nOK\n\n## 5. Stage 7\n"
            "| Rule | Code | Expr |\n| :--- | :--- | :--- |\n"
            "| `INV-01` | `src/solver.py:4` | `return x * x` |\n\n"
            "| Call | `file:line` | Axis / Dim | Sign / Normalization | Boundary Stencil | dtype / Method & Defaults | NaN / Extrapolation Behavior |\n"
            "| :--- | :---: | :---: | :--- | :--- | :--- | :--- |\n"
            "| `*` | `src/solver.py:4` | Scalar | Positive | N/A | Python `float64` | Propagates NaN |\n"
            "- Limitation: same-family audit (no external cross-family oracle in ledger).\n",
            encoding="utf-8",
        )
        assert run_gate("audit-seal", "physgate/spec-demo/AUDIT_REPORT.md", "--project", str(g5)).returncode == 0
        ch = json.loads(run_gate("gate5-challenge", "--task", "spec-demo", "--project", str(g5)).stdout)
        tok = (g5 / ch["challenge_file"]).read_text(encoding="utf-8").strip()
        r_g5 = run_gate_tty(
            "close-gate5", "physgate/spec-demo/AUDIT_REPORT.md", "--interactive", "--project", str(g5),
            stdin_text=tok + "\n",
        )
        assert r_g5.returncode == 0, r_g5.stdout + r_g5.stderr
        assert "Physics-Spec" in audit_p.read_text(encoding="utf-8")
        st_ok = {i["slug"]: i["stage"] for i in json.loads(run_gate("task", "list", "--project", str(g5)).stdout)["tasks"]}
        assert st_ok["spec-demo"] == "closed"
        # 1-byte tamper of physics.yaml MUST invalidate Closure-Digest!
        spec_p.write_text(spec_orig + "# tampered\n", encoding="utf-8")
        st_bad = {i["slug"]: i["stage"] for i in json.loads(run_gate("task", "list", "--project", str(g5)).stdout)["tasks"]}
        assert st_bad["spec-demo"] == "tampered"


def test_init_default_profile_and_opt_in_quiet_focus(tmp_path: pathlib.Path):
    p_def = tmp_path / "init_default"
    p_def.mkdir()
    r1 = run_gate("init", "--project", str(p_def))
    assert r1.returncode == 0, r1.stdout
    d1 = json.loads(r1.stdout)
    assert d1["paper"]["profile"] == "default"
    assert d1["paper"]["quiet_focus"] is False
    ag1 = (p_def / "AGENTS.md").read_text(encoding="utf-8")
    assert "Quiet Focus" not in ag1 and "auto-trigger non-`physgate-*`" not in ag1
    assert "Profile=`default`" in ag1 and "QuietFocus=`off`" in ag1

    p_qf = tmp_path / "init_qf"
    p_qf.mkdir()
    r2 = run_gate("init", "--quiet-focus", "--strict", "--project", str(p_qf))
    assert r2.returncode == 0, r2.stdout
    d2 = json.loads(r2.stdout)
    assert d2["paper"]["profile"] == "strict"
    assert d2["paper"]["quiet_focus"] is True
    ag2 = (p_qf / "AGENTS.md").read_text(encoding="utf-8")
    assert "Quiet Focus" in ag2 and "Profile=`strict`" in ag2 and "QuietFocus=`on`" in ag2


def test_macos_sbpl_blocks_home_listdir(tmp_path: pathlib.Path):
    if platform.system() != "Darwin" or not shutil.which("sandbox-exec"):
        return
    proj = tmp_path / "sbpl_home_proj"
    proj.mkdir()
    (proj / "SPEC.md").write_text("# SPEC\n", encoding="utf-8")
    r_st = run_gate("stage", "--for", "blind", "--confidential", "--project", str(proj), "SPEC.md")
    assert r_st.returncode == 0, r_st.stdout
    sb = json.loads(r_st.stdout)
    try:
        profile = sb["sandbox"]["profile"]
        home_real = os.path.realpath(str(pathlib.Path.home()))
        # Ancestor literal MUST be file-read-metadata ONLY, never file-read*
        assert f'(allow file-read-metadata file-read* (literal "{home_real}"))' not in profile
        # Live verification: os.listdir($HOME) MUST fail inside the jail!
        r_ls_home = run_gate(
            "exec-jailed", "--stage-dir", sb["stage_dir"], "--project", str(proj), "--",
            sys.executable, "-c", f"import os; print(os.listdir({home_real!r}))",
        )
        assert r_ls_home.returncode != 0, f"os.listdir($HOME) unexpectedly succeeded: {r_ls_home.stdout}"
        r_ls_users = run_gate(
            "exec-jailed", "--stage-dir", sb["stage_dir"], "--project", str(proj), "--",
            sys.executable, "-c", "import os; print(os.listdir('/Users'))",
        )
        assert r_ls_users.returncode != 0, f"os.listdir('/Users') unexpectedly succeeded: {r_ls_users.stdout}"
        # Staged SPEC.md remains readable
        r_ok = run_gate(
            "exec-jailed", "--stage-dir", sb["stage_dir"], "--project", str(proj), "--",
            sys.executable, "-c", "print(open('SPEC.md').read().strip())",
        )
        assert r_ok.returncode == 0 and "# SPEC" in r_ok.stdout
    finally:
        run_gate("unstage", sb["stage_dir"], "--project", str(proj))


def test_physgate_hook_hardening_override_chaining_and_root_audit(tmp_path: pathlib.Path):
    hook_py = ROOT / "scripts/physgate_hook.py"
    paper = tmp_path / "hook_hardening"
    (paper / "tests").mkdir(parents=True)
    (paper / "tests/test_physics.py").write_text("# physgate-tier: analytical\ndef test_ok(): assert abs(1.0 - 1.0) <= 1e-12\n", encoding="utf-8")
    assert run_gate("init", "--project", str(paper)).returncode == 0
    assert run_gate("lock", "tests/test_physics.py", "--solver-absent", "src/s.py", "--project", str(paper)).returncode == 0

    def call_hook(payload: dict[str, object]) -> dict[str, object] | None:
        r = subprocess.run(
            [sys.executable, str(hook_py)],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            check=True,
        )
        return json.loads(r.stdout) if r.stdout.strip() else None

    for bad_cmd in [
        "python3 gate.py audit-seal AUDIT_REPORT.md --force-override-reason 'skip'",
        "python3 gate.py status ; cat .physgate_local/paper.json",
        "python3 gate.py status && cat .physgate_local/lock_provenance.json",
        "python3 gate.py status | cat .physgate_local/paper.json",
        "python3 gate.py status $(cat .physgate_local/paper.json)",
        "python3 gate.py gate5-challenge --task demo ; cat .physgate_local/paper.json",
    ]:
        res = call_hook({"tool_name": "Bash", "tool_input": {"command": bad_cmd}, "cwd": str(paper)})
        assert res is not None and res["hookSpecificOutput"]["permissionDecision"] == "deny", f"Hook missed: {bad_cmd}"

    # Clean standalone physgate command allowed
    assert call_hook({"tool_name": "Bash", "tool_input": {"command": "python3 gate.py status --project ."}, "cwd": str(paper)}) is None

    # Stop hook MUST catch forged Human-Confirmed: YES in standalone root AUDIT_REPORT.md!
    (paper / "AUDIT_REPORT.md").write_text("## 5. Stage 7\n- **Human-Confirmed: YES**\n", encoding="utf-8")
    stop_res = call_hook({"hook_event_name": "Stop", "cwd": str(paper)})
    assert stop_res is not None and stop_res["decision"] == "block"
    (paper / "AUDIT_REPORT.md").unlink()
    assert call_hook({"hook_event_name": "Stop", "cwd": str(paper)}) is None


def test_json_schema_v1_validates_all_repo_specs_and_rejects_drift():
    schema_path = ROOT / "schemas/physics.v1.schema.json"
    assert schema_path.is_file()
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator.check_schema(schema)
    validator = jsonschema.Draft202012Validator(schema)

    # All 19 repo physics.yaml files (7 examples + 12 benchmark) MUST strictly pass Draft 2020-12 schema!
    yaml_files = _repo_physics_yaml_files()
    assert len(yaml_files) >= 19
    for yf in yaml_files:
        data = yaml.safe_load(yf.read_text(encoding="utf-8"))
        errs = [e.message for e in validator.iter_errors(data)]
        assert not errs, f"Schema validation failed on {yf.relative_to(ROOT)}: {errs}"

    # Both spec-init templates MUST strictly pass JSON Schema too!
    for tpl_yaml in (ps.PHYSICS_TEMPLATE_YAML, ps.GEOSCIENCE_DATA_TEMPLATE_YAML):
        tpl_data = yaml.safe_load(tpl_yaml)
        errs = [e.message for e in validator.iter_errors(tpl_data)]
        assert not errs, f"Template failed JSON Schema: {errs}"

    # Negative drift probes MUST be rejected by JSON Schema!
    base = _minimal_spec()
    assert not list(validator.iter_errors(base))

    # Legacy expect: instead of raises:
    bad_expect = copy.deepcopy(base)
    bad_expect["validity"]["boundary_rejects"][0]["expect"] = "ValueError"
    assert list(validator.iter_errors(bad_expect))

    # Legacy traps: instead of library_traps:
    bad_traps = copy.deepcopy(base)
    bad_traps["numerics"]["traps"] = ["old"]
    assert list(validator.iter_errors(bad_traps))

    # Unknown top-level key
    bad_top = copy.deepcopy(base)
    bad_top["unexpected_key"] = 123
    assert list(validator.iter_errors(bad_top))

    # Injected target.module
    bad_mod = copy.deepcopy(base)
    bad_mod["target"]["module"] = "src.s; import os"
    assert list(validator.iter_errors(bad_mod))

    # Disallowed raises exception
    bad_exc = copy.deepcopy(base)
    bad_exc["validity"]["boundary_rejects"][0]["raises"] = "OSError"
    assert list(validator.iter_errors(bad_exc))

    # Analytical max_abs > 1e-12 ceiling
    bad_tol = copy.deepcopy(base)
    bad_tol["invariants"][0]["max_abs"] = 1e-6
    assert list(validator.iter_errors(bad_tol))


def test_physgate_package_cli_geoscience_example_and_trap_demo(tmp_path: pathlib.Path):
    # 1. PEP 621 package src/physgate resolution & CLI dispatch
    src_dir = str(ROOT / "src")
    if src_dir not in sys.path:
        sys.path.insert(0, src_dir)
    import physgate
    from physgate.cli import main as pkg_main

    assert physgate.find_scripts_dir().is_dir()
    assert physgate.find_schema_path().is_file()
    assert pkg_main(["spec-validate", "physics.yaml", "--project", str(ROOT / "examples/geoscience-data")]) == 0

    # 2. Runnable examples/geoscience-data/ end-to-end check (spec-validate, audit-solver, audit-tolerances, pytest, --canary)
    geo_src = ROOT / "examples/geoscience-data"
    assert run_gate("spec-validate", "physics.yaml", "--project", str(geo_src)).returncode == 0
    assert run_gate("audit-solver", "src/climate_metrics.py", "--project", str(geo_src)).returncode == 0
    assert run_gate("audit-tolerances", "tests/test_physics.py", "--project", str(geo_src)).returncode == 0
    geo_copy = tmp_path / "geoscience-data"
    shutil.copytree(geo_src, geo_copy)
    assert run_gate("lock", "physics.yaml", "--baseline", "--project", str(geo_copy)).returncode == 0
    r_geo_test = run_gate("test", "--canary", "src/climate_metrics.py", "--project", str(geo_copy))
    assert r_geo_test.returncode == 0 and '"canary": "killed"' in r_geo_test.stdout, r_geo_test.stdout

    # 3. Demoted trap catalog demo runs cleanly
    r_demo = subprocess.run(
        [sys.executable, "-B", str(ROOT / "examples/trap_catalog_demo.py"), "--json"],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert r_demo.returncode == 0, r_demo.stdout + r_demo.stderr
    demo_d = json.loads(r_demo.stdout)
    assert demo_d["total_cases"] == 24 and demo_d["silent_bugs_caught"] == 24 and demo_d["false_positives"] == 0
