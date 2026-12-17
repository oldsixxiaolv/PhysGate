"""PhysGate Physics Spec Standard v1 (`physics.yaml`): zero-dependency parser, validator & executable pytest compiler.

Unifies physical quantities, conventions, validity boundaries, invariants, degenerate limits,
and numerical/data contracts into a single cross-disciplinary machine-checkable specification.
"""

from __future__ import annotations

import ast
import json
import pathlib
import re
import sys
from typing import Any

_SCRIPTS_DIR = str(pathlib.Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from common import TOLERANCE_TIER_CEILINGS

REQUIRED_SECTIONS = ("quantities", "conventions", "validity", "invariants", "limits", "numerics")
REQUIRED_META = ("schema_version", "name", "domain", "target")
TOLERANCE_CEILINGS = {tier: pair[0] for tier, pair in TOLERANCE_TIER_CEILINGS.items()}
BARE_PLACEHOLDER_RE = re.compile(r"^\s*(?:tbd|todo|default|defaults|待核|placeholder)\s*$", re.IGNORECASE)
DISALLOWED_EXPR_NAMES = frozenset({"__import__", "eval", "exec", "compile", "open", "os", "sys", "subprocess", "pathlib", "shutil"})


def _split_top_level(text: str, sep: str = ",") -> list[str]:
    """Split text by sep while respecting nested {}, [], and single/double quotes."""
    parts: list[str] = []
    buf: list[str] = []
    depth_brace = 0
    depth_brack = 0
    in_s = False
    in_d = False
    esc = False
    for ch in text:
        if esc:
            buf.append(ch)
            esc = False
            continue
        if ch == "\\" and in_d:
            buf.append(ch)
            esc = True
            continue
        if ch == "'" and not in_d:
            in_s = not in_s
            buf.append(ch)
        elif ch == '"' and not in_s:
            in_d = not in_d
            buf.append(ch)
        elif not in_s and not in_d:
            if ch == "{":
                depth_brace += 1
                buf.append(ch)
            elif ch == "}":
                depth_brace = max(0, depth_brace - 1)
                buf.append(ch)
            elif ch == "[":
                depth_brack += 1
                buf.append(ch)
            elif ch == "]":
                depth_brack = max(0, depth_brack - 1)
                buf.append(ch)
            elif ch == sep and depth_brace == 0 and depth_brack == 0:
                parts.append("".join(buf).strip())
                buf = []
            else:
                buf.append(ch)
        else:
            buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        parts.append(tail)
    return parts


def _parse_scalar(raw: str) -> Any:
    s = raw.strip()
    if not s:
        return ""
    if (s.startswith('"') and s.endswith('"')) or (s.startswith("'") and s.endswith("'")):
        if s[0] == '"':
            try:
                return json.loads(s)
            except Exception:
                return s[1:-1]
        return s[1:-1]
    if s.startswith("{") or s.startswith("["):
        try:
            return json.loads(s)
        except Exception:
            if s.startswith("{") and s.endswith("}"):
                inner = s[1:-1].strip()
                out: dict[str, Any] = {}
                if inner:
                    for part in _split_top_level(inner, ","):
                        kv = _split_top_level(part, ":")
                        if len(kv) >= 2:
                            k = kv[0].strip().strip("'\"")
                            v = ":".join(kv[1:])
                            out[k] = _parse_scalar(v)
                return out
            if s.startswith("[") and s.endswith("]"):
                inner = s[1:-1].strip()
                if not inner:
                    return []
                return [_parse_scalar(p) for p in _split_top_level(inner, ",")]
    low = s.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    if low in ("null", "none", "~"):
        return None
    try:
        if re.fullmatch(r"[+-]?\d+", s):
            return int(s)
        if re.fullmatch(r"[+-]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][+-]?\d+)?", s):
            return float(s)
    except ValueError:
        pass
    return s


def _strip_yaml_comment(line: str) -> str:
    in_s = False
    in_d = False
    esc = False
    for idx, ch in enumerate(line):
        if esc:
            esc = False
            continue
        if ch == "\\" and in_d:
            esc = True
            continue
        if ch == "'" and not in_d:
            in_s = not in_s
        elif ch == '"' and not in_s:
            in_d = not in_d
        elif ch == "#" and not in_s and not in_d and (idx == 0 or line[idx - 1].isspace()):
            return line[:idx].rstrip()
    return line.rstrip()


def _parse_yaml_stdlib(text: str) -> dict[str, Any]:
    """Pure-stdlib indentation & flow YAML subset parser (used when PyYAML is not installed)."""
    raw_lines: list[tuple[int, str]] = []
    for raw in text.splitlines():
        cleaned = _strip_yaml_comment(raw)
        if not cleaned.strip():
            continue
        indent = len(cleaned) - len(cleaned.lstrip(" "))
        raw_lines.append((indent, cleaned.lstrip(" ")))

    def parse_block(idx: int, min_indent: int) -> tuple[Any, int]:
        if idx >= len(raw_lines):
            return {}, idx
        indent0, content0 = raw_lines[idx]
        if content0.startswith("- ") or content0 == "-":
            items: list[Any] = []
            while idx < len(raw_lines):
                ind, line = raw_lines[idx]
                if ind < min_indent or ind != indent0 or not (line.startswith("- ") or line == "-"):
                    break
                rest = line[2:].strip() if line.startswith("- ") else ""
                idx += 1
                if not rest:
                    val, idx = parse_block(idx, ind + 1)
                    items.append(val)
                elif ":" in rest and not rest.startswith(("'", '"', "{", "[")):
                    k, v = rest.split(":", 1)
                    obj: dict[str, Any] = {}
                    v_s = v.strip()
                    if v_s:
                        obj[k.strip()] = _parse_scalar(v_s)
                    else:
                        sub_v, idx = parse_block(idx, ind + 2)
                        obj[k.strip()] = sub_v
                    while idx < len(raw_lines) and raw_lines[idx][0] > ind:
                        sub_ind, sub_line = raw_lines[idx]
                        if ":" not in sub_line:
                            break
                        sk, sv = sub_line.split(":", 1)
                        idx += 1
                        sv_s = sv.strip()
                        if sv_s:
                            obj[sk.strip()] = _parse_scalar(sv_s)
                        else:
                            sub_val, idx = parse_block(idx, sub_ind + 1)
                            obj[sk.strip()] = sub_val
                    items.append(obj)
                else:
                    items.append(_parse_scalar(rest))
            return items, idx

        mapping: dict[str, Any] = {}
        while idx < len(raw_lines):
            ind, line = raw_lines[idx]
            if ind < min_indent or ind != indent0 or line.startswith("- "):
                break
            if ":" not in line:
                raise ValueError(f"Malformed YAML line: {line}")
            k, v = line.split(":", 1)
            idx += 1
            v_s = v.strip()
            if v_s:
                mapping[k.strip()] = _parse_scalar(v_s)
            else:
                if idx < len(raw_lines) and raw_lines[idx][0] > ind:
                    val, idx = parse_block(idx, raw_lines[idx][0])
                    mapping[k.strip()] = val
                else:
                    mapping[k.strip()] = {}
        return mapping, idx

    parsed, _ = parse_block(0, 0)
    if not isinstance(parsed, dict):
        raise ValueError("Top-level physics spec must be a YAML mapping")
    return parsed


def load_physics_spec(path: pathlib.Path) -> dict[str, Any]:
    """Parse a `physics.yaml` or `physics.json` file with pure Python stdlib (or PyYAML if installed)."""
    text = path.read_text(encoding="utf-8")
    stripped = text.lstrip()
    if stripped.startswith("{"):
        data = json.loads(text)
        if not isinstance(data, dict):
            raise ValueError("Top-level physics spec must be a mapping/object")
        return data

    # Try PyYAML first if available; fall back to clean indentation-based stdlib YAML subset parser.
    try:
        import yaml  # type: ignore[import-untyped]

        data = yaml.safe_load(text)
        if not isinstance(data, dict):
            raise ValueError("Top-level physics spec must be a YAML mapping")
        return data
    except ImportError:
        pass

    return _parse_yaml_stdlib(text)


def _check_safe_python_snippet(code: str, label: str, errs: list[str]) -> None:
    if not isinstance(code, str) or not code.strip():
        errs.append(f"{label}: missing non-empty Python snippet")
        return
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        errs.append(f"{label}: Python syntax error ({exc.msg})")
        return
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            errs.append(f"{label}: imports are not allowed inside spec snippets (target module, math, numpy are pre-bound)")
            return
        if isinstance(node, ast.Name) and node.id in DISALLOWED_EXPR_NAMES:
            errs.append(f"{label}: disallowed identifier '{node.id}'")
            return
        if isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            errs.append(f"{label}: disallowed dunder attribute '{node.attr}'")
            return


def validate_physics_spec(spec: dict[str, Any]) -> list[str]:
    """Validate a Physics Spec v1 dict and return a list of actionable errors (empty == valid)."""
    errs: list[str] = []
    for key in REQUIRED_META:
        if key not in spec or not spec[key]:
            errs.append(f"missing required metadata key '{key}'")
    if str(spec.get("schema_version", "")) != "1.0":
        errs.append(f"schema_version must be '1.0' (got {spec.get('schema_version')!r})")

    target = spec.get("target")
    if not isinstance(target, dict) or not target.get("module") or not target.get("solver_file"):
        errs.append("target must define both 'module' (e.g. src.solver) and 'solver_file' (e.g. src/solver.py)")

    for sec in REQUIRED_SECTIONS:
        if sec not in spec or not spec[sec]:
            errs.append(f"missing required Physics Spec v1 section '{sec}'")

    # 1. Quantities
    quantities = spec.get("quantities")
    if isinstance(quantities, list):
        for i, q in enumerate(quantities):
            if not isinstance(q, dict) or not q.get("name") or not q.get("units"):
                errs.append(f"quantities[{i}] must specify 'name' and 'units'")
                continue
            if BARE_PLACEHOLDER_RE.match(str(q["units"])):
                errs.append(f"quantities[{i}] ('{q['name']}') has placeholder units '{q['units']}'")
    elif quantities is not None:
        errs.append("quantities must be a list of physical variable definitions")

    # 2. Conventions
    conventions = spec.get("conventions")
    if isinstance(conventions, dict):
        for req_c in ("coordinate_system", "sign_conventions"):
            val = str(conventions.get(req_c, "")).strip()
            if not val or BARE_PLACEHOLDER_RE.match(val):
                errs.append(f"conventions.{req_c} must be explicitly defined (not empty/default/tbd)")
    elif conventions is not None:
        errs.append("conventions must be a mapping")

    # 3. Validity
    validity = spec.get("validity")
    if isinstance(validity, dict):
        rejects = validity.get("boundary_rejects") or []
        if not isinstance(rejects, list) or not rejects:
            errs.append("validity.boundary_rejects must list at least 1 out-of-domain rejection check")
        else:
            for i, r in enumerate(rejects):
                if not isinstance(r, dict) or not r.get("id") or not r.get("call"):
                    errs.append(f"validity.boundary_rejects[{i}] must specify 'id' and 'call'")
                    continue
                _check_safe_python_snippet(str(r["call"]), f"validity.boundary_rejects[{r['id']}].call", errs)
    elif validity is not None:
        errs.append("validity must be a mapping")

    # 4 & 5. Invariants and Limits
    for sec_name in ("invariants", "limits"):
        entries = spec.get(sec_name)
        if not isinstance(entries, list) or not entries:
            errs.append(f"{sec_name} must be a non-empty list of executable checks")
            continue
        for i, item in enumerate(entries):
            if not isinstance(item, dict) or not item.get("id"):
                errs.append(f"{sec_name}[{i}] must be a mapping with 'id'")
                continue
            cid = str(item["id"])
            tier = str(item.get("tier") or "quadrature").lower()
            if tier not in TOLERANCE_CEILINGS:
                errs.append(f"{sec_name}[{cid}]: invalid tier '{tier}' (must be one of {sorted(TOLERANCE_CEILINGS)})")
                continue
            ceil = TOLERANCE_CEILINGS[tier]
            if item.get("setup"):
                _check_safe_python_snippet(str(item["setup"]), f"{sec_name}[{cid}].setup", errs)
            kind = str(item.get("kind") or "")
            if kind == "monotonicity":
                for fld in ("expr_low", "expr_high"):
                    _check_safe_python_snippet(str(item.get(fld, "")), f"{sec_name}[{cid}].{fld}", errs)
                if item.get("direction") not in ("increasing", "decreasing"):
                    errs.append(f"{sec_name}[{cid}]: monotonicity requires direction 'increasing' or 'decreasing'")
            elif kind == "convergence":
                grids = item.get("grids")
                if not isinstance(grids, list) or len(grids) < 3:
                    errs.append(f"{sec_name}[{cid}]: convergence requires 'grids' list with >= 3 mesh sizes")
                _check_safe_python_snippet(str(item.get("error_expr", "")), f"{sec_name}[{cid}].error_expr", errs)
                if "expected_order" not in item:
                    errs.append(f"{sec_name}[{cid}]: convergence requires numeric 'expected_order'")
            else:
                _check_safe_python_snippet(str(item.get("expr", "")), f"{sec_name}[{cid}].expr", errs)
                if "max_abs" not in item and "assert_true" not in item:
                    errs.append(f"{sec_name}[{cid}]: must define numeric 'max_abs' (<= {ceil:g}) or boolean 'assert_true: true'")
                elif "max_abs" in item:
                    try:
                        tol = float(item["max_abs"])
                    except Exception:
                        errs.append(f"{sec_name}[{cid}]: max_abs must be numeric")
                        continue
                    if tol <= 0 or tol > ceil:
                        errs.append(f"{sec_name}[{cid}]: max_abs={tol:g} exceeds {tier}-tier ceiling {ceil:g}")

    # 6. Numerics
    numerics = spec.get("numerics")
    if isinstance(numerics, dict):
        tier_n = str(numerics.get("tolerance_tier", "")).lower()
        if tier_n not in TOLERANCE_CEILINGS:
            errs.append(f"numerics.tolerance_tier must be one of {sorted(TOLERANCE_CEILINGS)}")
    elif numerics is not None:
        errs.append("numerics must be a mapping")

    return errs


def _safe_test_ident(raw: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_]+", "_", raw.strip().lower()).strip("_")
    return cleaned or "check"


_BUILTIN_AND_STD = frozenset({
    "math", "np", "abs", "float", "int", "len", "min", "max", "sum", "all", "any",
    "bool", "range", "list", "tuple", "dict", "set", "zip", "enumerate", "round", "pow",
    "True", "False", "None", "n",
})


def _collect_target_imports(spec: dict[str, Any]) -> list[str]:
    """Collect free symbol names referenced in spec snippets so compiled tests emit explicit clean imports (zero eval/exec)."""
    snippets: list[str] = []
    for r in (spec.get("validity") or {}).get("boundary_rejects") or []:
        snippets.append(str(r.get("call") or ""))
    for sec in ("invariants", "limits"):
        for item in spec.get(sec) or []:
            for fld in ("setup", "expr", "expr_low", "expr_high", "error_expr"):
                if item.get(fld):
                    snippets.append(str(item[fld]))
    referenced: set[str] = set()
    assigned: set[str] = set()
    for code in snippets:
        try:
            tree = ast.parse(code)
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.arg):
                assigned.add(node.arg)
            elif isinstance(node, ast.FunctionDef):
                assigned.add(node.name)
            elif isinstance(node, ast.Name):
                if isinstance(node.ctx, ast.Store):
                    assigned.add(node.id)
                elif isinstance(node.ctx, ast.Load):
                    referenced.add(node.id)
    return sorted(referenced - assigned - _BUILTIN_AND_STD)


def compile_physics_spec(spec: dict[str, Any]) -> str:
    """Compile a validated Physics Spec v1 dict into transparent, AST-auditable, `# physgate-tier:` annotated pytest tests."""
    errs = validate_physics_spec(spec)
    if errs:
        raise ValueError("Cannot compile invalid physics spec:\n- " + "\n- ".join(errs))

    mod_name = str(spec["target"]["module"])
    spec_name = str(spec["name"])
    domain = str(spec["domain"])
    target_syms = _collect_target_imports(spec)

    lines: list[str] = [
        f'"""Auto-compiled executable redline test suite from Physics Spec v1: {spec_name} ({domain})."""',
        "",
        "from __future__ import annotations",
        "",
        "import math",
        "",
        "import numpy as np",
        "import pytest",
        "",
    ]
    if target_syms:
        lines.append(f"from {mod_name} import {', '.join(target_syms)}")
    else:
        lines.append(f"import {mod_name}  # noqa: F401")
    lines.append("")

    # Boundary rejection tests (Section 3: Validity)
    for r in spec["validity"]["boundary_rejects"]:
        rid = str(r["id"])
        fn_name = f"test_{_safe_test_ident(rid)}_boundary_reject"
        exc_name = str(r.get("raises") or "ValueError")
        desc = str(r.get("description") or rid).replace('"""', "'''")
        call_src = str(r["call"]).strip()
        lines.extend([
            "# physgate-tier: analytical",
            f"def {fn_name}():",
            f'    """{rid}: {desc}"""',
            f"    with pytest.raises({exc_name}):",
            f"        {call_src}",
            "",
        ])

    # Invariants & Degenerate Limits (Sections 4 & 5)
    for sec_label, entries in (("invariant", spec["invariants"]), ("limit", spec["limits"])):
        for item in entries:
            cid = str(item["id"])
            tier = str(item.get("tier") or "quadrature").lower()
            fn_name = f"test_{_safe_test_ident(cid)}_{sec_label}"
            desc = str(item.get("description") or cid).replace('"""', "'''")
            setup_code = str(item.get("setup") or "").strip()
            kind = str(item.get("kind") or "")
            lines.append(f"# physgate-tier: {tier}")
            lines.append(f"def {fn_name}():")
            lines.append(f'    """{cid}: {desc}"""')
            if setup_code:
                for sln in setup_code.splitlines():
                    lines.append(f"    {sln}")
            if kind == "monotonicity":
                lines.append(f"    low_val = float({str(item['expr_low']).strip()})")
                lines.append(f"    high_val = float({str(item['expr_high']).strip()})")
                lines.append("    assert math.isfinite(low_val) and math.isfinite(high_val)")
                if item["direction"] == "increasing":
                    lines.append("    assert high_val > low_val, f'Expected strictly increasing: {high_val} <= {low_val}'")
                else:
                    lines.append("    assert high_val < low_val, f'Expected strictly decreasing: {high_val} >= {low_val}'")
            elif kind == "convergence":
                grids = tuple(int(g) for g in item["grids"])
                exp_p = float(item["expected_order"])
                order_tol = float(item.get("order_tol", 0.15))
                err_expr = str(item["error_expr"]).strip()
                gci_ceil = float(item.get("max_fine_err", TOLERANCE_CEILINGS.get(tier, 1e-3)))
                lines.append("    errs = []")
                lines.append(f"    for n in {grids!r}:")
                lines.append(f"        errs.append(float({err_expr}))")
                lines.append("    p_obs = math.log(errs[-2] / errs[-1], 2)")
                lines.append(f"    assert {exp_p - order_tol!r} <= p_obs <= {exp_p + order_tol!r}")
                lines.append("    gci_fine = 1.25 * abs(errs[-1] - errs[-2]) / ((2.0 ** p_obs) - 1.0)")
                lines.append(f"    assert gci_fine <= {gci_ceil!r}")
            elif item.get("assert_true"):
                lines.append(f"    assert bool({str(item['expr']).strip()})")
            else:
                tol = float(item["max_abs"])
                lines.append(f"    err = float({str(item['expr']).strip()})")
                lines.append("    assert math.isfinite(err)")
                lines.append(f"    assert abs(err) <= {tol!r}, f'{cid} failed: |err|={{abs(err):.3e}} > {tol!r}'")
            lines.append("")

    return "\n".join(lines).rstrip() + "\n"


PHYSICS_TEMPLATE_YAML = """schema_version: "1.0"
name: "my-physics-task"
domain: "classical-mechanics"
target:
  module: "src.my_solver"
  solver_file: "src/my_solver.py"

# 1. Physical Quantities (names, units & hard bounds)
quantities:
  - name: "mass"
    units: "kg"
    bounds: {strict_min: 0.0}
  - name: "energy"
    units: "J"
    finite: true

# 2. Coordinates & Sign Conventions
conventions:
  coordinate_system: "1D Cartesian x (m)"
  sign_conventions: "Restoring force F = -k*x (negative when x > 0)"
  integration_direction: "Forward in time (+dt)"

# 3. Validity Domain & Out-of-Domain Rejections
validity:
  assumptions:
    - "Linear conservative harmonic oscillator in float64"
  boundary_rejects:
    - id: "VR-01"
      description: "Non-positive mass m <= 0 must raise ValueError"
      call: "solve_oscillator(x0=1.0, v0=0.0, k=1.0, m=0.0, dt=0.01, n_steps=10)"
      raises: "ValueError"

# 4. Invariants (Conservation, Symmetry, Monotonicity)
invariants:
  - id: "INV-01"
    kind: "conservation"
    description: "Total mechanical energy stays bounded over 100 steps"
    tier: "quadrature"
    setup: "x, v = solve_oscillator(x0=1.0, v0=0.0, k=1.0, m=1.0, dt=0.01, n_steps=100)"
    expr: "abs(0.5*(v[-1]**2 + x[-1]**2) - 0.5)"
    max_abs: 1.0e-6

# 5. Degenerate Analytical Limits
limits:
  - id: "LIM-01"
    kind: "analytical_limit"
    description: "Zero displacement & zero velocity stays at equilibrium x=0"
    tier: "analytical"
    setup: "x, v = solve_oscillator(x0=0.0, v0=0.0, k=1.0, m=1.0, dt=0.01, n_steps=50)"
    expr: "abs(float(x[-1])) + abs(float(v[-1]))"
    max_abs: 1.0e-12

# 6. Numerics & Library Traps
numerics:
  formal_order: 2
  tolerance_tier: "quadrature"
  stability_bounds: "omega * dt < 2"
  library_traps:
    - "Avoid Explicit Euler for conservative oscillatory dynamics (secular energy blow-up)"
"""

GEOSCIENCE_DATA_TEMPLATE_YAML = """schema_version: "1.0"
name: "extreme-precip-pipeline"
domain: "geoscience-data"
target:
  module: "src.precip_pipeline"
  solver_file: "src/precip_pipeline.py"

# 1. Physical Quantities (units & hard bounds)
quantities:
  - name: "precipitation"
    units: "mm/day"
    bounds: {min: 0.0}
    finite: true
  - name: "latitude"
    units: "degrees_north"
    bounds: {min: -90.0, max: 90.0}

# 2. Coordinates, Calendar & Sign Conventions
conventions:
  coordinate_system: "Standard Gregorian calendar; dims (time, lat, lon); lat ascending [-90, 90]"
  sign_conventions: "Precipitation >= 0 mm/day; spatial mean weighted by cos(lat_rad)"
  missing_value_policy: "Mask _FillValue (-9999, 1e20) as NaN; never silent zero-fill"

# 3. Validity Domain & Out-of-Domain Rejections
validity:
  assumptions:
    - "Full standard calendar preserving 31st days (e.g. July 31) and leap days"
    - "Single-source event threshold locked before inspecting output statistics"
  boundary_rejects:
    - id: "VR-01"
      description: "Negative precipitation values must raise ValueError"
      call: "area_weighted_mean(np.array([[-1.0, 2.0]]), np.array([30.0]))"
      raises: "ValueError"

# 4. Invariants (Calendar Completeness, Area Weighting, NaN Propagation)
invariants:
  - id: "INV-01"
    kind: "conservation"
    description: "July daily slice must contain all 31 days including July 31"
    tier: "analytical"
    expr: "abs(len(july_calendar_days(2023)) - 31)"
    max_abs: 1.0e-12

# 5. Degenerate Analytical Limits
limits:
  - id: "LIM-01"
    kind: "analytical_limit"
    description: "Uniform field c across all latitudes yields exact area-weighted mean c"
    tier: "analytical"
    expr: "abs(area_weighted_mean(np.full((3, 4), 12.5), np.array([0.0, 45.0, 60.0])) - 12.5)"
    max_abs: 1.0e-12

# 6. Numerics & Data Pipeline Traps
numerics:
  formal_order: 1
  tolerance_tier: "analytical"
  stability_bounds: "All axis lengths & units verified explicitly before reduction"
  library_traps:
    - "Never slice months with day <= 30 (silently drops July 31 extreme storm peaks)"
    - "Never use unweighted np.mean() over lat-lon grids (polar over-weighting bias)"
    - "Never replace missing _FillValue with 0.0 before computing climatologies"
"""
