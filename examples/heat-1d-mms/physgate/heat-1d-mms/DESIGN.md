# DESIGN.md — Approved Physics Research Design (Task 1)
- **Task**: 1D Diffusion PDE with MMS Verification (`heat-1d-mms`) | **Mode**: Open | **Approved**: 2026-12-09

## 1. Problem & Units
- **Question**: Solve the forced 1D transient diffusion equation $\partial_t u = D\,\partial_{xx} u + S(x, t)$ on $x \in [0, 1]\ \text{m}$ with time-dependent Dirichlet boundaries and report the algebraic linear-solver residual.
- **Inputs & Units**: Initial field $u_0(x)$ (`1D float64`, $\text{K}$), diffusivity $D > 0$ ($\text{m}^2/\text{s}$), horizon $t_{\text{final}} > 0$ ($\text{s}$), steps $N_t \ge 1$, boundary functions $g_0(t), g_1(t)$ ($\text{K}$), optional source $S(x, t)$ ($\text{K/s}$).
- **Outputs & Units**: Grid $x$ ($\text{m}$), final profile $u(x, t_{\text{final}})$ (`float64`, $\text{K}$), maximum algebraic residual $\|R_{\text{alg}}\|_\infty$ ($\text{K}$).

## 2. Human-Decided Assumptions (`A-01..04`)
| ID | Ambiguity / Regime Choice | Human Ruling | Exact Mathematical Realization |
| :--- | :--- | :--- | :--- |
| `A-01` | Spatial & temporal formal accuracy | 2nd-order central space + 2nd-order Crank–Nicolson time | $O(\Delta x^2, \Delta t^2)$ in interior and boundary-adjacent nodes |
| `A-02` | Stiffness regime ($r = D\Delta t/\Delta x^2 \gg 0.5$) | Unconditionally stable implicit tridiagonal solve | Crank–Nicolson Thomas solve in `float64` (never explicit Euler) |
| `A-03` | Source-term time centering | Trapezoidal midpoint $\frac{1}{2}(S^n + S^{n+1})$ | Preserves formal $O(\Delta t^2)$ for time-varying MMS forcing |
| `A-04` | Invalid inputs / array shape mismatch | Raise `ValueError` (never silently broadcast or downcast) | Reject `ndim != 1`, $D \le 0$, non-finite values, or mismatched $S(x,t)$ shapes |

## 3. Dual-Register Design
### 3.1 Technical Specification
- Governing PDE: $\partial_t u = D\,\partial_{xx} u + S(x, t)$, $x \in [0, 1]$, $u(0, t) = g_0(t)$, $u(1, t) = g_1(t)$.
- Discretization: Uniform grid $x_i = i \Delta x$, Crank–Nicolson tridiagonal matrix $(1+r)u_i^{n+1} - \frac{r}{2}(u_{i-1}^{n+1} + u_{i+1}^{n+1}) = (1-r)u_i^n + \frac{r}{2}(u_{i-1}^n + u_{i+1}^n) + \frac{\Delta t}{2}(S_i^n + S_i^{n+1})$ with explicit $\|A u^{n+1} - b\|_\infty$ tracking.
### 3.2 Plain-Language Summary
Heat spreads along a 1 m rod with prescribed endpoint temperatures and an optional internal heat source. Using an implicit midpoint time stepper keeps the simulation accurate to second order and completely stable even for large time steps where explicit steppers explode.

## 4. Rejected Alternatives & Rationale
- **Explicit Forward Euler** — **Why rejected**: Unstable for $r = D\Delta t / \Delta x^2 > 0.5$ and only $O(\Delta t)$ accurate in time.
