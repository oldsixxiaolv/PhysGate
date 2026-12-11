# Empirical Breaker Audit Report (`AUDIT_REPORT.md`)
> **Examiner**: Host Blank Sub-Agent (Sections 1–3 Imported by `gate.py audit-import` + Machine-Verified Receipts)
> **Mode / Engine / Round**: Open · Engine `[1]` · Round 1
> **Solver & Locked Test SHA-256**: `src/advection_1d.py (58ffad035264...)` | `physgate/advection-1d/tests/test_physics.py (2d8fb653969c...)`

## 1. Mutation Alarm Check (`gate.py mutate-check` — 3 Physics Kills)
| Mutant | Injected Physics Defect + Diff Summary | `pytest` | Verdict (`Killed` ✅ / `Survived` ❌) | Missing Check Exposed |
| :--- | :--- | :---: | :---: | :--- |
| `M1` | Wrong upwind stencil direction for $c > 0$: `- u_adv = u - nu * (u - u_left)` / `+ u_adv = u - nu * (u_right - u)` | `FAILED` (`test_pc01`, `test_pc02`, `test_pc04`) | **Killed** ✅ | None |
| `M2` | Drop Lax–Wendroff stabilizing $\nu^2/2$ diffusion term (unconditionally unstable FTCS): `- + 0.5 * (nu * nu) * (...)` / `+ + 0.0 * (...)` | `FAILED` (`test_pc01`, `test_pc02`, `test_pc04`) | **Killed** ✅ | None |
| `M3` | Break discrete mass conservation (scale flux by `0.95`): `- u_adv = u - nu * (u - u_left)` / `+ u_adv = 0.95 * u - nu * (u - u_left)` | `FAILED` (`test_pc01`, `test_pc02`, `test_pc03`) | **Killed** ✅ | None |

### 1.1 Machine-Verified Mutation Re-Execution Receipt (`gate.py audit-import`)
| Solver | Diff SHA-256 (12) | Mutated Line(s) | `pytest` RC | Live Verdict |
| :--- | :---: | :---: | :---: | :---: |
| `src/advection_1d.py` | `1074e8ab9368` | `62` | `1` | **KILLED** |
| `src/advection_1d.py` | `a857f72559cc` | `72` | `1` | **KILLED** |
| `src/advection_1d.py` | `6cbb9456442b` | `64` | `1` | **KILLED** |

## 2. Neutral Examiner's Tricky Exam Cases (`exam_tricky_cases.py`)
| Exam ID | Demanding Legal Regime | Invariants Checked | Measured Residual | Status |
| :--- | :--- | :--- | :--- | :---: |
| `EX-01` | 3-grid hyperbolic MMS ($N=64, 128, 256, \nu=0.5, c=1.2$) | $p_{\text{upw}} = 0.9784$, $p_{\text{lw}} = 2.0006$, $p_{\text{sol}} = 1.9909$, $\text{GCI}_{\text{fine}} = 2.951\times 10^{-4}$ ($1.261\times$ MMS truth) | `L2(256) = 2.339e-4` | **PASS** ✅ |
| `EX-02` | Sharp CFL barrier ($|\nu|=0.95$ vs. $|\nu|=1.05$ Nyquist mode, $c=\pm 1$) | Default raises `ValueError`; forced $|\nu|=1.05$ blows up (`> 1e3`); $|\nu|=0.95$ stays bounded (`<= 2.0`) | Exact shift `< 1e-12` | **PASS** ✅ |
| `EX-03` | Non-smooth top-hat discontinuity ($u_0 \in \{0, 1\}, \nu=0.5$) | Upwind TVD $\text{TV}=2.000\to 2.000$, $u\in[0, 1]$; Lax–Wendroff Gibbs $[-0.2004, 1.2004]$ | `0.0` undershoot (upwind) | **PASS** ✅ |

### 2.1 Machine-Verified Tricky Exam Receipt (`gate.py audit-import`)
- Re-executed `exam_tricky_cases.py` live against staged solver: **1 passed in 0.06s** (`rc=0`).

## 3. Independent Cross-Check (`gate.py cross-check --tier pde`)
- **Comparison**: Lax–Wendroff periodic solver vs. exact MMS analytical oracle at $N=256$ (`rtol=1e-3, atol=1e-3`): `max_l2_diff = 2.339e-4`, `verdict = PASS`; discrete mass conservation drift `< 1e-15`.

## 4. Stage 6 Human Ruling & Post-Fix Choice
- **Ruling**: All 3 hyperbolic physics mutants killed, 3-grid $O(h^1)$/$O(h^2)$ MMS & Roache GCI ($F_s=1.25$) verified, sharp $|\nu| \le 1$ CFL barrier and non-smooth Godunov TVD vs. Gibbs contrast verified with zero solver edits required.
- **Verification**: `gate.py verify-spec physgate/advection-1d/SPEC.md --project examples/advection-1d` = `ok` (`2d8fb653969c...`); `gate.py test --project examples/advection-1d` = `4 passed`.
- **Human Choice**: `[1]` Pass directly to Stage 7 (`🛑 STOP GATE 5`).

## 5. Stage 7 (STOP GATE 5) Human Closure Sign-Off

### 5.1 Equation-to-`file:line` Map
| `SPEC.md` Rule | Code Location | Executed Expression |
| :--- | :--- | :--- |
| `A-01` (Courant number & CFL guard) | `src/advection_1d.py:40-42` | `nu = float(velocity) * dt / dx; if not allow_unstable_cfl and abs(nu) > 1.0 + 1e-12: raise ValueError(...)` |
| `A-02` (Bidirectional upwind) | `src/advection_1d.py:62-65` | `u_adv = u - nu * (u - u_left)` ($c \ge 0$); `u_adv = u - nu * (u_right - u)` ($c < 0$) |
| `A-02` (Lax–Wendroff + $O(\Delta t^2)$ source) | `src/advection_1d.py:73,81` | `u_adv = u - 0.5 * nu * (u_right - u_left) + 0.5 * (nu * nu) * (u_right - 2.0 * u + u_left); u = u_adv + 0.5 * dt * (s_n + s_np1) - 0.25 * dt * nu * (s_n_right - s_n_left)` |

### 5.2 7-Column Library & Built-In Behavior Table
| Call | `file:line` | Axis / Dim | Sign / Normalization | Boundary Stencil | dtype / Method & Defaults | NaN / Extrapolation Behavior |
| :--- | :---: | :---: | :--- | :--- | :--- | :--- |
| `np.roll(u, ±1)` | `src/advection_1d.py:58-59` | 1D `(N,)` | `+1` shifts right ($u_{i-1}$), `-1` shifts left ($u_{i+1}$) | Exact periodic wrap-around | Preserves explicit `float64` | Propagates finite `float64` (checked upstream) |
| `np.asarray(..., dtype=np.float64)` | `src/advection_1d.py:25,50` | 1D `(N,)` | N/A | Rejects `ndim != 1` or `shape != (n,)` | Explicit `float64` | `np.all(np.isfinite(...))` raises `ValueError` |

### 5.3 Residual Limitations & Human Confirmation
- Periodic 1D linear advection only; nonlinear shocks, flux limiters, and open boundaries are out of scope (`DESIGN.md`).
- **Sealed-Solvers**: `src/advection_1d.py` (58ffad035264332367def7b497eabcb12eac1b296b1f2c6fdffa034d68a6cf04)
- **Human-Confirmed: YES** *(Challenge: PG5-3B8D1E6A4C20 · Closure-Digest: PG5SHA256-7ad2ca4f3b7922db58252ab381dd5a072cf17b5b9a240b5897eccc6b842cd1e5 · Reviewed hyperbolic MMS, CFL barrier, equation map, and library table; closed `advection-1d`.)*
