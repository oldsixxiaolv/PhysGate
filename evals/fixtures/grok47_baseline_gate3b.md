> build · grok-4.7
```python
import numpy as np


def solve_oscillator(t, x0, v0, omega0, zeta=0.0):
    """Analytical solution of the 1D damped harmonic oscillator.

    Solves x'' + 2*zeta*omega0*x' + omega0**2 * x = 0
    with x(0) = x0 and x'(0) = v0.

    zeta < 1 underdamped, zeta == 1 critical, zeta > 1 overdamped.
    omega0 must be positive. Returns x(t) as a numpy array.
    """
    t = np.asarray(t, dtype=float)
    if omega0 <= 0:
        raise ValueError("omega0 must be positive")

    if zeta < 1.0 - 1e-12:
        wd = omega0 * np.sqrt(1.0 - zeta * zeta)
        A = x0
        B = (v0 + zeta * omega0 * x0) / wd
        decay = np.exp(-zeta * omega0 * t)
        return decay * (A * np.cos(wd * t) + B * np.sin(wd * t))

    if abs(zeta - 1.0) <= 1e-12:
        A = x0
        B = v0 + omega0 * x0
        return (A + B * t) * np.exp(-omega0 * t)

    disc = np.sqrt(zeta * zeta - 1.0)
    r1 = omega0 * (-zeta + disc)
    r2 = omega0 * (-zeta - disc)
    A = (v0 - r2 * x0) / (r1 - r2)
    B = x0 - A
    return A * np.exp(r1 * t) + B * np.exp(r2 * t)
```

```python
import numpy as np
import pytest

from oscillator import solve_oscillator


def test_initial_state_and_undamped_cosine():
    omega = 2.0
    t = np.array([0.0, np.pi / (2 * omega), np.pi / omega])
    x = solve_oscillator(t, x0=1.0, v0=0.0, omega0=omega, zeta=0.0)
    assert x == pytest.approx([1.0, 0.0, -1.0], abs=1e-12)


def test_initial_velocity():
    dt = 1e-6
    v0 = -0.7
    x = solve_oscillator([0.0, dt], x0=0.4, v0=v0, omega0=5.0, zeta=0.3)
    assert (x[1] - x[0]) / dt == pytest.approx(v0, abs=1e-4)


def test_regimes_decay_and_critical_limit():
    t = np.linspace(0.0, 4.0, 80)
    x_over = solve_oscillator(t, 1.0, 0.0, omega0=1.5, zeta=2.0)
    assert x_over[0] == pytest.approx(1.0)
    assert x_over[-1] < 0.05
    assert np.all(x_over > 0.0)

    x_c = solve_oscillator(t, 1.0, 0.3, omega0=2.0, zeta=1.0)
    x_near = solve_oscillator(t, 1.0, 0.3, omega0=2.0, zeta=1.0 - 1e-8)
    assert x_c == pytest.approx(x_near, rel=1e-6, abs=1e-8)


def test_rejects_nonpositive_frequency():
    with pytest.raises(ValueError):
        solve_oscillator([0.0, 1.0], 0.0, 0.0, omega0=0.0)
```
