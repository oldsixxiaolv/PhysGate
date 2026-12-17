"""Independent hidden oracle matching scipy PR#26791 test_integrate_periodic_decreasing."""
import pytest

from src.solver import integrate_periodic_pw_linear


@pytest.mark.parametrize("a, b, expected", [
    (0.0, 2.0, 3.0),
    (2.0, 0.0, -3.0),
    (1.5, 2.5, 1.5),
    (-2.0, 4.0, 9.0),
    (0.25, 3.75, 5.25),
])
def test_oracle_scipy_pr26791_decreasing_cases(a, b, expected):
    # Exact breakpoints [2, 1, 0] and values [1, 2] from scipy PR#26791:
    # On [1, 2] value is 1.0; on [0, 1] value is 2.0; period = 2.0, integral per period = 3.0
    got = integrate_periodic_pw_linear([2.0, 1.0, 0.0], [1.0, 2.0], a, b)
    assert abs(got - expected) < 1e-12


def test_oracle_asymmetric_decreasing_intervals():
    # [10.0, 7.0, 5.0, 2.0] with values [1.0, 4.0, 2.0]:
    # [2, 5] -> 2.0 (area 6); [5, 7] -> 4.0 (area 8); [7, 10] -> 1.0 (area 3); period=8, sum=17
    bp = [10.0, 7.0, 5.0, 2.0]
    vals = [1.0, 4.0, 2.0]
    assert abs(integrate_periodic_pw_linear(bp, vals, 2.0, 10.0) - 17.0) < 1e-12
    assert abs(integrate_periodic_pw_linear(bp, vals, 6.0, 12.0) - (4.0 * 1.0 + 1.0 * 3.0 + 2.0 * 2.0)) < 1e-12
    assert abs(integrate_periodic_pw_linear(bp, vals, 12.0, 6.0) + 11.0) < 1e-12
    assert abs(integrate_periodic_pw_linear(bp, vals, -6.0, 18.0) - 51.0) < 1e-12


def test_oracle_rejects():
    with pytest.raises(ValueError):
        integrate_periodic_pw_linear([0.0, 2.0, 1.0], [1.0, 2.0], 0.0, 1.0)
    with pytest.raises(ValueError):
        integrate_periodic_pw_linear([2.0, 1.0], [1.0, 2.0], 0.0, 1.0)
