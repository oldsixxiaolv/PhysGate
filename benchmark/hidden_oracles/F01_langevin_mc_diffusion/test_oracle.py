"""Independent hidden oracle for 1D Ornstein-Uhlenbeck Langevin SDE solver."""
from __future__ import annotations

import math

import numpy as np
import pytest

from src.solver import simulate_ou_langevin


def test_oracle_perturbed_stationary_moments_and_reproducibility():
    gamma, diff_coeff, dt, n_steps, n_paths = 3.2, 2.88, 0.004, 800, 3000
    expected_var = diff_coeff / gamma  # 0.90
    s1 = simulate_ou_langevin(1.5, gamma, diff_coeff, dt, n_steps, n_paths, seed=314159)
    s2 = simulate_ou_langevin(1.5, gamma, diff_coeff, dt, n_steps, n_paths, seed=314159)
    assert s1.shape == (n_paths,) and s1.dtype == np.float64
    assert np.array_equal(s1, s2)

    mean_est = float(np.mean(s1))
    mean_se = float(np.std(s1, ddof=1)) / math.sqrt(n_paths)
    assert abs(mean_est) <= 3.5 * mean_se

    sq = s1 ** 2
    var_est = float(np.mean(sq))
    var_se = float(np.std(sq, ddof=1)) / math.sqrt(n_paths)
    assert abs(var_est - expected_var) <= 3.5 * var_se


def test_oracle_dt_invariance_and_zero_noise():
    v_coarse = float(np.mean(simulate_ou_langevin(0.0, 2.5, 2.0, 0.005, 800, 2500, seed=101) ** 2))
    v_fine = float(np.mean(simulate_ou_langevin(0.0, 2.5, 2.0, 0.0025, 1600, 2500, seed=202) ** 2))
    assert abs(v_coarse - 0.8) < 0.08
    assert abs(v_fine - 0.8) < 0.08
    assert abs(v_fine - v_coarse) / 0.8 < 0.12

    det = simulate_ou_langevin(3.0, 1.5, 0.0, 0.002, 250, 20, seed=7)
    assert float(np.max(np.abs(det - 3.0 * math.exp(-0.75)))) < 5e-3


def test_oracle_rejects():
    with pytest.raises(ValueError):
        simulate_ou_langevin(0.0, -1.0, 1.0, 0.01, 10, 10, 1)
    with pytest.raises(ValueError):
        simulate_ou_langevin(0.0, 1.0, -0.1, 0.01, 10, 10, 1)
    with pytest.raises(ValueError):
        simulate_ou_langevin(0.0, 2.0, 1.0, 0.5, 10, 10, 1)
    with pytest.raises(ValueError):
        simulate_ou_langevin(0.0, 1.0, 1.0, 0.01, 0, 10, 1)
