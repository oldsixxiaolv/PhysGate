"""Sprint 2 P1.1-P1.4 end-to-end verification and cross-platform regression tests.

Covers:
- P1.1: Full 6-section physics.yaml compiler (quantities check_expr/units, Buckingham-Pi
  dimensional_scaling, xarray_contracts, max_rel + ref_expr, metamorphic, regime_shift,
  property with deterministic fallback, statistical + stochastic tier SE CI, assert_true
  anti-bypass, custom_tests atomic lock + rollback, Draft 2020-12 JSON Schema).
- P1.2: Cross-client zero-dependency stdio MCP server (JSONL + LSP Content-Length framing,
  all 8 tools, path-traversal guards, clean EOF), SARIF 2.1.0 across all 4 CLI commands,
  action.yml, .pre-commit-hooks.yaml, and .github/workflows/ci.yml validation.
- P1.3: Composable pack.yaml mixins, catalog.json, stdlib/PyYAML parity, extends: deep-merge
  + diamond inheritance + cycle detection, spec-init --pack, and Domain Physics Semantic
  Mutation Engine (all 9 categories, skip filters, live execution & --min-score exit codes).
"""

from __future__ import annotations

import ast
import copy
import importlib
import importlib.util
import json
import os
import pathlib
import re
import subprocess
import sys
import types
import warnings

import jsonschema
import numpy as np
import pytest
import yaml

from helpers import ROOT, run_gate

_SCRIPTS_DIR = str(pathlib.Path(ROOT) / "skills/physgate-build/scripts")
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from ast_audits import audit_test_tolerances
import mutations as mut
import pack_registry as preg
import physics_spec as ps
import sarif


def _base_spec(module: str = "src.solver", solver_file: str = "src/solver.py") -> dict[str, object]:
    return {
        "schema_version": "1.0",
        "name": "sprint2-synth",
        "domain": "general",
        "target": {"module": module, "solver_file": solver_file},
        "quantities": [
            {"name": "x", "units": "m", "bounds": {"min": 0.0}, "finite": True},
        ],
        "conventions": {
            "coordinate_system": "1D Cartesian x (m)",
            "sign_conventions": "+x rightward",
        },
        "validity": {
            "boundary_rejects": [
                {
                    "id": "VR-01",
                    "description": "Negative input raises ValueError",
                    "call": "solve(-1.0)",
                    "raises": "ValueError",
                },
            ],
        },
        "invariants": [
            {
                "id": "INV-01",
                "tier": "analytical",
                "expr": "solve(2.0) - 4.0",
                "max_abs": 1e-12,
            },
        ],
        "limits": [
            {
                "id": "LIM-01",
                "tier": "analytical",
                "expr": "solve(0.0)",
                "max_abs": 1e-12,
            },
        ],
        "numerics": {"tolerance_tier": "analytical"},
    }


def _compile_and_load_in_process(
    spec: dict[str, object],
    mod_name: str,
    attrs: dict[str, object],
    tmp_path: pathlib.Path,
) -> tuple[str, dict[str, object]]:
    """Compile a spec against an ephemeral in-memory solver module, audit tolerances, and return (code, namespace)."""
    errs = ps.validate_physics_spec(spec)
    assert errs == [], f"Unexpected validation errors: {errs}"
    code = ps.compile_physics_spec(spec)
    ast.parse(code)

    # Every compiled spec must pass PhysGate's own AST tolerance auditor with 0 violations.
    out_py = tmp_path / f"{mod_name}_compiled.py"
    out_py.write_text(code, encoding="utf-8")
    tol_errs = audit_test_tolerances(out_py)
    assert tol_errs == [], f"Compiled spec failed audit_test_tolerances: {tol_errs}"

    mod = types.ModuleType(mod_name)
    for key, val in attrs.items():
        setattr(mod, key, val)

    prev = sys.modules.get(mod_name)
    sys.modules[mod_name] = mod
    ns: dict[str, object] = {}
    try:
        exec(compile(code, str(out_py), "exec"), ns)
    finally:
        if prev is None:
            sys.modules.pop(mod_name, None)
        else:
            sys.modules[mod_name] = prev
    return code, ns


def _assert_sarif_2_1_0(doc: dict[str, object], *, expect_findings: bool) -> None:
    assert doc.get("version") == "2.1.0"
    assert doc.get("$schema") == sarif.SARIF_SCHEMA
    runs = doc.get("runs")
    assert isinstance(runs, list) and len(runs) == 1
    run0 = runs[0]
    driver = run0["tool"]["driver"]
    assert driver["name"] == "PhysGate"
    rules = driver["rules"]
    results = run0["results"]
    assert isinstance(rules, list) and isinstance(results, list)
    rule_ids = {r["id"] for r in rules}
    assert len(rule_ids) == len(rules), "SARIF driver.rules must be deduplicated by rule id"
    if expect_findings:
        assert len(results) >= 1, f"Expected >= 1 SARIF result, got {doc}"
        for res in results:
            assert res["ruleId"] in rule_ids
            assert res["level"] in ("error", "warning", "note", "none")
            loc = res["locations"][0]["physicalLocation"]
            uri = loc["artifactLocation"]["uri"]
            assert isinstance(uri, str) and uri and "\\" not in uri
            assert int(loc["region"]["startLine"]) >= 1
    else:
        assert results == []


class _StubDataArray:
    """Lightweight duck-typed xarray DataArray stub safe on minimal CI environments without xarray."""

    def __init__(self, values: np.ndarray, dims: tuple[str, ...], coords: dict[str, np.ndarray]):
        self.values = np.asarray(values)
        self.dims = tuple(dims)
        self.coords = dict(coords)


class _StubDataset:
    """Lightweight duck-typed xarray Dataset stub safe on minimal CI environments without xarray."""

    def __init__(
        self,
        data_vars: dict[str, _StubDataArray],
        coords: dict[str, np.ndarray],
        sizes: dict[str, int],
    ):
        self.data_vars = dict(data_vars)
        self.coords = dict(coords)
        self.sizes = dict(sizes)
        self.dims = tuple(sizes.keys())


def _encode_lsp_frame(payload: dict[str, object]) -> bytes:
    body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return f"Content-Length: {len(body)}\r\n\r\n".encode("ascii") + body


def _decode_lsp_frames(raw: bytes) -> list[dict[str, object]]:
    frames: list[dict[str, object]] = []
    pos = 0
    total = len(raw)
    while pos < total:
        sep = raw.find(b"\r\n\r\n", pos)
        assert sep != -1, f"Missing LSP header separator at offset {pos}: {raw[pos:]!r}"
        hdr_block = raw[pos:sep].decode("ascii")
        length = -1
        for line in hdr_block.split("\r\n"):
            if ":" in line:
                k, v = line.split(":", 1)
                if k.strip().lower() == "content-length":
                    length = int(v.strip())
        assert length > 0, f"Invalid Content-Length header: {hdr_block!r}"
        body_start = sep + 4
        body_end = body_start + length
        assert body_end <= total, f"Truncated LSP frame body (expected {length}, have {total - body_start})"
        frames.append(json.loads(raw[body_start:body_end].decode("utf-8")))
        pos = body_end
    return frames


# ---------------------------------------------------------------------------
# P1.1 — Full 6-Section Compiler Unit Tests
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_p1_1_quantities_units_dimensional_scaling_and_xarray_contracts(tmp_path: pathlib.Path):
    # 1. Zero-dependency SI/CF/UDUNITS unit validation
    for good_u in ("m/s", "J/(kg*K)", "degrees_north", "mm/day", "W/m^2", "1 (albedo)", "kg*m^-2", "hPa", "degC"):
        assert ps.validate_unit_expression(good_u) is None, f"Valid unit rejected: {good_u}"
    for bad_u in ("", "TBD", "default", "unknown", "bogus_unit", "m//s", "(m/s", "m/s)"):
        assert ps.validate_unit_expression(bad_u) is not None, f"Invalid unit accepted: {bad_u}"

    # 2. quantities[].check_expr (bounds, finite, dtype, concrete + symbolic shape) + dimensional_scaling + xarray_contracts
    mod_name = "_pg_s2_unit_contracts"
    spec = _base_spec(module=mod_name, solver_file="src/contracts.py")
    spec["quantities"] = [
        {
            "name": "field_concrete",
            "units": "m^2",
            "bounds": {"strict_min": 0.0, "max": 100.0},
            "finite": True,
            "dtype": "float64",
            "shape": [2, 3],
            "check_expr": "make_field(2, 3)",
        },
        {
            "name": "field_symbolic",
            "units": "K",
            "bounds": {"min": 100.0, "strict_max": 400.0},
            "finite": True,
            "dtype": "float64",
            "shape": ["nlat", 4],
            "check_expr": "make_temp(5, 4)",
        },
    ]
    spec["conventions"]["dimensional_scaling"] = [
        {
            "id": "SCALE-01",
            "description": "Area scales as R^2 (2R -> 4A)",
            "tier": "analytical",
            "base_expr": "area_of_radius(10.0)",
            "scaled_expr": "area_of_radius(20.0)",
            "scale_factor": 4.0,
            "max_rel": 1e-12,
            "max_abs": 1e-12,
        },
    ]
    spec["conventions"]["xarray_contracts"] = [
        {
            "id": "XR-DA",
            "description": "DataArray dims, coords, dtype, no NaN",
            "expr": "make_da(with_nan=False)",
            "dims": ["lat", "lon"],
            "coords": ["lat", "lon"],
            "dtype": "float64",
            "allow_nan": False,
        },
        {
            "id": "XR-DA-NAN",
            "description": "DataArray allows NaN when allow_nan=True but forbids inf",
            "expr": "make_da(with_nan=True)",
            "dims": ["lat", "lon"],
            "coords": ["lat", "lon"],
            "dtype": "float64",
            "allow_nan": True,
        },
        {
            "id": "XR-DS",
            "description": "Dataset checks subset dims and data_vars",
            "expr": "make_ds()",
            "dims": ["lat", "lon"],
            "coords": ["lat", "lon"],
            "dtype": "float64",
            "allow_nan": False,
        },
    ]

    state = {
        "field": np.full((2, 3), 5.0, dtype=np.float64),
        "temp": np.full((5, 4), 288.0, dtype=np.float64),
        "area_power": 2.0,
        "da_vals": np.ones((2, 3), dtype=np.float64),
        "da_dims": ("lat", "lon"),
        "da_coords": {"lat": np.array([0.0, 10.0]), "lon": np.array([0.0, 10.0, 20.0])},
        "da_nan_vals": np.array([[1.0, np.nan], [2.0, 3.0]], dtype=np.float64),
        "ds_sizes": {"time": 2, "lat": 2, "lon": 3},
    }

    attrs = {
        "solve": lambda x: (_raise_val() if x < 0 else x * x),
        "make_field": lambda r, c: state["field"],
        "make_temp": lambda r, c: state["temp"],
        "area_of_radius": lambda r: float(r ** state["area_power"]),
        "make_da": lambda with_nan=False: _StubDataArray(
            state["da_nan_vals"] if with_nan else state["da_vals"],
            state["da_dims"],
            state["da_coords"],
        ),
        "make_ds": lambda: _StubDataset(
            {"t2m": _StubDataArray(state["da_vals"], ("lat", "lon"), state["da_coords"])},
            state["da_coords"],
            state["ds_sizes"],
        ),
    }

    _, ns = _compile_and_load_in_process(spec, mod_name, attrs, tmp_path)

    # All positive tests pass cleanly
    for fn_name in (
        "test_qty_field_concrete_contract",
        "test_qty_field_symbolic_contract",
        "test_scale_01_dimensional_scaling",
        "test_xr_da_xarray_contract",
        "test_xr_da_nan_xarray_contract",
        "test_xr_ds_xarray_contract",
    ):
        ns[fn_name]()

    # Negative probes on quantity contracts (finite, bounds, dtype, concrete/symbolic shape)
    state["field"] = np.array([[1.0, np.nan, 2.0], [3.0, 4.0, 5.0]], dtype=np.float64)
    with pytest.raises(AssertionError):
        ns["test_qty_field_concrete_contract"]()
    state["field"] = np.zeros((2, 3), dtype=np.float64)  # violates strict_min: 0.0
    with pytest.raises(AssertionError):
        ns["test_qty_field_concrete_contract"]()
    state["field"] = np.full((2, 3), 5.0, dtype=np.float32)  # violates dtype: float64
    with pytest.raises(AssertionError):
        ns["test_qty_field_concrete_contract"]()
    state["field"] = np.full((3, 2), 5.0, dtype=np.float64)  # violates concrete shape [2, 3]
    with pytest.raises(AssertionError):
        ns["test_qty_field_concrete_contract"]()
    state["temp"] = np.full((5, 3), 288.0, dtype=np.float64)  # violates symbolic+fixed axis ["nlat", 4]
    with pytest.raises(AssertionError):
        ns["test_qty_field_symbolic_contract"]()

    # Negative probes on dimensional_scaling
    state["area_power"] = 1.0  # linear instead of quadratic
    with pytest.raises(AssertionError):
        ns["test_scale_01_dimensional_scaling"]()
    bad_ds = copy.deepcopy(spec)
    bad_ds["conventions"]["dimensional_scaling"][0]["max_rel"] = 1e-5  # > 1e-12 analytical ceiling
    assert any("exceeds analytical-tier ceiling" in e for e in ps.validate_physics_spec(bad_ds))

    # Negative probes on xarray_contracts (NaN when allow_nan=False, inf when allow_nan=True, wrong dim order, missing coord)
    state["da_vals"] = np.array([[1.0, np.nan, 2.0], [3.0, 4.0, 5.0]], dtype=np.float64)
    with pytest.raises(AssertionError):
        ns["test_xr_da_xarray_contract"]()
    state["da_vals"] = np.ones((2, 3), dtype=np.float64)
    state["da_dims"] = ("lon", "lat")
    with pytest.raises(AssertionError):
        ns["test_xr_da_xarray_contract"]()
    state["da_dims"] = ("lat", "lon")
    state["da_nan_vals"] = np.array([[1.0, np.inf], [2.0, 3.0]], dtype=np.float64)
    with pytest.raises(AssertionError):
        ns["test_xr_da_nan_xarray_contract"]()
    state["ds_sizes"] = {"time": 2, "lat": 2}  # missing lon dim
    with pytest.raises(AssertionError):
        ns["test_xr_ds_xarray_contract"]()

    # If real xarray is installed locally, verify real DataArray and Dataset with zero warnings!
    if importlib.util.find_spec("xarray") is not None:
        xr = importlib.import_module("xarray")
        real_da = xr.DataArray(
            np.ones((2, 3), dtype=np.float64),
            dims=("lat", "lon"),
            coords={"lat": [0.0, 10.0], "lon": [0.0, 10.0, 20.0]},
        )
        real_ds = xr.Dataset({"t2m": real_da}, coords=real_da.coords)
        attrs["make_da"] = lambda with_nan=False: real_da
        attrs["make_ds"] = lambda: real_ds
        spec_xr = copy.deepcopy(spec)
        spec_xr["target"]["module"] = f"{mod_name}_realxr"
        _, ns_xr = _compile_and_load_in_process(spec_xr, f"{mod_name}_realxr", attrs, tmp_path)
        with warnings.catch_warnings():
            warnings.simplefilter("error", FutureWarning)
            ns_xr["test_xr_da_xarray_contract"]()
            ns_xr["test_xr_ds_xarray_contract"]()


def _raise_val() -> float:
    raise ValueError("negative")


@pytest.mark.unit
def test_p1_1_check_kinds_max_rel_statistical_anti_bypass_and_custom_tests(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
):
    mod_name = "_pg_s2_unit_checks"
    spec = _base_spec(module=mod_name, solver_file="src/checks.py")
    spec["invariants"] = [
        # max_rel + ref_expr
        {
            "id": "INV-REL",
            "tier": "analytical",
            "expr": "scaled_val(1000.0)",
            "ref_expr": "1000.0",
            "max_rel": 1e-12,
        },
        # kind: metamorphic (all 5 relations)
        {
            "id": "INV-META-EQ",
            "kind": "metamorphic",
            "tier": "analytical",
            "expr_a": "sym_even(-3.0)",
            "expr_b": "sym_even(3.0)",
            "relation": "equal",
            "max_rel": 1e-12,
        },
        {
            "id": "INV-META-NEG",
            "kind": "metamorphic",
            "tier": "analytical",
            "expr_a": "sym_odd(-3.0)",
            "expr_b": "sym_odd(3.0)",
            "relation": "negated",
            "max_abs": 1e-12,
        },
        {
            "id": "INV-META-SC",
            "kind": "metamorphic",
            "tier": "analytical",
            "expr_a": "lin_fn(3.5 * 2.0)",
            "expr_b": "lin_fn(2.0)",
            "relation": "scaled",
            "scale": 3.5,
            "max_rel": 1e-12,
        },
        {
            "id": "INV-META-GT",
            "kind": "metamorphic",
            "tier": "analytical",
            "expr_a": "lin_fn(5.0)",
            "expr_b": "lin_fn(2.0)",
            "relation": "greater",
        },
        {
            "id": "INV-META-LT",
            "kind": "metamorphic",
            "tier": "analytical",
            "expr_a": "lin_fn(1.0)",
            "expr_b": "lin_fn(4.0)",
            "relation": "less",
        },
        # kind: regime_shift (ratio_min, ratio_max, diff_min, greater, less)
        {
            "id": "INV-RS-RMIN",
            "kind": "regime_shift",
            "tier": "quadrature",
            "expr_a": "regime_val('high')",
            "expr_b": "regime_val('low')",
            "relation": "ratio_min",
            "threshold": 2.0,
        },
        {
            "id": "INV-RS-DMIN",
            "kind": "regime_shift",
            "tier": "quadrature",
            "expr_a": "regime_val('high')",
            "expr_b": "regime_val('low')",
            "relation": "diff_min",
            "threshold": 5.0,
        },
        {
            "id": "INV-RS-GT",
            "kind": "regime_shift",
            "tier": "quadrature",
            "expr_a": "regime_val('high')",
            "expr_b": "regime_val('low')",
            "relation": "greater",
        },
        # kind: property (float + int params)
        {
            "id": "INV-PROP",
            "kind": "property",
            "tier": "analytical",
            "params": {
                "a": {"min": 1.0, "max": 10.0, "exclude_min": True},
                "k": {"min": 1, "max": 5, "type": "int"},
            },
            "max_examples": 20,
            "seed": 123,
            "expr": "lin_fn(a * k)",
            "ref_expr": "k * lin_fn(a)",
            "max_rel": 1e-12,
        },
        # kind: statistical + tier: stochastic (with known std and seed_check)
        {
            "id": "INV-STAT-KNOWN",
            "kind": "statistical",
            "tier": "stochastic",
            "samples_expr": "mc_samples(seed=7, n=400)",
            "expected_mean": 5.0,
            "expected_std": 1.0,
            "z_max": 3.5,
            "min_samples": 100,
            "seed_check": {
                "expr_a": "mc_samples(seed=7, n=16)",
                "expr_b": "mc_samples(seed=7, n=16)",
            },
        },
        # kind: statistical with ddof=1 sample std
        {
            "id": "INV-STAT-EMP",
            "kind": "statistical",
            "tier": "stochastic",
            "samples_expr": "mc_samples(seed=11, n=400)",
            "expected_mean": 5.0,
            "z_max": 4.0,
            "min_samples": 50,
        },
    ]

    cfg = {
        "rel_eps": 1e-13,
        "lin_bias": 0.0,
        "mc_shift": 0.0,
        "seed_broken": False,
        "high_val": 12.0,
        "low_val": 4.0,
    }
    seed_counter = {"n": 0}

    def _mc_samples(seed: int, n: int) -> np.ndarray:
        if cfg["seed_broken"]:
            seed_counter["n"] += 1
            seed = seed + seed_counter["n"]
        rng = np.random.default_rng(seed)
        return rng.normal(loc=5.0 + cfg["mc_shift"], scale=1.0, size=n)

    attrs = {
        "solve": lambda x: (_raise_val() if x < 0 else x * x),
        "scaled_val": lambda v: v * (1.0 + cfg["rel_eps"]),
        "sym_even": lambda x: x * x,
        "sym_odd": lambda x: x * x * x,
        "lin_fn": lambda x: 2.0 * x + cfg["lin_bias"],
        "regime_val": lambda tag: cfg["high_val"] if tag == "high" else cfg["low_val"],
        "mc_samples": _mc_samples,
    }

    code, ns = _compile_and_load_in_process(spec, mod_name, attrs, tmp_path)
    assert "from hypothesis import" in code and "np.random.default_rng(123)" in code

    # Force deterministic pure-NumPy fallback for kind: property even if hypothesis is installed locally!
    monkeypatch.setitem(sys.modules, "hypothesis", None)

    for fn_name in (
        "test_inv_rel_invariant",
        "test_inv_meta_eq_invariant",
        "test_inv_meta_neg_invariant",
        "test_inv_meta_sc_invariant",
        "test_inv_meta_gt_invariant",
        "test_inv_meta_lt_invariant",
        "test_inv_rs_rmin_invariant",
        "test_inv_rs_dmin_invariant",
        "test_inv_rs_gt_invariant",
        "test_inv_prop_invariant",
        "test_inv_stat_known_invariant",
        "test_inv_stat_emp_invariant",
    ):
        ns[fn_name]()

    # Failing runtime behavior probes
    cfg["rel_eps"] = 1e-9
    with pytest.raises(AssertionError):
        ns["test_inv_rel_invariant"]()
    cfg["rel_eps"] = 1e-13

    cfg["lin_bias"] = 0.5  # breaks linearity in metamorphic scaled and property test
    with pytest.raises(AssertionError):
        ns["test_inv_meta_sc_invariant"]()
    with pytest.raises(AssertionError):
        ns["test_inv_prop_invariant"]()
    cfg["lin_bias"] = 0.0

    cfg["high_val"] = 6.0  # ratio=1.5 < 2.0, diff=2.0 < 5.0
    with pytest.raises(AssertionError):
        ns["test_inv_rs_rmin_invariant"]()
    with pytest.raises(AssertionError):
        ns["test_inv_rs_dmin_invariant"]()
    cfg["high_val"] = 12.0

    cfg["mc_shift"] = 1.5  # mean 6.5 vs expected 5.0 (30 SE away!)
    with pytest.raises(AssertionError):
        ns["test_inv_stat_known_invariant"]()
    cfg["mc_shift"] = 0.0

    cfg["seed_broken"] = True
    with pytest.raises(AssertionError):
        ns["test_inv_stat_known_invariant"]()
    cfg["seed_broken"] = False

    # Validation rejections: max_rel tier ceiling, z_max > 5, assert_true anti-bypass, custom_tests safety
    bad_rel = _base_spec()
    bad_rel["invariants"][0] = {"id": "INV-1", "tier": "analytical", "expr": "solve(2.0)", "ref_expr": "4.0", "max_rel": 1e-5}
    assert any("exceeds analytical-tier ceiling" in e for e in ps.validate_physics_spec(bad_rel))

    bad_z = _base_spec()
    bad_z["invariants"][0] = {
        "id": "INV-Z",
        "kind": "statistical",
        "tier": "stochastic",
        "samples_expr": "mc_samples()",
        "expected_mean": 0.0,
        "z_max": 5.5,
    }
    assert any("z_max" in e for e in ps.validate_physics_spec(bad_z))

    # assert_true anti-bypass: reject loose tolerances while allowing legitimate NaN/bool predicates
    for bypass_expr in (
        "abs(solve(2.0) - 4.0) <= 0.1",
        "0.1 >= abs(solve(2.0) - 4.0)",
        "np.isclose(solve(2.0), 4.0)",
        "np.allclose(solve(2.0), 4.0, rtol=1e-4)",
    ):
        bad_at = _base_spec()
        bad_at["invariants"][0] = {
            "id": "INV-AT",
            "tier": "analytical",
            "expr": bypass_expr,
            "assert_true": True,
        }
        errs_at = ps.validate_physics_spec(bad_at)
        assert any("assert_true bypass rejected" in e for e in errs_at), f"Bypass missed: {bypass_expr}"

    good_at = _base_spec()
    good_at["invariants"][0] = {
        "id": "INV-AT-OK",
        "tier": "analytical",
        "expr": "bool(np.isnan(solve(float('nan'))) and solve(2.0) > 0.0)",
        "assert_true": True,
    }
    assert ps.validate_physics_spec(good_at) == []

    # audit_test_tolerances enforces stochastic SE CI rules directly
    bad_se_file = tmp_path / "test_bad_se.py"
    bad_se_file.write_text(
        "# physgate-tier: stochastic\n"
        "import math\n"
        "def test_z_too_high():\n"
        "    se = 1.0 / math.sqrt(100)\n"
        "    assert abs(5.1 - 5.0) <= 6.0 * se\n",
        encoding="utf-8",
    )
    assert any("5.0" in v for v in audit_test_tolerances(bad_se_file))

    wrong_tier_se = tmp_path / "test_wrong_tier_se.py"
    wrong_tier_se.write_text(
        "# physgate-tier: analytical\n"
        "import math\n"
        "def test_se_wrong_tier():\n"
        "    se = 1.0 / math.sqrt(100)\n"
        "    assert abs(5.1 - 5.0) <= 3.0 * se\n",
        encoding="utf-8",
    )
    assert any("only permitted under stochastic/validation" in v for v in audit_test_tolerances(wrong_tier_se))

    # custom_tests path validation
    good_ct = _base_spec()
    good_ct["custom_tests"] = ["tests/test_extra.py"]
    assert ps.validate_physics_spec(good_ct) == []
    for bad_path in ("../escape.py", "/abs/path/test_x.py", "C:\\abs\\test_x.py", "tests/readme.md"):
        bad_ct = _base_spec()
        bad_ct["custom_tests"] = [bad_path]
        assert ps.validate_physics_spec(bad_ct), f"Unsafe custom_tests path accepted: {bad_path}"


@pytest.mark.unit
def test_p1_1_draft_2020_12_schema_all_specs_pack_starters_and_invalid_sprint2():
    schema_path = ROOT / "schemas/physics.v1.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator.check_schema(schema)
    validator = jsonschema.Draft202012Validator(schema)

    # All >= 19 repo physics.yaml files
    repo_specs = sorted(
        p for p in ROOT.rglob("physics.yaml")
        if not any(part in {".git", ".venv", "venv", "build", "dist", "_bundled"} for part in p.parts)
    )
    assert len(repo_specs) >= 19
    for yf in repo_specs:
        raw_data = yaml.safe_load(yf.read_text(encoding="utf-8"))
        errs = [e.message for e in validator.iter_errors(raw_data)]
        assert not errs, f"Draft 2020-12 schema failed on {yf.relative_to(ROOT)}: {errs}"

    # All 6 rendered domain pack starter specs
    catalog = preg.load_pack_catalog()
    assert len(catalog) == 6
    for entry in catalog:
        rendered = preg.render_pack_starter_spec(entry["slug"], name=f"starter-{entry['slug']}")
        parsed = yaml.safe_load(rendered)
        assert parsed == ps._parse_yaml_stdlib(rendered)
        errs = [e.message for e in validator.iter_errors(parsed)]
        assert not errs, f"Starter spec for {entry['slug']} failed JSON Schema: {errs}"
        assert ps.validate_physics_spec(parsed) == []
        ast.parse(ps.compile_physics_spec(parsed))

    # Reject invalid Sprint 2 fields
    base = _base_spec()
    bad_cases = [
        # z_max > 5.0
        {**copy.deepcopy(base), "invariants": [{"id": "S1", "kind": "statistical", "tier": "stochastic", "samples_expr": "s()", "expected_mean": 0.0, "z_max": 6.0}]},
        # analytical max_rel > 1e-12
        {**copy.deepcopy(base), "invariants": [{"id": "R1", "tier": "analytical", "expr": "solve(1.0)", "ref_expr": "1.0", "max_rel": 1e-5}]},
        # custom_tests traversal
        {**copy.deepcopy(base), "custom_tests": ["../outside.py"]},
        # invalid metamorphic relation
        {**copy.deepcopy(base), "invariants": [{"id": "M1", "kind": "metamorphic", "tier": "analytical", "expr_a": "solve(1.0)", "expr_b": "solve(1.0)", "relation": "bogus", "max_abs": 1e-12}]},
        # unknown tier
        {**copy.deepcopy(base), "numerics": {"tolerance_tier": "nonexistent"}},
        # unknown top-level key
        {**copy.deepcopy(base), "extra_unknown_key": True},
    ]
    for idx, bad_doc in enumerate(bad_cases):
        assert list(validator.iter_errors(bad_doc)), f"Invalid Sprint 2 schema case #{idx} unexpectedly passed"


# ---------------------------------------------------------------------------
# P1.2 — SARIF Unit & CI / Action / Pre-commit Manifest Validation
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_p1_2_sarif_converters_and_ci_action_precommit_manifests():
    # 1. SARIF 2.1.0 converters
    f_solver = sarif.findings_from_audit_solver({
        "files_checked": ["src/solver.py"],
        "violations": [
            "solver.py:12: Unseeded global RNG np.random.rand()",
            "solver.py:18: Low-precision float32 downcast",
        ],
    })
    _assert_sarif_2_1_0(sarif.build_sarif_report("audit-solver", f_solver), expect_findings=True)

    f_tol = sarif.findings_from_audit_tolerances({
        "files_checked": ["tests/test_physics.py"],
        "violations": ["test_physics.py:9 (test_a): isclose rtol=0.1 exceeds analytical ceiling 1e-12"],
    })
    _assert_sarif_2_1_0(sarif.build_sarif_report("audit-tolerances", f_tol), expect_findings=True)

    f_spec = sarif.findings_from_spec_validate("physics.yaml", ["invariants[INV-1]: max_rel=0.1 exceeds analytical-tier ceiling 1e-12"])
    _assert_sarif_2_1_0(sarif.build_sarif_report("spec-validate", f_spec), expect_findings=True)

    f_mut = sarif.findings_from_semantic_mutations("src/solver.py", {
        "status": "survived",
        "solver": "src/solver.py",
        "mutants": [
            {"id": "SM-01", "category": "sign_flip_binop", "line": 7, "description": "Flip '+' -> '-'", "verdict": "survived"},
        ],
    })
    _assert_sarif_2_1_0(sarif.build_sarif_report("mutate --semantic", f_mut), expect_findings=True)

    # 2. action.yml
    action_doc = yaml.safe_load((ROOT / "action.yml").read_text(encoding="utf-8"))
    assert action_doc["runs"]["using"] == "composite"
    expected_inputs = {
        "spec", "solver", "tests", "project", "run-canary",
        "run-semantic-mutate", "min-mutation-score", "sarif-file", "python-version",
    }
    assert expected_inputs <= set(action_doc["inputs"].keys())
    steps = action_doc["runs"]["steps"]
    assert any(str(s.get("uses", "")).startswith("actions/setup-python@v7") for s in steps)
    joined_runs = "\n".join(str(s.get("run", "")) for s in steps)
    for token in ("physgate spec-validate", "physgate verify", "physgate", "audit-solver", "--sarif-out", "--semantic"):
        assert token in joined_runs, f"action.yml missing expected command token: {token}"

    # 3. .pre-commit-hooks.yaml
    hooks = yaml.safe_load((ROOT / ".pre-commit-hooks.yaml").read_text(encoding="utf-8"))
    assert isinstance(hooks, list) and len(hooks) == 4
    by_id = {h["id"]: h for h in hooks}
    assert set(by_id.keys()) == {
        "physgate-spec-validate",
        "physgate-verify-lock",
        "physgate-audit-solver",
        "physgate-audit-tolerances",
    }
    for h in hooks:
        assert h["language"] == "python"
        assert str(h["entry"]).startswith("physgate ")
        if "files" in h:
            re.compile(h["files"])
        if "exclude" in h:
            re.compile(h["exclude"])
    assert by_id["physgate-verify-lock"]["pass_filenames"] is False

    # 4. .github/workflows/ci.yml
    ci_doc = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8"))
    matrix = ci_doc["jobs"]["validate"]["strategy"]["matrix"]
    assert set(matrix["os"]) == {"ubuntu-latest", "macos-latest", "windows-latest"}
    assert set(matrix["python-version"]) == {"3.11", "3.12", "3.13"}
    ci_runs = "\n".join(str(s.get("run", "")) for s in ci_doc["jobs"]["validate"]["steps"])
    for token in ("physgate packs", "physgate-mcp", "pytest -v tests/", "benchmark/grader.py --self-test"):
        assert token in ci_runs, f"ci.yml missing expected check: {token}"

    # 5. pyproject.toml
    if sys.version_info >= (3, 11):
        tomllib = importlib.import_module("tomllib")
        pyproj = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        assert pyproj["project"]["scripts"]["physgate"] == "physgate.cli:main"
        assert pyproj["project"]["scripts"]["physgate-mcp"] == "physgate.mcp_server:main"
        markers = pyproj["tool"]["pytest"]["ini_options"]["markers"]
        assert any(m.startswith("unit:") for m in markers)
        assert any(m.startswith("integration:") for m in markers)


# ---------------------------------------------------------------------------
# P1.3 — Packs, extends: Composition, and Semantic Mutator Unit Tests
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_p1_3_packs_catalog_extends_diamond_cycle_and_geoscience(tmp_path: pathlib.Path):
    packs_dir = preg.find_packs_dir()
    catalog = preg.load_pack_catalog()
    assert len(catalog) == 6

    # All 6 pack.yaml files have exact PyYAML == _parse_yaml_stdlib parity
    for entry in catalog:
        assert entry["uri"].startswith("physgate://") and entry["uri"].endswith("@v1")
        py_path = preg.resolve_pack_uri(entry["uri"])
        assert py_path.is_file() and py_path.is_relative_to(packs_dir)
        raw_txt = py_path.read_text(encoding="utf-8")
        assert ps._parse_yaml_stdlib(raw_txt) == yaml.safe_load(raw_txt), f"Stdlib parity mismatch on {py_path}"

    # URI security checks
    for bad_uri in ("https://example.com/p.yaml", "physgate://../evil@v1", "physgate://atmosphere/atmospheric-physics@v99", "../escape.yaml", "/abs/p.yaml", "local.txt"):
        with pytest.raises((ValueError, FileNotFoundError)):
            preg.resolve_pack_uri(bad_uri, base_dir=tmp_path)

    # Parent + child deep-merge (child overrides quantity by name & invariant by id, strips pack meta)
    comp_dir = tmp_path / "compose"
    comp_dir.mkdir()
    (comp_dir / "root.yaml").write_text(
        'pack_version: "1.0"\n'
        'uri: "physgate://test/root@v1"\n'
        'topic: "test"\n'
        'slug: "root"\n'
        'quantities:\n'
        '  - name: "shared_q"\n'
        '    units: "m"\n'
        '    bounds: {min: 0.0}\n'
        '  - name: "root_only"\n'
        '    units: "s"\n'
        'conventions:\n'
        '  coordinate_system: "root coords"\n'
        '  sign_conventions: "root signs"\n'
        'validity:\n'
        '  assumptions:\n'
        '    - "root assumption"\n'
        '  boundary_rejects:\n'
        '    - id: "VR-01"\n'
        '      call: "solve(-1.0)"\n'
        '      raises: "ValueError"\n'
        'invariants:\n'
        '  - id: "INV-01"\n'
        '    tier: "quadrature"\n'
        '    expr: "solve(2.0) - 4.0"\n'
        '    max_abs: 1.0e-6\n'
        'limits:\n'
        '  - id: "LIM-01"\n'
        '    tier: "analytical"\n'
        '    expr: "solve(0.0)"\n'
        '    max_abs: 1.0e-12\n'
        'numerics:\n'
        '  tolerance_tier: "analytical"\n'
        '  library_traps:\n'
        '    - "root trap"\n',
        encoding="utf-8",
    )
    # Diamond inheritance: left & right both extend root.yaml; child extends [left.yaml, right.yaml]
    (comp_dir / "left.yaml").write_text(
        'extends: "./root.yaml"\n'
        'validity:\n'
        '  assumptions:\n'
        '    - "left assumption"\n'
        'numerics:\n'
        '  library_traps:\n'
        '    - "left trap"\n',
        encoding="utf-8",
    )
    (comp_dir / "right.yaml").write_text(
        'extends: "./root.yaml"\n'
        'validity:\n'
        '  assumptions:\n'
        '    - "right assumption"\n'
        'invariants:\n'
        '  - id: "INV-01"\n'
        '    tier: "analytical"\n'
        '    expr: "solve(2.0) - 4.0"\n'
        '    max_abs: 1.0e-12\n',
        encoding="utf-8",
    )
    child_path = comp_dir / "child.yaml"
    child_path.write_text(
        'schema_version: "1.0"\n'
        'name: "diamond-child"\n'
        'domain: "general"\n'
        'extends: ["./left.yaml", "./right.yaml"]\n'
        'target:\n'
        '  module: "src.solver"\n'
        '  solver_file: "src/solver.py"\n'
        'quantities:\n'
        '  - name: "shared_q"\n'
        '    units: "km"\n'
        '    bounds: {strict_min: 0.0}\n',
        encoding="utf-8",
    )
    resolved = ps.load_physics_spec(child_path)
    assert ps.validate_physics_spec(resolved) == []
    for meta_k in ("pack_version", "uri", "topic", "slug"):
        assert meta_k not in resolved
    qty_by_name = {q["name"]: q for q in resolved["quantities"]}
    assert qty_by_name["shared_q"]["units"] == "km"
    assert "root_only" in qty_by_name
    assert set(resolved["validity"]["assumptions"]) == {"root assumption", "left assumption", "right assumption"}
    assert resolved["invariants"][0]["tier"] == "analytical"
    assert float(resolved["invariants"][0]["max_abs"]) == 1e-12

    # Cycle detection (A -> B -> A)
    (comp_dir / "cyc_a.yaml").write_text('extends: ["./cyc_b.yaml"]\n', encoding="utf-8")
    (comp_dir / "cyc_b.yaml").write_text('extends: ["./cyc_a.yaml"]\n', encoding="utf-8")
    with pytest.raises(ValueError, match="(?i)cycle"):
        ps.load_physics_spec(comp_dir / "cyc_a.yaml")

    # Live repo examples/geoscience-data/physics.yaml extends pack URI cleanly
    geo_spec = ps.load_physics_spec(ROOT / "examples/geoscience-data/physics.yaml")
    assert geo_spec["extends"] == ["physgate://geoscience-data/scientific-data-pipeline@v1"]
    assert ps.validate_physics_spec(geo_spec) == []
    assert len(geo_spec["numerics"]["library_traps"]) >= 4


@pytest.mark.unit
def test_p1_3_semantic_mutator_all_9_categories_skip_filters_and_priority():
    synthetic_solver = '''"""Module docstring with -1, 31, 100.0, 2 * np.pi (must NEVER mutate)."""
import logging
import numpy as np

logger = logging.getLogger(__name__)


def run_physics(x, lat_rad, field, t_c, p_hpa, day):
    """Function docstring with -5, 31, 273.15 (must NEVER mutate)."""
    logger.info("debug %s %s", 31 + 100.0, -1)
    print("trace", 2 * np.pi + 273.15)
    if x < 0.0:
        raise ValueError("invalid 31 + 100.0 value")
    arr = np.asarray(field, dtype=np.float64)
    tail = arr[-1]
    force = -x * 3.0
    total = force + tail
    omega = 2.0 * np.pi * 0.5
    weighted = np.cos(lat_rad) * arr
    month_days = 31
    in_window = day <= month_days
    out = arr.copy()
    out[0] = np.nan
    t_k = t_c + 273.15
    p_pa = p_hpa * 100.0
    counter = 0
    for idx in range(31):
        counter += 1
    return total + omega + float(np.sum(weighted)) + t_k + p_pa + (1.0 if in_window else 0.0) + counter


if __name__ == "__main__":
    val = -1.0 + 31 + 100.0
'''
    lines = synthetic_solver.splitlines()
    skip_lines = {
        i + 1
        for i, ln in enumerate(lines)
        if any(
            marker in ln
            for marker in (
                '"""Module docstring',
                '"""Function docstring',
                "logger.info(",
                'print("trace"',
                "tail = arr[-1]",
                "for idx in range(31):",
                "counter += 1",
                "val = -1.0 + 31 + 100.0",
            )
        )
    }

    mutants = mut.generate_semantic_mutants(synthetic_solver, domain="geoscience-data", max_mutants=30)
    hit_categories = {m.category for m in mutants}
    assert hit_categories == set(mut.ALL_MUTATOR_CATEGORIES), (
        f"Missing semantic mutator categories: {set(mut.ALL_MUTATOR_CATEGORIES) - hit_categories}"
    )

    orig_dump = ast.dump(ast.parse(synthetic_solver), include_attributes=False)
    for m in mutants:
        assert m.line not in skip_lines, f"Mutant {m.id} ({m.category}) leaked onto skipped line {m.line}: {lines[m.line - 1]!r}"
        parsed_mut = ast.parse(m.mutated_source)
        assert ast.dump(parsed_mut, include_attributes=False) != orig_dump

    # Domain priority order check
    top_geo = mut.generate_semantic_mutants(synthetic_solver, domain="geoscience-data", max_mutants=1)
    assert top_geo and top_geo[0].category == "calendar_off_by_one"
    top_qm = mut.generate_semantic_mutants(synthetic_solver, domain="quantum-mechanics", max_mutants=1)
    assert top_qm and top_qm[0].category == "drop_2pi_factor"


# ---------------------------------------------------------------------------
# P1.1-P1.3 — Live End-to-End Integration Tests
# ---------------------------------------------------------------------------


@pytest.mark.integration
def test_p1_1_custom_tests_atomic_lock_and_rollback(tmp_path: pathlib.Path):
    # 1. Valid custom_tests locked atomically alongside compiled tests/test_physics.py and physics.yaml
    proj_ok = tmp_path / "ct_ok"
    (proj_ok / "tests").mkdir(parents=True)
    spec = _base_spec()
    spec["custom_tests"] = ["tests/test_extra_physics.py"]
    (proj_ok / "physics.yaml").write_text(yaml.safe_dump(spec, sort_keys=False), encoding="utf-8")
    custom_p = proj_ok / "tests/test_extra_physics.py"
    custom_p.write_text(
        "# physgate-tier: analytical\n"
        "def test_extra_exact():\n"
        "    assert abs(2.0 * 2.0 - 4.0) <= 1e-12\n",
        encoding="utf-8",
    )

    r_ok = run_gate("lock", "physics.yaml", "--project", str(proj_ok))
    assert r_ok.returncode == 0, r_ok.stdout + r_ok.stderr
    d_ok = json.loads(r_ok.stdout)
    locked_rels = {e["file"] for e in d_ok["files"]}
    assert {"tests/test_physics.py", "physics.yaml", "tests/test_extra_physics.py"} <= locked_rels
    assert d_ok.get("custom_tests") == ["tests/test_extra_physics.py"]
    assert run_gate("verify", "--project", str(proj_ok)).returncode == 0

    # Tampering with locked custom test MUST be caught by physgate verify!
    custom_p.write_text(custom_p.read_text(encoding="utf-8") + "# tampered\n", encoding="utf-8")
    assert run_gate("verify", "--project", str(proj_ok)).returncode == 1

    # 2. Tolerance violation inside custom_tests MUST fail lock AND atomically roll back compiled tests/test_physics.py!
    proj_bad = tmp_path / "ct_bad"
    (proj_bad / "tests").mkdir(parents=True)
    (proj_bad / "physics.yaml").write_text(yaml.safe_dump(spec, sort_keys=False), encoding="utf-8")
    (proj_bad / "tests/test_extra_physics.py").write_text(
        "# physgate-tier: analytical\n"
        "import math\n"
        "def test_loose_custom():\n"
        "    assert math.isclose(1.0, 1.05, rel_tol=1e-1)\n",
        encoding="utf-8",
    )

    r_bad = run_gate("lock", "physics.yaml", "--project", str(proj_bad))
    assert r_bad.returncode == 1
    assert "Tolerance policy violation" in r_bad.stdout
    assert not (proj_bad / "tests/test_physics.py").exists(), "Failed lock did not roll back compiled tests/test_physics.py"


@pytest.mark.integration
def test_p1_2_mcp_server_live_stdio_both_framings_all_8_tools_and_security(tmp_path: pathlib.Path):
    # Prepare a compact isolated project for fast, deterministic execution of all 8 MCP tools
    proj = tmp_path / "mcp_proj"
    (proj / "src").mkdir(parents=True)
    (proj / "src/__init__.py").write_text("", encoding="utf-8")
    (proj / "src/solver.py").write_text(
        "def solve(x: float) -> float:\n"
        "    if x < 0.0:\n"
        "        raise ValueError('x must be non-negative')\n"
        "    return x * x\n",
        encoding="utf-8",
    )
    (proj / "src/bad_solver.py").write_text(
        "import numpy as np\n"
        "def noisy(n: int):\n"
        "    return np.random.rand(n).astype(np.float32)\n",
        encoding="utf-8",
    )
    (proj / "physics.yaml").write_text(yaml.safe_dump(_base_spec(), sort_keys=False), encoding="utf-8")
    (tmp_path / "outside.yaml").write_text("schema_version: '1.0'\n", encoding="utf-8")

    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
    src_str = str(ROOT / "src")
    env["PYTHONPATH"] = src_str if not env.get("PYTHONPATH") else f"{src_str}{os.pathsep}{env['PYTHONPATH']}"

    # 1. Newline-delimited JSON stdio session exercising initialize, notification, ping, tools/list, all 8 tools, and traversal guard
    jsonl_requests = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05"}},
        {"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}},
        {"jsonrpc": "2.0", "id": 2, "method": "ping", "params": {}},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/list", "params": {}},
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "physgate_packs", "arguments": {}}},
        {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "physgate_spec_validate", "arguments": {"project": str(proj)}}},
        {"jsonrpc": "2.0", "id": 6, "method": "tools/call", "params": {"name": "physgate_status", "arguments": {"project": str(proj)}}},
        {"jsonrpc": "2.0", "id": 7, "method": "tools/call", "params": {"name": "physgate_lock", "arguments": {"project": str(proj), "baseline": True}}},
        {"jsonrpc": "2.0", "id": 8, "method": "tools/call", "params": {"name": "physgate_audit_tolerances", "arguments": {"project": str(proj)}}},
        {"jsonrpc": "2.0", "id": 9, "method": "tools/call", "params": {"name": "physgate_audit_solver", "arguments": {"project": str(proj), "solver": "src/solver.py"}}},
        {"jsonrpc": "2.0", "id": 10, "method": "tools/call", "params": {"name": "physgate_audit_solver", "arguments": {"project": str(proj), "solver": "src/bad_solver.py"}}},
        {"jsonrpc": "2.0", "id": 11, "method": "tools/call", "params": {"name": "physgate_test_canary", "arguments": {"project": str(proj), "solver": "src/solver.py"}}},
        {"jsonrpc": "2.0", "id": 12, "method": "tools/call", "params": {"name": "physgate_semantic_mutate", "arguments": {"project": str(proj), "solver": "src/solver.py", "max_mutants": 3, "min_score": 0.5}}},
        {"jsonrpc": "2.0", "id": 13, "method": "tools/call", "params": {"name": "physgate_spec_validate", "arguments": {"project": str(proj), "spec_path": "../outside.yaml"}}},
    ]
    jsonl_input = "\n".join(json.dumps(r) for r in jsonl_requests) + "\n"
    proc_j = subprocess.run(
        [sys.executable, "-B", "-m", "physgate", "mcp"],
        input=jsonl_input.encode("utf-8"),
        env=env,
        capture_output=True,
        timeout=90,
    )
    assert proc_j.returncode == 0, proc_j.stderr.decode("utf-8", errors="replace")
    raw_lines = [ln for ln in proc_j.stdout.decode("utf-8").splitlines() if ln.strip()]
    # 13 requests with id + 1 notification (must NOT produce a response) == 13 response lines
    assert len(raw_lines) == 13, f"Expected 13 JSON-RPC responses, got {len(raw_lines)}: {raw_lines}"
    by_id = {resp["id"]: resp for resp in (json.loads(ln) for ln in raw_lines)}

    assert by_id[1]["result"]["protocolVersion"] == "2024-11-05"
    assert by_id[1]["result"]["serverInfo"]["name"] == "physgate"
    assert by_id[2]["result"] == {}

    tool_names = {t["name"] for t in by_id[3]["result"]["tools"]}
    expected_tools = {
        "physgate_spec_validate",
        "physgate_lock",
        "physgate_test_canary",
        "physgate_audit_solver",
        "physgate_audit_tolerances",
        "physgate_semantic_mutate",
        "physgate_status",
        "physgate_packs",
    }
    assert tool_names == expected_tools

    assert by_id[4]["result"]["isError"] is False
    assert by_id[4]["result"]["structuredContent"]["count"] == 6
    assert by_id[5]["result"]["structuredContent"]["status"] == "ok"
    assert "project" in by_id[6]["result"]["structuredContent"]
    assert by_id[7]["result"]["structuredContent"]["status"] == "locked"
    assert by_id[8]["result"]["structuredContent"]["status"] == "ok"
    assert by_id[9]["result"]["structuredContent"]["status"] == "ok"
    assert by_id[10]["result"]["structuredContent"]["status"] == "violation"
    assert by_id[11]["result"]["structuredContent"]["status"] == "ok"
    assert by_id[11]["result"]["structuredContent"]["canary"] == "killed"
    mut_sc = by_id[12]["result"]["structuredContent"]
    assert mut_sc["total"] >= 1 and mut_sc["mutation_score"] >= 0.5 and mut_sc["passed"] is True
    # Path traversal rejected safely with isError: True
    assert by_id[13]["result"]["isError"] is True
    assert by_id[13]["result"]["structuredContent"]["status"] == "error"

    # 2. LSP Content-Length framing session (binary-safe across Windows/macOS/Linux)
    lsp_payload = b"".join(
        _encode_lsp_frame(req)
        for req in (
            {"jsonrpc": "2.0", "id": 101, "method": "initialize", "params": {"protocolVersion": "2025-03-26"}},
            {"jsonrpc": "2.0", "id": 102, "method": "ping", "params": {}},
            {"jsonrpc": "2.0", "id": 103, "method": "tools/list", "params": {}},
            {"jsonrpc": "2.0", "id": 104, "method": "tools/call", "params": {"name": "physgate_packs", "arguments": {"topic": "atmosphere"}}},
        )
    )
    proc_l = subprocess.run(
        [sys.executable, "-B", "-m", "physgate", "mcp"],
        input=lsp_payload,
        env=env,
        capture_output=True,
        timeout=60,
    )
    assert proc_l.returncode == 0, proc_l.stderr.decode("utf-8", errors="replace")
    assert proc_l.stdout.startswith(b"Content-Length: ")
    lsp_resps = {r["id"]: r for r in _decode_lsp_frames(proc_l.stdout)}
    assert lsp_resps[101]["result"]["protocolVersion"] == "2025-03-26"
    assert lsp_resps[102]["result"] == {}
    assert len(lsp_resps[103]["result"]["tools"]) == 8
    assert lsp_resps[104]["result"]["structuredContent"]["count"] == 1


@pytest.mark.integration
def test_p1_2_sarif_cli_output_across_all_4_commands(tmp_path: pathlib.Path):
    proj = tmp_path / "sarif_proj"
    (proj / "src").mkdir(parents=True)
    (proj / "tests").mkdir(parents=True)
    (proj / "src/__init__.py").write_text("", encoding="utf-8")

    # 1. audit-solver (--format sarif + --sarif-out)
    (proj / "src/bad_solver.py").write_text(
        "import numpy as np\n"
        "def compute(x):\n"
        "    return np.asarray(x, dtype=np.float32) + np.random.rand()\n",
        encoding="utf-8",
    )
    sarif_solver = tmp_path / "solver.sarif.json"
    r_sv = run_gate(
        "audit-solver", "src/bad_solver.py", "--format", "sarif",
        "--sarif-out", str(sarif_solver), "--project", str(proj),
    )
    assert r_sv.returncode == 1
    doc_sv = json.loads(r_sv.stdout)
    _assert_sarif_2_1_0(doc_sv, expect_findings=True)
    assert json.loads(sarif_solver.read_text(encoding="utf-8")) == doc_sv

    # 2. audit-tolerances (--format sarif + --sarif-out)
    (proj / "tests/test_loose.py").write_text(
        "# physgate-tier: analytical\n"
        "import math\n"
        "def test_bad():\n"
        "    assert math.isclose(1.0, 1.05, rel_tol=0.1)\n",
        encoding="utf-8",
    )
    sarif_tol = tmp_path / "tol.sarif.json"
    r_tl = run_gate(
        "audit-tolerances", "tests/test_loose.py", "--format", "sarif",
        "--sarif-out", str(sarif_tol), "--project", str(proj),
    )
    assert r_tl.returncode == 1
    doc_tl = json.loads(r_tl.stdout)
    _assert_sarif_2_1_0(doc_tl, expect_findings=True)
    assert json.loads(sarif_tol.read_text(encoding="utf-8")) == doc_tl

    # 3. spec-validate (--format sarif + --sarif-out)
    bad_spec = _base_spec()
    bad_spec["invariants"][0]["max_abs"] = 0.5  # violates analytical 1e-12 ceiling
    (proj / "physics.yaml").write_text(yaml.safe_dump(bad_spec, sort_keys=False), encoding="utf-8")
    sarif_spec = tmp_path / "spec.sarif.json"
    r_sp = run_gate(
        "spec-validate", "physics.yaml", "--format", "sarif",
        "--sarif-out", str(sarif_spec), "--project", str(proj),
    )
    assert r_sp.returncode == 1
    doc_sp = json.loads(r_sp.stdout)
    _assert_sarif_2_1_0(doc_sp, expect_findings=True)
    assert json.loads(sarif_spec.read_text(encoding="utf-8")) == doc_sp

    # 4. mutate --semantic (--format sarif + --sarif-out) with deterministic surviving mutant
    (proj / "src/weak_solver.py").write_text(
        "def calc(x: float) -> float:\n"
        "    if x < 0.0:\n"
        "        raise ValueError('negative')\n"
        "    return x + 100.0\n",
        encoding="utf-8",
    )
    (proj / "tests/test_weak.py").write_text(
        "# physgate-tier: analytical\n"
        "from src.weak_solver import calc\n"
        "def test_only_positive():\n"
        "    assert abs(calc(2.0) - 102.0) <= 1e-12\n",
        encoding="utf-8",
    )
    sarif_mut = tmp_path / "mut.sarif.json"
    r_mt = run_gate(
        "mutate", "--semantic", "src/weak_solver.py",
        "--tests", "tests/test_weak.py", "--domain", "general",
        "--max-mutants", "4", "--min-score", "1.0",
        "--format", "sarif", "--sarif-out", str(sarif_mut),
        "--project", str(proj),
    )
    assert r_mt.returncode == 1, r_mt.stdout + r_mt.stderr
    doc_mt = json.loads(r_mt.stdout)
    _assert_sarif_2_1_0(doc_mt, expect_findings=True)
    assert json.loads(sarif_mut.read_text(encoding="utf-8")) == doc_mt
    assert any(r["ruleId"].startswith("PHYSGATE/MUTANT-") for r in doc_mt["runs"][0]["results"])


@pytest.mark.integration
def test_p1_3_packs_stdlib_subprocess_spec_init_and_live_semantic_mutate(tmp_path: pathlib.Path):
    # 1. Pure-stdlib subprocess (PyYAML hard-blocked via sys.modules['yaml'] = None) parses all 6 pack.yaml
    probe = (
        "import pathlib, sys\n"
        "sys.modules['yaml'] = None\n"
        f"sys.path.insert(0, {str(ROOT / 'skills/physgate-build/scripts')!r})\n"
        "import pack_registry as preg\n"
        "import physics_spec as ps\n"
        "cat = preg.load_pack_catalog()\n"
        "assert len(cat) == 6\n"
        "for e in cat:\n"
        "    p = preg.resolve_pack_uri(e['uri'])\n"
        "    d = ps.load_physics_spec(p)\n"
        "    assert d['uri'] == e['uri']\n"
        "    rendered = preg.render_pack_starter_spec(e['slug'])\n"
        "    parsed = ps._parse_yaml_stdlib(rendered)\n"
        "    assert ps.validate_physics_spec(parsed) == []\n"
        "print(len(cat))\n"
    )
    r_std = subprocess.run(
        [sys.executable, "-B", "-c", probe],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert r_std.returncode == 0, r_std.stdout + r_std.stderr
    assert r_std.stdout.strip() == "6"

    # 2. Live CLI `packs` + `spec-init --pack` across all 6 slugs + a physgate:// URI -> valid Draft 2020-12 & spec-validate
    r_pk = run_gate("packs")
    assert r_pk.returncode == 0, r_pk.stdout
    bundled_packs = [p for p in json.loads(r_pk.stdout)["packs"] if p["tier"] == "bundled"]
    assert len(bundled_packs) == 6
    assert all(str(p.get("uri", "")).startswith("physgate://") and p.get("pack_yaml") for p in bundled_packs)

    schema = json.loads((ROOT / "schemas/physics.v1.schema.json").read_text(encoding="utf-8"))
    validator = jsonschema.Draft202012Validator(schema)

    refs = [p["slug"] for p in bundled_packs] + ["physgate://geoscience-data/scientific-data-pipeline@v1"]
    for idx, ref in enumerate(refs):
        out_name = f"pack_{idx}.yaml"
        r_si = run_gate("spec-init", out_name, "--pack", ref, "--project", str(tmp_path))
        assert r_si.returncode == 0, r_si.stdout + r_si.stderr
        r_sv = run_gate("spec-validate", out_name, "--project", str(tmp_path))
        assert r_sv.returncode == 0, f"spec-validate failed for --pack {ref}: {r_sv.stdout}"
        data = yaml.safe_load((tmp_path / out_name).read_text(encoding="utf-8"))
        assert not list(validator.iter_errors(data)), f"JSON Schema failed for --pack {ref}"

    # 3. Live `physgate mutate --semantic` on examples/geoscience-data + --min-score pass/fail exit codes
    geo_dir = ROOT / "examples/geoscience-data"
    r_geo_pass = run_gate(
        "mutate", "--semantic", "src/climate_metrics.py",
        "--max-mutants", "4", "--min-score", "0.25",
        "--project", str(geo_dir),
    )
    assert r_geo_pass.returncode == 0, r_geo_pass.stdout + r_geo_pass.stderr
    d_geo = json.loads(r_geo_pass.stdout)
    assert d_geo["domain"] == "geoscience-data"
    assert d_geo["total"] == 4 and d_geo["killed"] >= 1
    assert d_geo["passed"] is True and d_geo["mutation_score"] >= 0.25

    # Verify strict --min-score fail exit code (1) deterministically
    fail_proj = tmp_path / "mut_fail"
    (fail_proj / "src").mkdir(parents=True)
    (fail_proj / "tests").mkdir(parents=True)
    (fail_proj / "src/__init__.py").write_text("", encoding="utf-8")
    (fail_proj / "src/s.py").write_text(
        "def f(x: float) -> float:\n"
        "    if x < 0.0:\n"
        "        raise ValueError('neg')\n"
        "    return x + 100.0\n",
        encoding="utf-8",
    )
    (fail_proj / "tests/test_physics.py").write_text(
        "# physgate-tier: analytical\n"
        "from src.s import f\n"
        "def test_pos():\n"
        "    assert abs(f(1.0) - 101.0) <= 1e-12\n",
        encoding="utf-8",
    )
    r_fail_score = run_gate(
        "mutate", "--semantic", "src/s.py", "--tests", "tests/test_physics.py",
        "--max-mutants", "4", "--min-score", "1.0", "--project", str(fail_proj),
    )
    assert r_fail_score.returncode == 1
    d_fail = json.loads(r_fail_score.stdout)
    assert d_fail["survived"] >= 1 and d_fail["passed"] is False and d_fail["mutation_score"] < 1.0
