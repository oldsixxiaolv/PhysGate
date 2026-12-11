# Empirical Breaker Audit Report (`AUDIT_REPORT.md`)
> **Examiner**: Host Blank Sub-Agent (Sections 1–3 Imported by `gate.py audit-import` + Machine-Verified Receipts)
> **Mode / Engine / Round**: Open · Engine `[1]` · Round 1
> **Solver & Locked Test SHA-256**: `src/poisson_2d_nl.py (24977f1f3f44...)` | `physgate/poisson-2d-nl/tests/test_physics.py (84fba1399024...)`

## 1. Mutation Alarm Check (`gate.py mutate-check` — 3 Nonlinear 2D Physics Kills)
| Mutant | Injected Physics Defect + Diff Summary | `pytest` | Verdict (`Killed` ✅ / `Survived` ❌) | Missing Check Exposed |
| :--- | :--- | :---: | :---: | :--- |
| `M1` | Subtle 6.7% error in nonlinear Jacobian (`d(beta u^3)/du`): `- 3.0 * beta * (u_int.reshape(m) ** 2)` / `+ 2.8 * beta * (u_int.reshape(m) ** 2)` | `FAILED` (`test_pc02`, degrades Newton to linear rate) | **Killed** ✅ | None |
| `M2` | Reuse isotropic `hx` for `y`-spacing: `- inv_hy2 = 1.0 / (hy * hy)` / `+ inv_hy2 = 1.0 / (hx * hx)` | `FAILED` (`test_pc02`, anisotropic $17\times 25$ grid fails) | **Killed** ✅ | None |
| `M3` | Halve nonlinear cubic coupling (`0.5 * beta`): `- beta * (u_int ** 3)` / `+ 0.5 * beta * (u_int ** 3)` (with matching Jacobian) | `FAILED` (`test_pc01`, `test_pc02`) | **Killed** ✅ | None |

### 1.1 Machine-Verified Mutation Re-Execution Receipt (`gate.py audit-import`)
| Solver | Diff SHA-256 (12) | Mutated Line(s) | `pytest` RC | Live Verdict |
| :--- | :---: | :---: | :---: | :---: |
| `src/poisson_2d_nl.py` | `8332390e55f2` | `35` | `1` | **KILLED** |
| `src/poisson_2d_nl.py` | `34c9fe82d7f2` | `22` | `1` | **KILLED** |
| `src/poisson_2d_nl.py` | `1c43aaae84be` | `29,35` | `1` | **KILLED** |

## 2. Neutral Examiner's Tricky Exam Cases (`exam_tricky_cases.py`)
| Exam ID | Demanding Legal Regime | Invariants Checked | Measured Residual | Status |
| :--- | :--- | :--- | :--- | :---: |
| `EX-01` | 2D 3-grid nonlinear MMS ($N=11, 21, 41, \beta=4.0$, true $h$-weighted $L_2$) | $p_{L_2}=2.0004$, $p_{L_\infty}=1.9995$, $p_{\text{bnd}}=2.9942$, $p_{\text{sol}}=2.0021$, Roache GCI $=2.347\times 10^{-4}$ ($1.248\times$ MMS truth) | $\|F\|_\infty = 1.02\times 10^{-12}$ ($>10^8\times$ below $L_2$) | **PASS** ✅ |
| `EX-02` | Anisotropic $17\times 25$ grid ($\beta=6.0$) | Quadratic Newton convergence in 6 evaluations (`769.9 -> ... -> 1.02e-12`), terminal drop $< 10^{-4}\times$ | $\|F\|_\infty \le 10^{-11}$ | **PASS** ✅ |
| `EX-03` | Linear limit ($\beta=0$, $u=2x-3y+1$) & non-coercive $\beta=-1$ guard | Exact 1-step solve to `rtol=1e-12`; illegal inputs raise `ValueError` | `< 1e-12` | **PASS** ✅ |

### 2.1 Machine-Verified Tricky Exam Receipt (`gate.py audit-import`)
- Re-executed `exam_tricky_cases.py` live against staged solver: **1 passed in 0.06s** (`rc=0`).

## 3. Independent Cross-Check (`gate.py cross-check --tier pde`)
- **Comparison**: 2D Newton–Raphson solver vs. exact MMS analytical field at $41\times 41$ (`rtol=1e-3, atol=1e-3`): $h$-weighted $L_2 = 1.880\times 10^{-4}$, nonlinear residual $\|F\|_\infty = 1.02\times 10^{-12}$, `verdict = PASS`.

## 4. Stage 6 Human Ruling & Post-Fix Choice
- **Ruling**: All 3 nonlinear 2D physics mutants killed, 2D $O(h^2)$ MMS & Roache GCI ($F_s=1.25$) verified, nonlinear Newton residual cleanly separated ($>10^8\times$) from spatial discretization error, and anisotropic $h_x \ne h_y$ scaling verified with zero solver edits required.
- **Verification**: `gate.py verify-spec physgate/poisson-2d-nl/SPEC.md --project examples/poisson-2d-nl` = `ok` (`84fba1399024...`); `gate.py test --project examples/poisson-2d-nl` = `3 passed`.
- **Human Choice**: `[1]` Pass directly to Stage 7 (`🛑 STOP GATE 5`).

## 5. Stage 7 (STOP GATE 5) Human Closure Sign-Off

### 5.1 Equation-to-`file:line` Map
| `SPEC.md` Rule | Code Location | Executed Expression |
| :--- | :--- | :--- |
| `A-01` (2D 5-point Laplacian & residual) | `src/poisson_2d_nl.py:26-30` | `neg_lap = (2.0 * u_full[1:-1, 1:-1] - u_full[1:-1, :-2] - u_full[1:-1, 2:]) * inv_hx2 + ...; res_2d = neg_lap + beta * (u_int ** 3) - rhs_int` |
| `A-02` (Exact Jacobian $J(u)$) | `src/poisson_2d_nl.py:36` | `jac[idx, idx] = 2.0 * (inv_hx2 + inv_hy2) + 3.0 * beta * (u_int.reshape(m) ** 2)` |
| `A-02` (Newton–Raphson step & convergence) | `src/poisson_2d_nl.py:107-112` | `r_inf = float(np.max(np.abs(res))); delta = np.linalg.solve(jac, -res); u[1:-1, 1:-1] += delta.reshape(ny - 2, nx - 2)` |

### 5.2 7-Column Library & Built-In Behavior Table
| Call | `file:line` | Axis / Dim | Sign / Normalization | Boundary Stencil | dtype / Method & Defaults | NaN / Extrapolation Behavior |
| :--- | :---: | :---: | :--- | :--- | :--- | :--- |
| `np.meshgrid(x, y, indexing="xy")` | `src/poisson_2d_nl.py:80` | 2D `(ny, nx)` | Axis 0 is `y`, axis 1 is `x` (`indexing="xy"`) | Includes all 4 Dirichlet edges | Explicit `float64` from `np.linspace` | Guarded `nx >= 5, ny >= 5` |
| `np.linalg.solve(jac, -res)` | `src/poisson_2d_nl.py:111` | `(m, m)` / `(m,)` | Dense LU (`float64`), negative residual RHS | Interior unknowns only (`m = (ny-2)*(nx-2)`) | Explicit `float64` (SPD Jacobian for $\beta \ge 0$) | Raises `LinAlgError` if singular; `NaN` blocked upstream |

### 5.3 Residual Limitations & Human Confirmation
- Dense Jacobian Newton solve on Cartesian $[0, 1]^2$ with coercive $\beta \ge 0$ and Dirichlet BCs only; sparse Krylov/multigrid and $\beta < 0$ bifurcations are out of scope (`DESIGN.md`).
- **Sealed-Solvers**: `src/poisson_2d_nl.py` (24977f1f3f44d002033c91aac0a3b8a7a35dc44fb132406212ae4db991bf771a)
- **Human-Confirmed: YES** *(Challenge: PG5-9D1C4A7E2B50 · Closure-Digest: PG5SHA256-3c848694eefab5064760b8652d2022a4be411a96eb0a489c1e2a9f5d02b60eeb · Reviewed 2D nonlinear MMS, quadratic Newton history, equation map, and library table; closed `poisson-2d-nl`.)*
