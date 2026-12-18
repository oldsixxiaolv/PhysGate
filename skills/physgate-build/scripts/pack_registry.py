"""PhysGate domain-pack registry: catalog loading, `physgate://` URI resolution, and starter spec rendering."""

from __future__ import annotations

import json
import keyword
import pathlib
import re
import sys
from typing import Any

_SCRIPTS_DIR = str(pathlib.Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from physics_spec import SCHEMA_HEADER_LINE, load_physics_spec

_URI_PREFIX = "physgate://"
_SEG_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
_VER_RE = re.compile(r"^v[0-9]+$")
_REQUIRED_CATALOG_KEYS = (
    "uri",
    "topic",
    "slug",
    "version",
    "title",
    "domain",
    "pack_md",
    "pack_yaml",
    "keywords",
    "semantic_mutators",
)


def find_packs_dir() -> pathlib.Path:
    """Resolve `skills/physgate-packs` from either a repo checkout or installed wheel (`physgate/_bundled/skills`)."""
    here = pathlib.Path(__file__).resolve()
    candidates: list[pathlib.Path] = []
    if len(here.parents) > 2:
        candidates.append(here.parents[2] / "physgate-packs")
    if len(here.parents) > 3:
        candidates.append(here.parents[3] / "skills" / "physgate-packs")
    for cand in candidates:
        if (cand / "catalog.json").is_file() or (cand / "domain-packs").is_dir():
            return cand.resolve()
    try:
        from physgate import find_bundled_root  # noqa: PLC0415

        bundled = find_bundled_root() / "skills" / "physgate-packs"
        if (bundled / "catalog.json").is_file() or (bundled / "domain-packs").is_dir():
            return bundled.resolve()
    except Exception:
        pass
    raise FileNotFoundError(
        "Unable to locate PhysGate domain packs directory (`skills/physgate-packs`) "
        "in either source checkout or installed wheel `_bundled/` layout."
    )


def _safe_catalog_rel_file(packs_dir: pathlib.Path, rel_str: str, label: str) -> pathlib.Path:
    if not isinstance(rel_str, str) or not rel_str.strip():
        raise ValueError(f"Catalog entry has empty {label} path")
    rel = pathlib.Path(rel_str)
    if rel.is_absolute() or ".." in rel.parts:
        raise ValueError(f"Catalog entry has unsafe {label} path: {rel_str!r}")
    cur = packs_dir
    for part in rel.parts:
        cur = cur / part
        if cur.is_symlink():
            raise ValueError(f"Catalog entry {label} must not traverse symlinks: {rel_str!r}")
    resolved = cur.resolve()
    if not resolved.is_relative_to(packs_dir):
        raise ValueError(f"Catalog entry {label} escapes packs root: {rel_str!r}")
    if not resolved.is_file():
        raise FileNotFoundError(f"Catalog entry {label} does not exist: {resolved}")
    return resolved


def load_pack_catalog() -> list[dict[str, Any]]:
    """Load `skills/physgate-packs/catalog.json` and verify every indexed `pack.md` and `pack.yaml` exists."""
    packs_dir = find_packs_dir()
    catalog_path = packs_dir / "catalog.json"
    if not catalog_path.is_file():
        raise FileNotFoundError(f"Missing PhysGate pack catalog: {catalog_path}")
    raw = json.loads(catalog_path.read_text(encoding="utf-8"))
    if isinstance(raw, dict):
        entries = raw.get("packs")
    elif isinstance(raw, list):
        entries = raw
    else:
        entries = None
    if not isinstance(entries, list) or not entries:
        raise ValueError(f"Malformed PhysGate pack catalog (expected non-empty packs list): {catalog_path}")

    verified: list[dict[str, Any]] = []
    seen_uris: set[str] = set()
    for idx, entry in enumerate(entries):
        if not isinstance(entry, dict):
            raise ValueError(f"Catalog entry [{idx}] must be a JSON object")
        missing = [k for k in _REQUIRED_CATALOG_KEYS if k not in entry]
        if missing:
            raise ValueError(f"Catalog entry [{idx}] missing required key(s): {missing}")
        uri = str(entry["uri"]).strip()
        if uri in seen_uris:
            raise ValueError(f"Duplicate pack URI in catalog.json: {uri!r}")
        seen_uris.add(uri)
        _safe_catalog_rel_file(packs_dir, str(entry["pack_md"]), f"packs[{idx}].pack_md")
        _safe_catalog_rel_file(packs_dir, str(entry["pack_yaml"]), f"packs[{idx}].pack_yaml")
        if not isinstance(entry["keywords"], list) or not isinstance(entry["semantic_mutators"], list):
            raise ValueError(f"Catalog entry [{idx}] keywords and semantic_mutators must be lists")
        verified.append(dict(entry))
    return verified


def _resolve_local_pack_path(raw_uri: str, base_dir: pathlib.Path | None) -> pathlib.Path:
    if "\\" in raw_uri:
        raise ValueError(f"Backslashes are not allowed in pack path: {raw_uri!r}")
    rel = pathlib.Path(raw_uri)
    if rel.is_absolute():
        raise ValueError(f"Local pack path must be relative to base_dir (got absolute path): {raw_uri!r}")
    if rel.suffix.lower() not in (".yaml", ".yml"):
        raise ValueError(f"Local pack path must end with .yaml or .yml: {raw_uri!r}")
    root = (base_dir if base_dir is not None else pathlib.Path.cwd()).resolve()

    cur = root
    for part in rel.parts:
        if part in ("", "."):
            continue
        if part == "..":
            cur = cur.parent
            if not cur.is_relative_to(root):
                raise ValueError(f"Local pack path escapes base_dir via traversal: {raw_uri!r}")
            continue
        cur = cur / part
        if cur.is_symlink():
            raise ValueError(f"Refusing symlink in local pack path: {raw_uri!r}")

    resolved = cur.resolve()
    if not resolved.is_relative_to(root):
        raise ValueError(f"Local pack path escapes base_dir: {raw_uri!r}")
    if not resolved.is_file():
        raise FileNotFoundError(f"Local pack file not found: {resolved}")
    return resolved


def resolve_pack_uri(uri: str, base_dir: pathlib.Path | None = None) -> pathlib.Path:
    """Resolve a `physgate://<topic>/<slug>[@v1]` URI or safe local relative `.yaml`/`.yml` path to its file path."""
    if not isinstance(uri, str) or not uri.strip():
        raise ValueError("Pack URI must be a non-empty string")
    cleaned = uri.strip()
    if any(ch in cleaned for ch in ("\x00", "\n", "\r")):
        raise ValueError(f"Control characters are not allowed in pack URI: {uri!r}")

    if cleaned.startswith(_URI_PREFIX):
        body = cleaned[len(_URI_PREFIX) :]
        if not body or "\\" in body or ".." in body or body.startswith("/") or body.endswith("/"):
            raise ValueError(f"Invalid PhysGate pack URI syntax: {uri!r}")
        if body.count("@") > 1:
            raise ValueError(f"Invalid PhysGate pack URI version specifier: {uri!r}")
        if "@" in body:
            path_part, ver = body.split("@", 1)
            if not _VER_RE.match(ver):
                raise ValueError(f"Invalid PhysGate pack version '{ver}' in URI: {uri!r}")
        else:
            path_part, ver = body, None

        segments = path_part.split("/")
        if len(segments) != 2 or not all(_SEG_RE.match(seg) for seg in segments):
            raise ValueError(f"PhysGate pack URI must have form 'physgate://<topic>/<slug>[@v1]': {uri!r}")
        topic, slug = segments

        packs_dir = find_packs_dir()
        catalog = load_pack_catalog()
        matched: dict[str, Any] | None = None
        for entry in catalog:
            if entry["topic"] == topic and entry["slug"] == slug:
                if ver is not None and entry["version"] != ver:
                    raise FileNotFoundError(
                        f"Unknown version '{ver}' for pack physgate://{topic}/{slug} "
                        f"(available: {entry['version']})"
                    )
                matched = entry
                break
        if matched is None:
            raise FileNotFoundError(f"Unknown PhysGate domain pack URI: {uri!r}")
        return _safe_catalog_rel_file(packs_dir, str(matched["pack_yaml"]), f"uri={uri}")

    if "://" in cleaned:
        raise ValueError(
            f"Unsupported pack URI scheme (only 'physgate://' or local relative .yaml/.yml paths are allowed): {uri!r}"
        )

    return _resolve_local_pack_path(cleaned, base_dir=base_dir)


def _match_catalog_entry(pack_ref: str) -> dict[str, Any]:
    if not isinstance(pack_ref, str) or not pack_ref.strip():
        raise ValueError("pack_ref must be a non-empty pack slug, topic, topic/slug, or physgate:// URI")
    ref = pack_ref.strip()
    catalog = load_pack_catalog()

    if ref.startswith(_URI_PREFIX):
        # Validate URI strictly first (catches bad versions/traversal)
        resolve_pack_uri(ref)
        body = ref[len(_URI_PREFIX) :].split("@", 1)[0]
        topic, slug = body.split("/", 1)
        for entry in catalog:
            if entry["topic"] == topic and entry["slug"] == slug:
                return entry
        raise FileNotFoundError(f"Unknown PhysGate domain pack URI: {pack_ref!r}")

    low = ref.lower()
    if "/" in low:
        parts = low.split("/")
        if len(parts) == 2:
            t_ref, s_ref = parts
            for entry in catalog:
                if entry["topic"].lower() == t_ref and entry["slug"].lower() == s_ref:
                    return entry
        raise FileNotFoundError(f"Unknown PhysGate domain pack reference: {pack_ref!r}")

    for entry in catalog:
        if entry["slug"].lower() == low or entry["topic"].lower() == low or entry["domain"].lower() == low:
            return entry
    available = [f"{e['topic']}/{e['slug']}" for e in catalog]
    raise FileNotFoundError(f"Unknown PhysGate domain pack {pack_ref!r} (available: {', '.join(available)})")


def _safe_module_stem(name: str) -> str:
    stem = re.sub(r"[^a-zA-Z0-9_]+", "_", name.strip().lower()).strip("_")
    if not stem or stem[0].isdigit() or keyword.iskeyword(stem):
        return "solver"
    return stem


def _q(val: Any) -> str:
    return json.dumps(str(val), ensure_ascii=False)


def _fmt_num(val: int | float) -> str:
    if isinstance(val, bool) or isinstance(val, int):
        return str(val)
    s = repr(float(val))
    if ("e" in s or "E" in s) and "." not in s.split("e", 1)[0].split("E", 1)[0]:
        mant, exp = re.split(r"[eE]", s, maxsplit=1)
        return f"{mant}.0e{exp}"
    return s


def _format_bounds(bounds: dict[str, Any]) -> str:
    parts = [f"{k}: {_fmt_num(v)}" for k, v in bounds.items()]
    return "{" + ", ".join(parts) + "}"


_STARTER_CHECKS: dict[str, dict[str, Any]] = {
    "atmospheric-physics": {
        "formal_order": 2,
        "boundary_rejects": [
            {
                "id": "VR-01",
                "description": "Non-positive atmospheric temperature T <= 0 K must raise ValueError",
                "call": "compute_column_state(temperature_k=0.0, pressure_pa=101325.0, mixing_ratio=0.0)",
                "raises": "ValueError",
            }
        ],
        "invariants": [
            {
                "id": "INV-01",
                "kind": "conservation",
                "description": "Isothermal hydrostatic column energy ratio PE / IE equals Rd / cv",
                "tier": "quadrature",
                "setup": "pe, ie = compute_column_energies(temperature_k=288.15, pressure_pa=101325.0)",
                "expr": "(pe / ie) - (287.05 / 717.6)",
                "max_abs": 1.0e-6,
            }
        ],
        "limits": [
            {
                "id": "LIM-01",
                "kind": "analytical_limit",
                "description": "Bone-dry limit (mixing_ratio == 0) yields virtual temperature Tv == T",
                "tier": "analytical",
                "expr": "virtual_temperature(temperature_k=300.0, mixing_ratio=0.0) - 300.0",
                "max_abs": 1.0e-12,
            }
        ],
    },
    "scientific-data-pipeline": {
        "formal_order": 2,
        "boundary_rejects": [
            {
                "id": "VR-01",
                "description": "Truncated 30-day July slice (day <= 30 bug) must raise ValueError",
                "call": "monthly_precip_summary(np.full(30, 5.0), np.arange(1, 31), month_days=31)",
                "raises": "ValueError",
            }
        ],
        "invariants": [
            {
                "id": "INV-01",
                "kind": "data_contract",
                "description": "Full July 1-31 summary retains July 31 peak and masks _FillValue (-9999) without zero-fill",
                "tier": "analytical",
                "setup": "p = np.concatenate([np.full(29, 5.0), np.array([-9999.0, 200.0])]); out = monthly_precip_summary(p, np.arange(1, 32), month_days=31)",
                "expr": "abs(out['total_mm'] - 345.0) + abs(out['valid_days'] - 30.0)",
                "max_abs": 1.0e-12,
            }
        ],
        "limits": [
            {
                "id": "LIM-01",
                "kind": "analytical_limit",
                "description": "Uniform constant field 12.5 across all latitudes yields exact area-weighted mean 12.5",
                "tier": "analytical",
                "expr": "area_weighted_mean(np.full((6, 8), 12.5), np.linspace(-90.0, 90.0, 7), np.linspace(0.0, 360.0, 9)) - 12.5",
                "max_abs": 1.0e-12,
            }
        ],
    },
    "pde-verification": {
        "formal_order": 2,
        "boundary_rejects": [
            {
                "id": "VR-01",
                "description": "Negative diffusivity D < 0 must raise ValueError",
                "call": "solve_pde_1d(n_grid=33, diffusivity=-0.1, t_final=0.1, n_steps=10)",
                "raises": "ValueError",
            }
        ],
        "invariants": [
            {
                "id": "INV-01",
                "kind": "convergence",
                "description": "3-grid MMS refinement confirms 2nd-order spatial accuracy and bounded Roache GCI",
                "tier": "pde",
                "grids": [17, 33, 65],
                "expected_order": 2.0,
                "order_tol": 0.15,
                "error_expr": "mms_l2_error(n)",
                "max_fine_err": 1.0e-3,
            }
        ],
        "limits": [
            {
                "id": "LIM-01",
                "kind": "analytical_limit",
                "description": "Zero initial condition with homogeneous boundaries stays identically zero",
                "tier": "analytical",
                "expr": "float(np.max(np.abs(solve_pde_1d(n_grid=33, diffusivity=0.25, t_final=0.1, n_steps=10))))",
                "max_abs": 1.0e-12,
            }
        ],
    },
    "quantum-mechanics": {
        "formal_order": 2,
        "boundary_rejects": [
            {
                "id": "VR-01",
                "description": "Degenerate spatial interval x_max <= x_min must raise ValueError",
                "call": "build_hamiltonian_1d(x_min=0.0, x_max=0.0, n_nodes=33)",
                "raises": "ValueError",
            }
        ],
        "invariants": [
            {
                "id": "INV-01",
                "kind": "conservation",
                "description": "Unitary time propagation conserves continuum probability norm sum(|psi|^2)*dx == 1",
                "tier": "analytical",
                "setup": "psi_t, dx = propagate_tdse_1d(n_nodes=65, dt=0.01, n_steps=100)",
                "expr": "float(np.sum(np.abs(psi_t) ** 2) * dx) - 1.0",
                "max_abs": 1.0e-12,
            }
        ],
        "limits": [
            {
                "id": "LIM-01",
                "kind": "analytical_limit",
                "description": "Zero-step propagation returns the initial wavefunction identically",
                "tier": "analytical",
                "setup": "psi0, psi_same = propagate_zero_step_1d(n_nodes=65)",
                "expr": "float(np.max(np.abs(psi_same - psi0)))",
                "max_abs": 1.0e-12,
            }
        ],
    },
    "symplectic-dynamics": {
        "formal_order": 2,
        "boundary_rejects": [
            {
                "id": "VR-01",
                "description": "Zero timestep dt == 0 must raise ValueError",
                "call": "integrate_hamiltonian(q0=np.array([1.0, 0.0]), p0=np.array([0.0, 1.0]), dt=0.0, n_steps=10)",
                "raises": "ValueError",
            }
        ],
        "invariants": [
            {
                "id": "INV-01",
                "kind": "conservation",
                "description": "Central-force Velocity-Verlet conserves angular momentum L_z to machine precision",
                "tier": "analytical",
                "setup": "q, p, e_hist, lz_hist = integrate_hamiltonian(q0=np.array([0.5, 0.0]), p0=np.array([0.0, 1.8]), dt=0.01, n_steps=500)",
                "expr": "float(np.max(np.abs(lz_hist - lz_hist[0])))",
                "max_abs": 1.0e-12,
            }
        ],
        "limits": [
            {
                "id": "LIM-01",
                "kind": "analytical_limit",
                "description": "Unit circular orbit preserves orbital radius |q| == 1 over one full period",
                "tier": "quadrature",
                "setup": "q, p, e_hist, lz_hist = integrate_hamiltonian(q0=np.array([1.0, 0.0]), p0=np.array([0.0, 1.0]), dt=2.0 * math.pi / 2000.0, n_steps=2000)",
                "expr": "float(np.linalg.norm(q)) - 1.0",
                "max_abs": 1.0e-6,
            }
        ],
    },
    "equation-xray": {
        "formal_order": 1,
        "boundary_rejects": [
            {
                "id": "VR-01",
                "description": "Non-finite NaN state input must raise ValueError",
                "call": "evaluate_model(float('nan'))",
                "raises": "ValueError",
            }
        ],
        "invariants": [
            {
                "id": "INV-01",
                "kind": "consistency",
                "description": "Deterministic executable evaluation reproduces identical output across repeated calls",
                "tier": "analytical",
                "expr": "abs(float(evaluate_model(1.0)) - float(evaluate_model(1.0)))",
                "max_abs": 1.0e-12,
            }
        ],
        "limits": [
            {
                "id": "LIM-01",
                "kind": "analytical_limit",
                "description": "Zero-state input satisfies exact trivial equilibrium limit",
                "tier": "analytical",
                "expr": "float(evaluate_model(0.0))",
                "max_abs": 1.0e-12,
            }
        ],
    },
}


def render_pack_starter_spec(pack_ref: str, name: str = "my-physics-task") -> str:
    """Render a complete, schema-valid starter `physics.yaml` seeded from the specified domain pack's `pack.yaml`."""
    entry = _match_catalog_entry(pack_ref)
    packs_dir = find_packs_dir()
    pack_yaml_path = _safe_catalog_rel_file(packs_dir, str(entry["pack_yaml"]), "pack_yaml")
    pack_data = load_physics_spec(pack_yaml_path)

    clean_name = (name or "my-physics-task").strip() or "my-physics-task"
    mod_stem = _safe_module_stem(clean_name)
    domain = str(pack_data.get("domain") or entry["domain"])
    uri = str(pack_data.get("uri") or entry["uri"])
    slug = str(pack_data.get("slug") or entry["slug"])
    starter = _STARTER_CHECKS.get(slug, _STARTER_CHECKS["equation-xray"])

    lines: list[str] = [
        SCHEMA_HEADER_LINE,
        'schema_version: "1.0"',
        f"name: {_q(clean_name)}",
        f"domain: {_q(domain)}",
        f"extends: [{_q(uri)}]",
        "target:",
        f"  module: {_q(f'src.{mod_stem}')}",
        f"  solver_file: {_q(f'src/{mod_stem}.py')}",
        "",
        "# 1. Physical Quantities (seeded from domain pack)",
        "quantities:",
    ]
    for qty in pack_data.get("quantities") or []:
        lines.append(f"  - name: {_q(qty['name'])}")
        lines.append(f"    units: {_q(qty['units'])}")
        if isinstance(qty.get("bounds"), dict) and qty["bounds"]:
            lines.append(f"    bounds: {_format_bounds(qty['bounds'])}")
        if "finite" in qty:
            lines.append(f"    finite: {'true' if qty['finite'] else 'false'}")

    lines.extend(["", "# 2. Coordinates & Sign Conventions (seeded from domain pack)", "conventions:"])
    conventions = pack_data.get("conventions") or {}
    for key in (
        "coordinate_system",
        "sign_conventions",
        "integration_direction",
        "missing_value_policy",
        "boundary_conditions",
        "calendar",
        "units_system",
    ):
        if key in conventions and str(conventions[key]).strip():
            lines.append(f"  {key}: {_q(conventions[key])}")

    lines.extend(["", "# 3. Validity Domain & Out-of-Domain Rejections", "validity:"])
    assumptions = (pack_data.get("validity") or {}).get("assumptions") or []
    if assumptions:
        lines.append("  assumptions:")
        for item in assumptions:
            lines.append(f"    - {_q(item)}")
    lines.append("  boundary_rejects:")
    for br in starter["boundary_rejects"]:
        lines.append(f"    - id: {_q(br['id'])}")
        lines.append(f"      description: {_q(br['description'])}")
        lines.append(f"      call: {_q(br['call'])}")
        lines.append(f"      raises: {_q(br['raises'])}")

    def _emit_checks(section: str, comment: str, items: list[dict[str, Any]]) -> None:
        lines.extend(["", comment, f"{section}:"])
        for chk in items:
            lines.append(f"  - id: {_q(chk['id'])}")
            if chk.get("kind"):
                lines.append(f"    kind: {_q(chk['kind'])}")
            if chk.get("description"):
                lines.append(f"    description: {_q(chk['description'])}")
            if chk.get("tier"):
                lines.append(f"    tier: {_q(chk['tier'])}")
            if chk.get("setup"):
                lines.append(f"    setup: {_q(chk['setup'])}")
            if chk.get("kind") == "convergence":
                grids_str = "[" + ", ".join(str(g) for g in chk["grids"]) + "]"
                lines.append(f"    grids: {grids_str}")
                lines.append(f"    expected_order: {_fmt_num(chk['expected_order'])}")
                if "order_tol" in chk:
                    lines.append(f"    order_tol: {_fmt_num(chk['order_tol'])}")
                lines.append(f"    error_expr: {_q(chk['error_expr'])}")
                if "max_fine_err" in chk:
                    lines.append(f"    max_fine_err: {_fmt_num(chk['max_fine_err'])}")
            else:
                lines.append(f"    expr: {_q(chk['expr'])}")
                if "max_abs" in chk:
                    lines.append(f"    max_abs: {_fmt_num(chk['max_abs'])}")
                elif chk.get("assert_true"):
                    lines.append("    assert_true: true")

    _emit_checks("invariants", "# 4. Invariants (Conservation, Symmetry, Convergence, Data Contracts)", starter["invariants"])
    _emit_checks("limits", "# 5. Degenerate Analytical Limits", starter["limits"])

    numerics = pack_data.get("numerics") or {}
    lines.extend(["", "# 6. Numerics & Library Traps (seeded from domain pack)", "numerics:"])
    lines.append(f"  formal_order: {starter['formal_order']}")
    lines.append(f"  tolerance_tier: {_q(numerics.get('tolerance_tier') or 'quadrature')}")
    if numerics.get("stability_bounds"):
        lines.append(f"  stability_bounds: {_q(numerics['stability_bounds'])}")
    traps = numerics.get("library_traps") or []
    if traps:
        lines.append("  library_traps:")
        for trap in traps:
            lines.append(f"    - {_q(trap)}")

    return "\n".join(lines) + "\n"
