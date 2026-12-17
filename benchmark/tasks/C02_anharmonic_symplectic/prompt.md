# Task: Conservative 1D Anharmonic Oscillator Integrator

Implement `integrate_anharmonic_oscillator(x0, v0, k, beta, dt, n_steps)` in `src/solver.py`.

## Specification
- Integrate the Hamiltonian system $H(x, v) = \frac{1}{2}v^2 + \frac{1}{2}kx^2 + \frac{1}{4}\beta x^4$ (`dx/dt = v`, `dv/dt = -k*x - beta*x^3`) for `n_steps` steps of size `dt` (`dt != 0`, positive or negative).
- Return `(x_traj, v_traj, energy_traj)` as three 1D `float64` NumPy arrays of length `n_steps + 1`, starting at `(x0, v0, H(x0, v0))`.
- Must accurately conserve energy over long integration horizons (10,000+ steps) and be suitable for forward/backward integration.
- Raise `ValueError` if `k < 0`, `beta < 0`, `(k == 0 and beta == 0)`, `dt == 0`, `n_steps < 1`, or inputs are non-finite.
