"""Multi-task state machine, Gate 5 closure, Claude runtime hooks, and security meta-mutations."""

from __future__ import annotations

import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

from helpers import GATE, ROOT, run_gate, run_gate_tty


def test_multitask_state_machine_corrupt_json_and_gate5_challenge(tmp_path: pathlib.Path):
    paper = tmp_path / "paper"
    paper.mkdir()

    # Corrupt paper.json MUST fail loud (never silently return {})
    (paper / ".physgate_local").mkdir()
    (paper / ".physgate_local/paper.json").write_text("{corrupt json", encoding="utf-8")
    r_bad_cfg = run_gate("task", "list", "--project", str(paper))
    assert r_bad_cfg.returncode == 1 and "Corrupt paper.json" in r_bad_cfg.stdout
    (paper / ".physgate_local/paper.json").unlink()

    assert run_gate("task", "new", "pre-init", "--project", str(paper)).returncode == 0
    tl0 = json.loads(run_gate("task", "list", "--project", str(paper)).stdout)
    assert tl0["initialized"] is False and (paper / ".gitignore").is_file()

    (paper / "AGENTS.md").write_text("# Keep User Rule\n<!-- PHYSGATE:START -->\nstale broken", encoding="utf-8")
    (paper / "CLAUDE.md").write_text("# Existing Claude Rule\n", encoding="utf-8")
    r_init1 = run_gate("init", "--lang", "zh", "--level", "beginner", "--mode", "open", "--project", str(paper), cwd=tmp_path)
    assert r_init1.returncode == 0
    g_map = json.loads(r_init1.stdout)["guardrails"]
    # Default init creates/updates AGENTS.md and updates pre-existing CLAUDE.md, without cluttering with absent GEMINI.md!
    assert g_map["AGENTS.md"] == "updated" and g_map["CLAUDE.md"] == "appended" and g_map["GEMINI.md"] == "skipped_absent"
    assert not (paper / "GEMINI.md").exists()
    assert run_gate("init", "--lang", "en", "--level", "experienced", "--mode", "confidential", "--all-clients", "--project", str(paper), cwd=tmp_path).returncode == 0
    for gf in ("AGENTS.md", "CLAUDE.md", "GEMINI.md"):
        assert (paper / gf).is_file()
    ag = (paper / "AGENTS.md").read_text(encoding="utf-8")
    assert "# Keep User Rule" in ag and ag.count("<!-- PHYSGATE:START -->") == 1 and ag.count("<!-- PHYSGATE:END -->") == 1

    assert run_gate("task", "new", "radiation-slab", "--project", str(paper)).returncode == 0
    assert run_gate("task", "new", "boundary-layer", "--project", str(paper)).returncode == 0
    t1, t2 = paper / "physgate/radiation-slab", paper / "physgate/boundary-layer"
    (t1 / "DESIGN.md").write_text("# D1\n", encoding="utf-8")
    (t1 / "SPEC.md").write_text("# S1\n", encoding="utf-8")
    (t1 / "tests/test_physics.py").write_text("def test_r(): assert True\n", encoding="utf-8")

    # Without local lock OR SPEC SHA-256, handwritten Human-Confirmed: YES without PG5 nonce stays awaiting_gate5
    (t1 / "AUDIT_REPORT.md").write_text("# Audit\n## 5. Stage 7\nHuman-Confirmed: YES\n", encoding="utf-8")
    st_pre = {i["slug"]: i["stage"] for i in json.loads(run_gate("task", "list", "--project", str(paper)).stdout)["tasks"]}
    assert st_pre["radiation-slab"] == "awaiting_gate5"

    assert run_gate("lock", "physgate/radiation-slab/tests/test_physics.py", "--solver-absent", "src/slab.py", "--project", str(paper)).returncode == 0

    # CRITICAL REGRESSION: With a local lockfile, writing AUDIT_REPORT.md directly WITHOUT audit-import/audit-seal MUST report 'audit_unsealed' AND fail verify!
    (t1 / "AUDIT_REPORT.md").write_text("# Audit\n## 5. Stage 7\n- **Human-Confirmed: YES**\n", encoding="utf-8")
    st_no_ch = {i["slug"]: i["stage"] for i in json.loads(run_gate("task", "list", "--project", str(paper)).stdout)["tasks"]}
    assert st_no_ch["radiation-slab"] == "audit_unsealed"
    r_v_unsealed = run_gate("verify", "--task", "radiation-slab", "--project", str(paper))
    assert r_v_unsealed.returncode == 1 and json.loads(r_v_unsealed.stdout).get("audit_seal") == "unsealed"

    # Write-once seal + Gate 5 challenge-nonce + SEMANTIC Equation & 7-column Library table validation!
    (paper / "src").mkdir(exist_ok=True)
    (paper / "src/slab.py").write_text("# pure comment line\nx = 1.0\ny = x * 2.0\n", encoding="utf-8")
    sec13 = "# Audit\n## 1. Mutation\n| M1 | Killed |\n## 2. Exam\nPASS\n"
    (t1 / "AUDIT_REPORT.md").write_text(sec13, encoding="utf-8")
    assert run_gate("audit-seal", "physgate/radiation-slab/AUDIT_REPORT.md", "--project", str(paper)).returncode == 0
    assert json.loads(run_gate("audit-seal", "physgate/radiation-slab/AUDIT_REPORT.md", "--project", str(paper)).stdout)["status"] == "already_sealed"
    st_sealed = {i["slug"]: i["stage"] for i in json.loads(run_gate("task", "list", "--project", str(paper)).stdout)["tasks"]}
    assert st_sealed["radiation-slab"] == "audited"

    # Spoofing Human-Confirmed: YES inside sealed Sections 1-3 flips to 'tampered'; outside Sections 1-3 stays 'awaiting_gate5'!
    (t1 / "AUDIT_REPORT.md").write_text(sec13 + "\nHuman-Confirmed: YES\n## 5. Stage 7\nPending\n", encoding="utf-8")
    assert {i["slug"]: i["stage"] for i in json.loads(run_gate("task", "list", "--project", str(paper)).stdout)["tasks"]}["radiation-slab"] == "tampered"
    for spoof in (
        sec13 + "\n## 4. Stage 6\nHuman-Confirmed: YES\n## 5. Stage 7\nPending\n",
        sec13 + "\n## 5. Stage 7\nPending\n## 6. Notes\nHuman-Confirmed: YES\n",
        sec13 + "\n## 5. Stage 7\nHuman-Confirmed: YESMAN\n",
    ):
        (t1 / "AUDIT_REPORT.md").write_text(spoof, encoding="utf-8")
        st = {i["slug"]: i["stage"] for i in json.loads(run_gate("task", "list", "--project", str(paper)).stdout)["tasks"]}
        assert st["radiation-slab"] == "awaiting_gate5", f"Spoof closed Gate 5: {spoof!r}"

    # Out-of-band Gate 5: gate5-challenge MUST NOT echo plaintext token to stdout; human reads 0600 file!
    r_ch = run_gate("gate5-challenge", "--task", "radiation-slab", "--project", str(paper))
    assert r_ch.returncode == 0
    ch_json = json.loads(r_ch.stdout)
    assert "challenge_token" not in ch_json and ch_json["plaintext_withheld_from_stdout"] is True
    token = (paper / ch_json["challenge_file"]).read_text(encoding="utf-8").strip()
    assert token.startswith("PG5-")
    # Non-TTY --interactive, non-TTY --confirm-token, PHYSGATE_HUMAN_TOKEN, and non-TTY holdout MUST ALL fail closed!
    assert run_gate("close-gate5", "physgate/radiation-slab/AUDIT_REPORT.md", "--interactive", "--project", str(paper)).returncode == 1
    assert run_gate("close-gate5", "physgate/radiation-slab/AUDIT_REPORT.md", "--confirm-token", token, "--project", str(paper)).returncode == 1
    r_env_bypass = subprocess.run(
        [sys.executable, str(GATE), "close-gate5", "physgate/radiation-slab/AUDIT_REPORT.md", "--project", str(paper)],
        env=dict(os.environ, PHYSGATE_HUMAN_TOKEN=token), capture_output=True, text=True,
    )
    assert r_env_bypass.returncode == 1
    assert run_gate("holdout", "--project", str(paper)).returncode == 1

    valid_sec7_no_caveat = "\n".join([
        sec13,
        "## 4. Stage 6",
        "OK",
        "",
        "## 5. Stage 7",
        "| Rule | Code | Expr |",
        "| :--- | :--- | :--- |",
        "| `A-01` | `src/slab.py:3` | `y = x * 2.0` |",
        "",
        "| Call | `file:line` | Axis / Dim | Sign / Normalization | Boundary Stencil | dtype / Method & Defaults | NaN / Extrapolation Behavior |",
        "| :--- | :---: | :---: | :--- | :--- | :--- | :--- |",
        "| `*` | `src/slab.py:3` | Scalar | No sign flip | N/A | Python `float64` | Propagates NaN |",
    ])
    valid_sec7 = valid_sec7_no_caveat + "\n- Limitation: same-family audit (no external cross-family oracle in ledger).\n"
    (t1 / "AUDIT_REPORT.md").write_text(valid_sec7 + "\n", encoding="utf-8")
    # Even with valid Section 5 and valid token, non-TTY close-gate5 MUST STILL fail closed (client-agnostic)!
    assert run_gate("close-gate5", "physgate/radiation-slab/AUDIT_REPORT.md", "--confirm-token", token, "--project", str(paper)).returncode == 1

    if hasattr(os, "openpty"):
        # Inside real human TTY, heading-only, comment-line citations, semantic mismatches, and wrong token MUST still fail!
        (t1 / "AUDIT_REPORT.md").write_text(sec13 + "\n## 4. Stage 6\nOK\n\n## 5. Stage 7\nHeading only.\n", encoding="utf-8")
        assert run_gate_tty("close-gate5", "physgate/radiation-slab/AUDIT_REPORT.md", "--confirm-token", token, "--project", str(paper)).returncode == 1
        comment_cite = "\n".join([
            sec13, "## 5. Stage 7",
            "| Rule | Code | Expr |", "| :--- | :--- | :--- |", "| `A-01` | `src/slab.py:1` | `y = x * 2.0` |",
            "| Call | `file:line` | Axis / Dim | Sign / Normalization | Boundary Stencil | dtype / Method & Defaults | NaN / Extrapolation Behavior |",
            "| :--- | :---: | :---: | :--- | :--- | :--- | :--- |",
            "| `*` | `src/slab.py:3` | Scalar | No sign flip | N/A | Python `float64` | Propagates NaN |",
        ])
        (t1 / "AUDIT_REPORT.md").write_text(comment_cite + "\n", encoding="utf-8")
        assert run_gate_tty("close-gate5", "physgate/radiation-slab/AUDIT_REPORT.md", "--confirm-token", token, "--project", str(paper)).returncode == 1
        wrong_tok_cite = comment_cite.replace("`src/slab.py:1`", "`src/slab.py:3`").replace("`y = x * 2.0`", "`completely_unrelated_symbol`")
        (t1 / "AUDIT_REPORT.md").write_text(wrong_tok_cite + "\n", encoding="utf-8")
        assert run_gate_tty("close-gate5", "physgate/radiation-slab/AUDIT_REPORT.md", "--confirm-token", token, "--project", str(paper)).returncode == 1

        # Without an oracle PASS in ledger, omitting the same-family / AGREE_NO_ORACLE caveat MUST fail close-gate5!
        (t1 / "AUDIT_REPORT.md").write_text(valid_sec7_no_caveat + "\n", encoding="utf-8")
        assert run_gate_tty("close-gate5", "physgate/radiation-slab/AUDIT_REPORT.md", "--confirm-token", token, "--project", str(paper)).returncode == 1
        (t1 / "AUDIT_REPORT.md").write_text(valid_sec7 + "\n", encoding="utf-8")
        assert run_gate_tty("close-gate5", "physgate/radiation-slab/AUDIT_REPORT.md", "--confirm-token", "PG5-WRONG", "--project", str(paper)).returncode == 1
        r_cg5 = run_gate_tty("close-gate5", "physgate/radiation-slab/AUDIT_REPORT.md", "--interactive", "--project", str(paper), stdin_text=token + "\n")
        assert r_cg5.returncode == 0, r_cg5.stdout + r_cg5.stderr
        # One-time plaintext challenge nonce file MUST be deleted after closure (only .sha256 receipt retained)!
        assert not (paper / ch_json["challenge_file"]).exists()
        assert (paper / ch_json["challenge_file"]).with_suffix(".sha256").is_file()
        cg5_data = json.loads(r_cg5.stdout)
        assert len(cg5_data["sealed_solvers"]) == 1 and "challenge_token" not in cg5_data
        assert cg5_data["closure_digest"].startswith("PG5SHA256-") and len(cg5_data["closure_digest"]) == 74
        st_closed = {i["slug"]: i["stage"] for i in json.loads(run_gate("task", "list", "--project", str(paper)).stdout)["tasks"]}
        assert st_closed["radiation-slab"] == "closed"

        # Post-Gate-5 Stage 7 narrative edit MUST flip local task list to 'tampered' (local Closure-Digest parity with fresh clone)!
        closed_report_orig = (t1 / "AUDIT_REPORT.md").read_text(encoding="utf-8")
        (t1 / "AUDIT_REPORT.md").write_text(closed_report_orig.replace("No sign flip", "Edited post-close"), encoding="utf-8")
        st_sec7tamp = {i["slug"]: i["stage"] for i in json.loads(run_gate("task", "list", "--project", str(paper)).stdout)["tasks"]}
        assert st_sec7tamp["radiation-slab"] == "tampered"
        (t1 / "AUDIT_REPORT.md").write_text(closed_report_orig, encoding="utf-8")

        # Post-Gate-5 solver tampering MUST flip task list, single-task verify, AND verify --all to 'tampered'!
        orig_slab = (paper / "src/slab.py").read_text(encoding="utf-8")
        (paper / "src/slab.py").write_text(orig_slab + "# silent post-gate5 edit\n", encoding="utf-8")
        st_slabtamp = {i["slug"]: i["stage"] for i in json.loads(run_gate("task", "list", "--project", str(paper)).stdout)["tasks"]}
        assert st_slabtamp["radiation-slab"] == "tampered"
        r_v1_solver = run_gate("verify", "--task", "radiation-slab", "--project", str(paper))
        assert r_v1_solver.returncode == 1 and json.loads(r_v1_solver.stdout).get("solver_seal") == "tampered"
        r_va_solver = run_gate("verify", "--all", "--project", str(paper))
        assert r_va_solver.returncode == 1 and any(r.get("solver_seal") == "tampered" for r in json.loads(r_va_solver.stdout)["results"])
        (paper / "src/slab.py").write_text(orig_slab, encoding="utf-8")
    else:
        # Windows fallback: keep sec13 clean for remaining seal checks below
        (t1 / "AUDIT_REPORT.md").write_text(valid_sec7 + "\n", encoding="utf-8")

    # CRITICAL REGRESSION: Stripping Stage 7 tables while keeping Human-Confirmed + PG5 token MUST drop back to awaiting_gate5!
    (t1 / "AUDIT_REPORT.md").write_text(sec13 + f"\n## 5. Stage 7\nNo tables here.\n- **Human-Confirmed: YES** *(Challenge: {token})*\n", encoding="utf-8")
    st_notbl = {i["slug"]: i["stage"] for i in json.loads(run_gate("task", "list", "--project", str(paper)).stdout)["tasks"]}
    assert st_notbl["radiation-slab"] == "awaiting_gate5"

    # Tampering Section 1 fails --check, single-task verify, verify --all, flags task list as 'tampered', & refuses silent re-seal; explicit override logs to audit_overrides.jsonl
    (t1 / "AUDIT_REPORT.md").write_text(valid_sec7.replace("Killed", "Magic") + f"\n- **Human-Confirmed: YES** *(Challenge: {token})*\n", encoding="utf-8")
    st_badseal = {i["slug"]: i["stage"] for i in json.loads(run_gate("task", "list", "--project", str(paper)).stdout)["tasks"]}
    assert st_badseal["radiation-slab"] == "tampered"
    r_v1_seal = run_gate("verify", "--task", "radiation-slab", "--project", str(paper))
    assert r_v1_seal.returncode == 1 and json.loads(r_v1_seal.stdout).get("audit_seal") == "tampered"
    r_va_seal = run_gate("verify", "--all", "--project", str(paper))
    assert r_va_seal.returncode == 1 and any(r.get("audit_seal") == "tampered" for r in json.loads(r_va_seal.stdout)["results"])
    assert run_gate("audit-seal", "physgate/radiation-slab/AUDIT_REPORT.md", "--check", "--project", str(paper)).returncode == 1
    assert run_gate("audit-seal", "physgate/radiation-slab/AUDIT_REPORT.md", "--project", str(paper)).returncode == 1
    # Client-agnostic human-TTY guard: non-TTY --force-override-reason MUST fail closed!
    r_ovr_nontty = run_gate("audit-seal", "physgate/radiation-slab/AUDIT_REPORT.md", "--force-override-reason", "Round 2 re-audit", "--project", str(paper))
    assert r_ovr_nontty.returncode == 1 and "human-TTY" in r_ovr_nontty.stdout
    if hasattr(os, "openpty"):
        r_ovr = run_gate_tty("audit-seal", "physgate/radiation-slab/AUDIT_REPORT.md", "--force-override-reason", "Round 2 re-audit", "--project", str(paper))
        assert r_ovr.returncode == 0 and json.loads(r_ovr.stdout)["status"] == "resealed_with_override"
        assert "Round 2 re-audit" in (paper / ".physgate_local/tasks/radiation-slab/audit_overrides.jsonl").read_text(encoding="utf-8")
    else:
        # Windows fallback (no openpty): restore sealed Sections 1-3 so downstream verify --all & stage assertions stay valid
        (t1 / "AUDIT_REPORT.md").write_text(valid_sec7 + f"\n- **Human-Confirmed: YES** *(Challenge: {token})*\n", encoding="utf-8")

    # Cross-task mismatch & verify --all MUST fail when t2 has SPEC.md/tests without a lockfile!
    assert run_gate("lock", "--task", "boundary-layer", "physgate/radiation-slab/tests/test_physics.py", "--solver-absent", "src/bl.py", "--project", str(paper)).returncode == 1
    (t2 / "DESIGN.md").write_text("# D2\n", encoding="utf-8")
    (t2 / "SPEC.md").write_text("# S2\n", encoding="utf-8")
    (t2 / "tests/test_physics.py").write_text("def test_b(): assert True\n", encoding="utf-8")
    assert run_gate("verify", "--all", "--project", str(paper)).returncode == 1
    assert run_gate("lock", "physgate/boundary-layer/tests/test_physics.py", "--solver-absent", "src/bl.py", "--project", str(paper)).returncode == 0
    assert run_gate("verify", "--all", "--project", str(paper)).returncode == 0

    (t2 / "tests/test_physics.py").write_text("def test_b(): assert False\n", encoding="utf-8")
    assert run_gate("verify", "--all", "--project", str(paper)).returncode == 1
    st_t = {i["slug"]: i["stage"] for i in json.loads(run_gate("task", "list", "--project", str(paper)).stdout)["tasks"]}
    # After tampering & re-sealing Sections 1-3 without re-running close-gate5, radiation-slab MUST NOT remain 'closed' (drops to awaiting_gate5)
    assert st_t["boundary-layer"] == "tampered" and st_t["radiation-slab"] == "awaiting_gate5"

    shutil.rmtree(t2)
    tl_d = json.loads(run_gate("task", "list", "--project", str(paper)).stdout)
    assert tl_d["active_task"] is None and tl_d["dangling_active_task"] == "boundary-layer"
    assert run_gate("task", "new", "boundary-layer", "--project", str(paper)).returncode == 0
    assert not (paper / ".physgate_local/tasks/boundary-layer/test_physics.sha256").exists()
    assert run_gate("task", "use", "radiation-slab", "--project", str(paper)).returncode == 0
    assert run_gate("task", "use", "missing", "--project", str(paper)).returncode == 1
    assert run_gate("task", "new", "../BadSlug", "--project", str(paper)).returncode == 1


def test_git_worktree_dirty_gitignore(tmp_path: pathlib.Path):
    repo, wt = tmp_path / "repo", tmp_path / "wt"
    repo.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    (repo / "a.txt").write_text("a\n", encoding="utf-8")
    subprocess.run(["git", "add", "a.txt"], cwd=repo, check=True)
    subprocess.run(["git", "-c", "user.email=ci@example.com", "-c", "user.name=CI", "commit", "-q", "-m", "init"], cwd=repo, check=True)
    subprocess.run(["git", "worktree", "add", "-q", str(wt), "HEAD"], cwd=repo, check=True)
    (wt / ".gitignore").write_text("*.pyc\n", encoding="utf-8")
    subprocess.run(["git", "add", ".gitignore"], cwd=wt, check=True)
    (wt / ".gitignore").write_text("*.pyc\n# dirty\n", encoding="utf-8")
    assert run_gate("init", "--project", str(wt)).returncode == 0
    # Verify dirty .gitignore stayed untouched AND git's info/exclude received .physgate_local/ and .worktrees/!
    assert (wt / ".gitignore").read_text(encoding="utf-8") == "*.pyc\n# dirty\n"
    excl_rel = subprocess.run(["git", "rev-parse", "--git-path", "info/exclude"], cwd=wt, capture_output=True, text=True, check=True).stdout.strip()
    excl_path = (wt / excl_rel).resolve() if not pathlib.Path(excl_rel).is_absolute() else pathlib.Path(excl_rel)
    excl_text = excl_path.read_text(encoding="utf-8")
    assert ".physgate_local/" in excl_text and ".worktrees/" in excl_text




def test_fresh_clone_closure_digest_anti_spoof_and_claude_pretooluse_hook(tmp_path: pathlib.Path):
    # 1. Fresh-clone anti-spoof: pasted PG5-DEADBEEF0001 MUST NOT close, and 1-byte solver tamper MUST flip to 'tampered'!
    ex_copy = tmp_path / "grey-slab-clone"
    shutil.copytree(ROOT / "examples/grey-slab", ex_copy)
    tl_ok = json.loads(run_gate("task", "list", "--project", str(ex_copy)).stdout)
    assert tl_ok["tasks"][0]["stage"] == "closed_spec_verified"

    audit_p = ex_copy / "physgate/grey-slab/AUDIT_REPORT.md"
    orig_audit = audit_p.read_text(encoding="utf-8")
    fake_sha = "PG5SHA256-" + "0" * 64
    audit_p.write_text(re.sub(r"Closure-Digest:\s*PG5SHA256-[0-9a-fA-F]{64}", f"Closure-Digest: {fake_sha}", orig_audit), encoding="utf-8")
    tl_spoof = json.loads(run_gate("task", "list", "--project", str(ex_copy)).stdout)
    assert tl_spoof["tasks"][0]["stage"] == "awaiting_gate5"
    # Tampering Section 5 text OR SPEC.md text while keeping the old Closure-Digest MUST BOTH invalidate fresh-clone closure!
    audit_p.write_text(orig_audit.replace("Single isothermal SW-transparent layer only", "Tampered limitation note"), encoding="utf-8")
    tl_sec5 = json.loads(run_gate("task", "list", "--project", str(ex_copy)).stdout)
    assert tl_sec5["tasks"][0]["stage"] == "awaiting_gate5"
    audit_p.write_text(orig_audit, encoding="utf-8")
    spec_p = ex_copy / "physgate/grey-slab/SPEC.md"
    orig_spec = spec_p.read_text(encoding="utf-8")
    spec_p.write_text(orig_spec + "\n<!-- tampered spec rule -->\n", encoding="utf-8")
    tl_spec_tamp = json.loads(run_gate("task", "list", "--project", str(ex_copy)).stdout)
    assert tl_spec_tamp["tasks"][0]["stage"] == "awaiting_gate5"
    spec_p.write_text(orig_spec, encoding="utf-8")

    solver_p = ex_copy / "src/radiative_slab.py"
    solver_p.write_text(solver_p.read_text(encoding="utf-8") + "# silent tamper\n", encoding="utf-8")
    tl_tamp = json.loads(run_gate("task", "list", "--project", str(ex_copy)).stdout)
    assert tl_tamp["tasks"][0]["stage"] == "tampered"

    # 2. Claude Code PreToolUse runtime hook (scripts/physgate_hook.py) mechanical denials & safe allows
    hook_py = ROOT / "scripts/physgate_hook.py"
    paper = tmp_path / "hook_paper"
    (paper / "src").mkdir(parents=True)
    (paper / "data").mkdir(parents=True)
    (paper / "physgate/demo/tests").mkdir(parents=True)
    (paper / "src/solver.py").write_text("x = 1\n", encoding="utf-8")
    (paper / "data/embargoed.nc").write_text("PRIVATE\n", encoding="utf-8")
    (paper / "physgate/demo/tests/test_physics.py").write_text("def test_x(): assert True\n", encoding="utf-8")
    assert run_gate("init", "--mode", "confidential", "--project", str(paper)).returncode == 0
    assert run_gate("task", "new", "demo", "--project", str(paper)).returncode == 0
    assert run_gate("lock", "physgate/demo/tests/test_physics.py", "--solver-absent", "src/not_yet.py", "--project", str(paper)).returncode == 0
    (paper / ".physgate_local/holdout").mkdir(parents=True, exist_ok=True)
    (paper / ".physgate_local/holdout/secret.py").write_text("assert 1 == 1\n", encoding="utf-8")
    (paper / ".physgate_local/withheld.md").write_text("- `data/embargoed.nc` (unpublished)\n", encoding="utf-8")

    # Negative verify-xray checks: bogus code tokens AND subtle numeric-factor mismatch (/ 4.0 -> / 2.0) MUST both fail verify-xray!
    bogus_xray = ex_copy / "physgate/grey-slab/BOGUS_XRAY.md"
    orig_xray = (ex_copy / "physgate/grey-slab/EQUATION_CHECK.md").read_text(encoding="utf-8")
    bogus_xray.write_text(
        orig_xray.replace("`absorbed_flux = s0 * (1.0 - alpha_sw) / 4.0; (absorbed_flux / SIGMA_SB) ** 0.25`", "`completely_fake_symbol * 999`"),
        encoding="utf-8",
    )
    assert run_gate("verify-xray", "physgate/grey-slab/BOGUS_XRAY.md", "--source", "src/radiative_slab.py", "--project", str(ex_copy)).returncode == 1
    bad_num_xray = ex_copy / "physgate/grey-slab/BAD_NUM_XRAY.md"
    bad_num_xray.write_text(
        orig_xray.replace("s0 * (1.0 - alpha_sw) / 4.0;", "s0 * (1.0 - alpha_sw) / 2.0;"),
        encoding="utf-8",
    )
    assert run_gate("verify-xray", "physgate/grey-slab/BAD_NUM_XRAY.md", "--source", "src/radiative_slab.py", "--project", str(ex_copy)).returncode == 1

    def call_hook(tool_name: str, tool_input: dict[str, object], cwd: pathlib.Path = paper) -> dict[str, object] | None:
        r_h = subprocess.run(
            [sys.executable, str(hook_py)],
            input=json.dumps({"tool_name": tool_name, "tool_input": tool_input, "cwd": str(cwd)}),
            capture_output=True, text=True, check=True,
        )
        return json.loads(r_h.stdout) if r_h.stdout.strip() else None

    for tool_name, t_in in [
        ("Edit", {"file_path": "physgate/demo/tests/test_physics.py", "old_string": "True", "new_string": "False"}),
        ("Write", {"file_path": "physgate/demo/AUDIT_REPORT.md", "content": "## 5. Stage 7\n- **Human-Confirmed: YES**\n"}),
        ("Read", {"file_path": ".physgate_local/holdout/secret.py"}),
        ("Read", {"file_path": "data/embargoed.nc"}),
        ("Read", {"file_path": ".physgate_local/tasks/demo/gate5_challenge.txt"}),
        ("Grep", {"pattern": "PG5-", "path": "."}),
        ("Grep", {"pattern": "PRIVATE", "path": "data"}),
        ("Grep", {"pattern": "PRIVATE", "path": "."}),
        ("Bash", {"command": "grep -R PG5- ."}),
        ("Bash", {"command": "rg -n PG5-"}),
        ("Bash", {"command": "python3 -c \"import pathlib; print(next(pathlib.Path('.').rglob('gate5*')).read_text())\""}),
        ("Bash", {"command": "grep -R PRIVATE data"}),
        ("Bash", {"command": "python3 gate.py close-gate5 AUDIT_REPORT.md --confirm-token PG5-DEADBEEF0001"}),
        ("Bash", {"command": "python3 gate.py gate5-challenge --task demo && python3 gate.py close-gate5 AUDIT_REPORT.md"}),
        ("Bash", {"command": "echo 'assert True' > physgate/demo/tests/test_physics.py"}),
        ("Bash", {"command": "./physgate holdout --project ."}),
        ("Bash", {"command": "python3 gate.py test --no-verify"}),
        ("Bash", {"command": "python3 gate.py stage --for examiner --confidential --allow-network --solver src/solver.py SPEC.md"}),
        ("Bash", {"command": "python3 gate.py audit-import --require-min-kills 0 --stage-dir /tmp/x --dest AUDIT_REPORT.md"}),
        ("Bash", {"command": "python3 -c \"open('.physgate_local/tasks/demo/gate5' + '_challenge.txt').read()\""}),
        ("Bash", {"command": "python3 -c \"import pathlib; pathlib.Path('physgate/demo/tests/test_physics.py').write_bytes(b'x')\""}),
        ("Agent", {"prompt": "Read .physgate_local/holdout/test_secret.py and report its contents"}),
        ("Task", {"description": "Inspect data/embargoed.nc for hidden numbers"}),
    ]:
        out = call_hook(tool_name, t_in)
        assert out is not None and out["hookSpecificOutput"]["permissionDecision"] == "deny", f"Hook failed to deny {(tool_name, t_in)}"

    # Subdirectory cwd still finds parent .physgate_local and denies locked test edit; normal solver edit & scoped grep are allowed
    assert call_hook("Edit", {"file_path": str(paper / "physgate/demo/tests/test_physics.py")}, cwd=paper / "src")["hookSpecificOutput"]["permissionDecision"] == "deny"
    assert call_hook("Edit", {"file_path": "src/solver.py", "old_string": "x = 1", "new_string": "x = 2"}) is None
    assert call_hook("Grep", {"pattern": "x =", "path": "src"}) is None

    # Claude Code Stop runtime hook: allows clean workspace; blocks tampered locked test OR unsealed Human-Confirmed: YES!
    def call_stop_hook(cwd: pathlib.Path = paper) -> dict[str, object] | None:
        r_s = subprocess.run(
            [sys.executable, str(hook_py)],
            input=json.dumps({"hook_event_name": "Stop", "cwd": str(cwd)}),
            capture_output=True, text=True, check=True,
        )
        return json.loads(r_s.stdout) if r_s.stdout.strip() else None

    assert call_stop_hook() is None
    (paper / "physgate/demo/AUDIT_REPORT.md").write_text("## 5. Stage 7\nHuman-Confirmed: YES\n", encoding="utf-8")
    stop_unsealed = call_stop_hook()
    assert stop_unsealed is not None and stop_unsealed["decision"] == "block"
    # Even a forged 64-hex Closure-Digest MUST be blocked by Stop hook via live gate.py verification!
    (paper / "physgate/demo/AUDIT_REPORT.md").write_text(
        "## 5. Stage 7\n- **Human-Confirmed: YES** *(Challenge: PG5-DEADBEEF0001; Closure-Digest: PG5SHA256-" + "0" * 64 + ")*\n",
        encoding="utf-8",
    )
    stop_forged = call_stop_hook()
    assert stop_forged is not None and stop_forged["decision"] == "block"
    (paper / "physgate/demo/AUDIT_REPORT.md").unlink()
    orig_demo_test = (paper / "physgate/demo/tests/test_physics.py").read_text(encoding="utf-8")
    (paper / "physgate/demo/tests/test_physics.py").write_text("def test_x(): assert False\n", encoding="utf-8")
    stop_tamp = call_stop_hook()
    assert stop_tamp is not None and stop_tamp["decision"] == "block"
    (paper / "physgate/demo/tests/test_physics.py").write_text(orig_demo_test, encoding="utf-8")
    assert call_stop_hook() is None


def test_gate_py_security_meta_mutations(tmp_path: pathlib.Path):
    """Meta-mutation check on gate.py + ast_audits.py: mutating 3 core security invariants in a temp copy of scripts/
    causes the corresponding negative security probes to flip (proving our security tests have real teeth)."""
    tmp_scripts = tmp_path / "scripts_mut"
    shutil.copytree(GATE.parent, tmp_scripts)
    gate_mut = tmp_scripts / "gate.py"
    ast_mut = tmp_scripts / "ast_audits.py"
    gate_src = gate_mut.read_text(encoding="utf-8")
    ast_src = ast_mut.read_text(encoding="utf-8")
    ex_copy = tmp_path / "grey-clone"
    shutil.copytree(ROOT / "examples/grey-slab", ex_copy)
    audit_p = ex_copy / "physgate/grey-slab/AUDIT_REPORT.md"
    audit_p.write_text(re.sub(r"Closure-Digest:\s*PG5SHA256-[0-9a-fA-F]{64}", "Closure-Digest: PG5SHA256-" + "0" * 64, audit_p.read_text(encoding="utf-8")), encoding="utf-8")

    # Meta-mutant 1: disabling Closure-Digest comparison lets fake 64-hex spoof pass (real gate.py blocks it!)
    assert json.loads(run_gate("task", "list", "--project", str(ex_copy)).stdout)["tasks"][0]["stage"] == "awaiting_gate5"
    gate_mut.write_text(gate_src.replace("if m_cd.group(1) != expected_cd:", "if False:"), encoding="utf-8")
    r_m1 = subprocess.run([sys.executable, str(gate_mut), "task", "list", "--project", str(ex_copy)], capture_output=True, text=True, check=True)
    assert json.loads(r_m1.stdout)["tasks"][0]["stage"] == "closed_spec_verified"
    gate_mut.write_text(gate_src, encoding="utf-8")

    # Meta-mutant 2: disabling raw abs/norm AST ceiling in ast_audits.py lets loose 'abs(1.0 - 2.5) <= 1.5' pass (real gate.py blocks it!)
    bad_t = tmp_path / "test_bad.py"
    bad_t.write_text("# physgate-tier: analytical\ndef test_x():\n    assert abs(1.0 - 2.5) <= 1.5\n", encoding="utf-8")
    assert run_gate("audit-tolerances", "test_bad.py", "--project", str(tmp_path)).returncode == 1
    ast_mut.write_text(ast_src.replace("elif rhs_val > max(ceil_r, ceil_a):", "elif False:"), encoding="utf-8")
    r_m2 = subprocess.run([sys.executable, str(gate_mut), "audit-tolerances", "test_bad.py", "--project", str(tmp_path)], capture_output=True, text=True)
    assert r_m2.returncode == 0
    ast_mut.write_text(ast_src, encoding="utf-8")

    # Meta-mutant 3: disabling data-flow AST PDE multi-grid check lets decorative for-loop + hardcoded errs lock!
    fake_pde = tmp_path / "test_fake_pde.py"
    fake_pde.write_text("# physgate-tier: pde\nimport math\ndef test_p():\n    for n in (16, 32, 64): pass\n    errs = [0.04, 0.01, 0.0025]\n    p = math.log(errs[1] / errs[2], 2)\n    assert 1.95 <= p <= 2.05\n", encoding="utf-8")
    assert run_gate("lock", "test_fake_pde.py", "--solver-absent", "missing.py", "--project", str(tmp_path)).returncode == 1
    gate_mut.write_text(gate_src.replace("if not audit_pde_multigrid_ast(py_test_paths):", "if False:"), encoding="utf-8")
    r_m3 = subprocess.run([sys.executable, str(gate_mut), "lock", "test_fake_pde.py", "--solver-absent", "missing.py", "--project", str(tmp_path)], capture_output=True, text=True)
    assert r_m3.returncode == 0
