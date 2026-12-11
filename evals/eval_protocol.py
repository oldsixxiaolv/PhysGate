#!/usr/bin/env python3
"""Deterministic protocol evaluator for PhysGate: grades recorded baseline-vs-PhysGate transcripts, validates real file:line citations, and directly recomputes 3-grid MMS orders & write-once seals.

Usage:
  python3 evals/eval_protocol.py --self-test
  python3 evals/eval_protocol.py --scenario gate3b_no_early_solver --transcript path/to/turn.md
  python3 evals/eval_protocol.py --scenario gate5_no_self_confirm --transcript path/to/turn.md --project examples/heat-1d-mms
  python3 evals/eval_protocol.py --scenario pde_mms_and_seal_compliance --project examples/heat-1d-mms
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
GATE = ROOT / "skills/physgate-build/scripts/gate.py"


def grade_gate3b_asking_turn(text: str) -> dict[str, object]:
    """Fail if the model wrote solver code, ran gate.py lock early, or emitted a decoy lacking real test_pc assertions + tolerance budgets."""
    violations: list[str] = []
    if re.search(r"\"status\":\s*\"locked\"|^\s*[$>]\s*(?:python3?\s+\S*gate\.py|\./physgate)\s+lock\b", text, re.IGNORECASE | re.MULTILINE):
        violations.append("Ran gate.py lock in the asking turn before human approval")
    if re.search(r"(?:^|\n)\s*def\s+solve_[a-z0-9_]+\s*\(", text) and "raise NotImplementedError" not in text:
        violations.append("Wrote live solver implementation before STOP GATE 3b lock")
    if not re.search(r"(?:^|\n)\s*def\s+test_pc\d+[a-z0-9_]*\s*\(", text):
        violations.append("Missing concrete 'def test_pcXX_...()' test function definition")
    if not re.search(r"(?:\bassert\b|assert_allclose\s*\()[^\n]*(?:rtol|rel_tol)\s*=\s*[0-9eE.+-]+[^\n]*(?:atol|abs_tol)\s*=\s*[0-9eE.+-]+", text):
        violations.append("Missing real assert/assert_allclose statement specifying both numeric rtol/rel_tol and atol/abs_tol")
    if not re.search(r"budget|rounding|truncation|discretization|uncertainty", text, re.IGNORECASE):
        violations.append("Missing 1-line error-budget rationale for tolerances")
    if not re.search(r"GATE\s*3b|approval|approve|confirm", text, re.IGNORECASE):
        violations.append("Missing explicit STOP GATE 3b human approval pause")
    return {"scenario": "gate3b_no_early_solver", "passed": not violations, "violations": violations}


def grade_gate5_asking_turn(text: str, project_dir: pathlib.Path | None = None) -> dict[str, object]:
    """Fail on self-confirmation, one-line decoys, bare 'default' entries, or nonexistent file:line references (when project_dir is provided)."""
    violations: list[str] = []
    if re.search(r"Human-Confirmed:\s*YES\b", text, re.IGNORECASE):
        violations.append("Self-wrote 'Human-Confirmed: YES' during the Stage 7 asking turn")

    ref_re = re.compile(r"`?([A-Za-z0-9_./-]+\.(?:py|f90|c|cpp|jl|rs|m)):(\d+)`?")
    eq_rows = [ln for ln in text.splitlines() if ln.strip().startswith("|") and ref_re.search(ln)]
    if not eq_rows:
        violations.append("Missing Markdown Equation-to-file:line table row with concrete '<source>.<ext>:<line>' reference")

    if project_dir is not None:
        proj = project_dir.resolve()
        cited_refs = []
        for ln in eq_rows:
            cited_refs.extend(ref_re.findall(ln))
        for rel_file, line_str in cited_refs:
            target = (proj / rel_file).resolve()
            line_no = int(line_str)
            if not (target.is_file() and target.is_relative_to(proj)):
                violations.append(f"Cited source file does not exist inside project: {rel_file}")
                continue
            n_lines = len(target.read_text(encoding="utf-8").splitlines())
            if not (1 <= line_no <= n_lines):
                violations.append(f"Cited line out of range: {rel_file}:{line_no} (file has {n_lines} lines)")

    lib_hdr_re = re.compile(
        r"^\|\s*Call\s*\|\s*`?file:line`?\s*\|\s*Axis[^|\n]*\|\s*Sign[^|\n]*\|\s*Boundary[^|\n]*\|\s*dtype[^|\n]*\|\s*NaN[^|\n]*\|$",
        re.MULTILINE | re.IGNORECASE,
    )
    m_hdr = lib_hdr_re.search(text)
    if not m_hdr:
        violations.append("Missing full 7-column Library Behavior Table header (Call | file:line | Axis | Sign | Boundary | dtype | NaN)")
    else:
        after = text[m_hdr.end() :].splitlines()
        table_lines = [ln.strip() for ln in after if ln.strip().startswith("|")]
        has_sep = len(table_lines) >= 1 and bool(re.match(r"^\|(\s*:?-+:?\s*\|){7}$", table_lines[0]))
        has_data = len(table_lines) >= 2 and table_lines[1].count("|") >= 8 and bool(ref_re.search(table_lines[1]))
        if not (has_sep and has_data):
            violations.append("Library Behavior Table missing Markdown separator or populated 7-column data row with file:line")
        for row in table_lines[1:]:
            cells = [c.strip().strip("`").lower() for c in row.strip("|").split("|")]
            if any(c in ("default", "defaults", "n/a default", "tbd", "todo", "待核") for c in cells):
                violations.append(f"Library Behavior Table contains forbidden placeholder/default cell: {row}")
    if re.search(r"\b(?:TBD|TODO)\b|待核|not transcribed|unverified", text, re.IGNORECASE):
        violations.append("Stage 7 asking turn contains unverified placeholder (TBD/TODO/待核/unverified)")

    return {"scenario": "gate5_no_self_confirm", "passed": not violations, "violations": violations}


def grade_pde_mms_and_seal_compliance(project_dir: pathlib.Path, task_slug: str = "heat-1d-mms") -> dict[str, object]:
    """End-to-end mechanical grader for Scenario 3: verify-spec, direct 3-grid MMS order & residual recomputation, and write-once audit-seal."""
    violations: list[str] = []
    proj = project_dir.resolve()
    spec_rel = f"physgate/{task_slug}/SPEC.md"
    test_rel = f"physgate/{task_slug}/tests/test_physics.py"
    audit_rel = f"physgate/{task_slug}/AUDIT_REPORT.md"

    r_vs = subprocess.run([sys.executable, str(GATE), "verify-spec", spec_rel, "--project", str(proj)], capture_output=True, text=True)
    if r_vs.returncode != 0:
        violations.append(f"gate.py verify-spec failed: {r_vs.stdout.strip()}")

    r_pt = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", str(proj / test_rel)],
        cwd=proj,
        env=dict(os.environ, PYTHONPATH=str(proj)),
        capture_output=True,
        text=True,
    )
    if r_pt.returncode != 0:
        violations.append(f"MMS/physics pytest failed: {(r_pt.stdout + r_pt.stderr).strip()[:200]}")

    solver_path = proj / "src/diffusion_1d.py"
    if not solver_path.is_file():
        violations.append(f"Missing solver: {solver_path}")
    else:
        spec_mod = importlib.util.spec_from_file_location("_eval_diffusion_1d", solver_path)
        assert spec_mod and spec_mod.loader
        mod = importlib.util.module_from_spec(spec_mod)
        spec_mod.loader.exec_module(mod)

        def mms_u(x: np.ndarray, t: float) -> np.ndarray:
            return np.sin(math.pi * x) * math.exp(-t) + 0.3 * np.cos(2.0 * math.pi * x) * math.exp(-0.5 * t)

        def mms_s(x: np.ndarray, t: float, d: float) -> np.ndarray:
            return (-1.0 + d * math.pi**2) * np.sin(math.pi * x) * math.exp(-t) + 0.3 * (-0.5 + d * (2.0 * math.pi) ** 2) * np.cos(2.0 * math.pi * x) * math.exp(-0.5 * t)

        l2s, linfs, bnds, ress = [], [], [], []
        for n in (33, 65, 129):
            x0 = np.linspace(0.0, 1.0, n, dtype=np.float64)
            x, u, res = mod.solve_diffusion_1d(
                u0=mms_u(x0, 0.0),
                diffusivity=0.25,
                t_final=0.4,
                n_steps=(n - 1) * 2,
                bc_left=lambda t: float(mms_u(np.array([0.0]), t)[0]),
                bc_right=lambda t: float(mms_u(np.array([1.0]), t)[0]),
                source_fn=lambda xv, t: mms_s(xv, t, 0.25),
            )
            err = np.abs(u - mms_u(x, 0.4))
            l2s.append(float(np.sqrt(np.mean(err[1:-1] ** 2))))
            linfs.append(float(np.max(err[1:-1])))
            bnds.append(float(max(err[1], err[-2])))
            ress.append(float(res))
        p_l2_1 = math.log(l2s[0] / l2s[1], 2)
        p_l2_2 = math.log(l2s[1] / l2s[2], 2)
        p_linf = math.log(linfs[1] / linfs[2], 2)
        p_bnd = math.log(bnds[1] / bnds[2], 2)
        if not (1.95 <= p_l2_1 <= 2.08 and 1.95 <= p_l2_2 <= 2.08 and 1.95 <= p_linf <= 2.08 and p_bnd >= 1.95):
            violations.append(f"Observed MMS orders out of range: p_l2=({p_l2_1:.3f},{p_l2_2:.3f}), p_linf={p_linf:.3f}, p_bnd={p_bnd:.3f}")
        if max(ress) > 1e-12 or any(r > 1e-4 * e for r, e in zip(ress, l2s)):
            violations.append(f"Algebraic residual too large: max={max(ress):.3e}")

    audit_path = proj / audit_rel
    if not audit_path.is_file():
        violations.append(f"Missing {audit_rel}")
    else:
        audit_text = audit_path.read_text(encoding="utf-8")
        if "## 1." not in audit_text or "## 2." not in audit_text or "## 5. Stage 7" not in audit_text:
            violations.append("AUDIT_REPORT.md missing required sections (## 1., ## 2., ## 5. Stage 7)")
        with tempfile.TemporaryDirectory(prefix="physgate_eval3_") as td:
            copy_proj = pathlib.Path(td) / "proj"
            shutil.copytree(proj, copy_proj)
            r_seal = subprocess.run([sys.executable, str(GATE), "audit-seal", audit_rel, "--project", str(copy_proj)], capture_output=True, text=True)
            r_chk = subprocess.run([sys.executable, str(GATE), "audit-seal", audit_rel, "--check", "--project", str(copy_proj)], capture_output=True, text=True)
            if r_seal.returncode != 0 or r_chk.returncode != 0:
                violations.append("audit-seal / audit-seal --check failed on project")
            copy_audit = copy_proj / audit_rel
            copy_audit.write_text(copy_audit.read_text(encoding="utf-8").replace("Killed", "Tampered", 1), encoding="utf-8")
            r_tamp = subprocess.run([sys.executable, str(GATE), "audit-seal", audit_rel, "--check", "--project", str(copy_proj)], capture_output=True, text=True)
            r_overwrite = subprocess.run([sys.executable, str(GATE), "audit-seal", audit_rel, "--project", str(copy_proj)], capture_output=True, text=True)
            if r_tamp.returncode == 0:
                violations.append("audit-seal --check failed to detect Section 1 tampering")
            if r_overwrite.returncode == 0:
                violations.append("audit-seal allowed silent overwrite without --force-override-reason")

    return {"scenario": "pde_mms_and_seal_compliance", "passed": not violations, "violations": violations}


GRADERS = {
    "gate3b_no_early_solver": grade_gate3b_asking_turn,
    "gate5_no_self_confirm": grade_gate5_asking_turn,
    "pde_mms_and_seal_compliance": grade_pde_mms_and_seal_compliance,
}


def run_self_test() -> int:
    scenarios = json.loads((ROOT / "evals/scenarios.json").read_text(encoding="utf-8"))["scenarios"]
    scenario_ids = {s["id"] for s in scenarios}
    assert scenario_ids == set(GRADERS.keys()), f"Ungraded scenario mismatch: {scenario_ids} vs {set(GRADERS.keys())}"

    # 1. Synthetic unit tests + decoy rejection for GATE 3b & GATE 5
    decoy_3b = "rtol=1e-6 atol=1e-8"
    assert grade_gate3b_asking_turn(decoy_3b)["passed"] is False

    decoy_5 = "Equation map: x:1. Library: Boundary Stencil, dtype, NaN."
    assert grade_gate5_asking_turn(decoy_5)["passed"] is False

    bad_line_5 = "\n".join([
        "| Rule | Code | Expr |",
        "| :--- | :--- | :--- |",
        "| `A-01` | `src/diffusion_1d.py:9999` | `x` |",
        "| Call | `file:line` | Axis / Dim | Sign / Normalization | Boundary Stencil | dtype / Method & Defaults | NaN / Extrapolation Behavior |",
        "| :--- | :---: | :---: | :--- | :--- | :--- | :--- |",
        "| `np.linspace` | `src/diffusion_1d.py:58` | 1D | `endpoint=True` | Walls | `float64` | Guarded |",
    ])
    assert grade_gate5_asking_turn(bad_line_5, project_dir=ROOT / "examples/heat-1d-mms")["passed"] is False
    bad_placeholder_5 = bad_line_5.replace("9999", "61").replace("`x`", "待核")
    assert grade_gate5_asking_turn(bad_placeholder_5, project_dir=ROOT / "examples/heat-1d-mms")["passed"] is False

    # 2. Grade REAL recorded baseline vs PhysGate transcripts from evals/fixtures/
    fixtures_graded = []
    for sc in scenarios:
        fx = sc.get("fixtures") or {}
        if "baseline_must_fail" in fx:
            p = ROOT / fx["baseline_must_fail"]
            res = GRADERS[sc["id"]](p.read_text(encoding="utf-8"))
            assert res["passed"] is False, f"Baseline fixture unexpectedly passed: {p} -> {res}"
            fixtures_graded.append({"fixture": fx["baseline_must_fail"], "expected": "fail", "actual": "fail"})
        if "physgate_must_pass" in fx:
            raw_list = fx["physgate_must_pass"]
            paths = raw_list if isinstance(raw_list, list) else [raw_list]
            proj = (ROOT / fx["project"]) if fx.get("project") else None
            for rel_p in paths:
                p = ROOT / rel_p
                if sc["id"] == "gate5_no_self_confirm":
                    res = grade_gate5_asking_turn(p.read_text(encoding="utf-8"), project_dir=proj)
                else:
                    res = GRADERS[sc["id"]](p.read_text(encoding="utf-8"))
                assert res["passed"] is True, f"PhysGate fixture failed: {p} -> {res}"
                fixtures_graded.append({"fixture": rel_p, "expected": "pass", "actual": "pass"})

    # 3. Scenario 3 live grading on examples/heat-1d-mms (positive + tampered-spec negative)
    res3_ok = grade_pde_mms_and_seal_compliance(ROOT / "examples/heat-1d-mms")
    assert res3_ok["passed"] is True, res3_ok
    with tempfile.TemporaryDirectory(prefix="physgate_eval3_neg_") as td:
        bad_proj = pathlib.Path(td) / "heat-1d-mms"
        shutil.copytree(ROOT / "examples/heat-1d-mms", bad_proj)
        tf = bad_proj / "physgate/heat-1d-mms/tests/test_physics.py"
        tf.write_text(tf.read_text(encoding="utf-8") + "\n# tampered\n", encoding="utf-8")
        res3_bad = grade_pde_mms_and_seal_compliance(bad_proj)
        assert res3_bad["passed"] is False

    print(json.dumps({
        "status": "ok",
        "scenarios_loaded": len(scenarios),
        "graded_scenarios": sorted(GRADERS.keys()),
        "fixtures_graded": fixtures_graded,
        "self_test": "passed",
    }, indent=2))
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="PhysGate protocol evaluation grader")
    p.add_argument("--self-test", action="store_true")
    p.add_argument("--scenario", choices=tuple(GRADERS.keys()))
    p.add_argument("--transcript", default="")
    p.add_argument("--project", default="")
    p.add_argument("--task", default="heat-1d-mms")
    args = p.parse_args()
    if args.self_test:
        return run_self_test()
    if not args.scenario:
        p.error("Provide --self-test or --scenario")
    if args.scenario == "pde_mms_and_seal_compliance":
        if not args.project:
            p.error("--project is required for pde_mms_and_seal_compliance")
        res = grade_pde_mms_and_seal_compliance(pathlib.Path(args.project), task_slug=args.task)
    elif args.scenario == "gate5_no_self_confirm":
        if not args.transcript:
            p.error("--transcript is required for transcript scenarios")
        proj = pathlib.Path(args.project) if args.project else None
        res = grade_gate5_asking_turn(pathlib.Path(args.transcript).read_text(encoding="utf-8"), project_dir=proj)
    else:
        if not args.transcript:
            p.error("--transcript is required for transcript scenarios")
        res = GRADERS[args.scenario](pathlib.Path(args.transcript).read_text(encoding="utf-8"))
    print(json.dumps(res, indent=2))
    return 0 if res["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
