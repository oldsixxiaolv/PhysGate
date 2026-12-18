"""PhysGate zero-dependency JSON-RPC 2.0 stdio MCP server (`physgate mcp` / `physgate-mcp`).

Supports both newline-delimited JSON stdio transport and LSP-style `Content-Length: N`
framing automatically on stdin, replying in the matching framing style on stdout.
Stdout is reserved strictly for JSON-RPC frames; never prints noise to stdout.
"""

from __future__ import annotations

import argparse
from collections.abc import Sequence
import contextlib
import importlib
import io
import json
import os
import pathlib
import subprocess
import sys
from typing import Any, BinaryIO

from physgate import __version__, find_scripts_dir

MCP_PROTOCOL_VERSION = "2024-11-05"
SUPPORTED_PROTOCOL_VERSIONS = (
    "2024-11-05",
    "2025-03-26",
    "2025-06-18",
)
_MAX_FRAME_BYTES = 16 * 1024 * 1024


def _ensure_scripts_on_path() -> pathlib.Path:
    scripts_dir = find_scripts_dir()
    scripts_str = str(scripts_dir)
    if sys.path[:1] != [scripts_str]:
        if scripts_str in sys.path:
            sys.path.remove(scripts_str)
        sys.path.insert(0, scripts_str)
    return scripts_dir


def _load_script_module(name: str) -> Any:
    _ensure_scripts_on_path()
    return importlib.import_module(name)


def _resolve_project(raw_project: Any) -> pathlib.Path:
    raw = str(raw_project if raw_project is not None else ".").strip() or "."
    if any(ch in raw for ch in ("\x00", "\n", "\r")):
        raise ValueError(f"Invalid control character in project path: {raw!r}")
    project = pathlib.Path(raw).expanduser().resolve()
    if not project.is_dir():
        raise FileNotFoundError(f"Project directory does not exist: {project}")
    return project


def _parse_trailing_json(text: str) -> dict[str, Any] | None:
    stripped = text.strip()
    if not stripped:
        return None
    try:
        parsed = json.loads(stripped)
        if isinstance(parsed, dict):
            return parsed
    except Exception:
        pass
    lines = stripped.splitlines()
    for idx in range(len(lines) - 1, -1, -1):
        if lines[idx].lstrip().startswith("{"):
            chunk = "\n".join(lines[idx:])
            try:
                parsed = json.loads(chunk)
                if isinstance(parsed, dict):
                    return parsed
            except Exception:
                continue
    return None


def _tool_spec_validate(args: dict[str, Any]) -> dict[str, Any]:
    common = _load_script_module("common")
    ps = _load_script_module("physics_spec")
    project = _resolve_project(args.get("project"))
    spec_raw = str(args.get("spec_path") or "physics.yaml").strip() or "physics.yaml"
    spec_file, rel = common.check_safe_regular_file(project, spec_raw)
    try:
        data = ps.load_physics_spec(spec_file)
    except Exception as exc:
        return {
            "status": "error",
            "file": rel,
            "errors": [f"Parse error: {exc}"],
            "extends": [],
            "summary": {},
        }
    errs = ps.validate_physics_spec(data)
    raw_ext = data.get("extends")
    extends_list = [raw_ext] if isinstance(raw_ext, str) else (list(raw_ext) if isinstance(raw_ext, list) else [])
    summary = {
        "schema_version": data.get("schema_version"),
        "name": data.get("name"),
        "domain": data.get("domain"),
        "target": data.get("target"),
        "counts": {
            "quantities": len(data.get("quantities") or []),
            "boundary_rejects": len((data.get("validity") or {}).get("boundary_rejects") or []),
            "invariants": len(data.get("invariants") or []),
            "limits": len(data.get("limits") or []),
            "custom_tests": len(data.get("custom_tests") or []),
        },
    }
    return {
        "status": "ok" if not errs else "error",
        "file": rel,
        "errors": errs,
        "extends": extends_list,
        "summary": summary,
    }


def _tool_lock(args: dict[str, Any]) -> dict[str, Any]:
    gate = _load_script_module("gate")
    project = _resolve_project(args.get("project"))
    spec_path = str(args.get("spec_path") or "physics.yaml").strip() or "physics.yaml"
    raw_absent = args.get("solver_absent")
    if raw_absent is None:
        solver_absent: list[str] = []
    elif isinstance(raw_absent, str):
        solver_absent = [raw_absent] if raw_absent.strip() else []
    elif isinstance(raw_absent, list) and all(isinstance(x, str) for x in raw_absent):
        solver_absent = [x for x in raw_absent if x.strip()]
    else:
        raise ValueError("solver_absent must be a string or list of strings")

    ns = argparse.Namespace(
        project=str(project),
        test_files=[spec_path],
        out=str(args.get("out") or "").strip(),
        task="",
        tier="",
        allow_single_grid_pde=False,
        solver_absent=solver_absent,
        baseline=bool(args.get("baseline", False)),
        allow_existing_solver=False,
    )
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = int(gate.cmd_lock(ns))
    parsed = _parse_trailing_json(buf.getvalue())
    if parsed is not None:
        parsed.setdefault("exit_code", rc)
        return parsed
    return {"status": "ok" if rc == 0 else "error", "exit_code": rc, "output": buf.getvalue().strip()}


def _tool_test_canary(args: dict[str, Any]) -> dict[str, Any]:
    common = _load_script_module("common")
    scripts_dir = _ensure_scripts_on_path()
    project = _resolve_project(args.get("project"))
    solver_raw = str(args.get("solver") or "").strip()
    if not solver_raw:
        raise ValueError("'solver' argument is required")
    _, solver_rel = common.check_safe_regular_file(project, solver_raw)

    cmd = [sys.executable, "-B", str(scripts_dir / "gate.py"), "test"]
    target_raw = str(args.get("target") or "").strip()
    target_rel = ""
    if target_raw:
        cand = pathlib.Path(target_raw)
        resolved = (project / cand).resolve() if not cand.is_absolute() else cand.resolve()
        if not resolved.exists() or not resolved.is_relative_to(project):
            raise FileNotFoundError(f"Invalid or missing test target inside project: {target_raw}")
        target_rel = resolved.relative_to(project).as_posix()
        cmd.append(target_rel)
    cmd.extend(["--canary", solver_rel, "--project", str(project)])

    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    proc = subprocess.run(
        cmd,
        cwd=project,
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )
    parsed = _parse_trailing_json(proc.stdout)
    combined = (proc.stdout + ("\n" + proc.stderr if proc.stderr.strip() else "")).strip()
    if parsed is not None and "canary" in parsed:
        summary_lines = [ln for ln in proc.stdout.splitlines() if ln.strip() and not ln.lstrip().startswith(("{", "}", '"'))]
        return {
            "status": str(parsed.get("status") or ("ok" if proc.returncode == 0 else "error")),
            "lock_verified": True,
            "tests_passed": True,
            "canary": str(parsed.get("canary")),
            "solver": solver_rel,
            "target": target_rel or None,
            "message": str(parsed.get("message") or ""),
            "pytest_summary": summary_lines[-1] if summary_lines else "",
            "exit_code": proc.returncode,
        }
    if parsed is not None and parsed.get("status") == "error":
        return {
            "status": "error",
            "lock_verified": False,
            "tests_passed": False,
            "canary": "skipped",
            "solver": solver_rel,
            "target": target_rel or None,
            "message": str(parsed.get("message") or "Test execution blocked"),
            "detail": parsed,
            "exit_code": proc.returncode,
        }
    tail_lines = combined.splitlines()
    return {
        "status": "ok" if proc.returncode == 0 else "failed",
        "lock_verified": True,
        "tests_passed": proc.returncode == 0,
        "canary": "skipped" if proc.returncode != 0 else "unknown",
        "solver": solver_rel,
        "target": target_rel or None,
        "pytest_summary": tail_lines[-1] if tail_lines else "",
        "output": combined[-2000:],
        "exit_code": proc.returncode,
    }


def _tool_audit_solver(args: dict[str, Any]) -> dict[str, Any]:
    common = _load_script_module("common")
    ast_audits = _load_script_module("ast_audits")
    gate = _load_script_module("gate")
    project = _resolve_project(args.get("project"))
    solver_raw = str(args.get("solver") or "").strip()
    if not solver_raw:
        raise ValueError("'solver' argument is required")
    src, rel = common.check_safe_regular_file(project, solver_raw)
    allow_f32 = bool(args.get("allow_float32", False)) or bool(gate._physics_spec_allows_float32(project, [rel]))
    violations = ast_audits.audit_solver_safety(src, allow_float32=allow_f32)
    return {
        "status": "ok" if not violations else "violation",
        "files_checked": [rel],
        "allow_float32": allow_f32,
        "violations": violations,
    }


def _tool_audit_tolerances(args: dict[str, Any]) -> dict[str, Any]:
    common = _load_script_module("common")
    ast_audits = _load_script_module("ast_audits")
    project = _resolve_project(args.get("project"))
    target_raw = str(args.get("target") or "tests/test_physics.py").strip() or "tests/test_physics.py"
    raw_p = pathlib.Path(target_raw)
    cand = (project / raw_p) if not raw_p.is_absolute() else raw_p
    if cand.is_symlink():
        raise PermissionError(f"Refusing symlink target: {target_raw}")
    resolved = cand.resolve()
    if not resolved.is_relative_to(project) or not resolved.exists():
        raise FileNotFoundError(f"Missing or out-of-project test target: {target_raw}")

    checked: list[str] = []
    violations: list[str] = []
    if resolved.is_dir():
        test_files = sorted(resolved.rglob("test_*.py"))
        if not test_files:
            raise FileNotFoundError(f"No test_*.py files found under directory: {target_raw}")
        for tf in test_files:
            src, rel = common.check_safe_regular_file(project, str(tf))
            checked.append(rel)
            violations.extend(ast_audits.audit_test_tolerances(src))
    else:
        src, rel = common.check_safe_regular_file(project, target_raw)
        checked.append(rel)
        violations.extend(ast_audits.audit_test_tolerances(src))

    return {
        "status": "ok" if not violations else "violation",
        "files_checked": checked,
        "violations": violations,
    }


def _tool_semantic_mutate(args: dict[str, Any]) -> dict[str, Any]:
    common = _load_script_module("common")
    gate = _load_script_module("gate")
    mutations = _load_script_module("mutations")
    project = _resolve_project(args.get("project"))
    solver_raw = str(args.get("solver") or "").strip()
    if not solver_raw:
        raise ValueError("'solver' argument is required")
    _, solver_rel = common.check_safe_regular_file(project, solver_raw)

    max_mutants = int(args.get("max_mutants", 12))
    if max_mutants < 1 or max_mutants > 50:
        raise ValueError(f"max_mutants must be between 1 and 50 (got {max_mutants})")
    min_score = float(args.get("min_score", 1.0))
    if not (0.0 <= min_score <= 1.0):
        raise ValueError(f"min_score must be between 0.0 and 1.0 (got {min_score})")

    test_target, domain = gate._resolve_mutation_tests_and_domain(
        project,
        slug="",
        tests_arg=str(args.get("tests") or ""),
        domain_arg=str(args.get("domain") or ""),
    )
    report = mutations.run_semantic_mutation_suite(
        project,
        solver_rel,
        test_target,
        domain=domain,
        max_mutants=max_mutants,
        timeout=30,
    )
    score = float(report.get("mutation_score", 0.0)) if report.get("status") != "error" else 0.0
    passed = (report.get("status") == "ok") or (report.get("status") == "survived" and score >= min_score)
    report["tests"] = test_target.relative_to(project).as_posix()
    report["min_score"] = min_score
    report["passed"] = passed
    report["surviving_mutants"] = [m for m in (report.get("mutants") or []) if m.get("verdict") == "survived"]
    return report


def _tool_status(args: dict[str, Any]) -> dict[str, Any]:
    gate = _load_script_module("gate")
    project = _resolve_project(args.get("project"))
    ns = argparse.Namespace(project=str(project), json=True)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        gate.cmd_status(ns)
    parsed = _parse_trailing_json(buf.getvalue())
    if parsed is None:
        raise RuntimeError("Failed to read workspace status JSON")
    return parsed


def _tool_packs(args: dict[str, Any]) -> dict[str, Any]:
    pack_registry = _load_script_module("pack_registry")
    topic = str(args.get("topic") or "").strip().lower()
    catalog = pack_registry.load_pack_catalog()
    if topic:
        packs = [
            entry
            for entry in catalog
            if str(entry.get("topic", "")).lower() == topic or str(entry.get("domain", "")).lower() == topic
        ]
    else:
        packs = list(catalog)
    return {
        "status": "ok",
        "topic": topic or None,
        "count": len(packs),
        "packs": packs,
    }


TOOLS: list[dict[str, Any]] = [
    {
        "name": "physgate_spec_validate",
        "description": "Validate a PhysGate physics.yaml specification (resolving extends: packs) and return structured errors, extends URIs, and section counts.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "spec_path": {
                    "type": "string",
                    "description": "Path to physics.yaml relative to project (default: physics.yaml).",
                },
                "project": {
                    "type": "string",
                    "description": "Project root directory (default: .).",
                },
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "physgate_lock",
        "description": "Atomically validate, compile physics.yaml (plus any declared custom_tests) to pytest, enforce tolerance ceilings, and SHA-256 lock the suite.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "spec_path": {
                    "type": "string",
                    "description": "Path to physics.yaml or test file relative to project (default: physics.yaml).",
                },
                "project": {
                    "type": "string",
                    "description": "Project root directory (default: .).",
                },
                "solver_absent": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional solver paths verified absent before locking (Stage 3b greenfield interlock).",
                },
                "baseline": {
                    "type": "boolean",
                    "description": "Lock tests cleanly against an existing brownfield solver codebase (default: false).",
                },
                "out": {
                    "type": "string",
                    "description": "Optional compiled test output path relative to project.",
                },
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "physgate_test_canary",
        "description": "Verify SHA-256 lockfile integrity, run locked physics pytest suite, and execute NaN canary saboteur against solver to detect stale-cache tests.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "solver": {
                    "type": "string",
                    "description": "Python solver path relative to project to sabotage with NaN canary.",
                },
                "project": {
                    "type": "string",
                    "description": "Project root directory (default: .).",
                },
                "target": {
                    "type": "string",
                    "description": "Optional test file or directory path relative to project.",
                },
            },
            "required": ["solver"],
            "additionalProperties": False,
        },
    },
    {
        "name": "physgate_audit_solver",
        "description": "Run static numerical safety audit on a scientific solver (unseeded RNG, float32 downcast unless waived, catastrophic cancellation, bare solve_ivp/fftfreq).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "solver": {
                    "type": "string",
                    "description": "Solver source file path relative to project.",
                },
                "project": {
                    "type": "string",
                    "description": "Project root directory (default: .).",
                },
                "allow_float32": {
                    "type": "boolean",
                    "description": "Allow float32/f4 downcasts (also auto-enabled when physics.yaml sets numerics.allow_float32: true).",
                },
            },
            "required": ["solver"],
            "additionalProperties": False,
        },
    },
    {
        "name": "physgate_audit_tolerances",
        "description": "Audit Python physics test files for mandatory # physgate-tier annotations and PhysGate verification tier tolerance ceilings.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "target": {
                    "type": "string",
                    "description": "Test file or directory relative to project (default: tests/test_physics.py).",
                },
                "project": {
                    "type": "string",
                    "description": "Project root directory (default: .).",
                },
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "physgate_semantic_mutate",
        "description": "Run the Domain Physics Semantic Mutation Engine against a Python solver in an isolated workspace copy and return mutation_score and surviving mutants.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "solver": {
                    "type": "string",
                    "description": "Python solver path relative to project.",
                },
                "project": {
                    "type": "string",
                    "description": "Project root directory (default: .).",
                },
                "tests": {
                    "type": "string",
                    "description": "Optional test file or directory relative to project.",
                },
                "domain": {
                    "type": "string",
                    "description": "Optional physics domain for mutator priority (auto-read from physics.yaml if omitted).",
                },
                "max_mutants": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "description": "Maximum number of semantic mutants to evaluate (default: 12).",
                },
                "min_score": {
                    "type": "number",
                    "minimum": 0.0,
                    "maximum": 1.0,
                    "description": "Minimum passing mutation score threshold (default: 1.0).",
                },
            },
            "required": ["solver"],
            "additionalProperties": False,
        },
    },
    {
        "name": "physgate_status",
        "description": "Inspect PhysGate workspace status, active profile, root physics.yaml lock state, and per-task stage progress.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "project": {
                    "type": "string",
                    "description": "Project root directory (default: .).",
                },
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "physgate_packs",
        "description": "List built-in PhysGate domain verification packs with physgate:// URIs, pack.yaml mixin paths, keywords, and prioritized semantic mutators.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "topic": {
                    "type": "string",
                    "description": "Optional topic or domain filter (e.g. atmosphere, geoscience-data, pde-numerics, quantum-mechanics, classical-mechanics, general).",
                },
            },
            "additionalProperties": False,
        },
    },
]

_TOOL_HANDLERS = {
    "physgate_spec_validate": _tool_spec_validate,
    "physgate_lock": _tool_lock,
    "physgate_test_canary": _tool_test_canary,
    "physgate_audit_solver": _tool_audit_solver,
    "physgate_audit_tolerances": _tool_audit_tolerances,
    "physgate_semantic_mutate": _tool_semantic_mutate,
    "physgate_status": _tool_status,
    "physgate_packs": _tool_packs,
}


def _jsonrpc_result(req_id: Any, result: dict[str, Any]) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def _jsonrpc_error(req_id: Any, code: int, message: str, data: Any = None) -> dict[str, Any]:
    err: dict[str, Any] = {"code": code, "message": message}
    if data is not None:
        err["data"] = data
    return {"jsonrpc": "2.0", "id": req_id, "error": err}


def handle_jsonrpc_message(msg: Any) -> dict[str, Any] | None:
    """Handle one parsed JSON-RPC 2.0 request or notification; return response dict or None for notifications."""
    if not isinstance(msg, dict):
        return _jsonrpc_error(None, -32600, "Invalid Request: expected JSON object")

    has_id = "id" in msg
    req_id = msg.get("id")
    method = msg.get("method")
    params = msg.get("params")

    if not isinstance(method, str) or not method:
        return _jsonrpc_error(req_id, -32600, "Invalid Request: missing method") if has_id else None

    if params is None:
        params = {}
    elif not isinstance(params, dict):
        return _jsonrpc_error(req_id, -32602, "Invalid params: expected JSON object") if has_id else None

    # Notifications (no id) must never produce a JSON-RPC response frame.
    if method == "notifications/initialized" or (not has_id and method.startswith("notifications/")):
        return None
    if not has_id:
        return None

    if method == "initialize":
        req_ver = str(params.get("protocolVersion") or "").strip()
        negotiated = req_ver if req_ver in SUPPORTED_PROTOCOL_VERSIONS else MCP_PROTOCOL_VERSION
        return _jsonrpc_result(
            req_id,
            {
                "protocolVersion": negotiated,
                "capabilities": {
                    "tools": {"listChanged": False},
                },
                "serverInfo": {
                    "name": "physgate",
                    "version": __version__,
                },
            },
        )

    if method == "ping":
        return _jsonrpc_result(req_id, {})

    if method == "tools/list":
        return _jsonrpc_result(req_id, {"tools": TOOLS})

    if method == "tools/call":
        tool_name = params.get("name")
        if not isinstance(tool_name, str) or tool_name not in _TOOL_HANDLERS:
            return _jsonrpc_error(req_id, -32602, f"Unknown tool: {tool_name!r}")
        tool_args = params.get("arguments")
        if tool_args is None:
            tool_args = {}
        elif not isinstance(tool_args, dict):
            return _jsonrpc_error(req_id, -32602, "Tool arguments must be a JSON object")

        handler = _TOOL_HANDLERS[tool_name]
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                payload = handler(tool_args)
            is_error = False
        except Exception as exc:
            payload = {"status": "error", "message": str(exc)}
            is_error = True

        text = json.dumps(payload, indent=2, ensure_ascii=False)
        return _jsonrpc_result(
            req_id,
            {
                "content": [{"type": "text", "text": text}],
                "structuredContent": payload,
                "isError": is_error,
            },
        )

    return _jsonrpc_error(req_id, -32601, f"Method not found: {method}")


def _read_exact(stream: BinaryIO, n: int) -> bytes:
    chunks: list[bytes] = []
    remaining = n
    while remaining > 0:
        chunk = stream.read(remaining)
        if not chunk:
            break
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def read_frame(stream: BinaryIO) -> tuple[Any, str, str | None]:
    """Read one JSON-RPC message in either newline-delimited JSON or LSP Content-Length framing.

    Returns `(message_or_none_on_eof, framing_style, parse_error_or_none)`.
    """
    while True:
        first_line = stream.readline()
        if first_line == b"":
            return None, "jsonl", None
        stripped = first_line.strip()
        if not stripped:
            continue

        if stripped.startswith((b"{", b"[")):
            try:
                return json.loads(stripped.decode("utf-8")), "jsonl", None
            except Exception as exc:
                return None, "jsonl", f"JSON parse error: {exc}"

        # LSP-style header block (`Content-Length: N\r\n\r\n<payload>`)
        headers: dict[str, str] = {}
        cur_line = first_line
        while cur_line and cur_line.strip():
            decoded = cur_line.decode("ascii", errors="replace").strip()
            if ":" in decoded:
                k, v = decoded.split(":", 1)
                headers[k.strip().lower()] = v.strip()
            cur_line = stream.readline()
            if cur_line == b"":
                return None, "lsp", "Unexpected EOF while reading MCP headers"

        raw_len = headers.get("content-length")
        if raw_len is None:
            return None, "lsp", "Missing Content-Length header"
        try:
            length = int(raw_len)
        except ValueError:
            return None, "lsp", f"Invalid Content-Length header: {raw_len!r}"
        if length <= 0 or length > _MAX_FRAME_BYTES:
            return None, "lsp", f"Content-Length out of allowed bounds: {length}"

        body = _read_exact(stream, length)
        if len(body) < length:
            return None, "lsp", f"Truncated MCP body (expected {length} bytes, got {len(body)})"
        try:
            return json.loads(body.decode("utf-8")), "lsp", None
        except Exception as exc:
            return None, "lsp", f"JSON parse error in framed body: {exc}"


def write_frame(stream: BinaryIO, payload: dict[str, Any], framing: str = "jsonl") -> None:
    """Write one JSON-RPC 2.0 response frame in the requested stdio framing style."""
    body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if framing == "lsp":
        header = f"Content-Length: {len(body)}\r\n\r\n".encode("ascii")
        stream.write(header + body)
    else:
        stream.write(body + b"\n")
    stream.flush()


def serve_stdio(stdin_stream: BinaryIO | None = None, stdout_stream: BinaryIO | None = None) -> int:
    """Serve MCP JSON-RPC 2.0 requests on stdio until clean EOF."""
    in_buf = stdin_stream if stdin_stream is not None else sys.stdin.buffer
    out_buf = stdout_stream if stdout_stream is not None else sys.stdout.buffer

    while True:
        msg, framing, parse_err = read_frame(in_buf)
        if parse_err is not None:
            write_frame(out_buf, _jsonrpc_error(None, -32700, parse_err), framing=framing)
            continue
        if msg is None:
            return 0
        resp = handle_jsonrpc_message(msg)
        if resp is not None:
            write_frame(out_buf, resp, framing=framing)


def main(argv: Sequence[str] | None = None) -> int:
    """Console entry point (`physgate-mcp` / `physgate mcp`)."""
    parser = argparse.ArgumentParser(
        prog="physgate-mcp",
        description="PhysGate zero-dependency JSON-RPC 2.0 stdio MCP server.",
    )
    parser.parse_args(list(argv) if argv is not None else None)
    try:
        return serve_stdio()
    except KeyboardInterrupt:
        return 0
    except BrokenPipeError:
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
