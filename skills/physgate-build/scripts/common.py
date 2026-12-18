"""Shared PhysGate stdlib primitives: constants, atomic writes, SHA-256 lock verification, safe paths, and human-TTY guard."""

from __future__ import annotations

import hashlib
import json
import os
import pathlib
import platform
import re
import subprocess
import sys
import tempfile

VERSION = "0.10.1"
KEBAB_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
GUARDRAIL_START = "<!-- PHYSGATE:START -->"
GUARDRAIL_END = "<!-- PHYSGATE:END -->"
GUARDRAIL_FILES = ("AGENTS.md", "CLAUDE.md", "GEMINI.md")

TOLERANCE_TIER_CEILINGS: dict[str, tuple[float, float]] = {
    "analytical": (1e-12, 1e-12),
    "quadrature": (1e-6, 1e-8),
    "pde": (1e-3, 1e-4),
    "validation": (1e-1, 1e-1),
    "stochastic": (1e-1, 1e-1),
}


def atomic_write_text(path: pathlib.Path, content: str) -> None:
    """Atomically write UTF-8 LF text via a sibling temporary file and os.replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    tmp_path = pathlib.Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, path)
    except Exception:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def git_exclude_path(project: pathlib.Path) -> pathlib.Path | None:
    r = subprocess.run(
        ["git", "rev-parse", "--git-path", "info/exclude"],
        cwd=project,
        capture_output=True,
        text=True,
    )
    if r.returncode != 0 or not r.stdout.strip():
        return None
    p = pathlib.Path(r.stdout.strip())
    return p if p.is_absolute() else (project / p).resolve()


def ensure_git_ignore(project: pathlib.Path, always_write: bool = False) -> None:
    has_git = (project / ".git").exists()
    if not has_git and not always_write:
        return
    needed = [".physgate_local/", ".worktrees/"]
    gi = project / ".gitignore"
    target = gi
    if has_git and gi.exists():
        r = subprocess.run(["git", "status", "--porcelain", ".gitignore"], cwd=project, capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip():
            excl = git_exclude_path(project)
            if excl is not None:
                target = excl
    existing = target.read_text(encoding="utf-8") if target.exists() else ""
    missing = [e for e in needed if e not in existing.splitlines()]
    if missing:
        target.parent.mkdir(parents=True, exist_ok=True)
        prefix = "" if (not existing or existing.endswith("\n")) else "\n"
        target.write_text(existing + prefix + "\n".join(missing) + "\n", encoding="utf-8", newline="\n")


def user_packs_dir() -> pathlib.Path:
    if env := os.environ.get("PHYSGATE_PACKS_DIR"):
        return pathlib.Path(env).expanduser()
    sys_name = platform.system()
    if sys_name == "Darwin":
        return pathlib.Path.home() / "Library" / "Application Support" / "PhysGate" / "domain-packs"
    if sys_name == "Windows":
        base = pathlib.Path(os.environ.get("APPDATA", pathlib.Path.home() / "AppData" / "Roaming"))
        return base / "PhysGate" / "domain-packs"
    base = pathlib.Path(os.environ.get("XDG_DATA_HOME", pathlib.Path.home() / ".local" / "share"))
    return base / "physgate" / "domain-packs"


def has_symlink_component(path: pathlib.Path, stop_at: pathlib.Path) -> bool:
    cur = path
    while True:
        if cur.is_symlink():
            return True
        if cur == stop_at or cur == cur.parent:
            return False
        cur = cur.parent


def check_safe_regular_file(project: pathlib.Path, raw: str) -> tuple[pathlib.Path, str]:
    """Validate that raw points to an in-project regular file with no symlinks and no extra hardlinks."""
    raw_path = pathlib.Path(raw)
    cand = (project / raw_path) if not raw_path.is_absolute() else raw_path
    if cand.is_symlink() or (cand.is_relative_to(project) and has_symlink_component(cand, project)):
        raise PermissionError(f"Refusing symlink input: {raw}")
    src = cand.resolve()
    if not src.is_file():
        raise FileNotFoundError(f"Missing input file: {raw}")
    if not src.is_relative_to(project.resolve()):
        raise PermissionError(f"Refusing out-of-project input: {raw}")
    st = os.lstat(src)
    if st.st_nlink > 1:
        raise PermissionError(f"Refusing hardlinked file (nlink={st.st_nlink}): {raw}")
    return src, src.relative_to(project.resolve()).as_posix()


def verify_lockfile(project: pathlib.Path, lockfile: pathlib.Path) -> tuple[str, list[dict[str, object]]]:
    """Verify every digest entry in lockfile. Returns (status, entries) where status in {'missing', 'invalid', 'ok', 'tampered'}."""
    if not lockfile.is_file():
        return "missing", []
    lines = [ln.strip() for ln in lockfile.read_text(encoding="utf-8").splitlines() if ln.strip()]
    if not lines:
        return "invalid", []
    proj_resolved = project.resolve()
    entries: list[dict[str, object]] = []
    any_tampered = False
    for ln in lines:
        parts = ln.split(None, 1)
        if len(parts) != 2:
            return "invalid", []
        expected, rel = parts[0], parts[1].strip()
        cand = project / rel
        if cand.is_symlink() or has_symlink_component(cand, project):
            return "invalid", []
        target = cand.resolve()
        if not target.is_relative_to(proj_resolved):
            return "invalid", []
        if not target.is_file():
            any_tampered = True
            entries.append({"file": rel, "expected": expected, "actual": None, "status": "tampered"})
            continue
        actual = sha256_file(target)
        ok = actual == expected
        if not ok:
            any_tampered = True
        entries.append({"file": rel, "expected": expected, "actual": actual, "status": "ok" if ok else "tampered"})
    return ("tampered" if any_tampered else "ok"), entries


def enriched_path() -> str:
    home = pathlib.Path.home()
    extras = [home / ".local" / "bin", home / ".opencode" / "bin", pathlib.Path("/opt/homebrew/bin"), pathlib.Path("/usr/local/bin")]
    cur = os.environ.get("PATH", "")
    parts = [str(p) for p in extras if p.is_dir()] + ([cur] if cur else [])
    return os.pathsep.join(parts)


def _is_interactive_stdin() -> bool:
    """Return True only for a real interactive terminal (rejects pipes, files, and Windows NUL/DEVNULL)."""
    try:
        if not sys.stdin.isatty():
            return False
        if os.name == "nt":
            import ctypes  # noqa: PLC0415
            import msvcrt  # noqa: PLC0415

            handle = msvcrt.get_osfhandle(sys.stdin.fileno())
            mode = ctypes.c_uint32()
            return bool(ctypes.windll.kernel32.GetConsoleMode(handle, ctypes.byref(mode)))
        return True
    except Exception:
        return False


def _require_human_tty(action: str) -> bool:
    """Client-agnostic human-presence guard: refuse verification bypasses or Gate 5 closure from non-TTY agent subprocesses."""
    if _is_interactive_stdin():
        return True
    print(json.dumps({
        "status": "error",
        "message": (
            f"Client-agnostic human-TTY guard: '{action}' cannot be invoked from a non-TTY agent subprocess "
            "(applies identically across Claude Code, Codex, and Antigravity). Run this command directly in a human terminal."
        ),
    }, indent=2))
    return False
