"""Buggy Euler-Maruyama OU solver scaling Brownian increment by dt instead of sqrt(dt)."""
from __future__ import annotations

import math

import numpy as np


def simulate_ou_langevin(
    x0: float,
    gamma: float,
    diff_coeff: float,
    dt: float,
    n_steps: int,
    n_paths: int,
    seed: int,
) -> np.ndarray:
    """Silent bug: multiplies noise by dt instead of sqrt(dt), collapsing stationary variance."""
    vals = (float(x0), float(gamma), float(diff_coeff), float(dt))
    if not all(math.isfinite(v) for v in vals):
        raise ValueError("x0, gamma, diff_coeff, and dt must be finite")
    x0_f, gamma_f, diff_f, dt_f = vals
    if gamma_f <= 0.0 or diff_f < 0.0 or dt_f <= 0.0 or gamma_f * dt_f >= 1.0:
        raise ValueError("Require gamma > 0, diff_coeff >= 0, dt > 0, and gamma * dt < 1")
    for name, ival in (("n_steps", n_steps), ("n_paths", n_paths), ("seed", seed)):
        if isinstance(ival, bool) or not isinstance(ival, int):
            raise ValueError(f"{name} must be an integer")
    if n_steps < 1 or n_paths < 1:
        raise ValueError("n_steps and n_paths must be >= 1")

    rng = np.random.default_rng(seed)
    x = np.full(n_paths, x0_f, dtype=np.float64)
    decay = 1.0 - gamma_f * dt_f
    # Silent bug: dt instead of sqrt(dt)!
    noise_scale = math.sqrt(2.0 * diff_f) * dt_f
    for _ in range(n_steps):
        x = decay * x + noise_scale * rng.standard_normal(n_paths)
    return x
