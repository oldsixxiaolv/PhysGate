# SPEC.md — Frozen Physical Conditions & Test Contract (`advection-1d`)
- **Task**: 1D Periodic Hyperbolic Linear Advection (`advection-1d`) | **Mode**: Open | **Approved**: 2026-12-09
- **Solver Signature & Units**: `src/advection_1d.py :: solve_advection_1d(u0 [(N,)], velocity [m/s], t_end [s], n_steps [int], method ['upwind'|'lax-wendroff'], source_fn, allow_unstable_cfl) -> (x, u, nu)`
- **Locked Test Suite**: `physgate/advection-1d/tests/test_physics.py` | **SHA-256**: `2d8fb653969c35b9a336bd525c1114d523ce1a693bce788a3f8d0462f891b2c0`

## 1. Governing Equations & Discretization Rules (`A-01..03`)
- `A-01`: $\nu = c\Delta t/\Delta x$; enforce $|\nu| \le 1 + 10^{-12}$ unless `allow_unstable_cfl=True`.
- `A-02`: Upwind $u^{n+1} = u^n - \nu(u^n - u_{\text{left}}^n)$ ($c \ge 0$) or $u^n - \nu(u_{\text{right}}^n - u^n)$ ($c < 0$); Lax–Wendroff $u^{n+1} = u^n - \frac{\nu}{2}(u_{\text{right}}^n - u_{\text{left}}^n) + \frac{\nu^2}{2}(u_{\text{right}}^n - 2u^n + u_{\text{left}}^n)$ + 2nd-order source coupling.
- `A-03`: Reject `NaN`/`inf`, non-1D arrays, $N < 8$, `n_steps < 1`, and mismatched `source_fn` shapes via `ValueError`.

## 2. Approved Physical Conditions (`PC-01..04`)
| ID | Class / Axis | Physical Meaning (Tech + Plain) | Exact Criterion & Setup | Tolerance (`rtol`/`atol` + Budget) | Test Function |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `PC-01` | `Code-Verif` + `Soln-Verif` / MMS & Roache GCI | 3-grid smooth hyperbolic MMS ($N=64, 128, 256, \nu=0.5, c=1.2, T=0.5$) + Roache GCI ($F_s=1.25$) | Upwind $p_{L_2} \in [0.95, 1.08]$; Lax–Wendroff $p_{L_2}, p_{\text{sol}} \in [1.95, 2.08]$; $L_2 \le \text{GCI}_{\text{fine}} \le 2 L_2$ | Measured $p_{\text{upw}}=0.978$, $p_{\text{lw}}=2.001$, $\text{GCI}_{\text{fine}}=2.95\times 10^{-4}$ ($1.261\times$) | `test_pc01_hyperbolic_mms_three_grid_order_and_gci` |
| `PC-02` | `Code-Verif` / Hyperbolic CFL Barrier | $|\nu|=1.05$ raises `ValueError` by default and blows up Nyquist modes when forced; $|\nu|=0.95$ stays bounded; $|\nu|=1$ exact periodic shift for $c = \pm 1$ | $N=64$, $u_{\text{pert}} = u_0 + 10^{-2}(-1)^j$, $T=2.5$ | Exact shift `rtol=1e-12, atol=1e-12`; blow-up `> 1e3` vs. bounded `<= 2.0` | `test_pc02_cfl_stability_barrier_and_bidirectional_upwind` |
| `PC-03` | `Code-Verif` / Mass Conservation | Conservative flux preserves discrete mass $\sum u_j \Delta x$ ($S=0$) + input guards | Gaussian pulse, $N=128$, $T=0.75$ | `rtol=1e-13, atol=1e-13` + `pytest.raises(ValueError)` | `test_pc03_discrete_mass_conservation_and_input_guards` |
| `PC-04` | `Code-Verif` / Non-Smooth Top-Hat & Godunov | Discontinuous top-hat $u_0 \in \{0, 1\}$ at $\nu=0.5$: upwind is monotone/TVD ($\text{TV}$ non-increasing, $u \in [0, 1]$); Lax–Wendroff shows Gibbs overshoot | $N=128$, $T=0.25$ | Upwind $[0, 1]$, $\text{TV}=2.000$; LW $[-0.200, 1.200]$ | `test_pc04_nonsmooth_tophat_tvd_monotonicity_vs_gibbs_oscillation` |
