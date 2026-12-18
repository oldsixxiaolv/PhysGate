"""PhysGate canary saboteur and Domain Physics Semantic Mutation Engine."""

from __future__ import annotations

import ast
import copy
from dataclasses import dataclass
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
from typing import Any

_SCRIPTS_DIR = str(pathlib.Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from common import check_safe_regular_file

_HEAVY_COPY_IGNORES = (
    ".git",
    "__pycache__",
    ".pytest_cache",
    ".physgate_local",
    ".venv",
    "venv",
    "node_modules",
    ".mypy_cache",
    ".ruff_cache",
    ".tox",
    ".worktrees",
    "build",
    "dist",
    "data",
    "datasets",
    "*.nc",
    "*.nc4",
    "*.h5",
    "*.hdf",
    "*.hdf5",
    "*.grib",
    "*.grib2",
    "*.zarr",
    "*.parquet",
    "*.pt",
    "*.pth",
    "*.ckpt",
)

ALL_MUTATOR_CATEGORIES: tuple[str, ...] = (
    "sign_flip_unary",
    "sign_flip_binop",
    "float32_downcast",
    "drop_2pi_factor",
    "drop_cos_lat_weight",
    "calendar_off_by_one",
    "nan_zero_fill",
    "unit_scale_100x",
    "boundary_guard_disable",
)

DOMAIN_MUTATOR_PRIORITY: dict[str, tuple[str, ...]] = {
    "atmosphere": (
        "unit_scale_100x",
        "sign_flip_unary",
        "sign_flip_binop",
        "drop_cos_lat_weight",
        "boundary_guard_disable",
        "float32_downcast",
        "nan_zero_fill",
        "drop_2pi_factor",
        "calendar_off_by_one",
    ),
    "geoscience-data": (
        "calendar_off_by_one",
        "drop_cos_lat_weight",
        "nan_zero_fill",
        "boundary_guard_disable",
        "unit_scale_100x",
        "float32_downcast",
        "sign_flip_binop",
        "sign_flip_unary",
        "drop_2pi_factor",
    ),
    "pde-numerics": (
        "float32_downcast",
        "sign_flip_binop",
        "sign_flip_unary",
        "boundary_guard_disable",
        "calendar_off_by_one",
        "drop_2pi_factor",
        "unit_scale_100x",
        "nan_zero_fill",
        "drop_cos_lat_weight",
    ),
    "quantum-mechanics": (
        "drop_2pi_factor",
        "sign_flip_unary",
        "sign_flip_binop",
        "float32_downcast",
        "boundary_guard_disable",
        "unit_scale_100x",
        "nan_zero_fill",
        "calendar_off_by_one",
        "drop_cos_lat_weight",
    ),
    "classical-mechanics": (
        "sign_flip_unary",
        "sign_flip_binop",
        "float32_downcast",
        "boundary_guard_disable",
        "drop_2pi_factor",
        "calendar_off_by_one",
        "unit_scale_100x",
        "nan_zero_fill",
        "drop_cos_lat_weight",
    ),
    "general": (
        "sign_flip_unary",
        "sign_flip_binop",
        "boundary_guard_disable",
        "float32_downcast",
        "unit_scale_100x",
        "nan_zero_fill",
        "drop_2pi_factor",
        "calendar_off_by_one",
        "drop_cos_lat_weight",
    ),
}

_DOMAIN_ALIASES: dict[str, str] = {
    "atmosphere": "atmosphere",
    "atmospheric-physics": "atmosphere",
    "meteorology": "atmosphere",
    "geoscience-data": "geoscience-data",
    "scientific-data-pipeline": "geoscience-data",
    "climate": "geoscience-data",
    "pde-numerics": "pde-numerics",
    "pde-verification": "pde-numerics",
    "computational-pde": "pde-numerics",
    "fluid-dynamics": "pde-numerics",
    "numerical-methods": "pde-numerics",
    "quantum-mechanics": "quantum-mechanics",
    "quantum": "quantum-mechanics",
    "classical-mechanics": "classical-mechanics",
    "symplectic-dynamics": "classical-mechanics",
    "mechanics": "classical-mechanics",
    "general": "general",
    "equation-xray": "general",
}

# Known physical & unit conversion constants mapped to perturbation factor (0.01x or 100.0x)
_UNIT_CONSTANTS: tuple[tuple[float, float], ...] = (
    (100.0, 0.01),
    (1000.0, 0.01),
    (0.01, 100.0),
    (101325.0, 0.01),
    (273.15, 0.01),
    (9.80665, 100.0),
    (6371000.0, 0.01),
    (287.05, 0.01),
)


@dataclass(frozen=True)
class SemanticMutant:
    """Single AST-verified physics-domain mutant."""

    id: str
    category: str
    line: int
    description: str
    mutated_source: str


def _copy_project_workspace(project: pathlib.Path, work: pathlib.Path, solver_rel: str) -> None:
    """Copy a project workspace while ignoring heavy caches/datasets and symlinking read-only data directories."""
    shutil.copytree(
        project,
        work,
        ignore=shutil.ignore_patterns(*_HEAVY_COPY_IGNORES),
        symlinks=True,
    )
    # Symlink read-only data directories without duplicating gigabytes of scientific datasets
    for data_dir_name in ("data", "datasets"):
        orig_data = project / data_dir_name
        dst_data = work / data_dir_name
        if orig_data.is_dir() and not dst_data.exists() and not solver_rel.startswith(f"{data_dir_name}/"):
            try:
                os.symlink(orig_data, dst_data, target_is_directory=True)
            except OSError:
                pass


def _sabotage_python_solver_canary(source: str) -> str:
    """Replace top-level function bodies and class method bodies with `return float('nan')` to detect stale-cache / no-op tests."""
    tree = ast.parse(source)
    lines = source.splitlines(keepends=True)
    edits: list[tuple[int, int, str]] = []

    def _collect(body: list[ast.stmt]) -> None:
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if node.name.startswith("__") and node.name.endswith("__") and node.name != "__call__":
                    continue
                if not node.body:
                    continue
                start_ln = node.body[0].lineno - 1
                end_ln = node.end_lineno or node.body[-1].lineno
                if node.body[0].lineno == node.lineno:
                    prefix = lines[start_ln][: node.body[0].col_offset]
                    edits.append((start_ln, end_ln, f"{prefix}return float('nan')\n"))
                else:
                    body_col = node.body[0].col_offset
                    indent = " " * (body_col if body_col > node.col_offset else node.col_offset + 4)
                    edits.append((start_ln, end_ln, f"{indent}return float('nan')\n"))
            elif isinstance(node, ast.ClassDef):
                _collect(node.body)

    _collect(tree.body)
    if not edits:
        return "raise RuntimeError('PHYSGATE_CANARY_SABOTAGE')\n"
    edits.sort(key=lambda item: item[0])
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
        _copy_project_workspace(project, work, solver_rel)
        sab_path = work / solver_rel
        sab_path.parent.mkdir(parents=True, exist_ok=True)
        if sab_path.is_symlink():
            sab_path.unlink()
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


def _is_main_guard(test: ast.AST) -> bool:
    if not isinstance(test, ast.Compare) or len(test.ops) != 1 or not isinstance(test.ops[0], ast.Eq):
        return False
    left, right = test.left, test.comparators[0]
    pairs = ((left, right), (right, left))
    for a, b in pairs:
        if isinstance(a, ast.Name) and a.id == "__name__" and isinstance(b, ast.Constant) and b.value == "__main__":
            return True
    return False


def _is_logging_or_print_call(node: ast.Call) -> bool:
    fn = node.func
    if isinstance(fn, ast.Name) and fn.id == "print":
        return True
    if isinstance(fn, ast.Attribute):
        cur: ast.AST = fn.value
        root_name = ""
        while isinstance(cur, ast.Attribute):
            cur = cur.value
        if isinstance(cur, ast.Name):
            root_name = cur.id.lower()
        if root_name in ("logging", "logger", "log") or (
            isinstance(fn.value, ast.Name)
            and fn.value.id.lower().endswith("logger")
        ):
            return True
    return False


def _is_docstring_stmt(stmt: ast.stmt) -> bool:
    return isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant) and isinstance(stmt.value.value, str)


def _is_raise_guard_if(node: ast.If) -> bool:
    return bool(node.body) and any(isinstance(s, ast.Raise) for s in node.body)


def _is_numeric_const(node: ast.AST) -> float | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return float(node.value)
    return None


def _is_zero_expr(node: ast.AST) -> bool:
    v = _is_numeric_const(node)
    if v is not None:
        return v == 0.0
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        inner = _is_numeric_const(node.operand)
        return inner is not None and inner == 0.0
    return False


def _is_two_const(node: ast.AST) -> bool:
    v = _is_numeric_const(node)
    return v is not None and v == 2.0


def _is_pi_expr(node: ast.AST) -> bool:
    if isinstance(node, ast.Name) and node.id == "pi":
        return True
    if isinstance(node, ast.Attribute) and node.attr == "pi":
        return True
    return False


def _is_cos_call(node: ast.AST) -> bool:
    if not isinstance(node, ast.Call):
        return False
    fn = node.func
    if isinstance(fn, ast.Name) and fn.id == "cos":
        return True
    if isinstance(fn, ast.Attribute) and fn.attr == "cos":
        return True
    return False


def _is_string_or_seq_expr(node: ast.AST) -> bool:
    if isinstance(node, (ast.JoinedStr, ast.List, ast.Tuple)):
        return True
    if isinstance(node, ast.Constant) and isinstance(node.value, (str, bytes)):
        return True
    return False


def _match_unit_constant(val: float) -> tuple[float, float] | None:
    for ref, scale in _UNIT_CONSTANTS:
        if abs(val - ref) <= 1e-9 * max(1.0, abs(ref)):
            return ref, scale
    return None


def _is_273_15(node: ast.AST) -> bool:
    v = _is_numeric_const(node)
    return v is not None and abs(v - 273.15) <= 1e-9


def _raised_exception_name(node: ast.Raise) -> str:
    exc = node.exc
    if isinstance(exc, ast.Call):
        fn = exc.func
        if isinstance(fn, ast.Name):
            return fn.id
        if isinstance(fn, ast.Attribute):
            return fn.attr
    elif isinstance(exc, ast.Name):
        return exc.id
    elif isinstance(exc, ast.Attribute):
        return exc.attr
    return ""


def _detect_numpy_alias(tree: ast.Module) -> str | None:
    for node in tree.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "numpy":
                    return alias.asname or "numpy"
    return None


def _apply_ast_replacement(
    tree: ast.Module,
    path: tuple[tuple[str, int | None], ...],
    replacement: ast.AST,
) -> str | None:
    mut_tree = copy.deepcopy(tree)
    cur: Any = mut_tree
    for field, idx in path[:-1]:
        cur = getattr(cur, field)
        if idx is not None:
            cur = cur[idx]
    last_field, last_idx = path[-1]
    if last_idx is None:
        setattr(cur, last_field, copy.deepcopy(replacement))
    else:
        getattr(cur, last_field)[last_idx] = copy.deepcopy(replacement)
    ast.fix_missing_locations(mut_tree)
    try:
        mut_src = ast.unparse(mut_tree) + "\n"
        ast.parse(mut_src)
        return mut_src
    except Exception:
        return None


def _domain_priority_order(domain: str) -> tuple[str, ...]:
    key = _DOMAIN_ALIASES.get((domain or "general").strip().lower(), "general")
    return DOMAIN_MUTATOR_PRIORITY.get(key, ALL_MUTATOR_CATEGORIES)


def generate_semantic_mutants(source: str, domain: str = "general", max_mutants: int = 12) -> list[SemanticMutant]:
    """Generate AST-verified, domain-prioritized physics semantic mutants with equivalence & dead-code filtering."""
    if max_mutants <= 0:
        return []
    tree = ast.parse(source)
    np_alias = _detect_numpy_alias(tree)
    orig_dumps: set[str] = {ast.dump(tree, include_attributes=False)}
    try:
        orig_dumps.add(ast.dump(ast.parse(ast.unparse(tree) + "\n"), include_attributes=False))
    except Exception:
        pass

    # Bucket raw candidate specs by category: (line, description, path, replacement_ast)
    buckets: dict[str, list[tuple[int, str, tuple[tuple[str, int | None], ...], ast.AST]]] = {
        cat: [] for cat in ALL_MUTATOR_CATEGORIES
    }
    consumed_unit_const_ids: set[int] = set()
    consumed_f32_node_ids: set[int] = set()

    def _add_candidate(
        category: str,
        line: int,
        description: str,
        path: tuple[tuple[str, int | None], ...],
        replacement: ast.AST,
    ) -> None:
        buckets[category].append((max(1, int(line)), description, path, replacement))

    def _make_float32_node() -> ast.AST:
        if np_alias:
            return ast.Attribute(value=ast.Name(id=np_alias, ctx=ast.Load()), attr="float32", ctx=ast.Load())
        return ast.Constant(value="float32")

    def _is_weight_context(ancestors: list[ast.AST], node: ast.AST) -> bool:
        for parent in reversed(ancestors[-3:]):
            if isinstance(parent, ast.BinOp) and isinstance(parent.op, (ast.Mult, ast.Div)):
                return True
            if isinstance(parent, ast.keyword) and parent.arg in ("weights", "weight", "w"):
                return True
            if isinstance(parent, ast.Assign):
                for tgt in parent.targets:
                    if isinstance(tgt, ast.Name) and any(
                        tok in tgt.id.lower() for tok in ("weight", "cos", "area", "lat", "w")
                    ):
                        return True
        return False

    def _visit(
        node: ast.AST,
        path: tuple[tuple[str, int | None], ...],
        ancestors: list[ast.AST],
        *,
        in_function: bool,
        in_subscript: bool,
        in_raise_guard_test: bool,
        in_assign_or_return: bool,
    ) -> None:
        # Skip `if __name__ == "__main__":` dead-in-library blocks
        if isinstance(node, ast.If) and _is_main_guard(node.test):
            return
        # Skip logging / print calls completely
        if isinstance(node, ast.Call) and _is_logging_or_print_call(node):
            return
        # Skip loop-counter increments (e.g. i += 1, k -= 1)
        if isinstance(node, ast.AugAssign) and isinstance(node.op, (ast.Add, ast.Sub)):
            v_aug = _is_numeric_const(node.value)
            if v_aug is not None and v_aug == 1.0:
                return

        lineno = getattr(node, "lineno", None)
        if lineno is None:
            for anc in reversed(ancestors):
                lineno = getattr(anc, "lineno", None)
                if lineno is not None:
                    break
        lineno = int(lineno or 1)

        # 9. boundary_guard_disable: replace `raise ValueError(...)` / `raise TypeError(...)` inside a function with `pass`
        if isinstance(node, ast.Raise):
            exc_name = _raised_exception_name(node)
            if in_function and exc_name in ("ValueError", "TypeError") and path:
                _add_candidate(
                    "boundary_guard_disable",
                    lineno,
                    f"Disable {exc_name} boundary guard (replace raise with pass)",
                    path,
                    ast.Pass(),
                )
            # Never mutate exception message strings or constructor args inside `raise`
            return

        # 1. sign_flip_unary: `-x` -> `+x` (skip `-1` index subscripts and `-0.0`)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub) and path:
            op_val = _is_numeric_const(node.operand)
            skip_zero = op_val is not None and op_val == 0.0
            skip_neg_idx = in_subscript and op_val is not None and op_val == 1.0
            if not skip_zero and not skip_neg_idx:
                _add_candidate(
                    "sign_flip_unary",
                    lineno,
                    f"Flip unary sign '-{ast.unparse(node.operand)}' -> '+{ast.unparse(node.operand)}'",
                    path,
                    ast.UnaryOp(op=ast.UAdd(), operand=copy.deepcopy(node.operand)),
                )

        # 2. sign_flip_binop: `+` <-> `-` (skip strings, sequences, +0/-0, and subscript index math)
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub)) and path:
            # 8b. unit_scale_100x special case: drop `+ 273.15` / `- 273.15` Kelvin-Celsius offset
            if _is_273_15(node.right):
                consumed_unit_const_ids.add(id(node.right))
                _add_candidate(
                    "unit_scale_100x",
                    lineno,
                    f"Drop 273.15 temperature offset in '{ast.unparse(node)}'",
                    path,
                    copy.deepcopy(node.left),
                )
            elif isinstance(node.op, ast.Add) and _is_273_15(node.left):
                consumed_unit_const_ids.add(id(node.left))
                _add_candidate(
                    "unit_scale_100x",
                    lineno,
                    f"Drop 273.15 temperature offset in '{ast.unparse(node)}'",
                    path,
                    copy.deepcopy(node.right),
                )

            is_trivial_zero = _is_zero_expr(node.left) or _is_zero_expr(node.right)
            if (
                not in_subscript
                and not is_trivial_zero
                and not _is_string_or_seq_expr(node.left)
                and not _is_string_or_seq_expr(node.right)
            ):
                new_op: ast.operator = ast.Sub() if isinstance(node.op, ast.Add) else ast.Add()
                sym_old = "+" if isinstance(node.op, ast.Add) else "-"
                sym_new = "-" if isinstance(node.op, ast.Add) else "+"
                _add_candidate(
                    "sign_flip_binop",
                    lineno,
                    f"Flip binary sign '{sym_old}' -> '{sym_new}' in '{ast.unparse(node)}'",
                    path + (("op", None),),
                    new_op,
                )

        # 4. drop_2pi_factor: `2 * np.pi` / `2.0 * math.pi` / `2 * pi` -> `np.pi` / `math.pi` / `pi`
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mult) and path:
            if _is_two_const(node.left) and _is_pi_expr(node.right):
                _add_candidate(
                    "drop_2pi_factor",
                    lineno,
                    f"Drop 2x factor from '{ast.unparse(node)}' -> '{ast.unparse(node.right)}'",
                    path,
                    copy.deepcopy(node.right),
                )
            elif _is_pi_expr(node.left) and _is_two_const(node.right):
                _add_candidate(
                    "drop_2pi_factor",
                    lineno,
                    f"Drop 2x factor from '{ast.unparse(node)}' -> '{ast.unparse(node.left)}'",
                    path,
                    copy.deepcopy(node.left),
                )
            elif (
                _is_pi_expr(node.right)
                and isinstance(node.left, ast.BinOp)
                and isinstance(node.left.op, ast.Mult)
                and _is_two_const(node.left.right)
            ):
                repl = ast.BinOp(
                    left=copy.deepcopy(node.left.left),
                    op=ast.Mult(),
                    right=copy.deepcopy(node.right),
                )
                _add_candidate(
                    "drop_2pi_factor",
                    lineno,
                    f"Drop 2x factor before pi in '{ast.unparse(node)}'",
                    path,
                    repl,
                )

        # 5. drop_cos_lat_weight: replace `np.cos(...)` / `math.cos(...)` factor in multiplication/weighting with `1.0`
        if _is_cos_call(node) and path and _is_weight_context(ancestors, node):
            _add_candidate(
                "drop_cos_lat_weight",
                lineno,
                f"Drop cosine latitude/angular weight '{ast.unparse(node)}' -> 1.0",
                path,
                ast.Constant(value=1.0),
            )

        # 3. float32_downcast: `np.float64` / `float64` -> `np.float32`, or `dtype=float` / `dtype="float64"` -> float32
        if isinstance(node, ast.keyword) and node.arg == "dtype" and path:
            val_n = node.value
            if isinstance(val_n, ast.Name) and val_n.id == "float":
                consumed_f32_node_ids.add(id(val_n))
                _add_candidate(
                    "float32_downcast",
                    lineno,
                    "Downcast dtype=float -> float32",
                    path + (("value", None),),
                    _make_float32_node(),
                )
            elif isinstance(val_n, ast.Constant) and isinstance(val_n.value, str) and val_n.value.lower() in ("float64", "f8"):
                consumed_f32_node_ids.add(id(val_n))
                _add_candidate(
                    "float32_downcast",
                    lineno,
                    f"Downcast dtype={val_n.value!r} -> 'float32'",
                    path + (("value", None),),
                    ast.Constant(value="float32"),
                )
        if isinstance(node, ast.Attribute) and node.attr == "float64" and path and id(node) not in consumed_f32_node_ids:
            _add_candidate(
                "float32_downcast",
                lineno,
                f"Downcast '{ast.unparse(node)}' -> '{ast.unparse(node.value)}.float32'",
                path,
                ast.Attribute(value=copy.deepcopy(node.value), attr="float32", ctx=copy.deepcopy(node.ctx)),
            )
        elif isinstance(node, ast.Name) and node.id == "float64" and path and id(node) not in consumed_f32_node_ids:
            _add_candidate(
                "float32_downcast",
                lineno,
                "Downcast 'float64' -> 'float32'",
                path,
                ast.Name(id="float32", ctx=copy.deepcopy(node.ctx)),
            )

        # 6. calendar_off_by_one: integer `31` -> `30`, or `<=` -> `<` outside raise-guard checks
        if isinstance(node, ast.Constant) and type(node.value) is int and node.value == 31 and path:
            _add_candidate(
                "calendar_off_by_one",
                lineno,
                "Calendar day-31 truncation: replace literal 31 -> 30",
                path,
                ast.Constant(value=30),
            )
        if isinstance(node, ast.Compare) and not in_raise_guard_test and path:
            for op_idx, op in enumerate(node.ops):
                if isinstance(op, ast.LtE):
                    _add_candidate(
                        "calendar_off_by_one",
                        lineno,
                        f"Tighten inclusive bound '<=' -> '<' in '{ast.unparse(node)}'",
                        path + (("ops", op_idx),),
                        ast.Lt(),
                    )

        # 7. nan_zero_fill: `np.nan` / `math.nan` / `float("nan")` -> `0.0` on assignment/return paths
        if in_assign_or_return and path:
            if isinstance(node, ast.Attribute) and node.attr == "nan":
                _add_candidate(
                    "nan_zero_fill",
                    lineno,
                    f"Silent zero-fill: replace '{ast.unparse(node)}' -> 0.0",
                    path,
                    ast.Constant(value=0.0),
                )
            elif (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "float"
                and len(node.args) == 1
                and isinstance(node.args[0], ast.Constant)
                and isinstance(node.args[0].value, str)
                and node.args[0].value.strip().lower() == "nan"
            ):
                _add_candidate(
                    "nan_zero_fill",
                    lineno,
                    "Silent zero-fill: replace float('nan') -> 0.0",
                    path,
                    ast.Constant(value=0.0),
                )

        # 8. unit_scale_100x: perturb known physical/unit constants by 0.01x or 100.0x
        if (
            isinstance(node, ast.Constant)
            and isinstance(node.value, (int, float))
            and not isinstance(node.value, bool)
            and id(node) not in consumed_unit_const_ids
            and path
        ):
            matched_u = _match_unit_constant(float(node.value))
            if matched_u is not None:
                ref_val, factor = matched_u
                perturbed = float(node.value) * factor
                _add_candidate(
                    "unit_scale_100x",
                    lineno,
                    f"Perturb physical/unit constant {ref_val:g} by {factor:g}x -> {perturbed:g}",
                    path,
                    ast.Constant(value=perturbed),
                )

        # Recurse into child AST fields with updated semantic context
        next_ancestors = [*ancestors, node]
        next_in_fn = in_function or isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        is_guard_if = isinstance(node, ast.If) and _is_raise_guard_if(node)

        for field, val in ast.iter_fields(node):
            # Never mutate type annotations or return type hints
            if field in ("annotation", "returns", "type_comment"):
                continue
            # Never mutate loop target/iterator headers (`for i in range(...)`)
            if isinstance(node, (ast.For, ast.AsyncFor)) and field in ("target", "iter"):
                continue

            child_in_sub = in_subscript or isinstance(node, ast.Slice) or (
                isinstance(node, ast.Subscript) and field == "slice"
            )
            child_in_guard = (is_guard_if and field == "test") or (in_raise_guard_test and not isinstance(node, ast.stmt))
            child_in_ar = in_assign_or_return or (
                isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign, ast.Return)) and field == "value"
            )

            if isinstance(val, ast.AST):
                _visit(
                    val,
                    path + ((field, None),),
                    next_ancestors,
                    in_function=next_in_fn,
                    in_subscript=child_in_sub,
                    in_raise_guard_test=child_in_guard,
                    in_assign_or_return=child_in_ar,
                )
            elif isinstance(val, list):
                skip_first_doc = (
                    field == "body"
                    and isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
                )
                for idx, item in enumerate(val):
                    if not isinstance(item, ast.AST):
                        continue
                    if skip_first_doc and idx == 0 and isinstance(item, ast.stmt) and _is_docstring_stmt(item):
                        continue
                    _visit(
                        item,
                        path + ((field, idx),),
                        next_ancestors,
                        in_function=next_in_fn,
                        in_subscript=child_in_sub,
                        in_raise_guard_test=child_in_guard,
                        in_assign_or_return=child_in_ar,
                    )

    _visit(
        tree,
        (),
        [],
        in_function=False,
        in_subscript=False,
        in_raise_guard_test=False,
        in_assign_or_return=False,
    )

    # Filter each bucket for compile validity, semantic non-equivalence, and (category, line) deduplication
    seen_dumps: set[str] = set(orig_dumps)
    filtered: dict[str, list[tuple[int, str, str]]] = {}
    priority = _domain_priority_order(domain)

    for cat in priority:
        seen_lines: set[int] = set()
        kept: list[tuple[int, str, str]] = []
        for line, desc, path, repl in buckets.get(cat, ()):
            if line in seen_lines:
                continue
            mut_src = _apply_ast_replacement(tree, path, repl)
            if mut_src is None:
                continue
            cand_dump = ast.dump(ast.parse(mut_src), include_attributes=False)
            if cand_dump in seen_dumps:
                continue
            seen_dumps.add(cand_dump)
            seen_lines.add(line)
            kept.append((line, desc, mut_src))
        if kept:
            filtered[cat] = kept

    # Domain-prioritized round-robin selection across categories up to max_mutants
    selected: list[SemanticMutant] = []
    cursors: dict[str, int] = {cat: 0 for cat in priority if cat in filtered}
    while len(selected) < max_mutants and cursors:
        progressed = False
        for cat in list(cursors.keys()):
            if len(selected) >= max_mutants:
                break
            idx = cursors[cat]
            items = filtered[cat]
            if idx < len(items):
                line, desc, mut_src = items[idx]
                selected.append(
                    SemanticMutant(
                        id=f"SM-{len(selected) + 1:02d}",
                        category=cat,
                        line=line,
                        description=desc,
                        mutated_source=mut_src,
                    )
                )
                cursors[cat] = idx + 1
                progressed = True
            if cursors[cat] >= len(items):
                del cursors[cat]
        if not progressed:
            break

    return selected


def run_semantic_mutation_suite(
    project: pathlib.Path,
    solver_raw: str,
    test_target: pathlib.Path,
    domain: str = "general",
    max_mutants: int = 12,
    timeout: int = 30,
) -> dict[str, Any]:
    """Run domain-prioritized physics semantic mutations in an isolated copy of `project` and score test-suite kill rate."""
    proj_resolved = project.resolve()
    solver_src, solver_rel = check_safe_regular_file(proj_resolved, solver_raw)
    if solver_src.suffix.lower() != ".py":
        raise ValueError(f"Semantic mutation suite currently supports Python solvers (.py); got {solver_rel}")

    target_cand = test_target if test_target.is_absolute() else (proj_resolved / test_target)
    rel_test = target_cand.resolve().relative_to(proj_resolved)
    orig_source = solver_src.read_text(encoding="utf-8")

    td = pathlib.Path(tempfile.mkdtemp(prefix="physgate_semmut_"))
    try:
        work = td / "proj"
        _copy_project_workspace(proj_resolved, work, solver_rel)
        work_solver = work / solver_rel
        work_solver.parent.mkdir(parents=True, exist_ok=True)
        if work_solver.is_symlink():
            work_solver.unlink()
        work_solver.write_text(orig_source, encoding="utf-8")

        work_test = work / rel_test
        m_out = td / "out"
        m_out.mkdir(exist_ok=True)
        env = dict(os.environ, PYTHONPATH=str(work), PYTHONDONTWRITEBYTECODE="1", PHYSGATE_OUTPUT_DIR=str(m_out))
        pytest_cmd = [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", str(work_test)]

        # 1. Baseline check: unmutated tests MUST pass first
        try:
            base_proc = subprocess.run(
                pytest_cmd,
                cwd=work,
                env=env,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            return {
                "status": "error",
                "solver": solver_rel,
                "domain": domain,
                "message": "Baseline test suite failed before mutation",
                "baseline_exit_code": None,
            }
        if base_proc.returncode != 0:
            return {
                "status": "error",
                "solver": solver_rel,
                "domain": domain,
                "message": "Baseline test suite failed before mutation",
                "baseline_exit_code": base_proc.returncode,
            }

        # 2. Generate and evaluate each semantic mutant one-by-one
        mutants = generate_semantic_mutants(orig_source, domain=domain, max_mutants=max_mutants)
        records: list[dict[str, Any]] = []
        killed = 0
        survived = 0
        timeouts = 0

        for mutant in mutants:
            try:
                work_solver.write_text(mutant.mutated_source, encoding="utf-8")
                try:
                    proc = subprocess.run(
                        pytest_cmd,
                        cwd=work,
                        env=env,
                        stdin=subprocess.DEVNULL,
                        capture_output=True,
                        text=True,
                        timeout=timeout,
                    )
                    if proc.returncode == 0:
                        verdict = "survived"
                        survived += 1
                    else:
                        verdict = "killed"
                        killed += 1
                    exit_code: int | None = proc.returncode
                except subprocess.TimeoutExpired:
                    verdict = "timeout"
                    timeouts += 1
                    exit_code = None
                records.append(
                    {
                        "id": mutant.id,
                        "category": mutant.category,
                        "line": mutant.line,
                        "description": mutant.description,
                        "verdict": verdict,
                        "exit_code": exit_code,
                    }
                )
            finally:
                work_solver.write_text(orig_source, encoding="utf-8")

        total = len(records)
        mutation_score = round((killed + timeouts) / total, 4) if total > 0 else 1.0
        return {
            "status": "ok" if survived == 0 else "survived",
            "solver": solver_rel,
            "domain": domain,
            "total": total,
            "killed": killed,
            "survived": survived,
            "timeouts": timeouts,
            "mutation_score": mutation_score,
            "mutants": records,
        }
    finally:
        shutil.rmtree(td, ignore_errors=True)
