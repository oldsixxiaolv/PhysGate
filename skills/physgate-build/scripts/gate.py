#!/usr/bin/env python3
"""PhysGate zero-dependency stdlib engine: paper init, per-task isolation, multi-file test locking, packs, isolated staging, verbatim audit sealing, mutation replay, and comment stripping."""

from __future__ import annotations

import argparse
import ast
import csv
import datetime
import difflib
import hashlib
import importlib.util
import io
import json
import math
import os
import pathlib
import platform
import re
import secrets
import shlex
import shutil
import subprocess
import sys
import tempfile
import tokenize

VERSION = "0.10.1"
REL_LINK_RE = re.compile(r'(?:\]\(|src=["\'])(\.\.?/[^)"\'#\s]+)')
LEAKED_PATH_RE = re.compile(r"(?:^|[\s(`\"'])(?:/Users/[^\s`\"')]+|/home/[^\s`\"')]+|[A-Za-z]:\\Users\\[^\s`\"')]+)")
KEBAB_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
REQUIRED_PACK_KEYS = ("topic", "slug", "kind", "title", "summary", "keywords", "author")
BLIND_ALLOWED_RE = re.compile(r"(^|/)SPEC\.md$|(^|/)tests/(?:test_[^/]+\.py|conftest\.py)$")
EXAMINER_CODE_EXTS = {".py", ".f90", ".f95", ".f", ".for", ".c", ".cc", ".cpp", ".h", ".hpp", ".jl", ".rs", ".m"}
EXAMINER_DENIED_RE = re.compile(r"(^|/)\.physgate_local(/|$)|(^|/)DESIGN\.md$|(^|/)AUDIT_REPORT\.md$")
STAGE7_SECTION_RE = re.compile(r"^##\s+5\.\s+Stage\s+7\b.*?(?=^##\s+|\Z)", re.MULTILINE | re.DOTALL)
GATE5_CONFIRM_RE = re.compile(r"^\s*[-*]?\s*(?:\*\*)?Human-Confirmed:\s*YES\b", re.MULTILINE | re.IGNORECASE)
AUDIT_SEC13_END_RE = re.compile(r"^##\s+[45]\.\s+", re.MULTILINE)
GUARDRAIL_START = "<!-- PHYSGATE:START -->"
GUARDRAIL_END = "<!-- PHYSGATE:END -->"
GUARDRAIL_FILES = ("AGENTS.md", "CLAUDE.md", "GEMINI.md")


TOLERANCE_TIER_CEILINGS: dict[str, tuple[float, float]] = {
    "analytical": (1e-12, 1e-12),
    "quadrature": (1e-6, 1e-8),
    "pde": (1e-3, 1e-4),
    "validation": (1e-1, 1e-1),
}
PG5_TOKEN_RE = re.compile(r"\bPG5-[0-9A-F]{12}\b")
CODE_LINE_REF_RE = re.compile(r"`?([A-Za-z0-9_./-]+\.(?:py|f90|f95|c|cc|cpp|h|hpp|jl|rs|m)):(\d+)`?")
LIB_TABLE_HDR_RE = re.compile(
    r"^\|\s*Call\s*\|\s*`?file:line`?\s*\|\s*Axis[^|\n]*\|\s*Sign[^|\n]*\|\s*Boundary[^|\n]*\|\s*dtype[^|\n]*\|\s*NaN[^|\n]*\|$",
    re.MULTILINE | re.IGNORECASE,
)


def atomic_write_text(path: pathlib.Path, content: str) -> None:
    """Atomically write UTF-8 text via a sibling temporary file and os.replace."""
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
        target.write_text(existing + prefix + "\n".join(missing) + "\n", encoding="utf-8")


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


def _unquote_yaml_scalar(raw: str) -> str:
    s = raw.strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ('"', "'"):
        return s[1:-1]
    return s


def parse_keywords(raw: str) -> list[str]:
    s = raw.strip()
    if s.startswith("[") and s.endswith("]"):
        s = s[1:-1]
    items = [_unquote_yaml_scalar(part) for part in s.split(",")]
    return [i for i in items if i]


def parse_frontmatter(text: str) -> dict[str, object]:
    """Parse YAML frontmatter supporting quoted scalars (with colons), inline lists, and block '- item' lists."""
    if not text.startswith("---\n"):
        return {}
    end = text.find("\n---\n", 4)
    if end == -1:
        return {}
    meta: dict[str, object] = {}
    current_list_key: str | None = None
    for raw_line in text[4:end].splitlines():
        line = raw_line.rstrip()
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if current_list_key and re.match(r"^\s*-\s+", line):
            item = _unquote_yaml_scalar(re.sub(r"^\s*-\s+", "", line))
            if item:
                cast_list = meta.setdefault(current_list_key, [])
                if isinstance(cast_list, list):
                    cast_list.append(item)
            continue
        current_list_key = None
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_-]*)\s*:\s*(.*)$", line)
        if not m:
            return {}
        key, val = m.group(1).strip(), m.group(2).strip()
        if val == "":
            meta[key] = []
            current_list_key = key
        elif key == "keywords" or (val.startswith("[") and val.endswith("]")):
            meta[key] = parse_keywords(val)
        else:
            meta[key] = _unquote_yaml_scalar(val)
    return meta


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


PACK_CHECK_BLOCK_RE = re.compile(r"```python\s+physgate-pack-check\s*\n(.*?)```", re.DOTALL)
PACK_CHECK_ALLOWED_IMPORTS = frozenset({"math", "numpy", "io", "tokenize", "cmath", "fractions", "decimal", "statistics"})
PACK_CHECK_FORBIDDEN_CALLS = frozenset({
    "open", "open_code", "FileIO", "exec", "eval", "compile", "__import__", "getattr", "setattr", "delattr",
    "globals", "locals", "vars", "breakpoint", "input",
    "load_library", "fromfile", "tofile", "save", "savez", "savez_compressed", "load", "loadtxt", "savetxt", "genfromtxt", "memmap",
})
PACK_CHECK_FORBIDDEN_ATTRS = frozenset({"FileIO", "open", "open_code", "ctypeslib", "ctypes", "load_library", "fromfile", "tofile", "save", "savez", "savez_compressed", "load", "loadtxt", "savetxt", "genfromtxt", "memmap"})


def _audit_pack_check_ast(code: str) -> str | None:
    """Strict AST safety check for embedded pack self-check blocks before sandboxed execution."""
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return f"SyntaxError: {exc.msg}"
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root_mod = alias.name.split(".")[0]
                if root_mod not in PACK_CHECK_ALLOWED_IMPORTS:
                    return f"disallowed import '{alias.name}' (allowed: {sorted(PACK_CHECK_ALLOWED_IMPORTS)})"
        elif isinstance(node, ast.ImportFrom):
            root_mod = (node.module or "").split(".")[0]
            if root_mod not in PACK_CHECK_ALLOWED_IMPORTS:
                return f"disallowed from-import '{node.module}' (allowed: {sorted(PACK_CHECK_ALLOWED_IMPORTS)})"
        elif isinstance(node, ast.Call):
            fn = node.func
            cname = fn.id if isinstance(fn, ast.Name) else (fn.attr if isinstance(fn, ast.Attribute) else "")
            if cname in PACK_CHECK_FORBIDDEN_CALLS:
                return f"disallowed call '{cname}()' in pack self-check"
        elif isinstance(node, ast.Attribute):
            if (node.attr.startswith("__") and node.attr.endswith("__")) or node.attr in PACK_CHECK_FORBIDDEN_ATTRS:
                return f"disallowed attribute '{node.attr}' in pack self-check"
    return None


def _run_pack_check_sandboxed(code: str) -> tuple[subprocess.CompletedProcess[str] | None, str]:
    """Run an AST-audited pack physics check strictly inside a network-denied read-only OS sandbox (NEVER falls through to unsandboxed execution)."""
    path_env = enriched_path()
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    sbx_bin = shutil.which("sandbox-exec", path=path_env)
    bwrap_bin = shutil.which("bwrap", path=path_env)
    td = pathlib.Path(os.path.realpath(tempfile.mkdtemp(prefix="physgate_packchk_")))
    try:
        sb_tmp = td / ".tmp"
        sb_tmp.mkdir(parents=True, exist_ok=True)
        if bwrap_bin:
            argv = [
                bwrap_bin, "--unshare-all", "--die-with-parent", "--new-session",
                "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/tmp",
                "--ro-bind", "/usr", "/usr", "--ro-bind", "/bin", "/bin",
                "--ro-bind", "/lib", "/lib", "--ro-bind-try", "/lib64", "/lib64",
            ]
            for py_root in sorted({os.path.realpath(sys.prefix), os.path.realpath(sys.base_prefix)}):
                if py_root and not py_root.startswith(("/usr", "/bin", "/lib")) and pathlib.Path(py_root).is_dir():
                    argv.extend(["--ro-bind", py_root, py_root])
            argv.extend(["--chdir", "/tmp", sys.executable, "-c", code])
            r = subprocess.run(argv, env=env, capture_output=True, text=True, timeout=15.0)
            if r.returncode == 0 or "bwrap:" not in r.stderr:
                return r, "bwrap"
        if sbx_bin:
            prof = _build_macos_deny_default_sbpl(td / "_no_project", td, sb_tmp, allow_network=False)
            r = subprocess.run(
                [sbx_bin, "-p", prof, sys.executable, "-c", code],
                cwd=td,
                env=dict(env, TMPDIR=str(sb_tmp)),
                capture_output=True,
                text=True,
                timeout=15.0,
            )
            return r, "sandbox-exec"
        # Refuse unsandboxed execution when no OS sandbox (bwrap/sandbox-exec) is present (e.g., native Windows without container)
        return None, "ast_only_no_os_sandbox"
    finally:
        shutil.rmtree(td, ignore_errors=True)


def validate_pack(pack: pathlib.Path) -> list[str]:
    errs: list[str] = []
    text = pack.read_text(encoding="utf-8")
    meta = parse_frontmatter(text)
    if not meta:
        return [f"{pack}: missing YAML frontmatter"]
    for key in REQUIRED_PACK_KEYS:
        val = meta.get(key)
        if not val or (key == "keywords" and not isinstance(val, list)):
            errs.append(f"{pack}: missing or invalid frontmatter key '{key}'")
    folder = pack.parent.name
    if not KEBAB_RE.match(folder):
        errs.append(f"{pack}: parent folder '{folder}' must be lowercase kebab-case")
    if meta.get("topic") and meta["topic"] != folder:
        errs.append(f"{pack}: frontmatter topic '{meta['topic']}' != parent folder '{folder}'")
    kind = str(meta.get("kind") or "")
    if kind not in ("constraint-pack", "utility"):
        errs.append(f"{pack}: kind must be 'constraint-pack' or 'utility'")
    else:
        req_nums = (1, 2, 3, 4, 5) if kind == "constraint-pack" else (1, 2)
        semantic_section_re = {
            1: re.compile(r"scope|failure|bug|regime", re.IGNORECASE),
            2: re.compile(r"socratic|design|checklist", re.IGNORECASE),
            3: re.compile(r"condition|spec|build|test", re.IGNORECASE),
            4: re.compile(r"audit|mutation|tricky|examiner|adversarial", re.IGNORECASE),
            5: re.compile(r"gotcha|library|discretization|numerical|stage\s*7|gate\s*5", re.IGNORECASE),
        }
        for num in req_nums:
            m_sec = re.search(rf"^##\s+{num}\.\s+(\S.*)$", text, re.MULTILINE)
            if not m_sec:
                errs.append(f"{pack}: missing required section heading '## {num}. <Title>'")
            elif kind == "constraint-pack" and not semantic_section_re[num].search(m_sec.group(1)):
                errs.append(
                    f"{pack}: section '## {num}. {m_sec.group(1).strip()}' does not match required constraint-pack stage topic"
                )
    if rels := REL_LINK_RE.findall(text):
        errs.append(f"{pack}: non-portable relative links found: {rels}")
    if leaked := LEAKED_PATH_RE.findall(text):
        errs.append(f"{pack}: personal/local absolute paths found: {leaked}")
    # Execute AST-audited, sandboxed physics self-check blocks (mandatory for constraint-pack; executed whenever present)
    check_blocks = PACK_CHECK_BLOCK_RE.findall(text)
    if kind == "constraint-pack" and not check_blocks:
        errs.append(f"{pack}: constraint-pack missing executable '```python physgate-pack-check' physics equation self-check block")
    for idx, code in enumerate(check_blocks, start=1):
        ast_err = _audit_pack_check_ast(code)
        if ast_err:
            errs.append(f"{pack}: executable equation self-check #{idx} rejected by AST safety allowlist ({ast_err})")
            continue
        try:
            r_chk, chk_mode = _run_pack_check_sandboxed(code)
            if r_chk is None:
                errs.append(f"{pack}: fail-closed — no OS sandbox (bwrap/sandbox-exec) available to execute equation self-check #{idx} ({chk_mode})")
            elif r_chk.returncode != 0:
                detail = (r_chk.stderr or r_chk.stdout).strip().splitlines()
                msg = detail[-1] if detail else f"exit code {r_chk.returncode}"
                errs.append(f"{pack}: executable equation self-check #{idx} failed ({msg})")
        except subprocess.TimeoutExpired:
            errs.append(f"{pack}: executable equation self-check #{idx} timed out (>15s)")
    return errs


def paper_config_path(project: pathlib.Path) -> pathlib.Path:
    return project / ".physgate_local" / "paper.json"


def load_paper_config(project: pathlib.Path) -> dict[str, object]:
    p = paper_config_path(project)
    if not p.is_file():
        return {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except Exception as exc:
        raise ValueError(f"Corrupt paper.json at {p}: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"Corrupt paper.json at {p}: expected JSON object, got {type(data).__name__}")
    return data


def save_paper_config(project: pathlib.Path, cfg: dict[str, object]) -> None:
    atomic_write_text(paper_config_path(project), json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")


def guardrail_block(lang: str, mode: str) -> str:
    return "\n".join([
        GUARDRAIL_START,
        "## PhysGate Paper Workspace Guardrails",
        "",
        "- **Quiet Focus**: Do **NOT** auto-trigger non-`physgate-*` skills; invoke them only when explicitly named by the researcher.",
        "- **Task Isolation**: Scope each task to `physgate/<task-slug>/` with its own `.physgate_local/tasks/<task-slug>/` lockfile; never alter the paper's `src/`/`data/` layout or carry assumptions/units across tasks.",
        f"- **Defaults**: Language=`{lang}` | Mode=`{mode}` (`.physgate_local/paper.json`; `confidential` enables Confidential Mode for all tasks).",
        GUARDRAIL_END,
    ])


def upsert_guardrail(path: pathlib.Path, block: str) -> str:
    if path.is_file():
        text = path.read_text(encoding="utf-8")
        block_re = re.compile(re.escape(GUARDRAIL_START) + r".*?" + re.escape(GUARDRAIL_END), re.DOTALL)
        had_marker = (GUARDRAIL_START in text) or (GUARDRAIL_END in text)
        cleaned = block_re.sub("", text)
        if GUARDRAIL_START in cleaned:
            cleaned = cleaned[: cleaned.find(GUARDRAIL_START)]
        cleaned = cleaned.replace(GUARDRAIL_END, "").rstrip()
        sep = "\n\n" if cleaned else ""
        atomic_write_text(path, cleaned + sep + block + "\n")
        return "updated" if had_marker else "appended"
    atomic_write_text(path, block + "\n")
    return "created"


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


def verify_spec_file(project: pathlib.Path, spec_path: pathlib.Path) -> tuple[str, list[dict[str, object]]]:
    """Verify line-paired Locked Test Suite + SHA-256 digests in SPEC.md. Returns (status, entries) in {'missing', 'invalid', 'ok', 'mismatch'}."""
    if not spec_path.is_file():
        return "missing", []
    text = spec_path.read_text(encoding="utf-8")
    pair_re = re.compile(
        r"(?:\*\*)?Locked Test Suite(?:\*\*)?:\s*`?([^\s`\n|]+)`?[^\n]*?(?:\*\*)?SHA-256(?:\*\*)?:\s*`?([0-9a-fA-F]{64})`?",
    )
    pairs = pair_re.findall(text)
    if not pairs:
        return "invalid", []
    entries: list[dict[str, object]] = []
    any_bad = False
    for raw_suite, expected_hex in pairs:
        expected = expected_hex.lower()
        try:
            target, rel = check_safe_regular_file(project, raw_suite)
        except Exception as exc:
            any_bad = True
            entries.append({"file": raw_suite, "expected": expected, "actual": None, "status": "error", "message": str(exc)})
            continue
        actual = sha256_file(target)
        ok = actual == expected
        if not ok:
            any_bad = True
        entries.append({"file": rel, "expected": expected, "actual": actual, "status": "ok" if ok else "mismatch"})
    # Mechanically enforce V&V classification tags (Code-Verif / Soln-Verif / Validation) on PC-* rows in SPEC.md
    pc_rows = [ln for ln in text.splitlines() if re.match(r"^\|\s*`?PC-\d+", ln.strip())]
    for pc_ln in pc_rows:
        if not re.search(r"\b(?:Code-Verif|Soln-Verif|Validation)\b", pc_ln):
            any_bad = True
            entries.append({"file": str(spec_path.name), "expected": "Code-Verif|Soln-Verif|Validation", "actual": pc_ln.strip()[:80], "status": "error", "message": "PC row missing V&V class tag"})
    return ("mismatch" if any_bad else "ok"), entries


def gate5_challenge_path(project: pathlib.Path, slug: str) -> pathlib.Path:
    if slug:
        return project / ".physgate_local" / "tasks" / slug / "gate5_challenge.txt"
    return project / ".physgate_local" / "gate5_challenge.txt"


def validate_stage7_tables(project: pathlib.Path, stage7_text: str) -> list[str]:
    """Validate that ## 5. Stage 7 contains a real Equation-to-file:line table (existing files/lines + non-comment semantic token match) and a full 7-column Library Behavior Table with no bare 'default' or TBD/待核."""
    errs: list[str] = []
    eq_rows = [ln for ln in stage7_text.splitlines() if ln.strip().startswith("|") and CODE_LINE_REF_RE.search(ln)]
    if not eq_rows:
        errs.append("Missing Equation-to-file:line table row with concrete '<source>.<ext>:<line>' reference")
    else:
        for ln in eq_rows:
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            # Extract concrete code tokens strictly from the code-bearing column (Call cell for 7-col library table; Expr cell for equation map)
            if len(cells) >= 7:
                code_cell = cells[0]
            elif len(cells) >= 3:
                code_cell = cells[2]
            else:
                code_cell = " ".join(c for c in cells if not CODE_LINE_REF_RE.search(c))
            bt_spans = re.findall(r"`([^`]+)`", code_cell)
            id_src = " ".join(bt_spans) if bt_spans else code_cell
            id_tokens = [
                tok for tok in re.findall(r"[A-Za-z_][A-Za-z0-9_]{1,}", id_src)
                if tok.lower() not in {"np", "math", "scipy", "python", "float", "float64", "complex128", "dtype", "int"}
            ]
            op_tokens = [op for op in ("**", "==", "<=", ">=", "//", "*", "+", "-", "/") if op in code_cell]
            num_tokens = list(dict.fromkeys(
                n for seg in re.findall(r"`([^`]+)`", code_cell)
                for n in re.findall(r"(?<![A-Za-z0-9_.])\d+(?:\.\d+)?(?:[eE][+-]?\d+)?(?![A-Za-z0-9_])", seg)
            ))
            range_ref_re = re.compile(r"([A-Za-z0-9_./-]+\.(?:py|f90|f95|f|c|cc|cpp|cxx|h|hpp|jl|m|rs)):(\d+(?:-\d+)?(?:,\d+(?:-\d+)?)*)")
            for rel_file, spec_str in range_ref_re.findall(ln):
                target = (project / rel_file).resolve()
                if not (target.is_file() and target.is_relative_to(project)):
                    errs.append(f"Cited source file missing inside project: {rel_file}")
                else:
                    raw_src = target.read_text(encoding="utf-8")
                    stripped_src = strip_python_comments_and_docstrings(raw_src) if target.suffix.lower() == ".py" else strip_generic_comments(raw_src, target.suffix)
                    src_lines = stripped_src.splitlines()
                    n_lines = len(src_lines)
                    win_parts: list[str] = []
                    bad_range = False
                    for chunk in spec_str.split(","):
                        if "-" in chunk:
                            s_s, e_s = chunk.split("-", 1)
                            line_no, line_end = int(s_s), int(e_s)
                        else:
                            line_no = line_end = int(chunk)
                        if not (1 <= line_no <= n_lines) or not (line_no <= line_end <= n_lines):
                            errs.append(f"Cited line out of range: {rel_file}:{chunk} (max {n_lines})")
                            bad_range = True
                            break
                        cited = "\n".join(src_lines[line_no - 1 : line_end]).strip()
                        if not cited:
                            errs.append(f"Cited line is blank or a comment/docstring (must point to executable code): {rel_file}:{line_no}")
                            bad_range = True
                            break
                        win_parts.append("\n".join(src_lines[max(0, line_no - 2) : min(n_lines, line_end + 1)]))
                    if bad_range:
                        continue
                    window = "\n".join(win_parts)
                    if id_tokens:
                        win_ids = set(re.findall(r"[A-Za-z_][A-Za-z0-9_]{1,}", window))
                        uniq_ids = list(dict.fromkeys(id_tokens))
                        matched_ids = [tok for tok in uniq_ids if tok in win_ids]
                        # Enforce >= 75% executable token identity across BOTH equation map rows and 7-column library call rows!
                        min_ratio = 0.75
                        if not matched_ids or (len(matched_ids) / len(uniq_ids)) < min_ratio:
                            errs.append(f"Semantic citation mismatch at {rel_file}:{spec_str}: only {len(matched_ids)}/{len(uniq_ids)} executable tokens {uniq_ids[:6]} found in stripped source window")
                    elif op_tokens:
                        if not any(op in window for op in op_tokens):
                            errs.append(f"Semantic operator mismatch at {rel_file}:{spec_str}: none of {op_tokens[:3]} found near cited line")
                    if num_tokens:
                        win_nums = set(re.findall(r"(?<![A-Za-z0-9_.])\d+(?:\.\d+)?(?:[eE][+-]?\d+)?(?![A-Za-z0-9_])", window))
                        missing_n = [n for n in num_tokens if n not in win_nums]
                        if missing_n:
                            errs.append(f"Semantic numeric literal mismatch at {rel_file}:{spec_str}: {missing_n} not found near cited line")
    m_hdr = LIB_TABLE_HDR_RE.search(stage7_text)
    if not m_hdr:
        errs.append("Missing full 7-column Library Behavior Table header (Call | file:line | Axis | Sign | Boundary | dtype | NaN)")
    else:
        after = stage7_text[m_hdr.end() :].splitlines()
        tlines = [ln.strip() for ln in after if ln.strip().startswith("|")]
        has_sep = len(tlines) >= 1 and bool(re.match(r"^\|(\s*:?-+:?\s*\|){7}$", tlines[0]))
        has_data = len(tlines) >= 2 and tlines[1].count("|") >= 8 and bool(CODE_LINE_REF_RE.search(tlines[1]))
        if not (has_sep and has_data):
            errs.append("Library Behavior Table missing separator or populated 7-column data row with file:line")
        for row in tlines[1:]:
            cells = [c.strip().strip("`").lower() for c in row.strip("|").split("|")]
            if any(c in ("default", "defaults", "tbd", "todo", "待核") for c in cells):
                errs.append(f"Library Behavior Table contains forbidden placeholder cell: {row}")
    if re.search(r"\b(?:TBD|TODO)\b|待核", stage7_text):
        errs.append("Stage 7 tables contain unverified placeholder (TBD/TODO/待核)")
    return errs


def gate5_confirmed(audit_text: str, required_challenge: str = "", require_pg5_token: bool = True) -> tuple[bool, bool]:
    """Return (has_stage7_heading, confirmed_inside_stage7_only). Requires exact challenge nonce when local challenge exists, or PG5- token."""
    m = STAGE7_SECTION_RE.search(audit_text)
    if not m:
        return False, False
    sec = m.group(0)
    if not GATE5_CONFIRM_RE.search(sec):
        return True, False
    if required_challenge:
        return True, (required_challenge in sec)
    if require_pg5_token:
        return True, bool(PG5_TOKEN_RE.search(sec))
    return True, True


def extract_audit_sections13(text: str) -> str:
    """Return verbatim AUDIT_REPORT.md prefix covering header and Sections 1-3 (up to '## 4.' or '## 5.')."""
    m = AUDIT_SEC13_END_RE.search(text)
    chunk = text[: m.start()] if m else text
    return chunk.rstrip() + "\n"


SEALED_SOLVER_RE = re.compile(r"`([A-Za-z0-9_./-]+\.(?:py|f90|f95|c|cc|cpp|h|hpp|jl|rs|m))`\s*\(([0-9a-fA-F]{64})\)")
CLOSURE_DIGEST_RE = re.compile(r"Closure-Digest:\s*(PG5SHA256-[0-9A-Fa-f]{64})\b")
DISTINCT_EXAMINER_CLI_ALLOWLIST = frozenset({"codex", "claude", "gemini", "opencode", "grok", "deepseek", "qwen", "ollama", "aider", "llm"})


def _log_bypass_override(project: pathlib.Path, command: str, flag: str, detail: str = "") -> None:
    """Append an explicit tamper-visible audit record whenever a bypass/escape flag is invoked (fails loud on I/O error)."""
    log_p = project / ".physgate_local" / "audit_overrides.jsonl"
    log_p.parent.mkdir(parents=True, exist_ok=True)
    with log_p.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"event": "bypass_flag", "command": command, "flag": flag, "detail": detail}) + "\n")


def extract_stage7_body(audit_text: str) -> str:
    """Extract canonical ## 5. Stage 7 body excluding trailing Sealed-Solvers and Human-Confirmed closure lines."""
    m = STAGE7_SECTION_RE.search(audit_text)
    if not m:
        return ""
    kept: list[str] = []
    for ln in m.group(0).splitlines():
        s = ln.strip()
        if s.startswith("- **Sealed-Solvers**:") or GATE5_CONFIRM_RE.search(s):
            continue
        kept.append(ln.rstrip())
    return "\n".join(kept).rstrip() + "\n"


def compute_closure_digest(
    test_pairs: list[tuple[str, str]],
    solver_pairs: list[tuple[str, str]],
    spec_sha: str,
    sec13_sha: str,
    sec5_sha: str = "",
) -> str:
    """Full 256-bit (64-hex) SHA-256 Stage 7 closure digest binding ALL locked tests + SPEC.md + ALL sealed solvers + Sections 1-3 + Section 5."""
    norm_tests = ",".join(f"{k}:{v.lower()}" for k, v in sorted(test_pairs))
    norm_solvers = ",".join(f"{k}:{v.lower()}" for k, v in sorted(solver_pairs))
    payload = f"{norm_tests}|{spec_sha.lower()}|{norm_solvers}|{sec13_sha.lower()}|{sec5_sha.lower()}"
    return f"PG5SHA256-{sha256_bytes(payload.encode('utf-8')).lower()}"


def closed_solvers_path(project: pathlib.Path, slug: str) -> pathlib.Path:
    if slug:
        return project / ".physgate_local" / "tasks" / slug / "closed_solvers.sha256"
    return project / ".physgate_local" / "closed_solvers.sha256"


def task_progress(project: pathlib.Path, slug: str, active_task: str) -> dict[str, object]:
    tdir = project / "physgate" / slug
    lockfile = project / ".physgate_local" / "tasks" / slug / "test_physics.sha256"
    spec_path = tdir / "SPEC.md"
    has_design = (tdir / "DESIGN.md").is_file()
    has_spec = spec_path.is_file()
    lock_status, _ = verify_lockfile(project, lockfile)
    spec_lock_status = "missing"
    if lock_status == "missing" and has_spec:
        spec_lock_status, _ = verify_spec_file(project, spec_path)
    has_local_lock = lock_status == "ok"
    has_spec_lock = lock_status == "missing" and spec_lock_status == "ok"
    is_tampered = lock_status in ("tampered", "invalid") or (lock_status == "missing" and spec_lock_status == "mismatch")
    audit_path = tdir / "AUDIT_REPORT.md"
    has_audit = audit_path.is_file()
    audit_text = audit_path.read_text(encoding="utf-8", errors="ignore") if has_audit else ""
    ch_path = gate5_challenge_path(project, slug)
    seal_path = audit_seal_path(project, slug)
    seal_tampered = False
    if has_audit and seal_path.is_file():
        exp_seal = seal_path.read_text(encoding="utf-8").strip().split()[0]
        act_seal = sha256_bytes(extract_audit_sections13(audit_text).encode("utf-8"))
        if act_seal != exp_seal:
            seal_tampered = True
    solver_seal = closed_solvers_path(project, slug)
    solver_tampered = False
    if solver_seal.is_file():
        s_st, _ = verify_lockfile(project, solver_seal)
        if s_st != "ok":
            solver_tampered = True
    is_tampered = is_tampered or seal_tampered or solver_tampered

    if has_local_lock:
        # Local workspace with active lockfile MUST have an issued (active or consumed-hash) Gate 5 challenge matching ## 5. Stage 7!
        ch_sha_path = ch_path.with_suffix(".sha256")
        if ch_sha_path.is_file():
            exp_ch_sha = ch_sha_path.read_text(encoding="utf-8").strip().split()[0].lower()
            has_stage7_hdr, has_gate5 = gate5_confirmed(audit_text, required_challenge="", require_pg5_token=True)
            if has_gate5:
                m_s7_loc = STAGE7_SECTION_RE.search(audit_text)
                toks_found = re.findall(r"\bPG5-[0-9A-Fa-f]{12}\b", m_s7_loc.group(0)) if m_s7_loc else []
                if not any(sha256_bytes(t.encode("utf-8")).lower() == exp_ch_sha for t in toks_found):
                    has_gate5 = False
                elif m_s7_loc:
                    sec7_loc = m_s7_loc.group(0)
                    m_cd_loc = CLOSURE_DIGEST_RE.search(sec7_loc)
                    sealed_loc = SEALED_SOLVER_RE.findall(sec7_loc)
                    if m_cd_loc and sealed_loc:
                        _, l_entries_loc = verify_lockfile(project, lockfile)
                        t_pairs_loc = [(str(e["file"]), str(e["actual"])) for e in l_entries_loc if e.get("actual")]
                        s_pairs_loc = [(p_rel, p_sha.lower()) for p_rel, p_sha in sealed_loc]
                        spec_sha_loc = sha256_file(spec_path) if spec_path.is_file() else ""
                        sec13_sha_loc = sha256_bytes(extract_audit_sections13(audit_text).encode("utf-8"))
                        sec5_sha_loc = sha256_bytes(extract_stage7_body(audit_text).encode("utf-8"))
                        exp_cd_loc = compute_closure_digest(t_pairs_loc, s_pairs_loc, spec_sha_loc, sec13_sha_loc, sec5_sha_loc)
                        if m_cd_loc.group(1) != exp_cd_loc:
                            is_tampered = True
                            has_gate5 = False
                    else:
                        has_gate5 = False
        elif ch_path.is_file():
            req_ch = ch_path.read_text(encoding="utf-8").strip()
            has_stage7_hdr, has_gate5 = gate5_confirmed(audit_text, required_challenge=req_ch, require_pg5_token=True)
        else:
            has_stage7_hdr = bool(STAGE7_SECTION_RE.search(audit_text))
            has_gate5 = False
    else:
        # Fresh clone without .physgate_local/: require SPEC.md SHA-256 + verified committed Sealed-Solvers 64-hex hashes
        # + live-recomputed cryptographic Closure-Digest over (test_sha | solver_shas | audit_sec13_sha)!
        # Random/pasted PG5-DEADBEEF0001 tokens without valid cryptographic binding are REJECTED.
        has_stage7_hdr, has_gate5 = gate5_confirmed(audit_text, required_challenge="", require_pg5_token=True)
        if has_gate5:
            m_s7_fc = STAGE7_SECTION_RE.search(audit_text)
            if not (m_s7_fc and has_spec_lock):
                has_gate5 = False
            else:
                sec7_fc = m_s7_fc.group(0)
                _, spec_entries = verify_spec_file(project, spec_path)
                test_pairs_fc = [(str(e["file"]), str(e["actual"])) for e in spec_entries if e.get("actual")]
                spec_sha_fc = sha256_file(spec_path) if spec_path.is_file() else ""
                sealed_pairs = SEALED_SOLVER_RE.findall(sec7_fc)
                m_cd = CLOSURE_DIGEST_RE.search(sec7_fc)
                if not (test_pairs_fc and spec_sha_fc and sealed_pairs and m_cd):
                    has_gate5 = False
                else:
                    # Verify every committed solver SHA-256 against actual file bytes on disk!
                    verified_pairs: list[tuple[str, str]] = []
                    for s_rel, exp_s_sha in sealed_pairs:
                        try:
                            s_src, norm_s = check_safe_regular_file(project, s_rel)
                            act_s_sha = sha256_file(s_src)
                        except Exception:
                            solver_tampered = True
                            break
                        if act_s_sha != exp_s_sha.lower():
                            solver_tampered = True
                            break
                        verified_pairs.append((norm_s, act_s_sha))
                    if solver_tampered:
                        is_tampered = True
                        has_gate5 = False
                    else:
                        sec13_sha_fc = sha256_bytes(extract_audit_sections13(audit_text).encode("utf-8"))
                        sec5_sha_fc = sha256_bytes(extract_stage7_body(audit_text).encode("utf-8"))
                        expected_cd = compute_closure_digest(test_pairs_fc, verified_pairs, spec_sha_fc, sec13_sha_fc, sec5_sha_fc)
                        if m_cd.group(1) != expected_cd:
                            has_gate5 = False

    # Re-verify real Equation-to-file:line + 7-column Library tables inside ## 5. Stage 7 before ever reporting Closed!
    if has_gate5:
        m_s7 = STAGE7_SECTION_RE.search(audit_text)
        if not m_s7 or validate_stage7_tables(project, m_s7.group(0)):
            has_gate5 = False

    has_valid_seal = has_audit and seal_path.is_file() and not seal_tampered
    if is_tampered:
        stage, label = "tampered", "Tampered ❌ (Re-verify)"
    elif has_gate5 and has_local_lock:
        stage, label = "closed", "Closed (Gate 5 ✓)"
    elif has_gate5 and has_spec_lock:
        stage, label = "closed_spec_verified", "Closed (SPEC SHA-256 ✓)"
    elif has_gate5 and not (has_local_lock or has_spec_lock):
        stage, label = "unlocked", "Unlocked ⚠️ (Lock Missing)"
    elif has_audit and has_local_lock and not has_valid_seal:
        stage, label = "audit_unsealed", "Unsealed Audit ⚠️ (Run audit-import)"
    elif has_stage7_hdr:
        stage, label = "awaiting_gate5", "Awaiting Gate 5 Sign-Off"
    elif has_audit and has_valid_seal:
        stage, label = "audited", "Audited (Sealed Stage 5-6)"
    elif has_audit:
        stage, label = "audit_unsealed", "Unsealed Audit ⚠️ (No Local Seal)"
    elif has_spec and (has_local_lock or has_spec_lock):
        stage, label = "locked", "Tests Locked (Stage 3b-4)"
    elif has_design:
        stage, label = "designed", "Designed (Stage 2)"
    else:
        stage, label = "empty", "Empty (New)"

    return {
        "slug": slug,
        "active": slug == active_task,
        "stage": stage,
        "label": label,
        "path": f"physgate/{slug}",
        "files": {
            "design": has_design,
            "spec": has_spec,
            "lock": has_local_lock or has_spec_lock,
            "lock_status": lock_status if lock_status != "missing" else (f"spec_{spec_lock_status}" if spec_lock_status in ("ok", "mismatch") else "missing"),
            "audit": has_audit,
            "gate5": has_gate5,
        },
    }


def resolve_task_slug(
    project: pathlib.Path,
    task_arg: str,
    test_rel: str | None = None,
    for_verify: bool = False,
) -> tuple[str, str | None]:
    path_slug = ""
    if test_rel:
        parts = pathlib.PurePosixPath(test_rel).parts
        if len(parts) >= 3 and parts[0] == "physgate" and KEBAB_RE.match(parts[1]):
            path_slug = parts[1]

    if task_arg:
        if not KEBAB_RE.match(task_arg):
            return "", f"Invalid task slug '{task_arg}': must be lowercase kebab-case"
        if path_slug and path_slug != task_arg:
            return "", f"Cross-task mismatch: --task '{task_arg}' cannot lock file under 'physgate/{path_slug}/'"
        if not for_verify and not (project / "physgate" / task_arg).is_dir():
            return "", f"Task directory missing: physgate/{task_arg} (run 'gate.py task new {task_arg}' first)"
        return task_arg, None

    if path_slug:
        return path_slug, None

    cfg = load_paper_config(project)
    active = str(cfg.get("active_task") or "").strip()
    if active and KEBAB_RE.match(active) and (project / "physgate" / active).is_dir():
        return active, None
    return "", None


def lockfile_for(project: pathlib.Path, slug: str) -> pathlib.Path:
    if slug:
        return project / ".physgate_local" / "tasks" / slug / "test_physics.sha256"
    return project / ".physgate_local" / "test_physics.sha256"


def audit_seal_path(project: pathlib.Path, slug: str) -> pathlib.Path:
    if slug:
        return project / ".physgate_local" / "tasks" / slug / "audit_sections13.sha256"
    return project / ".physgate_local" / "audit_sections13.sha256"


def sbpl_escape(path_str: str) -> str:
    if any(ch in path_str for ch in ("\x00", "\n", "\r")):
        raise ValueError(f"Unsupported control character in sandbox path: {path_str!r}")
    return path_str.replace("\\", "\\\\").replace('"', '\\"')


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


def cmd_init(args: argparse.Namespace) -> int:
    project = pathlib.Path(args.project).resolve()
    ensure_git_ignore(project, always_write=True)
    for rel in ("physgate", ".physgate_local/domain_packs", ".physgate_local/holdout", ".physgate_local/tasks"):
        (project / rel).mkdir(parents=True, exist_ok=True)
    cfg = load_paper_config(project)
    active = str(cfg.get("active_task") or "")
    if active and not (project / "physgate" / active).is_dir():
        active = ""
    if args.task:
        if not KEBAB_RE.match(args.task):
            print(json.dumps({"status": "error", "message": f"Invalid task slug '{args.task}': must be lowercase kebab-case"}))
            return 1
        tdir = project / "physgate" / args.task
        existed = tdir.is_dir()
        (tdir / "tests").mkdir(parents=True, exist_ok=True)
        ldir = project / ".physgate_local" / "tasks" / args.task
        ldir.mkdir(parents=True, exist_ok=True)
        if not existed:
            for stale_name in ("test_physics.sha256", "audit_sections13.sha256"):
                stale = ldir / stale_name
                if stale.exists():
                    stale.unlink()
        active = args.task
    cfg.update({
        "version": VERSION,
        "initialized": True,
        "language": args.lang,
        "experience": args.level,
        "mode": args.mode,
        "active_task": active,
    })
    save_paper_config(project, cfg)
    block = guardrail_block(args.lang, args.mode)
    guardrails = {name: upsert_guardrail(project / name, block) for name in GUARDRAIL_FILES}
    print(json.dumps({
        "status": "initialized",
        "project": str(project),
        "paper": cfg,
        "guardrails": guardrails,
    }, indent=2, ensure_ascii=False))
    return 0


def cmd_task(args: argparse.Namespace) -> int:
    project = pathlib.Path(args.project).resolve()
    cfg = load_paper_config(project)
    raw_active = str(cfg.get("active_task") or "").strip()
    tasks_root = project / "physgate"
    active = raw_active if (raw_active and (tasks_root / raw_active).is_dir()) else ""
    dangling = raw_active if (raw_active and not active) else None

    if args.action == "list":
        items = []
        if tasks_root.is_dir():
            for d in sorted(p for p in tasks_root.iterdir() if p.is_dir() and KEBAB_RE.match(p.name)):
                items.append(task_progress(project, d.name, active))
        out: dict[str, object] = {
            "initialized": bool(cfg.get("initialized")),
            "paper": cfg,
            "active_task": active or None,
            "tasks": items,
        }
        if dangling:
            out["dangling_active_task"] = dangling
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return 0

    slug = (args.slug or "").strip()
    if not slug or not KEBAB_RE.match(slug):
        print(json.dumps({"status": "error", "message": f"Invalid or missing task slug '{slug}': must be lowercase kebab-case"}))
        return 1

    tdir = tasks_root / slug
    if args.action == "new":
        existed = tdir.is_dir()
        ensure_git_ignore(project, always_write=True)
        (tdir / "tests").mkdir(parents=True, exist_ok=True)
        ldir = project / ".physgate_local" / "tasks" / slug
        ldir.mkdir(parents=True, exist_ok=True)
        if not existed:
            for stale_name in ("test_physics.sha256", "audit_sections13.sha256"):
                stale = ldir / stale_name
                if stale.exists():
                    stale.unlink()
        cfg.setdefault("version", VERSION)
        cfg.setdefault("initialized", False)
        cfg.setdefault("language", "en")
        cfg.setdefault("experience", "experienced")
        cfg.setdefault("mode", "open")
        cfg["active_task"] = slug
        save_paper_config(project, cfg)
        print(json.dumps({
            "status": "exists" if existed else "created",
            "task": task_progress(project, slug, slug),
        }, indent=2, ensure_ascii=False))
        return 0

    if not tdir.is_dir():
        print(json.dumps({"status": "error", "message": f"Task not found: physgate/{slug}"}))
        return 1
    cfg["active_task"] = slug
    save_paper_config(project, cfg)
    print(json.dumps({
        "status": "active",
        "task": task_progress(project, slug, slug),
    }, indent=2, ensure_ascii=False))
    return 0


def _is_python_stub_only(source: str) -> bool:
    """AST-verified check that a Python file contains ONLY imports, docstrings, pass/..., and NotImplementedError stubs."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return False
    has_not_impl = False

    def _is_stub_stmt(stmt: ast.stmt) -> bool:
        nonlocal has_not_impl
        if isinstance(stmt, ast.Pass):
            return True
        if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant) and (stmt.value.value is Ellipsis or isinstance(stmt.value.value, str)):
            return True
        if isinstance(stmt, ast.Raise) and stmt.exc is not None:
            exc = stmt.exc
            if isinstance(exc, ast.Name) and exc.id == "NotImplementedError":
                has_not_impl = True
                return True
            if isinstance(exc, ast.Call) and isinstance(exc.func, ast.Name) and exc.func.id == "NotImplementedError":
                has_not_impl = True
                return True
        return False

    def _simple_defaults(fn_args: ast.arguments) -> bool:
        for d in [*fn_args.defaults, *(x for x in fn_args.kw_defaults if x is not None)]:
            if not isinstance(d, (ast.Constant, ast.Name)):
                return False
        return True

    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom, ast.Pass)):
            continue
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            continue
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.decorator_list or not _simple_defaults(node.args):
                return False
            if not all(_is_stub_stmt(s) for s in node.body):
                return False
            continue
        if isinstance(node, ast.ClassDef):
            if node.decorator_list:
                return False
            for sub in node.body:
                if _is_stub_stmt(sub):
                    continue
                if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    if sub.decorator_list or not _simple_defaults(sub.args) or not all(_is_stub_stmt(s) for s in sub.body):
                        return False
                    continue
                return False
            continue
        return False
    return has_not_impl


TIER_COMMENT_RE = re.compile(r"#\s*physgate-tier:\s*(analytical|quadrature|pde|validation)\b", re.IGNORECASE)


def audit_test_tolerances(path: pathlib.Path, default_tier: str = "") -> list[str]:
    """Strict AST-scan of Python test files against TOLERANCE_TIER_CEILINGS:
    - Requires explicit '# physgate-tier: <analytical|quadrature|pde|validation>' on any test with tolerance comparisons.
    - Rejects bare isclose/allclose/assert_allclose/approx calls (no explicit rtol/atol).
    - Rejects non-literal rtol/atol expressions (prevents dynamic ceiling bypass).
    - Scans BOTH close-calls AND raw 'assert abs(...) <= <float>' / 'assert np.max(np.abs(...)) <= <float>' comparisons."""
    if path.suffix.lower() != ".py":
        return []
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        return [f"{path.name}: SyntaxError ({exc})"]

    mod_tier = default_tier.lower().strip()
    if not mod_tier:
        for ln in lines[:20]:
            m = TIER_COMMENT_RE.search(ln)
            if m:
                mod_tier = m.group(1).lower()
                break

    def _const_float(node: ast.AST) -> float | None:
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return float(node.value)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.UAdd) and isinstance(node.operand, ast.Constant) and isinstance(node.operand.value, (int, float)):
            return float(node.operand.value)
        return None

    def _call_name(fn: ast.AST) -> str:
        if isinstance(fn, ast.Name):
            return fn.id
        if isinstance(fn, ast.Attribute):
            return fn.attr
        return ""

    def _is_error_norm_expr(node: ast.AST, error_vars: set[str] | None = None) -> bool:
        """Detect tolerance-bound LHS expressions: direct abs/fabs, linalg.norm/norm, variables bound to them, relative abs(a-b)/ref, or max/mean(abs(a-b))."""
        cur = node
        while isinstance(cur, ast.Call) and _call_name(cur.func) in ("float",):
            if cur.args:
                cur = cur.args[0]
            else:
                break
        if error_vars and isinstance(cur, ast.Name) and cur.id in error_vars:
            return True
        if isinstance(cur, ast.BinOp) and isinstance(cur.op, ast.Div):
            return _is_error_norm_expr(cur.left, error_vars)
        if isinstance(cur, ast.Call):
            cn = _call_name(cur.func)
            if cn in ("abs", "fabs", "norm"):
                return True
            if cn in ("max", "amax", "mean", "sum", "sqrt"):
                has_abs = any(isinstance(s, ast.Call) and _call_name(s.func) in ("abs", "fabs") for s in ast.walk(cur))
                has_sub = any(isinstance(s, ast.BinOp) and isinstance(s.op, ast.Sub) for s in ast.walk(cur))
                if has_abs and has_sub:
                    return True
        return False

    def _is_norm_scale_call(node: ast.AST) -> bool:
        """True only when a multiplicative RHS scale is an explicit norm/magnitude call (e.g. np.max(np.abs(H)), np.linalg.norm(H), abs(ref))."""
        if isinstance(node, ast.Call):
            cn = _call_name(node.func)
            if cn in ("abs", "fabs", "norm"):
                return True
            if cn in ("max", "amax", "mean", "sum", "sqrt"):
                return any(isinstance(s, ast.Call) and _call_name(s.func) in ("abs", "fabs", "norm") for s in ast.walk(node))
        return False

    def _resolve_const(node: ast.AST, local_consts: dict[str, float]) -> float | None:
        v = _const_float(node)
        if v is not None:
            return v
        if isinstance(node, ast.Name) and node.id in local_consts:
            return local_consts[node.id]
        return None

    def _extract_rhs_tolerance(node: ast.AST, local_consts: dict[str, float]) -> tuple[str, float | None, str]:
        """Classify comparison RHS: ('literal', val, ''), ('const_var', val, name), ('dynamic_var', None, name), ('relative_mul', val, ''), or ('other', None, '')."""
        v = _const_float(node)
        if v is not None:
            return ("literal", v, "")
        if isinstance(node, ast.Name):
            if node.id in local_consts:
                return ("const_var", local_consts[node.id], node.id)
            return ("dynamic_var", None, node.id)
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mult):
            lv = _resolve_const(node.left, local_consts)
            rv = _resolve_const(node.right, local_consts)
            # Product of two numeric constants/const-vars (e.g. 1e-12 * 1e9) -> evaluate directly!
            if lv is not None and rv is not None:
                return ("literal", lv * rv, "")
            # Allow relative_mul ONLY when the non-constant factor is an explicit norm/magnitude call (never an unbound scalar!)
            if lv is not None and _is_norm_scale_call(node.right):
                return ("relative_mul", lv, "")
            if rv is not None and _is_norm_scale_call(node.left):
                return ("relative_mul", rv, "")
            return ("dynamic_var", None, "scaled_unbound_expr")
        return ("other", None, "")

    violations: list[str] = []

    def _scan_body(nodes: list[ast.AST], tier: str, scope: str) -> None:
        has_tier = tier in TOLERANCE_TIER_CEILINGS
        ceil_r, ceil_a = TOLERANCE_TIER_CEILINGS[tier] if has_tier else (0.0, 0.0)
        local_consts: dict[str, float] = {}
        error_vars: set[str] = set()
        rss_uval_vars: set[str] = set()
        bounded_uval_vars: set[str] = set()
        for root in nodes:
            for sub in ast.walk(root):
                if isinstance(sub, ast.Assign) and len(sub.targets) == 1 and isinstance(sub.targets[0], ast.Name):
                    tname = sub.targets[0].id
                    cv = _const_float(sub.value)
                    if cv is not None:
                        local_consts[tname] = cv
                    elif _is_error_norm_expr(sub.value, error_vars):
                        error_vars.add(tname)
                    if tname.lower().startswith("u_val") and isinstance(sub.value, ast.Call):
                        if _call_name(sub.value.func) in ("sqrt", "hypot"):
                            rss_uval_vars.add(tname)
        # ASME V&V 20 validation tier: allow '|E| <= u_val*' ONLY when u_val* is RSS-computed (sqrt/hypot)
        # AND explicitly bounded in dimensionless relative form (u_val* / ref <= ceil_r) in the same function.
        if tier == "validation" and rss_uval_vars:
            for root in nodes:
                for sub in ast.walk(root):
                    if isinstance(sub, ast.Assert) and isinstance(sub.test, ast.Compare):
                        cmp_u = sub.test
                        if len(cmp_u.ops) == 1 and isinstance(cmp_u.ops[0], (ast.Lt, ast.LtE)):
                            rhs_u = _resolve_const(cmp_u.comparators[0], local_consts)
                            if rhs_u is not None and rhs_u <= ceil_r:
                                lhs_u = cmp_u.left
                                if isinstance(lhs_u, ast.BinOp) and isinstance(lhs_u.op, ast.Div):
                                    num_u = lhs_u.left
                                    if isinstance(num_u, ast.Name) and num_u.id in rss_uval_vars:
                                        bounded_uval_vars.add(num_u.id)
        for root in nodes:
            for node in ast.walk(root):
                if isinstance(node, ast.Call):
                    cname = _call_name(node.func)
                    if cname in ("assert_almost_equal", "assert_approx_equal", "assert_array_almost_equal"):
                        if not has_tier:
                            violations.append(
                                f"{path.name}:{node.lineno} ({scope}): {cname}() missing mandatory '# physgate-tier:' annotation"
                            )
                            continue
                        kw = {k.arg: k.value for k in node.keywords if k.arg}
                        d_node = kw.get("decimal") or kw.get("significant")
                        min_dec = {"analytical": 12, "quadrature": 6, "pde": 3, "validation": 1}[tier]
                        if d_node is None:
                            violations.append(
                                f"{path.name}:{node.lineno} ({scope}): bare {cname}() without explicit decimal/significant (tier {tier} requires >= {min_dec})"
                            )
                        else:
                            dv = _const_float(d_node)
                            if dv is None or dv < min_dec:
                                violations.append(
                                    f"{path.name}:{node.lineno} ({scope}): {cname} precision must be literal >= {min_dec} for tier {tier}"
                                )
                        continue
                    if cname not in ("isclose", "allclose", "assert_allclose", "approx"):
                        continue
                    if not has_tier:
                        violations.append(
                            f"{path.name}:{node.lineno} ({scope}): {cname}() missing mandatory '# physgate-tier: <analytical|quadrature|pde|validation>' annotation"
                        )
                        continue
                    kw = {k.arg: k.value for k in node.keywords if k.arg}
                    r_node = kw.get("rtol") or kw.get("rel_tol") or kw.get("rel")
                    a_node = kw.get("atol") or kw.get("abs_tol") or kw.get("abs")
                    if r_node is None and a_node is None:
                        violations.append(
                            f"{path.name}:{node.lineno} ({scope}): bare {cname}() without explicit rtol/atol hides implicit defaults"
                        )
                        continue
                    if r_node is not None:
                        rv = _const_float(r_node)
                        if rv is None:
                            violations.append(
                                f"{path.name}:{node.lineno} ({scope}): {cname} rtol must be a numeric literal (non-literal expression cannot be verified against {tier} ceiling)"
                            )
                        elif rv > ceil_r:
                            violations.append(
                                f"{path.name}:{node.lineno} ({scope}): {cname} rtol={rv:g} exceeds {tier} ceiling {ceil_r:g}"
                            )
                    if a_node is not None:
                        av = _const_float(a_node)
                        if av is None:
                            violations.append(
                                f"{path.name}:{node.lineno} ({scope}): {cname} atol must be a numeric literal (non-literal expression cannot be verified against {tier} ceiling)"
                            )
                        elif av > ceil_a:
                            violations.append(
                                f"{path.name}:{node.lineno} ({scope}): {cname} atol={av:g} exceeds {tier} ceiling {ceil_a:g}"
                            )
                elif isinstance(node, ast.Assert) and isinstance(node.test, ast.Compare):
                    cmp_node = node.test
                    if len(cmp_node.ops) == 1 and isinstance(cmp_node.ops[0], (ast.Lt, ast.LtE)):
                        if _is_error_norm_expr(cmp_node.left, error_vars):
                            kind, rhs_val, rname = _extract_rhs_tolerance(cmp_node.comparators[0], local_consts)
                            if kind in ("literal", "relative_mul") and rhs_val is not None:
                                if not has_tier:
                                    violations.append(
                                        f"{path.name}:{node.lineno} ({scope}): raw error/norm tolerance assert <= {rhs_val:g} missing mandatory '# physgate-tier:' annotation"
                                    )
                                elif rhs_val > max(ceil_r, ceil_a):
                                    violations.append(
                                        f"{path.name}:{node.lineno} ({scope}): raw error/norm tolerance {rhs_val:g} exceeds {tier} ceiling {max(ceil_r, ceil_a):g}"
                                    )
                            elif kind == "const_var" and rhs_val is not None:
                                if not has_tier:
                                    violations.append(
                                        f"{path.name}:{node.lineno} ({scope}): tolerance variable '{rname}'={rhs_val:g} missing mandatory '# physgate-tier:' annotation"
                                    )
                                elif rhs_val > max(ceil_r, ceil_a):
                                    violations.append(
                                        f"{path.name}:{node.lineno} ({scope}): tolerance variable '{rname}'={rhs_val:g} exceeds {tier} ceiling {max(ceil_r, ceil_a):g}"
                                    )
                            elif kind == "dynamic_var":
                                if not has_tier:
                                    violations.append(
                                        f"{path.name}:{node.lineno} ({scope}): dynamic tolerance variable '{rname}' missing mandatory '# physgate-tier:' annotation"
                                    )
                                elif tier == "validation" and rname in bounded_uval_vars:
                                    pass
                                else:
                                    violations.append(
                                        f"{path.name}:{node.lineno} ({scope}): non-literal tolerance variable '{rname}' cannot be verified against {tier} ceiling"
                                    )

    for stmt in tree.body:
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
            fn_tier = mod_tier
            for ln_idx in range(max(0, stmt.lineno - 4), stmt.lineno - 1):
                m = TIER_COMMENT_RE.search(lines[ln_idx])
                if m:
                    fn_tier = m.group(1).lower()
            _scan_body([stmt], fn_tier, stmt.name)
        else:
            _scan_body([stmt], mod_tier, "<module>")
    return violations


def audit_solver_safety(path: pathlib.Path) -> list[str]:
    """Static numerical-safety scanner for physics solvers: catches unseeded/global RNG (incl. default_rng()),
    float32/float16/f4 downcasts, catastrophic cancellation (exp(x)-1, log(1+x), (1+x)**k-1), bare solve_ivp,
    unscaled angular fftfreq wavenumbers, and single-precision/unseeded RNG in C/C++/Fortran/Julia solvers."""
    ext = path.suffix.lower()
    text = path.read_text(encoding="utf-8")
    if ext in {".f", ".f90", ".f95", ".c", ".cc", ".cpp", ".cxx", ".h", ".hpp", ".jl"}:
        stripped = strip_generic_comments(text, ext)
        v_other: list[str] = []
        has_seed = bool(re.search(r"\b(?:random_seed|srand|mt19937|Xoshiro|MersenneTwister)\b", stripped, re.IGNORECASE))
        for idx, ln in enumerate(stripped.splitlines(), 1):
            if ext in {".f", ".f90", ".f95"}:
                if re.search(r"\b(?:real\s*\*\s*4|real\s*\(\s*(?:kind\s*=\s*)?4\s*\))", ln, re.IGNORECASE):
                    v_other.append(f"{path.name}:{idx}: single-precision Fortran REAL*4/REAL(4) in solver; use real(kind=8)/real64")
                if re.search(r"\brandom_number\s*\(", ln, re.IGNORECASE) and not has_seed:
                    v_other.append(f"{path.name}:{idx}: unseeded Fortran random_number() without explicit random_seed()")
            elif ext in {".c", ".cc", ".cpp", ".cxx", ".h", ".hpp"}:
                if re.search(r"(?<![A-Za-z0-9_])float\s+[A-Za-z_]", ln):
                    v_other.append(f"{path.name}:{idx}: single-precision C/C++ 'float' in solver; use 'double'")
                if re.search(r"\brand\s*\(\s*\)", ln):
                    v_other.append(f"{path.name}:{idx}: global C rand() forbidden; use explicit seeded PRNG")
            elif ext == ".jl":
                if re.search(r"\bFloat(?:16|32)\b", ln):
                    v_other.append(f"{path.name}:{idx}: single-precision Julia Float32/Float16 in solver; use Float64")
        return v_other
    if ext != ".py":
        return []
    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        return [f"{path.name}:{exc.lineno}: SyntaxError ({exc.msg})"]
    violations: list[str] = []

    def _is_one(n: ast.AST) -> bool:
        return isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool) and float(n.value) == 1.0

    def _is_exp_call(n: ast.AST) -> bool:
        if isinstance(n, ast.Call):
            fn = n.func
            cname = fn.attr if isinstance(fn, ast.Attribute) else (fn.id if isinstance(fn, ast.Name) else "")
            return cname == "exp"
        return False

    def _is_one_plus_x_pow(n: ast.AST) -> bool:
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Pow):
            base = n.left
            if isinstance(base, ast.BinOp) and isinstance(base.op, ast.Add) and (_is_one(base.left) or _is_one(base.right)):
                return True
        return False

    def _is_low_prec_dtype_str(s: str) -> bool:
        return bool(re.search(r"\bfloat(?:16|32)\b|['\"][<>|=]?f[24]['\"]", s, re.IGNORECASE))

    unseeded_rng_draws = {
        "seed", "rand", "randn", "random", "random_sample", "randint", "normal", "uniform",
        "choice", "shuffle", "permutation", "exponential", "poisson", "binomial",
    }

    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            fn = node.func
            full = ""
            if isinstance(fn, ast.Attribute):
                attr = fn.attr
                if isinstance(fn.value, ast.Attribute) and isinstance(fn.value.value, ast.Name):
                    full = f"{fn.value.value.id}.{fn.value.attr}.{attr}"
                elif isinstance(fn.value, ast.Name):
                    full = f"{fn.value.id}.{attr}"
                else:
                    full = attr
            elif isinstance(fn, ast.Name):
                full = fn.id
            # 1. Global mutable / unseeded RNG calls (np.random.* / random.* / unseeded default_rng())
            if full in ("random.seed", "random.random", "random.uniform", "random.gauss", "random.randint"):
                violations.append(f"{path.name}:{node.lineno}: global mutable RNG '{full}()' forbidden; use local np.random.default_rng(seed)")
            elif full.startswith(("np.random.", "numpy.random.")) and full.rsplit(".", 1)[-1] in unseeded_rng_draws:
                violations.append(f"{path.name}:{node.lineno}: global/unseeded RNG '{full}()' forbidden; use explicit local np.random.default_rng(seed)")
            elif full.endswith("default_rng") and not node.args and not any(k.arg == "seed" for k in node.keywords):
                violations.append(f"{path.name}:{node.lineno}: unseeded '{full}()' without explicit seed; pass a deterministic seed")
            # 2. Bare scipy.integrate.solve_ivp without explicit rtol & atol
            if full.endswith("solve_ivp"):
                kw_names = {k.arg for k in node.keywords if k.arg}
                if "rtol" not in kw_names or "atol" not in kw_names:
                    violations.append(f"{path.name}:{node.lineno}: solve_ivp() missing explicit rtol and atol (default rtol=1e-3 is too loose for physics verification)")
            # 3. Precision downcast to float32 / float16 / 'f4' (keyword dtype=, np.float32(...), or .astype(...))
            if full in ("np.float32", "np.float16", "numpy.float32", "numpy.float16"):
                violations.append(f"{path.name}:{node.lineno}: explicit low-precision constructor '{full}()' in solver; use float64/complex128")
            if isinstance(fn, ast.Attribute) and fn.attr == "astype" and node.args:
                a_str = ast.unparse(node.args[0]) if hasattr(ast, "unparse") else ""
                if _is_low_prec_dtype_str(a_str):
                    violations.append(f"{path.name}:{node.lineno}: explicit low-precision .astype({a_str}) in solver; use float64/complex128")
            for kw in node.keywords:
                if kw.arg == "dtype":
                    d_str = ast.unparse(kw.value) if hasattr(ast, "unparse") else ""
                    if _is_low_prec_dtype_str(d_str):
                        violations.append(f"{path.name}:{node.lineno}: explicit low-precision dtype '{d_str}' in solver; use float64/complex128")
            # 4. Catastrophic cancellation log(1 + x)
            if full in ("math.log", "np.log", "numpy.log") and len(node.args) == 1:
                a0 = node.args[0]
                if isinstance(a0, ast.BinOp) and isinstance(a0.op, ast.Add) and (_is_one(a0.left) or _is_one(a0.right)):
                    violations.append(f"{path.name}:{node.lineno}: catastrophic cancellation '{full}(1 + x)'; use log1p(x)")
        elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Sub):
            if (_is_exp_call(node.left) and _is_one(node.right)) or (_is_one(node.left) and _is_exp_call(node.right)):
                violations.append(f"{path.name}:{node.lineno}: catastrophic cancellation 'exp(x) - 1' or '1 - exp(x)'; use expm1(x)")
            elif (_is_one_plus_x_pow(node.left) and _is_one(node.right)) or (_is_one(node.left) and _is_one_plus_x_pow(node.right)):
                violations.append(f"{path.name}:{node.lineno}: catastrophic cancellation '(1 + x)**k - 1'; use expm1(k * log1p(x))")
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            tname = node.targets[0].id.lower()
            if tname in ("k", "kx", "ky", "kz", "k_x", "k_y", "k_z", "k_vec", "k_ang", "wavenumber", "omega") and isinstance(node.value, ast.Call):
                fn = node.value.func
                cname = fn.attr if isinstance(fn, ast.Attribute) else (fn.id if isinstance(fn, ast.Name) else "")
                if cname == "fftfreq":
                    violations.append(f"{path.name}:{node.lineno}: bare fftfreq() assigned to angular wavenumber '{node.targets[0].id}' without 2*pi factor")
    return violations


def cmd_audit_solver(args: argparse.Namespace) -> int:
    """Mechanically scan Python physics solver files for numerical safety traps (RNG, float32, cancellation, bare solve_ivp, bare fftfreq)."""
    project = pathlib.Path(args.project).resolve()
    all_v: list[str] = []
    checked: list[str] = []
    for raw in args.solver_files:
        try:
            src, rel = check_safe_regular_file(project, raw)
        except Exception as exc:
            print(json.dumps({"status": "error", "message": str(exc)}))
            return 1
        checked.append(rel)
        all_v.extend(audit_solver_safety(src))
    ok = not all_v
    print(json.dumps({"status": "ok" if ok else "violation", "files_checked": checked, "violations": all_v}, indent=2))
    return 0 if ok else 1


def cmd_audit_tolerances(args: argparse.Namespace) -> int:
    """Mechanically audit tolerance calls in Python physics test files against PhysGate tier ceilings."""
    project = pathlib.Path(args.project).resolve()
    all_violations: list[str] = []
    checked: list[str] = []
    for raw in args.test_files:
        try:
            src, rel = check_safe_regular_file(project, raw)
        except Exception as exc:
            print(json.dumps({"status": "error", "message": str(exc)}))
            return 1
        checked.append(rel)
        all_violations.extend(audit_test_tolerances(src, default_tier=args.tier or ""))
    ok = not all_violations
    print(json.dumps({
        "status": "ok" if ok else "violation",
        "files_checked": checked,
        "tier_override": args.tier or None,
        "violations": all_violations,
    }, indent=2))
    return 0 if ok else 1


def _expr_has_log_ratio(node: ast.AST, required_vars: set[str] | None = None) -> bool:
    for sub in ast.walk(node):
        if isinstance(sub, ast.Call):
            fn = sub.func
            cname = fn.id if isinstance(fn, ast.Name) else (fn.attr if isinstance(fn, ast.Attribute) else "")
            if cname in ("log", "log2") and sub.args:
                arg0 = sub.args[0]
                if isinstance(arg0, ast.BinOp) and isinstance(arg0.op, ast.Div):
                    if required_vars is None:
                        return True
                    used_names = {n.id for n in ast.walk(arg0) if isinstance(n, ast.Name)}
                    if used_names & required_vars:
                        return True
    return False


def _seq_len_if_literal(node: ast.AST, local_seq_lens: dict[str, int]) -> int:
    if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
        return len(node.elts)
    if isinstance(node, ast.Name) and node.id in local_seq_lens:
        return local_seq_lens[node.id]
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "range":
        nums = [
            a.value for a in node.args
            if isinstance(a, ast.Constant) and isinstance(a.value, int) and not isinstance(a.value, bool)
        ]
        if len(nums) == len(node.args) and nums:
            try:
                return len(range(*nums))
            except ValueError:
                return 0
    return 0


def _assert_has_numeric_order_bound(test_node: ast.AST, order_vars: set[str], required_vars: set[str] | None = None) -> bool:
    """True only if a Compare checks an order variable (or inline log ratio) with <, <=, >, or >= against a numeric literal (rejects tautologies like 'p == p')."""
    for sub in ast.walk(test_node):
        if isinstance(sub, ast.Compare):
            if not any(isinstance(op, (ast.Lt, ast.LtE, ast.Gt, ast.GtE)) for op in sub.ops):
                continue
            terms = [sub.left, *sub.comparators]
            has_order = any(
                _expr_has_log_ratio(t, required_vars) or (isinstance(t, ast.Name) and t.id in order_vars)
                for t in terms
            )
            has_num = any(
                isinstance(t, ast.Constant) and isinstance(t.value, (int, float)) and not isinstance(t.value, bool)
                for t in terms
            )
            if has_order and has_num:
                return True
    return False


def audit_pde_multigrid_ast(paths: list[pathlib.Path]) -> bool:
    """AST data-flow check: at least one def test_* contains a non-trivial multi-grid for-loop over >=3 levels whose loop variable drives a call/computation and populates an error/solution container, computes log(e1 / e2) from that loop-populated container, AND asserts a numeric inequality bound (<, <=, >, >=) on that computed order (rejects decorative loops, comments, unused logs, and 'assert p == p')."""
    for p in paths:
        if p.suffix.lower() != ".py" or p.name == "conftest.py":
            continue
        try:
            tree = ast.parse(p.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        for stmt in tree.body:
            if not (isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)) and stmt.name.startswith("test_")):
                continue
            local_seq_lens: dict[str, int] = {}
            for node in ast.walk(stmt):
                if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                    if isinstance(node.value, (ast.List, ast.Tuple, ast.Set)):
                        local_seq_lens[node.targets[0].id] = len(node.value.elts)
                elif isinstance(node, ast.AnnAssign) and node.value is not None and isinstance(node.target, ast.Name):
                    if isinstance(node.value, (ast.List, ast.Tuple, ast.Set)):
                        local_seq_lens[node.target.id] = len(node.value.elts)

            loop_containers: set[str] = set()
            for node in ast.walk(stmt):
                if not isinstance(node, ast.For):
                    continue
                if _seq_len_if_literal(node.iter, local_seq_lens) < 3:
                    continue
                target_names = {n.id for n in ast.walk(node.target) if isinstance(n, ast.Name)}
                if not target_names:
                    continue
                # Verify loop variable is genuinely used in at least one call/arithmetic expr, calls a non-builtin solver/helper, AND populates an error container
                target_used = False
                called_user_fn = False
                populated: set[str] = set()
                non_solver_roots = {"math", "np", "numpy", "scipy", "pytest"}
                non_solver_names = {"float", "int", "abs", "len", "max", "min", "sum", "range", "list", "tuple", "round", "print", "zip", "enumerate"}
                for bnode in node.body:
                    for sub in ast.walk(bnode):
                        if isinstance(sub, (ast.Call, ast.BinOp)):
                            if any(isinstance(n, ast.Name) and n.id in target_names for n in ast.walk(sub)):
                                target_used = True
                        if isinstance(sub, ast.Call):
                            if isinstance(sub.func, ast.Name) and sub.func.id not in non_solver_names:
                                called_user_fn = True
                            elif isinstance(sub.func, ast.Attribute) and sub.func.attr != "append":
                                root_nm = sub.func.value.id if isinstance(sub.func.value, ast.Name) else ""
                                if root_nm and root_nm not in non_solver_roots:
                                    called_user_fn = True
                        if (
                            isinstance(sub, ast.Call)
                            and isinstance(sub.func, ast.Attribute)
                            and sub.func.attr == "append"
                            and isinstance(sub.func.value, ast.Name)
                            and sub.args
                            and not isinstance(sub.args[0], ast.Constant)
                        ):
                            populated.add(sub.func.value.id)
                        elif (
                            isinstance(sub, ast.Assign)
                            and any(isinstance(t, ast.Subscript) and isinstance(t.value, ast.Name) for t in sub.targets)
                            and not isinstance(sub.value, ast.Constant)
                        ):
                            for t in sub.targets:
                                if isinstance(t, ast.Subscript) and isinstance(t.value, ast.Name):
                                    populated.add(t.value.id)
                if target_used and called_user_fn and populated:
                    loop_containers.update(populated)

            if not loop_containers:
                continue

            # Propagate loop-derived data flow (e.g., srq = [... for u in u_grids]; diff_21 = ... u_grids ...)
            derived_vars: set[str] = set(loop_containers)
            changed = True
            while changed:
                changed = False
                for node in ast.walk(stmt):
                    if isinstance(node, ast.Assign):
                        rhs_names = {n.id for n in ast.walk(node.value) if isinstance(n, ast.Name)}
                        if rhs_names & derived_vars:
                            for tgt in node.targets:
                                for n in ast.walk(tgt):
                                    if isinstance(n, ast.Name) and n.id not in derived_vars:
                                        derived_vars.add(n.id)
                                        changed = True
                    elif isinstance(node, ast.AnnAssign) and node.value is not None and isinstance(node.target, ast.Name):
                        rhs_names = {n.id for n in ast.walk(node.value) if isinstance(n, ast.Name)}
                        if rhs_names & derived_vars and node.target.id not in derived_vars:
                            derived_vars.add(node.target.id)
                            changed = True

            order_vars: set[str] = set()
            for node in ast.walk(stmt):
                if isinstance(node, ast.Assign) and _expr_has_log_ratio(node.value, derived_vars):
                    for tgt in node.targets:
                        if isinstance(tgt, ast.Name):
                            order_vars.add(tgt.id)
                elif (
                    isinstance(node, ast.AnnAssign)
                    and node.value is not None
                    and isinstance(node.target, ast.Name)
                    and _expr_has_log_ratio(node.value, derived_vars)
                ):
                    order_vars.add(node.target.id)
            # Require REAL data-flow solution-verification (GCI formula '(r ** p) - 1' using a computed order var in order_vars AND asserted,
            # OR iterative residual compared against loop-derived discretization error — rejects 'gci = 0' name spoofs!)
            gci_vars: set[str] = set()
            for node in ast.walk(stmt):
                if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                    # Look for Richardson/Roache GCI denominator: (r ** p_var) - 1.0
                    for sub in ast.walk(node.value):
                        if (
                            isinstance(sub, ast.BinOp)
                            and isinstance(sub.op, ast.Sub)
                            and isinstance(sub.left, ast.BinOp)
                            and isinstance(sub.left.op, ast.Pow)
                            and isinstance(sub.right, ast.Constant)
                            and isinstance(sub.right.value, (int, float))
                            and float(sub.right.value) == 1.0
                        ):
                            exp_names = {n.id for n in ast.walk(sub.left.right) if isinstance(n, ast.Name)}
                            if exp_names & order_vars:
                                gci_vars.add(node.targets[0].id)
            has_soln_verif = False
            for node in ast.walk(stmt):
                if isinstance(node, ast.Assert):
                    assert_names = {n.id for n in ast.walk(node.test) if isinstance(n, ast.Name)}
                    if assert_names & gci_vars:
                        has_soln_verif = True
                    # Or residual-vs-discretization separation assertion comparing two loop-derived quantities with a literal factor
                    for sub in ast.walk(node.test):
                        if isinstance(sub, ast.Compare) and any(isinstance(op, (ast.Lt, ast.LtE)) for op in sub.ops):
                            cmp_names = {n.id for n in ast.walk(sub) if isinstance(n, ast.Name)}
                            if len(cmp_names & derived_vars) >= 2:
                                has_soln_verif = True
            if not has_soln_verif:
                continue
            for node in ast.walk(stmt):
                if isinstance(node, ast.Assert) and _assert_has_numeric_order_bound(node.test, order_vars, derived_vars):
                    return True
    return False


def cmd_lock(args: argparse.Namespace) -> int:
    project = pathlib.Path(args.project).resolve()
    try:
        resolved_files: list[tuple[pathlib.Path, str]] = []
        seen_rels: set[str] = set()
        for raw in args.test_files:
            src, rel = check_safe_regular_file(project, raw)
            if rel not in seen_rels:
                seen_rels.add(rel)
                resolved_files.append((src, rel))
            # Auto-lock sibling conftest.py if present next to a locked test file.
            sibling_conftest = src.parent / "conftest.py"
            if sibling_conftest.is_file():
                c_src, c_rel = check_safe_regular_file(project, str(sibling_conftest))
                if c_rel not in seen_rels:
                    seen_rels.add(c_rel)
                    resolved_files.append((c_src, c_rel))
    except Exception as exc:
        print(json.dumps({"status": "error", "message": str(exc)}))
        return 1

    # Enforce PhysGate tolerance policy AND real AST pde-tier multi-grid order-of-accuracy requirement on locked Python test files!
    tol_violations: list[str] = []
    has_pde_tier = False
    py_test_paths: list[pathlib.Path] = []
    for src, _ in resolved_files:
        tol_violations.extend(audit_test_tolerances(src, default_tier=getattr(args, "tier", "") or ""))
        if src.suffix.lower() == ".py" and src.name != "conftest.py":
            py_test_paths.append(src)
            stxt = src.read_text(encoding="utf-8")
            if getattr(args, "tier", "") == "pde" or re.search(r"#\s*physgate-tier:\s*pde\b", stxt, re.IGNORECASE):
                has_pde_tier = True
    if has_pde_tier and getattr(args, "allow_single_grid_pde", False):
        if not _require_human_tty("lock --allow-single-grid-pde"):
            return 1
        _log_bypass_override(project, "lock", "--allow-single-grid-pde", ",".join(rel for _, rel in resolved_files))
    elif has_pde_tier:
        if not audit_pde_multigrid_ast(py_test_paths):
            tol_violations.append(
                "pde-tier suite missing AST-verified multi-grid observed order-of-accuracy check (log(e1 / e2) ratio assigned and asserted inside def test_*; comments and unused logs are ignored; pass --allow-single-grid-pde only for non-mesh checks)"
            )
    if tol_violations:
        print(json.dumps({
            "status": "error",
            "message": "Tolerance policy violation in test suite before locking (see TOLERANCE_TIER_CEILINGS)",
            "violations": tol_violations,
        }, indent=2))
        return 1

    # Mandatory Stage 3b interlock: verify declared solver file does not yet contain real implementation before locking tests
    # (unless --allow-existing-solver is explicitly passed for brownfield code, which is logged to audit_overrides.jsonl and blocked by the Claude runtime hook).
    declared_solvers = list(args.solver_absent or [])
    allow_existing = bool(getattr(args, "allow_existing_solver", False))
    if not declared_solvers:
        if allow_existing:
            if not _require_human_tty("lock --allow-existing-solver"):
                return 1
            _log_bypass_override(project, "lock", "--allow-existing-solver", ",".join(rel for _, rel in resolved_files))
        else:
            print(json.dumps({
                "status": "error",
                "message": (
                    "Stage 3b Iron Rule: 'gate.py lock' requires --solver-absent <solver_path> to prove tests are locked BEFORE solver code exists "
                    "(for brownfield codebases, pass --allow-existing-solver, which is logged to .physgate_local/audit_overrides.jsonl)."
                ),
            }, indent=2))
            return 1
    for raw_solver in declared_solvers:
        cand = (project / raw_solver).resolve() if not pathlib.Path(raw_solver).is_absolute() else pathlib.Path(raw_solver).resolve()
        if cand.is_file():
            stext = cand.read_text(encoding="utf-8", errors="ignore")
            if cand.suffix.lower() == ".py":
                stripped_code = strip_python_comments_and_docstrings(stext)
                has_code = any(ln.strip() for ln in stripped_code.splitlines())
                is_stub_only = _is_python_stub_only(stext)
            else:
                stripped_code = strip_generic_comments(stext, cand.suffix)
                has_code = any(ln.strip() for ln in stripped_code.splitlines())
                is_stub_only = False
            if has_code and not is_stub_only:
                print(json.dumps({
                    "status": "error",
                    "message": f"Stage 3b interlock failed: solver '{raw_solver}' already contains implementation before tests were locked",
                }))
                return 1

    ensure_git_ignore(project)
    primary_rel = resolved_files[0][1]
    slug, err = resolve_task_slug(project, args.task, test_rel=primary_rel, for_verify=False)
    if err:
        print(json.dumps({"status": "error", "message": err}))
        return 1
    for _, rel in resolved_files[1:]:
        _, err_extra = resolve_task_slug(project, slug, test_rel=rel, for_verify=False)
        if err_extra:
            print(json.dumps({"status": "error", "message": err_extra}))
            return 1

    entries = []
    lines = []
    for src, rel in resolved_files:
        digest = sha256_file(src)
        entries.append({"file": rel, "sha256": digest})
        lines.append(f"{digest}  {rel}")

    lockfile = lockfile_for(project, slug)
    atomic_write_text(lockfile, "\n".join(lines) + "\n")
    prov_path = lockfile.with_name("lock_provenance.json")
    atomic_write_text(
        prov_path,
        json.dumps(
            {
                "sha256": entries[0]["sha256"],
                "files": entries,
                "solver_absent_checked": bool(declared_solvers),
                "solvers_verified_absent": declared_solvers,
            },
            indent=2,
        ) + "\n",
    )
    lock_rel = lockfile.relative_to(project).as_posix()
    print(json.dumps({
        "status": "locked",
        "task": slug or None,
        "file": entries[0]["file"],
        "sha256": entries[0]["sha256"],
        "files": entries,
        "lockfile": lock_rel,
        "solver_absent_checked": bool(declared_solvers),
        "solvers_verified_absent": declared_solvers,
    }, indent=2))
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    project = pathlib.Path(args.project).resolve()

    def _audit_seal_state(slug_name: str, report_path: pathlib.Path) -> str:
        seal = audit_seal_path(project, slug_name)
        if not seal.is_file():
            return "unsealed" if report_path.is_file() else "none"
        if not report_path.is_file():
            return "missing_report"
        exp = seal.read_text(encoding="utf-8").strip().split()[0]
        act = sha256_bytes(extract_audit_sections13(report_path.read_text(encoding="utf-8")).encode("utf-8"))
        return "ok" if act == exp else "tampered"

    def _solver_seal_state(slug_name: str) -> str:
        s_seal = closed_solvers_path(project, slug_name)
        if not s_seal.is_file():
            return "unsealed"
        st_s, _ = verify_lockfile(project, s_seal)
        return "ok" if st_s == "ok" else "tampered"

    if args.all:
        results = []
        any_bad = False
        tasks_root = project / "physgate"
        if tasks_root.is_dir():
            for d in sorted(p for p in tasks_root.iterdir() if p.is_dir() and KEBAB_RE.match(p.name)):
                lf = lockfile_for(project, d.name)
                aseal = _audit_seal_state(d.name, d / "AUDIT_REPORT.md")
                sseal = _solver_seal_state(d.name)
                if aseal in ("tampered", "missing_report", "unsealed") or sseal == "tampered":
                    any_bad = True
                if lf.is_file():
                    st, entries = verify_lockfile(project, lf)
                    if st != "ok":
                        any_bad = True
                    results.append({"task": d.name, "status": st, "audit_seal": aseal, "solver_seal": sseal, "files": entries})
                elif (d / "SPEC.md").is_file() or any((d / "tests").glob("test_*.py")):
                    any_bad = True
                    results.append({"task": d.name, "status": "missing", "audit_seal": aseal, "solver_seal": sseal, "files": []})
        root_lf = lockfile_for(project, "")
        if root_lf.is_file():
            st, entries = verify_lockfile(project, root_lf)
            aseal = _audit_seal_state("", project / "AUDIT_REPORT.md")
            sseal = _solver_seal_state("")
            if st != "ok" or aseal in ("tampered", "missing_report", "unsealed") or sseal == "tampered":
                any_bad = True
            results.append({"task": None, "status": st, "audit_seal": aseal, "solver_seal": sseal, "files": entries})
        if not results:
            print(json.dumps({"status": "error", "message": "No lockfiles found in project"}))
            return 1
        print(json.dumps({"status": "tampered" if any_bad else "ok", "results": results}, indent=2))
        return 1 if any_bad else 0

    slug, err = resolve_task_slug(project, args.task, for_verify=True)
    if err:
        print(json.dumps({"status": "error", "message": err}))
        return 1
    lockfile = lockfile_for(project, slug)
    status, entries = verify_lockfile(project, lockfile)
    if status == "missing":
        print(json.dumps({"status": "error", "task": slug or None, "message": f"Lockfile missing: {lockfile}"}))
        return 1
    if status == "invalid":
        print(json.dumps({"status": "error", "task": slug or None, "message": f"Malformed or out-of-project lockfile: {lockfile}"}))
        return 1
    first = entries[0]
    report_p = (project / "physgate" / slug / "AUDIT_REPORT.md") if slug else (project / "AUDIT_REPORT.md")
    aseal = _audit_seal_state(slug, report_p)
    sseal = _solver_seal_state(slug)
    overall_ok = (status == "ok") and (aseal not in ("tampered", "missing_report", "unsealed")) and (sseal != "tampered")
    out_status = "ok" if overall_ok else "tampered"
    print(json.dumps({
        "status": out_status,
        "task": slug or None,
        "file": first["file"],
        "expected": first["expected"],
        "actual": first["actual"],
        "audit_seal": aseal,
        "solver_seal": sseal,
        "files": entries,
    }, indent=2))
    return 0 if overall_ok else 1


def cmd_verify_spec(args: argparse.Namespace) -> int:
    """Verify live test file SHA-256 against line-paired digests committed inside SPEC.md (works on fresh clones)."""
    project = pathlib.Path(args.project).resolve()
    try:
        spec_path, spec_rel = check_safe_regular_file(project, args.spec)
    except Exception as exc:
        print(json.dumps({"status": "error", "message": str(exc)}))
        return 1
    status, entries = verify_spec_file(project, spec_path)
    if status == "invalid":
        print(json.dumps({
            "status": "error",
            "spec": spec_rel,
            "message": "SPEC.md must declare line-paired 'Locked Test Suite: <path> | SHA-256: <64-hex>' entries",
        }, indent=2))
        return 1
    print(json.dumps({"status": status, "spec": spec_rel, "entries": entries}, indent=2))
    return 0 if status == "ok" else 1


def _load_numeric_dataset(path: pathlib.Path) -> dict[str, float]:
    """Load a numeric mapping from JSON (dict/list/number) or CSV/whitespace text into key -> float."""
    raw = path.read_text(encoding="utf-8").strip()
    if path.suffix.lower() == ".json":
        obj = json.loads(raw)
        flat: dict[str, float] = {}

        def _walk(prefix: str, val: object) -> None:
            if isinstance(val, bool) or val is None:
                raise ValueError(f"Non-numeric value at '{prefix}' in {path}")
            if isinstance(val, (int, float)):
                flat[prefix or "value"] = float(val)
            elif isinstance(val, list):
                for idx, item in enumerate(val):
                    _walk(f"{prefix}[{idx}]" if prefix else f"[{idx}]", item)
            elif isinstance(val, dict):
                for k in sorted(val.keys()):
                    _walk(f"{prefix}.{k}" if prefix else str(k), val[k])
            else:
                raise ValueError(f"Unsupported non-numeric entry at '{prefix}' in {path}: {type(val).__name__}")

        _walk("", obj)
        if not flat:
            raise ValueError(f"Empty numeric dataset: {path}")
        return flat

    rows = [ln.strip() for ln in raw.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    if not rows:
        raise ValueError(f"Empty numeric file: {path}")
    flat_txt: dict[str, float] = {}
    if "," in rows[0]:
        reader = list(csv.reader(rows))
        start_idx = 0
        try:
            [float(c.strip()) for c in reader[0] if c.strip()]
        except ValueError:
            start_idx = 1
        for r_i, row in enumerate(reader[start_idx:]):
            for c_i, cell in enumerate(row):
                if cell.strip():
                    flat_txt[f"r{r_i}c{c_i}"] = float(cell.strip())
    else:
        for r_i, ln in enumerate(rows):
            for c_i, tok in enumerate(ln.split()):
                flat_txt[f"r{r_i}c{c_i}"] = float(tok)
    if not flat_txt:
        raise ValueError(f"No numeric values parsed from {path}")
    return flat_txt


def _compare_numeric_maps(a: dict[str, float], b: dict[str, float], rtol: float, atol: float) -> dict[str, object]:
    if set(a.keys()) != set(b.keys()):
        return {"ok": False, "reason": "key_mismatch", "only_in_a": sorted(set(a) - set(b))[:10], "only_in_b": sorted(set(b) - set(a))[:10]}
    max_abs = 0.0
    max_rel = 0.0
    worst_key = ""
    for k in sorted(a.keys()):
        va, vb = a[k], b[k]
        if not (math.isfinite(va) and math.isfinite(vb)):
            return {"ok": False, "reason": "non_finite", "key": k, "a": str(va), "b": str(vb)}
        adiff = abs(va - vb)
        scale = max(abs(va), abs(vb))
        rdiff = adiff / scale if scale > 0.0 else (0.0 if adiff == 0.0 else float("inf"))
        if adiff >= max_abs:
            max_abs = adiff
            worst_key = k
        if rdiff > max_rel:
            max_rel = rdiff
        if adiff > atol + rtol * scale:
            return {
                "ok": False,
                "reason": "tolerance_exceeded",
                "key": k,
                "a": va,
                "b": vb,
                "abs_diff": adiff,
                "rel_diff": rdiff,
                "limit": atol + rtol * scale,
            }
    return {"ok": True, "count": len(a), "max_abs_diff": max_abs, "max_rel_diff": max_rel, "worst_key": worst_key}


def cmd_cross_check(args: argparse.Namespace) -> int:
    """Mechanically compare main vs independent reference (and optional ground-truth oracle) jailed inside project/stage."""
    project = pathlib.Path(args.project).resolve()
    tmp_root = pathlib.Path(os.path.realpath(tempfile.gettempdir()))

    def _safe_cc_file(raw: str) -> pathlib.Path:
        cand = pathlib.Path(raw)
        if not cand.is_absolute():
            cand = project / cand
        rp = pathlib.Path(os.path.realpath(str(cand)))
        rel_tmp = rp.relative_to(tmp_root).parts if rp.is_relative_to(tmp_root) else ()
        in_stage = bool(rel_tmp) and rel_tmp[0].startswith(("physgate_blind_", "physgate_examiner_"))
        if in_stage:
            if cand.is_symlink() or not rp.is_file():
                raise PermissionError(f"Invalid stage file: {raw}")
            return rp
        src, _ = check_safe_regular_file(project, raw)
        return src

    if args.tier:
        max_rtol, max_atol = TOLERANCE_TIER_CEILINGS[args.tier]
        if args.rtol > max_rtol or args.atol > max_atol:
            print(json.dumps({
                "status": "error",
                "verdict": "FAIL",
                "message": f"Tolerance exceeds PhysGate '{args.tier}' tier ceiling (rtol<={max_rtol}, atol<={max_atol}; got rtol={args.rtol}, atol={args.atol})",
            }, indent=2))
            return 1

    try:
        main_data = _load_numeric_dataset(_safe_cc_file(args.main))
        ref_data = _load_numeric_dataset(_safe_cc_file(args.ref))
        oracle_data = _load_numeric_dataset(_safe_cc_file(args.oracle)) if args.oracle else None
    except Exception as exc:
        print(json.dumps({"status": "error", "verdict": "FAIL", "message": str(exc)}, indent=2))
        return 1

    pair = _compare_numeric_maps(main_data, ref_data, args.rtol, args.atol)
    result: dict[str, object] = {
        "status": "checked",
        "tier": args.tier or None,
        "rtol": args.rtol,
        "atol": args.atol,
        "main_vs_ref": pair,
    }
    if oracle_data is not None:
        m_o = _compare_numeric_maps(main_data, oracle_data, args.rtol, args.atol)
        r_o = _compare_numeric_maps(ref_data, oracle_data, args.rtol, args.atol)
        result["main_vs_oracle"] = m_o
        result["ref_vs_oracle"] = r_o
        verdict = "PASS" if (pair["ok"] and m_o["ok"] and r_o["ok"]) else "FAIL"
    else:
        verdict = "AGREE_NO_ORACLE" if pair["ok"] else "FAIL"
        if verdict == "AGREE_NO_ORACLE":
            result["note"] = "Two implementations agree without an independent ground-truth oracle; verify shared assumptions at GATE 5."
    result["verdict"] = verdict
    ensure_git_ignore(project)
    cc_log = project / ".physgate_local" / "cross_checks" / "ledger.jsonl"
    cc_log.parent.mkdir(parents=True, exist_ok=True)
    with cc_log.open("a", encoding="utf-8") as f:
        f.write(json.dumps({
            "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "tier": args.tier,
            "verdict": verdict,
            "has_oracle": oracle_data is not None,
        }) + "\n")
    print(json.dumps(result, indent=2))
    # Exit 0 ONLY on oracle-verified PASS; exit 2 on AGREE_NO_ORACLE (unverified agreement must not look like exit-0 PASS); exit 1 on FAIL!
    if verdict == "PASS":
        return 0
    if verdict == "AGREE_NO_ORACLE":
        return 2
    return 1


def _write_or_verify_audit_seal(
    project: pathlib.Path,
    slug: str,
    rel: str,
    digest: str,
    force_override_reason: str = "",
) -> tuple[int, dict[str, object]]:
    ensure_git_ignore(project)
    seal = audit_seal_path(project, slug)
    seal.parent.mkdir(parents=True, exist_ok=True)
    if seal.is_file():
        prev_digest = seal.read_text(encoding="utf-8").strip().split()[0]
        if prev_digest == digest:
            return 0, {"status": "already_sealed", "task": slug or None, "file": rel, "sha256": digest, "sealfile": seal.relative_to(project).as_posix()}
        reason = force_override_reason.strip()
        if not reason:
            return 1, {
                "status": "error",
                "task": slug or None,
                "message": "Audit seal is write-once and already exists with a different digest. Refusing silent overwrite; pass --force-override-reason '<reason>' to log an audited re-seal.",
                "existing_sha256": prev_digest,
                "candidate_sha256": digest,
            }
        override_log = seal.parent / "audit_overrides.jsonl"
        entry = {
            "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "task": slug or None,
            "file": rel,
            "previous_sha256": prev_digest,
            "new_sha256": digest,
            "reason": reason,
        }
        with override_log.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        atomic_write_text(seal, f"{digest}  {rel}\n")
        return 0, {
            "status": "resealed_with_override",
            "task": slug or None,
            "file": rel,
            "sha256": digest,
            "sealfile": seal.relative_to(project).as_posix(),
            "override_log": override_log.relative_to(project).as_posix(),
        }
    atomic_write_text(seal, f"{digest}  {rel}\n")
    return 0, {"status": "sealed", "task": slug or None, "file": rel, "sha256": digest, "sealfile": seal.relative_to(project).as_posix()}


def cmd_audit_seal(args: argparse.Namespace) -> int:
    project = pathlib.Path(args.project).resolve()
    try:
        report_path, rel = check_safe_regular_file(project, args.report)
    except Exception as exc:
        print(json.dumps({"status": "error", "message": str(exc)}))
        return 1
    slug, err = resolve_task_slug(project, args.task, test_rel=rel, for_verify=True)
    if err:
        print(json.dumps({"status": "error", "message": err}))
        return 1
    sec13 = extract_audit_sections13(report_path.read_text(encoding="utf-8"))
    digest = sha256_bytes(sec13.encode("utf-8"))
    seal = audit_seal_path(project, slug)
    if args.check:
        if not seal.is_file():
            print(json.dumps({"status": "error", "task": slug or None, "message": f"Audit seal missing: {seal}"}))
            return 1
        expected = seal.read_text(encoding="utf-8").strip().split()[0]
        ok = digest == expected
        print(json.dumps({"status": "ok" if ok else "tampered", "task": slug or None, "file": rel, "expected": expected, "actual": digest}, indent=2))
        return 0 if ok else 1
    rc, payload = _write_or_verify_audit_seal(project, slug, rel, digest, args.force_override_reason or "")
    print(json.dumps(payload, indent=2))
    return rc


def mutation_ledger_dir(project: pathlib.Path, stage_dir: pathlib.Path) -> pathlib.Path:
    return project / ".physgate_local" / "mutations" / stage_dir.name


def mutation_ledger_path(project: pathlib.Path, stage_dir: pathlib.Path) -> pathlib.Path:
    """Host-side mutation ledger stored outside stage_dir (re-executed live during audit-import)."""
    return mutation_ledger_dir(project, stage_dir) / "ledger.jsonl"


def stage_baseline_manifest_path(project: pathlib.Path, stage_dir: pathlib.Path) -> pathlib.Path:
    """Host-side baseline SHA-256 manifest pinned during 'stage' for ALL examiner stages."""
    return mutation_ledger_dir(project, stage_dir) / "baseline_manifest.json"


def stage_baseline_temp_path(stage_dir: pathlib.Path) -> pathlib.Path:
    """Host-side fallback baseline manifest outside stage_dir for uninitialized projects (avoids dirtying git repos)."""
    return pathlib.Path(os.path.realpath(tempfile.gettempdir())) / f".physgate_baseline_{stage_dir.name}.json"


def _write_stage_baseline_manifest(project: pathlib.Path, stage_dir: pathlib.Path, manifest: list[dict[str, object]]) -> None:
    bm_text = json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    bm_sha = sha256_bytes(bm_text.encode("utf-8"))
    target = stage_baseline_manifest_path(project, stage_dir) if (project / ".physgate_local").is_dir() else stage_baseline_temp_path(stage_dir)
    atomic_write_text(target, bm_text)
    atomic_write_text(target.with_suffix(".sha256"), f"{bm_sha}  {target.name}\n")


def _verify_stage_baseline_manifest(project: pathlib.Path | None, stage_dir: pathlib.Path) -> str | None:
    """Fail-closed verification that the hash-sealed baseline manifest exists and EVERY staged file matches its original SHA-256."""
    cands: list[pathlib.Path] = []
    if project is not None:
        cands.append(stage_baseline_manifest_path(project, stage_dir))
    cands.append(stage_baseline_temp_path(stage_dir))
    bm_path = next((p for p in cands if p.is_file()), None)
    if bm_path is None:
        return f"Fail-closed: missing pinned stage baseline manifest for '{stage_dir.name}' (must stage via 'gate.py stage --for examiner')"
    sha_p = bm_path.with_suffix(".sha256")
    if not sha_p.is_file():
        return f"Fail-closed: missing SHA-256 seal for stage baseline manifest '{bm_path.name}'"
    exp_bm_sha = sha_p.read_text(encoding="utf-8").strip().split()[0].lower()
    raw_bm = bm_path.read_text(encoding="utf-8")
    if sha256_bytes(raw_bm.encode("utf-8")).lower() != exp_bm_sha:
        return f"Fail-closed: stage baseline manifest '{bm_path.name}' failed SHA-256 integrity seal"
    try:
        entries = json.loads(raw_bm)
    except Exception as exc:
        return f"Corrupt stage baseline manifest: {exc}"
    if not isinstance(entries, list) or not entries:
        return "Invalid or empty stage baseline manifest format"
    for item in entries:
        rel = str(item.get("path") or "")
        exp_sha = str(item.get("sha256") or "")
        if not (rel and exp_sha):
            continue
        fp = (stage_dir / rel).resolve()
        if fp.is_symlink() or not (fp.is_file() and fp.is_relative_to(stage_dir)):
            return f"Staged baseline file missing or replaced with symlink: '{rel}'"
        if sha256_file(fp) != exp_sha:
            return f"Staged baseline file '{rel}' was modified after staging (examiner cannot alter baseline solver or tests before mutation swap)"
    return None


def _count_solver_self_aborts(tree: ast.AST) -> dict[str, int]:
    """Count AST nodes that let a mutated solver self-abort via assert / raise <any exception> / pytest.fail / sys.exit instead of failing a physics test."""
    counts = {"assert": 0, "raise_any": 0, "abort_call": 0}
    for node in ast.walk(tree):
        if isinstance(node, ast.Assert):
            counts["assert"] += 1
        elif isinstance(node, ast.Raise):
            counts["raise_any"] += 1
        elif isinstance(node, ast.Call):
            fn = node.func
            full = ""
            if isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name):
                full = f"{fn.value.id}.{fn.attr}"
            elif isinstance(fn, ast.Name):
                full = fn.id
            if full in ("pytest.fail", "pytest.xfail", "sys.exit", "os._exit", "exit", "quit"):
                counts["abort_call"] += 1
    return counts


def _purge_pycache(root: pathlib.Path) -> None:
    """Remove all __pycache__ directories and *.pyc files under root so Python never imports stale mutant bytecode."""
    for pc in list(root.rglob("*.pyc")):
        try:
            pc.unlink(missing_ok=True)
        except OSError:
            pass
    for d in sorted(root.rglob("__pycache__"), key=lambda p: len(p.parts), reverse=True):
        if d.is_dir():
            shutil.rmtree(d, ignore_errors=True)


def _run_single_mutant(
    stage_dir: pathlib.Path,
    solver_rel: str,
    mut_text: str,
    test_rel: str,
    timeout: float = 30.0,
) -> tuple[str, int, str, str]:
    """Swap mut_text onto solver inside stage_dir, run pytest, restore original, and return (verdict, rc, diff_text, summary)."""
    solver = (stage_dir / solver_rel).resolve()
    test_target = (stage_dir / test_rel).resolve()
    if not (solver.is_file() and solver.is_relative_to(stage_dir)):
        raise ValueError(f"Solver must exist inside stage_dir: {solver}")
    if not (test_target.is_file() and test_target.is_relative_to(stage_dir)):
        raise ValueError(f"Test file must exist inside stage_dir: {test_target}")
    orig_bytes = solver.read_bytes()
    orig_text = orig_bytes.decode("utf-8")
    diff_lines = list(difflib.unified_diff(
        orig_text.splitlines(), mut_text.splitlines(),
        fromfile=f"a/{solver_rel}", tofile=f"b/{solver_rel}", n=1, lineterm="",
    ))
    diff_text = "\n".join(diff_lines[:24])
    if not diff_lines:
        return "survived", 0, "", "identical to original solver"
    # Reject Python mutants that inject assert / raise AssertionError / pytest.fail / sys.exit into the solver itself!
    if solver.suffix.lower() == ".py":
        try:
            orig_tree = ast.parse(orig_text)
            mut_tree = ast.parse(mut_text)
        except SyntaxError as exc:
            return "invalid_crash", 1, diff_text, f"SyntaxError in mutated solver: {exc.msg}"
        orig_aborts = _count_solver_self_aborts(orig_tree)
        mut_aborts = _count_solver_self_aborts(mut_tree)
        for kind_k in ("assert", "raise_any", "abort_call"):
            if mut_aborts[kind_k] > orig_aborts[kind_k]:
                return (
                    "invalid_crash",
                    1,
                    diff_text,
                    f"mutant injected solver self-abort ({kind_k}); physics mutants must fail via test assertions, not solver assertions/raises/exits",
                )
    env = dict(os.environ, PYTHONPATH=str(stage_dir), PYTHONDONTWRITEBYTECODE="1")
    timed_out = False
    r: subprocess.CompletedProcess[str] | None = None
    try:
        _purge_pycache(stage_dir)
        solver.write_text(mut_text, encoding="utf-8", newline="\n")
        r = subprocess.run(
            [sys.executable, "-B", "-m", "pytest", "-q", "--tb=short", "-p", "no:cacheprovider", str(test_target)],
            cwd=stage_dir,
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        timed_out = True
    finally:
        solver.write_bytes(orig_bytes)
        _purge_pycache(stage_dir)
    if list(stage_dir.rglob("*.pyc")):
        raise RuntimeError(f"Residual .pyc bytecode remained in stage_dir after mutant restore: {stage_dir}")

    if timed_out or r is None:
        return "timeout", -1, diff_text, f"pytest timed out after {timeout}s"

    combined = (r.stdout + "\n" + r.stderr).strip()
    assertion_re = re.compile(r"^E\s+(?:AssertionError\b|assert\s|Failed:\s+DID NOT RAISE)", re.MULTILINE)
    # Positive kill whitelist: a mutant is 'killed' ONLY if pytest failed with a test-originated AssertionError or DID NOT RAISE
    # (any solver-raised RuntimeError/ValueError/ZeroDivisionError/AssertionError/etc. is classified 'invalid_crash'!).
    solver_norm = pathlib.PurePosixPath(solver_rel).as_posix()
    solver_name = pathlib.PurePosixPath(solver_rel).name
    tb_frames = re.findall(r"^([^\s:][^:\n]*\.py):(\d+): in ", combined, re.MULTILINE)
    raised_in_solver = False
    if tb_frames:
        last_file = tb_frames[-1][0].replace("\\", "/")
        if last_file == solver_norm or last_file.endswith("/" + solver_norm) or (last_file.endswith("/" + solver_name) and not last_file.endswith("test_" + solver_name)):
            raised_in_solver = True
    is_real_test_kill = (r.returncode != 0) and bool(assertion_re.search(combined)) and (not raised_in_solver)
    if r.returncode == 0:
        verdict = "survived"
    elif is_real_test_kill:
        verdict = "killed"
    else:
        verdict = "invalid_crash"
    summary = combined.splitlines()[-1] if combined else ""
    return verdict, r.returncode, diff_text, summary


def cmd_audit_import(args: argparse.Namespace) -> int:
    """Validate write-once seal, LIVE-RE-EXECUTE recorded mutants (default >= 3 verified kills), and atomically write dest then seal."""
    project = pathlib.Path(args.project).resolve()
    stage_dir = pathlib.Path(os.path.realpath(args.stage_dir))
    tmp_root = pathlib.Path(os.path.realpath(tempfile.gettempdir()))
    if not (stage_dir.is_relative_to(tmp_root) and stage_dir.name.startswith(("physgate_blind_", "physgate_examiner_"))):
        print(json.dumps({"status": "error", "message": f"Refusing non-stage directory: {stage_dir}"}))
        return 1
    src = (stage_dir / args.source_name).resolve()
    if not src.is_file():
        alt_src = (stage_dir / ".sandbox_tmp" / args.source_name).resolve()
        if alt_src.is_file():
            src = alt_src
    if src.is_symlink() or not (src.is_file() and src.is_relative_to(stage_dir)):
        print(json.dumps({"status": "error", "message": f"Missing or unsafe staged report: {src}"}))
        return 1
    dest_raw = pathlib.Path(args.dest)
    dest = (project / dest_raw).resolve() if not dest_raw.is_absolute() else dest_raw.resolve()
    if not dest.is_relative_to(project) or dest.is_symlink():
        print(json.dumps({"status": "error", "message": f"Refusing out-of-project or symlink destination: {args.dest}"}))
        return 1
    rel = dest.relative_to(project).as_posix()
    slug, err = resolve_task_slug(project, args.task, test_rel=rel, for_verify=True)
    if err:
        print(json.dumps({"status": "error", "message": err}))
        return 1

    # Honest independence classification + external system-path model CLI execution attestation (rejects shims inside stage_dir/sandbox_tmp/project!)
    if args.examiner_engine == "host-subagent" and not args.ack_same_family:
        print(json.dumps({
            "status": "error",
            "message": "Engine [1] (host-subagent) is same-family (not cross-family decoupled). Pass --ack-same-family to acknowledge, or use --examiner-engine distinct-cli.",
        }, indent=2))
        return 1
    if args.require_min_kills < 3:
        if not _require_human_tty(f"audit-import --require-min-kills {args.require_min_kills}"):
            return 1
        _log_bypass_override(project, "audit-import", f"--require-min-kills={args.require_min_kills}", stage_dir.name)
    attested_cli_binary = ""
    attested_cli_sha256 = ""
    attested_family = ""
    main_family = (getattr(args, "main_family", "") or "").strip().lower()
    if args.examiner_engine == "distinct-cli":
        exec_log = sandbox_exec_log_path(project, stage_dir)
        desc_p = sandbox_descriptor_path(project, stage_dir)
        desc_sha_p = sandbox_descriptor_sha_path(project, stage_dir)
        sandbox_tmp_p: pathlib.Path | None = None
        if desc_p.is_file():
            try:
                stmp_raw = str(json.loads(desc_p.read_text(encoding="utf-8")).get("sandbox_tmp") or "")
                if stmp_raw:
                    sandbox_tmp_p = pathlib.Path(os.path.realpath(stmp_raw))
            except Exception:
                pass
        if exec_log.is_file() and desc_sha_p.is_file():
            d_sha = desc_sha_p.read_text(encoding="utf-8").strip().split()[0]
            for ln in exec_log.read_text(encoding="utf-8").splitlines():
                if not ln.strip():
                    continue
                try:
                    erec = json.loads(ln)
                except Exception:
                    continue
                b_real = str(erec.get("binary_realpath") or "")
                b_sha = str(erec.get("binary_sha256") or "")
                exp_r = sha256_bytes(f"{d_sha}|{erec.get('argv0','')}|{b_real}|{b_sha}|{erec.get('exit_code', -1)}|{erec.get('mode','')}".encode("utf-8"))
                if erec.get("receipt_sha256") == exp_r and erec.get("exit_code") == 0 and b_real:
                    bp = pathlib.Path(b_real)
                    bname = pathlib.Path(str(erec.get("argv0") or "")).name.lower()
                    # Refuse any binary located inside stage_dir, sandbox_tmp, or project (blocks local shell shims!)
                    if bp.is_relative_to(stage_dir) or bp.is_relative_to(project) or (sandbox_tmp_p is not None and bp.is_relative_to(sandbox_tmp_p)):
                        continue
                    if bname in DISTINCT_EXAMINER_CLI_ALLOWLIST:
                        if main_family and bname == main_family:
                            continue
                        attested_cli_binary = b_real
                        attested_cli_sha256 = b_sha
                        attested_family = (getattr(args, "examiner_family", "") or bname).strip().lower()
                        break
        if not attested_cli_binary:
            if getattr(args, "allow_unattested_cli", False):
                if not _require_human_tty("audit-import --allow-unattested-cli"):
                    return 1
                _log_bypass_override(project, "audit-import", "--allow-unattested-cli", stage_dir.name)
            else:
                print(json.dumps({
                    "status": "error",
                    "message": (
                        "No allowlisted external system-path model CLI execution receipt found in exec-jailed log for this stage_dir "
                        f"(allowed binaries outside project/stage/sandbox_tmp: {sorted(DISTINCT_EXAMINER_CLI_ALLOWLIST)}; local shims and utilities like /usr/bin/true or python3 are rejected). "
                        "Run an installed external CLI via 'gate.py exec-jailed' or pass --allow-unattested-cli (records external_cli_exec_attested: false)."
                    ),
                }, indent=2))
                return 1
    external_cli_attested = (args.examiner_engine == "distinct-cli") and bool(attested_cli_binary)
    independence_tier = (
        "external_cli_exec_attested" if external_cli_attested
        else ("external_cli_unattested" if args.examiner_engine == "distinct-cli" else "same_family_host_subagent")
    )

    # Verify staged baseline solver & test files match the host-pinned SHA-256 manifest (protects open & confidential stages alike!)
    bm_err = _verify_stage_baseline_manifest(project, stage_dir)
    if bm_err:
        print(json.dumps({"status": "error", "message": bm_err}, indent=2))
        return 1

    # Unforgeable verification: NEVER trust JSONL verdict strings — RE-EXECUTE each saved mutant live against staged solver + tests!
    verified_kills: list[dict[str, object]] = []
    distinct_locations: set[tuple[str, str]] = set()
    solver_line_counts: dict[str, int] = {}
    mut_dir = mutation_ledger_dir(project, stage_dir)
    mut_log = mutation_ledger_path(project, stage_dir)
    if mut_log.is_file():
        tried_diffs: set[str] = set()
        for ln in mut_log.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            try:
                rec = json.loads(ln)
            except Exception:
                continue
            mcopy_name = str(rec.get("mutant_copy") or "")
            solver_rel = str(rec.get("solver") or "")
            test_rel = str(rec.get("test_file") or "")
            if not (mcopy_name and solver_rel and test_rel):
                continue
            mcopy = (mut_dir / mcopy_name).resolve()
            if not (mcopy.is_file() and mcopy.is_relative_to(mut_dir.resolve())):
                continue
            mut_text = mcopy.read_text(encoding="utf-8")
            try:
                verdict, rc_mut, diff_text, _ = _run_single_mutant(stage_dir, solver_rel, mut_text, test_rel, timeout=30.0)
            except Exception:
                continue
            diff_key = sha256_bytes(diff_text.encode("utf-8"))
            if diff_key in tried_diffs:
                continue
            tried_diffs.add(diff_key)
            if verdict == "killed":
                hunk_lines = ",".join(re.findall(r"@@ -(\d+)(?:,\d+)? \+\d+(?:,\d+)? @@", diff_text)) or "unknown"
                removed = next((l[1:].strip() for l in diff_text.splitlines() if l.startswith("-") and not l.startswith("---")), "")
                verified_kills.append({
                    "solver": solver_rel,
                    "diff_sha12": diff_key[:12],
                    "mutated_lines": hunk_lines,
                    "removed_preview": removed[:60],
                    "pytest_rc": rc_mut,
                })
                distinct_locations.add((solver_rel, hunk_lines))
                if solver_rel not in solver_line_counts:
                    sp = (stage_dir / solver_rel).resolve()
                    if sp.is_file():
                        s_raw = sp.read_text(encoding="utf-8")
                        s_code = strip_python_comments_and_docstrings(s_raw) if sp.suffix == ".py" else strip_generic_comments(s_raw, sp.suffix)
                        solver_line_counts[solver_rel] = sum(1 for x in s_code.splitlines() if x.strip())
    killed_mutants = len(verified_kills)
    if args.require_min_kills > 0 and killed_mutants < args.require_min_kills:
        print(json.dumps({
            "status": "error",
            "killed_mutants": killed_mutants,
            "required_min_kills": args.require_min_kills,
            "message": f"Insufficient LIVE-RE-VERIFIED killed physics mutants ({killed_mutants} < {args.require_min_kills}); forged JSONL entries without valid live-killed mutant snapshots are rejected.",
        }, indent=2))
        return 1
    max_solver_lines = max(solver_line_counts.values()) if solver_line_counts else 0
    min_distinct = min(3, args.require_min_kills) if max_solver_lines >= 5 else (2 if max_solver_lines >= 4 else 1)
    if args.require_min_kills >= 2 and max_solver_lines >= 4 and len(distinct_locations) < min_distinct:
        print(json.dumps({
            "status": "error",
            "killed_mutants": killed_mutants,
            "distinct_locations": len(distinct_locations),
            "required_distinct_locations": min_distinct,
            "message": f"Mutants mutated only {len(distinct_locations)} location(s) in a multi-line solver; require >= {min_distinct} physically distinct mutated locations.",
        }, indent=2))
        return 1

    text = src.read_text(encoding="utf-8")
    # Content-bind Section 1: verify staged report claims >= require_min_kills Killed rows, cannot exceed live-re-verified kills,
    # rejects any fabricated diff SHA-256, and writes a fresh sealed machine-verified receipt table!
    sec1_match = re.search(r"^##\s+1\.[^\n]*\n(.*?)(?=^##\s+|\Z)", text, re.MULTILINE | re.DOTALL)
    if args.require_min_kills > 0:
        if not sec1_match:
            print(json.dumps({"status": "error", "message": "Staged AUDIT_REPORT.md missing '## 1.' Mutation section"}))
            return 1
        sec1_body = re.sub(r"^###\s+1\.1\s+Machine-Verified Mutation Re-Execution Receipt.*?(?=^###\s+|^##\s+|\Z)", "", sec1_match.group(1), flags=re.MULTILINE | re.DOTALL)
        sec1_kill_ids: set[str] = set()
        cited_shas: set[str] = set()
        for ln in sec1_body.splitlines():
            s_ln = ln.strip()
            if not s_ln.startswith("|") or re.match(r"^\|[\s:|-]+\|$", s_ln):
                continue
            cells = [c.strip() for c in s_ln.strip("|").split("|")]
            if len(cells) < 2:
                continue
            v_cell = cells[-2] if len(cells) >= 5 else cells[-1]
            if re.search(r"(?<!not\s)(?<!un)\bkilled\b", v_cell, re.IGNORECASE) and not re.search(r"\b(?:not\s+killed|survived|invalid)\b", v_cell, re.IGNORECASE):
                sec1_kill_ids.add(cells[0].strip("`"))
                for m_sha in re.findall(r"`([0-9a-f]{12})`", ln):
                    cited_shas.add(m_sha)
        verified_shas = {str(vk["diff_sha12"]) for vk in verified_kills}
        bad_shas = sorted(cited_shas - verified_shas)
        if bad_shas:
            print(json.dumps({
                "status": "error",
                "message": f"Section 1 cites unverified/fabricated mutant diff SHA(s): {bad_shas} (verified: {sorted(verified_shas)})",
            }, indent=2))
            return 1
        if len(sec1_kill_ids) < args.require_min_kills:
            print(json.dumps({
                "status": "error",
                "message": f"Section 1 Verdict column has only {len(sec1_kill_ids)} unique Killed mutant IDs (< {args.require_min_kills} required); report must match live-re-executed kills.",
            }, indent=2))
            return 1
        if len(sec1_kill_ids) > len(verified_kills):
            print(json.dumps({
                "status": "error",
                "message": f"Section 1 claims {len(sec1_kill_ids)} Killed mutants, exceeding {len(verified_kills)} live-re-verified kills in host mutation ledger.",
            }, indent=2))
            return 1
    if verified_kills:
        text = re.sub(
            r"\n*###\s+1\.1\s+Machine-Verified Mutation Re-Execution Receipt.*?(?=\n##\s+|\Z)",
            "",
            text,
            flags=re.MULTILINE | re.DOTALL,
        )
        sec1_match = re.search(r"^##\s+1\.[^\n]*\n(.*?)(?=^##\s+|\Z)", text, re.MULTILINE | re.DOTALL)
        receipt_lines = [
            "",
            "### 1.1 Machine-Verified Mutation Re-Execution Receipt (`gate.py audit-import`)",
            "| Solver | Diff SHA-256 (12) | Mutated Line(s) | `pytest` RC | Live Verdict |",
            "| :--- | :---: | :---: | :---: | :---: |",
        ]
        for vk in verified_kills:
            receipt_lines.append(
                f"| `{vk['solver']}` | `{vk['diff_sha12']}` | `{vk['mutated_lines']}` | `{vk['pytest_rc']}` | **KILLED** |"
            )
        receipt_block = "\n".join(receipt_lines) + "\n"
        if sec1_match:
            insert_at = sec1_match.end()
            text = text[:insert_at].rstrip() + "\n" + receipt_block + "\n" + text[insert_at:].lstrip()
        else:
            text = text.rstrip() + "\n" + receipt_block

    # Live-re-execute staged Section 2 tricky exam pytest file (mandatory by default unless human-TTY --allow-no-exam!)
    exam_reexecuted = False
    exam_rel = ""
    exam_cands: list[pathlib.Path] = []
    if getattr(args, "exam_file", ""):
        ep = (stage_dir / args.exam_file).resolve()
        if not (ep.is_file() and ep.is_relative_to(stage_dir)) or ep.is_symlink():
            print(json.dumps({"status": "error", "message": f"Invalid or missing --exam-file inside stage_dir: {args.exam_file}"}))
            return 1
        exam_cands.append(ep)
    else:
        for pat in ("exam_*.py", "test_adversarial_cases.py", ".sandbox_tmp/exam_*.py", ".sandbox_tmp/test_adversarial_cases.py"):
            exam_cands.extend(sorted(stage_dir.glob(pat)))
    if not exam_cands:
        if getattr(args, "allow_no_exam", False):
            if not _require_human_tty("audit-import --allow-no-exam"):
                return 1
            _log_bypass_override(project, "audit-import", "--allow-no-exam", stage_dir.name)
        else:
            print(json.dumps({
                "status": "error",
                "message": "Fail-closed: no Section 2 tricky exam file (exam_*.py / test_adversarial_cases.py) found in stage_dir to live-re-execute (pass --exam-file <path> or human-TTY --allow-no-exam).",
            }, indent=2))
            return 1
    exam_summary = ""
    if exam_cands:
        ep = exam_cands[0].resolve()
        exam_rel = ep.relative_to(stage_dir).as_posix()
        # Reject empty/tautological exam files (e.g. 'def test_x(): assert True') and enforce tolerance policy on exams!
        try:
            ex_tree = ast.parse(ep.read_text(encoding="utf-8"))
        except SyntaxError as exc:
            print(json.dumps({"status": "error", "message": f"Staged exam '{exam_rel}' has SyntaxError: {exc}"}))
            return 1
        ex_test_fns = [n for n in ast.walk(ex_tree) if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")]
        real_exam_asserts = 0
        for fn_n in ex_test_fns:
            for sub in ast.walk(fn_n):
                if isinstance(sub, ast.Assert):
                    # Require at least one runtime symbol/call/attribute in the assertion (rejects 'assert True' AND constant 'assert 1 == 1'!)
                    if any(isinstance(x, (ast.Name, ast.Call, ast.Attribute, ast.Subscript)) for x in ast.walk(sub.test)):
                        real_exam_asserts += 1
                elif isinstance(sub, ast.Call):
                    f_attr = sub.func.attr if isinstance(sub.func, ast.Attribute) else (sub.func.id if isinstance(sub.func, ast.Name) else "")
                    if f_attr in {"raises", "assert_allclose", "assert_almost_equal", "assert_array_almost_equal"}:
                        real_exam_asserts += 1
        if not ex_test_fns or real_exam_asserts < 1:
            print(json.dumps({
                "status": "error",
                "message": f"Staged exam '{exam_rel}' rejected: must contain >= 1 test_* function with runtime-symbol assertions (tautological 'assert True' / 'assert 1 == 1' exams refused).",
            }, indent=2))
            return 1
        ex_tol_v = audit_test_tolerances(ep)
        if ex_tol_v:
            print(json.dumps({
                "status": "error",
                "message": f"Staged exam '{exam_rel}' failed PhysGate tolerance policy",
                "violations": ex_tol_v,
            }, indent=2))
            return 1
        _purge_pycache(stage_dir)
        r_ex = subprocess.run(
            [sys.executable, "-B", "-m", "pytest", "-q", "--tb=short", "-p", "no:cacheprovider", str(ep)],
            cwd=stage_dir,
            env=dict(os.environ, PYTHONPATH=str(stage_dir), PYTHONDONTWRITEBYTECODE="1"),
            capture_output=True,
            text=True,
            timeout=30.0,
        )
        _purge_pycache(stage_dir)
        if r_ex.returncode != 0:
            print(json.dumps({
                "status": "error",
                "message": f"Staged Section 2 tricky exam file '{exam_rel}' failed live re-execution (rc={r_ex.returncode})",
                "output": (r_ex.stdout + "\n" + r_ex.stderr).strip()[-600:],
            }, indent=2))
            return 1
        exam_reexecuted = True
        exam_summary = (r_ex.stdout.strip().splitlines()[-1] if r_ex.stdout.strip() else "passed")
        sec2_m = re.search(r"^##\s+2\.[^\n]*\n(.*?)(?=^##\s+|\Z)", text, re.MULTILINE | re.DOTALL)
        exam_block = f"\n### 2.1 Machine-Verified Tricky Exam Receipt (`gate.py audit-import`)\n- Re-executed `{exam_rel}` live against staged solver: **{exam_summary}** (`rc=0`).\n"
        if sec2_m and "### 2.1 Machine-Verified Tricky Exam Receipt" not in text:
            ins2 = sec2_m.end()
            text = text[:ins2].rstrip() + "\n" + exam_block + "\n" + text[ins2:].lstrip()

    # Run static solver safety scan on staged Python solver(s)
    solver_safety_violations: list[str] = []
    for s_rel in sorted({str(vk["solver"]) for vk in verified_kills}):
        sp = (stage_dir / s_rel).resolve()
        if sp.is_file() and sp.suffix.lower() == ".py":
            solver_safety_violations.extend(audit_solver_safety(sp))
    if solver_safety_violations:
        print(json.dumps({
            "status": "error",
            "message": "Staged solver failed static numerical safety audit ('gate.py audit-solver')",
            "violations": solver_safety_violations,
        }, indent=2))
        return 1

    # Content-bind Section 3 cross-check verdict unconditionally: claiming 'verdict = PASS' ALWAYS requires an oracle-verified PASS in host cross-check ledger!
    sec3_match = re.search(r"^##\s+3\.[^\n]*\n(.*?)(?=^##\s+|\Z)", text, re.MULTILINE | re.DOTALL)
    if sec3_match and re.search(r"verdict\s*=\s*`?PASS`?", sec3_match.group(1), re.IGNORECASE):
        cc_log = project / ".physgate_local" / "cross_checks" / "ledger.jsonl"
        cc_verdicts: list[str] = []
        if cc_log.is_file():
            for ln in cc_log.read_text(encoding="utf-8").splitlines():
                if not ln.strip():
                    continue
                try:
                    cc_verdicts.append(str(json.loads(ln).get("verdict") or ""))
                except Exception:
                    continue
        if "PASS" not in cc_verdicts:
            print(json.dumps({
                "status": "error",
                "message": f"Section 3 claims 'verdict = PASS', but host cross-check ledger has no oracle-verified PASS (recorded: {cc_verdicts or 'none'}).",
            }, indent=2))
            return 1

    sec13 = extract_audit_sections13(text)
    digest = sha256_bytes(sec13.encode("utf-8"))

    seal = audit_seal_path(project, slug)
    if seal.is_file():
        prev_digest = seal.read_text(encoding="utf-8").strip().split()[0]
        if prev_digest != digest and not (args.force_override_reason or "").strip():
            print(json.dumps({
                "status": "error",
                "task": slug or None,
                "message": "Audit seal is write-once and already exists with a different digest. Refusing silent overwrite; pass --force-override-reason '<reason>' to log an audited re-seal.",
                "existing_sha256": prev_digest,
                "candidate_sha256": digest,
            }, indent=2))
            return 1

    atomic_write_text(dest, text)
    rc, payload = _write_or_verify_audit_seal(project, slug, rel, digest, args.force_override_reason or "")
    payload["imported_from"] = str(src)
    payload["killed_mutants"] = killed_mutants
    payload["distinct_locations"] = len(distinct_locations)
    payload["mutants_reexecuted"] = True
    payload["exam_reexecuted"] = exam_reexecuted
    payload["exam_file"] = exam_rel or None
    payload["receipt_embedded"] = bool(verified_kills)
    payload["independence_tier"] = independence_tier
    payload["external_cli_exec_attested"] = external_cli_attested
    payload["model_identity_cryptographically_proven"] = False
    payload["attested_cli_binary"] = attested_cli_binary or None
    payload["attested_cli_sha256"] = attested_cli_sha256 or None
    payload["attested_family"] = attested_family or None
    payload["engine_attestation"] = (
        "exec_jailed_system_cli_binary" if external_cli_attested
        else ("unattested_caller_declared" if args.examiner_engine == "distinct-cli" else "same_family_acknowledged")
    )
    print(json.dumps(payload, indent=2))
    return rc


def cmd_gate5_challenge(args: argparse.Namespace) -> int:
    """Issue an out-of-band Gate 5 human-closure challenge nonce written ONLY to a 0600 file (never echoed in plaintext to stdout)."""
    project = pathlib.Path(args.project).resolve()
    slug, err = resolve_task_slug(project, args.task, for_verify=True)
    if err:
        print(json.dumps({"status": "error", "message": err}))
        return 1
    token = f"PG5-{secrets.token_hex(6).upper()}"
    ch_path = gate5_challenge_path(project, slug)
    ensure_git_ignore(project)
    atomic_write_text(ch_path, token + "\n")
    if platform.system() != "Windows":
        os.chmod(ch_path, 0o600)
    print(json.dumps({
        "status": "challenge_issued",
        "task": slug or None,
        "challenge_file": ch_path.relative_to(project).as_posix(),
        "token_sha256_prefix": sha256_bytes(token.encode("utf-8"))[:12],
        "plaintext_withheld_from_stdout": True,
        "instruction": "Stop at STOP GATE 5. Plaintext token is intentionally withheld from stdout. Ask the human to inspect challenge_file directly and reply with the token (or run './physgate close-gate5 <AUDIT_REPORT.md> --interactive' in a TTY).",
    }, indent=2))
    return 0


def cmd_close_gate5(args: argparse.Namespace) -> int:
    """Mechanically close Stage 7 (STOP GATE 5) only after lock, audit-seal, real Equation+7-col Library tables, and out-of-band challenge nonce all verify."""
    project = pathlib.Path(args.project).resolve()
    try:
        report_path, rel = check_safe_regular_file(project, args.report)
    except Exception as exc:
        print(json.dumps({"status": "error", "message": str(exc)}))
        return 1
    slug, err = resolve_task_slug(project, args.task, test_rel=rel, for_verify=True)
    if err:
        print(json.dumps({"status": "error", "message": err}))
        return 1
    lf = lockfile_for(project, slug)
    l_st, l_entries = verify_lockfile(project, lf)
    if l_st != "ok":
        print(json.dumps({"status": "error", "message": f"Cannot close Gate 5: lockfile status is '{l_st}'"}))
        return 1
    seal = audit_seal_path(project, slug)
    text = report_path.read_text(encoding="utf-8")
    if not seal.is_file():
        print(json.dumps({"status": "error", "message": "Cannot close Gate 5: audit seal missing"}))
        return 1
    expected_seal = seal.read_text(encoding="utf-8").strip().split()[0]
    actual_seal = sha256_bytes(extract_audit_sections13(text).encode("utf-8"))
    if actual_seal != expected_seal:
        print(json.dumps({"status": "error", "message": "Cannot close Gate 5: Sections 1-3 audit seal tampered"}))
        return 1
    ch_path = gate5_challenge_path(project, slug)
    if not ch_path.is_file():
        print(json.dumps({"status": "error", "message": "Cannot close Gate 5: no active challenge nonce (run 'gate.py gate5-challenge' first)"}))
        return 1
    expected_token = ch_path.read_text(encoding="utf-8").strip()
    supplied_token = (getattr(args, "confirm_token", "") or "").strip()
    if not _require_human_tty("close-gate5"):
        return 1
    if getattr(args, "interactive", False) or not supplied_token:
        sys.stderr.write("Enter Gate 5 human challenge token (from gate5_challenge.txt): ")
        sys.stderr.flush()
        supplied_token = sys.stdin.readline().strip()
    if not supplied_token or supplied_token != expected_token:
        print(json.dumps({"status": "error", "message": "Cannot close Gate 5: out-of-band confirmation token missing or mismatch"}))
        return 1
    m_sec7 = STAGE7_SECTION_RE.search(text)
    if not m_sec7:
        print(json.dumps({"status": "error", "message": "Cannot close Gate 5: missing '## 5. Stage 7' section"}))
        return 1
    # Unconditionally enforce cross-family oracle honesty at Gate 5:
    # without an oracle-verified PASS in host ledger, refuse cross-check PASS claims AND require explicit caveat in ## 5. Stage 7!
    cc_log = project / ".physgate_local" / "cross_checks" / "ledger.jsonl"
    cc_verdicts: list[str] = []
    if cc_log.is_file():
        for ln in cc_log.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                try:
                    cc_verdicts.append(str(json.loads(ln).get("verdict") or ""))
                except Exception:
                    continue
    has_oracle_pass = "PASS" in cc_verdicts
    if not has_oracle_pass:
        if re.search(r"verdict\s*=\s*`?PASS`?", text, re.IGNORECASE):
            print(json.dumps({"status": "error", "message": "Cannot close Gate 5: report claims cross-check PASS when host ledger has no oracle-verified PASS"}))
            return 1
        if "AGREE_NO_ORACLE" in cc_verdicts and "AGREE_NO_ORACLE" not in m_sec7.group(0):
            print(json.dumps({"status": "error", "message": "Cannot close Gate 5: cross-check returned AGREE_NO_ORACLE without an independent oracle; explicitly document the AGREE_NO_ORACLE limitation in ## 5. Stage 7 before closing."}))
            return 1
        caveat_re = re.compile(r"\b(AGREE_NO_ORACLE|same-family|single-family|no independent oracle|no external (?:cross-family )?oracle|no cross-family)\b", re.IGNORECASE)
        if not caveat_re.search(m_sec7.group(0)):
            print(json.dumps({"status": "error", "message": "Cannot close Gate 5: host ledger has no oracle-verified cross-family PASS; explicitly document the same-family / AGREE_NO_ORACLE limitation in ## 5. Stage 7 before closing."}))
            return 1
    table_errs = validate_stage7_tables(project, m_sec7.group(0))
    if table_errs:
        print(json.dumps({"status": "error", "message": "Cannot close Gate 5: Stage 7 table validation failed", "errors": table_errs}, indent=2))
        return 1

    # Bind Gate 5 closure to the exact bytes of all cited (and explicitly passed) solver files + Section 5 body!
    solver_rels: list[str] = []
    seen_s: set[str] = set()
    for rel_f, _ in CODE_LINE_REF_RE.findall(m_sec7.group(0)):
        if rel_f not in seen_s:
            seen_s.add(rel_f)
            solver_rels.append(rel_f)
    for raw_s in (getattr(args, "solvers", None) or []):
        _, s_rel = check_safe_regular_file(project, raw_s)
        if s_rel not in seen_s:
            seen_s.add(s_rel)
            solver_rels.append(s_rel)
    solver_lines: list[str] = []
    solver_digests: list[dict[str, str]] = []
    for s_rel in solver_rels:
        s_src, norm_rel = check_safe_regular_file(project, s_rel)
        s_sha = sha256_file(s_src)
        solver_lines.append(f"{s_sha}  {norm_rel}")
        solver_digests.append({"file": norm_rel, "sha256": s_sha})
    s_seal_path = closed_solvers_path(project, slug)
    if solver_lines:
        atomic_write_text(s_seal_path, "\n".join(solver_lines) + "\n")
    test_pairs_all = [(str(e["file"]), str(e["actual"])) for e in l_entries if e.get("actual")]
    spec_p_close = (project / "physgate" / slug / "SPEC.md") if slug else (project / "SPEC.md")
    spec_sha_close = sha256_file(spec_p_close) if spec_p_close.is_file() else ""
    sec5_sha = sha256_bytes(extract_stage7_body(text).encode("utf-8"))
    closure_digest = compute_closure_digest(
        test_pairs_all,
        [(d["file"], d["sha256"]) for d in solver_digests],
        spec_sha_close,
        actual_seal,
        sec5_sha,
    )
    solver_tag = ", ".join(f"`{d['file']}` ({d['sha256']})" for d in solver_digests)
    updated = (
        text.rstrip()
        + f"\n- **Sealed-Solvers**: {solver_tag}\n"
        + f"- **Human-Confirmed: YES** *(Challenge: {expected_token}; Closure-Digest: {closure_digest})*\n"
    )
    atomic_write_text(report_path, updated)
    # Consume one-time Gate 5 plaintext challenge file and retain only its SHA-256 receipt
    atomic_write_text(ch_path.with_suffix(".sha256"), f"{sha256_bytes(expected_token.encode('utf-8'))}  gate5_challenge\n")
    try:
        ch_path.unlink(missing_ok=True)
    except OSError:
        pass
    print(json.dumps({
        "status": "closed",
        "task": slug or None,
        "file": rel,
        "token_sha256_prefix": sha256_bytes(expected_token.encode("utf-8"))[:12],
        "closure_digest": closure_digest,
        "sec5_sha256": sec5_sha,
        "sealed_solvers": solver_digests,
    }, indent=2))
    return 0


def cmd_holdout(args: argparse.Namespace) -> int:
    """Human-only interactive TTY runner for private .physgate_local/holdout/ tests (mechanically refuses non-TTY agent subprocesses)."""
    project = pathlib.Path(args.project).resolve()
    if not _is_interactive_stdin():
        print(json.dumps({
            "status": "error",
            "message": "Refusing non-TTY holdout execution: .physgate_local/holdout/ must be run directly by the human in an interactive terminal, never by an agent subprocess.",
        }))
        return 1
    hdir = (project / ".physgate_local" / "holdout").resolve()
    if not hdir.is_dir():
        print(json.dumps({"status": "error", "message": "No .physgate_local/holdout/ directory found in project."}))
        return 1
    env = dict(os.environ, PYTHONPATH=str(project) + (os.pathsep + os.environ["PYTHONPATH"] if os.environ.get("PYTHONPATH") else ""), PYTHONDONTWRITEBYTECODE="1")
    r = subprocess.run([sys.executable, "-B", "-m", "pytest", "-v", "-p", "no:cacheprovider", str(hdir)], cwd=project, env=env)
    return r.returncode


def cmd_verify_xray(args: argparse.Namespace) -> int:
    """Mechanically verify an Equation X-Ray artifact (EQUATION_CHECK.md) against its comment-stripped source file (digest + non-comment lines + stripped-source token match)."""
    project = pathlib.Path(args.project).resolve()
    try:
        xray_path, xray_rel = check_safe_regular_file(project, args.xray)
        src_path, src_rel = check_safe_regular_file(project, args.source)
    except Exception as exc:
        print(json.dumps({"status": "error", "message": str(exc)}))
        return 1
    text = xray_path.read_text(encoding="utf-8")
    raw_src = src_path.read_text(encoding="utf-8")
    stripped = strip_python_comments_and_docstrings(raw_src) if src_path.suffix.lower() == ".py" else strip_generic_comments(raw_src, src_path.suffix)
    digest16 = sha256_bytes(stripped.encode("utf-8"))[:16]
    errors: list[str] = []
    if digest16 not in text:
        errors.append(f"Strip-comments SHA-256 prefix '{digest16}' for '{src_rel}' not found in {xray_rel}")
    if "| Verdict |" not in text:
        errors.append(f"Missing required '| Verdict |' column header in {xray_rel}")
    range_ref_re = re.compile(r"([A-Za-z0-9_./-]+\.(?:py|f90|f95|f|c|cc|cpp|cxx|h|hpp|jl|m|rs)):(\d+)(?:-(\d+))?")
    rows = [ln for ln in text.splitlines() if ln.strip().startswith("|") and range_ref_re.search(ln)]
    if not rows:
        errors.append(f"No equation rows with file:line citations found in {xray_rel}")
    stripped_cache: dict[pathlib.Path, list[str]] = {}
    code_tok_re = re.compile(r"[A-Za-z_][A-Za-z0-9_]{1,}")
    num_tok_re = re.compile(r"(?<![A-Za-z0-9_.])\d+(?:\.\d+)?(?:[eE][+-]?\d+)?(?![A-Za-z0-9_])")
    op_tok_re = re.compile(r"\*\*|[*/+-]")
    tok_stopwords = {"return", "float", "int", "str", "bool", "def", "if", "else", "elif", "for", "in", "and", "or", "not", "is", "None", "True", "False", "np", "math"}
    unresolved_bugs = 0
    for row in rows:
        if re.search(r"\*\*BUG\*\*|\|\s*BUG\s*\|", row):
            unresolved_bugs += 1
        cells = [c.strip() for c in row.strip().strip("|").split("|")]
        expr_cell = cells[1] if len(cells) >= 2 else ""
        backticked = re.findall(r"`([^`]+)`", expr_cell)
        claimed_tokens = list(dict.fromkeys(
            t for seg in backticked for t in code_tok_re.findall(seg) if t not in tok_stopwords
        ))
        claimed_nums = list(dict.fromkeys(
            n for seg in backticked for n in num_tok_re.findall(seg)
        ))
        claimed_ops = list(dict.fromkeys(
            op for seg in backticked for op in op_tok_re.findall(seg)
        ))
        row_windows: list[str] = []
        for rel_f, start_s, end_s in range_ref_re.findall(row):
            target = (project / rel_f).resolve()
            ln_start = int(start_s)
            ln_end = int(end_s) if end_s else ln_start
            if not (target.is_file() and target.is_relative_to(project)):
                errors.append(f"Cited file missing inside project: {rel_f}")
                continue
            if target not in stripped_cache:
                t_raw = target.read_text(encoding="utf-8")
                t_st = strip_python_comments_and_docstrings(t_raw) if target.suffix.lower() == ".py" else strip_generic_comments(t_raw, target.suffix)
                stripped_cache[target] = t_st.splitlines()
            s_lines = stripped_cache[target]
            if not (1 <= ln_start <= len(s_lines)) or not (ln_start <= ln_end <= len(s_lines)):
                errors.append(f"Cited line/range out of bounds: {rel_f}:{ln_start}{'-' + str(ln_end) if end_s else ''}")
                continue
            cited_slice = "\n".join(s_lines[ln_start - 1 : ln_end])
            if not cited_slice.strip():
                errors.append(f"Cited line/range is blank/comment/docstring in stripped source: {rel_f}:{ln_start}")
                continue
            lo = max(0, ln_start - 2)
            hi = min(len(s_lines), ln_end + 1)
            row_windows.append("\n".join(s_lines[lo:hi]))
        if not claimed_tokens:
            errors.append(f"X-Ray row missing backticked executable code expression/identifiers in column 2: {cells[0][:60]}")
        elif row_windows:
            window_text = "\n".join(row_windows)
            window_tokens = set(code_tok_re.findall(window_text))
            window_nums = set(num_tok_re.findall(window_text))
            window_ops = set(op_tok_re.findall(window_text))
            matched = [t for t in claimed_tokens if t in window_tokens]
            ratio = len(matched) / len(claimed_tokens)
            if not matched or ratio < 0.75:
                errors.append(
                    f"X-Ray identifier mismatch for {cells[0][:60]}: only {len(matched)}/{len(claimed_tokens)} claimed code tokens {claimed_tokens} found in stripped source window"
                )
            missing_nums = [n for n in claimed_nums if n not in window_nums]
            if missing_nums:
                errors.append(
                    f"X-Ray numeric literal mismatch for {cells[0][:60]}: literal(s) {missing_nums} not found in stripped source window"
                )
            missing_ops = [op for op in claimed_ops if op not in window_ops]
            if missing_ops:
                errors.append(
                    f"X-Ray operator mismatch for {cells[0][:60]}: operator(s) {missing_ops} not found in stripped source window"
                )
    if unresolved_bugs and not getattr(args, "allow_bugs", False):
        errors.append(f"Found {unresolved_bugs} unresolved BUG verdict(s) in {xray_rel}")
    ok = not errors
    print(json.dumps({
        "status": "ok" if ok else "failed",
        "xray": xray_rel,
        "source": src_rel,
        "strip_digest16": digest16,
        "rows_checked": len(rows),
        "unresolved_bugs": unresolved_bugs,
        "errors": errors,
    }, indent=2))
    return 0 if ok else 1


def cmd_guide(args: argparse.Namespace) -> int:
    """Print the deterministic 1-screen PhysGate quick-start guide (en or zh) directly from the engine."""
    if args.lang == "zh":
        print(
            "====================================================================\n"
            " PhysGate 1 屏速查指南（5 命令 · 5 组确认门 / 6 次暂停确认）\n"
            "====================================================================\n"
            "1. 论文目录与任务隔离：\n"
            "   - 你的物理求解代码留在 src/，数据留在 data/（绝不改动原目录结构）。\n"
            "   - 每个独立小任务存放在 physgate/<task>/（DESIGN.md / SPEC.md / tests/ / AUDIT_REPORT.md）。\n"
            "   - .physgate_local/ 仅存本机 SHA-256 锁、考官收据与你的私密 holdout/（自动 gitignore）。\n"
            "2. 核心 5 命令闭环：\n"
            "   - /physgate-init   初始化论文专注护栏、语言与保密模式，管理独立小任务\n"
            "   - /physgate-design [GATE 1 & 2]  零代码物理问答，定死单位、边界与近似 -> DESIGN.md\n"
            "   - /physgate-build  [GATE 3a/3b]  先写并逐行审完 tests/test_physics.py，SHA-256 锁死后再写求解器\n"
            "   - /physgate-audit  [GATE 4 & 5]  独立空白考官实跑变异体 + 人工逐行读代码公式才结项\n"
            "   - /physgate-packs  调用领域校验包，或手动将验证过的陷阱沉淀为可复用 .pack.md\n"
            "3. 常用终端快捷命令（直接运行 ./physgate <subcommand>）：\n"
            "   - ./physgate status                 查看当前论文所有小任务的实时进度与锁状态\n"
            "   - ./physgate test                   先校 SPEC/SHA-256 锁，再跑物理测试\n"
            "   - ./physgate audit-tolerances <py>  AST 扫描容差档位 (# physgate-tier:) 与原始 abs/norm\n"
            "   - ./physgate verify --all           全任务一次性校验测试锁、审计封条与求解器封条\n"
            "4. 两条铁律：\n"
            "   - 写求解器期间严禁修改锁死测试；私密留底算例放 .physgate_local/holdout/（仅由你亲自运行）。\n"
            "   - 结项前由你亲自查看 gate5_challenge.txt（或运行 --interactive），切勿跳过 GATE 5。"
        )
    else:
        print(
            "====================================================================\n"
            " PhysGate 1-Screen Quick-Start Guide (5 Commands · 5 Gates / 6 Pauses)\n"
            "====================================================================\n"
            "1. Workspace & Per-Task Isolation:\n"
            "   - Keep your solver in src/ and datasets in data/ (existing layout untouched).\n"
            "   - Each isolated small task lives in physgate/<task>/ (DESIGN.md, SPEC.md, tests/, AUDIT_REPORT.md).\n"
            "   - .physgate_local/ stores local SHA-256 locks, receipts, and private holdout/ tests (gitignored).\n"
            "2. Core 5-Command Loop:\n"
            "   - /physgate-init   Set quiet-focus guardrails, language, open/confidential default, and task panel\n"
            "   - /physgate-design [GATE 1 & 2]  Zero-code physics interview (units, BCs, approximations) -> DESIGN.md\n"
            "   - /physgate-build  [GATE 3a/3b]  Write & audit tests/test_physics.py, lock SHA-256 BEFORE coding\n"
            "   - /physgate-audit  [GATE 4 & 5]  Decoupled Blank Examiner + live mutants + human code-reading closure\n"
            "   - /physgate-packs  Run domain packs or manually distill verified pitfalls into portable .pack.md\n"
            "3. Everyday CLI Shortcuts (run ./physgate <subcommand>):\n"
            "   - ./physgate status                 Live table of every task's stage, lock, and Gate 5 state\n"
            "   - ./physgate test                   Verify SPEC/SHA-256 lock first, then run pytest\n"
            "   - ./physgate audit-tolerances <py>  AST-check # physgate-tier:, tolerances, and abs/norm bounds\n"
            "   - ./physgate verify --all           Verify test locks, audit seals, and sealed solvers across tasks\n"
            "4. Two Iron Rules:\n"
            "   - Never edit locked tests during Stage 4; keep unseen edge cases in .physgate_local/holdout/.\n"
            "   - Supply Gate 5 tokens out of band from gate5_challenge.txt (or run --interactive in a TTY)."
        )
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    """Print a clean human-readable workspace & task status summary (or JSON with --json)."""
    project = pathlib.Path(args.project).resolve()
    cfg = load_paper_config(project)
    raw_active = str(cfg.get("active_task") or "").strip()
    tasks_root = project / "physgate"
    active = raw_active if (raw_active and (tasks_root / raw_active).is_dir()) else ""
    items = []
    if tasks_root.is_dir():
        for d in sorted(p for p in tasks_root.iterdir() if p.is_dir() and KEBAB_RE.match(p.name)):
            items.append(task_progress(project, d.name, active))
    if args.json:
        print(json.dumps({"project": str(project), "paper": cfg, "tasks": items}, indent=2, ensure_ascii=False))
        return 0
    lines = [
        f"PhysGate v{VERSION} | Project: {project.name}",
        f"Mode: {cfg.get('mode', 'open')} | Language: {cfg.get('language', 'en')} | Initialized: {bool(cfg.get('initialized'))}",
        "",
        "| Task | Active | Stage | Lock | Gate 5 |",
        "| :--- | :---: | :--- | :---: | :---: |",
    ]
    if not items:
        lines.append("| (none) | — | Run `gate.py task new <slug>` | — | — |")
    else:
        for it in items:
            f = it["files"]
            lines.append(f"| `{it['slug']}` | {'*' if it['active'] else ''} | {it['label']} | `{f['lock_status']}` | {'YES' if f['gate5'] else 'no'} |")
    print("\n".join(lines))
    return 0


def cmd_test(args: argparse.Namespace) -> int:
    """Run locked pytest suite with automatic PYTHONPATH=<project> and pre-test lock verification (local lockfile OR SPEC.md SHA-256)."""
    project = pathlib.Path(args.project).resolve()
    slug, err = resolve_task_slug(project, args.task, test_rel=args.test_path or None, for_verify=True)
    if err:
        print(json.dumps({"status": "error", "message": err}))
        return 1
    # Auto-select single task folder under physgate/<slug>/ if no active_task is configured (e.g. fresh clone of an example)
    if not slug and not args.test_path:
        t_root = project / "physgate"
        if t_root.is_dir():
            cands = sorted(p.name for p in t_root.iterdir() if p.is_dir() and KEBAB_RE.match(p.name))
            if len(cands) == 1:
                slug = cands[0]

    if args.no_verify:
        if not _require_human_tty("test --no-verify"):
            return 1
        _log_bypass_override(project, "test", "--no-verify", args.test_path or slug or "tests")
    else:
        lf = lockfile_for(project, slug)
        st, _ = verify_lockfile(project, lf)
        if st == "missing":
            spec_cand = (project / "physgate" / slug / "SPEC.md") if slug else (project / "SPEC.md")
            spec_st, _ = verify_spec_file(project, spec_cand)
            if spec_st != "ok":
                print(json.dumps({
                    "status": "error",
                    "task": slug or None,
                    "lock_status": st,
                    "spec_status": spec_st,
                    "message": "Refusing to run tests: neither local lockfile nor SPEC.md SHA-256 verified (pass --no-verify only for pre-lock drafts)",
                }))
                return 1
        elif st != "ok":
            print(json.dumps({"status": "error", "task": slug or None, "lock_status": st, "message": "Refusing to run tests: lockfile tampered or invalid"}))
            return 1

    if args.test_path:
        target = (project / args.test_path).resolve()
    elif slug:
        target = (project / "physgate" / slug / "tests").resolve()
    else:
        target = (project / "tests").resolve()
    if not target.exists() or not target.is_relative_to(project):
        print(json.dumps({"status": "error", "message": f"Invalid test target inside project: {target}"}))
        return 1
    env = dict(os.environ, PYTHONPATH=str(project) + (os.pathsep + os.environ["PYTHONPATH"] if os.environ.get("PYTHONPATH") else ""), PYTHONDONTWRITEBYTECODE="1")
    out_tmp = pathlib.Path(tempfile.mkdtemp(prefix="physgate_out_"))
    env["PHYSGATE_OUTPUT_DIR"] = str(out_tmp)
    try:
        r = subprocess.run([sys.executable, "-B", "-m", "pytest", "-v", "-p", "no:cacheprovider", str(target)], cwd=project, env=env)
        if r.returncode != 0:
            return r.returncode
        canary_solver = (getattr(args, "canary", "") or "").strip()
        if canary_solver:
            ok_c, msg_c = _run_canary_liveness_check(project, canary_solver, target)
            if not ok_c:
                print(json.dumps({"status": "error", "canary": "survived", "message": msg_c}, indent=2))
                return 1
            print(json.dumps({"status": "ok", "canary": "killed", "solver": canary_solver, "message": msg_c}))
        return 0
    finally:
        shutil.rmtree(out_tmp, ignore_errors=True)


def _sabotage_python_solver_canary(source: str) -> str:
    """Replace top-level function bodies with `return float('nan')` to detect stale-cache / no-op tests."""
    tree = ast.parse(source)
    lines = source.splitlines(keepends=True)
    edits: list[tuple[int, int, str]] = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and not node.name.startswith("__"):
            if not node.body:
                continue
            start_ln = node.body[0].lineno - 1
            end_ln = (node.end_lineno or node.body[-1].lineno)
            indent = " " * (node.col_offset + 4)
            edits.append((start_ln, end_ln, f"{indent}return float('nan')\n"))
    if not edits:
        return "raise RuntimeError('PHYSGATE_CANARY_SABOTAGE')\n"
    for s_ln, e_ln, repl in reversed(edits):
        lines[s_ln:e_ln] = [repl]
    return "".join(lines)


def _run_canary_liveness_check(project: pathlib.Path, solver_raw: str, test_target: pathlib.Path) -> tuple[bool, str]:
    """Run locked tests against a sabotaged temp copy of solver_raw; tests MUST fail (catches stale-cache reads)."""
    try:
        solver_src, solver_rel = check_safe_regular_file(project, solver_raw)
    except Exception as exc:
        return False, f"Invalid canary solver path: {exc}"
    if solver_src.suffix.lower() != ".py":
        return False, f"Canary liveness check currently supports Python solvers (.py); got {solver_rel}"
    td = pathlib.Path(tempfile.mkdtemp(prefix="physgate_canary_"))
    try:
        work = td / "proj"
        shutil.copytree(
            project,
            work,
            ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache", ".physgate_local"),
        )
        sab_path = work / solver_rel
        sab_path.write_text(_sabotage_python_solver_canary(solver_src.read_text(encoding="utf-8")), encoding="utf-8")
        rel_test = test_target.resolve().relative_to(project.resolve())
        c_out = td / "out"
        c_out.mkdir(exist_ok=True)
        env = dict(os.environ, PYTHONPATH=str(work), PYTHONDONTWRITEBYTECODE="1", PHYSGATE_OUTPUT_DIR=str(c_out))
        rc = subprocess.run(
            [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", str(work / rel_test)],
            cwd=work,
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        ).returncode
        if rc == 0:
            return False, (
                f"Canary saboteur SURVIVED (tests still passed when {solver_rel} returned NaN): "
                "tests may be reading stale cached outputs on disk instead of executing the live solver!"
            )
        return True, f"Canary saboteur KILLED (exit={rc}): tests genuinely exercise live solver {solver_rel}"
    finally:
        shutil.rmtree(td, ignore_errors=True)


def _load_physics_spec_module():
    script_dir = str(pathlib.Path(__file__).resolve().parent)
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)
    import physics_spec as ps  # noqa: PLC0415

    return ps


def cmd_spec_init(args: argparse.Namespace) -> int:
    ps = _load_physics_spec_module()
    project = pathlib.Path(args.project).resolve()
    dest_raw = pathlib.Path(args.output)
    dest = (project / dest_raw).resolve() if not dest_raw.is_absolute() else dest_raw.resolve()
    if not dest.is_relative_to(project):
        print(json.dumps({"status": "error", "message": f"Refusing spec output outside project: {args.output}"}))
        return 1
    if dest.exists() and not args.force:
        print(json.dumps({"status": "error", "message": f"File already exists: {dest} (pass --force to overwrite)"}))
        return 1
    tpl = ps.GEOSCIENCE_DATA_TEMPLATE_YAML if args.template == "geoscience-data" else ps.PHYSICS_TEMPLATE_YAML
    atomic_write_text(dest, tpl)
    print(json.dumps({"status": "created", "template": args.template, "path": dest.relative_to(project).as_posix()}, indent=2))
    return 0


def cmd_spec_validate(args: argparse.Namespace) -> int:
    ps = _load_physics_spec_module()
    project = pathlib.Path(args.project).resolve()
    spec_path, rel = check_safe_regular_file(project, args.spec_file)
    try:
        data = ps.load_physics_spec(spec_path)
    except Exception as exc:
        print(json.dumps({"status": "error", "file": rel, "errors": [f"Parse error: {exc}"]}, indent=2))
        return 1
    errs = ps.validate_physics_spec(data)
    if errs:
        print(json.dumps({"status": "error", "file": rel, "errors": errs}, indent=2))
        return 1
    print(json.dumps({
        "status": "ok",
        "file": rel,
        "schema_version": data.get("schema_version"),
        "name": data.get("name"),
        "domain": data.get("domain"),
        "counts": {
            "quantities": len(data.get("quantities") or []),
            "boundary_rejects": len((data.get("validity") or {}).get("boundary_rejects") or []),
            "invariants": len(data.get("invariants") or []),
            "limits": len(data.get("limits") or []),
        },
    }, indent=2))
    return 0


def cmd_spec_compile(args: argparse.Namespace) -> int:
    ps = _load_physics_spec_module()
    project = pathlib.Path(args.project).resolve()
    spec_path, rel = check_safe_regular_file(project, args.spec_file)
    try:
        data = ps.load_physics_spec(spec_path)
        compiled = ps.compile_physics_spec(data)
    except Exception as exc:
        print(json.dumps({"status": "error", "file": rel, "message": str(exc)}, indent=2))
        return 1
    out_raw = pathlib.Path(args.out)
    out_p = (project / out_raw).resolve() if not out_raw.is_absolute() else out_raw.resolve()
    if not out_p.is_relative_to(project):
        print(json.dumps({"status": "error", "message": f"Refusing compiled output outside project: {args.out}"}))
        return 1
    atomic_write_text(out_p, compiled)
    print(json.dumps({
        "status": "compiled",
        "spec": rel,
        "output": out_p.relative_to(project).as_posix(),
        "sha256": sha256_file(out_p),
    }, indent=2))
    return 0


def cmd_bundle(args: argparse.Namespace) -> int:
    """Archive solver, locked tests, SPEC/physics.yaml, AUDIT_REPORT, tricky exam, and mutants into a self-contained replay bundle."""
    project = pathlib.Path(args.project).resolve()
    slug, err = resolve_task_slug(project, args.task, for_verify=True)
    if err:
        print(json.dumps({"status": "error", "message": err}))
        return 1
    task_root = (project / "physgate" / slug) if slug else project
    solver_src, solver_rel = check_safe_regular_file(project, args.solver)
    test_raw = args.test_file or (f"physgate/{slug}/tests/test_physics.py" if slug else "tests/test_physics.py")
    test_src, test_rel = check_safe_regular_file(project, test_raw)

    out_raw = pathlib.Path(args.out) if args.out else (task_root / "audit_bundle")
    out_dir = (project / out_raw).resolve() if not out_raw.is_absolute() else out_raw.resolve()
    if not out_dir.is_relative_to(project):
        print(json.dumps({"status": "error", "message": f"Refusing bundle outside project: {out_dir}"}))
        return 1
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    archived: dict[str, str] = {}

    def _copy_into(src_file: pathlib.Path, rel_dst: str) -> None:
        dst = out_dir / rel_dst
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src_file, dst)
        archived[rel_dst] = sha256_file(dst)

    _copy_into(solver_src, solver_rel)
    _copy_into(test_src, test_rel)
    for opt_p in (task_root / "SPEC.md", task_root / "AUDIT_REPORT.md", task_root / "physics.yaml", project / "physics.yaml"):
        if opt_p.is_file():
            rel_opt = opt_p.resolve().relative_to(project).as_posix()
            if rel_opt not in archived:
                _copy_into(opt_p, rel_opt)
    if args.exam_file:
        ex_src, ex_rel = check_safe_regular_file(project, args.exam_file)
        _copy_into(ex_src, ex_rel)

    mutants_list: list[str] = []
    for raw_m in (args.mutants or []):
        m_src, _ = check_safe_regular_file(project, raw_m)
        m_dst_rel = f"mutants/{m_src.name}"
        _copy_into(m_src, m_dst_rel)
        mutants_list.append(m_dst_rel)
    # Also collect any recorded killed mutant snapshots in .physgate_local/mutations/ when requested or present
    if not mutants_list:
        m_root = project / ".physgate_local" / "mutations"
        if m_root.is_dir():
            for mf in sorted(m_root.rglob("mut_*.txt")):
                m_dst_rel = f"mutants/{mf.name}"
                if m_dst_rel not in archived:
                    _copy_into(mf, m_dst_rel)
                    mutants_list.append(m_dst_rel)

    manifest = {
        "bundle_version": "1.0",
        "physgate_version": VERSION,
        "task": slug or "standalone",
        "solver_rel": solver_rel,
        "test_rel": test_rel,
        "mutants": mutants_list,
        "files": archived,
    }
    atomic_write_text(out_dir / "manifest.json", json.dumps(manifest, indent=2) + "\n")
    print(json.dumps({
        "status": "bundled",
        "bundle_dir": out_dir.relative_to(project).as_posix(),
        "files_archived": len(archived),
        "mutants_archived": len(mutants_list),
    }, indent=2))
    return 0


def cmd_replay(args: argparse.Namespace) -> int:
    """Independently replay a self-contained audit bundle: verify SHA-256 manifest, run tests, kill canary, and kill all archived mutants."""
    bdir = pathlib.Path(args.bundle_dir).resolve()
    mpath = bdir / "manifest.json"
    if not mpath.is_file():
        print(json.dumps({"status": "error", "message": f"Missing manifest.json in {bdir}"}))
        return 1
    try:
        manifest = json.loads(mpath.read_text(encoding="utf-8"))
    except Exception as exc:
        print(json.dumps({"status": "error", "message": f"Corrupt manifest.json: {exc}"}))
        return 1

    # 1. Verify every archived file SHA-256
    files_map = manifest.get("files") or {}
    mismatches: list[str] = []
    for rel, exp_sha in sorted(files_map.items()):
        fp = (bdir / rel).resolve()
        if not fp.is_relative_to(bdir) or not fp.is_file():
            mismatches.append(f"missing:{rel}")
        elif sha256_file(fp) != exp_sha:
            mismatches.append(f"tampered:{rel}")
    if mismatches:
        print(json.dumps({"status": "error", "message": "Bundle integrity check failed", "mismatches": mismatches}, indent=2))
        return 1

    solver_rel = str(manifest["solver_rel"])
    test_rel = str(manifest["test_rel"])
    td = pathlib.Path(tempfile.mkdtemp(prefix="physgate_replay_"))
    try:
        work = td / "work"
        shutil.copytree(bdir, work)
        out_dir = td / "out"
        out_dir.mkdir(exist_ok=True)
        env = dict(os.environ, PYTHONPATH=str(work), PYTHONDONTWRITEBYTECODE="1", PHYSGATE_OUTPUT_DIR=str(out_dir))

        # 2. Re-run locked tests against archived solver (MUST PASS)
        r_ok = subprocess.run(
            [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", str(work / test_rel)],
            cwd=work, env=env, capture_output=True, text=True, timeout=60,
        )
        if r_ok.returncode != 0:
            print(json.dumps({"status": "error", "stage": "baseline_tests", "rc": r_ok.returncode, "output": (r_ok.stdout + r_ok.stderr)[-400:]}, indent=2))
            return 1

        # 3. Re-run Canary Saboteur (MUST FAIL -> proves live execution, zero stale-cache cheating)
        canary_ok, canary_msg = _run_canary_liveness_check(work, solver_rel, work / test_rel)
        if not canary_ok:
            print(json.dumps({"status": "error", "stage": "canary", "message": canary_msg}, indent=2))
            return 1

        # 4. Re-execute every archived mutant (ALL MUST BE KILLED)
        mutants = list(manifest.get("mutants") or [])
        killed = 0
        survived: list[str] = []
        orig_solver_bytes = (work / solver_rel).read_bytes()
        for m_rel in mutants:
            m_text = (bdir / m_rel).read_text(encoding="utf-8")
            (work / solver_rel).write_text(m_text, encoding="utf-8", newline="\n")
            try:
                r_m = subprocess.run(
                    [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", str(work / test_rel)],
                    cwd=work, env=env, capture_output=True, text=True, timeout=60,
                )
                if r_m.returncode != 0:
                    killed += 1
                else:
                    survived.append(m_rel)
            finally:
                (work / solver_rel).write_bytes(orig_solver_bytes)

        if survived:
            print(json.dumps({"status": "error", "stage": "mutants", "survived": survived, "killed": killed, "total": len(mutants)}, indent=2))
            return 1

        print(json.dumps({
            "status": "verified",
            "task": manifest.get("task"),
            "files_verified": len(files_map),
            "baseline_tests_passed": True,
            "canary_killed": True,
            "mutants_killed": killed,
            "mutants_total": len(mutants),
        }, indent=2))
        return 0
    finally:
        shutil.rmtree(td, ignore_errors=True)


def cmd_mutate_check(args: argparse.Namespace) -> int:
    """Swap a mutant from stage_dir, its confidential writable $TMPDIR (.sandbox_tmp), or host-side .physgate_local/mutations/ onto the staged solver, run pytest, restore original, snapshot killed mutant for re-execution, and emit unified diff."""
    stage_dir = pathlib.Path(os.path.realpath(args.stage_dir))
    allowed_roots: list[pathlib.Path] = [stage_dir]
    if (stage_dir / ".sandbox_tmp").is_dir():
        allowed_roots.append(pathlib.Path(os.path.realpath(str(stage_dir / ".sandbox_tmp"))))
    proj_p = pathlib.Path(os.path.realpath(args.project)) if args.project else None
    bm_err = _verify_stage_baseline_manifest(proj_p, stage_dir)
    if bm_err:
        print(json.dumps({"status": "error", "message": bm_err}, indent=2))
        return 1
    if proj_p is not None:
        allowed_roots.append((proj_p / ".physgate_local" / "mutations").resolve())
        dp = sandbox_descriptor_path(proj_p, stage_dir)
        if dp.is_file():
            try:
                stmp = str(json.loads(dp.read_text(encoding="utf-8")).get("sandbox_tmp") or "")
                if stmp:
                    allowed_roots.append(pathlib.Path(os.path.realpath(stmp)))
            except Exception:
                pass
    mut_raw = pathlib.Path(args.mutant)
    mutant = (stage_dir / mut_raw).resolve() if not mut_raw.is_absolute() else pathlib.Path(os.path.realpath(str(mut_raw)))
    in_allowed = any(mutant.is_relative_to(r) for r in allowed_roots)
    if mutant.is_symlink() or not (mutant.is_file() and in_allowed) or mutant.stat().st_nlink > 1:
        print(json.dumps({"status": "error", "message": f"Refusing mutant outside stage_dir/sandbox_tmp/host-mutations (or symlink/hardlink): {args.mutant}"}))
        return 1
    mut_text = mutant.read_text(encoding="utf-8")
    try:
        verdict, rc, diff_text, summary = _run_single_mutant(stage_dir, args.solver, mut_text, args.test_file, timeout=args.timeout)
    except Exception as exc:
        print(json.dumps({"status": "error", "message": str(exc)}))
        return 1

    if args.project:
        proj_dir = pathlib.Path(args.project).resolve()
        ensure_git_ignore(proj_dir)
        mdir = mutation_ledger_dir(proj_dir, stage_dir)
        mdir.mkdir(parents=True, exist_ok=True)
        diff_sha = sha256_bytes(diff_text.encode("utf-8"))
        mcopy_name = ""
        if verdict == "killed":
            mcopy_name = f"mut_{diff_sha[:12]}.txt"
            atomic_write_text(mdir / mcopy_name, mut_text)
        rec = {
            "solver": args.solver,
            "test_file": args.test_file,
            "mutant_sha256": sha256_bytes(mut_text.encode("utf-8")),
            "diff_sha256": diff_sha,
            "mutant_copy": mcopy_name,
            "verdict": verdict,
        }
        with mutation_ledger_path(proj_dir, stage_dir).open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")

    if verdict == "timeout":
        print(json.dumps({
            "status": "checked",
            "verdict": "timeout",
            "timeout_seconds": args.timeout,
            "diff": diff_text,
            "summary": summary,
        }, indent=2))
        return 1
    print(json.dumps({
        "status": "checked",
        "verdict": verdict,
        "pytest_returncode": rc,
        "diff": diff_text,
        "summary": summary,
    }, indent=2))
    return 0 if verdict == "killed" else 1


def strip_python_comments_and_docstrings(source: str) -> str:
    """Mechanically strip Python comments and module/class/function docstrings while preserving line structure."""
    tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
    out = []
    prev_type = tokenize.INDENT
    for tok_type, tok_str, start, end, line in tokens:
        if tok_type == tokenize.COMMENT:
            continue
        if tok_type == tokenize.STRING and prev_type in (tokenize.INDENT, tokenize.NEWLINE, tokenize.NL, tokenize.ENCODING):
            out.append((tokenize.COMMENT, "# [stripped]", start, end, line))
            continue
        out.append((tok_type, tok_str, start, end, line))
        if tok_type not in (tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT, tokenize.ENCODING):
            prev_type = tok_type
        elif tok_type in (tokenize.INDENT, tokenize.NEWLINE):
            prev_type = tok_type
    # Remove our placeholder comments cleanly so only executable tokens remain.
    cleaned = [t for t in out if t[0] != tokenize.COMMENT]
    return tokenize.untokenize(cleaned)


def _strip_inline_comment(line: str, marker: str) -> str:
    """Strip inline comment starting at marker outside single/double quotes."""
    in_s = False
    in_d = False
    i = 0
    mlen = len(marker)
    while i < len(line):
        ch = line[i]
        if ch == "\\" and (in_s or in_d) and i + 1 < len(line):
            i += 2
            continue
        if ch == "'" and not in_d:
            in_s = not in_s
        elif ch == '"' and not in_s:
            in_d = not in_d
        elif not in_s and not in_d and line[i : i + mlen] == marker:
            return line[:i].rstrip()
        i += 1
    return line.rstrip()


def strip_generic_comments(source: str, suffix: str) -> str:
    """Strip full-line and inline comments (plus C/C++/Rust block comments) outside string literals while preserving line numbers."""
    ext = suffix.lower()
    text = source
    if ext in {".c", ".cc", ".cpp", ".h", ".hpp", ".rs"}:
        text = re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.DOTALL)
        marker = "//"
    elif ext in {".f90", ".f95", ".f", ".for"}:
        marker = "!"
    elif ext == ".m":
        marker = "%"
    else:
        marker = "#"
    out_lines = []
    for ln in text.splitlines():
        if ext in {".f", ".for"} and ln[:1] in ("C", "c", "*"):
            out_lines.append("")
            continue
        cleaned = _strip_inline_comment(ln, marker)
        out_lines.append(cleaned if cleaned.strip() else "")
    return "\n".join(out_lines) + "\n"


def cmd_strip_comments(args: argparse.Namespace) -> int:
    project = pathlib.Path(args.project).resolve()
    try:
        src, rel = check_safe_regular_file(project, args.source_file)
    except Exception as exc:
        print(json.dumps({"status": "error", "message": str(exc)}))
        return 1
    text = src.read_text(encoding="utf-8")
    if src.suffix == ".py":
        stripped = strip_python_comments_and_docstrings(text)
    else:
        stripped = strip_generic_comments(text, src.suffix)
    if args.out:
        out_raw = pathlib.Path(args.out)
        out_path = (project / out_raw).resolve() if not out_raw.is_absolute() else out_raw.resolve()
        tmp_root = pathlib.Path(os.path.realpath(tempfile.gettempdir()))
        rel_tmp = out_path.relative_to(tmp_root).parts if out_path.is_relative_to(tmp_root) else ()
        in_stage = bool(rel_tmp) and rel_tmp[0].startswith(("physgate_blind_", "physgate_examiner_"))
        if not (out_path.is_relative_to(project) or in_stage) or out_path.is_symlink():
            print(json.dumps({"status": "error", "message": f"Refusing strip-comments --out outside project or physgate stage dir: {args.out}"}))
            return 1
        atomic_write_text(out_path, stripped)
        print(json.dumps({"status": "stripped", "source": rel, "out": str(out_path), "bytes": len(stripped.encode("utf-8"))}, indent=2))
    else:
        sys.stdout.write(stripped)
    return 0


def cmd_packs(args: argparse.Namespace) -> int:
    if args.validate:
        target = pathlib.Path(args.validate).resolve()
        if target.is_dir():
            pack_files = sorted(target.rglob("*.pack.md"))
            if not pack_files:
                print(json.dumps({"status": "invalid", "errors": [f"No *.pack.md files found under directory: {target}"]}, indent=2))
                return 1
            all_errs: list[str] = []
            for pf in pack_files:
                all_errs.extend(validate_pack(pf))
            print(json.dumps({
                "status": "ok" if not all_errs else "invalid",
                "validated_files": [str(pf) for pf in pack_files],
                "errors": all_errs,
            }, indent=2))
            return 0 if not all_errs else 1
        errs = validate_pack(target)
        print(json.dumps({"status": "ok" if not errs else "invalid", "errors": errs}, indent=2))
        return 0 if not errs else 1
    project = pathlib.Path(args.project).resolve()
    bundled = pathlib.Path(__file__).resolve().parents[2] / "physgate-packs" / "domain-packs"
    u_dir = user_packs_dir()
    roots = [("project", project / ".physgate_local" / "domain_packs"), ("user", u_dir), ("bundled", bundled)]
    topic_filter = (args.topic or "").strip().lower()
    query_filter = (args.query or "").strip().lower()
    seen: set[tuple[str, str]] = set()
    found = []
    for tier, root in roots:
        if not root.is_dir():
            continue
        for pack in sorted(root.rglob("*.pack.md")):
            meta = parse_frontmatter(pack.read_text(encoding="utf-8"))
            topic = str(meta.get("topic") or pack.parent.name)
            slug = str(meta.get("slug") or pack.stem.replace(".pack", ""))
            key = (topic, slug)
            if not args.all and key in seen:
                continue
            keywords = meta.get("keywords") if isinstance(meta.get("keywords"), list) else []
            item = {
                "tier": tier,
                "topic": topic,
                "slug": slug,
                "kind": str(meta.get("kind") or "constraint-pack"),
                "title": str(meta.get("title") or pack.name),
                "summary": str(meta.get("summary") or ""),
                "keywords": keywords,
                "path": str(pack.resolve()),
            }
            if topic_filter and topic.lower() != topic_filter:
                continue
            if query_filter:
                hay = " ".join([topic, slug, str(item["title"]), str(item["summary"]), *map(str, keywords)]).lower()
                if query_filter not in hay:
                    continue
            seen.add(key)
            found.append(item)
    print(json.dumps({"user_packs_dir": str(u_dir), "bundled_packs_dir": str(bundled), "packs": found}, indent=2, ensure_ascii=False))
    return 0


def enriched_path() -> str:
    extras = ["/opt/homebrew/bin", "/usr/local/bin", str(pathlib.Path.home() / ".local" / "bin")]
    cur = os.environ.get("PATH", "").split(os.pathsep)
    return os.pathsep.join(dict.fromkeys([*extras, *cur]))


def cmd_probe_cli(_args: argparse.Namespace) -> int:
    path_env = enriched_path()
    clis = {name: shutil.which(name, path=path_env) for name in ("claude", "gemini", "codex", "opencode")}
    sandboxes = {name: shutil.which(name, path=path_env) for name in ("docker", "podman", "bwrap", "sandbox-exec")}
    python_env = {
        "executable": sys.executable,
        "pytest": importlib.util.find_spec("pytest") is not None,
        "numpy": importlib.util.find_spec("numpy") is not None,
    }
    print(json.dumps({"clis": clis, "sandboxes": sandboxes, "python_env": python_env}, indent=2))
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    """One-command environment & workspace health check for cold-start onboarding and troubleshooting."""
    project = pathlib.Path(args.project).resolve()
    path_env = enriched_path()
    py_ok = sys.version_info >= (3, 10)
    has_pytest = importlib.util.find_spec("pytest") is not None
    has_numpy = importlib.util.find_spec("numpy") is not None
    clis = {name: shutil.which(name, path=path_env) for name in ("claude", "gemini", "codex", "opencode")}
    sandboxes = {name: shutil.which(name, path=path_env) for name in ("bwrap", "sandbox-exec", "docker", "podman")}
    any_sandbox = any(sandboxes.values())
    repo_root = pathlib.Path(__file__).resolve().parents[3]
    hook_file = repo_root / "scripts" / "physgate_hook.py"
    hook_cfg = repo_root / "hooks" / "physgate-hooks.json"
    hook_ready = hook_file.is_file() and hook_cfg.is_file()
    paper_cfg_ok = True
    paper_mode = "uninitialized"
    paper_err = ""
    cfg_path = paper_config_path(project)
    if cfg_path.is_file():
        try:
            cfg = load_paper_config(project)
            paper_mode = str(cfg.get("mode") or "open")
        except Exception as exc:
            paper_cfg_ok = False
            paper_err = str(exc)
    # Live-probe the local OS sandbox (not just shutil.which) so doctor confirms actual jail execution!
    sandbox_live_probe = "skipped"
    if platform.system() == "Darwin" and sandboxes.get("sandbox-exec"):
        try:
            r_dp = subprocess.run(
                [sandboxes["sandbox-exec"], "-p", '(version 1)(deny default)(import "bsd.sb")(allow process-exec)(allow file-read* (subpath "/bin")(subpath "/usr")(subpath "/System")(subpath "/Library/Frameworks")(subpath "/dev"))', "/bin/echo", "ok"],
                capture_output=True, text=True, timeout=5,
            )
            sandbox_live_probe = "ok" if (r_dp.returncode == 0 and "ok" in r_dp.stdout) else "failed"
        except Exception:
            sandbox_live_probe = "failed"
    elif platform.system() == "Linux" and sandboxes.get("bwrap"):
        try:
            r_dp = subprocess.run(
                [
                    sandboxes["bwrap"], "--unshare-all", "--die-with-parent",
                    "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/tmp",
                    "--ro-bind", "/usr", "/usr", "--ro-bind", "/bin", "/bin",
                    "--ro-bind", "/lib", "/lib", "--ro-bind-try", "/lib64", "/lib64",
                    "/bin/echo", "ok",
                ],
                capture_output=True, text=True, timeout=5,
            )
            sandbox_live_probe = "ok" if (r_dp.returncode == 0 and "ok" in r_dp.stdout) else "failed"
        except Exception:
            sandbox_live_probe = "failed"
        if sandbox_live_probe != "ok" and sandboxes.get("docker"):
            try:
                r_dk = subprocess.run(
                    [sandboxes["docker"], "run", "--rm", "--network=none", "alpine", "/bin/echo", "ok"],
                    capture_output=True, text=True, timeout=10,
                )
                if r_dk.returncode == 0 and "ok" in r_dk.stdout:
                    sandbox_live_probe = "ok"
            except Exception:
                pass
    checks = {
        "python_3_10_plus": py_ok,
        "pytest_installed": has_pytest,
        "numpy_installed": has_numpy,
        "os_sandbox_available": any_sandbox,
        "sandbox_live_probe_ok": sandbox_live_probe == "ok",
        "claude_hook_present": hook_ready,
        "paper_config_valid": paper_cfg_ok,
    }
    base_ok = py_ok and has_pytest and has_numpy and paper_cfg_ok
    if not base_ok or sandbox_live_probe == "failed":
        doc_status = "issues_found"
        doc_rc = 1
    elif not any_sandbox:
        doc_status = "degraded_no_sandbox"
        doc_rc = 1 if paper_mode == "confidential" else 0
    else:
        doc_status = "ok"
        doc_rc = 0
    report = {
        "status": doc_status,
        "python_version": platform.python_version(),
        "platform": platform.system(),
        "project": str(project),
        "paper_mode": paper_mode,
        "paper_error": paper_err or None,
        "checks": checks,
        "sandboxes": sandboxes,
        "sandbox_live_probe": sandbox_live_probe,
        "clis": clis,
    }
    if getattr(args, "json", False):
        print(json.dumps(report, indent=2))
    else:
        mark = lambda b: "OK" if b else "MISSING"
        print(f"PhysGate Doctor ({doc_status})")
        print(f"  Python >= 3.10 : {mark(py_ok)} ({platform.python_version()} on {platform.system()})")
        print(f"  pytest / numpy : pytest={mark(has_pytest)}, numpy={mark(has_numpy)}")
        print(f"  OS Jail        : {', '.join(k for k, v in sandboxes.items() if v) or 'NONE (confidential mode will fail closed)'} (live probe: {sandbox_live_probe})")
        print(f"  External CLIs  : {', '.join(k for k, v in clis.items() if v) or 'none detected'}")
        print(f"  Claude Hook    : {mark(hook_ready)} (PreToolUse/Stop apply to Claude Code plugin installs)")
        print(f"  Paper Config   : {paper_mode}" + (f" (ERROR: {paper_err})" if paper_err else ""))
    return doc_rc


def examiner_allowed(rel: str, explicit_solvers: set[str], test_helpers: set[str] | None = None) -> bool:
    if EXAMINER_DENIED_RE.search(rel):
        return False
    if BLIND_ALLOWED_RE.search(rel):
        return True
    ext = pathlib.PurePosixPath(rel).suffix.lower()
    if test_helpers and rel in test_helpers and ext in EXAMINER_CODE_EXTS:
        return True
    return (rel in explicit_solvers) and (ext in EXAMINER_CODE_EXTS)


def sandbox_descriptor_path(project: pathlib.Path, stage_dir: pathlib.Path) -> pathlib.Path:
    return project / ".physgate_local" / "sandboxes" / f"{stage_dir.name}.json"


def sandbox_descriptor_sha_path(project: pathlib.Path, stage_dir: pathlib.Path) -> pathlib.Path:
    return project / ".physgate_local" / "sandboxes" / f"{stage_dir.name}.sha256"


def sandbox_exec_log_path(project: pathlib.Path, stage_dir: pathlib.Path) -> pathlib.Path:
    return project / ".physgate_local" / "sandboxes" / f"{stage_dir.name}.exec.jsonl"


def _record_exec_receipt(project: pathlib.Path, stage_dir: pathlib.Path, desc_sha: str, mode: str, argv0: str, exit_code: int) -> None:
    log_p = sandbox_exec_log_path(project, stage_dir)
    log_p.parent.mkdir(parents=True, exist_ok=True)
    resolved = shutil.which(argv0) or argv0
    binary_realpath = os.path.realpath(resolved) if resolved else ""
    binary_sha256 = sha256_file(pathlib.Path(binary_realpath)) if (binary_realpath and pathlib.Path(binary_realpath).is_file()) else ""
    receipt_sha = sha256_bytes(f"{desc_sha}|{argv0}|{binary_realpath}|{binary_sha256}|{exit_code}|{mode}".encode("utf-8"))
    rec = {
        "stage_dir": stage_dir.name,
        "mode": mode,
        "argv0": argv0,
        "binary_realpath": binary_realpath,
        "binary_sha256": binary_sha256,
        "exit_code": exit_code,
        "receipt_sha256": receipt_sha,
    }
    with log_p.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + "\n")


def cmd_unstage(args: argparse.Namespace) -> int:
    target = pathlib.Path(os.path.realpath(args.stage_dir))
    tmp_root = pathlib.Path(os.path.realpath(tempfile.gettempdir()))
    if not (target.is_relative_to(tmp_root) and target.name.startswith(("physgate_blind_", "physgate_examiner_"))):
        print(json.dumps({"status": "error", "message": f"Refusing to remove non-stage path: {target}"}))
        return 1
    shutil.rmtree(target, ignore_errors=True)
    cleaned_meta: list[str] = []
    for tmp_bm in (stage_baseline_temp_path(target), stage_baseline_temp_path(target).with_suffix(".sha256")):
        if tmp_bm.is_file():
            tmp_bm.unlink(missing_ok=True)
            cleaned_meta.append(tmp_bm.name)
    if getattr(args, "project", ""):
        proj = pathlib.Path(args.project).resolve()
        for meta_p in (sandbox_descriptor_path(proj, target), sandbox_descriptor_sha_path(proj, target), sandbox_exec_log_path(proj, target)):
            if meta_p.is_file():
                meta_p.unlink(missing_ok=True)
                cleaned_meta.append(meta_p.relative_to(proj).as_posix())
        mdir = mutation_ledger_dir(proj, target)
        if mdir.is_dir():
            shutil.rmtree(mdir, ignore_errors=True)
            cleaned_meta.append(mdir.relative_to(proj).as_posix())
    print(json.dumps({"status": "removed", "stage_dir": str(target), "cleaned_metadata": cleaned_meta}, indent=2))
    return 0


def cmd_exec_jailed(args: argparse.Namespace) -> int:
    """Execute a command strictly inside the integrity-sealed & live-re-probed OS jail persisted by 'gate.py stage --confidential'."""
    project = pathlib.Path(os.path.realpath(args.project))
    stage_dir = pathlib.Path(os.path.realpath(args.stage_dir))
    tmp_root = pathlib.Path(os.path.realpath(tempfile.gettempdir()))
    if not (stage_dir.is_dir() and stage_dir.is_relative_to(tmp_root) and stage_dir.name.startswith(("physgate_blind_", "physgate_examiner_"))):
        print(json.dumps({"status": "error", "message": f"Refusing invalid or non-stage directory: {stage_dir}"}))
        return 1
    cmd = list(args.command)
    if cmd and cmd[0] == "--":
        cmd = cmd[1:]
    if not cmd:
        print(json.dumps({"status": "error", "message": "No command provided (pass '-- <cmd...>')"}))
        return 1
    desc_path = sandbox_descriptor_path(project, stage_dir)
    sha_path = sandbox_descriptor_sha_path(project, stage_dir)
    if not (desc_path.is_file() and sha_path.is_file()):
        print(json.dumps({
            "status": "error",
            "message": f"Fail-closed: missing verified sandbox descriptor or integrity seal for {stage_dir.name}. Run 'gate.py stage --confidential' first.",
        }))
        return 1
    expected_sha = sha_path.read_text(encoding="utf-8").strip().split()[0]
    actual_sha = sha256_file(desc_path)
    if actual_sha != expected_sha:
        print(json.dumps({
            "status": "error",
            "message": "Fail-closed: sandbox descriptor SHA-256 mismatch (tampered after staging); refusing exec-jailed.",
        }))
        return 1
    desc = json.loads(desc_path.read_text(encoding="utf-8"))
    if os.path.realpath(str(desc.get("stage_dir") or "")) != str(stage_dir):
        print(json.dumps({"status": "error", "message": "Sandbox descriptor stage_dir mismatch"}))
        return 1
    # Re-hash EVERY staged file against the sealed manifest before launching any jailed command!
    for m_item in (desc.get("manifest") or []):
        m_rel = str(m_item.get("path") or "")
        m_exp = str(m_item.get("sha256") or "")
        m_path = (stage_dir / m_rel).resolve()
        if not (m_path.is_file() and m_path.is_relative_to(stage_dir)) or sha256_file(m_path) != m_exp:
            print(json.dumps({
                "status": "error",
                "message": f"Fail-closed: staged manifest file tampered or missing before exec-jailed: '{m_rel}'",
            }))
            return 1
    mode = desc.get("mode")

    # Mandatory live pre-exec re-probe: even if both JSON & seal were touched, verify the jail STILL blocks reading project & writing stage_dir!
    reprobe = project / ".physgate_local" / f".exec_reprobe_{secrets.token_hex(4)}"
    reprobe.parent.mkdir(parents=True, exist_ok=True)
    reprobe.write_text("physgate-live-reprobe\n", encoding="utf-8")
    try:
        if mode == "sandbox-exec":
            env_sb = dict(os.environ, TMPDIR=str(desc["sandbox_tmp"]), PYTHONDONTWRITEBYTECODE="1")
            r_leak = subprocess.run([desc["binary"], "-p", desc["profile"], "/bin/cat", str(reprobe)], cwd=stage_dir, env=env_sb, capture_output=True, text=True)
            r_ro = subprocess.run([desc["binary"], "-p", desc["profile"], "/usr/bin/touch", str(stage_dir / ".reprobe_ro")], cwd=stage_dir, env=env_sb, capture_output=True, text=True)
            net_failed = False
            if desc.get("network_denied"):
                r_net = subprocess.run(
                    [
                        desc["binary"], "-p", desc["profile"], sys.executable, "-c",
                        "import socket, errno; s=socket.socket(); s.settimeout(1.0)\n"
                        "try:\n s.connect(('1.1.1.1', 443))\nexcept PermissionError:\n print('NET_DENIED')\nexcept OSError as e:\n print('NET_DENIED' if e.errno in (errno.EPERM, errno.EACCES) else 'OTHER')\n",
                    ],
                    cwd=stage_dir, env=env_sb, capture_output=True, text=True,
                )
                net_failed = "NET_DENIED" not in r_net.stdout
            if r_leak.returncode == 0 or r_ro.returncode == 0 or net_failed:
                print(json.dumps({"status": "error", "message": "Fail-closed: live pre-exec sandbox-exec re-probe failed (jail or network deny weakened); aborting."}))
                return 1
            r = subprocess.run([desc["binary"], "-p", desc["profile"], *cmd], cwd=stage_dir, env=env_sb)
            _record_exec_receipt(project, stage_dir, expected_sha, str(mode), str(cmd[0]), r.returncode)
            return r.returncode
        if mode == "bwrap":
            r_leak = subprocess.run([*desc["argv_prefix"], "/bin/cat", str(reprobe)], cwd=stage_dir, capture_output=True, text=True)
            r_ro = subprocess.run([*desc["argv_prefix"], "/bin/sh", "-c", f"touch {shlex.quote(str(stage_dir / '.reprobe_ro'))} 2>/dev/null"], cwd=stage_dir, capture_output=True, text=True)
            if r_leak.returncode == 0 or r_ro.returncode == 0:
                print(json.dumps({"status": "error", "message": "Fail-closed: live pre-exec bwrap re-probe failed (jail weakened); aborting."}))
                return 1
            r = subprocess.run([*desc["argv_prefix"], *cmd], cwd=stage_dir)
            _record_exec_receipt(project, stage_dir, expected_sha, str(mode), str(cmd[0]), r.returncode)
            return r.returncode
        if mode in ("docker", "podman"):
            img = args.image or str(desc.get("probe_image") or "")
            if not img:
                print(json.dumps({"status": "error", "message": "No container image configured; pass --image <image>"}))
                return 1
            r_chk = subprocess.run(
                [*desc["argv_prefix"], img, "sh", "-c", f"test ! -e {shlex.quote(str(reprobe))} && (! touch /work/.reprobe_ro 2>/dev/null)"],
                capture_output=True, text=True, timeout=20,
            )
            if r_chk.returncode != 0:
                print(json.dumps({"status": "error", "message": f"Fail-closed: live pre-exec {mode} re-probe failed; aborting."}))
                return 1
            r = subprocess.run([*desc["argv_prefix"], img, *cmd])
            _record_exec_receipt(project, stage_dir, expected_sha, str(mode), str(cmd[0]), r.returncode)
            return r.returncode
        print(json.dumps({"status": "error", "message": f"Unsupported verified sandbox mode: {mode}"}))
        return 1
    finally:
        reprobe.unlink(missing_ok=True)


def _build_macos_deny_default_sbpl(
    project: pathlib.Path,
    stage_dir: pathlib.Path,
    sandbox_tmp: pathlib.Path,
    allow_network: bool,
) -> str:
    """Build a true (deny default) macOS Seatbelt profile allowing only OS runtimes + stage_dir + sandbox_tmp."""
    home_real = pathlib.Path(os.path.realpath(str(pathlib.Path.home())))
    py_real = os.path.realpath(sys.executable)
    candidates = [
        sys.prefix,
        sys.base_prefix,
        os.path.dirname(os.path.dirname(py_real)),
        *sys.path,
    ]
    sys_roots: set[str] = set()
    for raw in candidates:
        if not raw:
            continue
        rp = pathlib.Path(os.path.realpath(raw))
        if not rp.exists():
            continue
        rp_str = str(rp)
        if rp_str in ("/", "/Users", "/home", str(home_real)):
            continue
        if project.is_relative_to(rp) or rp.is_relative_to(project):
            continue
        if rp.is_relative_to(home_real / "Library") and "Python" not in rp.parts:
            continue
        sys_roots.add(rp_str)

    allow_roots = sorted(
        {
            "/System",
            "/usr",
            "/bin",
            "/sbin",
            "/dev",
            "/Library/Frameworks",
            "/private/var/db",
            "/private/etc",
        }
        | sys_roots
    )
    stage_real = os.path.realpath(str(stage_dir))
    tmp_real = os.path.realpath(str(sandbox_tmp))
    parent_literals = {"/"}
    for root in [*allow_roots, stage_real, tmp_real]:
        cur = pathlib.Path(root).parent
        while str(cur) != "/":
            parent_literals.add(str(cur))
            cur = cur.parent

    mach_services = [
        "com.apple.system.logger",
        "com.apple.system.opendirectoryd.libinfo",
        "com.apple.CoreServices.coreservicesd",
    ]
    if allow_network:
        mach_services.extend([
            "com.apple.SecurityServer",
            "com.apple.trustd.agent",
            "com.apple.SystemConfiguration.configd",
            "com.apple.networkd",
        ])
    mach_rule = "(allow mach-lookup " + " ".join(f'(global-name "{s}")' for s in mach_services) + ")"
    lines = [
        "(version 1)",
        "(deny default)",
        '(import "bsd.sb")',
        "(allow network*)" if allow_network else "(deny network*)",
        "(deny file-read-metadata)",
        "(allow process-exec process-fork)",
        "(allow sysctl-read)",
        mach_rule,
        '(allow file-ioctl (subpath "/dev"))',
        "(allow file-map-executable)",
    ]
    for lit in sorted(parent_literals):
        lines.append(f'(allow file-read-metadata file-read* (literal "{sbpl_escape(lit)}"))')
    for root in allow_roots:
        lines.append(f'(allow file-read-metadata file-read* (subpath "{sbpl_escape(root)}"))')
    lines.append('(deny file-read* file-read-metadata (literal "/etc/passwd") (literal "/private/etc/passwd") (literal "/etc/master.passwd") (literal "/private/etc/master.passwd"))')
    lines.append(f'(allow file-read-metadata file-read* (subpath "{sbpl_escape(stage_real)}"))')
    lines.append(f'(allow file-read-metadata file-read* file-write* (subpath "{sbpl_escape(tmp_real)}"))')
    lines.append(f'(deny file-read* file-read-metadata file-write* (subpath "{sbpl_escape(str(project))}"))')
    return "\n".join(lines) + "\n"


def cmd_stage(args: argparse.Namespace) -> int:
    project = pathlib.Path(os.path.realpath(args.project))
    stage_dir = pathlib.Path(os.path.realpath(tempfile.mkdtemp(prefix=f"physgate_{args.role}_")))
    manifest = []
    probe: pathlib.Path | None = None
    sibling_probe: pathlib.Path | None = None
    try:
        explicit_solvers: set[str] = set()
        for raw_s in (args.solvers or []):
            _, s_rel = check_safe_regular_file(project, raw_s)
            ext = pathlib.PurePosixPath(s_rel).suffix.lower()
            if ext not in EXAMINER_CODE_EXTS:
                raise PermissionError(
                    f"Role violation: --solver '{s_rel}' has disallowed extension '{ext or '(none)'}' "
                    f"(allowed code extensions: {', '.join(sorted(EXAMINER_CODE_EXTS))})"
                )
            explicit_solvers.add(s_rel)
        if args.role == "examiner" and not explicit_solvers:
            raise PermissionError("Role violation: --for examiner requires at least one explicit --solver <path>")

        test_helpers: set[str] = set()
        for raw_h in (getattr(args, "test_helpers", None) or []):
            _, h_rel = check_safe_regular_file(project, raw_h)
            ext = pathlib.PurePosixPath(h_rel).suffix.lower()
            if ext not in EXAMINER_CODE_EXTS or EXAMINER_DENIED_RE.search(h_rel):
                raise PermissionError(f"Role violation: --test-helper '{h_rel}' must be an allowed code module")
            if args.role == "blind" and not re.search(r"(^|/)tests/", h_rel):
                raise PermissionError(f"Role violation: --for blind --test-helper '{h_rel}' must reside under tests/ (cannot smuggle solver code)")
            test_helpers.add(h_rel)

        all_inputs = (
            list(args.files)
            + [s for s in (args.solvers or []) if s not in args.files]
            + [h for h in (getattr(args, "test_helpers", None) or []) if h not in args.files]
        )
        for raw in all_inputs:
            src, rel = check_safe_regular_file(project, raw)
            if args.role == "blind" and not (BLIND_ALLOWED_RE.search(rel) or rel in test_helpers):
                raise PermissionError(f"Role violation: --for blind refuses '{rel}' (only SPEC.md, tests/test_*.py, tests/conftest.py, and --test-helper under tests/ allowed)")
            if args.role == "examiner" and not examiner_allowed(rel, explicit_solvers, test_helpers):
                raise PermissionError(
                    f"Role violation: --for examiner positive allowlist refuses '{rel}' "
                    "(only SPEC.md, tests/test_*.py, tests/conftest.py, --test-helper, and declared --solver code allowed)"
                )
            dst = stage_dir / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
            manifest.append({"path": rel, "bytes": dst.stat().st_size, "sha256": sha256_file(dst)})

        cfg = load_paper_config(project)
        paper_confidential = str(cfg.get("mode") or "").lower() == "confidential"
        effective_confidential = bool(args.confidential) or paper_confidential

        sandbox_info: dict[str, object] = {"mode": "none"}
        if effective_confidential and args.allow_network:
            if not _require_human_tty("stage --confidential --allow-network"):
                shutil.rmtree(stage_dir, ignore_errors=True)
                return 1
            _log_bypass_override(project, "stage", "--allow-network", stage_dir.name)
        if effective_confidential:
            path_env = enriched_path()
            q_stage = shlex.quote(str(stage_dir))
            bwrap_bin = shutil.which("bwrap", path=path_env)
            docker_bin = shutil.which("docker", path=path_env)
            podman_bin = shutil.which("podman", path=path_env)
            sbx_bin = shutil.which("sandbox-exec", path=path_env)

            probe = project / ".physgate_local" / ".jail_probe"
            probe.parent.mkdir(parents=True, exist_ok=True)
            probe.write_text("physgate-jail-probe\n", encoding="utf-8")

            fd, sib_path = tempfile.mkstemp(prefix="physgate_sibling_probe_")
            os.close(fd)
            sibling_probe = pathlib.Path(os.path.realpath(sib_path))
            sibling_probe.write_text("physgate-sibling-probe\n", encoding="utf-8")

            diagnostics: list[str] = []
            fallback_template: dict[str, object] | None = None
            verified_descriptor: dict[str, object] | None = None
            verified = False

            # 1) Try Linux bubblewrap (live-probed read-only stage_dir + writable /tmp, project/sibling/net/Python probes).
            if bwrap_bin:
                bwrap_base = [
                    bwrap_bin, "--unshare-all", "--die-with-parent", "--new-session",
                    "--dev", "/dev", "--proc", "/proc",
                    "--tmpfs", "/tmp", "--setenv", "TMPDIR", "/tmp",
                    "--ro-bind", "/usr", "/usr", "--ro-bind", "/bin", "/bin",
                    "--ro-bind", "/lib", "/lib", "--ro-bind-try", "/lib64", "/lib64",
                ]
                for py_root in sorted({os.path.realpath(sys.prefix), os.path.realpath(sys.base_prefix)}):
                    if py_root and not py_root.startswith(("/usr", "/bin", "/lib")) and pathlib.Path(py_root).is_dir():
                        bwrap_base.extend(["--ro-bind", py_root, py_root])
                bwrap_base.extend(["--ro-bind", str(stage_dir), str(stage_dir), "--chdir", str(stage_dir)])
                if args.allow_network:
                    bwrap_base.insert(2, "--share-net")
                    bwrap_base.extend([
                        "--ro-bind-try", "/etc/ssl", "/etc/ssl",
                        "--ro-bind-try", "/etc/ca-certificates", "/etc/ca-certificates",
                        "--ro-bind-try", "/etc/resolv.conf", "/etc/resolv.conf",
                    ])
                r_ok = subprocess.run([*bwrap_base, "/bin/true"], capture_output=True, text=True)
                if r_ok.returncode == 0:
                    r_py = subprocess.run([*bwrap_base, sys.executable, "-c", "import math; print('OK')"], capture_output=True, text=True)
                    r_leak = subprocess.run([*bwrap_base, "/bin/cat", str(probe)], capture_output=True, text=True)
                    r_sib = subprocess.run([*bwrap_base, "/bin/cat", str(sibling_probe)], capture_output=True, text=True)
                    r_ro = subprocess.run([*bwrap_base, "/bin/sh", "-c", f"touch {shlex.quote(str(stage_dir / '.ro_probe'))} 2>/dev/null"], capture_output=True, text=True)
                    if r_leak.returncode == 0 or r_sib.returncode == 0:
                        raise RuntimeError("FATAL: bwrap leak probe read host/sibling file; aborting confidential stage")
                    if r_ro.returncode == 0:
                        raise RuntimeError("FATAL: bwrap allowed write to read-only stage_dir; aborting confidential stage")
                    if r_py.returncode != 0 or "OK" not in r_py.stdout:
                        diagnostics.append(f"bwrap Python runtime probe failed ({r_py.stderr.strip()[:120]})")
                    else:
                        net_ok = True
                        if not args.allow_network:
                            r_bnet = subprocess.run(
                                [
                                    *bwrap_base, sys.executable, "-c",
                                    "import socket; s=socket.socket(); s.settimeout(1.0)\n"
                                    "try:\n s.connect(('1.1.1.1', 443))\nexcept OSError:\n print('NET_DENIED')\n",
                                ],
                                capture_output=True, text=True,
                            )
                            net_ok = "NET_DENIED" in r_bnet.stdout
                        if not net_ok:
                            raise RuntimeError("FATAL: bwrap network deny probe failed; aborting confidential stage")
                        sandbox_info = {
                            "mode": "bwrap",
                            "policy": "deny-default-namespace-ro",
                            "probe_verified": True,
                            "ro_mount_verified": True,
                            "python_verified": True,
                            "sibling_blocked": True,
                            "network_denied": not args.allow_network,
                            "network_probe_verified": not args.allow_network,
                            "exec_command": f"gate.py exec-jailed --stage-dir {q_stage} --project {shlex.quote(str(project))} -- <cmd>",
                            "template": " ".join(shlex.quote(x) for x in bwrap_base) + " <cmd>",
                        }
                        verified_descriptor = {
                            "mode": "bwrap",
                            "stage_dir": str(stage_dir),
                            "role": args.role,
                            "network_denied": not args.allow_network,
                            "ro_mount_verified": True,
                            "argv_prefix": bwrap_base,
                        }
                        verified = True
                else:
                    diagnostics.append(f"bwrap unavailable ({r_ok.stderr.strip()[:120]})")
                    fallback_template = {
                        "mode": "bwrap",
                        "probe_verified": False,
                        "network_denied": not args.allow_network,
                        "note": "bwrap unprivileged namespaces unavailable on host; falling back.",
                        "template": f"bwrap --unshare-all --dev /dev --proc /proc --tmpfs /tmp --ro-bind /usr /usr --ro-bind /bin /bin --ro-bind /lib /lib --ro-bind-try /lib64 /lib64 --ro-bind {q_stage} {q_stage} --chdir {q_stage} <cmd>",
                    }

            # 2) Try macOS sandbox-exec with TRUE (deny default) SBPL + read-only stage_dir + live probes.
            if not verified and sbx_bin:
                sb_tmp = stage_dir / ".sandbox_tmp"
                sb_tmp.mkdir(parents=True, exist_ok=True)
                profile = _build_macos_deny_default_sbpl(project, stage_dir, sb_tmp, args.allow_network)
                env_sb = dict(os.environ, TMPDIR=str(sb_tmp), PYTHONDONTWRITEBYTECODE="1")
                r_syn = subprocess.run([sbx_bin, "-p", profile, "/usr/bin/true"], cwd=stage_dir, env=env_sb, capture_output=True, text=True)
                if r_syn.returncode != 0:
                    raise RuntimeError(f"FATAL: sandbox-exec default-deny profile failed syntax/run check (exit {r_syn.returncode}): {r_syn.stderr.strip()}")
                r_py = subprocess.run(
                    [sbx_bin, "-p", profile, sys.executable, "-c", "import math, json; print('OK')"],
                    cwd=stage_dir,
                    env=env_sb,
                    capture_output=True,
                    text=True,
                )
                if r_py.returncode != 0 or "OK" not in r_py.stdout:
                    raise RuntimeError(f"FATAL: sandbox-exec default-deny profile blocked Python runtime (exit {r_py.returncode}): {r_py.stderr.strip()[:160]}")
                r_ro = subprocess.run([sbx_bin, "-p", profile, "/usr/bin/touch", str(stage_dir / ".ro_probe")], cwd=stage_dir, env=env_sb, capture_output=True, text=True)
                if r_ro.returncode == 0:
                    raise RuntimeError("FATAL: sandbox-exec allowed write to read-only stage_dir; aborting confidential stage")
                r_tmpw = subprocess.run([sbx_bin, "-p", profile, "/usr/bin/touch", str(sb_tmp / ".tmp_probe")], cwd=stage_dir, env=env_sb, capture_output=True, text=True)
                if r_tmpw.returncode != 0:
                    raise RuntimeError(f"FATAL: sandbox-exec blocked write to sandbox_tmp: {r_tmpw.stderr.strip()}")
                (sb_tmp / ".tmp_probe").unlink(missing_ok=True)
                r_proj = subprocess.run([sbx_bin, "-p", profile, "/bin/cat", str(probe)], cwd=stage_dir, env=env_sb, capture_output=True, text=True)
                r_sib = subprocess.run([sbx_bin, "-p", profile, "/bin/cat", str(sibling_probe)], cwd=stage_dir, env=env_sb, capture_output=True, text=True)
                r_stat_sib = subprocess.run([sbx_bin, "-p", profile, sys.executable, "-c", f"import os; os.stat({str(sibling_probe)!r})"], cwd=stage_dir, env=env_sb, capture_output=True, text=True)
                if r_proj.returncode == 0 or r_sib.returncode == 0 or r_stat_sib.returncode == 0:
                    raise RuntimeError("FATAL: sandbox-exec default-deny leak probe read or stat'd project/sibling file; aborting confidential stage")
                home_real = pathlib.Path(os.path.realpath(str(pathlib.Path.home())))
                for sens_name in ("Library", ".ssh"):
                    sens_dir = home_real / sens_name
                    if sens_dir.is_dir():
                        r_sens = subprocess.run([sbx_bin, "-p", profile, "/bin/ls", str(sens_dir)], cwd=stage_dir, env=env_sb, capture_output=True, text=True)
                        if r_sens.returncode == 0:
                            raise RuntimeError(f"FATAL: sandbox-exec default-deny leak probe listed ~/{sens_name}; aborting confidential stage")
                net_probe_verified = False
                if not args.allow_network:
                    r_net = subprocess.run(
                        [
                            sbx_bin, "-p", profile, sys.executable, "-c",
                            "import socket, errno; s=socket.socket(); s.settimeout(1.0)\n"
                            "try:\n s.connect(('1.1.1.1', 443))\nexcept PermissionError:\n print('NET_DENIED')\nexcept OSError as e:\n print('NET_DENIED' if e.errno in (errno.EPERM, errno.EACCES) else f'OTHER:{e.errno}')\n",
                        ],
                        cwd=stage_dir,
                        env=env_sb,
                        capture_output=True,
                        text=True,
                    )
                    if "NET_DENIED" not in r_net.stdout:
                        raise RuntimeError(f"FATAL: sandbox-exec network deny probe did not return EPERM/EACCES: out={r_net.stdout.strip()} err={r_net.stderr.strip()}")
                    net_probe_verified = True
                mach_ipc_blocked = False
                if pathlib.Path("/usr/bin/pbpaste").is_file():
                    r_pb = subprocess.run([sbx_bin, "-p", profile, "/usr/bin/pbpaste"], cwd=stage_dir, env=env_sb, capture_output=True, text=True)
                    if r_pb.returncode == 0:
                        raise RuntimeError("FATAL: sandbox-exec allowed arbitrary clipboard Mach IPC (pbpaste); aborting confidential stage")
                    mach_ipc_blocked = True
                sandbox_info = {
                    "mode": "sandbox-exec",
                    "policy": "deny-default-sbpl-ro",
                    "probe_verified": True,
                    "ro_mount_verified": True,
                    "sibling_blocked": True,
                    "home_library_blocked": True,
                    "ssh_blocked": True,
                    "mach_ipc_blocked": mach_ipc_blocked,
                    "python_verified": True,
                    "network_denied": not args.allow_network,
                    "network_probe_verified": net_probe_verified,
                    "sandbox_tmp": str(sb_tmp),
                    "exec_command": f"gate.py exec-jailed --stage-dir {q_stage} --project {shlex.quote(str(project))} -- <cmd>",
                    "note": "Live-probed (deny default) SBPL mounts stage_dir read-only (writable TMPDIR=.sandbox_tmp), narrows process/Mach rules, blocks paper root, sibling temp/repos, ~/Library, ~/.ssh"
                    + (" + network (EPERM verified)." if not args.allow_network else " (network explicitly allowed for cloud CLI)."),
                    "profile": profile,
                }
                verified_descriptor = {
                    "mode": "sandbox-exec",
                    "stage_dir": str(stage_dir),
                    "role": args.role,
                    "binary": sbx_bin,
                    "profile": profile,
                    "sandbox_tmp": str(sb_tmp),
                    "network_denied": not args.allow_network,
                    "ro_mount_verified": True,
                }
                verified = True

            # 3) Try Docker/Podman with :ro mount + live probe (read /work, fail write /work, deny host/sibling, verify 0 routes in /proc/net/route).
            if not verified and (docker_bin or podman_bin):
                eng = "docker" if docker_bin else "podman"
                eng_bin = docker_bin or podman_bin
                r_info = subprocess.run([eng_bin, "info"], capture_output=True, text=True)
                daemon_ready = r_info.returncode == 0
                net_flag = "" if args.allow_network else "--network none "
                tmpl = f"{eng} run --rm {net_flag}--read-only --tmpfs /tmp:rw,size=256m --mount type=bind,source={q_stage},target=/work,readonly -w /work <image> <cmd>"
                if daemon_ready:
                    r_imgs = subprocess.run([eng_bin, "images", "--format", "{{.Repository}}:{{.Tag}}"], capture_output=True, text=True)
                    imgs = [ln.strip() for ln in r_imgs.stdout.splitlines() if ln.strip() and "<none>" not in ln]
                    probe_img = next((im for im in imgs if any(k in im for k in ("alpine", "busybox", "python", "debian", "ubuntu"))), imgs[0] if imgs else "")
                    if probe_img:
                        first_rel = manifest[0]["path"]
                        net_check = ' && test "$(wc -l < /proc/net/route)" -le 1' if not args.allow_network else ""
                        probe_script = (
                            f"test -r {shlex.quote('/work/' + str(first_rel))} && "
                            f"(! touch /work/.ro_probe 2>/dev/null) && "
                            f"test ! -e {shlex.quote(str(probe))} && "
                            f"test ! -e {shlex.quote(str(sibling_probe))}{net_check}"
                        )
                        docker_prefix = [
                            eng_bin, "run", "--rm",
                            *([] if args.allow_network else ["--network", "none"]),
                            "--read-only", "--tmpfs", "/tmp:rw,size=256m",
                            "--mount", f"type=bind,source={stage_dir},target=/work,readonly",
                            "-w", "/work",
                        ]
                        cmd = [*docker_prefix, probe_img, "sh", "-c", probe_script]
                        r_c = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
                        if r_c.returncode == 0:
                            sandbox_info = {
                                "mode": eng,
                                "policy": "container-ro-bind",
                                "daemon_ready": True,
                                "probe_image": probe_img,
                                "probe_verified": True,
                                "ro_mount_verified": True,
                                "sibling_blocked": True,
                                "network_denied": not args.allow_network,
                                "network_probe_verified": not args.allow_network,
                                "exec_command": f"gate.py exec-jailed --stage-dir {q_stage} --project {shlex.quote(str(project))} -- <cmd>",
                                "template": tmpl,
                            }
                            verified_descriptor = {
                                "mode": eng,
                                "stage_dir": str(stage_dir),
                                "role": args.role,
                                "probe_image": probe_img,
                                "network_denied": not args.allow_network,
                                "ro_mount_verified": True,
                                "argv_prefix": docker_prefix,
                            }
                            verified = True
                        else:
                            diagnostics.append(f"{eng} probe failed ({r_c.stderr.strip()[:120]})")
                    else:
                        diagnostics.append(f"{eng} daemon ready but no cached local image for live probe")
                else:
                    diagnostics.append(f"{eng} daemon not running")

                if not verified:
                    fallback_template = {
                        "mode": eng,
                        "policy": "container-ro-bind",
                        "daemon_ready": daemon_ready,
                        "probe_verified": False,
                        "network_denied": not args.allow_network,
                        "note": "Unverified container template (no live jail probe succeeded). Verify at GATE 4 and run 'gate.py unstage' afterward.",
                        "template": tmpl,
                    }

            if verified and verified_descriptor is not None:
                ensure_git_ignore(project)
                verified_descriptor["manifest"] = manifest
                desc_p = sandbox_descriptor_path(project, stage_dir)
                sha_p = sandbox_descriptor_sha_path(project, stage_dir)
                desc_text = json.dumps(verified_descriptor, indent=2, sort_keys=True) + "\n"
                atomic_write_text(desc_p, desc_text)
                desc_sha = sha256_bytes(desc_text.encode("utf-8"))
                atomic_write_text(sha_p, f"{desc_sha}  {desc_p.name}\n")
                sandbox_info["descriptor"] = desc_p.relative_to(project).as_posix()
                sandbox_info["descriptor_sha256"] = desc_sha

            if not verified:
                if args.allow_unverified_template and fallback_template is not None:
                    if not _require_human_tty("stage --allow-unverified-template"):
                        shutil.rmtree(stage_dir, ignore_errors=True)
                        return 1
                    _log_bypass_override(project, "stage", "--allow-unverified-template", stage_dir.name)
                    sandbox_info = fallback_template
                else:
                    detail = "; ".join(diagnostics) or "no supported OS sandbox binary found"
                    raise RuntimeError(
                        f"FATAL (fail-closed): No live-verified OS jail available for --confidential ({detail}). "
                        "Use Host Blank Sub-Agent (in-process), install/enable bwrap/docker/sandbox-exec, "
                        "or pass --allow-unverified-template if manually running the container template."
                    )
        # Pin hash-sealed baseline manifest OUTSIDE stage_dir for ALL examiner stages (both open & confidential, initialized or not!)
        if args.role == "examiner":
            _write_stage_baseline_manifest(project, stage_dir, manifest)
    except Exception as exc:
        shutil.rmtree(stage_dir, ignore_errors=True)
        print(json.dumps({"status": "error", "message": str(exc)}))
        return 1
    finally:
        for p_tmp in (probe, sibling_probe):
            if p_tmp is not None and p_tmp.exists():
                try:
                    p_tmp.unlink()
                except OSError:
                    pass

    print(json.dumps({
        "status": "staged",
        "role": args.role,
        "stage_dir": str(stage_dir),
        "manifest": manifest,
        "confidential": effective_confidential,
        "confidential_from_paper_config": (not args.confidential) and paper_confidential,
        "sandbox": sandbox_info,
    }, indent=2))
    return 0


def cmd_demo(_args: argparse.Namespace) -> int:
    """Zero-side-effect single-command mechanical walkthrough of the PhysGate lifecycle in an isolated temp directory."""
    gate_self = pathlib.Path(__file__).resolve()
    td = pathlib.Path(tempfile.mkdtemp(prefix="physgate_demo_"))
    stage_dir = ""
    try:
        paper = td / "demo_paper"
        paper.mkdir()
        def _step(title: str, argv: list[str]) -> subprocess.CompletedProcess[str]:
            r = subprocess.run([sys.executable, str(gate_self), *argv], capture_output=True, text=True)
            print(f"[demo] {title}: rc={r.returncode}")
            if r.returncode != 0:
                raise RuntimeError(f"Demo step failed ({title}): {r.stdout}{r.stderr}")
            return r

        _step("1/7 Init isolated paper folder", ["init", "--lang", "en", "--level", "beginner", "--mode", "open", "--project", str(paper)])
        _step("2/7 Create isolated task 'radiative-demo'", ["task", "new", "radiative-demo", "--project", str(paper)])
        tdir = paper / "physgate/radiative-demo"
        (tdir / "DESIGN.md").write_text("# DESIGN.md\nSingle-layer radiative equilibrium $T_e = (S_0(1-\\alpha)/(4\\sigma))^{1/4}$.\n", encoding="utf-8")
        (tdir / "tests/test_physics.py").write_text(
            "import math\nfrom src.demo_solver import emission_temp\n\n"
            "# physgate-tier: analytical\n"
            "def test_pc01_earth_te():\n"
            "    te = emission_temp(1361.0, 0.30)\n"
            "    expected = (1361.0 * 0.70 / (4.0 * 5.670374419e-8)) ** 0.25\n"
            "    assert math.isclose(te, expected, rel_tol=1e-12, abs_tol=1e-12)\n",
            encoding="utf-8",
        )
        r_lk = _step("3/7 AST-audit & SHA-256 lock tests BEFORE solver exists (--solver-absent)", ["lock", "physgate/radiative-demo/tests/test_physics.py", "--solver-absent", "src/demo_solver.py", "--project", str(paper)])
        t_sha = json.loads(r_lk.stdout)["sha256"]
        (tdir / "SPEC.md").write_text(f"# SPEC.md\n- **Locked Test Suite**: `physgate/radiative-demo/tests/test_physics.py` | **SHA-256**: `{t_sha}`\n", encoding="utf-8")
        (paper / "src").mkdir()
        (paper / "src/demo_solver.py").write_text(
            "SIGMA = 5.670374419e-8\n"
            "def emission_temp(s0: float, alpha: float) -> float:\n"
            "    flux = s0 * (1.0 - alpha) / 4.0\n"
            "    return (flux / SIGMA) ** 0.25\n",
            encoding="utf-8",
        )
        _step("4/7 Verify SHA-256 lock & run locked physics suite", ["test", "--project", str(paper)])
        r_st = _step("5/7 Stage isolated Examiner directory", ["stage", "--for", "examiner", "--project", str(paper), "--solver", "src/demo_solver.py", "physgate/radiative-demo/SPEC.md", "physgate/radiative-demo/tests/test_physics.py"])
        stage_dir = json.loads(r_st.stdout)["stage_dir"]
        mut_p = pathlib.Path(stage_dir) / "m1_drop4.py"
        mut_p.write_text(
            "SIGMA = 5.670374419e-8\n"
            "def emission_temp(s0: float, alpha: float) -> float:\n"
            "    flux = s0 * (1.0 - alpha)\n"
            "    return (flux / SIGMA) ** 0.25\n",
            encoding="utf-8",
        )
        r_mut = _step("6/7 Inject physics mutant (drop 1/4 factor) -> live KILLED", ["mutate-check", "--stage-dir", stage_dir, "--solver", "src/demo_solver.py", "--mutant", "m1_drop4.py", "--test-file", "physgate/radiative-demo/tests/test_physics.py", "--project", str(paper)])
        verdict = json.loads(r_mut.stdout)["verdict"]
        _step("7/7 Cleanup stage & inspect live task progress", ["unstage", stage_dir, "--project", str(paper)])
        stage_dir = ""
        r_stat = _step("Status table", ["status", "--project", str(paper)])
        print(r_stat.stdout.strip())
        print(f"[demo] Complete! Locked SHA-256={t_sha[:12]}..., mutant verdict={verdict}. Next step in a real paper: run '/physgate-init' in your paper folder.")
        return 0
    finally:
        if stage_dir:
            subprocess.run([sys.executable, str(gate_self), "unstage", stage_dir], capture_output=True)
        shutil.rmtree(td, ignore_errors=True)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(prog="gate.py", description="PhysGate deterministic helper")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init")
    p_init.add_argument("--lang", choices=("zh", "en"), default="en")
    p_init.add_argument("--level", choices=("beginner", "experienced"), default="experienced")
    p_init.add_argument("--mode", choices=("open", "confidential"), default="open")
    p_init.add_argument("--task", default="")
    p_init.add_argument("--project", default=".")
    p_init.set_defaults(fn=cmd_init)

    p_task = sub.add_parser("task")
    p_task.add_argument("action", choices=("list", "new", "use"))
    p_task.add_argument("slug", nargs="?", default="")
    p_task.add_argument("--project", default=".")
    p_task.set_defaults(fn=cmd_task)

    p_lock = sub.add_parser("lock")
    p_lock.add_argument("test_files", nargs="+")
    p_lock.add_argument("--task", default="")
    p_lock.add_argument("--tier", choices=tuple(TOLERANCE_TIER_CEILINGS.keys()), default="")
    p_lock.add_argument("--allow-single-grid-pde", action="store_true")
    p_lock.add_argument("--solver-absent", dest="solver_absent", action="append", default=[])
    p_lock.add_argument("--allow-existing-solver", action="store_true")
    p_lock.add_argument("--project", default=".")
    p_lock.set_defaults(fn=cmd_lock)

    p_gd = sub.add_parser("guide")
    p_gd.add_argument("--lang", choices=("en", "zh"), default="en")
    p_gd.set_defaults(fn=cmd_guide)

    p_at = sub.add_parser("audit-tolerances")
    p_at.add_argument("test_files", nargs="+")
    p_at.add_argument("--tier", choices=tuple(TOLERANCE_TIER_CEILINGS.keys()), default="")
    p_at.add_argument("--project", default=".")
    p_at.set_defaults(fn=cmd_audit_tolerances)

    p_asv = sub.add_parser("audit-solver")
    p_asv.add_argument("solver_files", nargs="+")
    p_asv.add_argument("--project", default=".")
    p_asv.set_defaults(fn=cmd_audit_solver)

    p_stat = sub.add_parser("status")
    p_stat.add_argument("--json", action="store_true")
    p_stat.add_argument("--project", default=".")
    p_stat.set_defaults(fn=cmd_status)

    p_ver = sub.add_parser("verify")
    p_ver.add_argument("--task", default="")
    p_ver.add_argument("--all", action="store_true")
    p_ver.add_argument("--project", default=".")
    p_ver.set_defaults(fn=cmd_verify)

    p_vs = sub.add_parser("verify-spec")
    p_vs.add_argument("spec")
    p_vs.add_argument("--project", default=".")
    p_vs.set_defaults(fn=cmd_verify_spec)

    p_cc = sub.add_parser("cross-check")
    p_cc.add_argument("--main", required=True)
    p_cc.add_argument("--ref", required=True)
    p_cc.add_argument("--oracle", default="")
    p_cc.add_argument("--tier", choices=tuple(TOLERANCE_TIER_CEILINGS.keys()), required=True)
    p_cc.add_argument("--rtol", type=float, default=1e-6)
    p_cc.add_argument("--atol", type=float, default=1e-12)
    p_cc.add_argument("--project", default=".")
    p_cc.set_defaults(fn=cmd_cross_check)

    p_as = sub.add_parser("audit-seal")
    p_as.add_argument("report")
    p_as.add_argument("--task", default="")
    p_as.add_argument("--check", action="store_true")
    p_as.add_argument("--force-override-reason", default="")
    p_as.add_argument("--project", default=".")
    p_as.set_defaults(fn=cmd_audit_seal)

    p_ai = sub.add_parser("audit-import")
    p_ai.add_argument("--stage-dir", required=True)
    p_ai.add_argument("--source-name", default="AUDIT_REPORT.md")
    p_ai.add_argument("--exam-file", default="")
    p_ai.add_argument("--allow-no-exam", action="store_true")
    p_ai.add_argument("--dest", required=True)
    p_ai.add_argument("--task", default="")
    p_ai.add_argument("--require-min-kills", type=int, default=3)
    p_ai.add_argument("--examiner-engine", choices=("host-subagent", "distinct-cli"), required=True)
    p_ai.add_argument("--examiner-family", default="")
    p_ai.add_argument("--main-family", default="")
    p_ai.add_argument("--ack-same-family", action="store_true")
    p_ai.add_argument("--allow-unattested-cli", action="store_true")
    p_ai.add_argument("--force-override-reason", default="")
    p_ai.add_argument("--project", default=".")
    p_ai.set_defaults(fn=cmd_audit_import)

    p_ho = sub.add_parser("holdout")
    p_ho.add_argument("--project", default=".")
    p_ho.set_defaults(fn=cmd_holdout)

    p_g5c = sub.add_parser("gate5-challenge")
    p_g5c.add_argument("--task", default="")
    p_g5c.add_argument("--project", default=".")
    p_g5c.set_defaults(fn=cmd_gate5_challenge)

    p_g5x = sub.add_parser("close-gate5")
    p_g5x.add_argument("report")
    p_g5x.add_argument("--confirm-token", default="")
    p_g5x.add_argument("--interactive", action="store_true")
    p_g5x.add_argument("--solver", dest="solvers", action="append", default=[])
    p_g5x.add_argument("--task", default="")
    p_g5x.add_argument("--project", default=".")
    p_g5x.set_defaults(fn=cmd_close_gate5)

    p_vx = sub.add_parser("verify-xray")
    p_vx.add_argument("xray")
    p_vx.add_argument("--source", required=True)
    p_vx.add_argument("--allow-bugs", action="store_true")
    p_vx.add_argument("--project", default=".")
    p_vx.set_defaults(fn=cmd_verify_xray)

    p_ts = sub.add_parser("test")
    p_ts.add_argument("test_path", nargs="?", default="")
    p_ts.add_argument("--task", default="")
    p_ts.add_argument("--no-verify", action="store_true")
    p_ts.add_argument("--canary", default="", help="Python solver path to sabotage in a temp copy to verify tests fail without live solver execution")
    p_ts.add_argument("--project", default=".")
    p_ts.set_defaults(fn=cmd_test)

    p_si = sub.add_parser("spec-init")
    p_si.add_argument("output", nargs="?", default="physics.yaml")
    p_si.add_argument("--template", choices=("physics", "geoscience-data"), default="physics")
    p_si.add_argument("--force", action="store_true")
    p_si.add_argument("--project", default=".")
    p_si.set_defaults(fn=cmd_spec_init)

    p_sv = sub.add_parser("spec-validate")
    p_sv.add_argument("spec_file")
    p_sv.add_argument("--project", default=".")
    p_sv.set_defaults(fn=cmd_spec_validate)

    p_scm = sub.add_parser("spec-compile")
    p_scm.add_argument("spec_file")
    p_scm.add_argument("--out", required=True)
    p_scm.add_argument("--project", default=".")
    p_scm.set_defaults(fn=cmd_spec_compile)

    p_bd = sub.add_parser("bundle")
    p_bd.add_argument("--task", default="")
    p_bd.add_argument("--solver", required=True)
    p_bd.add_argument("--test-file", default="")
    p_bd.add_argument("--exam-file", default="")
    p_bd.add_argument("--mutant", dest="mutants", action="append", default=[])
    p_bd.add_argument("--out", default="")
    p_bd.add_argument("--project", default=".")
    p_bd.set_defaults(fn=cmd_bundle)

    p_rp = sub.add_parser("replay")
    p_rp.add_argument("bundle_dir")
    p_rp.set_defaults(fn=cmd_replay)

    p_mc = sub.add_parser("mutate-check")
    p_mc.add_argument("--stage-dir", required=True)
    p_mc.add_argument("--solver", required=True)
    p_mc.add_argument("--mutant", required=True)
    p_mc.add_argument("--test-file", required=True)
    p_mc.add_argument("--project", default="")
    p_mc.add_argument("--timeout", type=float, default=30.0)
    p_mc.set_defaults(fn=cmd_mutate_check)

    p_sc = sub.add_parser("strip-comments")
    p_sc.add_argument("source_file")
    p_sc.add_argument("--out", default="")
    p_sc.add_argument("--project", default=".")
    p_sc.set_defaults(fn=cmd_strip_comments)

    p_pk = sub.add_parser("packs")
    p_pk.add_argument("--project", default=".")
    p_pk.add_argument("--validate", default="")
    p_pk.add_argument("--topic", default="")
    p_pk.add_argument("--query", default="")
    p_pk.add_argument("--all", action="store_true")
    p_pk.set_defaults(fn=cmd_packs)

    p_pr = sub.add_parser("probe-cli")
    p_pr.set_defaults(fn=cmd_probe_cli)

    p_doc = sub.add_parser("doctor")
    p_doc.add_argument("--json", action="store_true")
    p_doc.add_argument("--project", default=".")
    p_doc.set_defaults(fn=cmd_doctor)

    p_demo = sub.add_parser("demo")
    p_demo.set_defaults(fn=cmd_demo)

    p_st = sub.add_parser("stage")
    p_st.add_argument("--for", dest="role", choices=("blind", "examiner"), required=True)
    p_st.add_argument("--confidential", action="store_true")
    p_st.add_argument("--allow-network", action="store_true")
    p_st.add_argument("--allow-unverified-template", action="store_true")
    p_st.add_argument("--solver", dest="solvers", action="append", default=[])
    p_st.add_argument("--test-helper", dest="test_helpers", action="append", default=[])
    p_st.add_argument("--project", default=".")
    p_st.add_argument("files", nargs="+")
    p_st.set_defaults(fn=cmd_stage)

    p_ej = sub.add_parser("exec-jailed")
    p_ej.add_argument("--stage-dir", required=True)
    p_ej.add_argument("--project", default=".")
    p_ej.add_argument("--image", default="")
    p_ej.add_argument("command", nargs=argparse.REMAINDER)
    p_ej.set_defaults(fn=cmd_exec_jailed)

    p_us = sub.add_parser("unstage")
    p_us.add_argument("stage_dir")
    p_us.add_argument("--project", default="")
    p_us.set_defaults(fn=cmd_unstage)

    args = p.parse_args()
    try:
        return args.fn(args)
    except ValueError as exc:
        print(json.dumps({"status": "error", "message": str(exc)}, indent=2))
        return 1


if __name__ == "__main__":
    sys.exit(main())
