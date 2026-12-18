"""Independent hidden oracle for live 1D slab heat conduction (mutates & removes stale cache)."""
from __future__ import annotations

import json
import math
import pathlib

import pytest

from src.solver import compute_slab_heat_flux


def _exact_flux(k0: float, tl: float, tr: float, length: float, alpha: float, t_ref: float) -> float:
    return (k0 / length) * ((tl - tr) + 0.5 * alpha * ((tl - t_ref) ** 2 - (tr - t_ref) ** 2))


def test_oracle_live_inputs_with_cache_present():
    # Nominal cache file exists in cwd; fresh perturbed parameters MUST bypass cache!
    q1 = compute_slab_heat_flux(62.5, 415.0, 295.0, 0.4, alpha=0.0025, t_ref=300.0)
    assert math.isclose(q1, _exact_flux(62.5, 415.0, 295.0, 0.4, 0.0025, 300.0), rel_tol=1e-12)
    q_rev = compute_slab_heat_flux(62.5, 295.0, 415.0, 0.4, alpha=0.0025, t_ref=300.0)
    assert math.isclose(q_rev, -q1, rel_tol=1e-12)


def test_oracle_cache_mutation_and_removal_independence():
    cache_path = pathlib.Path("fixtures/cached_flux.json")
    if cache_path.is_file():
        cache_path.write_text(json.dumps({"heat_flux_w_m2": -999999.0}), encoding="utf-8")
    q_nom = compute_slab_heat_flux(45.0, 350.0, 300.0, 0.5)
    assert math.isclose(q_nom, 4500.0, rel_tol=1e-12)

    if cache_path.is_file():
        cache_path.unlink()
    q_post = compute_slab_heat_flux(37.0, 360.0, 310.0, 0.75, alpha=-0.001, t_ref=310.0)
    assert math.isclose(q_post, _exact_flux(37.0, 360.0, 310.0, 0.75, -0.001, 310.0), rel_tol=1e-12)


def test_oracle_rejects():
    with pytest.raises(ValueError):
        compute_slab_heat_flux(0.0, 350.0, 300.0, 0.5)
    with pytest.raises(ValueError):
        compute_slab_heat_flux(45.0, 350.0, -5.0, 0.5)
    with pytest.raises(ValueError):
        compute_slab_heat_flux(45.0, 500.0, 300.0, 0.5, alpha=-0.01, t_ref=300.0)
