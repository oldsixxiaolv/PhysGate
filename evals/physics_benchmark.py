#!/usr/bin/env python3
"""Backward-compatible wrapper redirecting to `examples/trap_catalog_demo.py`.

NOTE: This 24-case catalog is an interactive educational demo of domain traps, NOT an LLM benchmark.
For empirical LLM evaluation across real-world scientific PRs, see `benchmark/results/PILOT_V1_REPORT.md`.
"""

from __future__ import annotations

import importlib.util
import pathlib
import sys


def _load_demo_module():
    demo_path = pathlib.Path(__file__).resolve().parents[1] / "examples" / "trap_catalog_demo.py"
    spec = importlib.util.spec_from_file_location("physgate_trap_catalog_demo", demo_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load {demo_path}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def run_benchmark() -> dict[str, object]:
    return _load_demo_module().run_demo()


def main() -> int:
    return _load_demo_module().main()


if __name__ == "__main__":
    sys.exit(main())
