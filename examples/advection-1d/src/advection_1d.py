"""1D periodic hyperbolic linear advection solver: du/dt + c * du/dx = S(x, t) on [0, 1)."""

from __future__ import annotations

import math
from typing import Callable

import numpy as np


def solve_advection_1d(
    u0: np.ndarray,
    velocity: float,
    t_end: float,
    n_steps: int,
    method: str = "lax-wendroff",
    source_fn: Callable[[np.ndarray, float], np.ndarray] | None = None,
    allow_unstable_cfl: bool = False,
) -> tuple[np.ndarray, np.ndarray, float]:
    """Solve 1D periodic linear advection on x in [0, 1) with conservative upwind or 2nd-order Lax-Wendroff.

    Returns (x, u_final, courant_number).
    Raises ValueError on non-finite inputs, invalid grid/step count, wrong shapes, or |CFL| > 1 (unless allow_unstable_cfl=True).
    """
    u_arr = np.asarray(u0, dtype=np.float64)
    if u_arr.ndim != 1 or u_arr.size < 8:
        raise ValueError("u0 must be a 1D array with at least 8 periodic cells")
    if not np.all(np.isfinite(u_arr)):
        raise ValueError("u0 must contain only finite values")
    if not (math.isfinite(velocity) and math.isfinite(t_end) and t_end > 0.0):
        raise ValueError("velocity must be finite and t_end must be > 0")
    if not isinstance(n_steps, int) or isinstance(n_steps, bool) or n_steps < 1:
        raise ValueError("n_steps must be a positive integer")
    if method not in ("upwind", "lax-wendroff"):
        raise ValueError(f"Unsupported method '{method}'; expected 'upwind' or 'lax-wendroff'")

    n = u_arr.size
    dx = 1.0 / float(n)
    dt = float(t_end) / float(n_steps)
    nu = float(velocity) * dt / dx
    if not allow_unstable_cfl and abs(nu) > 1.0 + 1e-12:
        raise ValueError(f"CFL condition violated: |nu| = {abs(nu):.4f} > 1.0")

    x = np.arange(n, dtype=np.float64) * dx
    u = u_arr.copy()

    def _eval_source(t_val: float) -> np.ndarray:
        if source_fn is None:
            return np.zeros(n, dtype=np.float64)
        s = np.asarray(source_fn(x, t_val), dtype=np.float64)
        if s.shape != (n,) or not np.all(np.isfinite(s)):
            raise ValueError(f"source_fn must return finite 1D array of shape ({n},)")
        return s

    for step in range(n_steps):
        t_n = step * dt
        t_np1 = (step + 1) * dt
        u_left = np.roll(u, 1)
        u_right = np.roll(u, -1)

        if method == "upwind":
            if nu >= 0.0:
                u_adv = u - nu * (u - u_left)
            else:
                u_adv = u - nu * (u_right - u)
            if source_fn is not None:
                s_n = _eval_source(t_n)
                u = u_adv + dt * s_n
            else:
                u = u_adv
        else:
            # Conservative 2nd-order Lax-Wendroff flux + 2nd-order predictor-corrector source coupling
            u_adv = u - 0.5 * nu * (u_right - u_left) + 0.5 * (nu * nu) * (u_right - 2.0 * u + u_left)
            if source_fn is not None:
                s_n = _eval_source(t_n)
                s_np1 = _eval_source(t_np1)
                s_n_left = np.roll(s_n, 1)
                s_n_right = np.roll(s_n, -1)
                # O(dt^2, dx^2) source discretization matching Lax-Wendroff Taylor expansion:
                # dt/2 * (S^n + S^{n+1}) - (dt * nu / 4) * (S^n_{i+1} - S^n_{i-1})
                u = u_adv + 0.5 * dt * (s_n + s_np1) - 0.25 * dt * nu * (s_n_right - s_n_left)
            else:
                u = u_adv

    return x, u, nu
