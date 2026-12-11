# DESIGN.md — Physical Model & Numerical Choices (`advection-1d`)
- **Task**: 1D Periodic Hyperbolic Linear Advection (`advection-1d`) | **Mode**: Open | **Approved**: 2026-12-09
- **Governing PDE**:
  $$\frac{\partial u}{\partial t} + c\,\frac{\partial u}{\partial x} = S(x, t), \qquad x \in [0, 1)\ \text{(periodic)},\quad t \in [0, T],\quad c \in \mathbb{R}$$

## 1. Domain, Nondimensionalization & Boundary Rules (`A-01..03`)
- `A-01` (**Grid & CFL**): Uniform periodic grid $x_j = j\Delta x$, $\Delta x = 1/N$ ($N \ge 8$), Courant number $\nu = c\Delta t/\Delta x$. By default, $|\nu| \le 1$ is strictly enforced (`ValueError` otherwise; optional `allow_unstable_cfl=True` allows controlled stability-boundary demonstrations).
- `A-02` (**Schemes**): Conservative 1st-order directional upwind ($c \ge 0$ backward difference, $c < 0$ forward difference) AND conservative 2nd-order Lax–Wendroff with matched $O(\Delta t^2, \Delta x^2)$ Taylor source coupling $\frac{\Delta t}{2}(S^n + S^{n+1}) - \frac{\Delta t\,\nu}{4}(S_{i+1}^n - S_{i-1}^n)$.
- `A-03` (**Float64 & Shape Safety**): All inputs cast to `float64`; `source_fn` shape must equal `(N,)` (no silent 2D broadcasting); non-finite values raise `ValueError`.

## 2. Out of Scope
- Nonlinear conservation laws (Burgers/Euler shocks), slope-limited TVD/WENO flux limiters, and inflow/outflow open boundaries are out of scope for this task.

## 3. Target Verification Plan
1. `PC-01` (`Code-Verif` + `Soln-Verif`): 3-grid smooth MMS refinement ($N = 64, 128, 256$ at fixed $\nu = 0.5$) verifying $O(h^1)$ upwind, $O(h^2)$ Lax–Wendroff, and exact-solution-free ASME V&V 20 `GCI_fine`.
2. `PC-02` (`Code-Verif`): Exact CFL stability barrier ($|\nu|=1.05$ raises by default and blows up Nyquist modes when forced; $|\nu|=0.95$ stays bounded; bidirectional $c = \pm 1$ exact shift at $|\nu|=1$).
3. `PC-03` (`Code-Verif`): Exact discrete mass conservation $\sum u_j \Delta x$ to float64 precision (`rtol=1e-13`).
4. `PC-04` (`Code-Verif`): Non-smooth discontinuous top-hat profile verifying Godunov's theorem (upwind TVD/monotone in $[0, 1]$ vs. Lax–Wendroff dispersive Gibbs oscillation).
