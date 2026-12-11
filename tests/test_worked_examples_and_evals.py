"""End-to-end worked physics examples, 18 live CI-replayed mutants, and protocol behavioral evals."""

from __future__ import annotations

import json
import pathlib
import platform
import re
import subprocess
import sys

from helpers import ROOT, run_gate


def test_worked_examples_cold_start_gate_test_and_live_mutate_check():
    # 1. Fresh-clone cold start: verify-spec, AST audit-tolerances, task list, gate.py test, and status across ALL 6 worked examples
    for slug in ("grey-slab", "heat-1d-mms", "advection-1d", "quantum-1d", "poisson-2d-nl", "kepler-symplectic"):
        ex = ROOT / "examples" / slug
        r_vs = run_gate("verify-spec", f"physgate/{slug}/SPEC.md", "--project", str(ex))
        assert r_vs.returncode == 0, f"{slug}: {r_vs.stdout}"
        r_at = run_gate("audit-tolerances", f"physgate/{slug}/tests/test_physics.py", "--project", str(ex))
        assert r_at.returncode == 0, f"{slug}: {r_at.stdout}"
        tl = json.loads(run_gate("task", "list", "--project", str(ex)).stdout)
        assert tl["tasks"][0]["stage"] == "closed_spec_verified", f"{slug}: {tl}"

        r_pt = run_gate("test", "--project", str(ex))
        assert r_pt.returncode == 0, f"{slug}: {r_pt.stdout}{r_pt.stderr}"
        m_pass = re.search(r"(\d+)\s+passed", r_pt.stdout)
        assert m_pass, f"{slug}: missing pytest passed count in {r_pt.stdout[-200:]}"
        audit_txt = (ex / f"physgate/{slug}/AUDIT_REPORT.md").read_text(encoding="utf-8")
        assert "### 1.1 Machine-Verified Mutation Re-Execution Receipt" in audit_txt, f"{slug}: missing 1.1 receipt"
        assert "### 2.1 Machine-Verified Tricky Exam Receipt" in audit_txt, f"{slug}: missing 2.1 receipt"
        assert f"`{m_pass.group(1)} passed`" in audit_txt, f"{slug}: stale pytest count in AUDIT_REPORT.md (live={m_pass.group(1)} passed)"
        # Every test_* function in test_physics.py MUST be explicitly documented in SPEC.md (zero SPEC-to-test drift!)
        spec_txt = (ex / f"physgate/{slug}/SPEC.md").read_text(encoding="utf-8")
        test_src = (ex / f"physgate/{slug}/tests/test_physics.py").read_text(encoding="utf-8")
        for fn_name in re.findall(r"^def (test_[A-Za-z0-9_]+)\(", test_src, re.MULTILINE):
            assert fn_name in spec_txt, f"{slug}: test function '{fn_name}' missing from SPEC.md"
        r_st_human = run_gate("status", "--project", str(ex))
        assert r_st_human.returncode == 0 and "Closed (SPEC SHA-256" in r_st_human.stdout

    # Verify heat-1d-mms uses exact-solution-free Roache (Fs=1.25) scalar-SRQ GCI AND field-L2 solution-difference GCI
    mms_test_src = (ROOT / "examples/heat-1d-mms/physgate/heat-1d-mms/tests/test_physics.py").read_text(encoding="utf-8")
    assert "u_grids[2][::2][1:-1] - u_grids[1][1:-1]" in mms_test_src and "diff_32 / diff_21" in mms_test_src
    assert "e_srq_32 / e_srq_21" in mms_test_src and "gci_srq" in mms_test_src

    # Verify all 7 shipped example Python solvers pass static numerical safety audit!
    for ex_slug, slv in [
        ("grey-slab", "src/radiative_slab.py"),
        ("grey-slab", "src/atmosphere_column.py"),
        ("heat-1d-mms", "src/diffusion_1d.py"),
        ("advection-1d", "src/advection_1d.py"),
        ("quantum-1d", "src/schrodinger_1d.py"),
        ("poisson-2d-nl", "src/poisson_2d_nl.py"),
        ("kepler-symplectic", "src/kepler_symplectic.py"),
    ]:
        r_sv = run_gate("audit-solver", slv, "--project", str(ROOT / "examples" / ex_slug))
        assert r_sv.returncode == 0, f"{ex_slug}/{slv}: {r_sv.stdout}"

    # Verify worked Equation X-Ray artifact mechanically via gate.py verify-xray, AND verify doctor + demo commands!
    r_vx = run_gate("verify-xray", "physgate/grey-slab/EQUATION_CHECK.md", "--source", "src/radiative_slab.py", "--project", str(ROOT / "examples/grey-slab"))
    assert r_vx.returncode == 0 and json.loads(r_vx.stdout)["status"] == "ok"
    r_doc = run_gate("doctor", "--json", "--project", str(ROOT / "examples/grey-slab"))
    doc_json = json.loads(r_doc.stdout)
    assert r_doc.returncode == 0 and doc_json["status"] == "ok"
    if platform.system() in ("Darwin", "Linux") and doc_json["checks"]["os_sandbox_available"]:
        assert doc_json["sandbox_live_probe"] == "ok"
    r_demo = run_gate("demo")
    assert r_demo.returncode == 0 and "mutant verdict=killed" in r_demo.stdout

    # 2. Live gate.py mutate-check replay across ALL 6 worked examples (18 real physics kills + crash + timeout)!
    ex2 = ROOT / "examples/heat-1d-mms"
    r_st = run_gate(
        "stage", "--for", "examiner", "--project", str(ex2),
        "--solver", "src/diffusion_1d.py",
        "physgate/heat-1d-mms/SPEC.md",
        "physgate/heat-1d-mms/tests/test_physics.py",
    )
    assert r_st.returncode == 0, r_st.stdout
    sd = pathlib.Path(json.loads(r_st.stdout)["stage_dir"])
    try:
        orig = (sd / "src/diffusion_1d.py").read_text(encoding="utf-8")
        mutants = [
            ("m1_lag.py", orig.replace("rhs[0] += 0.5 * r * g0_np1", "rhs[0] += 0.5 * r * g0_n")),
            ("m2_halfD.py", orig.replace("r = diffusivity * dt / (dx * dx)", "r = 0.5 * diffusivity * dt / (dx * dx)")),
            ("m3_src.py", orig.replace("s_mid = 0.5 * (\n                np.asarray(source_fn(x_int, t_n), dtype=np.float64)\n                + np.asarray(source_fn(x_int, t_np1), dtype=np.float64)\n            )", "s_mid = np.asarray(source_fn(x_int, t_n), dtype=np.float64)")),
        ]
        for mname, mcode in mutants:
            (sd / mname).write_text(mcode, encoding="utf-8")
            r_kill = run_gate(
                "mutate-check", "--stage-dir", str(sd),
                "--solver", "src/diffusion_1d.py", "--mutant", mname,
                "--test-file", "physgate/heat-1d-mms/tests/test_physics.py",
            )
            assert r_kill.returncode == 0 and json.loads(r_kill.stdout)["verdict"] == "killed", f"{mname}: {r_kill.stdout}"

        m_crash = sd / "m_crash.py"
        m_crash.write_text(orig.replace("return x, u, max_res", "return 1/0, u, max_res"), encoding="utf-8")
        r_crash = run_gate(
            "mutate-check", "--stage-dir", str(sd),
            "--solver", "src/diffusion_1d.py", "--mutant", "m_crash.py",
            "--test-file", "physgate/heat-1d-mms/tests/test_physics.py",
        )
        assert r_crash.returncode == 1 and json.loads(r_crash.stdout)["verdict"] == "invalid_crash"

        m_hang = sd / "m_hang.py"
        m_hang.write_text(orig.replace("return x, u, max_res", "import time; time.sleep(5)\n    return x, u, max_res"), encoding="utf-8")
        r_to = run_gate(
            "mutate-check", "--stage-dir", str(sd),
            "--solver", "src/diffusion_1d.py", "--mutant", "m_hang.py",
            "--test-file", "physgate/heat-1d-mms/tests/test_physics.py",
            "--timeout", "0.5",
        )
        assert r_to.returncode == 1 and json.loads(r_to.stdout)["verdict"] == "timeout"
    finally:
        run_gate("unstage", str(sd))

    # Replay grey-slab's 3 claimed physics mutants live in CI
    ex1 = ROOT / "examples/grey-slab"
    r_st1 = run_gate(
        "stage", "--for", "examiner", "--project", str(ex1),
        "--solver", "src/radiative_slab.py", "--solver", "src/atmosphere_column.py",
        "physgate/grey-slab/SPEC.md", "physgate/grey-slab/tests/test_physics.py",
    )
    assert r_st1.returncode == 0, r_st1.stdout
    sd1 = pathlib.Path(json.loads(r_st1.stdout)["stage_dir"])
    try:
        orig1 = (sd1 / "src/radiative_slab.py").read_text(encoding="utf-8")
        for mname, mcode in [
            ("m1_drop4.py", orig1.replace("s0 * (1.0 - alpha_sw) / 4.0", "s0 * (1.0 - alpha_sw)", 1)),
            ("m2_flipf.py", orig1.replace("f_net = s0 * (1.0 - alpha_sw) / 4.0 + delta_f", "f_net = s0 * (1.0 - alpha_sw) / 4.0 - delta_f")),
            ("m3_coalbedo.py", orig1.replace("if not (math.isfinite(eps_atm) and 0.0 <= eps_atm <= 1.0):", "eps_atm = 1.0 - alpha_sw\n    if not (math.isfinite(eps_atm) and 0.0 <= eps_atm <= 1.0):")),
        ]:
            (sd1 / mname).write_text(mcode, encoding="utf-8")
            rk = run_gate("mutate-check", "--stage-dir", str(sd1), "--solver", "src/radiative_slab.py", "--mutant", mname, "--test-file", "physgate/grey-slab/tests/test_physics.py")
            assert rk.returncode == 0 and json.loads(rk.stdout)["verdict"] == "killed", f"grey-slab {mname}: {rk.stdout}"
    finally:
        run_gate("unstage", str(sd1))

    # Replay quantum-1d's 3 claimed physics mutants live in CI
    ex3 = ROOT / "examples/quantum-1d"
    r_st3 = run_gate(
        "stage", "--for", "examiner", "--project", str(ex3),
        "--solver", "src/schrodinger_1d.py",
        "physgate/quantum-1d/SPEC.md", "physgate/quantum-1d/tests/test_physics.py",
    )
    assert r_st3.returncode == 0, r_st3.stdout
    sd3 = pathlib.Path(json.loads(r_st3.stdout)["stage_dir"])
    try:
        orig3 = (sd3 / "src/schrodinger_1d.py").read_text(encoding="utf-8")
        for mname, mcode in [
            ("m1_fft2pi.py", orig3.replace("k = 2.0 * math.pi * np.fft.fftfreq(arr.size, d=dx)", "k = np.fft.fftfreq(arr.size, d=dx)", 1)),
            ("m2_cneuler.py", orig3.replace("psi = np.linalg.solve(lhs, rhs @ psi)", "psi = psi - 1j * dt * (H @ psi)")),
            ("m3_kin2x.py", orig3.replace("main_diag = 1.0 / (dx * dx) +", "main_diag = 2.0 / (dx * dx) +")),
        ]:
            (sd3 / mname).write_text(mcode, encoding="utf-8")
            rk = run_gate("mutate-check", "--stage-dir", str(sd3), "--solver", "src/schrodinger_1d.py", "--mutant", mname, "--test-file", "physgate/quantum-1d/tests/test_physics.py")
            assert rk.returncode == 0 and json.loads(rk.stdout)["verdict"] == "killed", f"quantum-1d {mname}: {rk.stdout}"
    finally:
        run_gate("unstage", str(sd3))

    # Replay advection-1d's 3 hyperbolic physics mutants live in CI (12 total live CI-replayed physics mutants across 4 examples!)
    ex4 = ROOT / "examples/advection-1d"
    r_st4 = run_gate(
        "stage", "--for", "examiner", "--project", str(ex4),
        "--solver", "src/advection_1d.py",
        "physgate/advection-1d/SPEC.md", "physgate/advection-1d/tests/test_physics.py",
    )
    assert r_st4.returncode == 0, r_st4.stdout
    sd4 = pathlib.Path(json.loads(r_st4.stdout)["stage_dir"])
    try:
        orig4 = (sd4 / "src/advection_1d.py").read_text(encoding="utf-8")
        for mname, mcode in [
            ("m1_upwind_dir.py", orig4.replace("u_adv = u - nu * (u - u_left)", "u_adv = u - nu * (u_right - u)", 1)),
            ("m2_lw_ftcs.py", orig4.replace("+ 0.5 * (nu * nu) * (u_right - 2.0 * u + u_left)", "+ 0.0 * (u_right - 2.0 * u + u_left)", 1)),
            ("m3_mass_leak.py", orig4.replace("u_adv = u - nu * (u - u_left)", "u_adv = 0.95 * u - nu * (u - u_left)", 1)),
        ]:
            (sd4 / mname).write_text(mcode, encoding="utf-8")
            rk = run_gate("mutate-check", "--stage-dir", str(sd4), "--solver", "src/advection_1d.py", "--mutant", mname, "--test-file", "physgate/advection-1d/tests/test_physics.py")
            assert rk.returncode == 0 and json.loads(rk.stdout)["verdict"] == "killed", f"advection-1d {mname}: {rk.stdout}"
    finally:
        run_gate("unstage", str(sd4))

    # Replay poisson-2d-nl's 3 nonlinear 2D physics mutants live in CI (15/18 mutants so far)
    ex5 = ROOT / "examples/poisson-2d-nl"
    r_st5 = run_gate(
        "stage", "--for", "examiner", "--project", str(ex5),
        "--solver", "src/poisson_2d_nl.py",
        "physgate/poisson-2d-nl/SPEC.md", "physgate/poisson-2d-nl/tests/test_physics.py",
    )
    assert r_st5.returncode == 0, r_st5.stdout
    sd5 = pathlib.Path(json.loads(r_st5.stdout)["stage_dir"])
    try:
        orig5 = (sd5 / "src/poisson_2d_nl.py").read_text(encoding="utf-8")
        for mname, mcode in [
            ("m1_jac_wrong.py", orig5.replace("3.0 * beta * (u_int.reshape(m) ** 2)", "2.8 * beta * (u_int.reshape(m) ** 2)", 1)),
            ("m2_iso_h.py", orig5.replace("inv_hy2 = 1.0 / (hy * hy)", "inv_hy2 = 1.0 / (hx * hx)", 1)),
            ("m3_half_beta.py", orig5.replace("res_2d = neg_lap + beta * (u_int ** 3) - rhs_int", "res_2d = neg_lap + 0.5 * beta * (u_int ** 3) - rhs_int", 1).replace("3.0 * beta * (u_int.reshape(m) ** 2)", "1.5 * beta * (u_int.reshape(m) ** 2)", 1)),
        ]:
            (sd5 / mname).write_text(mcode, encoding="utf-8")
            rk = run_gate("mutate-check", "--stage-dir", str(sd5), "--solver", "src/poisson_2d_nl.py", "--mutant", mname, "--test-file", "physgate/poisson-2d-nl/tests/test_physics.py")
            assert rk.returncode == 0 and json.loads(rk.stdout)["verdict"] == "killed", f"poisson-2d-nl {mname}: {rk.stdout}"
    finally:
        run_gate("unstage", str(sd5))

    # Replay kepler-symplectic's 3 classical-mechanics physics mutants live in CI (18 total live CI-replayed physics mutants across 6 examples!)
    ex6 = ROOT / "examples/kepler-symplectic"
    r_st6 = run_gate(
        "stage", "--for", "examiner", "--project", str(ex6),
        "--solver", "src/kepler_symplectic.py",
        "physgate/kepler-symplectic/SPEC.md", "physgate/kepler-symplectic/tests/test_physics.py",
    )
    assert r_st6.returncode == 0, r_st6.stdout
    sd6 = pathlib.Path(json.loads(r_st6.stdout)["stage_dir"])
    try:
        orig6 = (sd6 / "src/kepler_symplectic.py").read_text(encoding="utf-8")
        for mname, mcode in [
            ("m1_halfkick.py", orig6.replace("v_half = v + 0.5 * dt * a", "v_half = v + 1.0 * dt * a", 1)),
            ("m2_flipsign.py", orig6.replace("return -mu * inv_r3 * r", "return +mu * inv_r3 * r", 1)),
            ("m3_barrier.py", orig6.replace("if omega * dt >= 2.0:", "if omega * dt >= 5.0:", 1)),
        ]:
            (sd6 / mname).write_text(mcode, encoding="utf-8")
            rk = run_gate("mutate-check", "--stage-dir", str(sd6), "--solver", "src/kepler_symplectic.py", "--mutant", mname, "--test-file", "physgate/kepler-symplectic/tests/test_physics.py")
            assert rk.returncode == 0 and json.loads(rk.stdout)["verdict"] == "killed", f"kepler-symplectic {mname}: {rk.stdout}"
    finally:
        run_gate("unstage", str(sd6))


def test_behavioral_eval_grader_and_recorded_fixtures():
    r = subprocess.run([sys.executable, str(ROOT / "evals/eval_protocol.py"), "--self-test"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


