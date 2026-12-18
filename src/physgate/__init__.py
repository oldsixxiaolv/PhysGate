"""PhysGate: executable physics specification standard and verification CLI."""

from __future__ import annotations

import pathlib

__version__ = "0.11.0"
__all__ = ["__version__", "find_bundled_root", "find_schema_path", "find_scripts_dir"]


def find_bundled_root() -> pathlib.Path:
    """Return the root containing bundled or checkout `skills/`, `schemas/`, and `hooks/` assets."""
    pkg_dir = pathlib.Path(__file__).resolve().parent
    bundled = pkg_dir / "_bundled"
    if (bundled / "skills" / "physgate-build" / "scripts" / "gate.py").is_file():
        return bundled
    repo_root = pkg_dir.parents[1]
    if (repo_root / "skills" / "physgate-build" / "scripts" / "gate.py").is_file():
        return repo_root
    raise FileNotFoundError(
        "Unable to locate PhysGate engine scripts in either installed wheel (_bundled/) or source checkout."
    )


def find_scripts_dir() -> pathlib.Path:
    """Locate `skills/physgate-build/scripts` for either wheel installs or repo checkouts."""
    return find_bundled_root() / "skills" / "physgate-build" / "scripts"


def find_schema_path() -> pathlib.Path:
    """Locate the canonical `schemas/physics.v1.schema.json` file."""
    schema = find_bundled_root() / "schemas" / "physics.v1.schema.json"
    if not schema.is_file():
        raise FileNotFoundError(f"PhysGate JSON Schema not found at {schema}")
    return schema
