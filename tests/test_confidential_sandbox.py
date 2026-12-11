"""Confidential Mode OS sandboxes (macOS SBPL, Linux bwrap/Docker, Windows fail-closed) and doctor live probes."""

from __future__ import annotations

import importlib.util
import json
import math
import os
import pathlib
import platform
import re
import shutil
import subprocess
import sys
import tempfile

import numpy as np
import pytest

from helpers import GATE, ROOT, run_gate, run_gate_tty


def test_confidential_sandbox_default_deny_and_fail_closed(tmp_path: pathlib.Path):
    if platform.system() == "Darwin" and shutil.which("sandbox-exec"):
        tricky = tmp_path / r'paper\end"q'
        sibling = tmp_path / "sibling_paper"
        tricky.mkdir()
        sibling.mkdir()
        (tricky / "SPEC.md").write_text("# SPEC\n", encoding="utf-8")
        (sibling / "secret.txt").write_text("SIBLING_SECRET\n", encoding="utf-8")

        # Initialize paper as confidential -> verify gate.py stage AUTOMATICALLY enforces OS jail even WITHOUT --confidential!
        assert run_gate("init", "--mode", "confidential", "--project", str(tricky)).returncode == 0
        r = run_gate("stage", "--for", "blind", "--project", str(tricky), "SPEC.md")
        assert r.returncode == 0, r.stdout
        sb = json.loads(r.stdout)
        assert sb["confidential"] is True and sb["confidential_from_paper_config"] is True
        info = sb["sandbox"]
        assert info["policy"] == "deny-default-sbpl-ro"
        assert info["probe_verified"] is True and info["ro_mount_verified"] is True and info["sibling_blocked"] is True
        assert info["python_verified"] is True and info["network_denied"] is True
        assert info["network_probe_verified"] is True and info["ssh_blocked"] is True
        assert "(deny default)" in info["profile"] and "(deny file-read-metadata)" in info["profile"]
        assert not (tricky / ".physgate_local/.jail_probe").exists()
        assert (tricky / info["descriptor"]).is_file()

        # Live end-to-end execution via gate.py exec-jailed (read stage_dir OK, write stage_dir DENIED, read/stat sibling & ~/.ssh & net DENIED!)
        r_ej_ok = run_gate("exec-jailed", "--stage-dir", sb["stage_dir"], "--project", str(tricky), "--", sys.executable, "-c", "print(open('SPEC.md').read().strip())")
        assert r_ej_ok.returncode == 0 and "# SPEC" in r_ej_ok.stdout
        r_ej_ro = run_gate("exec-jailed", "--stage-dir", sb["stage_dir"], "--project", str(tricky), "--", "/usr/bin/touch", "tamper_spec.txt")
        assert r_ej_ro.returncode != 0
        r_ej_sib = run_gate("exec-jailed", "--stage-dir", sb["stage_dir"], "--project", str(tricky), "--", "/bin/cat", str(sibling / "secret.txt"))
        assert r_ej_sib.returncode != 0 and "SIBLING_SECRET" not in r_ej_sib.stdout
        r_ej_stat = run_gate("exec-jailed", "--stage-dir", sb["stage_dir"], "--project", str(tricky), "--", sys.executable, "-c", f"import os; os.stat({str(sibling/'secret.txt')!r})")
        assert r_ej_stat.returncode != 0
        ssh_dir = pathlib.Path.home() / ".ssh"
        if ssh_dir.is_dir():
            r_ssh = run_gate("exec-jailed", "--stage-dir", sb["stage_dir"], "--project", str(tricky), "--", sys.executable, "-c", f"import os; os.stat({str(ssh_dir)!r})")
            assert r_ssh.returncode != 0
        r_net = run_gate("exec-jailed", "--stage-dir", sb["stage_dir"], "--project", str(tricky), "--", sys.executable, "-c", "import socket; s=socket.socket(); s.settimeout(1); s.connect(('1.1.1.1', 443))")
        assert r_net.returncode != 0

        # Confidential mutate-check via jail's writable $TMPDIR (.sandbox_tmp) + exec-jailed CLI attestation receipt!
        (tricky / "csolver.py").write_text("def f():\n    a = 1\n    b = 2\n    return a + b\n", encoding="utf-8")
        (tricky / "tests").mkdir(exist_ok=True)
        (tricky / "tests/test_c.py").write_text("from csolver import f\ndef test_f(): assert f() == 3\n", encoding="utf-8")
        r_ce = run_gate("stage", "--for", "examiner", "--project", str(tricky), "--solver", "csolver.py", "SPEC.md", "tests/test_c.py")
        assert r_ce.returncode == 0, r_ce.stdout
        ce_sb = json.loads(r_ce.stdout)
        ce_sd = pathlib.Path(ce_sb["stage_dir"])
        ce_tmp = pathlib.Path(ce_sb["sandbox"]["sandbox_tmp"])
        try:
            # Inside the read-only jail, examiner writes mutant into writable $TMPDIR (cannot write stage_dir!)
            r_jmut = run_gate(
                "exec-jailed", "--stage-dir", str(ce_sd), "--project", str(tricky), "--",
                sys.executable, "-c",
                "import os, pathlib; p = pathlib.Path(os.environ['TMPDIR']) / 'm_jail.py'; p.write_text('def f():\\n    a = 9\\n    b = 2\\n    return a + b\\n')",
            )
            assert r_jmut.returncode == 0
            r_mc_tmp = run_gate(
                "mutate-check", "--stage-dir", str(ce_sd), "--solver", "csolver.py",
                "--mutant", str(ce_tmp / "m_jail.py"), "--test-file", "tests/test_c.py", "--project", str(tricky),
            )
            assert r_mc_tmp.returncode == 0 and json.loads(r_mc_tmp.stdout)["verdict"] == "killed"
            # Arbitrary python3 AND local shell shim named 'codex' inside sandbox_tmp MUST BOTH be rejected for external CLI attestation!
            exec_log = tricky / ".physgate_local/sandboxes" / f"{ce_sd.name}.exec.jsonl"
            assert exec_log.is_file() and "receipt_sha256" in exec_log.read_text(encoding="utf-8")
            (ce_tmp / "exam_tricky_cases.py").write_text("from csolver import f\ndef test_ex(): assert f() == 3\n", encoding="utf-8")
            (ce_sd / "AUDIT_REPORT.md").write_text("# Audit\n## 1. Mutation\n| M1 | Killed |\n## 2. Exam\nPASS\n", encoding="utf-8")
            # Non-TTY --require-min-kills 1 & --allow-unattested-cli MUST fail closed (client-agnostic TTY guard!)
            assert run_gate(
                "audit-import", "--stage-dir", str(ce_sd), "--dest", "AUDIT_REPORT.md",
                "--require-min-kills", "1", "--examiner-engine", "distinct-cli", "--allow-unattested-cli", "--project", str(tricky),
            ).returncode == 1
            # With real human TTY, arbitrary python3 AND local shell shim named 'codex' inside sandbox_tmp MUST BOTH be rejected for external CLI attestation!
            r_not_cli = run_gate_tty(
                "audit-import", "--stage-dir", str(ce_sd), "--dest", "AUDIT_REPORT.md",
                "--require-min-kills", "1", "--examiner-engine", "distinct-cli", "--project", str(tricky),
            )
            assert r_not_cli.returncode == 1 and "allowlisted external system-path model CLI" in r_not_cli.stdout
            shim = ce_tmp / "codex"
            shim.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            shim.chmod(0o755)
            assert run_gate("exec-jailed", "--stage-dir", str(ce_sd), "--project", str(tricky), "--", str(shim)).returncode == 0
            # Local shim inside sandbox_tmp MUST NOT attest external_cli_exec_attested!
            r_shim_rej = run_gate_tty(
                "audit-import", "--stage-dir", str(ce_sd), "--dest", "AUDIT_REPORT.md",
                "--require-min-kills", "1", "--examiner-engine", "distinct-cli", "--main-family", "claude", "--project", str(tricky),
            )
            assert r_shim_rej.returncode == 1
            # Explicit human-TTY --allow-unattested-cli records external_cli_exec_attested=False, model_identity_cryptographically_proven=False, & logs override!
            r_unatt = run_gate_tty(
                "audit-import", "--stage-dir", str(ce_sd), "--dest", "AUDIT_REPORT.md",
                "--require-min-kills", "1", "--examiner-engine", "distinct-cli", "--allow-unattested-cli", "--project", str(tricky),
            )
            assert r_unatt.returncode == 0, r_unatt.stdout + r_unatt.stderr
            unatt_d = json.loads(r_unatt.stdout)
            assert unatt_d["external_cli_exec_attested"] is False and unatt_d["model_identity_cryptographically_proven"] is False
            assert "--allow-unattested-cli" in (tricky / ".physgate_local/audit_overrides.jsonl").read_text(encoding="utf-8")
        finally:
            run_gate("unstage", str(ce_sd), "--project", str(tricky))

        # Tampering a staged file after stage MUST fail closed via exec-jailed staged-manifest SHA-256 re-hash!
        staged_spec = pathlib.Path(sb["stage_dir"]) / "SPEC.md"
        # Live SBPL boundary probes: /etc/passwd and user home files MUST be denied inside the jail!
        r_pw = run_gate("exec-jailed", "--stage-dir", sb["stage_dir"], "--project", str(tricky), "--", "/bin/cat", "/etc/passwd")
        assert r_pw.returncode != 0 and "root:" not in r_pw.stdout
        home_docs = pathlib.Path.home() / "Documents"
        if home_docs.is_dir():
            r_docs = run_gate("exec-jailed", "--stage-dir", sb["stage_dir"], "--project", str(tricky), "--", "/bin/ls", str(home_docs))
            assert r_docs.returncode != 0
        staged_spec.write_text("# TAMPERED SPEC\n", encoding="utf-8")
        r_tamp_st = run_gate("exec-jailed", "--stage-dir", sb["stage_dir"], "--project", str(tricky), "--", "/usr/bin/true")
        assert r_tamp_st.returncode == 1 and "staged manifest file tampered" in r_tamp_st.stdout
        staged_spec.write_text("# SPEC\n", encoding="utf-8")

        # Tampering the sandbox descriptor JSON MUST fail closed via SHA-256 check, AND even re-signing a weakened profile MUST fail closed via live pre-exec re-probe!
        import hashlib as _hl
        desc_p = tricky / info["descriptor"]
        sha_p = desc_p.with_suffix(".sha256")
        orig_desc_text = desc_p.read_text(encoding="utf-8")
        desc_p.write_text(orig_desc_text.replace("(deny default)", "(allow default)"), encoding="utf-8")
        r_tamp_sha = run_gate("exec-jailed", "--stage-dir", sb["stage_dir"], "--project", str(tricky), "--", "/usr/bin/true")
        assert r_tamp_sha.returncode == 1 and "SHA-256 mismatch" in r_tamp_sha.stdout
        weak_desc = json.loads(orig_desc_text)
        weak_desc["profile"] = "(version 1)\n(allow default)\n"
        weak_text = json.dumps(weak_desc, indent=2, sort_keys=True) + "\n"
        desc_p.write_text(weak_text, encoding="utf-8")
        sha_p.write_text(f"{_hl.sha256(weak_text.encode('utf-8')).hexdigest()}  {desc_p.name}\n", encoding="utf-8")
        r_tamp_reprobe = run_gate("exec-jailed", "--stage-dir", sb["stage_dir"], "--project", str(tricky), "--", "/usr/bin/true")
        assert r_tamp_reprobe.returncode == 1 and "re-probe failed" in r_tamp_reprobe.stdout

        run_gate("unstage", sb["stage_dir"], "--project", str(tricky))
        assert not desc_p.exists() and not sha_p.exists()
    elif platform.system() == "Linux":
        paper = tmp_path / "paper"
        paper.mkdir()
        (paper / "SPEC.md").write_text("# SPEC\n", encoding="utf-8")
        r = run_gate("stage", "--for", "blind", "--confidential", "--project", str(paper), "SPEC.md")
        if os.environ.get("CI") == "true":
            assert r.returncode == 0, r.stdout
            sb = json.loads(r.stdout)
            assert sb["sandbox"]["probe_verified"] is True
            assert sb["sandbox"]["ro_mount_verified"] is True
            assert sb["sandbox"]["sibling_blocked"] is True
            assert sb["sandbox"]["network_probe_verified"] is True
            r_ej = run_gate("exec-jailed", "--stage-dir", sb["stage_dir"], "--project", str(paper), "--", "/bin/sh", "-c", "cat SPEC.md")
            assert r_ej.returncode == 0 and "# SPEC" in r_ej.stdout
            run_gate("unstage", sb["stage_dir"], "--project", str(paper))
        elif r.returncode == 0:
            sb = json.loads(r.stdout)
            assert sb["sandbox"]["probe_verified"] is True and sb["sandbox"]["sibling_blocked"] is True
            run_gate("unstage", sb["stage_dir"], "--project", str(paper))
        else:
            err = json.loads(r.stdout)
            assert err["status"] == "error" and "fail-closed" in err["message"]
    elif platform.system() == "Windows":
        paper = tmp_path / "paper"
        paper.mkdir()
        (paper / "SPEC.md").write_text("# SPEC\n", encoding="utf-8")
        r = run_gate("stage", "--for", "blind", "--confidential", "--project", str(paper), "SPEC.md")
        if r.returncode == 0:
            sb = json.loads(r.stdout)
            assert sb["sandbox"]["probe_verified"] is True
            run_gate("unstage", sb["stage_dir"])
        else:
            err = json.loads(r.stdout)
            assert err["status"] == "error" and "fail-closed" in err["message"]


