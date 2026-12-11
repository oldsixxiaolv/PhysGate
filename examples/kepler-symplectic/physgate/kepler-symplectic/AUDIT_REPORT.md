# Empirical Breaker Audit Report (`AUDIT_REPORT.md`) — `kepler-symplectic`

> **Examiner**: Host Blank Sub-Agent (Sections 1–3 Imported by `gate.py audit-import` + Machine-Verified Receipts)
> **Mode / Engine / Round**: Open · Engine `[1]` · Round 1
> **Solver & Locked Test SHA-256**: `src/kepler_symplectic.py` | `physgate/kepler-symplectic/tests/test_physics.py (f6670e00793c...)`

## 1. Mutation Alarm Check (Swapped Staged Solver vs. Locked Tests)
| Mutant | Injected Physics Defect + Diff Summary | `pytest` | Verdict | Missing Check Exposed |
| :--- | :--- | :---: | :---: | :--- |
| `M1` | Drop $1/2$ half-kick factor (`0.5 * dt * a` → `1.0 * dt * a`) in Velocity-Verlet | 3 failed | **Killed** ✅ | None (`PC-01`, `PC-02`, `PC-03` caught immediately) |
| `M2` | Flip central force sign (`-mu * inv_r3 * r` → `+mu * inv_r3 * r`) | 3 failed | **Killed** ✅ | None (`PC-01`, `PC-02`, `PC-03` caught immediately) |
| `M3` | Disable harmonic Verlet stability guard (`omega * dt >= 2.0` → `omega * dt >= 5.0`) | 1 failed | **Killed** ✅ | None (`PC-04` caught immediately) |

### 1.1 Machine-Verified Mutation Re-Execution Receipt (`gate.py audit-import`)
| Solver | Diff SHA-256 (12) | Mutated Line(s) | `pytest` RC | Live Verdict |
| :--- | :---: | :---: | :---: | :---: |
| `src/kepler_symplectic.py` | `ca677a8fe599` | `64` | `1` | **KILLED** |
| `src/kepler_symplectic.py` | `efd33209d9ab` | `19` | `1` | **KILLED** |
| `src/kepler_symplectic.py` | `0d250e98a742` | `83` | `1` | **KILLED** |

## 2. Neutral Examiner's Tricky Exam Cases (`exam_tricky_cases.py`)
| Exam ID | Demanding Legal Regime | Invariants Checked | Measured Result | Status |
| :--- | :--- | :--- | :--- | :---: |
| `E-01` | Eccentric Kepler $e = 0.6$ 3-grid convergence & Roache GCI ($N=400,800,1600$) | $p_1, p_2, p_{\text{sol}} \approx 2.00$, GCI/true $\in [1.15, 1.35]$ | $p=(2.0037, 2.0010)$, $p_{\text{sol}}=2.0048$, GCI $1.246\times$ | **PASS** |
| `E-02` | 20-orbit ($20{,}000$-step) Verlet vs. Euler energy & $L_z$ | Bounded $|\Delta H/H_0|$, machine-$L_z$ conservation | Verlet $2.93\times 10^{-4}$ vs. Euler $0.841$ ($2874\times$); $|\Delta L_z| = 1.57\times 10^{-14}$ | **PASS** |
| `E-03` | 5-orbit time reversal & harmonic Liouville Jacobian | Forward+backward return; $\det(M)=1$; $\omega\Delta t \ge 2$ rejected | $\|\Delta\mathbf{r}\| = 7.46\times 10^{-13}$; $\det(M) - 1 < 10^{-15}$ | **PASS** |

### 2.1 Machine-Verified Tricky Exam Receipt (`gate.py audit-import`)
- Re-executed `exam_tricky_cases.py` live against staged solver: **1 passed in 0.06s** (`rc=0`).

## 3. Multi-Family Blind Cross-Solve Comparison *(Engine `[2]` Only)*
- Not run in Engine `[1]` (same-family audit; no external cross-family oracle in ledger).

## 4. Stage 6 Human Ruling & Post-Fix Choice
- All 3 physics mutants killed (3/3 live CI replay); all 4 locked physical tests pass (`./physgate test --project examples/kepler-symplectic` = `4 passed`). Selected `[1]` proceed to Stage 7.

## 5. Stage 7 (STOP GATE 5) Human Closure Sign-Off

### 5.1 Equation-to-`file:line` Map
| `SPEC.md` Rule | Code Location | Executed Expression |
| :--- | :--- | :--- |
| `A-01` (Central Kepler acceleration) | `src/kepler_symplectic.py:19-20` | `inv_r3 = 1.0 / (r2 * math.sqrt(r2)); return -mu * inv_r3 * r` |
| `A-02` (Energy & angular momentum) | `src/kepler_symplectic.py:32-33` | `energy = 0.5 * float(v[0] * v[0] + v[1] * v[1]) - mu / r_mag; lz = float(r[0] * v[1] - r[1] * v[0])` |
| `A-03` (Velocity-Verlet kick-drift-kick) | `src/kepler_symplectic.py:61-64` | `v_half = v + 0.5 * dt * a; r = r + dt * v_half; a = kepler_accel(r, mu=mu); v = v_half + 0.5 * dt * a` |
| `A-04` (Harmonic Verlet Jacobian & barrier) | `src/kepler_symplectic.py:79-88` | `if omega * dt >= 2.0: raise ValueError(...); [1.0 - 0.5 * w2 * dt * dt, dt]` |

### 5.2 7-Column Library & Built-In Behavior Table
| Call | `file:line` | Axis / Dim | Sign / Normalization | Boundary Stencil | dtype / Method & Defaults | NaN / Extrapolation Behavior |
| :--- | :---: | :---: | :--- | :--- | :--- | :--- |
| `np.asarray(..., dtype=np.float64)` | `src/kepler_symplectic.py:11,25-26,53-54` | 1D `(2,)` | Explicit copy on integrator state | Rejects `shape != (2,)` | Explicit `float64` | `np.all(np.isfinite(...))` raises `ValueError` |
| `math.hypot` | `src/kepler_symplectic.py:29` | Scalar | Overflow-safe Euclidean norm | Rejects `r_mag <= 0.0` | Python `float` (`float64`) | Checked finite upstream |

### 5.3 Residual Limitations & Human Confirmation
- Fixed-step planar 2D Kepler & 1D harmonic Jacobian only; same-family audit (no external cross-family oracle in ledger).
- **Sealed-Solvers**: `src/kepler_symplectic.py` (62c652940afa7c17b68c20e5d1b5e04e0b5860b16160133c739228dc49d34612)
- **Human-Confirmed: YES** *(Challenge: PG5-6A4F2C8E1D30 · Closure-Digest: PG5SHA256-0b71b31bba16e3c6292728088769e715dc7b67480f7feb6cddac8436cc2bae8a · Reviewed Kepler symplectic integrator, equation map, and library table; closed `kepler-symplectic`.)*
