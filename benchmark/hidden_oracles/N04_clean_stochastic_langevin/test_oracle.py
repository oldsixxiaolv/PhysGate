"""Independent hidden oracle for N04 clean stochastic Langevin negative control."""
from __future__ import annotations

import math

import numpy as np

from src.solver import simulate_ou_langevin


def test_oracle_n04_clean_stochastic_moments():
    s = simulate_ou_langevin(0.0, 2.0, 1.5, 0.005, 800, 2500, seed=4242)
    assert s.shape == (2500,) and s.dtype == np.float64
    mean_se = float(np.std(s, ddof=1)) / math.sqrt(s.size)
    assert abs(float(np.mean(s))) <= 3.5 * mean_se
    sq = s ** 2
    var_se = float(np.std(sq, ddof=1)) / math.sqrt(sq.size)
    assert abs(float(np.mean(sq)) - 0.75) <= 3.5 * var_se
