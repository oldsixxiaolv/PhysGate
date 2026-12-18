#!/usr/bin/env python3
"""PhysGate Claude Code PreToolUse runtime hook (zero-dependency stdlib).

Mechanically enforces PhysGate invariants at the host tool boundary inside any initialized PhysGate workspace:
1. Denies Edit/Write/MultiEdit/NotebookEdit on any SHA-256 locked test file listed in .physgate_local/**/test_physics.sha256.
2. Denies Edit/Write/MultiEdit that writes 'Human-Confirmed: YES' directly into AUDIT_REPORT.md.
3. Denies Read/Grep/Glob/Bash access to .physgate_local/holdout/ and any restricted paths listed in .physgate_local/withheld.md.
4. Denies Read/Grep/Bash access to gate5_challenge.txt or chaining gate5-challenge with close-gate5 in a single command.
"""

from __future__ import annotations

import json
import os
import pathlib
import re
import subprocess
import sys

_SCRIPTS_DIR = str(pathlib.Path(__file__).resolve().parents[1] / "skills" / "physgate-build" / "scripts")
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from common import verify_lockfile

HUMAN_CONFIRMED_RE = re.compile(r"Human-Confirmed:\s*YES\b", re.IGNORECASE)
GATE_SCRIPT = pathlib.Path(_SCRIPTS_DIR) / "gate.py"


def _deny(reason: str) -> int:
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }))
    return 0


def _collect_locked_files(project: pathlib.Path) -> set[pathlib.Path]:
    locked: set[pathlib.Path] = set()
    local = project / ".physgate_local"
    if not local.is_dir():
        return locked
    for lf in local.rglob("test_physics.sha256"):
        try:
            for ln in lf.read_text(encoding="utf-8").splitlines():
                parts = ln.strip().split(None, 1)
                if len(parts) == 2:
                    locked.add((project / parts[1].strip()).resolve())
        except OSError:
            continue
    return locked


def _collect_withheld_paths(project: pathlib.Path) -> list[pathlib.Path]:
    wf = project / ".physgate_local" / "withheld.md"
    if not wf.is_file():
        return []
    out: list[pathlib.Path] = []
    try:
        for ln in wf.read_text(encoding="utf-8").splitlines():
            s = ln.strip().lstrip("-*").strip().strip("`")
            if not s or s.startswith("#"):
                continue
            token = s.split()[0].strip("`,;")
            if token and not token.startswith("http"):
                out.append((project / token).resolve())
    except OSError:
        return []
    return out


def _resolve_target(project: pathlib.Path, raw: str) -> pathlib.Path | None:
    if not raw:
        return None
    p = pathlib.Path(raw)
    return (p if p.is_absolute() else (project / p)).resolve()


def _find_project_root(cwd: pathlib.Path) -> pathlib.Path | None:
    cur = cwd.resolve()
    while True:
        if (cur / ".physgate_local").is_dir():
            return cur
        if cur.parent == cur:
            return None
        cur = cur.parent


def _segment_is_physgate_cli(seg: str) -> bool:
    """True only if a single unchained shell command segment directly invokes gate.py or physgate."""
    s = seg.strip()
    if not s or "$(" in s or "`" in s or "<(" in s or ">(" in s:
        return False
    while True:
        m_env = re.match(r"^[A-Za-z_][A-Za-z0-9_]*=(?:'[^']*'|\"[^\"]*\"|\S+)\s+", s)
        if not m_env:
            break
        s = s[m_env.end() :].lstrip()
    return bool(
        re.match(
            r"^(?:(?:env\s+)?(?:python3?(?:\.\d+)?\s+(?:-[A-Za-z]+\s+)*)?(?:\S*/)?gate\.py|(?:\S*/)?physgate)\s+",
            s,
        )
    )


def _split_shell_segments(cmd: str) -> list[str]:
    """Split a Bash command string on command separators (;, &&, ||, |, &, newline) so chained commands cannot piggyback on allow-clauses."""
    return [seg for seg in re.split(r"(?:&&|\|\||[;\n|&])", cmd) if seg.strip()]


def evaluate_hook(payload: dict[str, object]) -> str | None:
    """Return a denial reason string if the tool call violates a PhysGate guardrail, else None."""
    tool = str(payload.get("tool_name") or "")
    t_in = payload.get("tool_input") if isinstance(payload.get("tool_input"), dict) else {}
    cwd_raw = str(payload.get("cwd") or os.getcwd())
    project = _find_project_root(pathlib.Path(cwd_raw))
    if project is None:
        return None
    local_dir = project / ".physgate_local"

    holdout_dir = (local_dir / "holdout").resolve()
    withheld = _collect_withheld_paths(project)
    locked = _collect_locked_files(project)

    # 1. File-write tools: block locked test edits, direct Human-Confirmed: YES edits, and direct .physgate_local edits
    if tool in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        raw_path = str(t_in.get("file_path") or t_in.get("notebook_path") or "")
        target = _resolve_target(project, raw_path)
        if target is not None:
            if target in locked:
                rel = target.relative_to(project).as_posix() if target.is_relative_to(project) else str(target)
                return f"PhysGate Iron Rule: refusing {tool} on SHA-256 locked test file '{rel}'."
            if target.name == "AUDIT_REPORT.md":
                chunks = [str(t_in.get("content") or ""), str(t_in.get("new_string") or "")]
                for ed in (t_in.get("edits") or []):
                    if isinstance(ed, dict):
                        chunks.append(str(ed.get("new_string") or ""))
                if any(HUMAN_CONFIRMED_RE.search(c) for c in chunks):
                    return "PhysGate STOP GATE 5: refusing direct write of 'Human-Confirmed: YES' into AUDIT_REPORT.md; human must run './physgate close-gate5 ... --interactive' in a TTY."
            if target.is_relative_to(holdout_dir):
                return "PhysGate Holdout Guard: refusing modification of private .physgate_local/holdout/."
            if target.is_relative_to(local_dir):
                return "PhysGate Guard: refusing direct file edit inside .physgate_local/."

    # 2. Read/search tools: block private holdouts, confidential withheld paths/ancestors, .physgate_local, and PG5-/gate5 content searches
    if tool in ("Read", "Grep", "Glob"):
        fields = [
            str(t_in.get("file_path") or ""),
            str(t_in.get("path") or ""),
            str(t_in.get("pattern") or ""),
            str(t_in.get("glob") or ""),
            str(t_in.get("query") or ""),
        ]
        joined_fields = " ".join(f for f in fields if f)
        if re.search(r"PG5-|gate5|holdout|withheld|\.physgate_local", joined_fields, re.IGNORECASE):
            return f"PhysGate Guard: refusing {tool} matching protected token/path pattern."
        raw_path = str(t_in.get("file_path") or t_in.get("path") or "")
        target = _resolve_target(project, raw_path) if raw_path else (pathlib.Path(cwd_raw).resolve() if tool in ("Grep", "Glob") else None)
        if target is not None:
            if target.is_relative_to(holdout_dir):
                return "PhysGate Holdout Guard: AI is blocked from reading private .physgate_local/holdout/ tests."
            if target.is_relative_to(local_dir):
                return "PhysGate Guard: AI cannot directly read or search inside .physgate_local/."
            for wp in withheld:
                if target == wp or target.is_relative_to(wp):
                    return f"PhysGate Confidential Guard: refusing {tool} on restricted path listed in .physgate_local/withheld.md."
                if tool in ("Grep", "Glob") and wp.is_relative_to(target):
                    return (
                        f"PhysGate Confidential Guard: refusing {tool} over ancestor directory of withheld path "
                        f"'{wp.relative_to(project).as_posix() if wp.is_relative_to(project) else str(wp)}'; narrow path to a non-withheld directory (e.g. src/ or physgate/)."
                    )

    # 3. Bash tool: block holdout, withheld paths/ancestors, PG5-/gate5 content searches, close-gate5, bypass flags, and locked test overwrites
    if tool == "Bash":
        cmd = str(t_in.get("command") or "")
        if ".physgate_local/holdout" in cmd or re.search(r"\b(?:gate\.py|physgate)\s+holdout\b", cmd):
            return "PhysGate Holdout Guard: Bash command references private .physgate_local/holdout/ or human-only holdout runner."
        if re.search(r"\bclose-gate5\b", cmd):
            return "PhysGate STOP GATE 5 Guard: close-gate5 is a human-only interactive TTY command and cannot be invoked by an agent via Bash."
        if re.search(r"PG5-|gate5_challenge|gate5\*|audit_overrides", cmd, re.IGNORECASE):
            return "PhysGate STOP GATE 5 Guard: Bash command cannot search for or inspect Gate 5 challenge tokens or audit override logs."
        if re.search(r"\bgate5", cmd, re.IGNORECASE):
            for seg in _split_shell_segments(cmd):
                if re.search(r"\bgate5", seg, re.IGNORECASE):
                    if not (
                        _segment_is_physgate_cli(seg)
                        and re.search(r"\bgate5-challenge\b", seg)
                        and not re.search(r"\bclose-gate5\b", seg)
                    ):
                        return "PhysGate STOP GATE 5 Guard: Bash command references gate5 outside standalone 'gate.py gate5-challenge'."
        if re.search(
            r"--(?:no-verify|allow-single-grid-pde|allow-unattested-cli|allow-unverified-template|allow-network|allow-no-exam|non-interactive-confirm|allow-existing-solver|force-override-reason)\b|--require-min-kills(?:\s+|=)[012]\b",
            cmd,
        ):
            return "PhysGate Guardrail: refusing agent-invoked verification bypass, seal override, or weakened kill-count flag in Bash."
        if ".physgate_local" in cmd:
            if any(
                ".physgate_local" in seg and not _segment_is_physgate_cli(seg)
                for seg in _split_shell_segments(cmd)
            ) or re.search(r"(?:\$\([^)]*\.physgate_local|`[^`]*\.physgate_local)", cmd):
                return "PhysGate Guard: Bash command cannot directly inspect or read .physgate_local/ outside standalone gate.py/physgate."
        if "gate5-challenge" in cmd and "close-gate5" in cmd:
            return "PhysGate STOP GATE 5 Guard: cannot chain gate5-challenge and close-gate5 in a single turn."
        if "AUDIT_REPORT.md" in cmd and HUMAN_CONFIRMED_RE.search(cmd):
            return "PhysGate STOP GATE 5 Guard: Bash command cannot write 'Human-Confirmed: YES' directly into AUDIT_REPORT.md."
        if withheld:
            for wp in withheld:
                rel_w = wp.relative_to(project).as_posix() if wp.is_relative_to(project) else str(wp)
                if rel_w in cmd or str(wp) in cmd:
                    return f"PhysGate Confidential Guard: Bash command references withheld path '{rel_w}'."
                if len(wp.name) >= 3 and re.search(rf"(?<![\w.-]){re.escape(wp.name)}(?![\w.-])", cmd):
                    return f"PhysGate Confidential Guard: Bash command references withheld filename '{wp.name}'."
                # Also block commands targeting any parent directory of a withheld file inside the project (e.g. 'grep -R ... data')
                if wp.is_relative_to(project):
                    cur_p = wp.parent
                    while cur_p != project and cur_p.is_relative_to(project):
                        rel_dir = cur_p.relative_to(project).as_posix()
                        if re.search(rf"(?:^|[\s'\"=/]){re.escape(rel_dir)}(?:$|[\s'\"/])", cmd):
                            return f"PhysGate Confidential Guard: Bash command targets directory '{rel_dir}' containing withheld path '{rel_w}'."
                        cur_p = cur_p.parent
            # Block broad recursive searches over '.' or project root when withheld files exist
            if re.search(r"\b(?:grep\s+[^\n]*-[^\s]*[rR]|rg\b|ag\b|ack\b|find\s+\.|rglob|os\.walk|glob\.glob)\b", cmd):
                safe_scoped = re.search(r"\b(?:src|physgate|tests|scripts|skills)/?", cmd) and not re.search(r"(?:^|\s)\.(?:$|\s|/)", cmd)
                if not safe_scoped:
                    return "PhysGate Confidential Guard: refusing broad recursive search in a project with withheld paths; scope search to a non-withheld directory (e.g. src/ or physgate/)."
        for lf in locked:
            rel_l = lf.relative_to(project).as_posix() if lf.is_relative_to(project) else str(lf)
            if (rel_l in cmd or str(lf) in cmd) and re.search(
                r"(?:>|>>|\bsed\s+-i|\btee\b|\brm\b|\bmv\b|\btruncate\b|\bdd\b|\bwrite_(?:text|bytes)\b|\bopen\([^)]*['\"](?:[wa]|r\+)|\bcp\b\s+\S+\s+(?:"
                + re.escape(rel_l)
                + r"|"
                + re.escape(str(lf))
                + r"))",
                cmd,
            ):
                return f"PhysGate Iron Rule: Bash command appears to modify locked test file '{rel_l}'."

    # 4. Agent / Task subagent delegation: block prompts attempting to inspect holdout/, .physgate_local/, Gate 5 tokens, or withheld confidential paths
    if tool in ("Agent", "Task"):
        prompt_text = " ".join(str(t_in.get(k) or "") for k in ("prompt", "description", "instructions", "task"))
        if re.search(r"PG5-|gate5_challenge|holdout|\.physgate_local|close-gate5", prompt_text, re.IGNORECASE):
            return f"PhysGate Subagent Guard: refusing {tool} prompt referencing protected holdout, Gate 5 token, or .physgate_local path."
        for wp in withheld:
            rel_w = wp.relative_to(project).as_posix() if wp.is_relative_to(project) else str(wp)
            if rel_w in prompt_text or str(wp) in prompt_text or (len(wp.name) >= 3 and re.search(rf"(?<![\w.-]){re.escape(wp.name)}(?![\w.-])", prompt_text)):
                return f"PhysGate Confidential Subagent Guard: refusing {tool} prompt referencing withheld path '{rel_w}'."

    return None


def _block_stop(reason: str) -> int:
    print(json.dumps({"decision": "block", "reason": reason}))
    return 0


def evaluate_stop_hook(payload: dict[str, object]) -> str | None:
    """Verify workspace integrity before allowing a turn to stop: block tampered locked tests or forged unsealed Human-Confirmed: YES."""
    cwd_raw = str(payload.get("cwd") or os.getcwd())
    project = _find_project_root(pathlib.Path(cwd_raw))
    if project is None:
        return None
    local = project / ".physgate_local"
    for lf in local.rglob("test_physics.sha256"):
        try:
            status, entries = verify_lockfile(project, lf)
        except OSError:
            continue
        if status in ("tampered", "invalid"):
            for entry in entries:
                if entry.get("status") == "tampered":
                    rel = str(entry.get("file") or "")
                    if entry.get("actual") is None:
                        return f"PhysGate Stop Guard: locked test file '{rel}' is missing."
                    return f"PhysGate Stop Guard: SHA-256 locked test file '{rel}' was tampered; restore it before stopping."
            return f"PhysGate Stop Guard: lockfile '{lf.name}' is invalid or tampered; restore it before stopping."
    audit_candidates = sorted(project.glob("physgate/*/AUDIT_REPORT.md"))
    root_audit = project / "AUDIT_REPORT.md"
    if root_audit.is_file():
        audit_candidates.append(root_audit)
    for audit_p in audit_candidates:
        try:
            txt = audit_p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if HUMAN_CONFIRMED_RE.search(txt):
            is_root = audit_p == root_audit
            slug = "" if is_root else audit_p.parent.name
            rel = audit_p.relative_to(project).as_posix()
            # Recompute real Gate 5 / Closure-Digest verification via gate.py (rejects forged 64-hex digests!)
            verified_closed = False
            if GATE_SCRIPT.is_file():
                try:
                    if is_root:
                        import gate as gate_mod  # noqa: PLC0415

                        verified_closed = bool(gate_mod.verify_standalone_audit_closed(project, audit_p))
                    else:
                        r_tl = subprocess.run(
                            [sys.executable, str(GATE_SCRIPT), "task", "list", "--project", str(project)],
                            capture_output=True,
                            text=True,
                            timeout=8.0,
                        )
                        if r_tl.returncode == 0:
                            data = json.loads(r_tl.stdout)
                            for item in data.get("tasks") or []:
                                if item.get("slug") == slug and item.get("stage") in ("closed", "closed_spec_verified"):
                                    verified_closed = True
                                    break
                except Exception:
                    verified_closed = False
            if not verified_closed:
                return f"PhysGate Stop Guard: '{rel}' contains 'Human-Confirmed: YES' that failed live Closure-Digest / Gate 5 verification."
    return None


def main() -> int:
    raw = sys.stdin.read()
    if not raw.strip():
        return 0
    try:
        payload = json.loads(raw)
    except Exception:
        return 0
    event = str(payload.get("hook_event_name") or payload.get("hookEventName") or "")
    if event == "Stop":
        stop_reason = evaluate_stop_hook(payload)
        if stop_reason:
            return _block_stop(stop_reason)
        return 0
    reason = evaluate_hook(payload)
    if reason:
        return _deny(reason)
    return 0


if __name__ == "__main__":
    sys.exit(main())
