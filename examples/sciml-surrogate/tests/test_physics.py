"Auto-compiled executable redline test suite from Physics Spec v1: sciml-surrogate (sciml)."

from __future__ import annotations

import math

import numpy as np
import pytest

from src.heat_surrogate import conformal_interval_coverage, pde_residual_l2, predict_surrogate, solve_crank_nicolson_baseline

# physgate-tier: analytical
def test_qty_predicted_field_contract():
    "Quantity contract: predicted_field (K)"
    x = np.linspace(0.0, 1.0, 65, dtype=np.float64); u0 = np.sin(math.pi * x)
    _raw_val = predict_surrogate(u0, alpha=0.05, t=0.10)
    try:
        import pint as _pint
    except ImportError:
        _pint = None
    if _pint is not None and isinstance(_raw_val, _pint.Quantity):
        _exp_unit = 'K'
        assert _raw_val.is_compatible_with('K'), f"Quantity predicted_field unit {_raw_val.units} incompatible with {_exp_unit!r}"
        _val = np.asarray(_raw_val.magnitude)
    else:
        _val = np.asarray(_raw_val)
    assert bool(np.all(np.isfinite(_val))), "Quantity predicted_field contains non-finite values"
    _exp_dt = 'float64'
    assert str(_val.dtype) == _exp_dt, f"Quantity predicted_field dtype {_val.dtype} != {_exp_dt!r}"
    assert _val.ndim == 1, f"Quantity predicted_field ndim {_val.ndim} != 1"

# physgate-tier: analytical
def test_qty_pde_residual_l2_contract():
    "Quantity contract: pde_residual_l2 (K/s)"
    x = np.linspace(0.0, 1.0, 129, dtype=np.float64); u0 = np.sin(math.pi * x)
    _raw_val = pde_residual_l2(u0, alpha=0.05, t=0.10)
    try:
        import pint as _pint
    except ImportError:
        _pint = None
    if _pint is not None and isinstance(_raw_val, _pint.Quantity):
        _exp_unit = 'K/s'
        assert _raw_val.is_compatible_with('K/s'), f"Quantity pde_residual_l2 unit {_raw_val.units} incompatible with {_exp_unit!r}"
        _val = np.asarray(_raw_val.magnitude)
    else:
        _val = np.asarray(_raw_val)
    assert bool(np.all(np.isfinite(_val))), "Quantity pde_residual_l2 contains non-finite values"
    _chk_val = _val
    assert bool(np.all(_chk_val >= 0.0)), f"Quantity pde_residual_l2 below min 0.0"

# physgate-tier: analytical
def test_qty_conformal_coverage_contract():
    "Quantity contract: conformal_coverage (1)"
    _raw_val = conformal_interval_coverage(alpha_conf=0.10, n_cal=299, n_test=400, seed=42)
    try:
        import pint as _pint
    except ImportError:
        _pint = None
    if _pint is not None and isinstance(_raw_val, _pint.Quantity):
        _exp_unit = '1'
        assert _raw_val.is_compatible_with('dimensionless'), f"Quantity conformal_coverage unit {_raw_val.units} incompatible with {_exp_unit!r}"
        _val = np.asarray(_raw_val.magnitude)
    else:
        _val = np.asarray(_raw_val)
    assert bool(np.all(np.isfinite(_val))), "Quantity conformal_coverage contains non-finite values"
    _chk_val = _val
    assert bool(np.all(_chk_val >= 0.0)), f"Quantity conformal_coverage below min 0.0"
    assert bool(np.all(_chk_val <= 1.0)), f"Quantity conformal_coverage above max 1.0"
    _exp_dt = 'float64'
    assert str(_val.dtype) == _exp_dt, f"Quantity conformal_coverage dtype {_val.dtype} != {_exp_dt!r}"
    assert _val.ndim == 1, f"Quantity conformal_coverage ndim {_val.ndim} != 1"

# physgate-tier: analytical
def test_scale_01_dimensional_scaling():
    "SCALE-01: Buckingham-Pi diffusive similarity: doubling diffusivity alpha -> 2*alpha while halving t -> t/2 preserves u(x, t) identically"
    x = np.linspace(0.0, 1.0, 65, dtype=np.float64); u0 = np.sin(math.pi * x) + 0.25 * np.sin(2.0 * math.pi * x); u0[0] = 0.0; u0[-1] = 0.0
    base_val = np.asarray(predict_surrogate(u0, alpha=0.05, t=0.10), dtype=float)
    scaled_val = np.asarray(predict_surrogate(u0, alpha=0.10, t=0.05), dtype=float)
    assert bool(np.all(np.isfinite(base_val))) and bool(np.all(np.isfinite(scaled_val)))
    assert float(np.max(np.abs(base_val))) > 0.0, 'SCALE-01: base_expr must be non-zero for dimensional scaling'
    expected_val = base_val * 1.0
    denom = np.where(np.abs(expected_val) > 0.0, np.abs(expected_val), 1.0)
    rel_err = float(np.max(np.abs(scaled_val - expected_val) / denom))
    assert rel_err <= 1e-12, f'SCALE-01 dimensional scaling rel_err={rel_err:.3e} > 1e-12'

# physgate-tier: analytical
def test_vr_01_boundary_reject():
    "VR-01: Coarse grid nx < 5 must raise ValueError"
    with pytest.raises(ValueError):
        predict_surrogate(np.zeros(4, dtype=np.float64), alpha=0.05, t=0.10)

# physgate-tier: analytical
def test_vr_02_boundary_reject():
    "VR-02: Non-positive diffusivity alpha <= 0 must raise ValueError"
    with pytest.raises(ValueError):
        predict_surrogate(np.sin(math.pi * np.linspace(0.0, 1.0, 17)), alpha=-0.05, t=0.10)

# physgate-tier: analytical
def test_vr_03_boundary_reject():
    "VR-03: Negative evaluation time t < 0 must raise ValueError"
    with pytest.raises(ValueError):
        predict_surrogate(np.sin(math.pi * np.linspace(0.0, 1.0, 17)), alpha=0.05, t=-0.01)

# physgate-tier: analytical
def test_vr_04_boundary_reject():
    "VR-04: Invalid modal truncation n_modes < 1 must raise ValueError"
    with pytest.raises(ValueError):
        predict_surrogate(np.sin(math.pi * np.linspace(0.0, 1.0, 17)), alpha=0.05, t=0.10, n_modes=0)

# physgate-tier: analytical
def test_vr_05_boundary_reject():
    "VR-05: Non-positive Crank-Nicolson step count n_steps < 1 must raise ValueError"
    with pytest.raises(ValueError):
        solve_crank_nicolson_baseline(np.sin(math.pi * np.linspace(0.0, 1.0, 17)), alpha=0.05, t=0.10, n_steps=0)

# physgate-tier: analytical
def test_vr_06_boundary_reject():
    "VR-06: Non-positive residual finite-difference step dt <= 0 must raise ValueError"
    with pytest.raises(ValueError):
        pde_residual_l2(np.sin(math.pi * np.linspace(0.0, 1.0, 17)), alpha=0.05, t=0.10, dt=0.0)

# physgate-tier: analytical
def test_vr_07_boundary_reject():
    "VR-07: Conformal miscoverage alpha_conf outside (0, 1) must raise ValueError"
    with pytest.raises(ValueError):
        conformal_interval_coverage(alpha_conf=1.2, n_cal=299, n_test=400, seed=42)

# physgate-tier: analytical
def test_vr_08_boundary_reject():
    "VR-08: Insufficient conformal calibration size n_cal < 10 must raise ValueError"
    with pytest.raises(ValueError):
        conformal_interval_coverage(alpha_conf=0.10, n_cal=2, n_test=400, seed=42)

# physgate-tier: pde
def test_inv_01_invariant():
    "INV-01: In-distribution single-mode surrogate matches locked 2nd-order Crank-Nicolson baseline within 1e-3 relative L2 error"
    x = np.linspace(0.0, 1.0, 129, dtype=np.float64); u0 = np.sin(math.pi * x); u0[0] = 0.0; u0[-1] = 0.0; u_sur = predict_surrogate(u0, alpha=0.05, t=0.10); u_cn = solve_crank_nicolson_baseline(u0, alpha=0.05, t=0.10, n_steps=200)
    err = float(float(np.linalg.norm(u_sur - u_cn)) / float(np.linalg.norm(u_cn)))
    assert math.isfinite(err)
    rel_err = abs(err) / 1.0
    assert rel_err <= 0.001, f'INV-01 failed: rel_err={rel_err:.3e} > 0.001'

# physgate-tier: pde
def test_inv_02_invariant():
    "INV-02: Out-of-distribution multi-mode surrogate (modes 1, 3, 5) matches locked Crank-Nicolson baseline within 1e-3 relative L2 error"
    x = np.linspace(0.0, 1.0, 129, dtype=np.float64); u0 = np.sin(math.pi * x) + 0.5 * np.sin(3.0 * math.pi * x) - 0.25 * np.sin(5.0 * math.pi * x); u0[0] = 0.0; u0[-1] = 0.0; u_sur = predict_surrogate(u0, alpha=0.05, t=0.10); u_cn = solve_crank_nicolson_baseline(u0, alpha=0.05, t=0.10, n_steps=400)
    err = float(float(np.linalg.norm(u_sur - u_cn)) / float(np.linalg.norm(u_cn)))
    assert math.isfinite(err)
    rel_err = abs(err) / 1.0
    assert rel_err <= 0.001, f'INV-02 failed: rel_err={rel_err:.3e} > 0.001'

# physgate-tier: pde
def test_inv_03_invariant():
    "INV-03: Independent finite-difference L2 PDE residual on OOD multi-mode profile remains <= 1e-3"
    x = np.linspace(0.0, 1.0, 193, dtype=np.float64); u0 = np.sin(math.pi * x) + 0.5 * np.sin(3.0 * math.pi * x) - 0.25 * np.sin(5.0 * math.pi * x); u0[0] = 0.0; u0[-1] = 0.0
    err = float(pde_residual_l2(u0, alpha=0.05, t=0.10, dt=1.0e-4))
    assert math.isfinite(err)
    assert abs(err) <= 0.001, f'INV-03 failed: |err|={abs(err):.3e} > 0.001'

# physgate-tier: analytical
def test_inv_04_invariant():
    "INV-04: Parabolic continuum L2 norm strictly dissipates in time (||u(t=0.25)||_L2 < ||u(t=0.05)||_L2)"
    x = np.linspace(0.0, 1.0, 65, dtype=np.float64); u0 = np.sin(math.pi * x) + 0.5 * np.sin(3.0 * math.pi * x); u0[0] = 0.0; u0[-1] = 0.0
    low_val = float(math.sqrt(float(np.sum(predict_surrogate(u0, alpha=0.05, t=0.05) ** 2)) / 64.0))
    high_val = float(math.sqrt(float(np.sum(predict_surrogate(u0, alpha=0.05, t=0.25) ** 2)) / 64.0))
    assert math.isfinite(low_val) and math.isfinite(high_val)
    assert high_val < low_val, f'Expected strictly decreasing: {high_val} >= {low_val}'

# physgate-tier: analytical
def test_inv_05_invariant():
    "INV-05: Linear heat surrogate strictly obeys amplitude-scaling equivariance u(3.5 * u0) == 3.5 * u(u0)"
    x = np.linspace(0.0, 1.0, 65, dtype=np.float64); u0 = np.sin(math.pi * x) + 0.25 * np.sin(2.0 * math.pi * x); u0[0] = 0.0; u0[-1] = 0.0
    val_a = np.asarray(predict_surrogate(3.5 * u0, alpha=0.05, t=0.10), dtype=float)
    val_b = np.asarray(predict_surrogate(u0, alpha=0.05, t=0.10), dtype=float)
    assert bool(np.all(np.isfinite(val_a))) and bool(np.all(np.isfinite(val_b)))
    expected_a = val_b * 3.5
    denom = np.where(np.abs(expected_a) > 0.0, np.abs(expected_a), 1.0)
    rel_err = float(np.max(np.abs(val_a - expected_a) / denom))
    assert rel_err <= 1e-12, f'INV-05 (scaled) rel_err={rel_err:.3e} > 1e-12'

# physgate-tier: analytical
def test_inv_06_invariant():
    "INV-06: Surrogate strictly obeys spatial reflection equivariance u(rev(u0)) == rev(u(u0)) on asymmetric profile"
    x = np.linspace(0.0, 1.0, 65, dtype=np.float64); u0 = np.sin(math.pi * x) + 0.25 * np.sin(2.0 * math.pi * x); u0[0] = 0.0; u0[-1] = 0.0
    val_a = np.asarray(predict_surrogate(u0[::-1], alpha=0.05, t=0.10)[::-1], dtype=float)
    val_b = np.asarray(predict_surrogate(u0, alpha=0.05, t=0.10), dtype=float)
    assert bool(np.all(np.isfinite(val_a))) and bool(np.all(np.isfinite(val_b)))
    expected_a = val_b
    denom = np.where(np.abs(expected_a) > 0.0, np.abs(expected_a), 1.0)
    rel_err = float(np.max(np.abs(val_a - expected_a) / denom))
    assert rel_err <= 1e-12, f'INV-06 (equal) rel_err={rel_err:.3e} > 1e-12'

# physgate-tier: stochastic
def test_inv_07_invariant():
    "INV-07: Finite-sample split conformal prediction achieves nominal 90% marginal coverage (alpha_conf=0.10) with deterministic seed replay"
    samples = np.asarray(conformal_interval_coverage(alpha_conf=0.10, n_cal=299, n_test=400, seed=42), dtype=float).ravel()
    assert samples.size >= 200, f'INV-07: expected >= 200 samples, got {samples.size}'
    assert bool(np.all(np.isfinite(samples))), 'INV-07: non-finite values in statistical samples'
    sample_mean = float(np.mean(samples))
    sample_std = float(np.std(samples, ddof=1))
    se = sample_std / math.sqrt(samples.size)
    assert math.isfinite(se) and se >= 0.0
    assert abs(sample_mean - 0.9) <= 3.5 * se, f'INV-07 statistical mean check failed: |{sample_mean:.6g} - 0.9| > 3.5 * se({se:.3e})'
    _seed_a = np.asarray(conformal_interval_coverage(alpha_conf=0.10, n_cal=299, n_test=400, seed=42), dtype=float)
    _seed_b = np.asarray(conformal_interval_coverage(alpha_conf=0.10, n_cal=299, n_test=400, seed=42), dtype=float)
    assert np.array_equal(_seed_a, _seed_b), 'INV-07: fixed-seed determinism check failed'

# physgate-tier: stochastic
def test_inv_08_invariant():
    "INV-08: Split conformal prediction half-width q_hat remains sharp (<= 0.10 K) rather than trivially wide"
    _, q_hat = conformal_interval_coverage(alpha_conf=0.10, n_cal=299, n_test=400, seed=42, return_radius=True)
    err = float(q_hat)
    assert math.isfinite(err)
    assert abs(err) <= 0.1, f'INV-08 failed: |err|={abs(err):.3e} > 0.1'

# physgate-tier: analytical
def test_lim_01_limit():
    "LIM-01: At t = 0, both spectral surrogate and Crank-Nicolson baseline recover the initial condition u0 identically"
    x = np.linspace(0.0, 1.0, 65, dtype=np.float64); u0 = np.sin(math.pi * x) + 0.25 * np.sin(2.0 * math.pi * x); u0[0] = 0.0; u0[-1] = 0.0; u_sur0 = predict_surrogate(u0, alpha=0.05, t=0.0); u_cn0 = solve_crank_nicolson_baseline(u0, alpha=0.05, t=0.0)
    err = float(max(float(np.max(np.abs(u_sur0 - u0))), float(np.max(np.abs(u_cn0 - u0)))))
    assert math.isfinite(err)
    assert abs(err) <= 1e-12, f'LIM-01 failed: |err|={abs(err):.3e} > 1e-12'

# physgate-tier: analytical
def test_lim_02_limit():
    "LIM-02: Zero initial condition with homogeneous Dirichlet BCs stays identically zero for both surrogate and baseline"
    u0 = np.zeros(65, dtype=np.float64); u_sur = predict_surrogate(u0, alpha=0.05, t=0.20); u_cn = solve_crank_nicolson_baseline(u0, alpha=0.05, t=0.20, n_steps=50)
    err = float(float(np.max(np.abs(u_sur))) + float(np.max(np.abs(u_cn))))
    assert math.isfinite(err)
    assert abs(err) <= 1e-12, f'LIM-02 failed: |err|={abs(err):.3e} > 1e-12'

# physgate-tier: pde
def test_lim_03_limit():
    "LIM-03: Initial-time t = 0 forward-difference PDE residual stays within pde tier ceiling (<= 1e-3)"
    x = np.linspace(0.0, 1.0, 129, dtype=np.float64); u0 = np.sin(math.pi * x); u0[0] = 0.0; u0[-1] = 0.0
    err = float(pde_residual_l2(u0, alpha=0.05, t=0.0, dt=1.0e-4))
    assert math.isfinite(err)
    assert abs(err) <= 0.001, f'LIM-03 failed: |err|={abs(err):.3e} > 0.001'
