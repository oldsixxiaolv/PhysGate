# SPEC.md — Frozen Physical Conditions & Test Contract (`poisson-2d-nl`)
- **Task**: 2D Nonlinear Reaction-Diffusion PDE (`poisson-2d-nl`) | **Mode**: Open | **Approved**: 2026-12-09
- **Solver Signature & Units**: `src/poisson_2d_nl.py :: solve_nonlinear_poisson_2d(nx [int], ny [int], beta [-], bc_fn, source_fn, tol [-], max_iter [int], u_init) -> (X, Y, U, residual_history)`
- **Locked Test Suite**: `physgate/poisson-2d-nl/tests/test_physics.py` | **SHA-256**: `84fba1399024dcfb709ae5c14531e3f0c8bfe0f8f64eba3545540fdff67fd1eb`

## 1. Governing Equations & Linearization Rules (`A-01..03`)
- `A-01`: 2D 5-point $-\nabla_h^2 u$ with independent $h_x, h_y$ and pinned 4-edge Dirichlet BCs.
- `A-02`: Exact Newton–Raphson with $F(u) = -\nabla_h^2 u + \beta u^3 - S$ and $J(u) = -\nabla_h^2 + 3\beta\,\text{diag}(u^2)$; return `residual_history` (`||F(u^(k))||_inf`) and raise `ValueError` if not converged.
- `A-03`: Reject `nx < 5`, `ny < 5`, `beta < 0`, `tol <= 0`, non-finite arrays, and shape mismatches via `ValueError`.

## 2. Approved Physical Conditions (`PC-01..03`)
| ID | Class / Axis | Physical Meaning (Tech + Plain) | Exact Criterion & Setup | Tolerance (`rtol`/`atol` + Budget) | Test Function |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `PC-01` | `Code-Verif` + `Soln-Verif` / 2D MMS & Roache GCI | 2D 3-grid refinement ($N=11, 21, 41, \beta=4.0$) using true $h$-weighted $L_2$ norm, separating nonlinear residual from spatial error + 2D Roache GCI ($F_s=1.25$) | $p_{L_2}, p_{L_\infty}, p_{\text{sol}} \in [1.95, 2.08]$; $p_{\text{bnd}} \ge 1.95$; $\|F\|_\infty \le 10^{-11}, \le 10^{-6} L_2$; $L_2 \le \text{GCI} \le 2 L_2$ | Measured $p_{L_2}=2.0004$, $p_{\text{sol}}=2.0021$, $\text{GCI}=2.347\times 10^{-4}$ ($1.248\times$), $\|F\|_\infty=1.02\times 10^{-12}$ | `test_pc01_2d_nonlinear_mms_three_grid_order_and_roache_gci` |
| `PC-02` | `Code-Verif` / Quadratic Newton & Anisotropic Grid | Exact Jacobian achieves quadratic convergence ($\le 6$ iters to $10^{-11}$, $>10^4\times$ terminal drop) on anisotropic $17\times 25$ grid | $n_x=17, n_y=25, \beta=6.0$ | `len(hist) <= 6`, `hist[-1] <= 1e-11`, `hist[-1] < 1e-4 * hist[-2]` | `test_pc02_quadratic_newton_convergence_and_anisotropic_grid` |
| `PC-03` | `Code-Verif` / Linear Limit & Guards | $\beta=0$ reproduces exact $u=2x-3y+1$ in 1 Newton step; illegal inputs raise | $n_x=11, n_y=13, \beta=0.0$ | `rtol=1e-12, atol=1e-12` + `pytest.raises(ValueError)` | `test_pc03_linear_limit_and_coercive_input_guards` |
