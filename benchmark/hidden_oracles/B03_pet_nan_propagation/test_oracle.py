"""Independent hidden oracle matching xclim PR#2449 NaN-preservation semantics."""
import numpy as np
import pytest

from src.solver import potential_evapotranspiration_da02


def test_oracle_exact_formula_and_clamps():
    tn = np.array([10.0, 20.0, 15.0, -25.0, 12.0])
    tx = np.array([26.0, 18.0, 16.0, -18.0, 22.0])
    pr = np.array([4.0, 0.0, 100.0, 0.0, 0.0])
    ra = np.array([32.0, 30.0, 28.0, 15.0, 0.0])
    got = potential_evapotranspiration_da02(tn, tx, pr, ra)

    exp0 = 0.0013 * 0.408 * 32.0 * (18.0 + 17.0) * ((16.0 - 0.0123 * 4.0) ** 0.76)
    np.testing.assert_allclose(got, [exp0, 0.0, 0.0, 0.0, 0.0], rtol=1e-12, atol=1e-12)


def test_oracle_strict_nan_preservation_and_unbiased_nanmean():
    # 5 stations: 2 valid, 3 missing (missing in different inputs)
    tn = np.array([12.0, np.nan, 12.0, 12.0, 12.0])
    tx = np.array([28.0, 28.0, np.nan, 28.0, 28.0])
    pr = np.array([2.0, 2.0, 2.0, np.nan, 2.0])
    ra = np.array([35.0, 35.0, 35.0, 35.0, 35.0])
    got = potential_evapotranspiration_da02(tn, tx, pr, ra)
    assert np.isfinite(got[0]) and np.isfinite(got[4])
    assert np.all(np.isnan(got[1:4]))
    # Climate mean across non-missing stations MUST equal single valid value (buggy 0-fill cuts mean by 60%!)
    assert abs(float(np.nanmean(got)) - float(got[0])) < 1e-12


def test_oracle_rejects():
    with pytest.raises(ValueError):
        potential_evapotranspiration_da02(10.0, 20.0, -0.1, 25.0)
    with pytest.raises(ValueError):
        potential_evapotranspiration_da02(10.0, 20.0, 0.0, -0.1)
