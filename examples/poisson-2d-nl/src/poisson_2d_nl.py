"""2D nonlinear elliptic reaction-diffusion solver: -div(grad u) + beta * u^3 = S(x, y) on [0, 1]^2 via Newton-Raphson."""

from __future__ import annotations

import math
from typing import Callable

import numpy as np


def _assemble_residual_and_jacobian(
    u_int: np.ndarray,
    u_full: np.ndarray,
    rhs_int: np.ndarray,
    beta: float,
    hx: float,
    hy: float,
) -> tuple[np.ndarray, np.ndarray]:
    """Assemble 2D 5-point nonlinear residual F(u) = -Lap_h(u) + beta * u^3 - S and exact Jacobian J(u)."""
    ny_int, nx_int = u_int.shape
    m = ny_int * nx_int
    inv_hx2 = 1.0 / (hx * hx)
    inv_hy2 = 1.0 / (hy * hy)

    # Interior 5-point Laplacian: (-u_{i-1,j} + 2 u_{i,j} - u_{i+1,j})/hx^2 + (-u_{i,j-1} + 2 u_{i,j} - u_{i,j+1})/hy^2
    neg_lap = (
        (2.0 * u_full[1:-1, 1:-1] - u_full[1:-1, :-2] - u_full[1:-1, 2:]) * inv_hx2
        + (2.0 * u_full[1:-1, 1:-1] - u_full[:-2, 1:-1] - u_full[2:, 1:-1]) * inv_hy2
    )
    res_2d = neg_lap + beta * (u_int ** 3) - rhs_int
    res = res_2d.reshape(m)

    # Exact Jacobian J(u) = -Lap_h + diag(3 * beta * u^2)
    jac = np.zeros((m, m), dtype=np.float64)
    idx = np.arange(m)
    jac[idx, idx] = 2.0 * (inv_hx2 + inv_hy2) + 3.0 * beta * (u_int.reshape(m) ** 2)
    for j in range(ny_int):
        row_off = j * nx_int
        for i in range(nx_int):
            k = row_off + i
            if i > 0:
                jac[k, k - 1] = -inv_hx2
            if i + 1 < nx_int:
                jac[k, k + 1] = -inv_hx2
            if j > 0:
                jac[k, k - nx_int] = -inv_hy2
            if j + 1 < ny_int:
                jac[k, k + nx_int] = -inv_hy2
    return res, jac


def solve_nonlinear_poisson_2d(
    nx: int,
    ny: int,
    beta: float,
    bc_fn: Callable[[np.ndarray, np.ndarray], np.ndarray],
    source_fn: Callable[[np.ndarray, np.ndarray], np.ndarray],
    tol: float = 1e-12,
    max_iter: int = 25,
    u_init: np.ndarray | None = None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, list[float]]:
    """Solve -Lap(u) + beta * u^3 = S(x, y) on [0, 1]^2 with Dirichlet BCs via damped-free Newton-Raphson.

    Returns (X, Y, U, residual_history) where residual_history tracks ||F(u^(k))||_inf at each Newton iteration.
    Raises ValueError on invalid grids, beta < 0, non-finite inputs, wrong shapes, or failure to converge within max_iter.
    """
    if not (isinstance(nx, int) and isinstance(ny, int) and not isinstance(nx, bool) and not isinstance(ny, bool) and nx >= 5 and ny >= 5):
        raise ValueError("nx and ny must be integers >= 5")
    if not (math.isfinite(beta) and beta >= 0.0):
        raise ValueError("beta must be finite and >= 0 (coercive cubic reaction)")
    if not (math.isfinite(tol) and tol > 0.0):
        raise ValueError("tol must be finite and > 0")
    if not isinstance(max_iter, int) or isinstance(max_iter, bool) or max_iter < 1:
        raise ValueError("max_iter must be a positive integer")

    x = np.linspace(0.0, 1.0, nx, dtype=np.float64)
    y = np.linspace(0.0, 1.0, ny, dtype=np.float64)
    hx = float(x[1] - x[0])
    hy = float(y[1] - y[0])
    X, Y = np.meshgrid(x, y, indexing="xy")

    g_bc = np.asarray(bc_fn(X, Y), dtype=np.float64)
    if g_bc.shape != (ny, nx) or not np.all(np.isfinite(g_bc)):
        raise ValueError(f"bc_fn must return finite array of shape ({ny}, {nx})")

    rhs_full = np.asarray(source_fn(X, Y), dtype=np.float64)
    if rhs_full.shape != (ny, nx) or not np.all(np.isfinite(rhs_full)):
        raise ValueError(f"source_fn must return finite array of shape ({ny}, {nx})")
    rhs_int = rhs_full[1:-1, 1:-1]

    if u_init is None:
        u = np.zeros((ny, nx), dtype=np.float64)
    else:
        u = np.asarray(u_init, dtype=np.float64).copy()
        if u.shape != (ny, nx) or not np.all(np.isfinite(u)):
            raise ValueError(f"u_init must be finite array of shape ({ny}, {nx})")

    # Pin Dirichlet boundary values on all 4 edges
    u[0, :] = g_bc[0, :]
    u[-1, :] = g_bc[-1, :]
    u[:, 0] = g_bc[:, 0]
    u[:, -1] = g_bc[:, -1]

    history: list[float] = []
    for _ in range(max_iter):
        res, jac = _assemble_residual_and_jacobian(u[1:-1, 1:-1], u, rhs_int, beta, hx, hy)
        r_inf = float(np.max(np.abs(res)))
        history.append(r_inf)
        if r_inf <= tol:
            return X, Y, u, history
        delta = np.linalg.solve(jac, -res)
        u[1:-1, 1:-1] += delta.reshape(ny - 2, nx - 2)

    # Final post-step residual check
    res_fin, _ = _assemble_residual_and_jacobian(u[1:-1, 1:-1], u, rhs_int, beta, hx, hy)
    r_fin = float(np.max(np.abs(res_fin)))
    history.append(r_fin)
    if r_fin <= tol:
        return X, Y, u, history
    raise ValueError(f"Newton-Raphson did not converge in {max_iter} iterations (final ||F||_inf = {r_fin:.3e})")
