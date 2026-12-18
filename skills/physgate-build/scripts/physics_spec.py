"""PhysGate Physics Spec Standard v1 (`physics.yaml`): zero-dependency parser, validator & executable pytest compiler.

Unifies physical quantities, conventions, validity boundaries, invariants, degenerate limits,
and numerical/data contracts into a single cross-disciplinary machine-checkable specification.
"""

from __future__ import annotations

import ast
import builtins
import copy
import json
import keyword
import math
import pathlib
import re
import sys
from typing import Any

_SCRIPTS_DIR = str(pathlib.Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from common import TOLERANCE_TIER_CEILINGS, has_symlink_component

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
    "$schema", "schema_version", "extends", "name", "title", "description", "domain",
    "target", "quantities", "conventions", "validity", "invariants", "limits", "numerics",
    "custom_tests",
})
ALLOWED_TARGET_KEYS = frozenset({
    "module", "modules", "solver_file", "solver_files", "command", "build_cmd", "output_format",
})
ALLOWED_OUTPUT_FORMATS = frozenset({"json", "text"})
_SHELL_OP_SUBSTRINGS = (";", "&&", "||", "|", "`", "$(", "\n", "\r", "\x00")
_SHELL_OP_TOKENS = frozenset({";", "&&", "||", "|", "&", ">", ">>", "<", "<<", "2>&1"})
ALLOWED_QUANTITY_KEYS = frozenset({
    "name", "units", "bounds", "domain", "finite", "description", "dtype", "shape",
    "setup", "check_expr",
})
ALLOWED_BOUNDS_KEYS = frozenset({"min", "max", "strict_min", "strict_max"})
ALLOWED_CONVENTION_KEYS = frozenset({
    "coordinate_system", "sign_conventions", "integration_direction",
    "missing_value_policy", "boundary_conditions", "units_system", "calendar",
    "dimensional_scaling", "xarray_contracts",
})
ALLOWED_DIMENSIONAL_SCALING_KEYS = frozenset({
    "id", "description", "tier", "setup", "base_expr", "scaled_expr", "scale_factor",
    "max_rel", "max_abs",
})
ALLOWED_XARRAY_CONTRACT_KEYS = frozenset({
    "id", "description", "setup", "expr", "dims", "coords", "dtype", "allow_nan",
})
ALLOWED_VALIDITY_KEYS = frozenset({"assumptions", "boundary_rejects"})
ALLOWED_BOUNDARY_REJECT_KEYS = frozenset({"id", "description", "call", "raises", "expect", "rationale"})
ALLOWED_CHECK_KEYS = frozenset({
    "id", "kind", "description", "tier", "setup", "expr", "ref_expr", "expr_low", "expr_high",
    "direction", "grids", "expected_order", "order_tol", "strict_order",
    "error_expr", "max_abs", "max_rel", "max_fine_err", "assert_true", "rationale",
    "expr_a", "expr_b", "relation", "scale", "threshold",
    "params", "max_examples", "seed",
    "samples_expr", "expected_mean", "expected_std", "z_max", "min_samples", "seed_check",
})
ALLOWED_PROPERTY_PARAM_KEYS = frozenset({"min", "max", "exclude_min", "exclude_max", "type"})
ALLOWED_SEED_CHECK_KEYS = frozenset({"expr_a", "expr_b"})
METAMORPHIC_RELATIONS = frozenset({"equal", "negated", "scaled", "greater", "less"})
REGIME_SHIFT_RELATIONS = frozenset({"greater", "less", "ratio_min", "ratio_max", "diff_min"})
SPECIALIZED_CHECK_KINDS = frozenset({
    "monotonicity", "convergence", "metamorphic", "regime_shift", "property", "statistical",
})
_PACK_META_ONLY_KEYS = frozenset({"pack_version", "uri", "topic", "slug"})
ALLOWED_NUMERICS_KEYS = frozenset({
    "formal_order", "tolerance_tier", "stability_bounds",
    "library_traps", "traps", "allow_float32",
})

_SI_PREFIXES = (
    "da", "Q", "R", "Y", "Z", "E", "P", "T", "G", "M", "k", "h",
    "d", "c", "m", "u", "µ", "n", "p", "f", "a", "z", "y", "r", "q",
)
_SI_PREFIXABLE_UNITS = frozenset({
    "m", "g", "s", "A", "K", "mol", "cd", "Hz", "N", "Pa", "J", "W", "C", "V", "F",
    "Ohm", "ohm", "Ω", "S", "Wb", "T", "H", "lm", "lx", "Bq", "Gy", "Sv", "kat",
    "L", "l", "eV", "bar", "cal", "Wh", "rad", "sr", "arcmin", "arcsec", "pc", "ly",
    "b", "barn", "gpm", "meter", "meters", "metre", "metres", "gram", "grams",
    "second", "seconds", "kelvin", "pascal", "pascals", "joule", "joules",
    "watt", "watts", "newton", "newtons", "hertz", "volt", "volts", "ampere", "amperes",
    "tesla", "mole", "moles", "liter", "liters", "litre", "litres", "B", "bit", "byte",
})
_EXACT_UNIT_SYMBOLS = frozenset({
    # Dimensionless / ratios / percentages / counts
    "dimensionless", "unitless", "count", "counts", "index", "ratio", "fraction",
    "percent", "%", "ppm", "ppb", "ppt", "ppmv", "ppbv", "permil", "‰", "dB", "Np",
    # Angles & CF geoscience coordinates
    "deg", "degree", "degrees", "radian", "radians", "°",
    "degrees_north", "degrees_south", "degrees_east", "degrees_west",
    "degree_north", "degree_south", "degree_east", "degree_west", "degN", "degS", "degE", "degW",
    # Temperatures
    "degC", "degF", "degK", "deg_C", "deg_F", "celsius", "Celsius", "fahrenheit", "Fahrenheit", "°C", "°F",
    # Time / calendar
    "min", "mins", "minute", "minutes", "h", "hr", "hrs", "hour", "hours",
    "d", "day", "days", "wk", "week", "weeks", "month", "months", "yr", "yrs", "year", "years",
    "sec", "secs",
    # Pressure / meteorology / oceanography
    "atm", "torr", "mmHg", "inHg", "mb", "mbar", "dbar", "db", "psu", "PSU", "DU", "dam", "psi",
    # CGS / atomic / quantum / astro / natural units
    "dyn", "erg", "P", "St", "G", "Oe", "Mx", "a0", "a_0", "bohr", "Bohr",
    "hbar", "E_h", "Eh", "Ha", "hartree", "Hartree", "Ry", "rydberg",
    "angstrom", "Angstrom", "Å", "u", "Da", "amu", "AU", "au",
    "M_sun", "R_sun", "L_sun", "M_earth", "R_earth", "m_e", "m_p", "g0", "g_0", "c", "e", "k_B", "mu_B", "mu_N",
    # Engineering / imperial / miscellaneous standard scientific units
    "kt", "knot", "knots", "mph", "ft", "in", "yd", "mi", "lb", "lbm", "lbf", "oz",
    "t", "ton", "tonne", "ha", "acre", "gal", "bbl", "BTU", "btu", "hp",
}) | _SI_PREFIXABLE_UNITS
_TRAILING_UNIT_NOTE_RE = re.compile(r"^(.*?[^\s*/^(])\s+\([^()]+\)\s*$")
_UNIT_TOKEN_RE = re.compile(
    r"\*\*|[*/^·()]|[+-]?\d+(?:\.\d+)?|[A-Za-z_%°µΩ‰Å][A-Za-z0-9_°µΩ‰Å]*(?:-\d+)?|\S"
)
_UNIT_POWER_SHORTHAND_RE = re.compile(r"^([A-Za-z_°µΩ‰Å]+)(-?\d+)$")
_UNIT_EXTRA_PLACEHOLDERS = frozenset({"unknown", "none", "null", "n/a", "na", "unset"})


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
            if not val_s.startswith(("'", '"', "{", "[")):
                parts = [val_s]
                while True:
                    nxt = _next_meaningful(idx)
                    if nxt >= total:
                        break
                    nxt_ind, nxt_content = _line_indent_content(nxt)
                    if (
                        nxt_ind <= parent_indent
                        or nxt_content.startswith("- ")
                        or nxt_content == "-"
                        or _split_yaml_kv(nxt_content) is not None
                    ):
                        break
                    parts.append(nxt_content)
                    idx = nxt + 1
                val_s = " ".join(parts)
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


def _load_raw_spec_file(path: pathlib.Path) -> dict[str, Any]:
    """Parse a raw `physics.yaml`, `pack.yaml`, or `physics.json` file without resolving `extends`."""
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


def _resolve_extends_uri(uri: str, base_dir: pathlib.Path | None = None) -> pathlib.Path:
    """Resolve an `extends:` parent URI via `pack_registry` (with a standalone stdlib fallback)."""
    raw_uri = uri.strip()
    if not raw_uri:
        raise ValueError("extends URI must be a non-empty string")

    try:
        import pack_registry  # type: ignore[import-not-found]
    except ImportError:
        pack_registry = None

    if pack_registry is not None and hasattr(pack_registry, "resolve_pack_uri"):
        return pathlib.Path(pack_registry.resolve_pack_uri(raw_uri, base_dir=base_dir))

    if raw_uri.startswith("physgate://"):
        body = raw_uri[len("physgate://") :]
        if "@" in body:
            body, _ver = body.rsplit("@", 1)
        parts = [p for p in body.split("/") if p]
        if len(parts) not in (1, 2) or any(p in (".", "..") or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", p) for p in parts):
            raise ValueError(f"Invalid physgate:// pack URI: {raw_uri!r}")
        topic = parts[0]
        slug = parts[1] if len(parts) == 2 else parts[0]

        here = pathlib.Path(__file__).resolve()
        candidate_roots = [
            here.parents[2] / "physgate-packs",
            here.parents[3] / "skills" / "physgate-packs" if len(here.parents) > 3 else here.parents[2] / "physgate-packs",
        ]
        for packs_root in candidate_roots:
            if not packs_root.is_dir():
                continue
            cat_file = packs_root / "catalog.json"
            if cat_file.is_file():
                try:
                    catalog = json.loads(cat_file.read_text(encoding="utf-8"))
                    entries = catalog if isinstance(catalog, list) else catalog.get("packs", [])
                    for entry in entries:
                        if not isinstance(entry, dict):
                            continue
                        if (
                            entry.get("uri") == raw_uri
                            or (entry.get("topic") == topic and entry.get("slug") == slug)
                            or (len(parts) == 1 and entry.get("topic") == topic)
                        ):
                            rel_yaml = str(entry.get("pack_yaml") or "").strip()
                            if rel_yaml:
                                cand = (packs_root / rel_yaml).resolve()
                                if cand.is_relative_to(packs_root.resolve()) and cand.is_file():
                                    return cand
                except Exception:
                    pass
            direct = packs_root / "domain-packs" / topic / "pack.yaml"
            if direct.is_file():
                return direct.resolve()
        raise FileNotFoundError(f"Unknown PhysGate pack URI: {raw_uri!r}")

    raw_path = pathlib.Path(raw_uri)
    if raw_path.is_absolute() or (len(raw_uri) >= 2 and raw_uri[1] == ":"):
        raise PermissionError(f"Refusing absolute extends path: {raw_uri!r}")
    base = (pathlib.Path(base_dir) if base_dir is not None else pathlib.Path.cwd()).resolve()
    cand = base / raw_path
    if cand.is_symlink() or (cand.is_relative_to(base) and has_symlink_component(cand, base)):
        raise PermissionError(f"Refusing symlink extends path: {raw_uri!r}")
    resolved = cand.resolve()
    if not resolved.is_relative_to(base):
        raise PermissionError(f"Refusing out-of-root extends path: {raw_uri!r}")
    if resolved.suffix.lower() not in {".yaml", ".yml", ".json"}:
        raise ValueError(f"Unsupported extends file extension: {raw_uri!r}")
    if not resolved.is_file():
        raise FileNotFoundError(f"Missing extends spec file: {raw_uri!r}")
    return resolved


def _dedup_union_list(parent_items: list[Any], child_items: list[Any]) -> list[Any]:
    out: list[Any] = []
    seen: set[str] = set()
    for item in (*parent_items, *child_items):
        key = json.dumps(item, sort_keys=True, ensure_ascii=False)
        if key not in seen:
            seen.add(key)
            out.append(copy.deepcopy(item))
    return out


def _merge_dict_list_by_key(
    parent_items: list[Any],
    child_items: list[Any],
    key_field: str,
    *,
    replace_on_kind_change: bool = False,
) -> list[Any]:
    out: list[Any] = [copy.deepcopy(x) for x in parent_items]
    index_by_key: dict[str, int] = {}
    for idx, entry in enumerate(out):
        if isinstance(entry, dict) and entry.get(key_field) is not None:
            index_by_key[str(entry[key_field])] = idx
    for entry in child_items:
        if isinstance(entry, dict) and entry.get(key_field) is not None:
            k = str(entry[key_field])
            if k in index_by_key:
                prev = out[index_by_key[k]]
                if isinstance(prev, dict):
                    if (
                        replace_on_kind_change
                        and entry.get("kind") is not None
                        and prev.get("kind") is not None
                        and entry.get("kind") != prev.get("kind")
                    ):
                        out[index_by_key[k]] = copy.deepcopy(entry)
                    else:
                        merged_entry = copy.deepcopy(prev)
                        merged_entry.update(copy.deepcopy(entry))
                        out[index_by_key[k]] = merged_entry
                    continue
            index_by_key[k] = len(out)
            out.append(copy.deepcopy(entry))
        else:
            out.append(copy.deepcopy(entry))
    return out


def _deep_merge_physics_specs(parent: dict[str, Any], child: dict[str, Any]) -> dict[str, Any]:
    """Deep-merge a resolved parent spec/pack into a child physics spec (child overrides parent)."""
    merged: dict[str, Any] = {
        k: copy.deepcopy(v)
        for k, v in parent.items()
        if k not in _PACK_META_ONLY_KEYS and k not in ("extends", "$schema")
    }

    for k, v in child.items():
        if k in _PACK_META_ONLY_KEYS:
            continue
        if k == "quantities" and isinstance(v, list) and isinstance(merged.get("quantities"), list):
            merged["quantities"] = _merge_dict_list_by_key(merged["quantities"], v, "name")
        elif k == "conventions" and isinstance(v, dict) and isinstance(merged.get("conventions"), dict):
            conv = copy.deepcopy(merged["conventions"])
            for ck, cv in v.items():
                if ck in ("dimensional_scaling", "xarray_contracts") and isinstance(cv, list) and isinstance(conv.get(ck), list):
                    conv[ck] = _merge_dict_list_by_key(conv[ck], cv, "id")
                else:
                    conv[ck] = copy.deepcopy(cv)
            merged["conventions"] = conv
        elif k == "validity" and isinstance(v, dict) and isinstance(merged.get("validity"), dict):
            val = copy.deepcopy(merged["validity"])
            for vk, vv in v.items():
                if vk == "assumptions" and isinstance(vv, list) and isinstance(val.get("assumptions"), list):
                    val["assumptions"] = _dedup_union_list(val["assumptions"], vv)
                elif vk == "boundary_rejects" and isinstance(vv, list) and isinstance(val.get("boundary_rejects"), list):
                    val["boundary_rejects"] = _merge_dict_list_by_key(val["boundary_rejects"], vv, "id")
                else:
                    val[vk] = copy.deepcopy(vv)
            merged["validity"] = val
        elif k in ("invariants", "limits") and isinstance(v, list) and isinstance(merged.get(k), list):
            merged[k] = _merge_dict_list_by_key(merged[k], v, "id", replace_on_kind_change=True)
        elif k == "numerics" and isinstance(v, dict) and isinstance(merged.get("numerics"), dict):
            num = copy.deepcopy(merged["numerics"])
            for nk, nv in v.items():
                if nk in ("library_traps", "traps") and isinstance(nv, list) and isinstance(num.get(nk), list):
                    num[nk] = _dedup_union_list(num[nk], nv)
                else:
                    num[nk] = copy.deepcopy(nv)
            merged["numerics"] = num
        elif k == "target" and isinstance(v, dict) and isinstance(merged.get("target"), dict):
            tgt = copy.deepcopy(merged["target"])
            tgt.update(copy.deepcopy(v))
            merged["target"] = tgt
        elif k == "custom_tests" and isinstance(v, list) and isinstance(merged.get("custom_tests"), list):
            merged["custom_tests"] = _dedup_union_list(merged["custom_tests"], v)
        else:
            merged[k] = copy.deepcopy(v)

    return merged


def resolve_physics_spec(
    spec: dict[str, Any],
    base_dir: pathlib.Path | None = None,
    *,
    _stack: tuple[pathlib.Path, ...] = (),
) -> dict[str, Any]:
    """Resolve optional `extends:` composition recursively with cycle detection and deep-merge."""
    if not isinstance(spec, dict):
        raise ValueError("Top-level physics spec must be a mapping")
    raw_ext = spec.get("extends")
    if raw_ext is None or raw_ext == []:
        return copy.deepcopy(spec)
    if isinstance(raw_ext, str):
        parent_uris = [raw_ext]
    elif isinstance(raw_ext, list) and all(isinstance(u, str) for u in raw_ext):
        parent_uris = list(raw_ext)
    else:
        raise ValueError("extends must be a string or list of strings")

    accum: dict[str, Any] = {}
    for uri in parent_uris:
        if not uri.strip():
            raise ValueError("extends entries must be non-empty URIs or relative YAML paths")
        parent_path = _resolve_extends_uri(uri, base_dir=base_dir)
        canon = parent_path.resolve()
        if canon in _stack:
            chain = " -> ".join(str(p) for p in (*_stack, canon))
            raise ValueError(f"Circular physics spec extends cycle detected: {chain}")
        raw_parent = _load_raw_spec_file(canon)
        resolved_parent = resolve_physics_spec(raw_parent, base_dir=canon.parent, _stack=(*_stack, canon))
        accum = _deep_merge_physics_specs(accum, resolved_parent)

    return _deep_merge_physics_specs(accum, spec)


def load_physics_spec(path: pathlib.Path, *, resolve_extends: bool = True) -> dict[str, Any]:
    """Parse a `physics.yaml` or `physics.json` file with pure Python stdlib (or PyYAML if installed) and resolve `extends:`."""
    raw = _load_raw_spec_file(path)
    if resolve_extends and raw.get("extends"):
        return resolve_physics_spec(raw, base_dir=path.resolve().parent, _stack=(path.resolve(),))
    return raw


_SCI_NUM_STR_RE = re.compile(r"^\s*[+-]?(?:\d+\.\d*|\.\d+|\d+)[eE][+-]?\d+\s*$")


def _coerce_finite_float(val: Any) -> float | None:
    """Coerce numeric value (or PyYAML 1.1 unquoted sci-notation string like '1e-12') to finite float."""
    if isinstance(val, bool):
        return None
    if isinstance(val, (int, float)):
        f = float(val)
        return f if math.isfinite(f) else None
    if isinstance(val, str) and _SCI_NUM_STR_RE.match(val):
        try:
            f = float(val)
            return f if math.isfinite(f) else None
        except ValueError:
            return None
    return None


def _is_finite_number(val: Any) -> bool:
    return _coerce_finite_float(val) is not None


def _strip_unit_note(units: str) -> str:
    """Strip an optional trailing prose parenthetical like '1 (IR emissivity)' while keeping math parens like 'J/(kg*K)'."""
    s = units.strip()
    m = _TRAILING_UNIT_NOTE_RE.match(s)
    return m.group(1).strip() if m else s


def _is_known_unit_symbol(sym: str) -> bool:
    if sym in _EXACT_UNIT_SYMBOLS:
        return True
    for pref in _SI_PREFIXES:
        if sym.startswith(pref) and len(sym) > len(pref):
            base = sym[len(pref) :]
            if base in _SI_PREFIXABLE_UNITS:
                return True
    m = _UNIT_POWER_SHORTHAND_RE.match(sym)
    if m:
        base_sym = m.group(1)
        if base_sym in _EXACT_UNIT_SYMBOLS:
            return True
        for pref in _SI_PREFIXES:
            if base_sym.startswith(pref) and len(base_sym) > len(pref) and base_sym[len(pref) :] in _SI_PREFIXABLE_UNITS:
                return True
    return False


def validate_unit_expression(units: str) -> str | None:
    """Lightweight zero-dependency SI/CF/UDUNITS expression validator. Returns None if valid else error message."""
    if not isinstance(units, str) or not units.strip():
        return "empty unit string"
    raw = units.strip()
    if BARE_PLACEHOLDER_RE.match(raw) or raw.lower() in _UNIT_EXTRA_PLACEHOLDERS:
        return f"placeholder unit '{units}'"

    core = _strip_unit_note(raw)
    if not core or BARE_PLACEHOLDER_RE.match(core) or core.lower() in _UNIT_EXTRA_PLACEHOLDERS:
        return f"placeholder unit '{units}'"
    if "//" in core or "/**" in core or "**/" in core or "^^" in core:
        return f"malformed operator sequence in unit '{units}'"

    tokens = _UNIT_TOKEN_RE.findall(core)
    if not tokens:
        return f"empty unit expression '{units}'"

    depth = 0
    prev_kind = "start"  # start | operand | op | lparen | rparen | pow
    has_operand = False
    for tok in tokens:
        if tok == "(":
            depth += 1
            prev_kind = "lparen"
            continue
        if tok == ")":
            depth -= 1
            if depth < 0 or prev_kind in ("start", "op", "lparen", "pow"):
                return f"unbalanced or empty parentheses in unit '{units}'"
            prev_kind = "rparen"
            continue
        if tok in ("^", "**"):
            if prev_kind not in ("operand", "rparen"):
                return f"unexpected exponent operator '{tok}' in unit '{units}'"
            prev_kind = "pow"
            continue
        if tok in ("*", "/", "·"):
            if prev_kind in ("start", "op", "lparen", "pow"):
                return f"unexpected operator '{tok}' in unit '{units}'"
            prev_kind = "op"
            continue
        if tok == "per":
            if prev_kind in ("start", "op", "lparen", "pow"):
                return f"unexpected 'per' in unit '{units}'"
            prev_kind = "op"
            continue
        if re.fullmatch(r"[+-]?\d+(?:\.\d+)?", tok):
            if prev_kind == "pow" or depth > 0 or tok == "1":
                has_operand = True
                prev_kind = "operand"
                continue
            return f"unexpected bare numeric literal '{tok}' in unit '{units}'"
        if _is_known_unit_symbol(tok):
            has_operand = True
            prev_kind = "operand"
            continue
        return f"unrecognized SI/CF unit token '{tok}' in '{units}'"

    if depth != 0:
        return f"unbalanced parentheses in unit '{units}'"
    if prev_kind in ("op", "pow", "lparen") or not has_operand:
        return f"incomplete unit expression '{units}'"
    return None


def _normalize_pint_unit(units: str) -> str:
    """Normalize a validated PhysGate unit string to a Pint-friendly unit expression."""
    core = _strip_unit_note(units)
    if core in ("1", "dimensionless", "unitless", "ratio", "fraction", "index", "count", "counts"):
        return "dimensionless"
    if core == "%":
        return "percent"
    if core in ("degrees_north", "degrees_south", "degrees_east", "degrees_west", "degree_north", "degree_south", "degree_east", "degree_west"):
        return "degree"
    return core.replace("^", "**")


def _validate_safe_relative_path(raw: Any, label: str, errs: list[str]) -> None:
    if not isinstance(raw, str) or not raw.strip():
        errs.append(f"{label}: must be a non-empty relative path")
        return
    p = raw.strip()
    if p.startswith(("/", "\\")) or (len(p) >= 2 and p[1] == ":"):
        errs.append(f"{label}: absolute paths are forbidden ({p!r})")
        return
    parts = [seg for seg in re.split(r"[/\\]+", p) if seg]
    if not parts or ".." in parts:
        errs.append(f"{label}: parent traversal '..' is forbidden ({p!r})")


def _validate_safe_argv(raw: Any, label: str, errs: list[str]) -> None:
    if not isinstance(raw, list) or not raw:
        errs.append(f"{label}: must be a non-empty list of argv strings (raw shell strings are forbidden)")
        return
    for idx, tok in enumerate(raw):
        if not isinstance(tok, str) or not tok.strip():
            errs.append(f"{label}[{idx}]: must be a non-empty string")
            continue
        if tok.strip() in _SHELL_OP_TOKENS or any(op in tok for op in _SHELL_OP_SUBSTRINGS):
            errs.append(f"{label}[{idx}]: shell operator or control character is forbidden ({tok!r})")
            continue
        if idx == 0 and any(ch in tok for ch in (">", "<", "&")):
            errs.append(f"{label}[0]: shell operator is forbidden in executable argv[0] ({tok!r})")


def _validate_safe_relative_py_path(raw: Any, label: str, errs: list[str]) -> None:
    if not isinstance(raw, str) or not raw.strip():
        errs.append(f"{label}: must be a non-empty relative .py path")
        return
    p = raw.strip()
    if p.startswith(("/", "\\")) or (len(p) >= 2 and p[1] == ":"):
        errs.append(f"{label}: absolute paths are forbidden ({p!r})")
        return
    parts = [seg for seg in re.split(r"[/\\]+", p) if seg]
    if ".." in parts:
        errs.append(f"{label}: parent traversal '..' is forbidden ({p!r})")
        return
    if not p.lower().endswith(".py"):
        errs.append(f"{label}: custom test path must end with '.py' ({p!r})")


def _ast_const_float(node: ast.AST) -> float | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return float(node.value)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.UAdd):
        return _ast_const_float(node.operand)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mult):
        lv = _ast_const_float(node.left)
        rv = _ast_const_float(node.right)
        if lv is not None and rv is not None:
            return lv * rv
    return None


def _ast_call_name(fn: ast.AST) -> str:
    if isinstance(fn, ast.Name):
        return fn.id
    if isinstance(fn, ast.Attribute):
        return fn.attr
    return ""


def _is_abs_or_norm_node(node: ast.AST) -> bool:
    cur = node
    while isinstance(cur, ast.Call) and _ast_call_name(cur.func) == "float" and cur.args:
        cur = cur.args[0]
    if isinstance(cur, ast.BinOp) and isinstance(cur.op, ast.Div):
        return _is_abs_or_norm_node(cur.left)
    if isinstance(cur, ast.Call):
        cn = _ast_call_name(cur.func)
        if cn in ("abs", "fabs", "norm"):
            return True
        if cn in ("max", "amax", "mean", "sum", "sqrt"):
            return any(isinstance(s, ast.Call) and _ast_call_name(s.func) in ("abs", "fabs", "norm") for s in ast.walk(cur))
    return False


def _extract_assert_true_tol_literal(node: ast.AST) -> float | None:
    val = _ast_const_float(node)
    if val is not None:
        return val
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mult):
        lv = _ast_const_float(node.left)
        rv = _ast_const_float(node.right)
        if lv is not None and _is_abs_or_norm_node(node.right):
            return lv
        if rv is not None and _is_abs_or_norm_node(node.left):
            return rv
    return None


def _check_assert_true_anti_bypass(expr: str, tier: str, label: str, errs: list[str]) -> None:
    """Reject numeric tolerance comparisons inside `assert_true: true` expressions that exceed TOLERANCE_CEILINGS[tier]."""
    try:
        tree = ast.parse(expr)
    except SyntaxError:
        return
    ceil = TOLERANCE_CEILINGS[tier]

    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            cname = _ast_call_name(node.func)
            if cname in ("isclose", "allclose", "approx"):
                kw = {k.arg: k.value for k in node.keywords if k.arg}
                tol_keys = ("rtol", "atol", "rel_tol", "abs_tol", "rel", "abs")
                checked_any = False
                for tk in tol_keys:
                    if tk in kw:
                        checked_any = True
                        tv = _ast_const_float(kw[tk])
                        if tv is None:
                            errs.append(
                                f"{label}: assert_true bypass rejected: {cname}({tk}=...) must be a numeric literal <= {ceil:g}"
                            )
                            return
                        if tv > ceil:
                            errs.append(
                                f"{label}: assert_true bypass rejected: {cname}({tk}={tv:g}) exceeds {tier}-tier ceiling {ceil:g}"
                            )
                            return
                if not checked_any:
                    default_tol = 1e-9 if (cname == "isclose" and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) and node.func.value.id == "math") else (1e-6 if cname == "approx" else 1e-5)
                    if default_tol > ceil:
                        errs.append(
                            f"{label}: assert_true bypass rejected: bare {cname}() hides default tolerance {default_tol:g} > {tier}-tier ceiling {ceil:g}"
                        )
                        return
        elif isinstance(node, ast.Compare):
            left_terms = [node.left, *node.comparators[:-1]]
            for op, lhs, rhs in zip(node.ops, left_terms, node.comparators):
                err_side: ast.AST | None = None
                tol_side: ast.AST | None = None
                if isinstance(op, (ast.Lt, ast.LtE)):
                    err_side, tol_side = lhs, rhs
                elif isinstance(op, (ast.Gt, ast.GtE)):
                    err_side, tol_side = rhs, lhs
                if err_side is not None and tol_side is not None and _is_abs_or_norm_node(err_side):
                    tol_val = _extract_assert_true_tol_literal(tol_side)
                    if tol_val is not None and tol_val > ceil:
                        errs.append(
                            f"{label}: assert_true bypass rejected: numeric tolerance {tol_val:g} exceeds {tier}-tier ceiling {ceil:g}"
                        )
                        return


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


def _validate_tolerance_field(item: dict[str, Any], fld: str, tier: str, ceil: float, label: str, errs: list[str]) -> None:
    if fld not in item:
        return
    raw = item[fld]
    if not _is_finite_number(raw):
        errs.append(f"{label}: {fld} must be a finite number")
        return
    tol = float(raw)
    if tol <= 0.0 or tol > ceil:
        errs.append(f"{label}: {fld}={tol:g} exceeds {tier}-tier ceiling {ceil:g}")


def validate_physics_spec(spec: dict[str, Any]) -> list[str]:
    """Validate a Physics Spec v1 dict and return a list of actionable errors (empty == valid)."""
    errs: list[str] = []
    if not isinstance(spec, dict):
        return ["Top-level physics spec must be a mapping"]

    unknown_top = sorted(set(spec.keys()) - ALLOWED_TOP_KEYS)
    if unknown_top:
        errs.append(f"unknown top-level key(s) in physics spec: {unknown_top}")

    if "extends" in spec and spec["extends"] is not None:
        ext = spec["extends"]
        if isinstance(ext, str):
            if not ext.strip():
                errs.append("extends must be a non-empty string or list of non-empty strings")
        elif isinstance(ext, list):
            if not ext or not all(isinstance(u, str) and u.strip() for u in ext):
                errs.append("extends list must contain non-empty URI or path strings")
        else:
            errs.append("extends must be a string or list of strings")

    if "custom_tests" in spec and spec["custom_tests"] is not None:
        ct = spec["custom_tests"]
        if not isinstance(ct, list):
            errs.append("custom_tests must be a list of project-relative .py paths")
        else:
            for i, p_raw in enumerate(ct):
                _validate_safe_relative_py_path(p_raw, f"custom_tests[{i}]", errs)

    for key in REQUIRED_META:
        if key not in spec or not spec[key]:
            errs.append(f"missing required metadata key '{key}'")
    if str(spec.get("schema_version", "")) != "1.0":
        errs.append(f"schema_version must be '1.0' (got {spec.get('schema_version')!r})")

    target = spec.get("target")
    if not isinstance(target, dict):
        errs.append("target must be a mapping defining at least one of 'module', 'modules', or 'command'")
    else:
        unknown_t = sorted(set(target.keys()) - ALLOWED_TARGET_KEYS)
        if unknown_t:
            errs.append(f"unknown key(s) in target: {unknown_t}")

        has_module = "module" in target and target["module"] is not None
        has_modules = "modules" in target and target["modules"] is not None
        has_command = "command" in target and target["command"] is not None
        if not (has_module or has_modules or has_command):
            errs.append("target must define at least one of 'module', 'modules', or 'command'")

        if has_module:
            mod_val = target["module"]
            if not isinstance(mod_val, str) or not _is_valid_dotted_module(mod_val.strip()):
                errs.append(f"target.module must be a valid dotted Python identifier (got {mod_val!r})")

        if has_modules:
            mods = target["modules"]
            if not isinstance(mods, list) or not mods:
                errs.append("target.modules must be a non-empty list of valid dotted Python identifiers")
            else:
                seen_leaves: dict[str, str] = {}
                for i, m_raw in enumerate(mods):
                    if not isinstance(m_raw, str) or not _is_valid_dotted_module(m_raw.strip()):
                        errs.append(f"target.modules[{i}] must be a valid dotted Python identifier (got {m_raw!r})")
                        continue
                    m_clean = m_raw.strip()
                    leaf = m_clean.rsplit(".", 1)[-1]
                    if leaf in seen_leaves:
                        errs.append(
                            f"target.modules[{i}] ('{m_clean}'): duplicate leaf module alias '{leaf}' "
                            f"(collides with '{seen_leaves[leaf]}')"
                        )
                    else:
                        seen_leaves[leaf] = m_clean

        if "solver_file" in target and target["solver_file"] is not None:
            _validate_safe_relative_path(target["solver_file"], "target.solver_file", errs)

        if "solver_files" in target and target["solver_files"] is not None:
            sfs = target["solver_files"]
            if not isinstance(sfs, list) or not sfs:
                errs.append("target.solver_files must be a non-empty list of relative paths")
            else:
                for i, sf_raw in enumerate(sfs):
                    _validate_safe_relative_path(sf_raw, f"target.solver_files[{i}]", errs)

        if has_command:
            _validate_safe_argv(target["command"], "target.command", errs)

        if "build_cmd" in target and target["build_cmd"] is not None:
            _validate_safe_argv(target["build_cmd"], "target.build_cmd", errs)

        if "output_format" in target and target["output_format"] is not None:
            fmt_raw = target["output_format"]
            if not isinstance(fmt_raw, str) or fmt_raw.strip().lower() not in ALLOWED_OUTPUT_FORMATS:
                errs.append(
                    f"target.output_format must be one of {sorted(ALLOWED_OUTPUT_FORMATS)} (got {fmt_raw!r})"
                )

    for sec in REQUIRED_SECTIONS:
        if sec not in spec or not spec[sec]:
            errs.append(f"missing required Physics Spec v1 section '{sec}'")

    seen_fn_names: set[str] = set()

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
            unit_err = validate_unit_expression(str(q["units"]))
            if unit_err:
                errs.append(f"quantities[{i}] ('{q['name']}'): invalid units ({unit_err})")
            if "bounds" in q and q["bounds"] is not None:
                b = q["bounds"]
                if not isinstance(b, dict) or not b:
                    errs.append(f"quantities[{i}].bounds must be a non-empty mapping")
                else:
                    unknown_b = sorted(set(b.keys()) - ALLOWED_BOUNDS_KEYS)
                    if unknown_b:
                        errs.append(f"quantities[{i}].bounds has unknown key(s): {unknown_b}")
                    for bk, bv in b.items():
                        if bk in ALLOWED_BOUNDS_KEYS and not _is_finite_number(bv):
                            errs.append(f"quantities[{i}].bounds.{bk} must be a finite number")
            if "finite" in q and not isinstance(q["finite"], bool):
                errs.append(f"quantities[{i}].finite must be a boolean")
            if "dtype" in q and (not isinstance(q["dtype"], str) or not q["dtype"].strip()):
                errs.append(f"quantities[{i}].dtype must be a non-empty string")
            if "shape" in q and q["shape"] is not None:
                shp = q["shape"]
                if not isinstance(shp, list) or not all(
                    (isinstance(d, int) and not isinstance(d, bool) and d >= 0) or (isinstance(d, str) and d.strip())
                    for d in shp
                ):
                    errs.append(f"quantities[{i}].shape must be a list of non-negative integers or symbolic dim names")
            if q.get("setup") is not None:
                _check_safe_python_snippet(str(q["setup"]), f"quantities[{i}].setup", errs)
            if q.get("check_expr") is not None:
                _check_safe_python_snippet(str(q["check_expr"]), f"quantities[{i}].check_expr", errs)
                fn_name = f"test_qty_{_safe_test_ident(str(q['name']))}_contract"
                if fn_name in seen_fn_names:
                    errs.append(f"quantities[{i}] ('{q['name']}'): duplicate compiled test name '{fn_name}'")
                seen_fn_names.add(fn_name)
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

        dim_scaling = conventions.get("dimensional_scaling")
        if dim_scaling is not None:
            if not isinstance(dim_scaling, list):
                errs.append("conventions.dimensional_scaling must be a list")
            else:
                for i, ds in enumerate(dim_scaling):
                    if not isinstance(ds, dict) or not ds.get("id"):
                        errs.append(f"conventions.dimensional_scaling[{i}] must be a mapping with 'id'")
                        continue
                    ds_id = str(ds["id"])
                    lbl = f"conventions.dimensional_scaling[{ds_id}]"
                    unknown_ds = sorted(set(ds.keys()) - ALLOWED_DIMENSIONAL_SCALING_KEYS)
                    if unknown_ds:
                        errs.append(f"{lbl} has unknown key(s): {unknown_ds}")
                    fn_name = f"test_{_safe_test_ident(ds_id)}_dimensional_scaling"
                    if fn_name in seen_fn_names:
                        errs.append(f"{lbl}: duplicate compiled test name '{fn_name}'")
                    seen_fn_names.add(fn_name)
                    tier = str(ds.get("tier") or "quadrature").lower()
                    if tier not in TOLERANCE_CEILINGS:
                        errs.append(f"{lbl}: invalid tier '{tier}' (must be one of {sorted(TOLERANCE_CEILINGS)})")
                        continue
                    ceil = TOLERANCE_CEILINGS[tier]
                    if ds.get("setup"):
                        _check_safe_python_snippet(str(ds["setup"]), f"{lbl}.setup", errs)
                    _check_safe_python_snippet(str(ds.get("base_expr", "")), f"{lbl}.base_expr", errs)
                    _check_safe_python_snippet(str(ds.get("scaled_expr", "")), f"{lbl}.scaled_expr", errs)
                    if "scale_factor" not in ds or not _is_finite_number(ds["scale_factor"]):
                        errs.append(f"{lbl}: 'scale_factor' must be a finite number")
                    if "max_rel" not in ds and "max_abs" not in ds:
                        errs.append(f"{lbl}: must define numeric 'max_rel' and/or 'max_abs' (<= {ceil:g})")
                    _validate_tolerance_field(ds, "max_rel", tier, ceil, lbl, errs)
                    _validate_tolerance_field(ds, "max_abs", tier, ceil, lbl, errs)

        xr_contracts = conventions.get("xarray_contracts")
        if xr_contracts is not None:
            if not isinstance(xr_contracts, list):
                errs.append("conventions.xarray_contracts must be a list")
            else:
                for i, xc in enumerate(xr_contracts):
                    if not isinstance(xc, dict) or not xc.get("id"):
                        errs.append(f"conventions.xarray_contracts[{i}] must be a mapping with 'id'")
                        continue
                    xc_id = str(xc["id"])
                    lbl = f"conventions.xarray_contracts[{xc_id}]"
                    unknown_xc = sorted(set(xc.keys()) - ALLOWED_XARRAY_CONTRACT_KEYS)
                    if unknown_xc:
                        errs.append(f"{lbl} has unknown key(s): {unknown_xc}")
                    fn_name = f"test_{_safe_test_ident(xc_id)}_xarray_contract"
                    if fn_name in seen_fn_names:
                        errs.append(f"{lbl}: duplicate compiled test name '{fn_name}'")
                    seen_fn_names.add(fn_name)
                    if xc.get("setup"):
                        _check_safe_python_snippet(str(xc["setup"]), f"{lbl}.setup", errs)
                    _check_safe_python_snippet(str(xc.get("expr", "")), f"{lbl}.expr", errs)
                    if "dims" in xc and xc["dims"] is not None:
                        if not isinstance(xc["dims"], list) or not all(isinstance(d, str) and d.strip() for d in xc["dims"]):
                            errs.append(f"{lbl}.dims must be a list of non-empty dimension names")
                    if "coords" in xc and xc["coords"] is not None:
                        if not isinstance(xc["coords"], list) or not all(isinstance(c, str) and c.strip() for c in xc["coords"]):
                            errs.append(f"{lbl}.coords must be a list of non-empty coordinate names")
                    if "dtype" in xc and (not isinstance(xc["dtype"], str) or not xc["dtype"].strip()):
                        errs.append(f"{lbl}.dtype must be a non-empty string")
                    if "allow_nan" in xc and not isinstance(xc["allow_nan"], bool):
                        errs.append(f"{lbl}.allow_nan must be a boolean")
    elif conventions is not None:
        errs.append("conventions must be a mapping")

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
            lbl = f"{sec_name}[{cid}]"
            unknown_item = sorted(set(item.keys()) - ALLOWED_CHECK_KEYS)
            if unknown_item:
                errs.append(f"{lbl} has unknown key(s): {unknown_item}")
            fn_name = f"test_{_safe_test_ident(cid)}_{sec_label}"
            if fn_name in seen_fn_names:
                errs.append(f"{lbl}: duplicate compiled test name '{fn_name}'")
            seen_fn_names.add(fn_name)
            kind = str(item.get("kind") or "")
            default_tier = "stochastic" if kind == "statistical" else "quadrature"
            tier = str(item.get("tier") or default_tier).lower()
            if tier not in TOLERANCE_CEILINGS:
                errs.append(f"{lbl}: invalid tier '{tier}' (must be one of {sorted(TOLERANCE_CEILINGS)})")
                continue
            ceil = TOLERANCE_CEILINGS[tier]
            if item.get("setup"):
                _check_safe_python_snippet(str(item["setup"]), f"{lbl}.setup", errs)

            if kind == "monotonicity":
                for fld in ("expr_low", "expr_high"):
                    _check_safe_python_snippet(str(item.get(fld, "")), f"{lbl}.{fld}", errs)
                if item.get("direction") not in ("increasing", "decreasing"):
                    errs.append(f"{lbl}: monotonicity requires direction 'increasing' or 'decreasing'")
            elif kind == "convergence":
                grids = item.get("grids")
                if not isinstance(grids, list) or len(grids) < 3:
                    errs.append(f"{lbl}: convergence requires 'grids' list with >= 3 mesh sizes")
                elif not all(isinstance(g, int) and not isinstance(g, bool) and g >= 2 for g in grids):
                    errs.append(f"{lbl}: convergence 'grids' entries must be integers >= 2")
                elif not all(grids[j] < grids[j + 1] for j in range(len(grids) - 1)):
                    errs.append(f"{lbl}: convergence 'grids' must be strictly increasing")
                _check_safe_python_snippet(str(item.get("error_expr", "")), f"{lbl}.error_expr", errs)
                if "expected_order" not in item or not _is_finite_number(item["expected_order"]):
                    errs.append(f"{lbl}: convergence requires numeric 'expected_order'")
                if "strict_order" in item and not isinstance(item["strict_order"], bool):
                    errs.append(f"{lbl}: convergence 'strict_order' must be a boolean")
            elif kind == "metamorphic":
                for fld in ("expr_a", "expr_b"):
                    _check_safe_python_snippet(str(item.get(fld, "")), f"{lbl}.{fld}", errs)
                rel = str(item.get("relation") or "equal")
                if rel not in METAMORPHIC_RELATIONS:
                    errs.append(f"{lbl}: metamorphic relation must be one of {sorted(METAMORPHIC_RELATIONS)} (got {rel!r})")
                if rel == "scaled":
                    if "scale" not in item or not _is_finite_number(item["scale"]):
                        errs.append(f"{lbl}: metamorphic relation 'scaled' requires finite numeric 'scale'")
                if rel in ("equal", "negated", "scaled"):
                    if "max_abs" not in item and "max_rel" not in item:
                        errs.append(f"{lbl}: metamorphic relation '{rel}' requires numeric 'max_abs' and/or 'max_rel' (<= {ceil:g})")
                _validate_tolerance_field(item, "max_abs", tier, ceil, lbl, errs)
                _validate_tolerance_field(item, "max_rel", tier, ceil, lbl, errs)
            elif kind == "regime_shift":
                for fld in ("expr_a", "expr_b"):
                    _check_safe_python_snippet(str(item.get(fld, "")), f"{lbl}.{fld}", errs)
                rel = str(item.get("relation") or "")
                if rel not in REGIME_SHIFT_RELATIONS:
                    errs.append(f"{lbl}: regime_shift requires relation in {sorted(REGIME_SHIFT_RELATIONS)} (got {rel!r})")
                elif rel in ("ratio_min", "ratio_max", "diff_min"):
                    if "threshold" not in item or not _is_finite_number(item["threshold"]):
                        errs.append(f"{lbl}: regime_shift relation '{rel}' requires finite numeric 'threshold'")
            elif kind == "property":
                params = item.get("params")
                if not isinstance(params, dict) or not params:
                    errs.append(f"{lbl}: property check requires non-empty 'params' mapping")
                else:
                    for pname, pspec in params.items():
                        if (
                            not isinstance(pname, str)
                            or not pname.isidentifier()
                            or keyword.iskeyword(pname)
                            or pname in DISALLOWED_EXPR_NAMES
                        ):
                            errs.append(f"{lbl}.params: invalid parameter identifier {pname!r}")
                            continue
                        if not isinstance(pspec, dict):
                            errs.append(f"{lbl}.params[{pname}] must be a mapping with 'min' and 'max'")
                            continue
                        unknown_p = sorted(set(pspec.keys()) - ALLOWED_PROPERTY_PARAM_KEYS)
                        if unknown_p:
                            errs.append(f"{lbl}.params[{pname}] has unknown key(s): {unknown_p}")
                        ptype = str(pspec.get("type") or "float")
                        if ptype not in ("float", "int"):
                            errs.append(f"{lbl}.params[{pname}].type must be 'float' or 'int'")
                        ex_min = pspec.get("exclude_min", False)
                        ex_max = pspec.get("exclude_max", False)
                        if not isinstance(ex_min, bool) or not isinstance(ex_max, bool):
                            errs.append(f"{lbl}.params[{pname}]: exclude_min/exclude_max must be booleans")
                            continue
                        if "min" not in pspec or "max" not in pspec or not _is_finite_number(pspec["min"]) or not _is_finite_number(pspec["max"]):
                            errs.append(f"{lbl}.params[{pname}] requires finite numeric 'min' and 'max'")
                            continue
                        pmin, pmax = float(pspec["min"]), float(pspec["max"])
                        if ptype == "int":
                            if not (isinstance(pspec["min"], int) and not isinstance(pspec["min"], bool) and isinstance(pspec["max"], int) and not isinstance(pspec["max"], bool)):
                                errs.append(f"{lbl}.params[{pname}]: int parameter requires integer 'min' and 'max'")
                            else:
                                lo_i = int(pspec["min"]) + (1 if ex_min else 0)
                                hi_i = int(pspec["max"]) - (1 if ex_max else 0)
                                if lo_i > hi_i:
                                    errs.append(f"{lbl}.params[{pname}]: empty integer range [{lo_i}, {hi_i}]")
                        else:
                            if pmin > pmax or ((ex_min or ex_max) and pmin >= pmax):
                                errs.append(f"{lbl}.params[{pname}]: invalid float bounds min={pmin}, max={pmax}")
                if "max_examples" in item:
                    me = item["max_examples"]
                    if not isinstance(me, int) or isinstance(me, bool) or me < 1:
                        errs.append(f"{lbl}: max_examples must be an integer >= 1")
                if "seed" in item:
                    sd = item["seed"]
                    if not isinstance(sd, int) or isinstance(sd, bool):
                        errs.append(f"{lbl}: seed must be an integer")
                _check_safe_python_snippet(str(item.get("expr", "")), f"{lbl}.expr", errs)
                if item.get("ref_expr") is not None:
                    _check_safe_python_snippet(str(item["ref_expr"]), f"{lbl}.ref_expr", errs)
                has_tol = ("max_abs" in item) or ("max_rel" in item)
                if "assert_true" in item and not isinstance(item["assert_true"], bool):
                    errs.append(f"{lbl}: assert_true must be a boolean")
                if not has_tol and item.get("assert_true") is not True:
                    errs.append(f"{lbl}: property check must define 'max_abs', 'max_rel' (<= {ceil:g}), or 'assert_true: true'")
                _validate_tolerance_field(item, "max_abs", tier, ceil, lbl, errs)
                _validate_tolerance_field(item, "max_rel", tier, ceil, lbl, errs)
                if item.get("assert_true") is True and item.get("expr"):
                    _check_assert_true_anti_bypass(str(item["expr"]), tier, lbl, errs)
                    if item.get("setup"):
                        _check_assert_true_anti_bypass(str(item["setup"]), tier, f"{lbl}.setup", errs)
            elif kind == "statistical":
                _check_safe_python_snippet(str(item.get("samples_expr", "")), f"{lbl}.samples_expr", errs)
                if "expected_mean" not in item or not _is_finite_number(item["expected_mean"]):
                    errs.append(f"{lbl}: statistical check requires finite numeric 'expected_mean'")
                if "expected_std" in item:
                    if not _is_finite_number(item["expected_std"]) or float(item["expected_std"]) <= 0.0:
                        errs.append(f"{lbl}: statistical 'expected_std' must be a finite positive number")
                if "z_max" in item:
                    if not _is_finite_number(item["z_max"]) or not (0.0 < float(item["z_max"]) <= 5.0):
                        errs.append(f"{lbl}: statistical 'z_max' must satisfy 0 < z_max <= 5.0")
                if "min_samples" in item:
                    ms = item["min_samples"]
                    if not isinstance(ms, int) or isinstance(ms, bool) or ms < 2:
                        errs.append(f"{lbl}: statistical 'min_samples' must be an integer >= 2")
                if "seed_check" in item and item["seed_check"] is not None:
                    sc = item["seed_check"]
                    if not isinstance(sc, dict):
                        errs.append(f"{lbl}.seed_check must be a mapping with 'expr_a' and 'expr_b'")
                    else:
                        unknown_sc = sorted(set(sc.keys()) - ALLOWED_SEED_CHECK_KEYS)
                        if unknown_sc:
                            errs.append(f"{lbl}.seed_check has unknown key(s): {unknown_sc}")
                        _check_safe_python_snippet(str(sc.get("expr_a", "")), f"{lbl}.seed_check.expr_a", errs)
                        _check_safe_python_snippet(str(sc.get("expr_b", "")), f"{lbl}.seed_check.expr_b", errs)
            else:
                _check_safe_python_snippet(str(item.get("expr", "")), f"{lbl}.expr", errs)
                if item.get("ref_expr") is not None:
                    _check_safe_python_snippet(str(item["ref_expr"]), f"{lbl}.ref_expr", errs)
                if "assert_true" in item and not isinstance(item["assert_true"], bool):
                    errs.append(f"{lbl}: assert_true must be a boolean")
                has_tol = ("max_abs" in item) or ("max_rel" in item)
                if not has_tol and item.get("assert_true") is not True:
                    errs.append(f"{lbl}: must define numeric 'max_abs'/'max_rel' (<= {ceil:g}) or boolean 'assert_true: true'")
                _validate_tolerance_field(item, "max_abs", tier, ceil, lbl, errs)
                _validate_tolerance_field(item, "max_rel", tier, ceil, lbl, errs)
                if item.get("assert_true") is True and item.get("expr"):
                    _check_assert_true_anti_bypass(str(item["expr"]), tier, lbl, errs)
                    if item.get("setup"):
                        _check_assert_true_anti_bypass(str(item["setup"]), tier, f"{lbl}.setup", errs)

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
    target = spec.get("target")
    target_bound: set[str] = set()
    if isinstance(target, dict):
        mods = target.get("modules")
        if isinstance(mods, list):
            for m_raw in mods:
                if isinstance(m_raw, str) and m_raw.strip():
                    target_bound.add(m_raw.strip().rsplit(".", 1)[-1])
        if target.get("command"):
            target_bound.add("run_target")

    syms: set[str] = set()
    for q in spec.get("quantities") or []:
        if isinstance(q, dict) and q.get("check_expr"):
            q_snips = [str(q[f]) for f in ("setup", "check_expr") if q.get(f)]
            syms.update(_collect_block_free_symbols(q_snips, extra_bound=target_bound))
    conv = spec.get("conventions") or {}
    if isinstance(conv, dict):
        for ds in conv.get("dimensional_scaling") or []:
            if isinstance(ds, dict):
                ds_snips = [str(ds[f]) for f in ("setup", "base_expr", "scaled_expr") if ds.get(f)]
                syms.update(_collect_block_free_symbols(ds_snips, extra_bound=target_bound))
        for xc in conv.get("xarray_contracts") or []:
            if isinstance(xc, dict):
                xc_snips = [str(xc[f]) for f in ("setup", "expr") if xc.get(f)]
                syms.update(_collect_block_free_symbols(xc_snips, extra_bound=target_bound))
    for r in (spec.get("validity") or {}).get("boundary_rejects") or []:
        call_src = str(r.get("call") or "")
        if call_src:
            syms.update(_collect_block_free_symbols([call_src], extra_bound=target_bound))
    for sec in ("invariants", "limits"):
        for item in spec.get(sec) or []:
            block_snippets = [
                str(item[fld])
                for fld in (
                    "setup", "expr", "ref_expr", "expr_low", "expr_high", "error_expr",
                    "expr_a", "expr_b", "samples_expr",
                )
                if item.get(fld)
            ]
            sc = item.get("seed_check")
            if isinstance(sc, dict):
                for sf in ("expr_a", "expr_b"):
                    if sc.get(sf):
                        block_snippets.append(str(sc[sf]))
            kind = str(item.get("kind") or "")
            extra: set[str] = set(target_bound)
            if kind == "convergence":
                extra.add("n")
            elif kind == "property" and isinstance(item.get("params"), dict):
                extra.update(str(k) for k in item["params"].keys())
            syms.update(_collect_block_free_symbols(block_snippets, extra_bound=extra))
    return sorted(syms)


def _emit_scalar_check_lines(item: dict[str, Any], cid: str, indent: str) -> list[str]:
    """Emit standard scalar/relative/boolean check assertions at the requested indentation."""
    out: list[str] = []
    has_abs = "max_abs" in item
    has_rel = "max_rel" in item
    expr_s = str(item["expr"]).strip()
    if item.get("assert_true") is True and not has_abs and not has_rel:
        out.append(f"{indent}assert bool({expr_s})")
        return out
    if item.get("ref_expr") is not None:
        ref_s = str(item["ref_expr"]).strip()
        out.append(f"{indent}val = float({expr_s})")
        out.append(f"{indent}ref = float({ref_s})")
        out.append(f"{indent}assert math.isfinite(val) and math.isfinite(ref)")
        if has_abs:
            tol_abs = float(item["max_abs"])
            out.append(
                f"{indent}assert abs(val - ref) <= {tol_abs!r}, "
                f"f'{cid} failed: |val - ref|={{abs(val - ref):.3e}} > {tol_abs!r}'"
            )
        if has_rel:
            tol_rel = float(item["max_rel"])
            out.append(f"{indent}rel_err = abs(val - ref) / (abs(ref) if abs(ref) > 0.0 else 1.0)")
            out.append(f"{indent}assert math.isfinite(rel_err)")
            out.append(
                f"{indent}assert rel_err <= {tol_rel!r}, "
                f"f'{cid} failed: rel_err={{rel_err:.3e}} > {tol_rel!r}'"
            )
    else:
        out.append(f"{indent}err = float({expr_s})")
        out.append(f"{indent}assert math.isfinite(err)")
        if has_abs:
            tol_abs = float(item["max_abs"])
            out.append(
                f"{indent}assert abs(err) <= {tol_abs!r}, "
                f"f'{cid} failed: |err|={{abs(err):.3e}} > {tol_abs!r}'"
            )
        if has_rel:
            tol_rel = float(item["max_rel"])
            out.append(f"{indent}rel_err = abs(err) / 1.0")
            out.append(
                f"{indent}assert rel_err <= {tol_rel!r}, "
                f"f'{cid} failed: rel_err={{rel_err:.3e}} > {tol_rel!r}'"
            )
    return out


def compile_physics_spec(spec: dict[str, Any]) -> str:
    """Compile a validated Physics Spec v1 dict into transparent, AST-auditable, `# physgate-tier:` annotated pytest tests."""
    errs = validate_physics_spec(spec)
    if errs:
        raise ValueError("Cannot compile invalid physics spec:\n- " + "\n- ".join(errs))

    target = spec["target"]
    mod_name = str(target["module"]).strip() if target.get("module") else ""
    if mod_name and not _is_valid_dotted_module(mod_name):
        raise ValueError(f"Invalid target.module identifier: {mod_name!r}")
    target_modules: list[str] = [
        str(m).strip() for m in (target.get("modules") or []) if isinstance(m, str) and m.strip()
    ]
    target_command: list[str] = [str(a) for a in (target.get("command") or [])]
    target_build_cmd: list[str] | None = (
        [str(a) for a in target["build_cmd"]] if target.get("build_cmd") else None
    )
    output_format = str(target.get("output_format") or "json").strip().lower()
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
    ]
    if target_command:
        lines.extend([
            "import json as _pg_json",
            "import math",
            "import pathlib as _pg_pathlib",
            "import subprocess as _pg_subprocess",
        ])
    else:
        lines.append("import math")
    lines.extend([
        "",
        "import numpy as np",
        "import pytest",
        "",
    ])
    if mod_name:
        if target_syms:
            lines.append(f"from {mod_name} import {', '.join(target_syms)}")
        elif mod_name not in target_modules:
            lines.append(f"import {mod_name}  # noqa: F401")
    for mod_item in target_modules:
        leaf_alias = mod_item.rsplit(".", 1)[-1]
        lines.append(f"import {mod_item} as {leaf_alias}")
    if mod_name or target_modules:
        lines.append("")
    if target_command:
        lines.extend([
            "_PG_TEST_DIR = _pg_pathlib.Path(__file__).resolve().parent",
            "_PG_PROJECT_ROOT = (",
            "    _PG_TEST_DIR.parents[2]",
            "    if len(_PG_TEST_DIR.parents) >= 3 and _PG_TEST_DIR.name == 'tests' and _PG_TEST_DIR.parents[1].name == 'physgate'",
            "    else (_PG_TEST_DIR.parent if _PG_TEST_DIR.name == 'tests' else _PG_TEST_DIR)",
            ")",
            f"_PG_TARGET_CMD = {target_command!r}",
            f"_PG_BUILD_CMD = {target_build_cmd!r}",
            f"_PG_OUTPUT_FORMAT = {output_format!r}",
            "_PG_BUILD_DONE = False",
            "",
            "",
            "def run_target(args=None, stdin_data=None, timeout=30):",
            "    global _PG_BUILD_DONE",
            "    if _PG_BUILD_CMD and not _PG_BUILD_DONE:",
            "        _pg_subprocess.run(",
            "            _PG_BUILD_CMD,",
            "            cwd=_PG_PROJECT_ROOT,",
            "            check=True,",
            "            capture_output=True,",
            "            text=True,",
            "            timeout=timeout,",
            "            shell=False,",
            "        )",
            "        _PG_BUILD_DONE = True",
            "    argv = list(_PG_TARGET_CMD) + [str(a) for a in (args or ())]",
            "    if stdin_data is not None and not isinstance(stdin_data, str):",
            "        stdin_payload = _pg_json.dumps(stdin_data)",
            "    else:",
            "        stdin_payload = stdin_data",
            "    proc = _pg_subprocess.run(",
            "        argv,",
            "        cwd=_PG_PROJECT_ROOT,",
            "        input=stdin_payload,",
            "        capture_output=True,",
            "        text=True,",
            "        timeout=timeout,",
            "        shell=False,",
            "    )",
            "    if proc.returncode != 0:",
            "        raise ValueError(f'target command failed (rc={proc.returncode}): {proc.stderr.strip()}')",
            "    if _PG_OUTPUT_FORMAT == 'json':",
            "        return _pg_json.loads(proc.stdout)",
            "    return proc.stdout.strip()",
            "",
            "",
        ])

    seen_fns: set[str] = set()

    # Section 1: Quantity contracts (optional `check_expr`)
    for q in spec["quantities"]:
        if not q.get("check_expr"):
            continue
        qname = str(q["name"])
        qunits = str(q["units"])
        fn_name = f"test_qty_{_safe_test_ident(qname)}_contract"
        if fn_name in seen_fns:
            raise ValueError(f"Duplicate compiled test function name: {fn_name}")
        seen_fns.add(fn_name)
        setup_code = str(q.get("setup") or "").strip()
        pint_unit = _normalize_pint_unit(qunits)
        lines.append("# physgate-tier: analytical")
        lines.append(f"def {fn_name}():")
        lines.append(f"    {json.dumps(f'Quantity contract: {qname} ({qunits})', ensure_ascii=False)}")
        if setup_code:
            for sln in setup_code.splitlines():
                lines.append(f"    {sln}" if sln.strip() else "")
        lines.append(f"    _raw_val = {str(q['check_expr']).strip()}")
        lines.append("    try:")
        lines.append("        import pint as _pint")
        lines.append("    except ImportError:")
        lines.append("        _pint = None")
        lines.append("    if _pint is not None and isinstance(_raw_val, _pint.Quantity):")
        lines.append(f"        _exp_unit = {qunits!r}")
        lines.append(
            f"        assert _raw_val.is_compatible_with({pint_unit!r}), "
            f'f"Quantity {qname} unit {{_raw_val.units}} incompatible with {{_exp_unit!r}}"'
        )
        lines.append("        _val = np.asarray(_raw_val.magnitude)")
        lines.append("    else:")
        lines.append("        _val = np.asarray(_raw_val)")
        if q.get("finite") is True:
            lines.append(f"    assert bool(np.all(np.isfinite(_val))), {json.dumps(f'Quantity {qname} contains non-finite values')}")
        bounds = q.get("bounds")
        if isinstance(bounds, dict):
            if q.get("finite") is False:
                lines.append("    _chk_val = _val[np.isfinite(_val)]")
            else:
                lines.append("    _chk_val = _val")
            if "min" in bounds:
                bmin = float(bounds["min"])
                lines.append(f'    assert bool(np.all(_chk_val >= {bmin!r})), f"Quantity {qname} below min {bmin!r}"')
            if "max" in bounds:
                bmax = float(bounds["max"])
                lines.append(f'    assert bool(np.all(_chk_val <= {bmax!r})), f"Quantity {qname} above max {bmax!r}"')
            if "strict_min" in bounds:
                bsmin = float(bounds["strict_min"])
                lines.append(f'    assert bool(np.all(_chk_val > {bsmin!r})), f"Quantity {qname} not > strict_min {bsmin!r}"')
            if "strict_max" in bounds:
                bsmax = float(bounds["strict_max"])
                lines.append(f'    assert bool(np.all(_chk_val < {bsmax!r})), f"Quantity {qname} not < strict_max {bsmax!r}"')
        if q.get("dtype"):
            exp_dt = str(q["dtype"]).strip()
            lines.append(f"    _exp_dt = {exp_dt!r}")
            lines.append(f'    assert str(_val.dtype) == _exp_dt, f"Quantity {qname} dtype {{_val.dtype}} != {{_exp_dt!r}}"')
        if q.get("shape") is not None:
            shp = q["shape"]
            if all(isinstance(d, int) and not isinstance(d, bool) for d in shp):
                exp_shp = tuple(int(d) for d in shp)
                lines.append(f"    _exp_shp = {exp_shp!r}")
                lines.append(f'    assert tuple(_val.shape) == _exp_shp, f"Quantity {qname} shape {{_val.shape}} != {{_exp_shp!r}}"')
            else:
                lines.append(f'    assert _val.ndim == {len(shp)}, f"Quantity {qname} ndim {{_val.ndim}} != {len(shp)}"')
                for axis_i, dim_spec in enumerate(shp):
                    if isinstance(dim_spec, int) and not isinstance(dim_spec, bool):
                        lines.append(
                            f"    assert _val.shape[{axis_i}] == {dim_spec}, "
                            f'f"Quantity {qname} axis {axis_i} len {{_val.shape[{axis_i}]}} != {dim_spec}"'
                        )
        lines.append("")

    # Section 2: Conventions (Buckingham-Pi dimensional_scaling & xarray_contracts)
    conv = spec["conventions"]
    for ds in conv.get("dimensional_scaling") or []:
        ds_id = str(ds["id"])
        tier = str(ds.get("tier") or "quadrature").lower()
        fn_name = f"test_{_safe_test_ident(ds_id)}_dimensional_scaling"
        if fn_name in seen_fns:
            raise ValueError(f"Duplicate compiled test function name: {fn_name}")
        seen_fns.add(fn_name)
        desc = str(ds.get("description") or ds_id)
        setup_code = str(ds.get("setup") or "").strip()
        sf = float(ds["scale_factor"])
        lines.append(f"# physgate-tier: {tier}")
        lines.append(f"def {fn_name}():")
        lines.append(f"    {json.dumps(f'{ds_id}: {desc}', ensure_ascii=False)}")
        if setup_code:
            for sln in setup_code.splitlines():
                lines.append(f"    {sln}" if sln.strip() else "")
        lines.append(f"    base_val = np.asarray({str(ds['base_expr']).strip()}, dtype=float)")
        lines.append(f"    scaled_val = np.asarray({str(ds['scaled_expr']).strip()}, dtype=float)")
        lines.append("    assert bool(np.all(np.isfinite(base_val))) and bool(np.all(np.isfinite(scaled_val)))")
        lines.append(f"    assert float(np.max(np.abs(base_val))) > 0.0, '{ds_id}: base_expr must be non-zero for dimensional scaling'")
        lines.append(f"    expected_val = base_val * {sf!r}")
        if "max_abs" in ds:
            tol_abs = float(ds["max_abs"])
            lines.append("    abs_err = float(np.max(np.abs(scaled_val - expected_val)))")
            lines.append(f"    assert abs_err <= {tol_abs!r}, f'{ds_id} dimensional scaling abs_err={{abs_err:.3e}} > {tol_abs!r}'")
        if "max_rel" in ds:
            tol_rel = float(ds["max_rel"])
            lines.append("    denom = np.where(np.abs(expected_val) > 0.0, np.abs(expected_val), 1.0)")
            lines.append("    rel_err = float(np.max(np.abs(scaled_val - expected_val) / denom))")
            lines.append(f"    assert rel_err <= {tol_rel!r}, f'{ds_id} dimensional scaling rel_err={{rel_err:.3e}} > {tol_rel!r}'")
        lines.append("")

    for xc in conv.get("xarray_contracts") or []:
        xc_id = str(xc["id"])
        fn_name = f"test_{_safe_test_ident(xc_id)}_xarray_contract"
        if fn_name in seen_fns:
            raise ValueError(f"Duplicate compiled test function name: {fn_name}")
        seen_fns.add(fn_name)
        desc = str(xc.get("description") or xc_id)
        setup_code = str(xc.get("setup") or "").strip()
        allow_nan = bool(xc.get("allow_nan", False))
        lines.append("# physgate-tier: analytical")
        lines.append(f"def {fn_name}():")
        lines.append(f"    {json.dumps(f'{xc_id}: {desc}', ensure_ascii=False)}")
        if setup_code:
            for sln in setup_code.splitlines():
                lines.append(f"    {sln}" if sln.strip() else "")
        lines.append(f"    _xr_obj = {str(xc['expr']).strip()}")
        lines.append("    assert hasattr(_xr_obj, 'dims') and hasattr(_xr_obj, 'coords'), f'Expected xarray DataArray/Dataset, got {type(_xr_obj).__name__}'")
        if xc.get("dims") is not None:
            exp_dims = tuple(str(d) for d in xc["dims"])
            lines.append(f"    _exp_dims = {exp_dims!r}")
            lines.append("    if hasattr(_xr_obj, 'data_vars'):")
            lines.append("        _actual_dims = set(_xr_obj.sizes.keys()) if hasattr(_xr_obj, 'sizes') else set(_xr_obj.dims)")
            lines.append(
                f'        assert set(_exp_dims).issubset(_actual_dims), '
                f'f"{xc_id}: missing dims {{set(_exp_dims) - _actual_dims}}"'
            )
            lines.append("    else:")
            lines.append(f'        assert tuple(_xr_obj.dims) == _exp_dims, f"{xc_id}: dims {{tuple(_xr_obj.dims)}} != {{_exp_dims!r}}"')
        if xc.get("coords") is not None:
            exp_coords = tuple(str(c) for c in xc["coords"])
            lines.append(f"    _exp_coords = {exp_coords!r}")
            lines.append("    _actual_coords = set(_xr_obj.coords.keys())")
            lines.append(
                f'    assert set(_exp_coords).issubset(_actual_coords), '
                f'f"{xc_id}: missing coords {{set(_exp_coords) - _actual_coords}}"'
            )
        lines.append("    _xr_arrays = list(_xr_obj.data_vars.values()) if hasattr(_xr_obj, 'data_vars') else [_xr_obj]")
        lines.append("    assert len(_xr_arrays) > 0, 'xarray Dataset has no data_vars'")
        lines.append("    for _da in _xr_arrays:")
        lines.append("        _arr = np.asarray(_da.values)")
        if xc.get("dtype"):
            exp_dt = str(xc["dtype"]).strip()
            lines.append(f"        _exp_dt = {exp_dt!r}")
            lines.append(f'        assert str(_arr.dtype) == _exp_dt, f"{xc_id}: dtype {{_arr.dtype}} != {{_exp_dt!r}}"')
        if not allow_nan:
            lines.append(f"        assert not bool(np.any(np.isnan(_arr))), '{xc_id}: unexpected NaN values (allow_nan=False)'")
            lines.append(f"        assert bool(np.all(np.isfinite(_arr))), '{xc_id}: non-finite values in xarray object'")
        else:
            lines.append(f"        assert not bool(np.any(np.isinf(_arr))), '{xc_id}: +/-inf values forbidden even when allow_nan=True'")
        lines.append("    try:")
        lines.append("        import pandera as _pa")
        lines.append("    except ImportError:")
        lines.append("        _pa = None")
        lines.append("    if _pa is not None and hasattr(_xr_obj, 'to_dataframe') and getattr(_xr_obj, 'ndim', 1) > 0:")
        lines.append("        if hasattr(_xr_obj, 'data_vars'):")
        lines.append("            _pa_cols = list(_xr_obj.data_vars.keys())")
        lines.append("            _df = _xr_obj.to_dataframe()[_pa_cols]")
        lines.append("        else:")
        lines.append("            _df = _xr_obj.to_dataframe(name='value')[['value']]")
        if xc.get("dtype"):
            exp_dt = str(xc["dtype"]).strip()
            lines.append(
                f"        _pa.DataFrameSchema({{_col: _pa.Column({exp_dt!r}, nullable={allow_nan!r}) for _col in _df.columns}}).validate(_df)"
            )
        else:
            lines.append(
                f"        _pa.DataFrameSchema({{_col: _pa.Column(nullable={allow_nan!r}) for _col in _df.columns}}).validate(_df)"
            )
        lines.append("")

    # Section 3: Boundary rejection tests (Validity)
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

    # Sections 4 & 5: Invariants & Degenerate Limits
    for sec_label, entries in (("invariant", spec["invariants"]), ("limit", spec["limits"])):
        for item in entries:
            cid = str(item["id"])
            kind = str(item.get("kind") or "")
            default_tier = "stochastic" if kind == "statistical" else "quadrature"
            tier = str(item.get("tier") or default_tier).lower()
            fn_name = f"test_{_safe_test_ident(cid)}_{sec_label}"
            if fn_name in seen_fns:
                raise ValueError(f"Duplicate compiled test function name: {fn_name}")
            seen_fns.add(fn_name)
            desc = str(item.get("description") or cid)
            setup_code = str(item.get("setup") or "").strip()
            lines.append(f"# physgate-tier: {tier}")
            lines.append(f"def {fn_name}():")
            lines.append(f"    {json.dumps(f'{cid}: {desc}', ensure_ascii=False)}")
            if setup_code and kind != "property":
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
            elif kind == "metamorphic":
                rel = str(item.get("relation") or "equal")
                lines.append(f"    val_a = np.asarray({str(item['expr_a']).strip()}, dtype=float)")
                lines.append(f"    val_b = np.asarray({str(item['expr_b']).strip()}, dtype=float)")
                lines.append("    assert bool(np.all(np.isfinite(val_a))) and bool(np.all(np.isfinite(val_b)))")
                if rel == "greater":
                    lines.append(f"    assert bool(np.all(val_a > val_b)), f'{cid}: expected expr_a > expr_b'")
                elif rel == "less":
                    lines.append(f"    assert bool(np.all(val_a < val_b)), f'{cid}: expected expr_a < expr_b'")
                else:
                    if rel == "equal":
                        lines.append("    expected_a = val_b")
                    elif rel == "negated":
                        lines.append("    expected_a = -val_b")
                    else:
                        sc = float(item["scale"])
                        lines.append(f"    expected_a = val_b * {sc!r}")
                    if "max_abs" in item:
                        tol_abs = float(item["max_abs"])
                        lines.append("    abs_err = float(np.max(np.abs(val_a - expected_a)))")
                        lines.append(f"    assert abs_err <= {tol_abs!r}, f'{cid} ({rel}) abs_err={{abs_err:.3e}} > {tol_abs!r}'")
                    if "max_rel" in item:
                        tol_rel = float(item["max_rel"])
                        lines.append("    denom = np.where(np.abs(expected_a) > 0.0, np.abs(expected_a), 1.0)")
                        lines.append("    rel_err = float(np.max(np.abs(val_a - expected_a) / denom))")
                        lines.append(f"    assert rel_err <= {tol_rel!r}, f'{cid} ({rel}) rel_err={{rel_err:.3e}} > {tol_rel!r}'")
            elif kind == "regime_shift":
                rel = str(item["relation"])
                lines.append(f"    val_a = float({str(item['expr_a']).strip()})")
                lines.append(f"    val_b = float({str(item['expr_b']).strip()})")
                lines.append("    assert math.isfinite(val_a) and math.isfinite(val_b)")
                if rel == "greater":
                    lines.append(f"    assert val_a > val_b, f'{cid}: expected expr_a > expr_b ({{val_a}} <= {{val_b}})'")
                elif rel == "less":
                    lines.append(f"    assert val_a < val_b, f'{cid}: expected expr_a < expr_b ({{val_a}} >= {{val_b}})'")
                elif rel == "ratio_min":
                    thr = float(item["threshold"])
                    lines.append(f"    assert val_b != 0.0, '{cid}: expr_b must be non-zero for ratio_min'")
                    lines.append(f"    assert (val_a / val_b) >= {thr!r}, f'{cid}: ratio {{val_a / val_b:.6g}} < {thr!r}'")
                elif rel == "ratio_max":
                    thr = float(item["threshold"])
                    lines.append(f"    assert val_b != 0.0, '{cid}: expr_b must be non-zero for ratio_max'")
                    lines.append(f"    assert (val_a / val_b) <= {thr!r}, f'{cid}: ratio {{val_a / val_b:.6g}} > {thr!r}'")
                elif rel == "diff_min":
                    thr = float(item["threshold"])
                    lines.append(f"    assert (val_a - val_b) >= {thr!r}, f'{cid}: diff {{val_a - val_b:.6g}} < {thr!r}'")
            elif kind == "property":
                params = item["params"]
                pnames = list(params.keys())
                max_examples = int(item.get("max_examples", 50))
                seed = int(item.get("seed", 42))
                sig = ", ".join(pnames)
                lines.append(f"    def _check_property({sig}):")
                if setup_code:
                    for sln in setup_code.splitlines():
                        lines.append(f"        {sln}" if sln.strip() else "")
                lines.extend(_emit_scalar_check_lines(item, cid, "        "))
                lines.append("    try:")
                lines.append("        from hypothesis import given as _hp_given, seed as _hp_seed, settings as _hp_settings, strategies as _hp_st")
                lines.append("    except ImportError:")
                lines.append("        _hp_given = None")
                lines.append("    if _hp_given is not None:")
                strat_args: list[str] = []
                for pn, ps_cfg in params.items():
                    ptype = str(ps_cfg.get("type") or "float")
                    ex_min = bool(ps_cfg.get("exclude_min", False))
                    ex_max = bool(ps_cfg.get("exclude_max", False))
                    if ptype == "int":
                        lo_i = int(ps_cfg["min"]) + (1 if ex_min else 0)
                        hi_i = int(ps_cfg["max"]) - (1 if ex_max else 0)
                        strat_args.append(f"{pn}=_hp_st.integers(min_value={lo_i!r}, max_value={hi_i!r})")
                    else:
                        fmin = float(ps_cfg["min"])
                        fmax = float(ps_cfg["max"])
                        strat_args.append(
                            f"{pn}=_hp_st.floats(min_value={fmin!r}, max_value={fmax!r}, "
                            f"exclude_min={ex_min!r}, exclude_max={ex_max!r}, allow_nan=False, allow_infinity=False)"
                        )
                lines.append(f"        @_hp_seed({seed!r})")
                lines.append(f"        @_hp_settings(max_examples={max_examples!r}, database=None)")
                lines.append(f"        @_hp_given({', '.join(strat_args)})")
                lines.append(f"        def _run_hypothesis({sig}):")
                lines.append(f"            _check_property({sig})")
                lines.append("        _run_hypothesis()")
                lines.append("    else:")
                lines.append(f"        _rng = np.random.default_rng({seed!r})")
                lines.append(f"        for _idx in range({max_examples!r}):")
                for pn, ps_cfg in params.items():
                    ptype = str(ps_cfg.get("type") or "float")
                    ex_min = bool(ps_cfg.get("exclude_min", False))
                    ex_max = bool(ps_cfg.get("exclude_max", False))
                    if ptype == "int":
                        lo_i = int(ps_cfg["min"]) + (1 if ex_min else 0)
                        hi_i = int(ps_cfg["max"]) - (1 if ex_max else 0)
                        lines.append(
                            f"            _p_{pn} = {lo_i!r} if _idx == 0 else ({hi_i!r} if _idx == 1 else int(_rng.integers({lo_i!r}, {hi_i + 1!r})))"
                        )
                    else:
                        fmin = float(ps_cfg["min"])
                        fmax = float(ps_cfg["max"])
                        lo_f = math.nextafter(fmin, fmax) if ex_min else fmin
                        hi_f = math.nextafter(fmax, fmin) if ex_max else fmax
                        if lo_f == hi_f:
                            lines.append(f"            _p_{pn} = {lo_f!r}")
                        elif not ex_min and not ex_max:
                            lines.append(
                                f"            _p_{pn} = {fmin!r} if _idx == 0 else ({fmax!r} if _idx == 1 else float(_rng.uniform({lo_f!r}, {hi_f!r})))"
                            )
                        else:
                            lines.append(f"            _p_{pn} = float(_rng.uniform({lo_f!r}, {hi_f!r}))")
                call_args = ", ".join(f"_p_{pn}" for pn in pnames)
                lines.append(f"            _check_property({call_args})")
            elif kind == "statistical":
                exp_mean = float(item["expected_mean"])
                z_max = float(item.get("z_max", 3.5))
                min_samples = int(item.get("min_samples", 30))
                lines.append(f"    samples = np.asarray({str(item['samples_expr']).strip()}, dtype=float).ravel()")
                lines.append(f"    assert samples.size >= {min_samples!r}, f'{cid}: expected >= {min_samples} samples, got {{samples.size}}'")
                lines.append(f"    assert bool(np.all(np.isfinite(samples))), '{cid}: non-finite values in statistical samples'")
                lines.append("    sample_mean = float(np.mean(samples))")
                if "expected_std" in item:
                    exp_std = float(item["expected_std"])
                    lines.append(f"    se = {exp_std!r} / math.sqrt(samples.size)")
                else:
                    lines.append("    sample_std = float(np.std(samples, ddof=1))")
                    lines.append("    se = sample_std / math.sqrt(samples.size)")
                lines.append("    assert math.isfinite(se) and se >= 0.0")
                lines.append(
                    f"    assert abs(sample_mean - {exp_mean!r}) <= {z_max!r} * se, "
                    f"f'{cid} statistical mean check failed: |{{sample_mean:.6g}} - {exp_mean!r}| > {z_max!r} * se({{se:.3e}})'"
                )
                sc = item.get("seed_check")
                if isinstance(sc, dict):
                    lines.append(f"    _seed_a = np.asarray({str(sc['expr_a']).strip()}, dtype=float)")
                    lines.append(f"    _seed_b = np.asarray({str(sc['expr_b']).strip()}, dtype=float)")
                    lines.append(f"    assert np.array_equal(_seed_a, _seed_b), '{cid}: fixed-seed determinism check failed'")
            else:
                lines.extend(_emit_scalar_check_lines(item, cid, "    "))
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
