# Empirical Breaker Audit Report (`AUDIT_REPORT.md`)
> **Examiner**: Host Blank Sub-Agent (Sections 1–3 Imported by `gate.py audit-import` + Machine-Verified Receipts)
> **Mode / Engine / Round**: Open · Engine `[1]` · Round 1
> **Solver & Locked Test SHA-256**: `src/diffusion_1d.py (a4c2f6c2a3cf...)` | `physgate/heat-1d-mms/tests/test_physics.py (59b250e566b7...)`

## 1. Mutation Alarm Check (`gate.py mutate-check` Swapped Staged Solver — 3 Physics Kills + 1 Crash Control)
| Mutant | Injected Physics Defect + Diff Summary | `pytest` | Verdict (`Killed` ✅ / `Survived` ❌ / `Invalid` ⚠️) | Missing Check Exposed |
| :--- | :--- | :---: | :---: | :--- |
| `M1` | 1st-order boundary lag: `- rhs[0] += 0.5 * r * g0_np1` / `+ rhs[0] += 0.5 * r * g0_n` | `FAILED` (`test_pc01`, $p_{\text{bnd}}$ degraded) | **Killed** ✅ | None |
| `M2` | Half diffusivity factor: `- r = diffusivity * dt / (dx * dx)` / `+ r = 0.5 * diffusivity * dt / (dx * dx)` | `FAILED` (`test_pc01`, `test_pc03`, `test_pc04`) | **Killed** ✅ | None |
| `M3` | Drop trapezoidal source midpoint: `- s_mid = 0.5 * (S^n + S^{n+1})` / `+ s_mid = S^n` | `FAILED` (`test_pc01`, order drops to $O(\Delta t)$) | **Killed** ✅ | None |
| `M4` | Non-physics crash control: `- return x, u, max_res` / `+ return 1/0, u, max_res` | `ZeroDivisionError` | **Invalid Crash Rejected** ⚠️ | Confirms `mutate-check` blocks crash-before-return kills |

### 1.1 Machine-Verified Mutation Re-Execution Receipt (`gate.py audit-import`)
| Solver | Diff SHA-256 (12) | Mutated Line(s) | `pytest` RC | Live Verdict |
| :--- | :---: | :---: | :---: | :---: |
| `src/diffusion_1d.py` | `c9089bd99a06` | `94` | `1` | **KILLED** |
| `src/diffusion_1d.py` | `4981902d8427` | `60` | `1` | **KILLED** |
| `src/diffusion_1d.py` | `0e0179d6940c` | `97` | `1` | **KILLED** |

## 2. Neutral Examiner's Tricky Exam Cases (`exam_tricky_cases.py`)
| Exam ID | Demanding Legal Regime | Invariants Checked | Measured Residual | Status |
| :--- | :--- | :--- | :--- | :---: |
| `EX-01` | 3-grid MMS refinement ($N = 33, 65, 129$, $D = 0.25$, $t = 0.4$) | $L_2 = (4.139\times 10^{-4}, 1.033\times 10^{-4}, 2.581\times 10^{-5})$, $p_{L_2}=(2.0027, 2.0007)$, $p_{L_\infty}=2.0007$, $p_{\text{bnd}}=2.9290$; Roache ($F_s=1.25$) SRQ $u(0.5)$ $p_{\text{SRQ}}=2.0033$, $\text{GCI}_{\text{SRQ}}=5.912\times 10^{-5}$ ($1.247\times$); field $p_{\text{sol}}=2.0034$, $\text{GCI}_{L_2}=3.218\times 10^{-5}$ ($1.247\times$) | $\|R_{\text{alg}}\|_\infty = 1.78\times 10^{-15}$ | **PASS** ✅ |
| `EX-02` | Stiff diffusion number $r = 50 \gg 0.5$ (`float32` input) | Bounded decay, `u.dtype == float64`, finite output | $\|R_{\text{alg}}\|_\infty \le 10^{-15}$ | **PASS** ✅ |
| `EX-03` | Broadcasting trap (`source_fn` returning `(m, 1)` instead of `(m,)`) | Strict `ValueError` (zero silent 2D outer-product broadcast) | `ValueError` raised | **PASS** ✅ |

### 2.1 Machine-Verified Tricky Exam Receipt (`gate.py audit-import`)
- Re-executed `exam_tricky_cases.py` live against staged solver: **1 passed in 0.06s** (`rc=0`).

## 3. Independent Cross-Check (`gate.py cross-check`)
- **Comparison**: Crank–Nicolson Thomas solver vs. independent `np.linalg.solve` reference and analytical MMS oracle at $N=129$ (`rtol=1e-4, atol=1e-4` discretization budget): Thomas vs. dense `max_abs_diff < 1e-15`; both vs. MMS oracle `max_abs_diff = 4.74e-5`, `verdict = PASS`. (Without `--oracle`, `gate.py cross-check` mechanically emits `AGREE_NO_ORACLE` rather than `PASS`.)
- **Physical-Scale Analytical Benchmark (`PC-04`, `Code-Verif`)**: Pure-copper diffusivity at $T = 300\ \text{K}$ ($\alpha_{\text{Cu}} = 1.17\times 10^{-4}\ \text{m}^2/\text{s}$, Incropera & DeWitt Table A.1) matches exact eigenmode $e^{-\alpha_{\text{Cu}}\pi^2 t} = 0.561372$ within `rtol=1e-4` with strict monotonicity across $\alpha \in \{1.14, 1.17, 1.20\}\times 10^{-4}\ \text{m}^2/\text{s}$ (explicitly classified as `Code-Verif`, not experimental thermocouple validation).

## 4. Stage 6 Human Ruling & Post-Fix Choice
- **Ruling**: All 3 physics mutants killed (and `M4` `1/0` crash mutant rejected by `gate.py mutate-check`); all 3 tricky regimes, Roache GCI ($F_s=1.25$) discretization intervals, live solver `explicit-euler` vs. `crank-nicolson` stiffness contrast, tiny-step float64 tendency check, seeded RNG contraction, and physical-scale analytical benchmark passed with zero solver edits required.
- **Verification**: `gate.py verify-spec physgate/heat-1d-mms/SPEC.md --project examples/heat-1d-mms` = `ok` (`59b250e566b7...`); `gate.py test --project examples/heat-1d-mms` = `5 passed` (verifies `SPEC.md` SHA-256 automatically on fresh clones).
- **Human Choice**: `[1]` Pass directly to Stage 7 (`🛑 STOP GATE 5`).

## 5. Stage 7 (STOP GATE 5) Human Closure Sign-Off

### 5.1 Equation-to-`file:line` Map
| `SPEC.md` Rule | Code Location | Executed Expression |
| :--- | :--- | :--- |
| `A-01` (Crank–Nicolson matrix) | `src/diffusion_1d.py:61,82-84` | `r = diffusivity * dt / (dx * dx); diag = 1.0 + r; lower = upper = -0.5 * r` |
| `A-02` (RHS & trapezoidal source) | `src/diffusion_1d.py:94-104` | `rhs = (1 - r)*u[1:-1] + 0.5*r*(u[:-2] + u[2:])` + boundary lifts + `dt * 0.5*(S^n + S^{n+1})` |
| `A-03` (Algebraic residual) | `src/diffusion_1d.py:108-113` | `au = diag*u_new + lower*u_new[:-1] + upper*u_new[1:]; max(|au - rhs|)` |

### 5.2 7-Column Library & Built-In Behavior Table
| Call | `file:line` | Axis / Dim | Sign / Normalization | Boundary Stencil | dtype / Method & Defaults | NaN / Extrapolation Behavior |
| :--- | :---: | :---: | :--- | :--- | :--- | :--- |
| `np.asarray(..., dtype=np.float64)` | `src/diffusion_1d.py:45,73,99-100` | 1D `(n,)` | N/A | Rejects `ndim != 1` or shape mismatch | Explicit `float64` (blocks `float32` loss) | `np.all(np.isfinite(...))` rejects `NaN`/`inf` |
| `np.linspace(0.0, 1.0, n)` | `src/diffusion_1d.py:58` | 1D `(n,)` | `endpoint=True` (`dx = 1/(n-1)`) | Includes $x=0$ and $x=1$ Dirichlet nodes | Explicit `dtype=np.float64` | Guarded `n >= 5` |

### 5.3 Residual Limitations & Human Confirmation
- Uniform 1D grid with Dirichlet BCs only; non-uniform stretched meshes and Robin/Neumann fluxes are out of scope (`DESIGN.md`).
- **Sealed-Solvers**: `src/diffusion_1d.py` (a4c2f6c2a3cf1948aae3b3d4ce751412450fd9ad07ca798d556f1397611b919e)
- **Human-Confirmed: YES** *(Challenge: PG5-4E7B1D3C8A92 · Closure-Digest: PG5SHA256-5db07f223cc2b8794db934b3455a5fe58f2a1ab9cc92d28a4f63f13d90bf6d6f · Reviewed MMS order + GCI table, equation map, and library behavior table; closed `heat-1d-mms`.)*
