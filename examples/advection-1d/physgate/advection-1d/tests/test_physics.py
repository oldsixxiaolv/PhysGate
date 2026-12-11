"""Locked physics verification suite for 1D periodic hyperbolic linear advection (advection-1d)."""

from __future__ import annotations

import math
import numpy as np
import pytest

from src.advection_1d import solve_advection_1d


def _mms_exact(x: np.ndarray, t: float, c: float) -> np.ndarray:
    return np.sin(2.0 * math.pi * (x - c * t)) + 0.4 * np.cos(4.0 * math.pi * x) * math.exp(-0.5 * t)


def _mms_source(x: np.ndarray, t: float, c: float) -> np.ndarray:
    # d/dt[0.4 cos(4pi x) e^{-0.5 t}] + c d/dx[0.4 cos(4pi x) e^{-0.5 t}]
    return (
        -0.2 * np.cos(4.0 * math.pi * x) * math.exp(-0.5 * t)
        - 0.4 * c * (4.0 * math.pi) * np.sin(4.0 * math.pi * x) * math.exp(-0.5 * t)
    )


# physgate-tier: pde
def test_pc01_hyperbolic_mms_three_grid_order_and_gci():
    """Code & Solution Verification: 3-grid refinement (N=64, 128, 256) at fixed Courant number nu=0.5
    verifies O(h^1) upwind and O(h^2) Lax-Wendroff convergence plus exact-solution-free ASME V&V 20 GCI_fine."""
    c, t_end, target_nu = 1.2, 0.5, 0.5
    upw_l2: list[float] = []
    lw_l2: list[float] = []
    lw_grids: list[np.ndarray] = []

    for n in (64, 128, 256):
        dx = 1.0 / n
        n_steps = int(round(c * t_end / (target_nu * dx)))
        x0 = np.arange(n, dtype=np.float64) * dx
        u0 = _mms_exact(x0, 0.0, c)

        x_u, u_u, _ = solve_advection_1d(u0, c, t_end, n_steps, method="upwind", source_fn=lambda xv, tv: _mms_source(xv, tv, c))
        u_ex = _mms_exact(x_u, t_end, c)
        upw_l2.append(float(np.sqrt(np.mean((u_u - u_ex) ** 2))))

        x_lw, u_lw, _ = solve_advection_1d(u0, c, t_end, n_steps, method="lax-wendroff", source_fn=lambda xv, tv: _mms_source(xv, tv, c))
        lw_l2.append(float(np.sqrt(np.mean((u_lw - u_ex) ** 2))))
        lw_grids.append(u_lw)

    p_upw = math.log(upw_l2[1] / upw_l2[2], 2)
    p_lw = math.log(lw_l2[1] / lw_l2[2], 2)
    assert 0.95 <= p_upw <= 1.08, f"Upwind order {p_upw:.3f}"
    assert 1.95 <= p_lw <= 2.08, f"Lax-Wendroff order {p_lw:.3f}"

    # Exact-solution-free ASME V&V 20 field-L2 solution-difference GCI on Lax-Wendroff (Fs = 1.25)
    diff_32 = float(np.sqrt(np.mean((lw_grids[1][::2] - lw_grids[0]) ** 2)))
    diff_21 = float(np.sqrt(np.mean((lw_grids[2][::2] - lw_grids[1]) ** 2)))
    p_sol = math.log(diff_32 / diff_21, 2)
    gci_fine = 1.25 * diff_21 / ((2.0 ** p_sol) - 1.0)
    assert 1.95 <= p_sol <= 2.08, f"Solution-difference order {p_sol:.3f}"
    assert 1.15 * lw_l2[2] <= gci_fine <= 1.35 * lw_l2[2]


# physgate-tier: pde
def test_pc02_cfl_stability_barrier_and_bidirectional_upwind():
    """Code Verification: exact CFL boundary |nu| <= 1 enforced by default, bidirectional c = +/-1.0
    exact unit-CFL translation, and genuine exponential blow-up when |nu| = 1.05 is forced."""
    n = 64
    x0 = np.arange(n, dtype=np.float64) / n
    u0 = np.sin(2.0 * math.pi * x0) + 0.5 * np.cos(4.0 * math.pi * x0)

    # Illegal CFL |nu| = 1.05 MUST raise ValueError by default
    with pytest.raises(ValueError):
        solve_advection_1d(u0, velocity=1.05, t_end=1.0, n_steps=n, method="upwind")
    with pytest.raises(ValueError):
        solve_advection_1d(u0, velocity=-1.05, t_end=1.0, n_steps=n, method="lax-wendroff")

    # Bidirectional c = +1 and c = -1 at exact unit CFL |nu| = 1.0 over 1 period T = 1.0
    for c_val in (1.0, -1.0):
        for meth in ("upwind", "lax-wendroff"):
            _, u_fin, nu = solve_advection_1d(u0, velocity=c_val, t_end=1.0, n_steps=n, method=meth)
            assert math.isclose(abs(nu), 1.0, rel_tol=1e-12, abs_tol=1e-12)
            assert np.allclose(u_fin, u0, rtol=1e-12, atol=1e-12)

    # Forcing |nu| = 1.05 amplifies Nyquist mode exponentially (|G_upw| = 1.10, |G_lw| = 1.205),
    # whereas |nu| = 0.95 strictly keeps the exact same perturbed profile bounded!
    u_pert = u0 + 1e-2 * ((-1.0) ** np.arange(n))
    for meth in ("upwind", "lax-wendroff"):
        _, u_stable, _ = solve_advection_1d(u_pert, velocity=0.95, t_end=2.5, n_steps=int(round(2.5 * n)), method=meth)
        assert np.all(np.isfinite(u_stable)) and float(np.max(np.abs(u_stable))) <= 2.0
        _, u_blow, _ = solve_advection_1d(u_pert, velocity=1.05, t_end=2.5, n_steps=int(round(2.5 * n)), method=meth, allow_unstable_cfl=True)
        assert (not np.all(np.isfinite(u_blow))) or float(np.max(np.abs(u_blow))) > 1e3


# physgate-tier: analytical
def test_pc03_discrete_mass_conservation_and_input_guards():
    """Code Verification: conservative flux form preserves discrete integral sum(u)*dx to float64 precision."""
    n = 128
    dx = 1.0 / n
    x0 = np.arange(n, dtype=np.float64) * dx
    u0 = np.exp(-60.0 * ((x0 - 0.35) ** 2)) + 0.25
    mass0 = float(np.sum(u0) * dx)

    for meth in ("upwind", "lax-wendroff"):
        _, u_fin, _ = solve_advection_1d(u0, velocity=1.0, t_end=0.75, n_steps=192, method=meth)
        mass_fin = float(np.sum(u_fin) * dx)
        assert math.isclose(mass_fin, mass0, rel_tol=1e-13, abs_tol=1e-13)

    with pytest.raises(ValueError):
        solve_advection_1d(np.array([1.0, np.nan] * 4), velocity=1.0, t_end=0.1, n_steps=4)
    with pytest.raises(ValueError):
        solve_advection_1d(u0, velocity=1.0, t_end=0.1, n_steps=4, source_fn=lambda xv, tv: np.zeros((n, 1)))


# physgate-tier: pde
def test_pc04_nonsmooth_tophat_tvd_monotonicity_vs_gibbs_oscillation():
    """Code Verification (Godunov's Theorem on non-smooth discontinuous data):
    On a discontinuous top-hat u0 in {0, 1} at nu = 0.5:
      - 1st-order upwind is monotone & TVD: 0 <= u <= 1 and TV(u(T)) <= TV(u(0)) + 1e-12.
      - 2nd-order Lax-Wendroff produces genuine dispersive Gibbs undershoot/overshoot outside [0, 1]."""
    n = 128
    x0 = np.arange(n, dtype=np.float64) / n
    u0 = np.where((x0 >= 0.25) & (x0 <= 0.50), 1.0, 0.0)
    tv0 = float(np.sum(np.abs(np.roll(u0, -1) - u0)))

    _, u_upw, _ = solve_advection_1d(u0, velocity=1.0, t_end=0.25, n_steps=64, method="upwind")
    tv_upw = float(np.sum(np.abs(np.roll(u_upw, -1) - u_upw)))
    assert float(np.min(u_upw)) >= -1e-15 and float(np.max(u_upw)) <= 1.0 + 1e-15
    assert tv_upw <= tv0 + 1e-12

    _, u_lw, _ = solve_advection_1d(u0, velocity=1.0, t_end=0.25, n_steps=64, method="lax-wendroff")
    assert float(np.min(u_lw)) < -0.02 or float(np.max(u_lw)) > 1.02
