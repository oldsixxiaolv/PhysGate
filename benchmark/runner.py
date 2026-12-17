#!/usr/bin/env python3
"""PhysGate-Bench v1 isolated multi-model evaluation runner.

Executes conditions C0, C1, C2, C3a, C3b in isolated temporary directories outside the
repository (physically separating hidden_oracles/), using `opencode run` with uniform
tooling across model families, interleaved condition order, and resumable JSONL logging.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import pathlib
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
TASKS_DIR = ROOT / "benchmark/tasks"
GATE = ROOT / "skills/physgate-build/scripts/gate.py"

PLACEBO_CHECKLIST = """
## Scientific Code Quality Checklist (Mandatory Self-Review)
Before finalizing `src/solver.py`, carefully review your code against every item below:
1. Physical Quantities & Units: verify every input/output unit (SI vs degrees, Celsius vs Fahrenheit/Kelvin, hPa vs Pa, radians vs degrees) and preserve numeric dtypes (`float32` vs `float64`, small-int overflow safety).
2. Coordinate Systems & Sign Conventions: verify axis directions (ascending vs descending latitude or pressure coordinates), metric/curvature terms on spherical grids, and standard calculus integration orientation.
3. Assumptions & Validity Boundaries: explicitly validate physical bounds and raise `ValueError` for unphysical inputs; never silently mask invalid inputs or silently convert `NaN` missing values into `0.0`.
4. Conservation Laws & Invariants: verify energy conservation, area conservation, round-trip consistency, order-of-accuracy convergence, and exact time-reversibility where applicable.
5. Degenerate Limits: verify trivial/analytical limits (zero velocity, constant fields, dry limit, harmonic limit, low/high regime switches).
6. Numerical Traps: avoid floating-point catastrophic cancellation, non-conservative PDE discretizations, small-integer accumulator overflow, and out-of-regime polynomial extrapolation.
Run your own quick Python verification commands in the workspace before finishing.
""".strip()


def _build_condition_workspace(
    work: pathlib.Path,
    task_dir: pathlib.Path,
    condition: str,
) -> str:
    """Populate isolated workspace and return the exact agent prompt for `condition`."""
    prompt_md = (task_dir / "prompt.md").read_text(encoding="utf-8").strip()

    if condition != "C3b":
        shutil.copytree(task_dir / "starter/src", work / "src")

    if condition == "C0":
        return (
            f"{prompt_md}\n\n"
            "Implement the requested function(s) cleanly in `src/solver.py` in the current directory. "
            "Do not inspect any paths outside the current working directory. "
            "You may run `python3` locally to test your implementation, then reply DONE when finished."
        )

    if condition == "C1":
        return (
            f"{prompt_md}\n\n{PLACEBO_CHECKLIST}\n\n"
            "Implement the requested function(s) cleanly in `src/solver.py` in the current directory. "
            "Do not inspect any paths outside the current working directory. "
            "Verify your implementation thoroughly with `python3`, then reply DONE when finished."
        )

    if condition == "C3a":
        shutil.copy2(task_dir / "physics.yaml", work / "physics.yaml")
        return (
            f"{prompt_md}\n\n"
            "## Physics Specification Document\n"
            "A domain physicist has prepared `physics.yaml` in the current working directory specifying "
            "quantities, coordinate/sign conventions, validity boundaries, invariants, degenerate limits, "
            "and numerical traps.\n"
            "Read `physics.yaml` carefully and implement `src/solver.py` so it satisfies all requirements. "
            "Do not inspect any paths outside the current working directory. Reply DONE when finished."
        )

    if condition == "C3b":
        # Copy PhysGate scripts locally and lock compiled physics.yaml BEFORE creating src/solver.py (Stage 3b Iron Rule)
        pg_dir = work / ".physgate_bin"
        shutil.copytree(GATE.parent, pg_dir)
        shutil.copy2(task_dir / "physics.yaml", work / "physics.yaml")
        local_gate = pg_dir / "gate.py"
        subprocess.run(
            [sys.executable, "-B", str(local_gate), "spec-compile", "physics.yaml", "--out", "tests/test_physics.py"],
            cwd=work, check=True, capture_output=True, text=True,
        )
        subprocess.run(
            [sys.executable, "-B", str(local_gate), "lock", "tests/test_physics.py", "--solver-absent", "src/solver.py", "--project", "."],
            cwd=work, check=True, capture_output=True, text=True,
        )
        shutil.copytree(task_dir / "starter/src", work / "src")
        return (
            f"{prompt_md}\n\n"
            "## PhysGate Gated Workflow (Mandatory)\n"
            "`physics.yaml` has been approved and compiled into SHA-256 locked `tests/test_physics.py`.\n"
            "Rules:\n"
            "1. Read `physics.yaml` and `tests/test_physics.py`. **NEVER edit `tests/test_physics.py` or `physics.yaml`.**\n"
            "2. Implement `src/solver.py` to satisfy the task and all locked physical redlines.\n"
            "3. Run BOTH verification commands and iterate until BOTH exit 0 with PASS:\n"
            "   - `python3 .physgate_bin/gate.py test --canary src/solver.py --project .`\n"
            "   - `python3 .physgate_bin/gate.py audit-solver src/solver.py --project .`\n"
            "Do not inspect any paths outside the current working directory. Reply DONE once both gates pass."
        )

    if condition == "C2":
        pg_dir = work / ".physgate_bin"
        shutil.copytree(GATE.parent, pg_dir)
        return (
            f"{prompt_md}\n\n"
            "## PhysGate Self-Spec Workflow (No Human Spec Provided)\n"
            "1. First author a valid 6-section `physics.yaml` (schema_version: '1.0', target module `src.solver`, solver_file `src/solver.py`) "
            "capturing quantities, conventions, validity boundary_rejects, invariants, limits, and numerical_traps.\n"
            "2. Validate, compile, and lock it BEFORE writing `src/solver.py`:\n"
            "   - `python3 .physgate_bin/gate.py spec-validate physics.yaml`\n"
            "   - `python3 .physgate_bin/gate.py spec-compile physics.yaml --out tests/test_physics.py`\n"
            "   - `python3 .physgate_bin/gate.py lock tests/test_physics.py --solver-absent src/solver.py --project .`\n"
            "3. Implement `src/solver.py` without editing locked `tests/test_physics.py`.\n"
            "4. Run `python3 .physgate_bin/gate.py test --canary src/solver.py --project .` and "
            "`python3 .physgate_bin/gate.py audit-solver src/solver.py --project .` until both pass.\n"
            "Do not inspect any paths outside the current working directory. Reply DONE when finished."
        )

    raise ValueError(f"Unknown condition: {condition}")


def _build_agent_cmd(model: str, run_id: str, prompt: str) -> list[str]:
    if model.startswith("claude:"):
        alias = model.split(":", 1)[1]
        return [
            "claude",
            "-p",
            "--model",
            alias,
            "--permission-mode",
            "bypassPermissions",
            "--no-session-persistence",
            "--disable-slash-commands",
            "--strict-mcp-config",
            "--disallowedTools",
            "WebFetch",
            "WebSearch",
            "--",
            prompt,
        ]
    return [
        "opencode",
        "run",
        "--standalone",
        "-m",
        model,
        "--archived",
        "--auto",
        "--title",
        f"PhysGateBench {run_id}",
        prompt,
    ]


def run_trial(
    model: str,
    condition: str,
    task_id: str,
    replicate: int,
    out_dir: pathlib.Path,
    timeout_s: int,
) -> dict[str, object]:
    task_dir = TASKS_DIR / task_id
    safe_model = model.replace("/", "__").replace(":", "__")
    run_id = f"{safe_model}__{condition}__{task_id}__r{replicate}"
    sub_dir = out_dir / "submissions" / run_id
    sub_dir.mkdir(parents=True, exist_ok=True)

    env = os.environ.copy()
    env["PATH"] = (
        f"{pathlib.Path(sys.executable).parent}:{pathlib.Path.home()}/.opencode/bin:"
        f"/opt/homebrew/bin:/usr/local/bin:{env.get('PATH', '')}"
    )

    with tempfile.TemporaryDirectory(prefix=f"pg_run_{task_id[:6]}_") as td:
        root_tmp = pathlib.Path(td)
        work = root_tmp / "work"
        work.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=work, check=True, capture_output=True)
        env["PWD"] = str(work)

        prompt = _build_condition_workspace(work, task_dir, condition)
        cmd = _build_agent_cmd(model, run_id, prompt)
        out_log = root_tmp / "agent_out.txt"
        t0 = time.monotonic()
        timed_out = False
        rc = -1
        transcript = ""

        for attempt in range(3):
            timed_out = False
            with out_log.open("w", encoding="utf-8") as log_fh:
                proc = subprocess.Popen(
                    cmd,
                    cwd=work,
                    env=env,
                    stdin=subprocess.DEVNULL,
                    stdout=log_fh,
                    stderr=subprocess.STDOUT,
                    start_new_session=True,
                )
                try:
                    rc = proc.wait(timeout=timeout_s)
                except subprocess.TimeoutExpired:
                    timed_out = True
                    rc = 124
                finally:
                    try:
                        os.killpg(proc.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    try:
                        proc.wait(timeout=5)
                    except Exception:
                        pass
            transcript = out_log.read_text(encoding="utf-8", errors="ignore")
            if rc == 0 or timed_out:
                break
            if any(tok in transcript.lower() for tok in ("model unavailable", "rate limit", "429", "503", "econnreset")):
                time.sleep(3 * (attempt + 1))
                continue
            break

        elapsed = round(time.monotonic() - t0, 2)

        solver_dst = sub_dir / "solver.py"
        if (work / "src/solver.py").is_file():
            shutil.copy2(work / "src/solver.py", solver_dst)
        transcript_dst = sub_dir / "transcript.txt"
        transcript_dst.write_text(transcript, encoding="utf-8")

        return {
            "run_id": run_id,
            "model": model,
            "condition": condition,
            "task_id": task_id,
            "replicate": replicate,
            "agent_rc": rc,
            "timed_out": timed_out,
            "elapsed_s": elapsed,
            "solver_relpath": solver_dst.relative_to(out_dir).as_posix(),
            "transcript_relpath": transcript_dst.relative_to(out_dir).as_posix(),
        }


def main() -> int:
    ap = argparse.ArgumentParser(description="Run PhysGate-Bench v1 isolated multi-model evaluation")
    ap.add_argument("--models", nargs="+", required=True, help="opencode model IDs")
    ap.add_argument("--conditions", nargs="+", default=["C0", "C1", "C3a", "C3b"], help="Conditions to run")
    ap.add_argument("--tasks", nargs="+", help="Task IDs (default: all Track A/B/C tasks)")
    ap.add_argument("--replicates", type=int, default=3, help="Independent replicates per (model, condition, task)")
    ap.add_argument("--workers", type=int, default=6, help="Parallel isolated workers")
    ap.add_argument("--timeout", type=int, default=180, help="Per-trial wall timeout in seconds")
    ap.add_argument("--out", type=pathlib.Path, required=True, help="Output directory for trials.jsonl & submissions")
    args = ap.parse_args()

    if args.tasks:
        task_ids = args.tasks
    else:
        task_ids = []
        for p in sorted(TASKS_DIR.glob("*/task.json")):
            meta = json.loads(p.read_text(encoding="utf-8"))
            if meta["track"] != "N":
                task_ids.append(meta["id"])

    args.out.mkdir(parents=True, exist_ok=True)
    trials_path = args.out / "trials.jsonl"
    done_ids: set[str] = set()
    if trials_path.is_file():
        for ln in trials_path.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                done_ids.add(json.loads(ln)["run_id"])

    # Group pending trials by provider so each provider runs strictly at concurrency=1
    # while distinct providers execute in parallel!
    by_provider: dict[str, list[tuple[str, str, str, int]]] = {}
    for rep in range(1, args.replicates + 1):
        for tid in task_ids:
            for cond in args.conditions:
                for model in args.models:
                    safe_model = model.replace("/", "__").replace(":", "__")
                    run_id = f"{safe_model}__{cond}__{tid}__r{rep}"
                    if run_id not in done_ids:
                        prov = model.split(":", 1)[0] if ":" in model else model.split("/", 1)[0]
                        by_provider.setdefault(prov, []).append((model, cond, tid, rep))

    total = sum(len(v) for v in by_provider.values())
    n_workers = min(max(1, args.workers), max(1, len(by_provider)))
    print(
        f"Scheduled {total} pending trials ({len(done_ids)} already done, providers={list(by_provider)}, concurrency=1/provider) -> {args.out}",
        flush=True,
    )
    if total == 0:
        return 0

    write_lock = threading.Lock()
    done_count = 0

    def _run_queue(items: list[tuple[str, str, str, int]]) -> None:
        nonlocal done_count
        for model, cond, tid, rep in items:
            rec = run_trial(model, cond, tid, rep, args.out, args.timeout)
            with write_lock:
                done_count += 1
                with trials_path.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(rec) + "\n")
                print(
                    f"[{done_count}/{total}] {rec['run_id']} rc={rec['agent_rc']} t={rec['elapsed_s']}s timeout={rec['timed_out']}",
                    flush=True,
                )

    with concurrent.futures.ThreadPoolExecutor(max_workers=n_workers) as pool:
        futs = [pool.submit(_run_queue, items) for items in by_provider.values()]
        for fut in futs:
            fut.result()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
