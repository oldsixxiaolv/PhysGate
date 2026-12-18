"""PhysGate static AST audits: tolerance ceilings, PDE multi-grid order-of-accuracy, solver numerical safety, pack AST allowlist, and comment stripping."""

from __future__ import annotations

import ast
import io
import pathlib
import re
import tokenize

from common import TOLERANCE_TIER_CEILINGS

TIER_COMMENT_RE = re.compile(
    r"#\s*physgate-tier:\s*(analytical|quadrature|pde|validation|stochastic)\b",
    re.IGNORECASE,
)
ERROR_VAR_NAME_RE = re.compile(
    r"(?:^|_)(?:err|errs|error|errors|res|resid|residual|residuals|diff|diffs|delta|drift|discrepancy|mismatch|l1|l2|linf|rmse|mae|gci)(?:$|_|\d)",
    re.IGNORECASE,
)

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


def audit_test_tolerances(path: pathlib.Path, default_tier: str = "") -> list[str]:
    """Strict AST-scan of Python test files against TOLERANCE_TIER_CEILINGS:
    - Requires explicit '# physgate-tier: <analytical|quadrature|pde|validation|stochastic>' on any test with tolerance comparisons.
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

    def _has_error_semantics(node: ast.AST, error_vars: set[str] | None, diff_vars: set[str] | None) -> bool:
        """True when an expression inside abs()/fabs() represents an error/residual/difference rather than a physical magnitude bound like abs(cos_val) <= 1.0."""
        for sub in ast.walk(node):
            if isinstance(sub, ast.BinOp) and isinstance(sub.op, ast.Sub):
                return True
            if isinstance(sub, ast.Name):
                if (error_vars and sub.id in error_vars) or (diff_vars and sub.id in diff_vars):
                    return True
                if ERROR_VAR_NAME_RE.search(sub.id):
                    return True
            if isinstance(sub, ast.Attribute) and ERROR_VAR_NAME_RE.search(sub.attr):
                return True
        return False

    def _is_error_norm_expr(
        node: ast.AST,
        error_vars: set[str] | None = None,
        diff_vars: set[str] | None = None,
    ) -> bool:
        """Detect tolerance-bound LHS expressions: error/diff abs/fabs, linalg.norm/norm, variables bound to them, relative abs(a-b)/ref, or max/mean(abs(diff))."""
        cur = node
        while isinstance(cur, ast.Call) and _call_name(cur.func) in ("float",):
            if cur.args:
                cur = cur.args[0]
            else:
                break
        if error_vars and isinstance(cur, ast.Name) and cur.id in error_vars:
            return True
        if isinstance(cur, ast.BinOp) and isinstance(cur.op, ast.Div):
            return _is_error_norm_expr(cur.left, error_vars, diff_vars)
        if isinstance(cur, ast.Call):
            cn = _call_name(cur.func)
            if cn == "norm":
                return True
            if cn in ("abs", "fabs"):
                return bool(cur.args) and _has_error_semantics(cur.args[0], error_vars, diff_vars)
            if cn in ("max", "amax", "mean", "sum", "sqrt"):
                has_abs = any(isinstance(s, ast.Call) and _call_name(s.func) in ("abs", "fabs") for s in ast.walk(cur))
                if has_abs and _has_error_semantics(cur, error_vars, diff_vars):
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

    def _is_sqrt_div_se(expr: ast.AST) -> bool:
        """True when expr computes a standard error via division by sqrt(...) or (... ** 0.5)."""
        cur = expr
        while isinstance(cur, ast.Call) and _call_name(cur.func) == "float" and cur.args:
            cur = cur.args[0]
        if isinstance(cur, ast.BinOp) and isinstance(cur.op, ast.Div):
            for sub in ast.walk(cur.right):
                if isinstance(sub, ast.Call) and _call_name(sub.func) == "sqrt":
                    return True
                if isinstance(sub, ast.BinOp) and isinstance(sub.op, ast.Pow):
                    pv = _const_float(sub.right)
                    if pv is not None and abs(pv - 0.5) < 1e-12:
                        return True
        return False

    def _is_z_score_expr(expr: ast.AST, se_vars: set[str], z_score_vars: set[str]) -> bool:
        cur = expr
        while isinstance(cur, ast.Call) and _call_name(cur.func) == "float" and cur.args:
            cur = cur.args[0]
        if isinstance(cur, ast.Name) and cur.id in z_score_vars:
            return True
        if isinstance(cur, ast.BinOp) and isinstance(cur.op, ast.Div):
            if isinstance(cur.right, ast.Name) and cur.right.id in se_vars:
                return True
            if _is_sqrt_div_se(cur.right):
                return True
        return False

    def _extract_rhs_tolerance(
        node: ast.AST,
        local_consts: dict[str, float],
        se_vars: set[str] | None = None,
    ) -> tuple[str, float | None, str]:
        """Classify comparison RHS: ('literal', val, ''), ('const_var', val, name), ('dynamic_var', None, name), ('relative_mul', val, ''), ('stochastic_se', val, name), or ('other', None, '')."""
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
            # Stochastic standard-error confidence interval: z_max * se (or se * z_max)
            if se_vars:
                if lv is not None and isinstance(node.right, ast.Name) and node.right.id in se_vars:
                    return ("stochastic_se", lv, node.right.id)
                if rv is not None and isinstance(node.left, ast.Name) and node.left.id in se_vars:
                    return ("stochastic_se", rv, node.left.id)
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
        diff_vars: set[str] = set()
        rss_uval_vars: set[str] = set()
        bounded_uval_vars: set[str] = set()
        se_vars: set[str] = set()
        z_score_vars: set[str] = set()
        for root in nodes:
            for sub in ast.walk(root):
                if isinstance(sub, ast.Assign) and len(sub.targets) == 1 and isinstance(sub.targets[0], ast.Name):
                    tname = sub.targets[0].id
                    cv = _const_float(sub.value)
                    if cv is not None:
                        local_consts[tname] = cv
                    else:
                        if isinstance(sub.value, ast.BinOp) and isinstance(sub.value.op, ast.Sub):
                            diff_vars.add(tname)
                        if _is_sqrt_div_se(sub.value):
                            se_vars.add(tname)
                        if _is_error_norm_expr(sub.value, error_vars, diff_vars):
                            error_vars.add(tname)
                            if _is_z_score_expr(sub.value, se_vars, z_score_vars):
                                z_score_vars.add(tname)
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
                        min_dec = {"analytical": 12, "quadrature": 6, "pde": 3, "validation": 1, "stochastic": 1}[tier]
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
                            f"{path.name}:{node.lineno} ({scope}): {cname}() missing mandatory '# physgate-tier: <analytical|quadrature|pde|validation|stochastic>' annotation"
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
                    err_side: ast.AST | None = None
                    tol_side: ast.AST | None = None
                    if len(cmp_node.ops) == 1 and isinstance(cmp_node.ops[0], (ast.Lt, ast.LtE)):
                        err_side, tol_side = cmp_node.left, cmp_node.comparators[0]
                    elif len(cmp_node.ops) == 1 and isinstance(cmp_node.ops[0], (ast.Gt, ast.GtE)):
                        err_side, tol_side = cmp_node.comparators[0], cmp_node.left
                    if err_side is not None and tol_side is not None:
                        if _is_error_norm_expr(err_side, error_vars, diff_vars):
                            kind, rhs_val, rname = _extract_rhs_tolerance(tol_side, local_consts, se_vars)
                            is_z_lhs = _is_z_score_expr(err_side, se_vars, z_score_vars)
                            if kind == "stochastic_se" and rhs_val is not None:
                                if not has_tier:
                                    violations.append(
                                        f"{path.name}:{node.lineno} ({scope}): stochastic SE bound <= {rhs_val:g} * {rname} missing mandatory '# physgate-tier: stochastic' annotation"
                                    )
                                elif tier not in ("stochastic", "validation"):
                                    violations.append(
                                        f"{path.name}:{node.lineno} ({scope}): stochastic SE bound <= {rhs_val:g} * {rname} is only permitted under stochastic/validation tier (not {tier})"
                                    )
                                elif rhs_val <= 0.0 or rhs_val > 5.0:
                                    violations.append(
                                        f"{path.name}:{node.lineno} ({scope}): stochastic z-score multiplier {rhs_val:g} exceeds maximum 5.0"
                                    )
                            elif is_z_lhs and kind in ("literal", "const_var") and rhs_val is not None:
                                if not has_tier:
                                    violations.append(
                                        f"{path.name}:{node.lineno} ({scope}): stochastic z-score bound <= {rhs_val:g} missing mandatory '# physgate-tier: stochastic' annotation"
                                    )
                                elif tier not in ("stochastic", "validation"):
                                    violations.append(
                                        f"{path.name}:{node.lineno} ({scope}): stochastic z-score bound <= {rhs_val:g} is only permitted under stochastic/validation tier (not {tier})"
                                    )
                                elif rhs_val <= 0.0 or rhs_val > 5.0:
                                    violations.append(
                                        f"{path.name}:{node.lineno} ({scope}): stochastic z-score bound {rhs_val:g} exceeds maximum 5.0"
                                    )
                            elif kind in ("literal", "relative_mul") and rhs_val is not None:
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

    def _leading_tier(lineno: int, fallback: str) -> str:
        t = fallback
        for ln_idx in range(max(0, lineno - 4), lineno - 1):
            m = TIER_COMMENT_RE.search(lines[ln_idx])
            if m:
                t = m.group(1).lower()
        return t

    for stmt in tree.body:
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
            _scan_body([stmt], _leading_tier(stmt.lineno, mod_tier), stmt.name)
        elif isinstance(stmt, ast.ClassDef):
            cls_tier = _leading_tier(stmt.lineno, mod_tier)
            for sub_stmt in stmt.body:
                if isinstance(sub_stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    _scan_body([sub_stmt], _leading_tier(sub_stmt.lineno, cls_tier), f"{stmt.name}.{sub_stmt.name}")
                else:
                    _scan_body([sub_stmt], cls_tier, stmt.name)
        else:
            _scan_body([stmt], mod_tier, "<module>")
    return violations


def _mask_string_literals(line: str) -> str:
    """Replace contents of single/double-quoted string literals with empty quotes so regex scans ignore strings like \"float\"."""
    out: list[str] = []
    in_s = False
    in_d = False
    i = 0
    n = len(line)
    while i < n:
        ch = line[i]
        if ch == "\\" and (in_s or in_d) and i + 1 < n:
            i += 2
            continue
        if ch == "'" and not in_d:
            in_s = not in_s
            out.append(ch)
        elif ch == '"' and not in_s:
            in_d = not in_d
            out.append(ch)
        elif not in_s and not in_d:
            out.append(ch)
        i += 1
    return "".join(out)


def audit_solver_safety(path: pathlib.Path, allow_float32: bool = False) -> list[str]:
    """Static numerical-safety scanner for physics solvers: catches unseeded/global RNG (incl. default_rng()),
    float32/float16/f4 downcasts (unless allow_float32=True permits float32/f4), catastrophic cancellation
    (exp(x)-1, log(1+x), (1+x)**k-1), bare solve_ivp, unscaled angular fftfreq wavenumbers, and
    single-precision/unseeded RNG in C/C++/Fortran/Julia solvers."""
    ext = path.suffix.lower()
    text = path.read_text(encoding="utf-8")
    if ext in {".f", ".f90", ".f95", ".c", ".cc", ".cpp", ".cxx", ".h", ".hpp", ".jl"}:
        stripped = strip_generic_comments(text, ext)
        masked_lines = [_mask_string_literals(ln) for ln in stripped.splitlines()]
        masked_all = "\n".join(masked_lines)
        v_other: list[str] = []
        has_seed = bool(re.search(r"\b(?:random_seed|srand|mt19937|Xoshiro|MersenneTwister)\b", masked_all, re.IGNORECASE))
        for idx, ln in enumerate(masked_lines, 1):
            if ext in {".f", ".f90", ".f95"}:
                if not allow_float32 and re.search(r"\b(?:real\s*\*\s*4|real\s*\(\s*(?:kind\s*=\s*)?4\s*\))", ln, re.IGNORECASE):
                    v_other.append(f"{path.name}:{idx}: single-precision Fortran REAL*4/REAL(4) in solver; use real(kind=8)/real64")
                if re.search(r"\brandom_number\s*\(", ln, re.IGNORECASE) and not has_seed:
                    v_other.append(f"{path.name}:{idx}: unseeded Fortran random_number() without explicit random_seed()")
            elif ext in {".c", ".cc", ".cpp", ".cxx", ".h", ".hpp"}:
                if not allow_float32 and re.search(r"(?<![A-Za-z0-9_])float\s+[A-Za-z_]", ln):
                    v_other.append(f"{path.name}:{idx}: single-precision C/C++ 'float' in solver; use 'double'")
                if re.search(r"\brand\s*\(\s*\)", ln):
                    v_other.append(f"{path.name}:{idx}: global C rand() forbidden; use explicit seeded PRNG")
            elif ext == ".jl":
                if re.search(r"\bFloat16\b" if allow_float32 else r"\bFloat(?:16|32)\b", ln):
                    v_other.append(f"{path.name}:{idx}: single-precision Julia Float32/Float16 in solver; use Float64")
        return v_other
    if ext != ".py":
        return []
    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        return [f"{path.name}:{exc.lineno}: SyntaxError ({exc.msg})"]
    violations: list[str] = []

    import_aliases: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                local_nm = alias.asname or alias.name.split(".")[0]
                import_aliases[local_nm] = alias.name if alias.asname else alias.name.split(".")[0]
        elif isinstance(node, ast.ImportFrom) and node.module:
            for alias in node.names:
                if alias.name == "*":
                    continue
                local_nm = alias.asname or alias.name
                import_aliases[local_nm] = f"{node.module}.{alias.name}"

    def _resolve_dotted(raw_full: str) -> str:
        if not raw_full:
            return ""
        parts = raw_full.split(".")
        head = parts[0]
        if head in import_aliases:
            mapped = import_aliases[head]
            return ".".join([mapped, *parts[1:]]) if len(parts) > 1 else mapped
        return raw_full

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

    def _is_disallowed_low_prec_dtype_str(s: str) -> bool:
        if allow_float32:
            return bool(re.search(r"\bfloat16\b|['\"][<>|=]?f2['\"]", s, re.IGNORECASE))
        return bool(re.search(r"\bfloat(?:16|32)\b|['\"][<>|=]?f[24]['\"]", s, re.IGNORECASE))

    unseeded_rng_draws = {
        "seed", "rand", "randn", "random", "random_sample", "randint", "normal", "uniform",
        "choice", "shuffle", "permutation", "exponential", "poisson", "binomial",
    }
    disallowed_ctors = (
        {"np.float16", "numpy.float16"}
        if allow_float32
        else {"np.float32", "np.float16", "numpy.float32", "numpy.float16"}
    )

    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            fn = node.func
            raw_full = ""
            if isinstance(fn, ast.Attribute):
                attr = fn.attr
                if isinstance(fn.value, ast.Attribute) and isinstance(fn.value.value, ast.Name):
                    raw_full = f"{fn.value.value.id}.{fn.value.attr}.{attr}"
                elif isinstance(fn.value, ast.Name):
                    raw_full = f"{fn.value.id}.{attr}"
                else:
                    raw_full = attr
            elif isinstance(fn, ast.Name):
                raw_full = fn.id
            full = _resolve_dotted(raw_full)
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
            if full in disallowed_ctors:
                violations.append(f"{path.name}:{node.lineno}: explicit low-precision constructor '{full}()' in solver; use float64/complex128")
            if isinstance(fn, ast.Attribute) and fn.attr == "astype" and node.args:
                a_str = ast.unparse(node.args[0]) if hasattr(ast, "unparse") else ""
                if _is_disallowed_low_prec_dtype_str(a_str):
                    violations.append(f"{path.name}:{node.lineno}: explicit low-precision .astype({a_str}) in solver; use float64/complex128")
            for kw in node.keywords:
                if kw.arg == "dtype":
                    d_str = ast.unparse(kw.value) if hasattr(ast, "unparse") else ""
                    if _is_disallowed_low_prec_dtype_str(d_str):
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
    """AST data-flow check: at least one test_* function (top-level or inside class Test*:) contains a non-trivial multi-grid for-loop or list comprehension over >=3 levels whose loop variable drives a call/computation and populates an error/solution container, computes log(e1 / e2) from that loop-populated container, AND asserts a numeric inequality bound (<, <=, >, >=) on that computed order (rejects decorative loops, comments, unused logs, and 'assert p == p')."""
    non_solver_roots = {"math", "np", "numpy", "scipy", "pytest"}
    non_solver_names = {"float", "int", "abs", "len", "max", "min", "sum", "range", "list", "tuple", "round", "print", "zip", "enumerate"}
    for p in paths:
        if p.suffix.lower() != ".py" or p.name == "conftest.py":
            continue
        try:
            tree = ast.parse(p.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        test_fns: list[ast.FunctionDef | ast.AsyncFunctionDef] = []
        for top in tree.body:
            if isinstance(top, (ast.FunctionDef, ast.AsyncFunctionDef)) and top.name.startswith("test_"):
                test_fns.append(top)
            elif isinstance(top, ast.ClassDef) and top.name.startswith("Test"):
                for member in top.body:
                    if isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef)) and member.name.startswith("test_"):
                        test_fns.append(member)
        for stmt in test_fns:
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
                # Support idiomatic list comprehensions: errs = [solve_err(n) for n in (16, 32, 64)]
                if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and isinstance(node.value, ast.ListComp):
                    comp = node.value
                    for gen in comp.generators:
                        if _seq_len_if_literal(gen.iter, local_seq_lens) < 3:
                            continue
                        t_names = {n.id for n in ast.walk(gen.target) if isinstance(n, ast.Name)}
                        if not t_names:
                            continue
                        uses_t = any(
                            isinstance(sub, (ast.Call, ast.BinOp))
                            and any(isinstance(n, ast.Name) and n.id in t_names for n in ast.walk(sub))
                            for sub in ast.walk(comp.elt)
                        )
                        calls_user = False
                        for sub in ast.walk(comp.elt):
                            if isinstance(sub, ast.Call):
                                if isinstance(sub.func, ast.Name) and sub.func.id not in non_solver_names:
                                    calls_user = True
                                elif isinstance(sub.func, ast.Attribute) and sub.func.attr != "append":
                                    root_nm = sub.func.value.id if isinstance(sub.func.value, ast.Name) else ""
                                    if root_nm and root_nm not in non_solver_roots:
                                        calls_user = True
                        if uses_t and calls_user:
                            loop_containers.add(node.targets[0].id)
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


def count_real_test_assertions(tree: ast.AST) -> tuple[int, int]:
    """Count (test_fn_count, real_assertion_count) in a parsed pytest file, recognizing assert, pytest.raises, pytest.fail, and numpy.testing assertions."""
    test_fns = [
        n for n in ast.walk(tree)
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith("test_")
    ]
    real_asserts = 0
    for fn_n in test_fns:
        for sub in ast.walk(fn_n):
            if isinstance(sub, ast.Assert):
                if any(isinstance(x, (ast.Name, ast.Call, ast.Attribute, ast.Subscript)) for x in ast.walk(sub.test)):
                    real_asserts += 1
            elif isinstance(sub, ast.Call):
                f_attr = sub.func.attr if isinstance(sub.func, ast.Attribute) else (sub.func.id if isinstance(sub.func, ast.Name) else "")
                if f_attr in {"raises", "assert_allclose", "assert_almost_equal", "assert_array_almost_equal", "assert_approx_equal"}:
                    real_asserts += 1
                elif (
                    isinstance(sub.func, ast.Attribute)
                    and sub.func.attr == "fail"
                    and isinstance(sub.func.value, ast.Name)
                    and sub.func.value.id == "pytest"
                ):
                    real_asserts += 1
    return len(test_fns), real_asserts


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

