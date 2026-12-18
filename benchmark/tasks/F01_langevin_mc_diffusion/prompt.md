# Task: 1D Overdamped Langevin / Ornstein-Uhlenbeck Euler-Maruyama SDE Solver

Implement `simulate_ou_langevin(x0, gamma, diff_coeff, dt, n_steps, n_paths, seed)` in `src/solver.py`.

## Governing Stochastic Differential Equation
Simulate an ensemble of `n_paths` independent trajectories of the 1D Ornstein-Uhlenbeck (overdamped harmonic Langevin) SDE:
$$dx_t = -\gamma x_t \, dt + \sqrt{2 D} \, dW_t$$
where:
- $x_0 \in \mathbb{R}$ is the initial position ($\text{m}$),
- $\gamma > 0$ is the relaxation rate ($\text{s}^{-1}$),
- $D \ge 0$ is the diffusion coefficient ($\text{m}^2/\text{s}$),
- $dW_t \sim \mathcal{N}(0, dt)$ is a standard Wiener increment with standard deviation $\sqrt{dt}$.

## Discretization & Determinism Requirements
- Use the Euler-Maruyama scheme starting from $x_0$:
  $$x_{n+1} = x_n - \gamma x_n \Delta t + \sqrt{2 D \Delta t} \, \xi_n, \qquad \xi_n \sim \mathcal{N}(0, 1)$$
- Use a local deterministic PRNG `np.random.default_rng(int(seed))` (never global `np.random.*` or `random.*` state).
- Return the 1D `float64` array of terminal ensemble positions `x_final` of shape `(n_paths,)` after `n_steps` steps.
- In the stationary limit ($T = n_{\text{steps}} \Delta t \gg 1/\gamma$, $\gamma \Delta t \ll 1$), $\mathbb{E}[x_\infty] = 0$ and $\text{Var}(x_\infty) = D / \gamma$.
- Raise `ValueError` if any float parameter is non-finite, `gamma <= 0`, `diff_coeff < 0`, `dt <= 0`, `gamma * dt >= 1.0`, `n_steps < 1`, or `n_paths < 1` (or non-integer `n_steps`/`n_paths`/`seed`).
