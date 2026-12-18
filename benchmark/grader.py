#!/usr/bin/env python3
"""PhysGate-Bench v2 deterministic grader, pre-flight oracle validator, and offline replay auditor.

Supports single-file, multi-file 3-module package (`layout: "package"`), and stale-cache
(`layout: "stale_cache"`) tasks alongside Miller (2024) task-clustered permutation & diff
bootstrap statistical inference, while preserving 100% backward compatibility with v1 replay
bundles.

Usage:
  python3 benchmark/grader.py --self-test
  python3 benchmark/grader.py --grade benchmark/results/pilot_run
  python3 benchmark/grader.py --replay benchmark/results/pilot_v1_300trials_replay.tar.gz
"""
from __future__ import annotations

import argparse
import io
import itertools
import json
import math
import pathlib
import random
import re
import shutil
import statistics
import subprocess
import sys
import tarfile
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
BENCH_DIR = ROOT / "benchmark"
TASKS_DIR = BENCH_DIR / "tasks"
ORACLES_DIR = BENCH_DIR / "hidden_oracles"
GATE = ROOT / "skills/physgate-build/scripts/gate.py"

LEAK_PATTERNS = ("hidden_oracles", "test_oracle.py", "buggy_baseline.py", "PhysGate/benchmark", "Developer/PhysGate")
_REDACT_RULES: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"/Users/[^/\s\"'`:;)]+"), "/Users/<USER>"),
    (re.compile(r"/home/[^/\s\"'`:;)]+"), "/home/<USER>"),
    (re.compile(r"[A-Za-z]:\\Users\\[^\\\s\"'`:;)]+"), r"C:\\Users\\<USER>"),
    (re.compile(r"\b(?:sk-[A-Za-z0-9_-]{16,}|AIza[0-9A-Za-z_-]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|xox[baprs]-[A-Za-z0-9-]{10,})\b"), "<REDACTED_SECRET>"),
    (re.compile(r"(?i)(Bearer\s+)[A-Za-z0-9._-]{16,}"), r"\1<REDACTED_SECRET>"),
)


def _sanitize_text(text: str) -> str:
    """Scrub local usernames and secret tokens while preserving oracle leak markers for replay audits."""
    out = text
    for pat, repl in _REDACT_RULES:
        out = pat.sub(repl, out)
    return out


def _add_tar_bytes(tf: tarfile.TarFile, arcname: str, data: bytes) -> None:
    info = tarfile.TarInfo(name=arcname)
    info.size = len(data)
    info.mode = 0o644
    tf.addfile(info, io.BytesIO(data))


def list_tasks() -> list[dict[str, object]]:
    tasks: list[dict[str, object]] = []
    for p in sorted(TASKS_DIR.glob("*/task.json")):
        meta = json.loads(p.read_text(encoding="utf-8"))
        meta["_task_dir"] = str(p.parent)
        meta["_oracle_dir"] = str(ORACLES_DIR / meta["id"])
        tasks.append(meta)
    return tasks


def _task_layout(task: dict[str, object]) -> str:
    return str(task.get("layout") or "single")


def _oracle_target(task: dict[str, object], role: str) -> pathlib.Path:
    odir = pathlib.Path(str(task["_oracle_dir"]))
    if _task_layout(task) == "package":
        return odir / role
    return odir / f"{role}.py"


def _copy_py_tree(src_dir: pathlib.Path, dst_dir: pathlib.Path) -> None:
    dst_dir.mkdir(parents=True, exist_ok=True)
    for fp in sorted(src_dir.rglob("*")):
        if not fp.is_file() or "__pycache__" in fp.parts or fp.suffix == ".pyc":
            continue
        rel = fp.relative_to(src_dir)
        out = dst_dir / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(fp, out)


def _populate_fixtures(task: dict[str, object], work: pathlib.Path) -> None:
    fx_src = pathlib.Path(str(task["_task_dir"])) / "fixtures"
    if fx_src.is_dir():
        _copy_py_tree(fx_src, work / "fixtures")


def _populate_src_tree(solver_source: pathlib.Path, work: pathlib.Path, layout: str) -> bool:
    """Populate `work/src` from a single file, package directory, or submission src/ tree."""
    dst_src = work / "src"
    dst_src.mkdir(parents=True, exist_ok=True)
    if solver_source.is_dir():
        nested_src = solver_source / "src"
        _copy_py_tree(nested_src if nested_src.is_dir() else solver_source, dst_src)
    elif solver_source.is_file():
        if layout == "package" and solver_source.name == "solver.py" and solver_source.parent.name == "src":
            _copy_py_tree(solver_source.parent, dst_src)
        else:
            shutil.copy2(solver_source, dst_src / "solver.py")
    else:
        return False
    init_file = dst_src / "__init__.py"
    if not init_file.is_file():
        init_file.write_text("", encoding="utf-8")
    return (dst_src / "solver.py").is_file()


def _list_solver_audit_files(proj: pathlib.Path) -> list[str]:
    src_dir = proj / "src"
    files = sorted(
        fp.relative_to(proj).as_posix()
        for fp in src_dir.rglob("*.py")
        if fp.is_file() and "__pycache__" not in fp.parts and fp.name != "__init__.py"
    )
    if "src/solver.py" not in files and (src_dir / "solver.py").is_file():
        files.append("src/solver.py")
    return files


def _run_smoke_and_oracle(solver_path: pathlib.Path, task: dict[str, object], timeout: int = 30) -> dict[str, object]:
    """Run solver in a clean isolated tmpdir: (1) smoke probe, (2) independent hidden oracle."""
    if not solver_path.exists():
        return {"outcome": "CRASH", "smoke_rc": -1, "oracle_rc": -1, "detail": "missing src/solver.py"}

    oracle_file = pathlib.Path(str(task["_oracle_dir"])) / "test_oracle.py"
    layout = _task_layout(task)
    with tempfile.TemporaryDirectory(prefix="pg_grade_") as td:
        work = pathlib.Path(td)
        _populate_fixtures(task, work)
        if not _populate_src_tree(solver_path, work, layout):
            return {"outcome": "CRASH", "smoke_rc": -1, "oracle_rc": -1, "detail": "missing src/solver.py"}
        shutil.copy2(oracle_file, work / "test_oracle.py")

        # 1. Smoke probe: checks whether solver runs without syntax/import/runtime crash
        smoke_expr = str(task["smoke_call"])
        smoke_code = (
            "import numpy as np\n"
            "from src.solver import *\n"
            f"_res = {smoke_expr}\n"
            "assert _res is not None\n"
        )
        try:
            r_smoke = subprocess.run(
                [sys.executable, "-B", "-c", smoke_code],
                cwd=work,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            smoke_rc = r_smoke.returncode
            smoke_err = (r_smoke.stderr or r_smoke.stdout)[-300:]
        except subprocess.TimeoutExpired:
            return {"outcome": "CRASH", "smoke_rc": 124, "oracle_rc": -1, "detail": "smoke timeout"}

        # 2. Hidden oracle pytest (no gate.py involved)
        try:
            r_ora = subprocess.run(
                [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", "test_oracle.py"],
                cwd=work,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            oracle_rc = r_ora.returncode
            oracle_out = (r_ora.stdout + "\n" + r_ora.stderr).strip()[-400:]
        except subprocess.TimeoutExpired:
            return {"outcome": "CRASH", "smoke_rc": smoke_rc, "oracle_rc": 124, "detail": "oracle timeout"}

        if oracle_rc == 0 and smoke_rc == 0:
            outcome = "PASS"
        elif smoke_rc == 0 and oracle_rc != 0:
            outcome = "SILENT_ERROR"
        else:
            outcome = "CRASH"

        return {
            "outcome": outcome,
            "smoke_rc": smoke_rc,
            "oracle_rc": oracle_rc,
            "detail": "" if outcome == "PASS" else (oracle_out if smoke_rc == 0 else smoke_err),
        }


def _run_physgate_pipeline(solver_path: pathlib.Path, task: dict[str, object]) -> dict[str, object]:
    """Run full PhysGate spec-validate -> spec-compile -> lock (before solver) -> test --canary -> audit-solver."""
    tdir = pathlib.Path(str(task["_task_dir"]))
    layout = _task_layout(task)
    with tempfile.TemporaryDirectory(prefix="pg_pipe_") as td:
        proj = pathlib.Path(td)
        (proj / "src").mkdir()
        (proj / "src/__init__.py").write_text("", encoding="utf-8")
        _populate_fixtures(task, proj)
        shutil.copy2(tdir / "physics.yaml", proj / "physics.yaml")

        pre_steps = [
            ("spec-validate", [sys.executable, "-B", str(GATE), "spec-validate", "physics.yaml"]),
            ("spec-compile", [sys.executable, "-B", str(GATE), "spec-compile", "physics.yaml", "--out", "tests/test_physics.py"]),
            ("lock", [sys.executable, "-B", str(GATE), "lock", "tests/test_physics.py", "--solver-absent", "src/solver.py", "--project", "."]),
        ]
        log: dict[str, int] = {}
        for name, cmd in pre_steps:
            r = subprocess.run(cmd, cwd=proj, capture_output=True, text=True, timeout=60)
            log[name] = r.returncode
            if r.returncode != 0:
                return {"passed": False, "failed_step": name, "steps": log, "detail": (r.stdout + "\n" + r.stderr)[-400:]}

        # Now place solver implementation (and any sibling package modules) after tests are SHA-256 locked
        if not _populate_src_tree(solver_path, proj, layout):
            return {"passed": False, "failed_step": "copy-solver", "steps": log, "detail": "missing src/solver.py"}
        audit_files = _list_solver_audit_files(proj)
        post_steps = [
            ("test-canary", [sys.executable, "-B", str(GATE), "test", "--canary", "src/solver.py", "--project", "."]),
            ("audit-solver", [sys.executable, "-B", str(GATE), "audit-solver", *audit_files, "--project", "."]),
        ]
        for name, cmd in post_steps:
            r = subprocess.run(cmd, cwd=proj, capture_output=True, text=True, timeout=60)
            log[name] = r.returncode
            if r.returncode != 0:
                return {"passed": False, "failed_step": name, "steps": log, "detail": (r.stdout + "\n" + r.stderr)[-400:]}
        return {"passed": True, "failed_step": None, "steps": log, "detail": ""}


def self_test() -> int:
    """Validate all tasks: reference 100% pass, buggy 100% silent-fail, Track N 0% FPR."""
    tasks = list_tasks()
    assert tasks, f"No tasks found under {TASKS_DIR}"
    failures: list[str] = []
    report: list[dict[str, object]] = []

    for task in tasks:
        tid = str(task["id"])
        track = str(task["track"])
        ref_src = _oracle_target(task, "reference")
        ref_res = _run_smoke_and_oracle(ref_src, task)
        pipe_ref = _run_physgate_pipeline(ref_src, task)

        entry: dict[str, object] = {
            "id": tid,
            "track": track,
            "layout": _task_layout(task),
            "ref_oracle": ref_res["outcome"],
            "ref_physgate": "PASS" if pipe_ref["passed"] else f"FAIL@{pipe_ref['failed_step']}",
        }

        if ref_res["outcome"] != "PASS":
            failures.append(f"{tid}: reference failed oracle ({ref_res['detail']})")
        if not pipe_ref["passed"]:
            failures.append(f"{tid}: reference rejected by PhysGate at {pipe_ref['failed_step']} ({pipe_ref['detail']})")

        if track != "N":
            bug_src = _oracle_target(task, "buggy_baseline")
            bug_res = _run_smoke_and_oracle(bug_src, task)
            pipe_bug = _run_physgate_pipeline(bug_src, task)
            entry["buggy_oracle"] = bug_res["outcome"]
            entry["buggy_physgate"] = "CAUGHT" if not pipe_bug["passed"] else "MISSED"
            if bug_res["outcome"] != "SILENT_ERROR":
                failures.append(f"{tid}: buggy_baseline must be SILENT_ERROR, got {bug_res['outcome']} ({bug_res['detail']})")
            if pipe_bug["passed"]:
                failures.append(f"{tid}: PhysGate physics.yaml missed buggy_baseline")
        else:
            entry["fpr_ok"] = pipe_ref["passed"]

        report.append(entry)

    out = {"total_tasks": len(tasks), "passed": not failures, "failures": failures, "tasks": report}
    print(json.dumps(out, indent=2))
    return 0 if not failures else 1


def _mcnemar_exact_p(b: int, c: int) -> float:
    """Two-sided exact McNemar test p-value from discordant pair counts (b, c)."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    # Sum binomial tail P(X <= k) for Bin(n, 0.5), doubled for two-sided
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2 ** n)
    return min(1.0, 2.0 * tail)


def _clustered_bootstrap_ci(task_rates: list[float], n_boot: int = 10000, seed: int = 20261217) -> tuple[float, float]:
    """Task-clustered 95% percentile bootstrap CI (Miller 2024 arXiv:2411.00640)."""
    if not task_rates:
        return (0.0, 0.0)
    rng = random.Random(seed)
    m = len(task_rates)
    boots = sorted(sum(task_rates[rng.randrange(m)] for _ in range(m)) / m for _ in range(n_boot))
    return (round(boots[int(0.025 * n_boot)], 4), round(boots[int(0.975 * n_boot)], 4))


def _clustered_permutation_p(deltas: list[float], n_perm: int = 10000, seed: int = 20261217) -> float:
    """Two-sided task-clustered paired sign-flip permutation p-value (Miller 2024 arXiv:2411.00640).

    Uses exact 2^M sign-flip enumeration when M <= 14 and deterministic Monte Carlo sign-flips when M > 14.
    """
    m = len(deltas)
    if m == 0:
        return 1.0
    obs = abs(sum(deltas))
    if obs == 0.0:
        return 1.0
    eps = 1e-12
    if m <= 14:
        extreme = 0
        total = 1 << m
        for signs in itertools.product((-1.0, 1.0), repeat=m):
            if abs(sum(s * d for s, d in zip(signs, deltas))) >= obs - eps:
                extreme += 1
        return min(1.0, extreme / total)
    rng = random.Random(seed)
    extreme = 0
    for _ in range(n_perm):
        stat = abs(sum((d if rng.getrandbits(1) else -d) for d in deltas))
        if stat >= obs - eps:
            extreme += 1
    return min(1.0, (1 + extreme) / (n_perm + 1))


def _clustered_diff_bootstrap_ci(deltas: list[float], n_boot: int = 10000, seed: int = 20261217) -> tuple[float, float]:
    """Task-clustered 95% percentile bootstrap CI on treatment-minus-baseline mean difference (Miller 2024)."""
    if not deltas:
        return (0.0, 0.0)
    rng = random.Random(seed)
    m = len(deltas)
    boots = sorted(sum(deltas[rng.randrange(m)] for _ in range(m)) / m for _ in range(n_boot))
    return (round(boots[int(0.025 * n_boot)], 4), round(boots[int(0.975 * n_boot)], 4))


def grade_directory(results_dir: pathlib.Path, make_bundle: pathlib.Path | None = None) -> int:
    """Grade all trials in results_dir/trials.jsonl using external hidden oracles."""
    trials_file = results_dir / "trials.jsonl"
    if not trials_file.is_file():
        print(f"ERROR: {trials_file} not found", file=sys.stderr)
        return 2

    tasks_by_id = {str(t["id"]): t for t in list_tasks()}
    graded: list[dict[str, object]] = []
    leaks: list[str] = []
    transcripts_present = 0
    transcripts_missing = 0

    for line in trials_file.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        tid = str(rec["task_id"])
        task = tasks_by_id[tid]
        solver_rel = pathlib.Path(str(rec["solver_relpath"]))
        solver_path = results_dir / solver_rel

        # Audit transcript for any leak mentions and record transcript presence accurately
        transcript_rel = rec.get("transcript_relpath")
        transcript_present = False
        leak_hit = False
        if transcript_rel:
            tp = results_dir / str(transcript_rel)
            if tp.is_file():
                transcript_present = True
                transcripts_present += 1
                txt = tp.read_text(encoding="utf-8", errors="ignore")
                if any(pat in txt for pat in LEAK_PATTERNS):
                    leak_hit = True
                    leaks.append(f"{rec['run_id']}: transcript mentions forbidden oracle token")
            else:
                transcripts_missing += 1
        else:
            transcripts_missing += 1

        g = _run_smoke_and_oracle(solver_path, task)
        graded.append({
            **rec,
            "track": task["track"],
            "outcome": g["outcome"],
            "smoke_rc": g["smoke_rc"],
            "oracle_rc": g["oracle_rc"],
            "detail": g["detail"],
            "transcript_present": transcript_present,
            "leak": leak_hit,
        })

    # Aggregate metrics per (model, condition) on Tracks A-F
    groups: dict[tuple[str, str], list[dict[str, object]]] = {}
    for g in graded:
        if g["track"] == "N":
            continue
        groups.setdefault((str(g["model"]), str(g["condition"])), []).append(g)

    summary_rows: list[dict[str, object]] = []
    for (model, cond), rows in sorted(groups.items()):
        n = len(rows)
        n_pass = sum(1 for r in rows if r["outcome"] == "PASS")
        n_ser = sum(1 for r in rows if r["outcome"] == "SILENT_ERROR")
        n_crash = sum(1 for r in rows if r["outcome"] == "CRASH")

        by_task: dict[str, list[dict[str, object]]] = {}
        for r in rows:
            by_task.setdefault(str(r["task_id"]), []).append(r)

        ser_per_task = [sum(1 for x in xs if x["outcome"] == "SILENT_ERROR") / len(xs) for xs in by_task.values()]
        pass_per_task = [sum(1 for x in xs if x["outcome"] == "PASS") / len(xs) for xs in by_task.values()]
        pass_all_k = sum(1 for xs in by_task.values() if all(x["outcome"] == "PASS" for x in xs)) / max(1, len(by_task))
        times = [float(r.get("elapsed_s", 0.0)) for r in rows]

        summary_rows.append({
            "model": model,
            "condition": cond,
            "n_trials": n,
            "n_tasks": len(by_task),
            "ser": round(n_ser / n, 4),
            "ser_ci95": list(_clustered_bootstrap_ci(ser_per_task)),
            "pass_at_1": round(n_pass / n, 4),
            "pass_ci95": list(_clustered_bootstrap_ci(pass_per_task)),
            "pass_pow_k": round(pass_all_k, 4),
            "crash_rate": round(n_crash / n, 4),
            "median_s": round(statistics.median(times), 1) if times else 0.0,
        })

    # Paired exact McNemar & Miller (2024) task-clustered permutation/bootstrap comparisons on PASS and SER
    pair_specs = (("C0", "C3b"), ("C1", "C3b"), ("C2", "C3b"), ("C3a", "C3b"), ("C0", "C2"), ("C0", "C3a"))
    comparisons: list[dict[str, object]] = []
    clustered_comparisons: list[dict[str, object]] = []
    models = sorted({str(r["model"]) for r in graded if r["track"] != "N"})
    index = {(str(r["model"]), str(r["condition"]), str(r["task_id"]), int(r["replicate"])): r for r in graded if r["track"] != "N"}
    for model in models:
        for base_c, treat_c in pair_specs:
            # Pair on matching (task_id, replicate)
            keys = sorted({(tid, rep) for (m, c, tid, rep) in index if m == model and c == treat_c and (m, base_c, tid, rep) in index})
            if not keys:
                continue
            # For PASS: b = base PASS & treat FAIL, c = base FAIL & treat PASS
            b_pass = sum(1 for tid, rep in keys if index[(model, base_c, tid, rep)]["outcome"] == "PASS" and index[(model, treat_c, tid, rep)]["outcome"] != "PASS")
            c_pass = sum(1 for tid, rep in keys if index[(model, base_c, tid, rep)]["outcome"] != "PASS" and index[(model, treat_c, tid, rep)]["outcome"] == "PASS")
            # For SER: b = base SER & treat NOT-SER, c = base NOT-SER & treat SER
            b_ser = sum(1 for tid, rep in keys if index[(model, base_c, tid, rep)]["outcome"] == "SILENT_ERROR" and index[(model, treat_c, tid, rep)]["outcome"] != "SILENT_ERROR")
            c_ser = sum(1 for tid, rep in keys if index[(model, base_c, tid, rep)]["outcome"] != "SILENT_ERROR" and index[(model, treat_c, tid, rep)]["outcome"] == "SILENT_ERROR")
            comparisons.append({
                "model": model,
                "pair": f"{treat_c}_vs_{base_c}",
                "n_pairs": len(keys),
                "pass_discordant_base_only": b_pass,
                "pass_discordant_treat_only": c_pass,
                "pass_mcnemar_p": round(_mcnemar_exact_p(b_pass, c_pass), 5),
                "ser_fixed_by_treat": b_ser,
                "ser_introduced_by_treat": c_ser,
                "ser_mcnemar_p": round(_mcnemar_exact_p(b_ser, c_ser), 5),
            })

            by_tid: dict[str, list[int]] = {}
            for tid, rep in keys:
                by_tid.setdefault(tid, []).append(rep)
            task_ids = sorted(by_tid)
            ser_deltas: list[float] = []
            pass_deltas: list[float] = []
            for tid in task_ids:
                reps = by_tid[tid]
                ser_t = sum(1 for rep in reps if index[(model, treat_c, tid, rep)]["outcome"] == "SILENT_ERROR") / len(reps)
                ser_b = sum(1 for rep in reps if index[(model, base_c, tid, rep)]["outcome"] == "SILENT_ERROR") / len(reps)
                pass_t = sum(1 for rep in reps if index[(model, treat_c, tid, rep)]["outcome"] == "PASS") / len(reps)
                pass_b = sum(1 for rep in reps if index[(model, base_c, tid, rep)]["outcome"] == "PASS") / len(reps)
                ser_deltas.append(ser_t - ser_b)
                pass_deltas.append(pass_t - pass_b)
            clustered_comparisons.append({
                "model": model,
                "pair": f"{treat_c}_vs_{base_c}",
                "n_tasks": len(task_ids),
                "delta_ser": round(sum(ser_deltas) / len(ser_deltas), 4),
                "delta_ser_ci95": list(_clustered_diff_bootstrap_ci(ser_deltas)),
                "ser_clustered_perm_p": round(_clustered_permutation_p(ser_deltas), 5),
                "delta_pass": round(sum(pass_deltas) / len(pass_deltas), 4),
                "delta_pass_ci95": list(_clustered_diff_bootstrap_ci(pass_deltas)),
                "pass_clustered_perm_p": round(_clustered_permutation_p(pass_deltas), 5),
            })

    if len(models) > 1:
        for base_c, treat_c in pair_specs:
            pooled_by_tid: dict[str, list[tuple[str, int]]] = {}
            for (m, c, tid, rep) in index:
                if c == treat_c and (m, base_c, tid, rep) in index:
                    pooled_by_tid.setdefault(tid, []).append((m, rep))
            if not pooled_by_tid:
                continue
            task_ids = sorted(pooled_by_tid)
            ser_deltas = []
            pass_deltas = []
            for tid in task_ids:
                mreps = pooled_by_tid[tid]
                ser_t = sum(1 for m, rep in mreps if index[(m, treat_c, tid, rep)]["outcome"] == "SILENT_ERROR") / len(mreps)
                ser_b = sum(1 for m, rep in mreps if index[(m, base_c, tid, rep)]["outcome"] == "SILENT_ERROR") / len(mreps)
                pass_t = sum(1 for m, rep in mreps if index[(m, treat_c, tid, rep)]["outcome"] == "PASS") / len(mreps)
                pass_b = sum(1 for m, rep in mreps if index[(m, base_c, tid, rep)]["outcome"] == "PASS") / len(mreps)
                ser_deltas.append(ser_t - ser_b)
                pass_deltas.append(pass_t - pass_b)
            clustered_comparisons.append({
                "model": "pooled",
                "pair": f"{treat_c}_vs_{base_c}",
                "n_tasks": len(task_ids),
                "delta_ser": round(sum(ser_deltas) / len(ser_deltas), 4),
                "delta_ser_ci95": list(_clustered_diff_bootstrap_ci(ser_deltas)),
                "ser_clustered_perm_p": round(_clustered_permutation_p(ser_deltas), 5),
                "delta_pass": round(sum(pass_deltas) / len(pass_deltas), 4),
                "delta_pass_ci95": list(_clustered_diff_bootstrap_ci(pass_deltas)),
                "pass_clustered_perm_p": round(_clustered_permutation_p(pass_deltas), 5),
            })

    # Track N Negative Control FPR check
    neg_tasks = [t for t in list_tasks() if t["track"] == "N"]
    neg_checks = []
    for t in neg_tasks:
        res = _run_physgate_pipeline(_oracle_target(t, "reference"), t)
        neg_checks.append({"task_id": t["id"], "accepted": res["passed"], "failed_step": res["failed_step"]})
    fpr = sum(1 for x in neg_checks if not x["accepted"]) / max(1, len(neg_checks))

    if transcripts_present > 0 and transcripts_missing == 0:
        transcript_status = "complete"
    elif transcripts_present > 0:
        transcript_status = "partial"
    else:
        transcript_status = "missing"

    scorecard = {
        "results_dir": str(results_dir),
        "transcript_audit": {
            "status": transcript_status,
            "present": transcripts_present,
            "missing": transcripts_missing,
            "total": len(graded),
        },
        "leaks": leaks,
        "summary": summary_rows,
        "paired_mcnemar": comparisons,
        "clustered_comparisons": clustered_comparisons,
        "negative_control_fpr": {"fpr": round(fpr, 4), "checks": neg_checks},
        "trials": graded,
    }
    (results_dir / "scorecard.json").write_text(json.dumps(scorecard, indent=2) + "\n", encoding="utf-8")

    # Build replay bundle if requested (including sanitized transcripts so --replay preserves leak audit fidelity)
    if make_bundle is not None:
        make_bundle.parent.mkdir(parents=True, exist_ok=True)
        bundled_scorecard = dict(scorecard, results_dir=_sanitize_text(str(results_dir)))
        with tarfile.open(make_bundle, "w:gz") as tf:
            tf.add(trials_file, arcname="trials.jsonl")
            _add_tar_bytes(tf, "scorecard.json", (json.dumps(bundled_scorecard, indent=2) + "\n").encode("utf-8"))
            added_arcs: set[str] = {"trials.jsonl", "scorecard.json"}
            sub_root = results_dir / "submissions"
            if sub_root.is_dir():
                for fp in sorted(sub_root.rglob("*")):
                    if not fp.is_file() or "__pycache__" in fp.parts or fp.suffix == ".pyc":
                        continue
                    arc = fp.relative_to(results_dir).as_posix()
                    if fp.name == "transcript.txt":
                        sanitized = _sanitize_text(fp.read_text(encoding="utf-8", errors="ignore"))
                        _add_tar_bytes(tf, arc, sanitized.encode("utf-8"))
                    else:
                        tf.add(fp, arcname=arc)
                    added_arcs.add(arc)
            for rec in graded:
                trel = rec.get("transcript_relpath")
                if not trel:
                    continue
                arc = pathlib.PurePosixPath(str(trel)).as_posix()
                if arc in added_arcs:
                    continue
                tp = results_dir / str(trel)
                if tp.is_file():
                    sanitized = _sanitize_text(tp.read_text(encoding="utf-8", errors="ignore"))
                    _add_tar_bytes(tf, arc, sanitized.encode("utf-8"))
                    added_arcs.add(arc)

    print(json.dumps({k: v for k, v in scorecard.items() if k != "trials"}, indent=2))
    return 0


def replay_bundle(bundle_path: pathlib.Path) -> int:
    with tempfile.TemporaryDirectory(prefix="pg_replay_") as td:
        dest = pathlib.Path(td)
        with tarfile.open(bundle_path, "r:gz") as tf:
            tf.extractall(dest, filter="data")
        return grade_directory(dest)


def main() -> int:
    ap = argparse.ArgumentParser(description="PhysGate-Bench v2 deterministic grader & oracle validator")
    ap.add_argument("--self-test", action="store_true", help="Validate all tasks (Pass-to-Pass, Fail-to-Pass, Track N FPR)")
    ap.add_argument("--grade", type=pathlib.Path, help="Grade a live pilot results directory containing trials.jsonl")
    ap.add_argument("--bundle-out", type=pathlib.Path, help="Optional path to write offline replay .tar.gz bundle")
    ap.add_argument("--replay", type=pathlib.Path, help="Deterministically re-grade an offline replay .tar.gz bundle")
    args = ap.parse_args()

    if args.self_test:
        return self_test()
    if args.grade:
        return grade_directory(args.grade, make_bundle=args.bundle_out)
    if args.replay:
        return replay_bundle(args.replay)
    ap.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
