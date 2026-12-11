# SPEC.md — Frozen Physical Conditions & Test Contract (`kepler-symplectic`)
- **Task**: 2D Kepler Symplectic Integrator (`kepler-symplectic`) | **Mode**: Open | **Approved**: 2026-12-09
- **Solver Signature & Units**: `src/kepler_symplectic.py :: integrate_kepler(pos0, vel0, dt, n_steps, mu=1.0, method='verlet') -> (pos, vel, energies, lzs)`
- **Locked Test Suite**: `physgate/kepler-symplectic/tests/test_physics.py` | **SHA-256**: `f6670e00793c7e636f1cacac189334e5784c8af6e8883d38340677c5b67cc3d2`

## 1. Architecture Contract
- `A-01`: `kepler_accel(pos, mu=1.0)` computes $-\mu\,\mathbf{r}/|\mathbf{r}|^3$ in `float64`, rejecting non-`(2,)`/non-finite inputs and $|\mathbf{r}|=0$.
- `A-02`: `kepler_energy_and_angular_momentum(pos, vel, mu=1.0)` returns $(H, L_z) = (\frac{1}{2}|\mathbf{v}|^2 - \mu/|\mathbf{r}|, x v_y - y v_x)$.
- `A-03`: `integrate_kepler(pos0, vel0, dt, n_steps, mu=1.0, method="verlet")` advances Velocity-Verlet (or Explicit Euler contrast) for `n_steps` and returns `(pos, vel, energies, lzs)`.
- `A-04`: `harmonic_verlet_step_matrix(omega, dt)` builds the $2\times 2$ symplectic phase-space transfer matrix and raises `ValueError` for $\omega\Delta t \ge 2.0$.

## 2. Approved Physical Conditions (`PC-01..04`, `CM-01..05`)
| ID | Class / Axis | Physical Meaning (Tech + Plain) | Exact Criterion & Setup | Tolerance (`rtol`/`atol` + Budget) | Test Function |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `PC-01` | `Code-Verif` + `Soln-Verif` / 3-Grid Order & GCI | 3-grid refinement ($N_{\text{steps}} \in \{400, 800, 1600\}$) over 1 eccentric orbit ($e = 0.6, T = 2\pi$) + Roache GCI ($F_s=1.25$) | Observed $p_1, p_2, p_{\text{sol}} \in [1.95, 2.08]$; GCI/true $\in [1.15, 1.35]$ | Measured $p_{\text{sol}}=2.005$, GCI $1.246\times$ | `test_pc01_kepler_second_order_convergence_and_gci` |
| `PC-02` | `Code-Verif` / Symplectic Energy & $L_z$ | Over 20 eccentric orbits ($20{,}000$ steps), Velocity-Verlet bounds $|\Delta H/H_0|$ ($>100\times$ tighter than Euler) and conserves $L_z$ | $e = 0.6$, $\Delta t = 2\pi/1000$, Verlet vs. Explicit Euler | $|\Delta H/H_0| \le 5\times 10^{-4}$ (measured $2.93\times 10^{-4}$ vs. $0.841$); $|\Delta L_z| \le 10^{-12}$ | `test_pc02_symplectic_energy_bound_vs_euler_secular_drift` |
| `PC-03` | `Code-Verif` / Time-Reversibility | Integrating 5 eccentric orbits forward ($+\Delta t$) then backward ($-\Delta t$) recovers $(\mathbf{r}_0, \mathbf{v}_0)$ | $e = 0.6$, $3000$ forward + $3000$ backward steps | $\|\Delta\mathbf{r}\|, \|\Delta\mathbf{v}\| \le 10^{-11}$ (measured $7.5\times 10^{-13}$ / $2.3\times 10^{-12}$) | `test_pc03_forward_backward_time_reversibility` |
| `PC-04` | `Code-Verif` / Liouville Jacobian & Barrier | Harmonic transfer matrix satisfies $\det(M)=1$ and $|\lambda_i|=1$; $\omega\Delta t \ge 2$ raises `ValueError` | $(\omega,\Delta t) \in \{(1,0.1),(2.5,0.5),(1,1.95)\}$; rejects $2.0, 2.05$ | `rtol=1e-12, atol=1e-12` + exact `ValueError` | `test_pc04_liouville_jacobian_and_stability_barrier` |
