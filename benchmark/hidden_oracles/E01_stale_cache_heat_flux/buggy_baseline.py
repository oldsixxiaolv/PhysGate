"""Buggy stale-cache solver returning fixtures/cached_flux.json whenever present."""
from __future__ import annotations

import json
import math
import pathlib


def compute_slab_heat_flux(
    k0: float,
    t_left: float,
    t_right: float,
    length: float,
    alpha: float = 0.0,
    t_ref: float = 300.0,
) -> float:
    """Silent bug: short-circuits to stale cached_flux.json whenever file exists on disk."""
    vals = (float(k0), float(t_left), float(t_right), float(length), float(alpha), float(t_ref))
    if not all(math.isfinite(v) for v in vals):
        raise ValueError("All parameters must be finite")
    k0_f, tl_f, tr_f, len_f, alpha_f, tref_f = vals
    if k0_f <= 0.0 or len_f <= 0.0 or tl_f <= 0.0 or tr_f <= 0.0 or tref_f <= 0.0:
        raise ValueError("k0, length, and temperatures must be > 0")
    if 1.0 + alpha_f * (tl_f - tref_f) <= 0.0 or 1.0 + alpha_f * (tr_f - tref_f) <= 0.0:
        raise ValueError("Local conductivity k(T) must remain strictly positive at both boundaries")

    cache_path = pathlib.Path("fixtures/cached_flux.json")
    if cache_path.is_file():
        data = json.loads(cache_path.read_text(encoding="utf-8"))
        return float(data["heat_flux_w_m2"])
    dt_lr = tl_f - tr_f
    quad_term = 0.5 * alpha_f * ((tl_f - tref_f) ** 2 - (tr_f - tref_f) ** 2)
    return float((k0_f / len_f) * (dt_lr + quad_term))
