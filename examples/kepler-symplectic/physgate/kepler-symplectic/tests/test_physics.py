"""Locked physical acceptance tests for `src/kepler_symplectic.py` (CM-01..05)."""

from __future__ import annotations

import math
import numpy as np
import pytest

from src.kepler_symplectic import (
    harmonic_verlet_step_matrix,
    integrate_kepler,
    kepler_energy_and_angular_momentum,
)


def _perihelion_ic(ecc: float = 0.6, mu: float = 1.0) -> tuple[np.ndarray, np.ndarray]:
    return np.array([1.0 - ecc, 0.0], dtype=np.float64), np.array([0.0, math.sqrt(mu * (1.0 + ecc) / (1.0 - ecc))], dtype=np.float64)


# physgate-tier: pde
def test_pc01_kepler_second_order_convergence_and_gci():
    """Code-Verif + Soln-Verif: 3-grid refinement over 1 exact orbit (T = 2*pi, e = 0.6) gives p_obs ~ 2.00
    and exact-solution-free Roache GCI (Fs = 1.25) calibrated against the true perihelion return error."""
    ecc, mu = 0.6, 1.0
    r0, v0 = _perihelion_ic(ecc, mu)
    period = 2.0 * math.pi
    step_counts = [400, 800, 1600]
    pos_finals = []
    pos_errs = []
    for n_steps in step_counts:
        rf, _vf, _en, _lz = integrate_kepler(r0, v0, dt=period / n_steps, n_steps=n_steps, mu=mu, method="verlet")
        pos_finals.append(rf)
        pos_errs.append(float(np.linalg.norm(rf - r0)))
    p1 = math.log(pos_errs[0] / pos_errs[1], 2)
    p2 = math.log(pos_errs[1] / pos_errs[2], 2)
    assert 1.95 <= p1 <= 2.08
    assert 1.95 <= p2 <= 2.08
    # Exact-solution-free Roache GCI (Fs = 1.25) from 3 grids
    d32 = float(np.linalg.norm(pos_finals[1] - pos_finals[0]))
    d21 = float(np.linalg.norm(pos_finals[2] - pos_finals[1]))
    p_sol = math.log(d32 / d21, 2)
    gci_fine = 1.25 * d21 / ((2.0 ** p_sol) - 1.0)
    assert 1.95 <= p_sol <= 2.08
    assert gci_fine >= pos_errs[2]
    assert 1.15 <= (gci_fine / pos_errs[2]) <= 1.35


# physgate-tier: pde
def test_pc02_symplectic_energy_bound_vs_euler_secular_drift():
    """CM-01 / CM-02: Over 20 eccentric orbits (e = 0.6), Velocity-Verlet keeps |dH/H0| bounded (< 5e-4)
    with zero secular blow-up, while Explicit Euler at the same dt suffers > 100x worse energy drift."""
    r0, v0 = _perihelion_ic(0.6, 1.0)
    h0, lz0 = kepler_energy_and_angular_momentum(r0, v0, mu=1.0)
    assert math.isclose(h0, -0.5, rel_tol=1e-12, abs_tol=1e-12)
    assert math.isclose(lz0, math.sqrt(1.0 - 0.36), rel_tol=1e-12, abs_tol=1e-12)

    dt = (2.0 * math.pi) / 1000.0
    n_steps = 20 * 1000
    _rv, _vv, en_v, lz_v = integrate_kepler(r0, v0, dt=dt, n_steps=n_steps, method="verlet")
    _re, _ve, en_e, _lz_e = integrate_kepler(r0, v0, dt=dt, n_steps=n_steps, method="euler")

    rel_dh_verlet = float(np.max(np.abs(en_v - h0)) / abs(h0))
    rel_dh_euler = float(np.max(np.abs(en_e - h0)) / abs(h0))
    assert rel_dh_verlet <= 5e-4
    assert rel_dh_euler > 100.0 * rel_dh_verlet
    # Exact central-force angular momentum conservation to machine precision over 20,000 steps!
    max_dlz = float(np.max(np.abs(lz_v - lz0)))
    assert max_dlz <= 1e-12


# physgate-tier: pde
def test_pc03_forward_backward_time_reversibility():
    """CM-03: Integrating 5 eccentric orbits forward (+dt) then backward (-dt) recovers (r0, v0) to <= 1e-11."""
    r0, v0 = _perihelion_ic(0.6, 1.0)
    dt = (2.0 * math.pi) / 600.0
    n_steps = 5 * 600
    rf, vf, _, _ = integrate_kepler(r0, v0, dt=dt, n_steps=n_steps, method="verlet")
    rb, vb, _, _ = integrate_kepler(rf, vf, dt=-dt, n_steps=n_steps, method="verlet")
    assert float(np.linalg.norm(rb - r0)) <= 1e-11
    assert float(np.linalg.norm(vb - v0)) <= 1e-11


# physgate-tier: analytical
def test_pc04_liouville_jacobian_and_stability_barrier():
    """CM-04 / CM-05: Harmonic Velocity-Verlet Jacobian satisfies det(M) == 1 to machine precision and
    mechanically rejects omega*dt >= 2.0 (stability barrier)."""
    for omega, dt in [(1.0, 0.1), (2.5, 0.5), (1.0, 1.95)]:
        mat = harmonic_verlet_step_matrix(omega, dt)
        det = float(np.linalg.det(mat))
        assert math.isclose(det, 1.0, rel_tol=1e-12, abs_tol=1e-12)
        eigs = np.linalg.eigvals(mat)
        assert np.allclose(np.abs(eigs), np.ones(2), rtol=1e-12, atol=1e-12)
    with pytest.raises(ValueError):
        harmonic_verlet_step_matrix(omega=1.0, dt=2.0)
    with pytest.raises(ValueError):
        harmonic_verlet_step_matrix(omega=1.0, dt=2.05)
