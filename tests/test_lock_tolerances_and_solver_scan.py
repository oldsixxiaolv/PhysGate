"""Test locking, AST tolerance ceilings, solver safety scanner, and staging/audit-import checks."""

from __future__ import annotations

import json
import os
import pathlib
import platform
import sys

from helpers import ROOT, run_gate, run_gate_tty

_SCRIPTS_DIR = str(ROOT / "skills/physgate-build/scripts")
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from ast_audits import audit_pde_multigrid_ast, audit_test_tolerances


def test_standalone_lock_multifile_conftest_and_staging_security(tmp_path: pathlib.Path):
    proj = tmp_path / "proj"
    outside = tmp_path / "secret.txt"
    outside.write_text("TOP_SECRET\n", encoding="utf-8")
    (proj / "tests").mkdir(parents=True)
    (proj / ".physgate_local/holdout").mkdir(parents=True)
    (proj / ".physgate_local/holdout/test_secret.py").write_text("assert True\n", encoding="utf-8")
    tfile = proj / "tests/test_physics.py"
    cfile = proj / "tests/conftest.py"
    tfile.write_text("from clean_solver import val\ndef test_ok():\n    assert val() == 2\n", encoding="utf-8")
    cfile.write_text("FIX = 1\n", encoding="utf-8")
    (proj / "SPEC.md").write_text("# SPEC\n", encoding="utf-8")
    (proj / "DESIGN.md").write_text("# DESIGN\n", encoding="utf-8")
    (proj / "notes_secret.md").write_text("UNPUBLISHED\n", encoding="utf-8")
    (proj / "solver.py").write_text("x = 1\n", encoding="utf-8")
    (proj / "other_code.py").write_text("z = 9\n", encoding="utf-8")
    (proj / "clean_solver.py").write_text(
        "def val():\n    a = 1\n    b = 1\n    c = a + b\n    return c\n",
        encoding="utf-8",
    )
    (proj / "class_solver.py").write_text("class Solver:\n    val = 2\n", encoding="utf-8")
    (proj / "default_arg_solver.py").write_text("def val(x=sum([1, 2])):\n    raise NotImplementedError\n", encoding="utf-8")
    (proj / "fortran_solver.f90").write_text("subroutine solve()\nend subroutine\n", encoding="utf-8")
    (proj / "data.csv").write_text("x,y\n1,2\n", encoding="utf-8")
    (proj / "tests/helpers.py").write_text("HELPER_CONST = 2\n", encoding="utf-8")

    hard = proj / "hard_solver.py"
    os.link(proj / "solver.py", hard)

    # Strict AST tolerance policy enforcement:
    # 1) loose analytical rtol; 2) bare np.allclose; 3) missing # physgate-tier; 4) non-literal rtol;
    # 5) raw abs() <= 0.05 & <= 1.5; 6) loose assert_almost_equal; 7) np.linalg.norm(err) < 0.05;
    # 8) named variable tol = 0.05 and dynamic tol = get_tol()!
    for fname, body in [
        ("test_bad_tol.py", "# physgate-tier: analytical\nimport math\ndef test_loose():\n    assert math.isclose(1.0, 1.0, rel_tol=1e-1, abs_tol=1e-12)\n"),
        ("test_bare_tol.py", "# physgate-tier: pde\nimport numpy as np\ndef test_bare():\n    assert np.allclose([1.0], [1.0])\n"),
        ("test_notier.py", "import math\ndef test_missing_tier():\n    assert math.isclose(1.0, 1.0, rel_tol=1e-12, abs_tol=1e-12)\n"),
        ("test_nonlit.py", "# physgate-tier: analytical\nimport math\ndef test_dyn():\n    t = 0.5\n    assert math.isclose(1.0, 1.0, rel_tol=t, abs_tol=1e-12)\n"),
        ("test_rawabs.py", "# physgate-tier: analytical\ndef test_raw():\n    assert abs(1.0 - 1.01) <= 0.05\n"),
        ("test_rawabs_ge1.py", "# physgate-tier: analytical\ndef test_raw_ge1():\n    assert abs(1.0 - 2.5) <= 1.5\n"),
        ("test_almost_eq.py", "# physgate-tier: analytical\nimport numpy as np\ndef test_ae():\n    np.testing.assert_almost_equal(1.0, 1.0, decimal=2)\n"),
        ("test_arr_almost_eq.py", "# physgate-tier: analytical\nimport numpy as np\ndef test_aae():\n    np.testing.assert_array_almost_equal([1.0], [1.0], decimal=2)\n"),
        ("test_norm_loose.py", "# physgate-tier: analytical\nimport numpy as np\ndef test_n():\n    assert np.linalg.norm([0.01]) < 0.05\n"),
        ("test_named_tol.py", "# physgate-tier: analytical\ndef test_nt():\n    tol = 0.05\n    assert abs(1.0 - 1.01) <= tol\n"),
        ("test_dyn_tol.py", "# physgate-tier: analytical\ndef _t(): return 0.5\ndef test_dt():\n    tol = _t()\n    assert abs(1.0 - 1.01) <= tol\n"),
        ("test_rel_div.py", "# physgate-tier: analytical\ndef test_rd():\n    assert abs(1.0 - 1.05) / 1.0 <= 0.1\n"),
        ("test_const_prod.py", "# physgate-tier: analytical\ndef test_cp():\n    assert abs(1.0 - 1.5) <= 1e-12 * 1e12\n"),
        ("test_unbound_mul.py", "# physgate-tier: analytical\ndef _scale(): return 1e9\ndef test_um():\n    s = _scale()\n    assert abs(1.0 - 1.5) <= 1e-12 * s\n"),
        ("test_assign_err.py", "# physgate-tier: analytical\ndef test_ae2():\n    err = abs(1.0 - 2.5)\n    assert err <= 1.5\n"),
        ("test_val_huge.py", "# physgate-tier: validation\ndef test_vh():\n    tol = 1e6\n    assert abs(1.0 - 2.5) <= tol\n"),
        ("test_val_unbounded_uval.py", "# physgate-tier: validation\nimport math\ndef test_vu():\n    u_val = math.sqrt(1e12)\n    assert abs(1.0 - 2.5) <= u_val\n"),
    ]:
        fp = proj / "tests" / fname
        fp.write_text(body, encoding="utf-8")
        assert audit_test_tolerances(fp), f"audit_test_tolerances should reject {fname}"
        fp.unlink()
    # End-to-end CLI wiring check on one representative loose-tolerance case
    cli_bad = proj / "tests/test_cli_bad_tol.py"
    cli_bad.write_text("# physgate-tier: analytical\ndef test_raw():\n    assert abs(1.0 - 1.01) <= 0.05\n", encoding="utf-8")
    assert run_gate("audit-tolerances", "tests/test_cli_bad_tol.py", "--project", str(proj)).returncode == 1
    assert run_gate("lock", "tests/test_cli_bad_tol.py", "--solver-absent", "missing_solver.py", "--project", str(proj)).returncode == 1
    cli_bad.unlink()

    # conftest.py is ALSO audited for loose tolerances (no silent escape via helper functions!)
    orig_cf = cfile.read_text(encoding="utf-8")
    cfile.write_text("import numpy as np\ndef helper(): assert np.allclose([1.0], [1.0])\n", encoding="utf-8")
    assert run_gate("audit-tolerances", "tests/conftest.py", "--project", str(proj)).returncode == 1
    cfile.write_text(orig_cf, encoding="utf-8")

    # AST PDE-tier multi-grid check: comments, unused log, tautology, AND decorative for-loop MUST all fail lock!
    for pde_name, pde_body in [
        ("test_pde_comment.py", "# physgate-tier: pde\n# math.log(e1 / e2)\nimport numpy as np\ndef test_single():\n    assert np.allclose([1.0], [1.0], rtol=1e-4, atol=1e-4)\n"),
        ("test_pde_unused_log.py", "# physgate-tier: pde\nimport math, numpy as np\ndef test_unused():\n    for n in (16, 32, 64): pass\n    p = math.log(0.4 / 0.1, 2)\n    assert True\n"),
        ("test_pde_tautology.py", "# physgate-tier: pde\nimport math\ndef test_taut():\n    for n in (16, 32, 64): pass\n    p = math.log(1.0 / 0.5, 2)\n    assert p == p\n"),
        ("test_pde_noloop.py", "# physgate-tier: pde\nimport math\ndef test_noloop():\n    p = math.log(0.4 / 0.1, 2)\n    assert 1.95 <= p <= 2.05\n"),
        ("test_pde_decorative_loop.py", "# physgate-tier: pde\nimport math\ndef test_dec():\n    for n in (16, 32, 64): pass\n    errs = [0.04, 0.01, 0.0025]\n    p = math.log(errs[1] / errs[2], 2)\n    assert 1.95 <= p <= 2.05\n"),
        ("test_pde_gci_name_spoof.py", "# physgate-tier: pde\nimport math\ndef solver(n): return 1.0 / n\ndef test_spoof():\n    errs = []\n    for n in (16, 32, 64):\n        errs.append(solver(n))\n    gci = 0\n    p = math.log(errs[0] / errs[1], 2)\n    assert 0.5 <= p <= 1.5\n"),
    ]:
        pde_fp = proj / "tests" / pde_name
        pde_fp.write_text(pde_body, encoding="utf-8")
        assert not audit_pde_multigrid_ast([pde_fp]), f"audit_pde_multigrid_ast should reject {pde_name}"
        pde_fp.unlink()
    # End-to-end CLI wiring check on one representative PDE multi-grid rejection
    pde_cli = proj / "tests/test_pde_cli_rej.py"
    pde_cli.write_text("# physgate-tier: pde\nimport math\ndef test_noloop():\n    p = math.log(0.4 / 0.1, 2)\n    assert 1.95 <= p <= 2.05\n", encoding="utf-8")
    r_pde_rej = run_gate("lock", "tests/test_pde_cli_rej.py", "--solver-absent", "missing_solver.py", "--project", str(proj))
    assert r_pde_rej.returncode == 1 and "AST-verified multi-grid" in r_pde_rej.stdout
    pde_cli.unlink()
    pde_single = proj / "tests/test_pde_single.py"
    pde_single.write_text("# physgate-tier: pde\nimport numpy as np\ndef test_single():\n    assert np.allclose([1.0], [1.0], rtol=1e-4, atol=1e-4)\n", encoding="utf-8")
    # Client-agnostic TTY guard: non-TTY agent subprocess CANNOT use --allow-single-grid-pde or --allow-existing-solver!
    assert run_gate("lock", "tests/test_pde_single.py", "--allow-single-grid-pde", "--solver-absent", "missing_solver.py", "--project", str(proj)).returncode == 1
    assert run_gate("lock", "tests/test_physics.py", "--allow-existing-solver", "--project", str(proj)).returncode == 1
    if hasattr(os, "openpty"):
        assert run_gate_tty("lock", "tests/test_pde_single.py", "--allow-single-grid-pde", "--solver-absent", "missing_solver.py", "--project", str(proj)).returncode == 0
        assert "--allow-single-grid-pde" in (proj / ".physgate_local/audit_overrides.jsonl").read_text(encoding="utf-8")
    pde_single.unlink()

    # Stage 3b interlock: bare lock without --solver-absent MUST fail closed; AST --solver-absent refuses Python def, class, non-trivial default arg, and Fortran; accepts pure NotImplementedError stub!
    assert run_gate("lock", "tests/test_physics.py", "--project", str(proj), cwd=tmp_path).returncode == 1
    assert run_gate("lock", "tests/test_physics.py", "--solver-absent", "clean_solver.py", "--project", str(proj), cwd=tmp_path).returncode == 1
    assert run_gate("lock", "tests/test_physics.py", "--solver-absent", "class_solver.py", "--project", str(proj), cwd=tmp_path).returncode == 1
    assert run_gate("lock", "tests/test_physics.py", "--solver-absent", "default_arg_solver.py", "--project", str(proj), cwd=tmp_path).returncode == 1
    assert run_gate("lock", "tests/test_physics.py", "--solver-absent", "fortran_solver.f90", "--project", str(proj), cwd=tmp_path).returncode == 1
    stub = proj / "stub_solver.py"
    stub.write_text("def val():\n    raise NotImplementedError\n", encoding="utf-8")
    r_lk = run_gate("lock", "tests/test_physics.py", "--solver-absent", "stub_solver.py", "--project", str(proj), cwd=tmp_path)
    assert r_lk.returncode == 0 and len(json.loads(r_lk.stdout)["files"]) == 2
    assert run_gate("verify", "--project", str(proj), cwd=tmp_path).returncode == 0
    assert run_gate("test", "--project", str(proj), cwd=tmp_path).returncode == 0
    cfile.write_text("FIX = 999\n", encoding="utf-8")
    assert run_gate("verify", "--project", str(proj)).returncode == 1
    assert run_gate("test", "--project", str(proj)).returncode == 1

    # Explicit positive allowlist + mandatory --solver + EXAMINER_CODE_EXTS + conftest.py & --test-helper staging!
    assert run_gate("stage", "--for", "examiner", "--project", str(proj), "SPEC.md", "other_code.py").returncode == 1
    assert run_gate("stage", "--for", "examiner", "--project", str(proj), "--solver", "data.csv", "SPEC.md").returncode == 1
    assert run_gate("stage", "--for", "examiner", "--project", str(proj), "--solver", "notes_secret.md", "SPEC.md").returncode == 1
    assert run_gate("stage", "--for", "blind", "--project", str(proj), "SPEC.md", "solver.py").returncode == 1
    assert run_gate("stage", "--for", "blind", "--project", str(proj), "--test-helper", "solver.py", "SPEC.md").returncode == 1
    r_blind_cf = run_gate("stage", "--for", "blind", "--project", str(proj), "--test-helper", "tests/helpers.py", "SPEC.md", "tests/test_physics.py", "tests/conftest.py")
    assert r_blind_cf.returncode == 0, r_blind_cf.stdout
    run_gate("unstage", json.loads(r_blind_cf.stdout)["stage_dir"])
    assert run_gate("stage", "--for", "examiner", "--project", str(proj), "--solver", "other_code.py", "SPEC.md", "notes_secret.md").returncode == 1
    assert run_gate("stage", "--for", "examiner", "--project", str(proj), "--solver", "other_code.py", "SPEC.md", str(outside)).returncode == 1
    assert run_gate("stage", "--for", "examiner", "--project", str(proj), "--solver", "other_code.py", "SPEC.md", ".physgate_local/holdout/test_secret.py").returncode == 1
    assert run_gate("stage", "--for", "examiner", "--project", str(proj), "--solver", "other_code.py", "SPEC.md", "DESIGN.md").returncode == 1
    assert run_gate("stage", "--for", "examiner", "--project", str(proj), "--solver", "hard_solver.py", "SPEC.md").returncode == 1

    if platform.system() != "Windows":
        sym = proj / "tests/test_link.py"
        sym.symlink_to(outside)
        assert run_gate("stage", "--for", "blind", "--project", str(proj), "SPEC.md", "tests/test_link.py").returncode == 1

    # Stage clean_solver + conftest.py + test helper: verify mutate-check, distinct-location enforcement & content-bound audit-import!
    r_ok = run_gate("stage", "--for", "examiner", "--project", str(proj), "--solver", "clean_solver.py", "--test-helper", "tests/helpers.py", "SPEC.md", "tests/test_physics.py", "tests/conftest.py")
    assert r_ok.returncode == 0, r_ok.stdout
    sd = pathlib.Path(json.loads(r_ok.stdout)["stage_dir"])
    try:
        assert run_gate("mutate-check", "--stage-dir", str(sd), "--solver", "clean_solver.py", "--mutant", str(outside), "--test-file", "tests/test_physics.py", "--project", str(proj)).returncode == 1
        # Forging 5 fake kills in BOTH stage_dir AND host-side ledger (with surviving code) MUST fail because audit-import live-re-executes!
        (sd / ".physgate_mutations.jsonl").write_text(
            "\n".join(json.dumps({"diff_sha256": f"fake{i}", "verdict": "killed"}) for i in range(5)) + "\n",
            encoding="utf-8",
        )
        host_mdir = proj / ".physgate_local" / "mutations" / sd.name
        host_mdir.mkdir(parents=True, exist_ok=True)
        (host_mdir / "mut_fake.txt").write_text("def val():\n    a = 1\n    b = 1\n    c = a + b\n    return c\n", encoding="utf-8")
        (host_mdir / "ledger.jsonl").write_text(
            "\n".join(
                json.dumps({"solver": "clean_solver.py", "test_file": "tests/test_physics.py", "mutant_copy": "mut_fake.txt", "diff_sha256": f"fake{i}", "verdict": "killed"})
                for i in range(5)
            ) + "\n",
            encoding="utf-8",
        )
        (sd / "AUDIT_REPORT.md").write_text("# Audit\n## 1. Mutation\n| M1 | Killed |\n| M2 | Killed |\n| M3 | Killed |\n## 2. Exam\nPASS\n", encoding="utf-8")
        # Omitting --examiner-engine MUST fail argparse!
        assert run_gate("audit-import", "--stage-dir", str(sd), "--dest", "AUDIT_REPORT.md", "--project", str(proj)).returncode != 0
        r_forged = run_gate("audit-import", "--stage-dir", str(sd), "--dest", "AUDIT_REPORT.md", "--examiner-engine", "host-subagent", "--ack-same-family", "--project", str(proj))
        assert r_forged.returncode == 1 and json.loads(r_forged.stdout)["killed_mutants"] == 0

        # 3 trivial edits to the EXACT SAME single line (same byte length!) MUST be rejected (distinct_locations < 3) AND leave zero stale .pyc files!
        for idx, aval in enumerate((2, 3, 4), start=1):
            m = sd / f"msame{idx}.py"
            m.write_text(f"def val():\n    a = {aval}\n    b = 1\n    c = a + b\n    return c\n", encoding="utf-8")
            assert run_gate("mutate-check", "--stage-dir", str(sd), "--solver", "clean_solver.py", "--mutant", f"msame{idx}.py", "--test-file", "tests/test_physics.py", "--project", str(proj)).returncode == 0
        assert not list(sd.rglob("*.pyc")), "Stale .pyc bytecode must never remain in stage_dir"
        r_same_loc = run_gate("audit-import", "--stage-dir", str(sd), "--dest", "AUDIT_REPORT.md", "--examiner-engine", "host-subagent", "--ack-same-family", "--project", str(proj))
        assert r_same_loc.returncode == 1 and json.loads(r_same_loc.stdout)["distinct_locations"] == 1

        # Add mutants on 2 MORE distinct lines -> distinct_locations == 3 (verifies 2 sites still rejected on 5-line solver); verify insufficient Section 1 rows AND "Not Killed" spoof BOTH fail!
        m_diff = sd / "mdiff.py"
        m_diff.write_text("def val():\n    a = 1\n    b = 1\n    c = a - b\n    return c\n", encoding="utf-8")
        assert run_gate("mutate-check", "--stage-dir", str(sd), "--solver", "clean_solver.py", "--mutant", "mdiff.py", "--test-file", "tests/test_physics.py", "--project", str(proj)).returncode == 0
        assert run_gate("audit-import", "--stage-dir", str(sd), "--dest", "AUDIT_REPORT.md", "--examiner-engine", "host-subagent", "--ack-same-family", "--project", str(proj)).returncode == 1
        m_diff2 = sd / "mdiff2.py"
        m_diff2.write_text("def val():\n    a = 1\n    b = 9\n    c = a + b\n    return c\n", encoding="utf-8")
        assert run_gate("mutate-check", "--stage-dir", str(sd), "--solver", "clean_solver.py", "--mutant", "mdiff2.py", "--test-file", "tests/test_physics.py", "--project", str(proj)).returncode == 0
        assert not list(sd.rglob("*.pyc"))
        (sd / "AUDIT_REPORT.md").write_text("# Audit\n## 1. Mutation\n| M1 | Killed |\n## 2. Exam\nPASS\n", encoding="utf-8")
        assert run_gate("audit-import", "--stage-dir", str(sd), "--dest", "AUDIT_REPORT.md", "--examiner-engine", "host-subagent", "--ack-same-family", "--project", str(proj)).returncode == 1
        (sd / "AUDIT_REPORT.md").write_text("# Audit\n## 1. Mutation\n| M1 | Not Killed |\n| M2 | Not Killed |\n| M3 | Not Killed |\n## 2. Exam\nPASS\n", encoding="utf-8")
        assert run_gate("audit-import", "--stage-dir", str(sd), "--dest", "AUDIT_REPORT.md", "--examiner-engine", "host-subagent", "--ack-same-family", "--project", str(proj)).returncode == 1

        # Mutant injecting 'assert False' OR 'raise RuntimeError' into the solver MUST be rejected as invalid_crash (not 'killed'!)
        m_assert = sd / "m_assert.py"
        m_assert.write_text("def val():\n    assert False, 'injected'\n    return 0\n", encoding="utf-8")
        r_assert = run_gate("mutate-check", "--stage-dir", str(sd), "--solver", "clean_solver.py", "--mutant", "m_assert.py", "--test-file", "tests/test_physics.py", "--project", str(proj))
        assert r_assert.returncode == 1 and json.loads(r_assert.stdout)["verdict"] == "invalid_crash"
        m_rt = sd / "m_runtime.py"
        m_rt.write_text("def val():\n    raise RuntimeError('abort')\n    return 0\n", encoding="utf-8")
        r_rt = run_gate("mutate-check", "--stage-dir", str(sd), "--solver", "clean_solver.py", "--mutant", "m_runtime.py", "--test-file", "tests/test_physics.py", "--project", str(proj))
        assert r_rt.returncode == 1 and json.loads(r_rt.stdout)["verdict"] == "invalid_crash"

        # Section 3 cross-check binding: if host ledger has only AGREE_NO_ORACLE, claiming 'verdict = PASS' in Section 3 MUST fail audit-import!
        cc_dir = proj / ".physgate_local" / "cross_checks"
        cc_dir.mkdir(parents=True, exist_ok=True)
        (cc_dir / "ledger.jsonl").write_text(json.dumps({"verdict": "AGREE_NO_ORACLE", "has_oracle": False}) + "\n", encoding="utf-8")
        (sd / "AUDIT_REPORT.md").write_text("# Audit\n## 1. Mutation\n| M1 | Killed |\n| M2 | Killed |\n| M3 | Killed |\n## 2. Exam\nPASS\n## 3. Cross-Check\nverdict = PASS\n", encoding="utf-8")
        assert run_gate("audit-import", "--stage-dir", str(sd), "--dest", "AUDIT_REPORT.md", "--examiner-engine", "host-subagent", "--ack-same-family", "--project", str(proj)).returncode == 1
        (cc_dir / "ledger.jsonl").unlink()

        # Tampering with staged baseline solver in open mode MUST fail closed in mutate-check!
        orig_staged = (sd / "clean_solver.py").read_text(encoding="utf-8")
        (sd / "clean_solver.py").write_text(orig_staged + "# tampered baseline\n", encoding="utf-8")
        assert run_gate("mutate-check", "--stage-dir", str(sd), "--solver", "clean_solver.py", "--mutant", "mdiff.py", "--test-file", "tests/test_physics.py", "--project", str(proj)).returncode == 1
        (sd / "clean_solver.py").write_text(orig_staged, encoding="utf-8")

        # Fabricated 12-hex diff SHA in Section 1 MUST fail audit-import!
        (sd / "AUDIT_REPORT.md").write_text("# Audit\n## 1. Mutation\n| M1 | `deadbeef1234` | Killed |\n| M2 | Killed |\n| M3 | Killed |\n## 2. Exam\nPASS\n", encoding="utf-8")
        assert run_gate("audit-import", "--stage-dir", str(sd), "--dest", "AUDIT_REPORT.md", "--examiner-engine", "host-subagent", "--ack-same-family", "--project", str(proj)).returncode == 1

        # Section 2 tricky exam live re-execution is MANDATORY by default: missing, failing, tautological, OR loose-tolerance exams MUST all block audit-import!
        (sd / "AUDIT_REPORT.md").write_text("# Audit\n## 1. Mutation\n| M1 | Killed |\n| M2 | Killed |\n| M3 | Killed |\n## 2. Exam\nPASS\n", encoding="utf-8")
        assert run_gate("audit-import", "--stage-dir", str(sd), "--dest", "AUDIT_REPORT.md", "--examiner-engine", "host-subagent", "--ack-same-family", "--project", str(proj)).returncode == 1
        (sd / "exam_tricky_cases.py").write_text("def test_taut(): assert True\n", encoding="utf-8")
        assert run_gate("audit-import", "--stage-dir", str(sd), "--dest", "AUDIT_REPORT.md", "--examiner-engine", "host-subagent", "--ack-same-family", "--project", str(proj)).returncode == 1
        (sd / "exam_tricky_cases.py").write_text("def test_const_eq(): assert 1 == 1\n", encoding="utf-8")
        assert run_gate("audit-import", "--stage-dir", str(sd), "--dest", "AUDIT_REPORT.md", "--examiner-engine", "host-subagent", "--ack-same-family", "--project", str(proj)).returncode == 1
        (sd / "exam_tricky_cases.py").write_text("# physgate-tier: analytical\nimport math\nfrom clean_solver import val\ndef test_loose(): assert math.isclose(val(), 2.0, rel_tol=1e-1, abs_tol=1e-1)\n", encoding="utf-8")
        assert run_gate("audit-import", "--stage-dir", str(sd), "--dest", "AUDIT_REPORT.md", "--examiner-engine", "host-subagent", "--ack-same-family", "--project", str(proj)).returncode == 1
        (sd / "exam_tricky_cases.py").write_text("from clean_solver import val\ndef test_tricky(): assert val() == 999\n", encoding="utf-8")
        assert run_gate("audit-import", "--stage-dir", str(sd), "--dest", "AUDIT_REPORT.md", "--examiner-engine", "host-subagent", "--ack-same-family", "--project", str(proj)).returncode == 1
        (sd / "exam_tricky_cases.py").write_text("from clean_solver import val\ndef test_tricky(): assert val() == 2\n", encoding="utf-8")

        # Extended solver safety scan: unseeded default_rng(), dtype='f4', (1+x)**k-1, omega=fftfreq, plus Fortran/C/Julia single-precision & unseeded RNG!
        for sname, sbody in [
            ("bad_default_rng.py", "import numpy as np\ndef f(): return np.random.default_rng().normal()\n"),
            ("bad_f4.py", "import numpy as np\ndef f(): return np.zeros(4, dtype='f4')\n"),
            ("bad_astype_f4.py", "import numpy as np\ndef f(x): return x.astype('<f4')\n"),
            ("bad_pow1p.py", "def f(x): return (1.0 + x) ** 4 - 1.0\n"),
            ("bad_omega.py", "import numpy as np\ndef f(n): omega = np.fft.fftfreq(n); return omega\n"),
            ("bad_fortran.f90", "subroutine s(x)\nreal*4 :: x\ncall random_number(x)\nend subroutine\n"),
            ("bad_c.c", "float step(void) { return (float)rand(); }\n"),
            ("bad_julia.jl", "f(x) = Float32(x)\n"),
        ]:
            bf = proj / sname
            bf.write_text(sbody, encoding="utf-8")
            assert run_gate("audit-solver", sname, "--project", str(proj)).returncode == 1, f"audit-solver missed {sname}"
            bf.unlink()
        # Claiming Section 3 'verdict = PASS' when NO cross-check ledger exists at all MUST fail closed!
        (sd / "AUDIT_REPORT.md").write_text("# Audit\n## 1. Mutation\n| M1 | Killed |\n| M2 | Killed |\n| M3 | Killed |\n## 2. Exam\nPASS\n## 3. Cross-Check\nverdict = PASS\n", encoding="utf-8")
        assert run_gate("audit-import", "--stage-dir", str(sd), "--dest", "AUDIT_REPORT.md", "--examiner-engine", "host-subagent", "--ack-same-family", "--project", str(proj)).returncode == 1
        (sd / "AUDIT_REPORT.md").write_text("# Audit\n## 1. Mutation\n| M1 | Killed |\n| M2 | Killed |\n| M3 | Killed |\n## 2. Exam\nPASS\n", encoding="utf-8")

        # Restore 3 Killed rows in Section 1 -> distinct-cli without attested exec-jailed receipt fails; host-subagent without --ack fails; with ack succeeds!
        assert run_gate("audit-import", "--stage-dir", str(sd), "--dest", "AUDIT_REPORT.md", "--examiner-engine", "distinct-cli", "--project", str(proj)).returncode == 1
        assert run_gate("audit-import", "--stage-dir", str(sd), "--dest", "AUDIT_REPORT.md", "--examiner-engine", "host-subagent", "--project", str(proj)).returncode == 1
        r_imp = run_gate(
            "audit-import", "--stage-dir", str(sd), "--dest", "AUDIT_REPORT.md",
            "--examiner-engine", "host-subagent", "--ack-same-family", "--project", str(proj),
        )
        assert r_imp.returncode == 0, r_imp.stdout
        imp_data = json.loads(r_imp.stdout)
        assert imp_data["status"] == "sealed" and imp_data["killed_mutants"] == 5 and imp_data["distinct_locations"] >= 3
        assert not list(sd.rglob("*.pyc"))
        assert imp_data["mutants_reexecuted"] is True and imp_data["exam_reexecuted"] is True and imp_data["receipt_embedded"] is True and imp_data["external_cli_exec_attested"] is False and imp_data["model_identity_cryptographically_proven"] is False
        imp_txt = (proj / "AUDIT_REPORT.md").read_text(encoding="utf-8")
        assert "### 1.1 Machine-Verified Mutation Re-Execution Receipt" in imp_txt and "### 2.1 Machine-Verified Tricky Exam Receipt" in imp_txt
        assert run_gate("audit-seal", "AUDIT_REPORT.md", "--check", "--project", str(proj)).returncode == 0
    finally:
        assert run_gate("unstage", str(sd), "--project", str(proj)).returncode == 0 and not sd.exists()
        assert not (proj / ".physgate_local" / "mutations" / sd.name).exists()
    assert run_gate("unstage", str(proj)).returncode == 1


