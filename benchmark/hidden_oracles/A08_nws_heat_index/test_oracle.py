"""Independent hidden oracle matching US NWS / xclim PR#2464."""
import numpy as np
import pytest

from src.solver import heat_index_nws


def _c2f(c):
    return c * 9.0 / 5.0 + 32.0


def _f2c(f):
    return (f - 32.0) * 5.0 / 9.0


def test_oracle_all_four_nws_regimes():
    # 1. Below thresh (18 C) -> NaN
    # 2. Warm simple branch: 22 C (71.6 F), 40% RH -> Steadman simple
    # 3. Low-RH desert adjustment: 35 C (95 F), 5% RH -> Rothfusz - adj_low
    # 4. High-RH muggy adjustment: 29 C (84.2 F), 92% RH -> Rothfusz + adj_high
    # 5. Hot standard Rothfusz: 36 C (96.8 F), 55% RH
    tc = np.array([18.0, 22.0, 35.0, 29.0, 36.0])
    rh = np.array([60.0, 40.0, 5.0, 92.0, 55.0])
    got = heat_index_nws(tc, rh)
    assert np.isnan(got[0])

    # Expected values computed directly from NWS equations
    t2 = _c2f(22.0)
    exp2 = _f2c(0.5 * (t2 + 61.0 + (t2 - 68.0) * 1.2 + 40.0 * 0.094))

    def roth(t, r):
        return (
            -42.379 + 2.04901523 * t + 10.14333127 * r - 0.22475541 * t * r
            - 0.00683783 * t * t - 0.05481717 * r * r
            + 0.00122874 * t * t * r + 0.00085282 * t * r * r - 0.00000199 * t * t * r * r
        )

    t3 = _c2f(35.0)
    exp3 = _f2c(roth(t3, 5.0) - ((13.0 - 5.0) / 4.0) * np.sqrt((17.0 - abs(t3 - 95.0)) / 17.0))
    t4 = _c2f(29.0)
    exp4 = _f2c(roth(t4, 92.0) + ((92.0 - 85.0) / 10.0) * ((87.0 - t4) / 5.0))
    t5 = _c2f(36.0)
    exp5 = _f2c(roth(t5, 55.0))

    np.testing.assert_allclose(got[1:], [exp2, exp3, exp4, exp5], rtol=1e-9, atol=1e-9)


def test_oracle_switch_boundary_uses_average_with_t():
    # Choose (t_F=81.0, r=10.0): hi_simple=79.27 < 80, BUT (hi_simple + t_F)/2 = 80.135 >= 80 -> MUST use Rothfusz!
    tc = _f2c(81.0)
    got = float(heat_index_nws(tc, 10.0))
    t, r = 81.0, 10.0
    roth = (
        -42.379 + 2.04901523 * t + 10.14333127 * r - 0.22475541 * t * r
        - 0.00683783 * t * t - 0.05481717 * r * r
        + 0.00122874 * t * t * r + 0.00085282 * t * r * r - 0.00000199 * t * t * r * r
    )
    adj = ((13.0 - r) / 4.0) * np.sqrt((17.0 - abs(t - 95.0)) / 17.0)
    exp = _f2c(roth - adj)
    assert abs(got - exp) < 1e-9


def test_oracle_rejects_and_nans():
    assert np.isnan(float(heat_index_nws(np.nan, 50.0)))
    assert np.isnan(float(heat_index_nws(30.0, np.nan)))
    with pytest.raises(ValueError):
        heat_index_nws(30.0, -1.0)
    with pytest.raises(ValueError):
        heat_index_nws(30.0, 101.0)
