"""Shared test helpers for the PhysGate verification suite."""

from __future__ import annotations

import os
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
GATE = ROOT / "skills/physgate-build/scripts/gate.py"
EXPECTED_SKILLS = ["physgate-audit", "physgate-build", "physgate-design", "physgate-init", "physgate-packs"]
LINK_RE = re.compile(r'(?:\]\(|src=["\'])(\.\.?/[^)"\'#\s]+)')


def run_gate(*args: str, cwd: pathlib.Path | None = None) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    return subprocess.run(
        [sys.executable, str(GATE), *args],
        cwd=cwd,
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def run_gate_tty(*args: str, cwd: pathlib.Path | None = None, stdin_text: str = "") -> subprocess.CompletedProcess[str]:
    """Run gate.py with a real kernel pseudo-terminal attached to stdin (POSIX) to test human-TTY enforcement."""
    master_fd, slave_fd = os.openpty()
    try:
        if stdin_text:
            os.write(master_fd, stdin_text.encode("utf-8"))
        proc = subprocess.Popen(
            [sys.executable, str(GATE), *args],
            cwd=cwd,
            stdin=slave_fd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        os.close(slave_fd)
        slave_fd = -1
        out, err = proc.communicate(timeout=60)
        return subprocess.CompletedProcess(proc.args, proc.returncode, out, err)
    finally:
        if slave_fd >= 0:
            os.close(slave_fd)
        os.close(master_fd)


