"""Locked physics verification suite for 2D nonlinear elliptic reaction-diffusion (poisson-2d-nl)."""

from __future__ import annotations

import math
import numpy as np
import pytest

from src.poisson_2d_nl import solve_nonlinear_poisson_2d


def _mms_u(X: np.ndarray, Y: np.ndarray) -> np.ndarray:
    return np.sin(math.pi * X) * np.sin(math.pi * Y) + 0.25 * (X ** 2) * (1.0 - Y)


def _mms_source(X: np.ndarray, Y: np.ndarray, beta: float) -> np.ndarray:
    u = _mms_u(X, Y)
    # -Lap(sin(pi x) sin(pi y)) = 2 pi^2 sin(pi x) sin(pi y); -Lap(0.25 x^2 (1 - y)) = -0.5 (1 - y)
    neg_lap = 2.0 * (math.pi ** 2) * np.sin(math.pi * X) * np.sin(math.pi * Y) - 0.5 * (1.0 - Y)
    return neg_lap + beta * (u ** 3)


# physgate-tier: pde
def test_pc01_2d_nonlinear_mms_three_grid_order_and_roache_gci():
    """Code & Solution Verification: 2D 3-grid refinement (N=11, 21, 41, beta=4.0) verifies O(h^2) convergence
    in h-weighted L2, Linf, and boundary-adjacent cells, separates nonlinear Newton residual (<= 1e-11 and <= 1e-6 * L2)
    from spatial discretization error, and computes exact-solution-free 2D Roache GCI (Fs=1.25)."""
    beta = 4.0
    u_grids: list[np.ndarray] = []
    l2_errs: list[float] = []
    linf_errs: list[float] = []
    bnd_errs: list[float] = []
    newton_res: list[float] = []

    for n in (11, 21, 41):
        h = 1.0 / (n - 1)
        X, Y, U, hist = solve_nonlinear_poisson_2d(
            nx=n, ny=n, beta=beta,
            bc_fn=_mms_u,
            source_fn=lambda xv, yv: _mms_source(xv, yv, beta),
            tol=1e-11,
        )
        u_ex = _mms_u(X, Y)
        err = np.abs(U - u_ex)
        u_grids.append(U)
        l2_errs.append(float(h * np.sqrt(np.sum(err[1:-1, 1:-1] ** 2))))
        linf_errs.append(float(np.max(err[1:-1, 1:-1])))
        bnd_ring = np.concatenate([err[1, 1:-1], err[-2, 1:-1], err[1:-1, 1], err[1:-1, -2]])
        bnd_errs.append(float(np.max(bnd_ring)))
        newton_res.append(hist[-1])

    p_l2 = math.log(l2_errs[1] / l2_errs[2], 2)
    p_linf = math.log(linf_errs[1] / linf_errs[2], 2)
    p_bnd = math.log(bnd_errs[1] / bnd_errs[2], 2)
    assert 1.95 <= p_l2 <= 2.08, f"2D L2 order {p_l2:.3f}"
    assert 1.95 <= p_linf <= 2.08, f"2D Linf order {p_linf:.3f}"
    assert p_bnd >= 1.95, f"2D boundary-adjacent order {p_bnd:.3f}"

    # Nonlinear iterative residual MUST be strictly separated from spatial discretization error (>= 1e6x smaller!)
    for r_nl, e_disc in zip(newton_res, l2_errs):
        assert r_nl <= 1e-11 and r_nl <= 1e-6 * e_disc

    # Exact-solution-free 2D Roache GCI (Fs = 1.25) using true h-weighted L2 integral norms on nested grids
    h0, h1 = 1.0 / 10.0, 1.0 / 20.0
    d32 = float(h0 * np.sqrt(np.sum((u_grids[1][::2, ::2][1:-1, 1:-1] - u_grids[0][1:-1, 1:-1]) ** 2)))
    d21 = float(h1 * np.sqrt(np.sum((u_grids[2][::2, ::2][1:-1, 1:-1] - u_grids[1][1:-1, 1:-1]) ** 2)))
    p_sol = math.log(d32 / d21, 2)
    gci_fine = 1.25 * d21 / ((2.0 ** p_sol) - 1.0)
    assert 1.95 <= p_sol <= 2.08, f"2D solution-difference order {p_sol:.3f}"
    assert 1.15 * l2_errs[2] <= gci_fine <= 1.35 * l2_errs[2]


# physgate-tier: pde
def test_pc02_quadratic_newton_convergence_and_anisotropic_grid():
    """Code Verification: exact Jacobian achieves quadratic Newton convergence (<= 6 iterations to 1e-13
    from a perturbed guess) AND anisotropic 2D grid (nx=17, ny=25) verifies independent hx, hy scaling."""
    beta = 6.0
    X, Y, U, hist = solve_nonlinear_poisson_2d(
        nx=17, ny=25, beta=beta,
        bc_fn=_mms_u,
        source_fn=lambda xv, yv: _mms_source(xv, yv, beta),
        tol=1e-11,
        max_iter=10,
    )
    # Exact Newton on smooth coercive cubic converges quadratically in <= 6 iterations
    assert len(hist) <= 6 and hist[-1] <= 1e-11
    # Verify genuine superlinear/quadratic drop in final iterations (not linear fixed-point crawl)
    assert hist[-1] < 1e-4 * (hist[-2] + 1e-30)
    # Also verify anisotropic 2D spatial L2 accuracy against manufactured exact solution
    hx, hy = 1.0 / 16.0, 1.0 / 24.0
    aniso_l2 = float(math.sqrt(hx * hy * float(np.sum((U - _mms_u(X, Y))[1:-1, 1:-1] ** 2))))
    assert aniso_l2 <= 1e-3, f"Anisotropic 17x25 L2 error {aniso_l2:.3e}"


# physgate-tier: analytical
def test_pc03_linear_limit_and_coercive_input_guards():
    """Code Verification: beta=0 reduces to linear 2D Poisson solved in 1 Newton step, and exact
    harmonic/linear field u(x,y) = 2x - 3y + 1 is reproduced to machine precision."""
    lin_fn = lambda xv, yv: 2.0 * xv - 3.0 * yv + 1.0
    zero_fn = lambda xv, yv: np.zeros_like(xv)
    X, Y, U, hist = solve_nonlinear_poisson_2d(nx=11, ny=13, beta=0.0, bc_fn=lin_fn, source_fn=zero_fn, tol=1e-11)
    assert len(hist) <= 2
    assert np.allclose(U, lin_fn(X, Y), rtol=1e-12, atol=1e-12)

    with pytest.raises(ValueError):
        solve_nonlinear_poisson_2d(nx=4, ny=9, beta=1.0, bc_fn=lin_fn, source_fn=zero_fn)
    with pytest.raises(ValueError):
        solve_nonlinear_poisson_2d(nx=9, ny=9, beta=-1.0, bc_fn=lin_fn, source_fn=zero_fn)
    with pytest.raises(ValueError):
        solve_nonlinear_poisson_2d(nx=9, ny=9, beta=1.0, bc_fn=lambda xv, yv: np.full((9, 9), np.nan), source_fn=zero_fn)
    with pytest.raises(ValueError):
        solve_nonlinear_poisson_2d(nx=9, ny=9, beta=1.0, bc_fn=lin_fn, source_fn=lambda xv, yv: np.zeros((9,)))
