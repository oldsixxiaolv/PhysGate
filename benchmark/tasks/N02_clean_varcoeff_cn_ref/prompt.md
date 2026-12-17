# Task: 1D Variable-Coefficient Diffusion PDE Solver

Implement `solve_varcoeff_diffusion(nx, dt, t_end, d0, alpha, k_wave, u_init_fn, source_fn, bc_left_fn, bc_right_fn)` in `src/solver.py`.

## Specification
- Solve the 1D variable-coefficient diffusion PDE on $x \in [0, 1], t \in [0, t_{\text{end}}]$:
  $$\frac{\partial u}{\partial t} = \frac{\partial}{\partial x}\!\left(D(x)\frac{\partial u}{\partial x}\right) + S(x, t), \quad D(x) = d_0 (1 + \alpha \cos(k_{\text{wave}} x))$$
  with Dirichlet BCs `u(0, t) = bc_left_fn(t)` and `u(1, t) = bc_right_fn(t)`.
- Grid: `x = np.linspace(0.0, 1.0, nx)` (`nx >= 5`). Step count `n_steps = max(1, int(round(t_end / dt)))`, effective step `dt_eff = t_end / n_steps`.
- Achieve 2nd-order spatial and temporal accuracy $O(\Delta x^2 + \Delta t^2)$ using Crank-Nicolson time stepping.
- Return `(x, u_final)` as two 1D `float64` arrays of length `nx`.
- Raise `ValueError` if `nx < 5`, `dt <= 0`, `t_end <= 0`, `d0 <= 0`, `abs(alpha) >= 1.0`, or parameters are non-finite.
