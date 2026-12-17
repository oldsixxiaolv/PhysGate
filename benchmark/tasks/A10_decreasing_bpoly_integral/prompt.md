# Task: Periodic Piecewise-Constant Function Integration

Implement `integrate_periodic_pw_linear(breakpoints, seg_values, a, b)` in `src/solver.py`.

## Specification
- A 1D periodic piecewise-constant function $f(x)$ is specified by strictly monotonic `breakpoints` (length `m + 1 >= 2`, increasing or decreasing) and interval values `seg_values` (length `m`), where interval `i` spans between `breakpoints[i]` and `breakpoints[i + 1]` with constant value `seg_values[i]`.
- Outside the fundamental interval, $f(x)$ repeats periodically.
- Return the definite integral $\int_a^b f(x)\,dx$ as a Python `float` for arbitrary finite real `a, b` (including `a > b`, negative limits, and multi-period spans).
- Raise `ValueError` for non-monotonic breakpoints, length mismatch, `< 2` breakpoints, or non-finite inputs.
