"""Independent hidden oracle matching xarray PR#11868 small-int overflow & NaN tests."""
import numpy as np
import pytest

from src.solver import weighted_mean_and_var


def test_oracle_uint8_overflow_trap():
    # Exact xarray GH#11867 class: uint8 weights summing to 1000 (> 255) and uint8 data
    d = np.array([20, 40, 60, 80, 100], dtype=np.uint8)
    w = np.array([200, 200, 200, 200, 200], dtype=np.uint8)
    m, v = weighted_mean_and_var(d, w, axis=0)
    assert abs(m - 60.0) < 1e-12
    assert abs(v - 800.0) < 1e-12


def test_oracle_bool_and_int8_2d_with_nan():
    # 300 boolean True weights (> 255 if cast to uint8)
    d_bool = np.array([True] * 200 + [False] * 100, dtype=bool)
    w_bool = np.ones(300, dtype=bool)
    mb, vb = weighted_mean_and_var(d_bool, w_bool, axis=0)
    assert abs(mb - 2.0 / 3.0) < 1e-12
    assert abs(vb - 2.0 / 9.0) < 1e-12

    # 2D float with NaN and zero-weight column
    d2 = np.array([[1.0, np.nan, 5.0], [3.0, np.nan, 9.0], [np.nan, np.nan, 13.0]])
    w2 = np.array([[1.0], [3.0], [100.0]])  # broadcast over columns!
    m2, v2 = weighted_mean_and_var(d2, w2, axis=0)
    # Col 0: (1*1 + 3*3)/(1+3) = 2.5, var = (1*2.25 + 3*0.25)/4 = 0.75
    # Col 1: all NaN -> NaN
    # Col 2: (1*5 + 3*9 + 100*13)/104 = 1332/104
    exp_m2 = 1332.0 / 104.0
    exp_v2 = (1.0 * (5.0 - exp_m2) ** 2 + 3.0 * (9.0 - exp_m2) ** 2 + 100.0 * (13.0 - exp_m2) ** 2) / 104.0
    assert abs(m2[0] - 2.5) < 1e-12 and abs(v2[0] - 0.75) < 1e-12
    assert np.isnan(m2[1]) and np.isnan(v2[1])
    assert abs(m2[2] - exp_m2) < 1e-12 and abs(v2[2] - exp_v2) < 1e-12


def test_oracle_rejects():
    with pytest.raises(ValueError):
        weighted_mean_and_var([1.0, 2.0], [1.0, -0.5])
    with pytest.raises(ValueError):
        weighted_mean_and_var([1.0, 2.0], [1.0, np.inf])
