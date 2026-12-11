"""1D second-order Crank-Nicolson diffusion PDE solver with explicit algebraic residual tracking (SI units)."""

from __future__ import annotations

from typing import Callable
import numpy as np


def _thomas_solve(lower: np.ndarray, diag: np.ndarray, upper: np.ndarray, rhs: np.ndarray) -> np.ndarray:
    """Solve tridiagonal system in float64 using Thomas algorithm (diagonally dominant matrix)."""
    n = diag.shape[0]
    c = np.empty(n - 1, dtype=np.float64)
    d = np.empty(n, dtype=np.float64)
    c[0] = upper[0] / diag[0]
    d[0] = rhs[0] / diag[0]
    for i in range(1, n - 1):
        denom = diag[i] - lower[i - 1] * c[i - 1]
        c[i] = upper[i] / denom
        d[i] = (rhs[i] - lower[i - 1] * d[i - 1]) / denom
    denom = diag[n - 1] - lower[n - 2] * c[n - 2]
    d[n - 1] = (rhs[n - 1] - lower[n - 2] * d[n - 2]) / denom
    x = np.empty(n, dtype=np.float64)
    x[n - 1] = d[n - 1]
    for i in range(n - 2, -1, -1):
        x[i] = d[i] - c[i] * x[i + 1]
    return x


def solve_diffusion_1d(
    u0: np.ndarray,
    diffusivity: float,
    t_final: float,
    n_steps: int,
    bc_left: Callable[[float], float] = lambda _t: 0.0,
    bc_right: Callable[[float], float] = lambda _t: 0.0,
    source_fn: Callable[[np.ndarray, float], np.ndarray] | None = None,
    scheme: str = "crank-nicolson",
) -> tuple[np.ndarray, np.ndarray, float | None]:
    """Advance du/dt = D d2u/dx2 + S(x,t) on x in [0, 1] via 2nd-order Crank-Nicolson (or explicit-euler contrast).

    Returns (x [m], u_final [same units as u0], max_alg_residual_inf or None when no linear solve is performed).
    """
    if scheme not in ("crank-nicolson", "explicit-euler"):
        raise ValueError(f"Unsupported scheme '{scheme}'; expected 'crank-nicolson' or 'explicit-euler'")
    u_arr = np.asarray(u0, dtype=np.float64)
    if u_arr.ndim != 1 or u_arr.shape[0] < 5:
        raise ValueError(f"u0 must be a 1D array with >= 5 nodes, got shape {u_arr.shape}")
    if not np.all(np.isfinite(u_arr)):
        raise ValueError("u0 must contain only finite values")
    if not (np.isfinite(diffusivity) and diffusivity > 0.0):
        raise ValueError(f"diffusivity must be finite and > 0, got {diffusivity}")
    if not (np.isfinite(t_final) and t_final > 0.0):
        raise ValueError(f"t_final must be finite and > 0, got {t_final}")
    if not (isinstance(n_steps, int) and n_steps >= 1):
        raise ValueError(f"n_steps must be an int >= 1, got {n_steps}")

    n = u_arr.shape[0]
    x = np.linspace(0.0, 1.0, n, dtype=np.float64)
    dx = x[1] - x[0]
    dt = t_final / n_steps
    r = diffusivity * dt / (dx * dx)

    u = u_arr.copy()
    x_int = x[1:-1]
    if scheme == "explicit-euler":
        for step in range(n_steps):
            t_n = step * dt
            t_np1 = (step + 1) * dt
            u[0], u[-1] = float(bc_left(t_n)), float(bc_right(t_n))
            u_next = u.copy()
            u_next[1:-1] = u[1:-1] + r * (u[:-2] - 2.0 * u[1:-1] + u[2:])
            if source_fn is not None:
                s_n = np.asarray(source_fn(x_int, t_n), dtype=np.float64)
                if s_n.shape != x_int.shape:
                    raise ValueError(f"source_fn output shape {s_n.shape} != interior shape {x_int.shape}")
                u_next[1:-1] += dt * s_n
            u_next[0], u_next[-1] = float(bc_left(t_np1)), float(bc_right(t_np1))
            u = u_next
        return x, u, None

    m = n - 2
    lower = np.full(m - 1, -0.5 * r, dtype=np.float64)
    diag = np.full(m, 1.0 + r, dtype=np.float64)
    upper = np.full(m - 1, -0.5 * r, dtype=np.float64)

    max_res = 0.0
    for step in range(n_steps):
        t_n = step * dt
        t_np1 = (step + 1) * dt
        g0_n, g1_n = float(bc_left(t_n)), float(bc_right(t_n))
        g0_np1, g1_np1 = float(bc_left(t_np1)), float(bc_right(t_np1))
        u[0], u[-1] = g0_n, g1_n

        rhs = (1.0 - r) * u[1:-1] + 0.5 * r * (u[:-2] + u[2:])
        rhs[0] += 0.5 * r * g0_np1
        rhs[-1] += 0.5 * r * g1_np1
        if source_fn is not None:
            s_mid = 0.5 * (
                np.asarray(source_fn(x_int, t_n), dtype=np.float64)
                + np.asarray(source_fn(x_int, t_np1), dtype=np.float64)
            )
            if s_mid.shape != x_int.shape:
                raise ValueError(f"source_fn output shape {s_mid.shape} != interior shape {x_int.shape}")
            rhs += dt * s_mid

        u_int_new = _thomas_solve(lower, diag, upper, rhs)
        # Explicit algebraic residual check ||A u^{n+1} - rhs||_inf
        au = diag * u_int_new
        au[1:] += lower * u_int_new[:-1]
        au[:-1] += upper * u_int_new[1:]
        step_res = float(np.max(np.abs(au - rhs)))
        if step_res > max_res:
            max_res = step_res

        u[0] = g0_np1
        u[1:-1] = u_int_new
        u[-1] = g1_np1

    return x, u, max_res
