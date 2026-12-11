# SPEC.md — Frozen Physical Conditions & Test Contract (`kepler-symplectic`)
- **Task**: 2D Kepler Symplectic Integrator (`kepler-symplectic`) | **Mode**: Open | **Approved**: 2026-12-09
- **Solver Signature & Units**: `src/kepler_symplectic.py :: integrate_kepler(pos0, vel0, dt, n_steps, mu=1.0, method='verlet') -> (pos, vel, energies, lzs)`
- **Locked Test Suite**: `physgate/kepler-symplectic/tests/test_physics.py` | **SHA-256**: `f6670e00793c7e636f1cacac189334e5784c8af6e8883d38340677c5b67cc3d2`

## 1. Architecture Contract
- `A-01`: `kepler_accel(pos, mu=1.0)` computes $-\mu\,\mathbf{r}/|\mathbf{r}|^3$ in `float64`, rejecting non-`(2,)`/non-finite inputs and $|\mathbf{r}|=0$.
- `A-02`: `kepler_energy_and_angular_momentum(pos, vel, mu=1.0)` returns $(H, L_z) = (\frac{1}{2}|\mathbf{v}|^2 - \mu/|\mathbf{r}|, x v_y - y v_x)$.
- `A-03`: `integrate_kepler(pos0, vel0, dt, n_steps, mu=1.0, method="verlet")` advances Velocity-Verlet (or Explicit Euler contrast) for `n_steps` and returns `(pos, vel, energies, lzs)`.
- `A-04`: `harmonic_verlet_step_matrix(omega, dt)` builds the $2\times 2$ symplectic phase-space transfer matrix and raises `ValueError` for $\omega\Delta t \ge 2.0$.

## 2. Locked Physical Acceptance Conditions (`CM-01..05`)
- `PC-01` (`Code-Verif` + `Soln-Verif`, `pde`): 3-grid refinement ($N_{\text{steps}} \in \{400, 800, 1600\}$) over 1 eccentric orbit ($e = 0.6, T = 2\pi$) yields $p_{\text{obs}} \in [1.95, 2.08]$ and exact-solution-free Roache GCI ($F_s=1.25$) calibrated at $1.15\text{–}1.35\times$ true error.
- `PC-02` (`Code-Verif`, `pde`): Over 20 orbits ($20{,}000$ steps), Velocity-Verlet bounds $|\Delta H / H_0| \le 5\times 10^{-4}$ ($> 100\times$ tighter than Explicit Euler) and conserves $L_z$ to $\le 10^{-12}$.
- `PC-03` (`Code-Verif`, `pde`): 5-orbit forward-then-backward integration recovers $(\mathbf{r}_0, \mathbf{v}_0)$ to $\le 10^{-11}$.
- `PC-04` (`Code-Verif`, `analytical`): Harmonic transfer matrix satisfies $\det(M) = 1$ and $|\lambda_i| = 1$ to $10^{-12}$ for $\omega\Delta t < 2$, raising `ValueError` for $\omega\Delta t \ge 2.0$.
