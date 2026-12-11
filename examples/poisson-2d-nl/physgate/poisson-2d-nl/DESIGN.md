# DESIGN.md — Physical Model & Numerical Choices (`poisson-2d-nl`)
- **Task**: 2D Nonlinear Reaction-Diffusion / Cubic Poisson PDE (`poisson-2d-nl`) | **Mode**: Open | **Approved**: 2026-12-09
- **Governing PDE**:
  $$-\nabla^2 u + \beta\,u^3 = S(x, y), \qquad (x, y) \in [0, 1]^2,\quad \beta \ge 0,\quad u|_{\partial\Omega} = g(x, y)$$

## 1. Domain, Discretization & Nonlinear Solver Rules (`A-01..03`)
- `A-01` (**2D 5-Point Stencil**): Uniform or anisotropic Cartesian grid $(n_x \ge 5, n_y \ge 5)$ with independent spacings $h_x = 1/(n_x-1), h_y = 1/(n_y-1)$ and `meshgrid(..., indexing="xy")`. Strong Dirichlet BCs pinned on all 4 edges.
- `A-02` (**Exact Newton–Raphson Linearization**): Nonlinear residual $F(u) = -\nabla_h^2 u + \beta u^3 - S$ and exact analytical Jacobian $J(u) = -\nabla_h^2 + 3\beta\,\text{diag}(u^2)$, solved in `float64` until $\|F(u^{(k)})\|_\infty \le \text{tol}$ (returning the full residual history `history` so iterative error is strictly separated from spatial discretization error).
- `A-03` (**Coercivity & Input Guards**): Reject $\beta < 0$, $n_x < 5$ or $n_y < 5$, $\text{tol} \le 0$, non-finite arrays, shape mismatches, or non-convergence via `ValueError`.

## 2. Out of Scope
- Non-coercive ($\beta < 0$) bifurcation branches, Neumann/Robin boundaries, and sparse iterative Krylov/multigrid preconditioners for $N \gg 100$ are out of scope for this task.

## 3. Target Verification Plan
1. `PC-01` (`Code-Verif` + `Soln-Verif`): 2D 3-grid refinement ($N=11, 21, 41, \beta=4.0$) with true $h$-weighted $L_2$ integral norm verifying $p_{L_2}, p_{L_\infty}, p_{\text{sol}} \approx 2.00$, nonlinear residual separation ($\|F\|_\infty \le 10^{-11}$ and $\le 10^{-6}\|e\|_{L_2}$), and 2D Roache GCI ($F_s=1.25$).
2. `PC-02` (`Code-Verif`): Exact quadratic Newton convergence ($\le 6$ iterations to $10^{-11}$, final drop $< 10^{-4}\times$ previous) on an anisotropic 2D grid ($n_x=17, n_y=25, \beta=6.0$).
3. `PC-03` (`Code-Verif`): Linear limit ($\beta = 0$) solves exact harmonic/linear field $u = 2x - 3y + 1$ in 1 Newton step to `rtol=1e-12`, plus coercive & shape guards.
