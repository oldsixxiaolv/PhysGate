# Empirical Breaker Audit Report (`AUDIT_REPORT.md`)
> **Examiner**: Host Blank Sub-Agent (Sections 1–3 Verbatim, 0 Main AI Filtering)
> **Mode / Engine / Round**: Open · Engine `[1]` · Round 1
> **Solver & Locked Test SHA-256**: `src/radiative_slab.py (d2f8d4ea984f...)` | `physgate/grey-slab/tests/test_physics.py (b2e06f669712...)`

## 1. Mutation Alarm Check (Swapped Staged Solver vs. Locked Tests)
| Mutant | Injected Physics Defect + Diff Summary | `pytest` | Verdict (`Killed` ✅ / `Survived` ❌) | Missing Check Exposed |
| :--- | :--- | :---: | :---: | :--- |
| `M1` | Drop spherical `1/4` factor: `- absorbed_flux = s0 * (1.0 - alpha_sw) / 4.0` / `+ absorbed_flux = s0 * (1.0 - alpha_sw)` | `FAILED` (`test_pc02`, `test_pc04`) | **Killed** ✅ | None |
| `M2` | Flip radiative forcing sign: `- f_net = ... + delta_f` / `+ f_net = ... - delta_f` | `FAILED` (`test_pc03`) | **Killed** ✅ | None |
| `M3` | Conflate $\varepsilon_{\text{atm}}$ with co-albedo: `+ eps_atm = 1.0 - alpha_sw` in `surface_temperature` | `FAILED` (`test_pc02`, `test_pc03`) | **Killed** ✅ | None |

## 2. Neutral Examiner's Tricky Exam Cases (`exam_tricky_cases.py`)
| Exam ID | Demanding Legal Regime | Invariants Checked | Measured Residual | Status |
| :--- | :--- | :--- | :--- | :---: |
| `EX-01` | High-albedo snow/ice ($\alpha_{\text{SW}} = 0.80, \varepsilon_{\text{atm}} = 0.98$) | Distinct SW/LW bands; $T_e < T_s < 2^{1/4} T_e$ | `0.0` (exact) | **PASS** ✅ |
| `EX-02` | Near-zero forcing perturbation ($\Delta F = 10^{-6}\ \text{W/m}^2$) | Strict warming $T_s(\Delta F) > T_s(0)$, finite float64 | `+2.9e-7 K` | **PASS** ✅ |
| `EX-03` | Non-finite inputs (`float("nan")`, `float("inf")`) | Rejects via `ValueError` (no silent `NaN` propagation) | `ValueError` raised | **PASS** ✅ |

## 4. Stage 6 Human Ruling & Post-Fix Choice
- **Ruling**: All 3 physics mutants killed and all 3 tricky regimes passed with zero solver edits required.
- **Verification**: `gate.py verify` = `ok` (`b2e06f669712...`); `PYTHONPATH=examples/grey-slab python3 -m pytest -v` = `4 passed`.
- **Human Choice**: `[1]` Pass directly to Stage 7 (`🛑 STOP GATE 5`).

## 5. Stage 7 (STOP GATE 5) Human Closure Sign-Off

### 5.1 Equation-to-`file:line` Map
| `SPEC.md` Rule | Code Location | Executed Expression |
| :--- | :--- | :--- |
| `A-01` ($T_e$) | `src/radiative_slab.py:18-19` | `absorbed_flux = s0 * (1.0 - alpha_sw) / 4.0; (absorbed_flux / SIGMA_SB) ** 0.25` |
| `A-02` ($T_s$) | `src/radiative_slab.py:28-32` | `f_net = s0 * (1.0 - alpha_sw) / 4.0 + delta_f; ((2.0 / (2.0 - eps_atm)) ** 0.25) * te_eff` |
| `A-03` ($\tau_{\text{rad}}$) | `src/radiative_slab.py:41` | `(CP_DRY * p_sfc) / (4.0 * G_STD * SIGMA_SB * (te ** 3))` |

### 5.2 7-Column Library & Built-In Behavior Table
| Call | `file:line` | Axis / Dim | Sign / Normalization | Boundary Stencil | dtype / Method & Defaults | NaN / Extrapolation Behavior |
| :--- | :---: | :---: | :--- | :--- | :--- | :--- |
| `math.isfinite` | `src/radiative_slab.py:14,16,24,26,37,39` | Scalar | N/A | Rejects `NaN`, `±inf` | Python `float` (IEEE-754 float64) | Raises `ValueError` before arithmetic |
| `** 0.25` | `src/radiative_slab.py:19,31-32` | Scalar | Real principal 4th root on positive base | Guarded `f_net > 0`, `eps_atm <= 1` | Python `float` (float64) | Negative/zero base blocked upstream |

### 5.3 Residual Limitations & Human Confirmation
- Single isothermal SW-transparent layer only; multi-band scattering and lapse-rate vertical structure are out of scope (`DESIGN.md`).
- **Human-Confirmed: YES** *(Reviewed equation map and library behavior table; closed `grey-slab`.)*
