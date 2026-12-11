# Empirical Breaker Audit Report (`AUDIT_REPORT.md`)
> **Examiner**: Host Blank Sub-Agent (Sections 1–3 Imported by `gate.py audit-import` + Machine-Verified Receipts)
> **Mode / Engine / Round**: Open · Engine `[1]` · Round 1
> **Solver & Locked Test SHA-256**: `src/radiative_slab.py (d2f8d4ea984f...)` | `physgate/grey-slab/tests/test_physics.py (e960d7150638...)`

## 1. Mutation Alarm Check (Swapped Staged Solver vs. Locked Tests)
| Mutant | Injected Physics Defect + Diff Summary | `pytest` | Verdict (`Killed` ✅ / `Survived` ❌) | Missing Check Exposed |
| :--- | :--- | :---: | :---: | :--- |
| `M1` | Drop spherical `1/4` factor: `- absorbed_flux = s0 * (1.0 - alpha_sw) / 4.0` / `+ absorbed_flux = s0 * (1.0 - alpha_sw)` | `FAILED` (`test_pc02`, `test_pc04`) | **Killed** ✅ | None |
| `M2` | Flip radiative forcing sign: `- f_net = ... + delta_f` / `+ f_net = ... - delta_f` | `FAILED` (`test_pc03`) | **Killed** ✅ | None |
| `M3` | Conflate $\varepsilon_{\text{atm}}$ with co-albedo: `+ eps_atm = 1.0 - alpha_sw` in `surface_temperature` | `FAILED` (`test_pc02`, `test_pc03`) | **Killed** ✅ | None |

### 1.1 Machine-Verified Mutation Re-Execution Receipt (`gate.py audit-import`)
| Solver | Diff SHA-256 (12) | Mutated Line(s) | `pytest` RC | Live Verdict |
| :--- | :---: | :---: | :---: | :---: |
| `src/radiative_slab.py` | `6d2392e96514` | `17` | `1` | **KILLED** |
| `src/radiative_slab.py` | `b1846fc82231` | `27` | `1` | **KILLED** |
| `src/radiative_slab.py` | `369fa21d410e` | `23` | `1` | **KILLED** |

## 2. Neutral Examiner's Tricky Exam Cases (`exam_tricky_cases.py`)
| Exam ID | Demanding Legal Regime | Invariants Checked | Measured Residual | Status |
| :--- | :--- | :--- | :--- | :---: |
| `EX-01` | High-albedo snow/ice ($\alpha_{\text{SW}} = 0.80, \varepsilon_{\text{atm}} = 0.98$) | Distinct SW/LW bands; $T_e < T_s < 2^{1/4} T_e$ | `0.0` (exact) | **PASS** ✅ |
| `EX-02` | Near-zero forcing perturbation ($\Delta F = 10^{-6}\ \text{W/m}^2$) | Strict warming $T_s(\Delta F) > T_s(0)$, finite float64 | `+2.9e-7 K` | **PASS** ✅ |
| `EX-03` | Non-finite inputs (`float("nan")`, `float("inf")`) | Rejects via `ValueError` (no silent `NaN` propagation) | `ValueError` raised | **PASS** ✅ |

### 2.1 Machine-Verified Tricky Exam Receipt (`gate.py audit-import`)
- Re-executed `exam_tricky_cases.py` live against staged solver: **1 passed in 0.03s** (`rc=0`).

## 3. Independent Cross-Check (`gate.py cross-check`)
- **Comparison**: `src/radiative_slab.py` vs. independent analytical oracle across $\varepsilon_{\text{atm}} \in \{0.0, 0.77, 1.0\}$ (`rtol=1e-12, atol=1e-12`): `max_abs_diff = 0.0`, `verdict = PASS`.
- **Held-Out Validation & Standard-Atmosphere Benchmark (`PC-05`, `PC-06`)**:
  - `PC-05` (`Validation`): Using Earth's calibrated 1-parameter effective LW emissivity $\varepsilon_{\text{eff}} = 0.77$ (Pierrehumbert 2010), the $2\times\text{CO}_2$ forcing derivative $\Delta T_s(\Delta F = +3.7 \pm 0.15\ \text{W/m}^2) = +1.103\ \text{K}$ is accepted directly on ASME V&V 20 $|E| = 0.047\ \text{K} \le u_{\text{val}} = 0.075\ \text{K}$ against independent IPCC AR6 no-feedback $1.15 \pm 0.06\ \text{K}$ (Forster et al. 2021) while rejecting the no-greenhouse null ($\varepsilon = 0$, $|E| = 0.151\ \text{K} > u_{\text{val}}$), AND on out-of-sample Mars ($S_0 = 586.2 \pm 2.0\ \text{W/m}^2, \alpha_{\text{SW}} = 0.250 \pm 0.010$, NASA Mars Fact Sheet) $T_e = 209.83\ \text{K}$ is accepted on $|E| = 0.026\ \text{K} \le u_{\text{val}} = 1.24\ \text{K}$ while rejecting Earth-albedo reuse ($|E| = 3.1\ \text{K} > u_{\text{val}}$).
  - `PC-06` (`Benchmark-Verif`): Geopotential `barometric_pressure_geopotential` ($H(z)=R_E z/(R_E+z)$) matches NOAA-S/T 76-1562 Table I ($0\text{–}10\ \text{km}$) to $0.00010\%$ ($\le 10^{-4}$), whereas constant-$g$ geometric `barometric_pressure_lapse` shows the real $0.242\%$ geometric-$z$ vs. geopotential-$H$ discrepancy at $10\ \text{km}$ ($2{,}382\times$ larger).

## 4. Stage 6 Human Ruling & Post-Fix Choice
- **Ruling**: All 3 physics mutants killed, all 3 tricky regimes passed, and both held-out validation (`PC-05` IPCC AR6 Planck forcing + Mars) and standard-atmosphere benchmark (`PC-06` COESA 1976) passed with zero solver edits required.
- **Verification**: `gate.py verify-spec physgate/grey-slab/SPEC.md --project examples/grey-slab` = `ok` (`e960d7150638...`); `gate.py test --project examples/grey-slab` = `7 passed` (verifies `SPEC.md` SHA-256 automatically on fresh clones). See [`EQUATION_CHECK.md`](./EQUATION_CHECK.md) for the Equation X-Ray audit.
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
- **Sealed-Solvers**: `src/radiative_slab.py` (d2f8d4ea984f0ce702204f22237b924f1f47d6130562b3d5fa5b88f8e23b1713)
- **Human-Confirmed: YES** *(Challenge: PG5-9A4C7E2B10F8 · Closure-Digest: PG5SHA256-9104021af002961bc16fa0a3e2dc0570163dec01f2a9d1f900812ab5038225fa · Reviewed equation map and library behavior table; closed `grey-slab`.)*
