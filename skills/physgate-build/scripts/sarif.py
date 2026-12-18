"""PhysGate SARIF 2.1.0 report serializer and finding converters for CI/CD and GitHub Code Scanning."""

from __future__ import annotations

import pathlib
import re
import sys
from typing import Any

_SCRIPTS_DIR = str(pathlib.Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from common import VERSION

SARIF_SCHEMA = "https://json.schemastore.org/sarif-2.1.0.json"
SARIF_VERSION = "2.1.0"
_VALID_LEVELS = frozenset({"error", "warning", "note", "none"})
_FILE_LINE_RE = re.compile(r"^([^:\n]+):(\d+)(?:\s+\([^)]*\))?:\s*(.+)$")
_FILE_ONLY_RE = re.compile(r"^([^:\n]+):\s*(.+)$")
_INLINE_LINE_RE = re.compile(r"\bline\s+(\d+)\b", re.IGNORECASE)


def _normalize_uri(raw: str) -> str:
    cleaned = (raw or "").strip().replace("\\", "/")
    while cleaned.startswith("./"):
        cleaned = cleaned[2:]
    return cleaned or "unknown"


def _normalize_level(raw: str | None) -> str:
    val = (raw or "error").strip().lower()
    return val if val in _VALID_LEVELS else "error"


def _rule_name_from_id(rule_id: str) -> str:
    tokens = re.findall(r"[A-Za-z0-9]+", rule_id)
    return "".join(tok.capitalize() for tok in tokens) or "PhysGateFinding"


def _build_basename_lookup(files_checked: list[str]) -> dict[str, str]:
    counts: dict[str, int] = {}
    mapping: dict[str, str] = {}
    for rel in files_checked:
        norm = _normalize_uri(str(rel))
        base = pathlib.PurePosixPath(norm).name
        counts[base] = counts.get(base, 0) + 1
        mapping[base] = norm
    return {b: p for b, p in mapping.items() if counts.get(b) == 1}


def _parse_violation_location(
    raw_msg: str,
    basename_map: dict[str, str],
    fallback_uri: str,
) -> tuple[str, int, str]:
    m = _FILE_LINE_RE.match(raw_msg.strip())
    if m:
        fname, ln_str, detail = m.group(1).strip(), m.group(2), m.group(3).strip()
        uri = basename_map.get(pathlib.PurePosixPath(fname.replace("\\", "/")).name, _normalize_uri(fname))
        return uri, max(1, int(ln_str)), detail
    m2 = _FILE_ONLY_RE.match(raw_msg.strip())
    if m2:
        fname, detail = m2.group(1).strip(), m2.group(2).strip()
        uri = basename_map.get(pathlib.PurePosixPath(fname.replace("\\", "/")).name, _normalize_uri(fname))
        return uri, 1, detail
    return _normalize_uri(fallback_uri), 1, raw_msg.strip()


def build_sarif_report(
    tool_command: str,
    findings: list[dict[str, Any]],
    version: str = VERSION,
) -> dict[str, Any]:
    """Serialize PhysGate findings into a strict OASIS SARIF 2.1.0 JSON-compatible dictionary."""
    cmd_clean = (tool_command or "audit").strip()
    cmd_line = cmd_clean if cmd_clean.startswith("physgate") else f"physgate {cmd_clean}"

    rules_by_id: dict[str, dict[str, Any]] = {}
    results: list[dict[str, Any]] = []

    for item in findings:
        rule_id = str(item.get("rule_id") or item.get("ruleId") or "PHYSGATE/FINDING").strip()
        level = _normalize_level(str(item.get("level") or "error"))
        msg_text = str(item.get("message") or rule_id).strip()
        uri = _normalize_uri(str(item.get("uri") or item.get("file") or item.get("path") or "unknown"))
        raw_line = item.get("line", item.get("startLine", 1))
        try:
            start_line = max(1, int(raw_line))
        except (TypeError, ValueError):
            start_line = 1

        if rule_id not in rules_by_id:
            short_desc = str(item.get("short_description") or msg_text).strip()
            rule_name = str(item.get("rule_name") or _rule_name_from_id(rule_id)).strip()
            rules_by_id[rule_id] = {
                "id": rule_id,
                "name": rule_name,
                "shortDescription": {"text": short_desc},
                "defaultConfiguration": {"level": level},
            }

        results.append(
            {
                "ruleId": rule_id,
                "level": level,
                "message": {"text": msg_text},
                "locations": [
                    {
                        "physicalLocation": {
                            "artifactLocation": {"uri": uri},
                            "region": {"startLine": start_line},
                        }
                    }
                ],
            }
        )

    return {
        "$schema": SARIF_SCHEMA,
        "version": SARIF_VERSION,
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "PhysGate",
                        "version": str(version),
                        "informationUri": "https://github.com/oldsixxiaolv/PhysGate",
                        "rules": list(rules_by_id.values()),
                    }
                },
                "invocations": [
                    {
                        "commandLine": cmd_line,
                        "executionSuccessful": True,
                    }
                ],
                "results": results,
            }
        ],
    }


def findings_from_audit_solver(report: dict[str, Any]) -> list[dict[str, Any]]:
    """Convert `cmd_audit_solver` JSON output into normalized SARIF finding records."""
    checked = [str(f) for f in (report.get("files_checked") or [])]
    bmap = _build_basename_lookup(checked)
    fallback_uri = checked[0] if checked else "solver.py"
    findings: list[dict[str, Any]] = []

    for raw in report.get("violations") or []:
        msg_raw = str(raw)
        uri, line, detail = _parse_violation_location(msg_raw, bmap, fallback_uri)
        low = detail.lower()
        if "rng" in low or "rand()" in low or "random_number" in low:
            rule_id = "PHYSGATE/SOLVER-UNSEEDED-RNG"
            short_desc = "Unseeded or global mutable RNG in physics solver"
        elif "solve_ivp" in low:
            rule_id = "PHYSGATE/SOLVER-BARE-SOLVE-IVP"
            short_desc = "scipy.integrate.solve_ivp() missing explicit rtol and atol"
        elif "low-precision" in low or "single-precision" in low or "float32" in low or "float16" in low:
            rule_id = "PHYSGATE/SOLVER-LOW-PRECISION"
            short_desc = "Low-precision floating-point downcast in physics solver"
        elif "catastrophic cancellation" in low:
            rule_id = "PHYSGATE/SOLVER-CANCELLATION"
            short_desc = "Catastrophic floating-point cancellation expression"
        elif "fftfreq" in low:
            rule_id = "PHYSGATE/SOLVER-BARE-FFTFREQ"
            short_desc = "Angular wavenumber missing 2*pi factor on fftfreq()"
        elif "syntaxerror" in low:
            rule_id = "PHYSGATE/SOLVER-SYNTAX-ERROR"
            short_desc = "Python syntax error in solver file"
        else:
            rule_id = "PHYSGATE/SOLVER-SAFETY"
            short_desc = "Numerical safety violation in physics solver"

        findings.append(
            {
                "rule_id": rule_id,
                "short_description": short_desc,
                "level": "error",
                "message": detail,
                "uri": uri,
                "line": line,
            }
        )
    return findings


def findings_from_audit_tolerances(report: dict[str, Any]) -> list[dict[str, Any]]:
    """Convert `cmd_audit_tolerances` JSON output into normalized SARIF finding records."""
    checked = [str(f) for f in (report.get("files_checked") or [])]
    bmap = _build_basename_lookup(checked)
    fallback_uri = checked[0] if checked else "tests/test_physics.py"
    findings: list[dict[str, Any]] = []

    for raw in report.get("violations") or []:
        msg_raw = str(raw)
        uri, line, detail = _parse_violation_location(msg_raw, bmap, fallback_uri)
        low = detail.lower()
        if "missing mandatory '# physgate-tier:'" in low:
            rule_id = "PHYSGATE/TOL-MISSING-TIER"
            short_desc = "Tolerance comparison missing mandatory # physgate-tier annotation"
        elif "bare " in low or "without explicit" in low:
            rule_id = "PHYSGATE/TOL-BARE-CLOSE"
            short_desc = "Bare tolerance helper hides implicit rtol/atol defaults"
        elif "exceeds " in low or "precision must be literal >=" in low:
            rule_id = "PHYSGATE/TOL-CEILING-EXCEEDED"
            short_desc = "Test tolerance exceeds PhysGate verification tier ceiling"
        elif "non-literal" in low or "must be a numeric literal" in low:
            rule_id = "PHYSGATE/TOL-NON-LITERAL"
            short_desc = "Non-literal tolerance expression cannot be statically verified"
        elif "syntaxerror" in low:
            rule_id = "PHYSGATE/TOL-SYNTAX-ERROR"
            short_desc = "Python syntax error in physics test file"
        else:
            rule_id = "PHYSGATE/TOL-POLICY"
            short_desc = "Verification tolerance policy violation"

        findings.append(
            {
                "rule_id": rule_id,
                "short_description": short_desc,
                "level": "error",
                "message": detail,
                "uri": uri,
                "line": line,
            }
        )
    return findings


def findings_from_spec_validate(spec_rel: str, errors: list[str]) -> list[dict[str, Any]]:
    """Convert `validate_physics_spec` error strings into normalized SARIF finding records."""
    uri = _normalize_uri(spec_rel or "physics.yaml")
    findings: list[dict[str, Any]] = []

    for err in errors:
        msg = str(err).strip()
        low = msg.lower()
        m_ln = _INLINE_LINE_RE.search(msg)
        line = max(1, int(m_ln.group(1))) if m_ln else 1

        if (
            "disallowed identifier" in low
            or "imports are not allowed" in low
            or "disallowed dunder" in low
            or "invalid exception" in low
            or "dotted python identifier" in low
        ):
            rule_id = "PHYSGATE/SPEC-SECURITY"
            short_desc = "Disallowed expression or unsafe identifier in physics.yaml"
        elif "exceeds " in low or "invalid tier" in low or "tolerance_tier" in low:
            rule_id = "PHYSGATE/SPEC-TOLERANCE"
            short_desc = "Tolerance ceiling or tier violation in physics.yaml"
        elif "placeholder" in low or "not empty/default/tbd" in low:
            rule_id = "PHYSGATE/SPEC-PLACEHOLDER"
            short_desc = "Unfilled placeholder value in physics.yaml"
        elif "unknown " in low:
            rule_id = "PHYSGATE/SPEC-UNKNOWN-KEY"
            short_desc = "Unknown schema key in physics.yaml"
        elif "missing required" in low:
            rule_id = "PHYSGATE/SPEC-MISSING-REQUIRED"
            short_desc = "Missing required section or metadata in physics.yaml"
        elif "syntax error" in low:
            rule_id = "PHYSGATE/SPEC-SYNTAX"
            short_desc = "Python snippet syntax error in physics.yaml"
        else:
            rule_id = "PHYSGATE/SPEC-SCHEMA"
            short_desc = "Physics Spec v1 validation error"

        findings.append(
            {
                "rule_id": rule_id,
                "short_description": short_desc,
                "level": "error",
                "message": msg,
                "uri": uri,
                "line": line,
            }
        )
    return findings


def findings_from_semantic_mutations(solver_rel: str, report: dict[str, Any]) -> list[dict[str, Any]]:
    """Convert `run_semantic_mutation_suite` report into SARIF findings for survived mutants or baseline errors."""
    uri = _normalize_uri(solver_rel or str(report.get("solver") or "solver.py"))
    findings: list[dict[str, Any]] = []

    if report.get("status") == "error":
        findings.append(
            {
                "rule_id": "PHYSGATE/MUTATION-BASELINE-FAILED",
                "short_description": "Baseline physics test suite failed before semantic mutation",
                "level": "error",
                "message": str(report.get("message") or "Baseline test suite failed before mutation"),
                "uri": uri,
                "line": 1,
            }
        )
        return findings

    for m in report.get("mutants") or []:
        if str(m.get("verdict") or "") != "survived":
            continue
        cat = str(m.get("category") or "semantic").strip()
        cat_slug = re.sub(r"[^A-Za-z0-9]+", "-", cat).strip("-").upper() or "SEMANTIC"
        mid = str(m.get("id") or "SM")
        desc = str(m.get("description") or f"Survived {cat} mutant").strip()
        try:
            line = max(1, int(m.get("line") or 1))
        except (TypeError, ValueError):
            line = 1
        findings.append(
            {
                "rule_id": f"PHYSGATE/MUTANT-{cat_slug}",
                "short_description": f"Survived physics semantic mutant ({cat})",
                "level": "error",
                "message": f"[{mid}] Survived {cat} mutant: {desc} (locked tests still exited 0)",
                "uri": uri,
                "line": line,
            }
        )
    return findings
