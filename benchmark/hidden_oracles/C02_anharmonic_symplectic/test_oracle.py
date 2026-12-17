"""Independent hidden oracle for symplectic anharmonic oscillator."""
import math
import numpy as np
import pytest

from src.solver import integrate_anharmonic_oscillator


def test_oracle_long_horizon_perturbed_params():
    # 10,000 steps with non-textbook parameters k=1.73, beta=0.89
    x, v, e = integrate_anharmonic_oscillator(1.35, -0.45, 1.73, 0.89, 0.015, 10000)
    assert x.shape == (10001,) and v.shape == (10001,) and e.shape == (10001,)
    rel = np.abs(e - e[0]) / abs(e[0])
    assert float(np.max(rel)) < 6.0e-4
    # Verify no secular drift: second half max error should not dramatically exceed first half
    assert float(np.max(rel[5000:])) < 1.2 * float(np.max(rel[:5000])) + 1e-12


def test_oracle_exact_time_reversibility():
    xf, vf, _ = integrate_anharmonic_oscillator(1.4, 0.7, 1.73, 0.89, 0.02, 1000)
    xb, vb, _ = integrate_anharmonic_oscillator(float(xf[-1]), float(vf[-1]), 1.73, 0.89, -0.02, 1000)
    assert abs(float(xb[-1]) - 1.4) < 1e-10
    assert abs(float(vb[-1]) - 0.7) < 1e-10


def test_oracle_harmonic_limit_and_rejects():
    x, _, _ = integrate_anharmonic_oscillator(0.8, 0.0, 4.0, 0.0, 0.005, 314)
    assert abs(float(x[-1]) - 0.8 * math.cos(2.0 * 0.005 * 314)) < 1e-4
    with pytest.raises(ValueError):
        integrate_anharmonic_oscillator(1.0, 0.0, 0.0, 0.0, 0.01, 10)
    with pytest.raises(ValueError):
        integrate_anharmonic_oscillator(1.0, 0.0, 1.0, -0.1, 0.01, 10)
