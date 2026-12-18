"""PhysGate Physics Spec Standard v1 (`physics.yaml`): zero-dependency parser, validator & executable pytest compiler.

Unifies physical quantities, conventions, validity boundaries, invariants, degenerate limits,
and numerical/data contracts into a single cross-disciplinary machine-checkable specification.
"""

from __future__ import annotations

import ast
import builtins
import json
import keyword
import pathlib
import re
import sys
from typing import Any

_SCRIPTS_DIR = str(pathlib.Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from common import TOLERANCE_TIER_CEILINGS

SCHEMA_HEADER_LINE = (
    "# yaml-language-server: "
    "$schema=https://raw.githubusercontent.com/oldsixxiaolv/PhysGate/main/schemas/physics.v1.schema.json"
)
REQUIRED_SECTIONS = ("quantities", "conventions", "validity", "invariants", "limits", "numerics")
REQUIRED_META = ("schema_version", "name", "domain", "target")
TOLERANCE_CEILINGS = {tier: pair[0] for tier, pair in TOLERANCE_TIER_CEILINGS.items()}
BARE_PLACEHOLDER_RE = re.compile(r"^\s*(?:tbd|todo|default|defaults|待核|placeholder)\s*$", re.IGNORECASE)
DISALLOWED_EXPR_NAMES = frozenset({"__import__", "eval", "exec", "compile", "open", "os", "sys", "subprocess", "pathlib", "shutil"})
DOTTED_IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*$")
ALLOWED_RAISES = frozenset({
    "ValueError",
    "TypeError",
    "ZeroDivisionError",
    "RuntimeError",
    "ArithmeticError",
    "AssertionError",
    "KeyError",
    "IndexError",
    "OverflowError",
    "FloatingPointError",
})
ALLOWED_TOP_KEYS = frozenset({
    "$schema", "schema_version", "name", "title", "description", "domain",
    "target", "quantities", "conventions", "validity", "invariants", "limits", "numerics",
})
ALLOWED_TARGET_KEYS = frozenset({"module", "solver_file"})
ALLOWED_QUANTITY_KEYS = frozenset({"name", "units", "bounds", "domain", "finite", "description", "dtype", "shape"})
ALLOWED_CONVENTION_KEYS = frozenset({
    "coordinate_system", "sign_conventions", "integration_direction",
    "missing_value_policy", "boundary_conditions", "units_system", "calendar",
})
ALLOWED_VALIDITY_KEYS = frozenset({"assumptions", "boundary_rejects"})
ALLOWED_BOUNDARY_REJECT_KEYS = frozenset({"id", "description", "call", "raises", "expect", "rationale"})
ALLOWED_CHECK_KEYS = frozenset({
    "id", "kind", "description", "tier", "setup", "expr", "expr_low", "expr_high",
    "direction", "grids", "expected_order", "order_tol", "strict_order",
    "error_expr", "max_abs", "max_fine_err", "assert_true", "rationale",
})
ALLOWED_NUMERICS_KEYS = frozenset({
    "formal_order", "tolerance_tier", "stability_bounds",
    "library_traps", "traps", "allow_float32",
})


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
                return s[1:-1].replace("''", "'")
        return s[1:-1].replace("''", "'")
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


_BLOCK_SCALAR_RE = re.compile(r"^([|>])([+-]?)([1-9]?)$|^([|>])([1-9])([+-])$")


def _parse_block_scalar_header(val_str: str) -> tuple[str, str, int | None] | None:
    """Parse YAML block scalar header (|, |-, |+, >, >-, >+, optional explicit indent digit)."""
    m = _BLOCK_SCALAR_RE.match(val_str.strip())
    if not m:
        return None
    if m.group(1):
        style = m.group(1)
        chomp = m.group(2)
        ind_s = m.group(3)
    else:
        style = m.group(4)
        ind_s = m.group(5)
        chomp = m.group(6)
    return style, chomp, (int(ind_s) if ind_s else None)


def _split_yaml_kv(line: str) -> tuple[str, str] | None:
    """Split a YAML mapping line 'key: value' at the first unquoted ':' followed by whitespace or EOL."""
    in_s = False
    in_d = False
    esc = False
    depth_brace = 0
    depth_brack = 0
    n = len(line)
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
        elif not in_s and not in_d:
            if ch == "{":
                depth_brace += 1
            elif ch == "}":
                depth_brace = max(0, depth_brace - 1)
            elif ch == "[":
                depth_brack += 1
            elif ch == "]":
                depth_brack = max(0, depth_brack - 1)
            elif ch == ":" and depth_brace == 0 and depth_brack == 0:
                if idx + 1 == n or line[idx + 1].isspace():
                    key = line[:idx].strip()
                    if len(key) >= 2 and key[0] == key[-1] and key[0] in ("'", '"'):
                        key = key[1:-1]
                    return key, line[idx + 1 :].strip()
    return None


def _fold_yaml_lines(content_lines: list[str]) -> str:
    """Fold YAML '>' block scalar lines while preserving paragraph breaks and more-indented lines."""
    if not content_lines:
        return ""
    out: list[str] = []
    idx = 0
    total = len(content_lines)
    while idx < total:
        ln = content_lines[idx]
        if ln == "":
            # Count consecutive blank lines
            blanks = 0
            while idx < total and content_lines[idx] == "":
                blanks += 1
                idx += 1
            out.append("\n" * blanks)
            continue
        if out:
            prev = out[-1]
            if not prev.endswith("\n"):
                # More-indented lines keep literal newlines around them
                if ln.startswith((" ", "\t")) or prev.startswith((" ", "\t")):
                    out.append("\n")
                else:
                    out.append(" ")
        out.append(ln)
        idx += 1
    return "".join(out)


def _parse_yaml_stdlib(text: str) -> dict[str, Any]:
    """Pure-stdlib YAML 1.2 subset parser supporting block scalars (|/|-/|+, >/>-/>+), inline comments, and flow collections."""
    lines = text.splitlines()
    total = len(lines)

    def _next_meaningful(idx: int) -> int:
        while idx < total:
            raw = lines[idx]
            stripped = raw.strip()
            if not stripped or stripped.startswith("#") or stripped in ("---", "..."):
                idx += 1
                continue
            break
        return idx

    def _line_indent_content(idx: int) -> tuple[int, str]:
        cleaned = _strip_yaml_comment(lines[idx])
        indent = len(cleaned) - len(cleaned.lstrip(" "))
        return indent, cleaned.lstrip(" ")

    def _consume_block_scalar(
        idx: int,
        parent_indent: int,
        style: str,
        chomp: str,
        explicit_indent: int | None,
    ) -> tuple[str, int]:
        # Determine block content indentation from explicit indicator or first non-blank line
        content_indent: int | None = (parent_indent + explicit_indent) if explicit_indent is not None else None
        collected: list[str] = []
        leading_blanks = 0
        while idx < total:
            raw = lines[idx]
            if not raw.strip():
                if content_indent is None:
                    leading_blanks += 1
                else:
                    collected.append("")
                idx += 1
                continue
            ind = len(raw) - len(raw.lstrip(" "))
            if content_indent is None:
                if ind <= parent_indent:
                    break
                content_indent = ind
                if leading_blanks:
                    collected.extend([""] * leading_blanks)
                    leading_blanks = 0
            elif ind < content_indent:
                break
            collected.append(raw[content_indent:])
            idx += 1

        # Separate trailing empty lines for YAML chomping behavior
        trailing_blanks = 0
        while collected and collected[-1] == "":
            collected.pop()
            trailing_blanks += 1
        if content_indent is None:
            return ("\n" * leading_blanks) if chomp == "+" else "", idx

        body = "\n".join(collected) if style == "|" else _fold_yaml_lines(collected)
        if not collected:
            return ("\n" * trailing_blanks) if chomp == "+" else "", idx
        if chomp == "-":
            return body, idx
        if chomp == "+":
            return body + "\n" + ("\n" * trailing_blanks), idx
        return body + "\n", idx

    def _parse_value(idx: int, parent_indent: int, val_s: str) -> tuple[Any, int]:
        if val_s:
            hdr = _parse_block_scalar_header(val_s)
            if hdr is not None:
                return _consume_block_scalar(idx, parent_indent, hdr[0], hdr[1], hdr[2])
            return _parse_scalar(val_s), idx
        nxt = _next_meaningful(idx)
        if nxt < total:
            nxt_ind, nxt_content = _line_indent_content(nxt)
            if nxt_ind > parent_indent or (
                nxt_ind == parent_indent and (nxt_content.startswith("- ") or nxt_content == "-")
            ):
                return parse_block(nxt, nxt_ind)
        return {}, idx

    def parse_block(idx: int, min_indent: int) -> tuple[Any, int]:
        idx = _next_meaningful(idx)
        if idx >= total:
            return {}, idx
        indent0, content0 = _line_indent_content(idx)
        if indent0 < min_indent:
            return {}, idx

        if content0.startswith("- ") or content0 == "-":
            items: list[Any] = []
            while True:
                idx = _next_meaningful(idx)
                if idx >= total:
                    break
                ind, line = _line_indent_content(idx)
                if ind < min_indent or ind != indent0 or not (line.startswith("- ") or line == "-"):
                    break
                rest = line[2:].strip() if line.startswith("- ") else ""
                idx += 1
                if not rest:
                    val, idx = parse_block(idx, ind + 1)
                    items.append(val)
                    continue
                hdr_item = _parse_block_scalar_header(rest)
                if hdr_item is not None:
                    val, idx = _consume_block_scalar(idx, ind, hdr_item[0], hdr_item[1], hdr_item[2])
                    items.append(val)
                    continue
                kv = None if rest.startswith(("'", '"', "{", "[")) else _split_yaml_kv(rest)
                if kv is not None:
                    k, v_s = kv
                    obj: dict[str, Any] = {}
                    val, idx = _parse_value(idx, ind, v_s)
                    obj[k] = val
                    while True:
                        nxt = _next_meaningful(idx)
                        if nxt >= total:
                            break
                        sub_ind, sub_line = _line_indent_content(nxt)
                        if sub_ind <= ind:
                            break
                        sub_kv = _split_yaml_kv(sub_line)
                        if sub_kv is None:
                            break
                        sk, sv_s = sub_kv
                        idx = nxt + 1
                        sub_val, idx = _parse_value(idx, sub_ind, sv_s)
                        obj[sk] = sub_val
                    items.append(obj)
                else:
                    items.append(_parse_scalar(rest))
            return items, idx

        mapping: dict[str, Any] = {}
        while True:
            idx = _next_meaningful(idx)
            if idx >= total:
                break
            ind, line = _line_indent_content(idx)
            if ind < min_indent or ind != indent0 or line.startswith("- ") or line == "-":
                break
            kv = _split_yaml_kv(line)
            if kv is None:
                raise ValueError(f"Malformed YAML line: {line}")
            k, v_s = kv
            idx += 1
            val, idx = _parse_value(idx, ind, v_s)
            mapping[k] = val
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


def _is_valid_dotted_module(mod_name: str) -> bool:
    if not isinstance(mod_name, str) or not DOTTED_IDENT_RE.match(mod_name):
        return False
    return all(not keyword.iskeyword(seg) for seg in mod_name.split("."))


def _resolve_raises_name(entry: dict[str, Any]) -> str:
    """Resolve canonical 'raises' (or legacy 'expect' alias) exception name."""
    if entry.get("raises") is not None and str(entry.get("raises")).strip() != "":
        return str(entry["raises"]).strip()
    if entry.get("expect") is not None and str(entry.get("expect")).strip() != "":
        return str(entry["expect"]).strip()
    return "ValueError"


def _is_power_of_two_ratio(num: int, den: int) -> bool:
    if den <= 0 or num <= den or num % den != 0:
        return False
    q = num // den
    return q >= 2 and (q & (q - 1)) == 0


def _compute_refinement_ratio(grids: tuple[int, ...]) -> float:
    """Compute true refinement ratio r21: use (g-1) when (g-1) ratios are clean powers of 2, else g[-1]/g[-2]."""
    if _is_power_of_two_ratio(grids[-1] - 1, grids[-2] - 1) and _is_power_of_two_ratio(grids[-2] - 1, grids[-3] - 1):
        return float((grids[-1] - 1) // (grids[-2] - 1))
    return float(grids[-1]) / float(grids[-2])


def validate_physics_spec(spec: dict[str, Any]) -> list[str]:
    """Validate a Physics Spec v1 dict and return a list of actionable errors (empty == valid)."""
    errs: list[str] = []
    if not isinstance(spec, dict):
        return ["Top-level physics spec must be a mapping"]

    unknown_top = sorted(set(spec.keys()) - ALLOWED_TOP_KEYS)
    if unknown_top:
        errs.append(f"unknown top-level key(s) in physics spec: {unknown_top}")

    for key in REQUIRED_META:
        if key not in spec or not spec[key]:
            errs.append(f"missing required metadata key '{key}'")
    if str(spec.get("schema_version", "")) != "1.0":
        errs.append(f"schema_version must be '1.0' (got {spec.get('schema_version')!r})")

    target = spec.get("target")
    if not isinstance(target, dict) or not target.get("module") or not target.get("solver_file"):
        errs.append("target must define both 'module' (e.g. src.solver) and 'solver_file' (e.g. src/solver.py)")
    else:
        unknown_t = sorted(set(target.keys()) - ALLOWED_TARGET_KEYS)
        if unknown_t:
            errs.append(f"unknown key(s) in target: {unknown_t}")
        mod_raw = str(target["module"]).strip()
        if not _is_valid_dotted_module(mod_raw):
            errs.append(f"target.module must be a valid dotted Python identifier (got {target['module']!r})")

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
            unknown_q = sorted(set(q.keys()) - ALLOWED_QUANTITY_KEYS)
            if unknown_q:
                errs.append(f"quantities[{i}] has unknown key(s): {unknown_q}")
            if BARE_PLACEHOLDER_RE.match(str(q["units"])):
                errs.append(f"quantities[{i}] ('{q['name']}') has placeholder units '{q['units']}'")
    elif quantities is not None:
        errs.append("quantities must be a list of physical variable definitions")

    # 2. Conventions
    conventions = spec.get("conventions")
    if isinstance(conventions, dict):
        unknown_c = sorted(set(conventions.keys()) - ALLOWED_CONVENTION_KEYS)
        if unknown_c:
            errs.append(f"conventions has unknown key(s): {unknown_c}")
        for req_c in ("coordinate_system", "sign_conventions"):
            val = str(conventions.get(req_c, "")).strip()
            if not val or BARE_PLACEHOLDER_RE.match(val):
                errs.append(f"conventions.{req_c} must be explicitly defined (not empty/default/tbd)")
    elif conventions is not None:
        errs.append("conventions must be a mapping")

    seen_fn_names: set[str] = set()

    # 3. Validity
    validity = spec.get("validity")
    if isinstance(validity, dict):
        unknown_v = sorted(set(validity.keys()) - ALLOWED_VALIDITY_KEYS)
        if unknown_v:
            errs.append(f"validity has unknown key(s): {unknown_v}")
        rejects = validity.get("boundary_rejects") or []
        if not isinstance(rejects, list) or not rejects:
            errs.append("validity.boundary_rejects must list at least 1 out-of-domain rejection check")
        else:
            for i, r in enumerate(rejects):
                if not isinstance(r, dict) or not r.get("id") or not r.get("call"):
                    errs.append(f"validity.boundary_rejects[{i}] must specify 'id' and 'call'")
                    continue
                unknown_r = sorted(set(r.keys()) - ALLOWED_BOUNDARY_REJECT_KEYS)
                if unknown_r:
                    errs.append(f"validity.boundary_rejects[{r['id']}] has unknown key(s): {unknown_r}")
                exc_name = _resolve_raises_name(r)
                if exc_name not in ALLOWED_RAISES:
                    errs.append(
                        f"validity.boundary_rejects[{r['id']}]: invalid exception '{exc_name}' "
                        f"(must be one of {sorted(ALLOWED_RAISES)})"
                    )
                fn_name = f"test_{_safe_test_ident(str(r['id']))}_boundary_reject"
                if fn_name in seen_fn_names:
                    errs.append(f"validity.boundary_rejects[{r['id']}]: duplicate compiled test name '{fn_name}'")
                seen_fn_names.add(fn_name)
                _check_safe_python_snippet(str(r["call"]), f"validity.boundary_rejects[{r['id']}].call", errs)
    elif validity is not None:
        errs.append("validity must be a mapping")

    # 4 & 5. Invariants and Limits
    for sec_name, sec_label in (("invariants", "invariant"), ("limits", "limit")):
        entries = spec.get(sec_name)
        if not isinstance(entries, list) or not entries:
            errs.append(f"{sec_name} must be a non-empty list of executable checks")
            continue
        for i, item in enumerate(entries):
            if not isinstance(item, dict) or not item.get("id"):
                errs.append(f"{sec_name}[{i}] must be a mapping with 'id'")
                continue
            cid = str(item["id"])
            unknown_item = sorted(set(item.keys()) - ALLOWED_CHECK_KEYS)
            if unknown_item:
                errs.append(f"{sec_name}[{cid}] has unknown key(s): {unknown_item}")
            fn_name = f"test_{_safe_test_ident(cid)}_{sec_label}"
            if fn_name in seen_fn_names:
                errs.append(f"{sec_name}[{cid}]: duplicate compiled test name '{fn_name}'")
            seen_fn_names.add(fn_name)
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
                elif not all(isinstance(g, int) and not isinstance(g, bool) and g >= 2 for g in grids):
                    errs.append(f"{sec_name}[{cid}]: convergence 'grids' entries must be integers >= 2")
                elif not all(grids[j] < grids[j + 1] for j in range(len(grids) - 1)):
                    errs.append(f"{sec_name}[{cid}]: convergence 'grids' must be strictly increasing")
                _check_safe_python_snippet(str(item.get("error_expr", "")), f"{sec_name}[{cid}].error_expr", errs)
                if "expected_order" not in item:
                    errs.append(f"{sec_name}[{cid}]: convergence requires numeric 'expected_order'")
                else:
                    try:
                        float(item["expected_order"])
                    except Exception:
                        errs.append(f"{sec_name}[{cid}]: convergence 'expected_order' must be numeric")
                if "strict_order" in item and not isinstance(item["strict_order"], bool):
                    errs.append(f"{sec_name}[{cid}]: convergence 'strict_order' must be a boolean")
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
        unknown_n = sorted(set(numerics.keys()) - ALLOWED_NUMERICS_KEYS)
        if unknown_n:
            errs.append(f"numerics has unknown key(s): {unknown_n}")
        tier_n = str(numerics.get("tolerance_tier", "")).lower()
        if tier_n not in TOLERANCE_CEILINGS:
            errs.append(f"numerics.tolerance_tier must be one of {sorted(TOLERANCE_CEILINGS)}")
        if "allow_float32" in numerics and not isinstance(numerics["allow_float32"], bool):
            errs.append("numerics.allow_float32 must be a boolean")
    elif numerics is not None:
        errs.append("numerics must be a mapping")

    return errs


def _safe_test_ident(raw: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_]+", "_", raw.strip().lower()).strip("_")
    return cleaned or "check"


_BUILTIN_AND_STD = frozenset(
    {
        "math", "np", "pytest", "abs", "float", "int", "len", "min", "max", "sum", "all", "any",
        "bool", "range", "list", "tuple", "dict", "set", "zip", "enumerate", "round", "pow",
        "isinstance", "issubclass", "type", "hasattr", "getattr", "str", "bytes", "complex",
        "sorted", "reversed", "map", "filter", "Exception", "ValueError", "TypeError",
        "RuntimeError", "ZeroDivisionError", "True", "False", "None",
    }
    | {b for b in dir(builtins) if not b.startswith("_")}
)


def _collect_block_free_symbols(snippets: list[str], extra_bound: set[str] | None = None) -> set[str]:
    """Collect free symbol names for a single test block so locals never leak across tests."""
    referenced: set[str] = set()
    assigned: set[str] = set(extra_bound or ())
    for code in snippets:
        try:
            tree = ast.parse(code)
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.arg):
                assigned.add(node.arg)
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                assigned.add(node.name)
            elif isinstance(node, ast.ExceptHandler) and node.name:
                assigned.add(node.name)
            elif isinstance(node, ast.Name):
                if isinstance(node.ctx, ast.Store):
                    assigned.add(node.id)
                elif isinstance(node.ctx, ast.Load):
                    referenced.add(node.id)
    return {
        sym for sym in (referenced - assigned - _BUILTIN_AND_STD)
        if sym.isidentifier() and not keyword.iskeyword(sym)
    }


def _collect_target_imports(spec: dict[str, Any]) -> list[str]:
    """Collect free symbol names referenced per test block so compiled tests emit explicit clean imports (zero eval/exec)."""
    syms: set[str] = set()
    for r in (spec.get("validity") or {}).get("boundary_rejects") or []:
        call_src = str(r.get("call") or "")
        if call_src:
            syms.update(_collect_block_free_symbols([call_src]))
    for sec in ("invariants", "limits"):
        for item in spec.get(sec) or []:
            block_snippets = [
                str(item[fld]) for fld in ("setup", "expr", "expr_low", "expr_high", "error_expr")
                if item.get(fld)
            ]
            extra = {"n"} if str(item.get("kind") or "") == "convergence" else None
            syms.update(_collect_block_free_symbols(block_snippets, extra_bound=extra))
    return sorted(syms)


def compile_physics_spec(spec: dict[str, Any]) -> str:
    """Compile a validated Physics Spec v1 dict into transparent, AST-auditable, `# physgate-tier:` annotated pytest tests."""
    errs = validate_physics_spec(spec)
    if errs:
        raise ValueError("Cannot compile invalid physics spec:\n- " + "\n- ".join(errs))

    mod_name = str(spec["target"]["module"]).strip()
    if not _is_valid_dotted_module(mod_name):
        raise ValueError(f"Invalid target.module identifier: {mod_name!r}")
    spec_name = str(spec["name"])
    domain = str(spec["domain"])
    target_syms = _collect_target_imports(spec)

    lines: list[str] = [
        json.dumps(
            f"Auto-compiled executable redline test suite from Physics Spec v1: {spec_name} ({domain}).",
            ensure_ascii=False,
        ),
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

    seen_fns: set[str] = set()

    # Boundary rejection tests (Section 3: Validity)
    for r in spec["validity"]["boundary_rejects"]:
        rid = str(r["id"])
        fn_name = f"test_{_safe_test_ident(rid)}_boundary_reject"
        if fn_name in seen_fns:
            raise ValueError(f"Duplicate compiled test function name: {fn_name}")
        seen_fns.add(fn_name)
        exc_name = _resolve_raises_name(r)
        if exc_name not in ALLOWED_RAISES:
            raise ValueError(f"Disallowed exception class in boundary_rejects[{rid}]: {exc_name!r}")
        desc = str(r.get("description") or rid)
        call_lines = str(r["call"]).strip().splitlines()
        lines.extend([
            "# physgate-tier: analytical",
            f"def {fn_name}():",
            f"    {json.dumps(f'{rid}: {desc}', ensure_ascii=False)}",
            f"    with pytest.raises({exc_name}):",
            *(f"        {cln}" for cln in call_lines),
            "",
        ])

    # Invariants & Degenerate Limits (Sections 4 & 5)
    for sec_label, entries in (("invariant", spec["invariants"]), ("limit", spec["limits"])):
        for item in entries:
            cid = str(item["id"])
            tier = str(item.get("tier") or "quadrature").lower()
            fn_name = f"test_{_safe_test_ident(cid)}_{sec_label}"
            if fn_name in seen_fns:
                raise ValueError(f"Duplicate compiled test function name: {fn_name}")
            seen_fns.add(fn_name)
            desc = str(item.get("description") or cid)
            setup_code = str(item.get("setup") or "").strip()
            kind = str(item.get("kind") or "")
            lines.append(f"# physgate-tier: {tier}")
            lines.append(f"def {fn_name}():")
            lines.append(f"    {json.dumps(f'{cid}: {desc}', ensure_ascii=False)}")
            if setup_code:
                for sln in setup_code.splitlines():
                    lines.append(f"    {sln}" if sln.strip() else "")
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
                r21 = _compute_refinement_ratio(grids)
                exp_p = float(item["expected_order"])
                order_tol = float(item.get("order_tol", 0.15))
                strict_order = bool(item.get("strict_order", False))
                err_expr = str(item["error_expr"]).strip()
                gci_ceil = float(item.get("max_fine_err", TOLERANCE_CEILINGS.get(tier, 1e-3)))
                lines.append("    errs = []")
                lines.append(f"    for n in {grids!r}:")
                lines.append(f"        errs.append(float({err_expr}))")
                lines.append("    assert all(math.isfinite(e) and e > 0.0 for e in errs)")
                lines.append("    assert errs[-1] < errs[-2] < errs[-3], f'Non-monotonic convergence errors: {errs}'")
                lines.append(f"    p_obs = math.log(errs[-2] / errs[-1], {r21!r})")
                if strict_order:
                    lines.append(f"    assert {exp_p - order_tol!r} <= p_obs <= {exp_p + order_tol!r}")
                else:
                    lines.append(f"    assert p_obs >= {exp_p - order_tol!r}")
                lines.append(f"    gci_fine = 1.25 * abs(errs[-1] - errs[-2]) / (({r21!r} ** p_obs) - 1.0)")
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


PHYSICS_TEMPLATE_YAML = SCHEMA_HEADER_LINE + "\n" + """schema_version: "1.0"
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

GEOSCIENCE_DATA_TEMPLATE_YAML = SCHEMA_HEADER_LINE + "\n" + """schema_version: "1.0"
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
