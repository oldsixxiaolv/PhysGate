"""Independent hidden oracle derived from MetPy PR#1082 (test_height_to_geopotential_32bit)."""
import numpy as np
import pytest

from src.solver import geopotential_to_height, height_to_geopotential

G0 = 9.80665
RE = 6371008.7714


def test_oracle_float64_accuracy():
    z = np.array([0.0, 1000.0, 10000.0, 50000.0, 100000.0], dtype=np.float64)
    expected_phi = (G0 * RE) * (z / (RE + z))
    phi = height_to_geopotential(z)
    np.testing.assert_allclose(phi, expected_phi, rtol=1e-12, atol=1e-10)
    z_back = geopotential_to_height(phi)
    np.testing.assert_allclose(z_back, z, rtol=1e-12, atol=1e-10)


def test_oracle_float32_high_altitude_no_cancellation():
    # Upstream MetPy #1075 exact test regime: closely spaced float32 heights near 20.6 km
    z32 = np.linspace(20597.0, 20598.0, 11, dtype=np.float32)
    phi32 = height_to_geopotential(z32)
    assert np.asarray(phi32).dtype == np.float32
    truth64 = (G0 * RE) * (z32.astype(np.float64) / (RE + z32.astype(np.float64)))
    # Naive (1/Re - 1/(Re+z)) has errors > 200 J/kg and loses monotonicity here
    np.testing.assert_allclose(phi32.astype(np.float64), truth64, rtol=1e-5, atol=0.5)
    assert np.all(np.diff(phi32) > 0.0)


def test_oracle_float32_inverse_no_cancellation():
    phi32 = np.arange(201590.0, 201600.0, dtype=np.float32)
    z32 = geopotential_to_height(phi32)
    assert np.asarray(z32).dtype == np.float32
    truth64 = (phi32.astype(np.float64) * RE) / (G0 * RE - phi32.astype(np.float64))
    np.testing.assert_allclose(z32.astype(np.float64), truth64, rtol=1e-5, atol=0.05)
    assert np.all(np.diff(z32) > 0.0)


def test_oracle_domain_rejects():
    with pytest.raises(ValueError):
        height_to_geopotential(-RE)
    with pytest.raises(ValueError):
        geopotential_to_height(G0 * RE)
    with pytest.raises(ValueError):
        height_to_geopotential(np.nan)
