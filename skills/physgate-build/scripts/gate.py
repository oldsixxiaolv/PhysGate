#!/usr/bin/env python3
"""PhysGate zero-dependency stdlib engine: paper init, per-task isolation, multi-file test locking, packs, isolated staging, verbatim audit sealing, mutation replay, and comment stripping."""

from __future__ import annotations

import argparse
import ast
import csv
import datetime
import difflib
import importlib.util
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

_SCRIPTS_DIR = str(pathlib.Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from ast_audits import (
    PACK_CHECK_BLOCK_RE,
    _audit_pack_check_ast,
    _count_solver_self_aborts,
    _is_python_stub_only,
    audit_pde_multigrid_ast,
    audit_solver_safety,
    audit_test_tolerances,
    count_real_test_assertions,
    strip_generic_comments,
    strip_python_comments_and_docstrings,
)
from common import (
    GUARDRAIL_END,
    GUARDRAIL_FILES,
    GUARDRAIL_START,
    KEBAB_RE,
    TOLERANCE_TIER_CEILINGS,
    VERSION,
    _is_interactive_stdin,
    _require_human_tty,
    atomic_write_text,
    check_safe_regular_file,
    enriched_path,
    ensure_git_ignore,
    sha256_bytes,
    sha256_file,
    user_packs_dir,
    verify_lockfile,
)
from mutations import (
    _run_canary_liveness_check,
    _sabotage_python_solver_canary,
    run_semantic_mutation_suite,
)
from pack_registry import (
    find_packs_dir,
    load_pack_catalog,
    render_pack_starter_spec,
)
from sandbox import (
    _build_macos_deny_default_sbpl,
    _run_pack_check_sandboxed,
    detect_sandboxes,
    live_probe_sandbox,
)
from sarif import (
    build_sarif_report,
    findings_from_audit_solver,
    findings_from_audit_tolerances,
    findings_from_semantic_mutations,
    findings_from_spec_validate,
)

# Preserve module-scope backward-compatible canary re-exports while keeping 0 unused imports.
_COMPAT_CANARY_EXPORTS = (_sabotage_python_solver_canary, _run_canary_liveness_check)

REL_LINK_RE = re.compile(r'(?:\]\(|src=["\'])(\.\.?/[^)"\'#\s]+)')
LEAKED_PATH_RE = re.compile(r"(?:^|[\s(`\"'])(?:/Users/[^\s`\"')]+|/home/[^\s`\"')]+|[A-Za-z]:\\Users\\[^\s`\"')]+)")
REQUIRED_PACK_KEYS = ("topic", "slug", "kind", "title", "summary", "keywords", "author")
BLIND_ALLOWED_RE = re.compile(r"(^|/)(?:SPEC\.md|physics\.ya?ml)$|(^|/)tests/(?:test_[^/]+\.py|conftest\.py)$")
EXAMINER_CODE_EXTS = {".py", ".f90", ".f95", ".f", ".for", ".c", ".cc", ".cpp", ".h", ".hpp", ".jl", ".rs", ".m"}
EXAMINER_DENIED_RE = re.compile(r"(^|/)\.physgate_local(/|$)|(^|/)DESIGN\.md$|(^|/)AUDIT_REPORT\.md$")
STAGE7_SECTION_RE = re.compile(r"^##\s+5\.\s+Stage\s+7\b.*?(?=^##\s+|\Z)", re.MULTILINE | re.DOTALL)
GATE5_CONFIRM_RE = re.compile(r"^\s*[-*]?\s*(?:\*\*)?Human-Confirmed:\s*YES\b", re.MULTILINE | re.IGNORECASE)
AUDIT_SEC13_END_RE = re.compile(r"^##\s+[45]\.\s+", re.MULTILINE)


PG5_TOKEN_RE = re.compile(r"\bPG5-[0-9A-F]{12}\b")
CODE_LINE_REF_RE = re.compile(r"`?([A-Za-z0-9_./-]+\.(?:py|f90|f95|c|cc|cpp|h|hpp|jl|rs|m)):(\d+)`?")
LIB_TABLE_HDR_RE = re.compile(
    r"^\|\s*Call\s*\|\s*`?file:line`?\s*\|\s*Axis[^|\n]*\|\s*Sign[^|\n]*\|\s*Boundary[^|\n]*\|\s*dtype[^|\n]*\|\s*NaN[^|\n]*\|$",
    re.MULTILINE | re.IGNORECASE,
)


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


def guardrail_block(lang: str, mode: str, profile: str = "default", quiet_focus: bool = False) -> str:
    lines = [
        GUARDRAIL_START,
        "## PhysGate Paper Workspace Guardrails",
        "",
    ]
    if quiet_focus:
        lines.append("- **Quiet Focus**: Do **NOT** auto-trigger non-`physgate-*` skills; invoke them only when explicitly named by the researcher.")
    lines.extend([
        "- **Physics Spec Standard**: Define physical contracts in `physics.yaml` and lock atomically with `physgate lock physics.yaml` (or `--baseline` for brownfield repos); never modify SHA-256 locked tests while editing solver code.",
        "- **Task Isolation**: Scope each task to `physgate/<task-slug>/` with its own `.physgate_local/tasks/<task-slug>/` lockfile; never alter the paper's `src/`/`data/` layout or carry assumptions/units across tasks.",
        f"- **Defaults**: Profile=`{profile}` | Language=`{lang}` | Mode=`{mode}` | QuietFocus=`{'on' if quiet_focus else 'off'}` (`.physgate_local/paper.json`; `confidential` enables Confidential Mode for all tasks).",
        GUARDRAIL_END,
    ])
    return "\n".join(lines)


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
PHYSICS_SPEC_SEAL_RE = re.compile(r"-\s+\*\*Physics-Spec\*\*:\s*`([^`\n]+)`\s*\(([0-9a-fA-F]{64})\)")
CLOSURE_DIGEST_RE = re.compile(r"Closure-Digest:\s*(PG5SHA256-[0-9A-Fa-f]{64})\b")
DISTINCT_EXAMINER_CLI_ALLOWLIST = frozenset({"codex", "claude", "gemini", "opencode", "grok", "deepseek", "qwen", "ollama", "aider", "llm"})


def _log_bypass_override(project: pathlib.Path, command: str, flag: str, detail: str = "") -> None:
    """Append an explicit tamper-visible audit record whenever a bypass/escape flag is invoked (fails loud on I/O error)."""
    log_p = project / ".physgate_local" / "audit_overrides.jsonl"
    log_p.parent.mkdir(parents=True, exist_ok=True)
    with log_p.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"event": "bypass_flag", "command": command, "flag": flag, "detail": detail}) + "\n")


def extract_stage7_body(audit_text: str) -> str:
    """Extract canonical ## 5. Stage 7 body excluding trailing Sealed-Solvers, Physics-Spec, and Human-Confirmed closure lines."""
    m = STAGE7_SECTION_RE.search(audit_text)
    if not m:
        return ""
    kept: list[str] = []
    for ln in m.group(0).splitlines():
        s = ln.strip()
        if s.startswith(("- **Sealed-Solvers**:", "- **Physics-Spec**:")) or GATE5_CONFIRM_RE.search(s):
            continue
        kept.append(ln.rstrip())
    return "\n".join(kept).rstrip() + "\n"


def compute_closure_digest(
    test_pairs: list[tuple[str, str]],
    solver_pairs: list[tuple[str, str]],
    spec_sha: str,
    sec13_sha: str,
    sec5_sha: str = "",
    physics_sha: str = "",
) -> str:
    """Full 256-bit (64-hex) SHA-256 Stage 7 closure digest binding ALL locked tests + SPEC.md + ALL sealed solvers + Sections 1-3 + Section 5 (+ physics.yaml when present)."""
    norm_tests = ",".join(f"{k}:{v.lower()}" for k, v in sorted(test_pairs))
    norm_solvers = ",".join(f"{k}:{v.lower()}" for k, v in sorted(solver_pairs))
    payload = f"{norm_tests}|{spec_sha.lower()}|{norm_solvers}|{sec13_sha.lower()}|{sec5_sha.lower()}"
    if physics_sha:
        payload += f"|{physics_sha.lower()}"
    return f"PG5SHA256-{sha256_bytes(payload.encode('utf-8')).lower()}"


def _find_physics_yaml(project: pathlib.Path, slug: str = "") -> pathlib.Path | None:
    """Return task-scoped or project-root physics.yaml/.yml if present."""
    candidates: list[pathlib.Path] = []
    if slug:
        tdir = project / "physgate" / slug
        candidates.extend([tdir / "physics.yaml", tdir / "physics.yml"])
    candidates.extend([project / "physics.yaml", project / "physics.yml"])
    for cand in candidates:
        if cand.is_file():
            return cand
    return None


def _verify_physics_spec_seal(project: pathlib.Path, sec7_text: str) -> tuple[str, bool]:
    """Verify optional '- **Physics-Spec**: `<rel>` (<sha256>)' binding in Stage 7. Returns (verified_sha_or_empty, tampered)."""
    m_ps = PHYSICS_SPEC_SEAL_RE.search(sec7_text)
    if not m_ps:
        return "", False
    rel_ps, exp_ps_sha = m_ps.group(1), m_ps.group(2).lower()
    try:
        ps_src, _ = check_safe_regular_file(project, rel_ps)
        act_ps_sha = sha256_file(ps_src).lower()
    except Exception:
        return "", True
    if act_ps_sha != exp_ps_sha:
        return "", True
    return act_ps_sha, False


def verify_standalone_audit_closed(project: pathlib.Path, audit_path: pathlib.Path) -> bool:
    """Verify whether a standalone root AUDIT_REPORT.md has a valid, untampered Gate 5 closure."""
    if not audit_path.is_file():
        return False
    audit_text = audit_path.read_text(encoding="utf-8", errors="ignore")
    lockfile = lockfile_for(project, "")
    lock_status, l_entries = verify_lockfile(project, lockfile)
    if lock_status != "ok":
        return False
    seal_path = audit_seal_path(project, "")
    if not seal_path.is_file():
        return False
    exp_seal = seal_path.read_text(encoding="utf-8").strip().split()[0]
    sec13_sha = sha256_bytes(extract_audit_sections13(audit_text).encode("utf-8"))
    if sec13_sha != exp_seal:
        return False
    ch_sha_path = gate5_challenge_path(project, "").with_suffix(".sha256")
    if not ch_sha_path.is_file():
        return False
    exp_ch_sha = ch_sha_path.read_text(encoding="utf-8").strip().split()[0].lower()
    _, has_gate5 = gate5_confirmed(audit_text, required_challenge="", require_pg5_token=True)
    if not has_gate5:
        return False
    m_s7 = STAGE7_SECTION_RE.search(audit_text)
    if not m_s7:
        return False
    sec7 = m_s7.group(0)
    toks_found = re.findall(r"\bPG5-[0-9A-Fa-f]{12}\b", sec7)
    if not any(sha256_bytes(t.encode("utf-8")).lower() == exp_ch_sha for t in toks_found):
        return False
    solver_seal = closed_solvers_path(project, "")
    if solver_seal.is_file():
        s_st, _ = verify_lockfile(project, solver_seal)
        if s_st != "ok":
            return False
    m_cd = CLOSURE_DIGEST_RE.search(sec7)
    sealed_loc = SEALED_SOLVER_RE.findall(sec7)
    if not (m_cd and sealed_loc):
        return False
    phys_sha, phys_tampered = _verify_physics_spec_seal(project, sec7)
    if phys_tampered:
        return False
    t_pairs = [(str(e["file"]), str(e["actual"])) for e in l_entries if e.get("actual")]
    s_pairs = [(p_rel, p_sha.lower()) for p_rel, p_sha in sealed_loc]
    spec_p = project / "SPEC.md"
    spec_sha = sha256_file(spec_p) if spec_p.is_file() else ""
    sec5_sha = sha256_bytes(extract_stage7_body(audit_text).encode("utf-8"))
    exp_cd = compute_closure_digest(t_pairs, s_pairs, spec_sha, sec13_sha, sec5_sha, physics_sha=phys_sha)
    if m_cd.group(1) != exp_cd:
        return False
    return not validate_stage7_tables(project, sec7)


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
    has_physics_yaml = (tdir / "physics.yaml").is_file() or (tdir / "physics.yml").is_file()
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
                    phys_sha_loc, phys_tamp_loc = _verify_physics_spec_seal(project, sec7_loc)
                    if phys_tamp_loc:
                        is_tampered = True
                        has_gate5 = False
                    elif m_cd_loc and sealed_loc:
                        _, l_entries_loc = verify_lockfile(project, lockfile)
                        t_pairs_loc = [(str(e["file"]), str(e["actual"])) for e in l_entries_loc if e.get("actual")]
                        s_pairs_loc = [(p_rel, p_sha.lower()) for p_rel, p_sha in sealed_loc]
                        spec_sha_loc = sha256_file(spec_path) if spec_path.is_file() else ""
                        sec13_sha_loc = sha256_bytes(extract_audit_sections13(audit_text).encode("utf-8"))
                        sec5_sha_loc = sha256_bytes(extract_stage7_body(audit_text).encode("utf-8"))
                        exp_cd_loc = compute_closure_digest(t_pairs_loc, s_pairs_loc, spec_sha_loc, sec13_sha_loc, sec5_sha_loc, physics_sha=phys_sha_loc)
                        if m_cd_loc.group(1) != exp_cd_loc:
                            is_tampered = True
                            has_gate5 = False
                    else:
                        has_gate5 = False
        else:
            # An unconsumed gate5_challenge.txt means close-gate5 has NOT been run by the human yet; never mark closed.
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
                phys_sha_fc, phys_tamp_fc = _verify_physics_spec_seal(project, sec7_fc)
                if phys_tamp_fc:
                    is_tampered = True
                    has_gate5 = False
                elif not (test_pairs_fc and spec_sha_fc and sealed_pairs and m_cd):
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
                        expected_cd = compute_closure_digest(test_pairs_fc, verified_pairs, spec_sha_fc, sec13_sha_fc, sec5_sha_fc, physics_sha=phys_sha_fc)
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
    elif (has_spec or has_physics_yaml) and (has_local_lock or has_spec_lock):
        stage, label = "locked", "Tests Locked (physics.yaml ✓)" if has_physics_yaml else "Tests Locked (Stage 3b-4)"
    elif has_design or has_physics_yaml:
        stage, label = "designed", "Spec Drafted (physics.yaml)" if (has_physics_yaml and not has_design) else "Designed (Stage 2)"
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
            "physics_yaml": has_physics_yaml,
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
    profile = "strict" if getattr(args, "strict", False) else str(getattr(args, "profile", "default") or "default")
    quiet_focus = bool(getattr(args, "quiet_focus", False))
    cfg.update({
        "version": VERSION,
        "initialized": True,
        "profile": profile,
        "quiet_focus": quiet_focus,
        "language": args.lang,
        "experience": args.level,
        "mode": args.mode,
        "active_task": active,
    })
    save_paper_config(project, cfg)
    block = guardrail_block(args.lang, args.mode, profile=profile, quiet_focus=quiet_focus)
    all_clients = bool(getattr(args, "all_clients", False))
    guardrails: dict[str, str] = {}
    for name in GUARDRAIL_FILES:
        target = project / name
        if name == "AGENTS.md" or all_clients or target.is_file():
            guardrails[name] = upsert_guardrail(target, block)
        else:
            guardrails[name] = "skipped_absent"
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




def _collect_spec_solver_files(spec_data: dict[str, object]) -> list[str]:
    """Collect declared solver paths from target.solver_file and target.solver_files (deduplicated, order-preserving)."""
    target = spec_data.get("target")
    if not isinstance(target, dict):
        return []
    out: list[str] = []
    sf = target.get("solver_file")
    if isinstance(sf, str) and sf.strip():
        out.append(sf.strip())
    sfs = target.get("solver_files")
    if isinstance(sfs, list):
        for item in sfs:
            if isinstance(item, str) and item.strip():
                out.append(item.strip())
    return list(dict.fromkeys(out))


def _physics_spec_allows_float32(project: pathlib.Path, solver_rels: list[str] | None = None, slug: str = "") -> bool:
    """Return True if an applicable project or task physics.yaml explicitly declares numerics.allow_float32: true."""
    ps = _load_physics_spec_module()
    rel_set = {pathlib.PurePosixPath(r).as_posix() for r in (solver_rels or [])}
    candidates: list[tuple[pathlib.Path, bool]] = []
    if slug:
        for nm in ("physics.yaml", "physics.yml"):
            p = project / "physgate" / slug / nm
            if p.is_file():
                candidates.append((p, False))
    for nm in ("physics.yaml", "physics.yml"):
        p = project / nm
        if p.is_file():
            candidates.append((p, False))
    tasks_root = project / "physgate"
    if tasks_root.is_dir() and rel_set:
        for d in sorted(p for p in tasks_root.iterdir() if p.is_dir() and KEBAB_RE.match(p.name)):
            if d.name == slug:
                continue
            for nm in ("physics.yaml", "physics.yml"):
                p = d / nm
                if p.is_file():
                    candidates.append((p, True))
    for cand, require_target_match in candidates:
        try:
            data = ps.load_physics_spec(cand)
        except Exception:
            continue
        numerics = data.get("numerics")
        if not isinstance(numerics, dict) or numerics.get("allow_float32") is not True:
            continue
        if require_target_match:
            spec_sfs = _collect_spec_solver_files(data)
            if any(pathlib.PurePosixPath(sf).as_posix() in rel_set for sf in spec_sfs):
                return True
        else:
            return True
    return False


def _write_sarif_file(sarif_out: str, sarif_doc: dict[str, object]) -> None:
    out_path = pathlib.Path(sarif_out).expanduser()
    if out_path.is_symlink():
        raise PermissionError(f"Refusing symlink --sarif-out target: {sarif_out}")
    atomic_write_text(out_path, json.dumps(sarif_doc, indent=2, ensure_ascii=False) + "\n")


def _emit_report(
    args: argparse.Namespace,
    json_payload: dict[str, object],
    tool_command: str,
    findings: list[dict[str, object]],
) -> None:
    fmt = str(getattr(args, "format", "json") or "json").lower()
    sarif_out = str(getattr(args, "sarif_out", "") or "").strip()
    sarif_doc: dict[str, object] | None = None
    if fmt == "sarif" or sarif_out:
        sarif_doc = build_sarif_report(tool_command, findings, version=VERSION)
    if sarif_out and sarif_doc is not None:
        _write_sarif_file(sarif_out, sarif_doc)
    if fmt == "sarif" and sarif_doc is not None:
        print(json.dumps(sarif_doc, indent=2, ensure_ascii=False))
    else:
        print(json.dumps(json_payload, indent=2, ensure_ascii=False))


def cmd_audit_solver(args: argparse.Namespace) -> int:
    """Mechanically scan physics solver files for numerical safety traps (RNG, float32 unless waived, cancellation, bare solve_ivp, bare fftfreq)."""
    project = pathlib.Path(args.project).resolve()
    all_v: list[str] = []
    checked: list[str] = []
    resolved_solvers: list[tuple[pathlib.Path, str]] = []
    for raw in args.solver_files:
        try:
            src, rel = check_safe_regular_file(project, raw)
        except Exception as exc:
            print(json.dumps({"status": "error", "message": str(exc)}))
            return 1
        checked.append(rel)
        resolved_solvers.append((src, rel))
    allow_f32 = bool(getattr(args, "allow_float32", False)) or _physics_spec_allows_float32(project, checked)
    for src, _ in resolved_solvers:
        all_v.extend(audit_solver_safety(src, allow_float32=allow_f32))
    ok = not all_v
    report: dict[str, object] = {
        "status": "ok" if ok else "violation",
        "files_checked": checked,
        "allow_float32": allow_f32,
        "violations": all_v,
    }
    _emit_report(args, report, "audit-solver", findings_from_audit_solver(report))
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
    report: dict[str, object] = {
        "status": "ok" if ok else "violation",
        "files_checked": checked,
        "tier_override": args.tier or None,
        "violations": all_violations,
    }
    _emit_report(args, report, "audit-tolerances", findings_from_audit_tolerances(report))
    return 0 if ok else 1


def cmd_lock(args: argparse.Namespace) -> int:
    project = pathlib.Path(args.project).resolve()
    compiled_backups: list[tuple[pathlib.Path, bytes | None, list[pathlib.Path]]] = []
    compiled_specs: list[dict[str, str]] = []
    spec_target_solvers: list[str] = []
    custom_tests_locked: list[str] = []

    def _rollback_compiled() -> None:
        for out_p, prev_bytes, created_dirs in reversed(compiled_backups):
            try:
                if prev_bytes is None:
                    out_p.unlink(missing_ok=True)
                else:
                    out_p.write_bytes(prev_bytes)
                for d in reversed(created_dirs):
                    if d.is_dir() and not any(d.iterdir()):
                        d.rmdir()
            except OSError:
                pass

    try:
        resolved_files: list[tuple[pathlib.Path, str]] = []
        seen_rels: set[str] = set()
        yaml_inputs = [raw for raw in args.test_files if pathlib.Path(raw).suffix.lower() in (".yaml", ".yml")]
        if len(yaml_inputs) > 1 and getattr(args, "out", ""):
            print(json.dumps({"status": "error", "message": "Cannot use --out with multiple YAML spec inputs"}))
            return 1
        ps = _load_physics_spec_module() if yaml_inputs else None
        for raw in args.test_files:
            src, rel = check_safe_regular_file(project, raw)
            if src.suffix.lower() in (".yaml", ".yml"):
                assert ps is not None
                spec_data = ps.load_physics_spec(src)
                spec_errs = ps.validate_physics_spec(spec_data)
                if spec_errs:
                    _rollback_compiled()
                    print(json.dumps({"status": "error", "file": rel, "errors": spec_errs}, indent=2))
                    return 1
                compiled_code = ps.compile_physics_spec(spec_data)
                out_opt = str(getattr(args, "out", "") or "").strip()
                if out_opt:
                    out_raw = pathlib.Path(out_opt)
                else:
                    spec_parts = pathlib.PurePosixPath(rel).parts
                    if len(spec_parts) >= 3 and spec_parts[0] == "physgate" and KEBAB_RE.match(spec_parts[1]):
                        out_raw = pathlib.Path("physgate") / spec_parts[1] / "tests" / "test_physics.py"
                    elif args.task:
                        out_raw = pathlib.Path("physgate") / args.task / "tests" / "test_physics.py"
                    else:
                        out_raw = pathlib.Path("tests") / "test_physics.py"
                out_p = (project / out_raw).resolve() if not out_raw.is_absolute() else out_raw.resolve()
                if not out_p.is_relative_to(project.resolve()) or out_p.is_symlink():
                    _rollback_compiled()
                    print(json.dumps({"status": "error", "message": f"Refusing compiled output outside project or symlink: {out_raw}"}))
                    return 1
                prev_bytes = out_p.read_bytes() if out_p.is_file() else None
                created_dirs: list[pathlib.Path] = []
                cur_d = out_p.parent
                while cur_d != project.resolve() and not cur_d.exists():
                    created_dirs.append(cur_d)
                    cur_d = cur_d.parent
                created_dirs.reverse()
                atomic_write_text(out_p, compiled_code)
                compiled_backups.append((out_p, prev_bytes, created_dirs))
                out_rel = out_p.relative_to(project.resolve()).as_posix()
                compiled_specs.append({"spec": rel, "spec_sha256": sha256_file(src), "output": out_rel})
                spec_target_solvers.extend(_collect_spec_solver_files(spec_data))
                if out_rel not in seen_rels:
                    seen_rels.add(out_rel)
                    resolved_files.append((out_p, out_rel))
                sibling_conftest = out_p.parent / "conftest.py"
                if sibling_conftest.is_file():
                    c_src, c_rel = check_safe_regular_file(project, str(sibling_conftest))
                    if c_rel not in seen_rels:
                        seen_rels.add(c_rel)
                        resolved_files.append((c_src, c_rel))
                if rel not in seen_rels:
                    seen_rels.add(rel)
                    resolved_files.append((src, rel))
                # Atomically validate & lock optional custom_tests declared in physics.yaml alongside compiled tests.
                for ct_raw in (spec_data.get("custom_tests") or []):
                    ct_src, ct_rel = check_safe_regular_file(project, str(ct_raw))
                    if ct_src.suffix.lower() != ".py":
                        raise ValueError(f"custom_tests entry must be a .py file: {ct_raw}")
                    if ct_rel not in seen_rels:
                        seen_rels.add(ct_rel)
                        resolved_files.append((ct_src, ct_rel))
                    if ct_rel not in custom_tests_locked:
                        custom_tests_locked.append(ct_rel)
                    ct_conftest = ct_src.parent / "conftest.py"
                    if ct_conftest.is_file():
                        ctc_src, ctc_rel = check_safe_regular_file(project, str(ct_conftest))
                        if ctc_rel not in seen_rels:
                            seen_rels.add(ctc_rel)
                            resolved_files.append((ctc_src, ctc_rel))
            else:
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
        _rollback_compiled()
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
            _rollback_compiled()
            return 1
        _log_bypass_override(project, "lock", "--allow-single-grid-pde", ",".join(rel for _, rel in resolved_files))
    elif has_pde_tier:
        if not audit_pde_multigrid_ast(py_test_paths):
            tol_violations.append(
                "pde-tier suite missing AST-verified multi-grid observed order-of-accuracy check (log(e1 / e2) ratio assigned and asserted inside def test_*; comments and unused logs are ignored; pass --allow-single-grid-pde only for non-mesh checks)"
            )
    if tol_violations:
        _rollback_compiled()
        print(json.dumps({
            "status": "error",
            "message": "Tolerance policy violation in test suite before locking (see TOLERANCE_TIER_CEILINGS)",
            "violations": tol_violations,
        }, indent=2))
        return 1

    # Mandatory Stage 3b interlock: verify declared solver file does not yet contain real implementation before locking tests.
    # For brownfield codebases, pass --baseline (logged cleanly as baseline in lock_provenance.json, not as a security override).
    # Legacy --allow-existing-solver remains TTY-gated and logged to audit_overrides.jsonl.
    declared_solvers = list(args.solver_absent or [])
    is_baseline = bool(getattr(args, "baseline", False))
    allow_existing = bool(getattr(args, "allow_existing_solver", False))
    if not is_baseline and not allow_existing and spec_target_solvers:
        declared_solvers = list(dict.fromkeys([*declared_solvers, *spec_target_solvers]))
    lock_mode = "greenfield"
    if is_baseline:
        lock_mode = "baseline"
        declared_solvers = []
    elif not declared_solvers:
        if allow_existing:
            if not _require_human_tty("lock --allow-existing-solver"):
                _rollback_compiled()
                return 1
            _log_bypass_override(project, "lock", "--allow-existing-solver", ",".join(rel for _, rel in resolved_files))
            lock_mode = "override_existing_solver"
        else:
            _rollback_compiled()
            print(json.dumps({
                "status": "error",
                "message": (
                    "Stage 3b Iron Rule: 'gate.py lock' requires --solver-absent <solver_path> to prove tests are locked BEFORE solver code exists "
                    "(for existing brownfield codebases, pass --baseline; legacy --allow-existing-solver requires a human TTY)."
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
                _rollback_compiled()
                print(json.dumps({
                    "status": "error",
                    "message": (
                        f"Stage 3b interlock failed: solver '{raw_solver}' already contains implementation before tests were locked "
                        "(pass --baseline to lock a brownfield baseline cleanly)."
                    ),
                }))
                return 1

    ensure_git_ignore(project)
    primary_rel = resolved_files[0][1]
    slug, err = resolve_task_slug(project, args.task, test_rel=primary_rel, for_verify=False)
    if err:
        _rollback_compiled()
        print(json.dumps({"status": "error", "message": err}))
        return 1
    for _, rel in resolved_files[1:]:
        _, err_extra = resolve_task_slug(project, slug, test_rel=rel, for_verify=False)
        if err_extra:
            _rollback_compiled()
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
    prov_data: dict[str, object] = {
        "sha256": entries[0]["sha256"],
        "files": entries,
        "lock_mode": lock_mode,
        "brownfield_baseline": is_baseline,
        "solver_absent_checked": bool(declared_solvers),
        "solvers_verified_absent": declared_solvers,
    }
    if compiled_specs:
        prov_data["compiled_from"] = compiled_specs[0]["spec"] if len(compiled_specs) == 1 else [c["spec"] for c in compiled_specs]
        prov_data["compiled_specs"] = compiled_specs
    if custom_tests_locked:
        prov_data["custom_tests"] = custom_tests_locked
    atomic_write_text(prov_path, json.dumps(prov_data, indent=2) + "\n")
    lock_rel = lockfile.relative_to(project).as_posix()
    out_payload: dict[str, object] = {
        "status": "locked",
        "task": slug or None,
        "lock_mode": lock_mode,
        "brownfield_baseline": is_baseline,
        "file": entries[0]["file"],
        "sha256": entries[0]["sha256"],
        "files": entries,
        "lockfile": lock_rel,
        "solver_absent_checked": bool(declared_solvers),
        "solvers_verified_absent": declared_solvers,
    }
    if compiled_specs:
        out_payload["compiled_from"] = compiled_specs[0]["spec"]
        out_payload["spec_sha256"] = compiled_specs[0]["spec_sha256"]
    if custom_tests_locked:
        out_payload["custom_tests"] = custom_tests_locked
    print(json.dumps(out_payload, indent=2))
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
                elif (d / "SPEC.md").is_file() or (d / "physics.yaml").is_file() or (d / "physics.yml").is_file() or any((d / "tests").glob("test_*.py")):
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
        main_p = _safe_cc_file(args.main)
        ref_p = _safe_cc_file(args.ref)
        oracle_p = _safe_cc_file(args.oracle) if args.oracle else None
        main_sha = sha256_file(main_p)
        ref_sha = sha256_file(ref_p)
        oracle_sha = sha256_file(oracle_p) if oracle_p is not None else ""
        if main_p == ref_p or main_sha == ref_sha:
            raise ValueError("Refusing self-comparison: --main and --ref resolve to identical file or SHA-256 digest")
        if oracle_p is not None and (main_p == oracle_p or main_sha == oracle_sha):
            raise ValueError("Refusing self-comparison: --main and --oracle resolve to identical file or SHA-256 digest")
        if oracle_p is not None and (ref_p == oracle_p or ref_sha == oracle_sha):
            raise ValueError("Refusing self-comparison: --ref and --oracle resolve to identical file or SHA-256 digest")
        main_data = _load_numeric_dataset(main_p)
        ref_data = _load_numeric_dataset(ref_p)
        oracle_data = _load_numeric_dataset(oracle_p) if oracle_p is not None else None
    except Exception as exc:
        print(json.dumps({"status": "error", "verdict": "FAIL", "message": str(exc)}, indent=2))
        return 1

    slug_cc, _ = resolve_task_slug(project, getattr(args, "task", "") or "", for_verify=True)
    pair = _compare_numeric_maps(main_data, ref_data, args.rtol, args.atol)
    result: dict[str, object] = {
        "status": "checked",
        "task": slug_cc or None,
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
            "task": slug_cc or None,
            "tier": args.tier,
            "verdict": verdict,
            "has_oracle": oracle_data is not None,
            "main_sha256": main_sha,
            "ref_sha256": ref_sha,
            "oracle_sha256": oracle_sha or None,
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
    override_reason = (args.force_override_reason or "").strip()
    if override_reason:
        if not _require_human_tty("audit-seal --force-override-reason"):
            return 1
        _log_bypass_override(project, "audit-seal", "--force-override-reason", rel)
    rc, payload = _write_or_verify_audit_seal(project, slug, rel, digest, override_reason)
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
    assertion_re = re.compile(r"^E\s+(?:AssertionError\b|assert\s|Failed:)", re.MULTILINE)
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
        n_ex_fns, real_exam_asserts = count_real_test_assertions(ex_tree)
        if n_ex_fns < 1 or real_exam_asserts < 1:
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
    staged_solvers = sorted({str(vk["solver"]) for vk in verified_kills})
    allow_f32_imp = _physics_spec_allows_float32(project, staged_solvers, slug=slug)
    for s_rel in staged_solvers:
        sp = (stage_dir / s_rel).resolve()
        if sp.is_file() and sp.suffix.lower() == ".py":
            solver_safety_violations.extend(audit_solver_safety(sp, allow_float32=allow_f32_imp))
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
                    rec_cc = json.loads(ln)
                    rec_task = rec_cc.get("task")
                    if slug and rec_task and rec_task != slug:
                        continue
                    cc_verdicts.append(str(rec_cc.get("verdict") or ""))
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
    override_reason_imp = (args.force_override_reason or "").strip()
    if seal.is_file():
        prev_digest = seal.read_text(encoding="utf-8").strip().split()[0]
        if prev_digest != digest:
            if not override_reason_imp:
                print(json.dumps({
                    "status": "error",
                    "task": slug or None,
                    "message": "Audit seal is write-once and already exists with a different digest. Refusing silent overwrite; pass --force-override-reason '<reason>' to log an audited re-seal.",
                    "existing_sha256": prev_digest,
                    "candidate_sha256": digest,
                }, indent=2))
                return 1
            if not _require_human_tty("audit-import --force-override-reason"):
                return 1
            _log_bypass_override(project, "audit-import", "--force-override-reason", rel)

    atomic_write_text(dest, text)
    rc, payload = _write_or_verify_audit_seal(project, slug, rel, digest, override_reason_imp)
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
                    rec_cc = json.loads(ln)
                    rec_task = rec_cc.get("task")
                    if slug and rec_task and rec_task != slug:
                        continue
                    cc_verdicts.append(str(rec_cc.get("verdict") or ""))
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
    physics_p_close = _find_physics_yaml(project, slug)
    physics_rel_close = ""
    physics_sha_close = ""
    if physics_p_close is not None:
        p_src, physics_rel_close = check_safe_regular_file(project, str(physics_p_close))
        physics_sha_close = sha256_file(p_src)
    sec5_sha = sha256_bytes(extract_stage7_body(text).encode("utf-8"))
    closure_digest = compute_closure_digest(
        test_pairs_all,
        [(d["file"], d["sha256"]) for d in solver_digests],
        spec_sha_close,
        actual_seal,
        sec5_sha,
        physics_sha=physics_sha_close,
    )
    solver_tag = ", ".join(f"`{d['file']}` ({d['sha256']})" for d in solver_digests)
    physics_line = f"- **Physics-Spec**: `{physics_rel_close}` ({physics_sha_close})\n" if physics_sha_close else ""
    updated = (
        text.rstrip()
        + f"\n- **Sealed-Solvers**: {solver_tag}\n"
        + physics_line
        + f"- **Human-Confirmed: YES** *(Challenge: {expected_token}; Closure-Digest: {closure_digest})*\n"
    )
    atomic_write_text(report_path, updated)
    # Consume one-time Gate 5 plaintext challenge file and retain only its SHA-256 receipt
    atomic_write_text(ch_path.with_suffix(".sha256"), f"{sha256_bytes(expected_token.encode('utf-8'))}  gate5_challenge\n")
    try:
        ch_path.unlink(missing_ok=True)
    except OSError:
        pass
    out_close: dict[str, object] = {
        "status": "closed",
        "task": slug or None,
        "file": rel,
        "token_sha256_prefix": sha256_bytes(expected_token.encode("utf-8"))[:12],
        "closure_digest": closure_digest,
        "sec5_sha256": sec5_sha,
        "sealed_solvers": solver_digests,
    }
    if physics_sha_close:
        out_close["physics_spec"] = {"file": physics_rel_close, "sha256": physics_sha_close}
    print(json.dumps(out_close, indent=2))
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
            " PhysGate 1 屏速查指南（默认 3 步 physics.yaml · --strict 7 阶段审计）\n"
            "====================================================================\n"
            "1. 默认 3 步日常工作流（physics.yaml 单一事实源）：\n"
            "   - ./physgate spec-init                   生成带 $schema 的 physics.yaml 物理契约\n"
            "   - ./physgate lock physics.yaml           原子校验 + 编译 tests/test_physics.py + SHA-256 锁死\n"
            "     (已有旧代码仓库加 --baseline 温和建立基线，不触发安全覆写日志)\n"
            "   - ./physgate test --canary src/solver.py 校验锁 -> 跑测试 -> 注入 NaN 金丝雀防假绿\n"
            "   - ./physgate audit-solver src/solver.py  静态扫描数值陷阱（自动读取 numerics.allow_float32）\n"
            "2. 发表级严格模式（./physgate init --profile strict）：\n"
            "   - /physgate-init   初始化语言、模式与可选 --quiet-focus 专注护栏，管理独立任务\n"
            "   - /physgate-design 1-2 轮物理访谈，定死单位、坐标符号与边界 -> physics.yaml / DESIGN.md\n"
            "   - /physgate-build  锁死物理测试后再写求解器，严禁边改求解器边改测试\n"
            "   - /physgate-audit  独立空白考官实跑变异体 + 人工逐行读代码公式 -> GATE 5 结项\n"
            "   - /physgate-packs  调用领域校验包，或将验证过的陷阱沉淀为可复用 .pack.md\n"
            "3. 常用终端快捷命令：\n"
            "   - ./physgate status / verify --all / demo / doctor\n"
            "4. 两条铁律：\n"
            "   - 写求解器期间严禁修改锁死测试；私密留底算例放 .physgate_local/holdout/（仅由你亲自运行）。\n"
            "   - 严格模式结项前由你亲自查看 gate5_challenge.txt（或运行 --interactive），切勿跳过 GATE 5。"
        )
    else:
        print(
            "====================================================================\n"
            " PhysGate 1-Screen Quick-Start Guide (3-Step physics.yaml · --strict)\n"
            "====================================================================\n"
            "1. Default 3-Step Daily Workflow (`physics.yaml` Single Source of Truth):\n"
            "   - ./physgate spec-init                   Create a schema-backed physics.yaml contract\n"
            "   - ./physgate lock physics.yaml           Atomically validate + compile tests/test_physics.py + SHA-256 lock\n"
            "     (For existing brownfield repos, add --baseline to lock cleanly without override flags)\n"
            "   - ./physgate test --canary src/solver.py Verify SHA-256 lock, run pytest, & kill NaN canary\n"
            "   - ./physgate audit-solver src/solver.py  Static numerical-safety audit (honors numerics.allow_float32)\n"
            "2. Publication Strict Profile (`./physgate init --profile strict`):\n"
            "   - /physgate-init   Configure profile, language, mode, optional --quiet-focus, and tasks\n"
            "   - /physgate-design 1-2 turn physics interview (units, signs, BCs) -> physics.yaml / DESIGN.md\n"
            "   - /physgate-build  Lock physics tests BEFORE coding the solver; never relax locked tests\n"
            "   - /physgate-audit  Decoupled Blank Examiner + live mutants + human code-reading Gate 5 closure\n"
            "   - /physgate-packs  Apply domain packs or distill verified pitfalls into portable .pack.md\n"
            "3. Everyday CLI Shortcuts:\n"
            "   - ./physgate status / verify --all / demo / doctor\n"
            "4. Two Iron Rules:\n"
            "   - Never edit locked tests while implementing solvers; keep unseen cases in .physgate_local/holdout/.\n"
            "   - In strict mode, supply Gate 5 tokens out of band via gate5_challenge.txt or --interactive."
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
    root_spec = next((p for p in (project / "physics.yaml", project / "physics.yml") if p.is_file()), None)
    root_lock_st, _ = verify_lockfile(project, lockfile_for(project, ""))
    profile = str(cfg.get("profile") or "default")
    if args.json:
        print(json.dumps({
            "project": str(project),
            "profile": profile,
            "physics_yaml": root_spec.name if root_spec else None,
            "root_lock_status": root_lock_st,
            "paper": cfg,
            "tasks": items,
        }, indent=2, ensure_ascii=False))
        return 0
    lines = [
        f"PhysGate v{VERSION} | Project: {project.name}",
        f"Profile: {profile} | Mode: {cfg.get('mode', 'open')} | Language: {cfg.get('language', 'en')} | Initialized: {bool(cfg.get('initialized'))}",
    ]
    if root_spec is not None:
        lines.append(f"Spec: {root_spec.name} | Root Lock: {root_lock_st}")
    lines.extend([
        "",
        "| Task | Active | Stage | Lock | Gate 5 |",
        "| :--- | :---: | :--- | :---: | :---: |",
    ])
    if not items:
        if root_spec is not None:
            stage_msg = "Locked (`physics.yaml` ✓)" if root_lock_st == "ok" else "Run `physgate lock physics.yaml`"
            lines.append(f"| `(standalone)` | * | {stage_msg} | `{root_lock_st}` | — |")
        else:
            lines.append("| (none) | — | Run `physgate spec-init` or `gate.py task new <slug>` | — | — |")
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
    if not dest.is_relative_to(project) or dest.is_symlink():
        print(json.dumps({"status": "error", "message": f"Refusing spec output outside project or symlink: {args.output}"}))
        return 1
    if dest.exists() and not args.force:
        print(json.dumps({"status": "error", "message": f"File already exists: {dest} (pass --force to overwrite)"}))
        return 1
    pack_ref = (getattr(args, "pack", "") or "").strip()
    if pack_ref:
        raw_name = (getattr(args, "name", "") or "").strip()
        spec_name = raw_name or (dest.stem if dest.stem not in ("physics", "spec") else project.name) or "my-physics-task"
        tpl = render_pack_starter_spec(pack_ref, name=spec_name)
        atomic_write_text(dest, tpl)
        print(json.dumps({
            "status": "created",
            "pack": pack_ref,
            "name": spec_name,
            "path": dest.relative_to(project).as_posix(),
        }, indent=2))
        return 0
    tpl = ps.GEOSCIENCE_DATA_TEMPLATE_YAML if args.template == "geoscience-data" else ps.PHYSICS_TEMPLATE_YAML
    atomic_write_text(dest, tpl)
    print(json.dumps({"status": "created", "template": args.template, "path": dest.relative_to(project).as_posix()}, indent=2))
    return 0


def _validate_single_spec(project: pathlib.Path, spec_raw: str) -> tuple[bool, dict[str, object], list[dict[str, object]]]:
    ps = _load_physics_spec_module()
    spec_path, rel = check_safe_regular_file(project, spec_raw)
    try:
        data = ps.load_physics_spec(spec_path)
    except Exception as exc:
        errs = [f"Parse error: {exc}"]
        return False, {"status": "error", "file": rel, "errors": errs}, findings_from_spec_validate(rel, errs)
    errs = ps.validate_physics_spec(data)
    if errs:
        return False, {"status": "error", "file": rel, "errors": errs}, findings_from_spec_validate(rel, errs)
    raw_ext = data.get("extends")
    extends_list = [raw_ext] if isinstance(raw_ext, str) else (list(raw_ext) if isinstance(raw_ext, list) else [])
    payload: dict[str, object] = {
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
    }
    if extends_list:
        payload["extends"] = extends_list
    return True, payload, []


def cmd_spec_validate(args: argparse.Namespace) -> int:
    project = pathlib.Path(args.project).resolve()
    raw_specs = list(getattr(args, "spec_files", None) or [])
    if len(raw_specs) == 1:
        ok, payload, findings = _validate_single_spec(project, raw_specs[0])
        _emit_report(args, payload, "spec-validate", findings)
        return 0 if ok else 1
    results: list[dict[str, object]] = []
    all_findings: list[dict[str, object]] = []
    all_ok = True
    for raw_spec in raw_specs:
        ok, payload, findings = _validate_single_spec(project, raw_spec)
        if not ok:
            all_ok = False
        results.append(payload)
        all_findings.extend(findings)
    _emit_report(
        args,
        {"status": "ok" if all_ok else "error", "files": results},
        "spec-validate",
        all_findings,
    )
    return 0 if all_ok else 1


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
    td = pathlib.Path(os.path.realpath(tempfile.mkdtemp(prefix="physgate_replay_")))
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

        # 4. Re-execute every archived mutant via unified _run_single_mutant (rejects invalid_crash / solver self-aborts!)
        mutants = list(manifest.get("mutants") or [])
        killed = 0
        failed_mutants: list[dict[str, str]] = []
        for m_rel in mutants:
            m_text = (bdir / m_rel).read_text(encoding="utf-8")
            verdict, _rc_m, _diff_m, summary_m = _run_single_mutant(work, solver_rel, m_text, test_rel, timeout=60.0)
            if verdict == "killed":
                killed += 1
            else:
                failed_mutants.append({"mutant": m_rel, "verdict": verdict, "summary": summary_m})

        if failed_mutants:
            print(json.dumps({"status": "error", "stage": "mutants", "failed_mutants": failed_mutants, "killed": killed, "total": len(mutants)}, indent=2))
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


def _resolve_mutation_tests_and_domain(
    project: pathlib.Path,
    slug: str = "",
    tests_arg: str = "",
    domain_arg: str = "",
) -> tuple[pathlib.Path, str]:
    """Resolve safe in-project test target and physics domain for semantic mutation runs."""
    if not slug and not (project / "tests").exists() and not _find_physics_yaml(project, ""):
        t_root = project / "physgate"
        if t_root.is_dir():
            cands = sorted(p.name for p in t_root.iterdir() if p.is_dir() and KEBAB_RE.match(p.name))
            if len(cands) == 1:
                slug = cands[0]

    target: pathlib.Path | None = None
    if tests_arg.strip():
        raw_t = pathlib.Path(tests_arg.strip())
        cand_t = (project / raw_t) if not raw_t.is_absolute() else raw_t
        if cand_t.is_symlink():
            raise PermissionError(f"Refusing symlink test target: {tests_arg}")
        resolved_t = cand_t.resolve()
        if not resolved_t.is_relative_to(project) or not resolved_t.exists():
            raise FileNotFoundError(f"Invalid or missing test target inside project: {tests_arg}")
        target = resolved_t
    else:
        lf = lockfile_for(project, slug)
        st, entries = verify_lockfile(project, lf)
        if st == "ok":
            py_locked = [
                (project / str(e["file"])).resolve()
                for e in entries
                if str(e.get("file") or "").endswith(".py") and pathlib.PurePosixPath(str(e["file"])).name != "conftest.py"
            ]
            if len(py_locked) == 1 and py_locked[0].is_file():
                target = py_locked[0]
            elif len(py_locked) > 1:
                parents = {p.parent for p in py_locked}
                target = next(iter(parents)) if len(parents) == 1 else py_locked[0]
        if target is None:
            fallbacks: list[pathlib.Path] = []
            if slug:
                fallbacks.extend([
                    project / "physgate" / slug / "tests" / "test_physics.py",
                    project / "physgate" / slug / "tests",
                ])
            fallbacks.extend([
                project / "tests" / "test_physics.py",
                project / "tests",
            ])
            for fb in fallbacks:
                if fb.exists() and fb.resolve().is_relative_to(project):
                    target = fb.resolve()
                    break
        if target is None:
            raise FileNotFoundError("Unable to locate physics test target (pass --tests <path>)")

    domain = domain_arg.strip()
    if not domain:
        phys_p = _find_physics_yaml(project, slug)
        if phys_p is not None:
            try:
                spec_d = _load_physics_spec_module().load_physics_spec(phys_p)
                domain = str(spec_d.get("domain") or "").strip()
            except Exception:
                domain = ""
    if not domain:
        domain = "general"
    return target, domain


def cmd_mutate(args: argparse.Namespace) -> int:
    """Run Domain Physics Semantic Mutation suite (`--semantic <solver.py>`) or legacy single-mutant check (`--mutant`)."""
    sem_raw = str(getattr(args, "semantic", "") or "").strip()
    if not sem_raw:
        if getattr(args, "mutant", ""):
            missing = [f for f in ("stage_dir", "solver", "test_file") if not getattr(args, f, "")]
            if missing:
                print(json.dumps({"status": "error", "message": f"mutate --mutant requires: {', '.join('--' + m.replace('_', '-') for m in missing)}"}))
                return 1
            return cmd_mutate_check(args)
        print(json.dumps({"status": "error", "message": "Specify --semantic <solver.py> (or --mutant with --stage-dir/--solver/--test-file)"}))
        return 1

    project = pathlib.Path(args.project).resolve()
    slug, err = resolve_task_slug(project, getattr(args, "task", "") or "", for_verify=True)
    if err:
        print(json.dumps({"status": "error", "message": err}))
        return 1

    solver_raw = sem_raw
    if solver_raw == "__AUTO__":
        solver_raw = str(getattr(args, "solver", "") or "").strip()
        if not solver_raw:
            phys_p = _find_physics_yaml(project, slug)
            if phys_p is not None:
                try:
                    spec_d = _load_physics_spec_module().load_physics_spec(phys_p)
                    spec_sfs = _collect_spec_solver_files(spec_d)
                    solver_raw = spec_sfs[0] if spec_sfs else ""
                except Exception:
                    solver_raw = ""
    if not solver_raw:
        print(json.dumps({"status": "error", "message": "Missing solver path for mutate --semantic <solver.py>"}))
        return 1

    min_score = float(getattr(args, "min_score", 1.0))
    if not (0.0 <= min_score <= 1.0):
        print(json.dumps({"status": "error", "message": f"--min-score must be between 0.0 and 1.0 (got {min_score})"}))
        return 1
    max_mutants = int(getattr(args, "max_mutants", 12))
    if max_mutants < 0:
        print(json.dumps({"status": "error", "message": f"--max-mutants must be >= 0 (got {max_mutants})"}))
        return 1
    timeout = int(getattr(args, "timeout", 30))
    if timeout <= 0:
        print(json.dumps({"status": "error", "message": f"--timeout must be > 0 (got {timeout})"}))
        return 1

    test_target, domain = _resolve_mutation_tests_and_domain(
        project,
        slug=slug,
        tests_arg=str(getattr(args, "tests", "") or ""),
        domain_arg=str(getattr(args, "domain", "") or ""),
    )
    report = run_semantic_mutation_suite(
        project,
        solver_raw,
        test_target,
        domain=domain,
        max_mutants=max_mutants,
        timeout=timeout,
    )
    score = float(report.get("mutation_score", 0.0)) if report.get("status") != "error" else 0.0
    passed = (report.get("status") == "ok") or (report.get("status") == "survived" and score >= min_score)
    report["tests"] = test_target.relative_to(project).as_posix()
    report["min_score"] = min_score
    report["passed"] = passed
    findings = findings_from_semantic_mutations(str(report.get("solver") or solver_raw), report)
    _emit_report(args, report, "mutate --semantic", findings)
    return 0 if passed else 1


def cmd_mcp(_args: argparse.Namespace) -> int:
    """Start the zero-dependency JSON-RPC 2.0 stdio MCP server."""
    try:
        from physgate import mcp_server  # noqa: PLC0415
    except ImportError:
        repo_src = pathlib.Path(__file__).resolve().parents[3] / "src"
        if repo_src.is_dir() and str(repo_src) not in sys.path:
            sys.path.insert(0, str(repo_src))
        from physgate import mcp_server  # noqa: PLC0415
    return int(mcp_server.main([]))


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
        digest_full = sha256_bytes(stripped.encode("utf-8"))
        print(json.dumps({
            "status": "stripped",
            "source": rel,
            "out": str(out_path),
            "bytes": len(stripped.encode("utf-8")),
            "stripped_sha256": digest_full,
            "stripped_sha256_16": digest_full[:16],
        }, indent=2))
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
    try:
        packs_dir = find_packs_dir()
        bundled = packs_dir / "domain-packs"
    except Exception:
        packs_dir = pathlib.Path(__file__).resolve().parents[2] / "physgate-packs"
        bundled = packs_dir / "domain-packs"
    catalog_by_key: dict[tuple[str, str], dict[str, object]] = {}
    try:
        for cat_entry in load_pack_catalog():
            catalog_by_key[(str(cat_entry["topic"]), str(cat_entry["slug"]))] = cat_entry
    except Exception:
        catalog_by_key = {}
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
            cat_entry = catalog_by_key.get(key) if tier == "bundled" else None
            sib_yaml = pack.parent / "pack.yaml"
            item: dict[str, object] = {
                "tier": tier,
                "topic": topic,
                "slug": slug,
                "kind": str(meta.get("kind") or "constraint-pack"),
                "title": str(meta.get("title") or pack.name),
                "summary": str(meta.get("summary") or ""),
                "keywords": keywords,
                "path": str(pack.resolve()),
                "uri": str(cat_entry["uri"]) if cat_entry else None,
                "pack_yaml": (
                    str(cat_entry["pack_yaml"])
                    if cat_entry
                    else (str(sib_yaml.resolve()) if sib_yaml.is_file() else None)
                ),
            }
            if cat_entry:
                item["version"] = str(cat_entry["version"])
                item["pack_yaml_path"] = str((packs_dir / str(cat_entry["pack_yaml"])).resolve())
                item["semantic_mutators"] = list(cat_entry.get("semantic_mutators") or [])
            if topic_filter and topic.lower() != topic_filter:
                continue
            if query_filter:
                hay = " ".join([
                    topic,
                    slug,
                    str(item.get("uri") or ""),
                    str(item["title"]),
                    str(item["summary"]),
                    *map(str, keywords),
                ]).lower()
                if query_filter not in hay:
                    continue
            seen.add(key)
            found.append(item)
    print(json.dumps({"user_packs_dir": str(u_dir), "bundled_packs_dir": str(bundled), "packs": found}, indent=2, ensure_ascii=False))
    return 0


def cmd_probe_cli(_args: argparse.Namespace) -> int:
    path_env = enriched_path()
    clis = {name: shutil.which(name, path=path_env) for name in ("claude", "gemini", "codex", "opencode")}
    sandboxes = detect_sandboxes(path_env)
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
    sandboxes = detect_sandboxes(path_env)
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
    sandbox_live_probe = live_probe_sandbox(sandboxes)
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
                raise PermissionError(f"Role violation: --for blind refuses '{rel}' (only SPEC.md, physics.yaml, tests/test_*.py, tests/conftest.py, and --test-helper under tests/ allowed)")
            if args.role == "examiner" and not examiner_allowed(rel, explicit_solvers, test_helpers):
                raise PermissionError(
                    f"Role violation: --for examiner positive allowlist refuses '{rel}' "
                    "(only SPEC.md, physics.yaml, tests/test_*.py, tests/conftest.py, --test-helper, and declared --solver code allowed)"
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
        _step("2/7 Create isolated task 'radiative-demo' with physics.yaml", ["task", "new", "radiative-demo", "--project", str(paper)])
        tdir = paper / "physgate/radiative-demo"
        (tdir / "physics.yaml").write_text(
            '# yaml-language-server: $schema=https://raw.githubusercontent.com/oldsixxiaolv/PhysGate/main/schemas/physics.v1.schema.json\n'
            'schema_version: "1.0"\n'
            'name: "radiative-demo"\n'
            'domain: "atmosphere"\n'
            'target:\n'
            '  module: "src.demo_solver"\n'
            '  solver_file: "src/demo_solver.py"\n'
            'quantities:\n'
            '  - name: "s0"\n'
            '    units: "W/m^2"\n'
            '    bounds: {strict_min: 0.0}\n'
            '  - name: "alpha"\n'
            '    units: "1"\n'
            '    bounds: {min: 0.0, max: 1.0}\n'
            'conventions:\n'
            '  coordinate_system: "Global-mean planetary energy balance"\n'
            '  sign_conventions: "Absorbed SW flux = s0*(1-alpha)/4; emitted LW = sigma*Te^4"\n'
            'validity:\n'
            '  boundary_rejects:\n'
            '    - id: "VR-01"\n'
            '      description: "Albedo alpha > 1 must raise ValueError"\n'
            '      call: "emission_temp(1361.0, 1.5)"\n'
            '      raises: "ValueError"\n'
            'invariants:\n'
            '  - id: "INV-01"\n'
            '    kind: "monotonicity"\n'
            '    description: "Higher albedo strictly lowers emission temperature"\n'
            '    tier: "analytical"\n'
            '    expr_low: "emission_temp(1361.0, 0.20)"\n'
            '    expr_high: "emission_temp(1361.0, 0.40)"\n'
            '    direction: "decreasing"\n'
            'limits:\n'
            '  - id: "LIM-01"\n'
            '    kind: "analytical_limit"\n'
            '    description: "Earth effective emission temperature matches (S0*(1-alpha)/(4*sigma))^(1/4)"\n'
            '    tier: "analytical"\n'
            '    expr: "emission_temp(1361.0, 0.30) - (1361.0 * 0.70 / (4.0 * 5.670374419e-8)) ** 0.25"\n'
            '    max_abs: 1.0e-12\n'
            'numerics:\n'
            '  tolerance_tier: "analytical"\n',
            encoding="utf-8",
        )
        r_lk = _step("3/7 Validate, compile & SHA-256 lock physics.yaml BEFORE solver exists", ["lock", "physgate/radiative-demo/physics.yaml", "--project", str(paper)])
        t_sha = json.loads(r_lk.stdout)["sha256"]
        (paper / "src").mkdir()
        (paper / "src/demo_solver.py").write_text(
            "SIGMA = 5.670374419e-8\n"
            "def emission_temp(s0: float, alpha: float) -> float:\n"
            "    if s0 <= 0.0 or not (0.0 <= alpha <= 1.0):\n"
            "        raise ValueError('Invalid radiative parameters')\n"
            "    flux = s0 * (1.0 - alpha) / 4.0\n"
            "    return (flux / SIGMA) ** 0.25\n",
            encoding="utf-8",
        )
        _step("4/7 Verify SHA-256 lock, run compiled suite + NaN canary & audit-solver", ["test", "--canary", "src/demo_solver.py", "--project", str(paper)])
        _step("4b/7 Static numerical safety audit", ["audit-solver", "src/demo_solver.py", "--project", str(paper)])
        r_st = _step("5/7 Stage isolated Examiner directory (with physics.yaml)", ["stage", "--for", "examiner", "--project", str(paper), "--solver", "src/demo_solver.py", "physgate/radiative-demo/physics.yaml", "physgate/radiative-demo/tests/test_physics.py"])
        stage_dir = json.loads(r_st.stdout)["stage_dir"]
        mut_p = pathlib.Path(stage_dir) / "m1_drop4.py"
        mut_p.write_text(
            "SIGMA = 5.670374419e-8\n"
            "def emission_temp(s0: float, alpha: float) -> float:\n"
            "    if s0 <= 0.0 or not (0.0 <= alpha <= 1.0):\n"
            "        raise ValueError('Invalid radiative parameters')\n"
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
        print(f"[demo] Complete! Locked SHA-256={t_sha[:12]}..., mutant verdict={verdict}. Next step in a real repo: run 'physgate spec-init' then 'physgate lock physics.yaml'.")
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
    p_init.add_argument("--profile", choices=("default", "strict"), default="default", help="Workflow profile: default (3-step physics.yaml) or strict (full 7-stage publication audit)")
    p_init.add_argument("--strict", action="store_true", help="Shorthand for --profile strict")
    p_init.add_argument("--quiet-focus", action="store_true", help="Opt-in: add Quiet Focus skill-muting guardrail to AGENTS.md/CLAUDE.md/GEMINI.md (default OFF)")
    p_init.add_argument("--task", default="")
    p_init.add_argument("--all-clients", action="store_true", help="Also create CLAUDE.md and GEMINI.md even if absent")
    p_init.add_argument("--project", default=".")
    p_init.set_defaults(fn=cmd_init)

    p_task = sub.add_parser("task")
    p_task.add_argument("action", choices=("list", "new", "use"))
    p_task.add_argument("slug", nargs="?", default="")
    p_task.add_argument("--project", default=".")
    p_task.set_defaults(fn=cmd_task)

    p_lock = sub.add_parser("lock")
    p_lock.add_argument("test_files", nargs="+")
    p_lock.add_argument("--out", default="", help="Compiled test output path when locking a physics.yaml spec")
    p_lock.add_argument("--task", default="")
    p_lock.add_argument("--tier", choices=tuple(TOLERANCE_TIER_CEILINGS.keys()), default="")
    p_lock.add_argument("--allow-single-grid-pde", action="store_true")
    p_lock.add_argument("--solver-absent", dest="solver_absent", action="append", default=[])
    p_lock.add_argument("--baseline", action="store_true", help="Brownfield baseline mode: lock tests cleanly against an existing solver codebase")
    p_lock.add_argument("--allow-existing-solver", action="store_true")
    p_lock.add_argument("--project", default=".")
    p_lock.set_defaults(fn=cmd_lock)

    p_gd = sub.add_parser("guide")
    p_gd.add_argument("--lang", choices=("en", "zh"), default="en")
    p_gd.set_defaults(fn=cmd_guide)

    p_at = sub.add_parser("audit-tolerances")
    p_at.add_argument("test_files", nargs="+")
    p_at.add_argument("--tier", choices=tuple(TOLERANCE_TIER_CEILINGS.keys()), default="")
    p_at.add_argument("--format", choices=("json", "sarif"), default="json")
    p_at.add_argument("--sarif-out", default="")
    p_at.add_argument("--project", default=".")
    p_at.set_defaults(fn=cmd_audit_tolerances)

    p_asv = sub.add_parser("audit-solver")
    p_asv.add_argument("solver_files", nargs="+")
    p_asv.add_argument("--allow-float32", action="store_true", help="Allow explicit float32/f4 computations (also auto-enabled when physics.yaml sets numerics.allow_float32: true)")
    p_asv.add_argument("--format", choices=("json", "sarif"), default="json")
    p_asv.add_argument("--sarif-out", default="")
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
    p_cc.add_argument("--task", default="")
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
    p_si.add_argument("--pack", default="", help="Seed starter physics.yaml extending a built-in domain pack (slug, topic/slug, or physgate:// URI)")
    p_si.add_argument("--name", default="", help="Optional project/task name when using --pack")
    p_si.add_argument("--force", action="store_true")
    p_si.add_argument("--project", default=".")
    p_si.set_defaults(fn=cmd_spec_init)

    p_sv = sub.add_parser("spec-validate")
    p_sv.add_argument("spec_files", nargs="+")
    p_sv.add_argument("--format", choices=("json", "sarif"), default="json")
    p_sv.add_argument("--sarif-out", default="")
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

    p_mut = sub.add_parser("mutate")
    p_mut.add_argument("--semantic", nargs="?", const="__AUTO__", default="", help="Run Domain Physics Semantic Mutation suite on <solver.py>")
    p_mut.add_argument("--tests", default="", help="Test file or directory relative to project (defaults to locked tests/test_physics.py or tests)")
    p_mut.add_argument("--domain", default="", help="Physics domain for mutator priority (auto-read from physics.yaml if present, else general)")
    p_mut.add_argument("--max-mutants", type=int, default=12)
    p_mut.add_argument("--min-score", type=float, default=1.0)
    p_mut.add_argument("--timeout", type=int, default=30)
    p_mut.add_argument("--format", choices=("json", "sarif"), default="json")
    p_mut.add_argument("--sarif-out", default="")
    p_mut.add_argument("--task", default="")
    p_mut.add_argument("--stage-dir", default="")
    p_mut.add_argument("--solver", default="")
    p_mut.add_argument("--mutant", default="")
    p_mut.add_argument("--test-file", default="")
    p_mut.add_argument("--project", default=".")
    p_mut.set_defaults(fn=cmd_mutate)

    p_mcp = sub.add_parser("mcp")
    p_mcp.set_defaults(fn=cmd_mcp)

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
    except (ValueError, FileNotFoundError, PermissionError, OSError) as exc:
        print(json.dumps({"status": "error", "message": str(exc)}, indent=2))
        return 1


if __name__ == "__main__":
    sys.exit(main())
