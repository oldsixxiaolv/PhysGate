# Empirical Breaker Audit Report (`AUDIT_REPORT.md`)
> **Examiner**: Host Blank Sub-Agent (Sections 1–3 Imported by `gate.py audit-import` + Machine-Verified Receipts)
> **Mode / Engine / Round**: Open · Engine `[1]` · Round 1
> **Solver & Locked Test SHA-256**: `src/schrodinger_1d.py (57da89a70914...)` | `physgate/quantum-1d/tests/test_physics.py (4350f999daa0...)`

## 1. Mutation Alarm Check (`gate.py mutate-check` — 3 Physics Kills)
| Mutant | Injected Physics Defect + Diff Summary | `pytest` | Verdict (`Killed` ✅ / `Survived` ❌) | Missing Check Exposed |
| :--- | :--- | :---: | :---: | :--- |
| `M1` | Drop $2\pi$ factor in FFT wavenumber: `- k = 2.0 * math.pi * np.fft.fftfreq(...)` / `+ k = np.fft.fftfreq(...)` | `FAILED` (`test_pc03`) | **Killed** ✅ | None |
| `M2` | Replace unitary CN with explicit Euler: `- psi = np.linalg.solve(lhs, rhs @ psi)` / `+ psi = psi - 1j * dt * (H @ psi)` | `FAILED` (`test_pc02`) | **Killed** ✅ | None |
| `M3` | Double kinetic diagonal factor: `- main_diag = 1.0 / (dx * dx) + ...` / `+ main_diag = 2.0 / (dx * dx) + ...` | `FAILED` (`test_pc01`) | **Killed** ✅ | None |

### 1.1 Machine-Verified Mutation Re-Execution Receipt (`gate.py audit-import`)
| Solver | Diff SHA-256 (12) | Mutated Line(s) | `pytest` RC | Live Verdict |
| :--- | :---: | :---: | :---: | :---: |
| `src/schrodinger_1d.py` | `eda0952bae23` | `75` | `1` | **KILLED** |
| `src/schrodinger_1d.py` | `30c716e5c894` | `30` | `1` | **KILLED** |
| `src/schrodinger_1d.py` | `de3d0721f868` | `15` | `1` | **KILLED** |

## 2. Neutral Examiner's Tricky Exam Cases (`exam_tricky_cases.py`)
| Exam ID | Demanding Legal Regime | Invariants Checked | Measured Residual | Status |
| :--- | :--- | :--- | :--- | :---: |
| `EX-01` | 100-step CN superposition state ($\psi_0 + 0.5\psi_1$) & spectral HO ground state | Continuum norm, $\langle H\rangle$, and Heisenberg $\sigma_x\sigma_p = 0.5$ | `< 1e-12` | **PASS** ✅ |
| `EX-02` | Dedicated 3-grid 1D box refinement (`build_box_hamiltonian`, $N = 33, 65, 129$) | Observed eigenvalue order $p_{\text{obs}} = 1.9999$ | $|p_{\text{obs}} - 2| = 8.7\times 10^{-5}$ | **PASS** ✅ |
| `EX-03` | Moving free Gaussian wavepacket ($x_0=-4, k_0=2.5, T=2.0$) | Ehrenfest $\langle x(T)\rangle = +1.0$, $\langle p(T)\rangle = 2.5$, norm $= 1$ | `< 1e-12` | **PASS** ✅ |

### 2.1 Machine-Verified Tricky Exam Receipt (`gate.py audit-import`)
- Re-executed `exam_tricky_cases.py` live against staged solver: **1 passed in 0.06s** (`rc=0`).

## 3. Independent Cross-Check (`gate.py cross-check --tier analytical`)
- **Comparison**: Spectral `fft_kinetic_action` vs. exact analytical $-\frac{1}{2}\psi'' = 4.5\sin(3x)$ (`rtol=1e-12, atol=1e-12`): `max_abs_diff < 1e-14`, `verdict = PASS`.

## 4. Stage 6 Human Ruling & Post-Fix Choice
- **Ruling**: All 3 physics mutants killed and all 3 tricky regimes (including spectral Heisenberg saturation & moving Gaussian Ehrenfest velocity) passed with zero solver edits required.
- **Verification**: `gate.py verify-spec physgate/quantum-1d/SPEC.md --project examples/quantum-1d` = `ok` (`4350f999daa0...`); `gate.py test --project examples/quantum-1d` = `7 passed`.
- **Human Choice**: `[1]` Pass directly to Stage 7 (`🛑 STOP GATE 5`).

## 5. Stage 7 (STOP GATE 5) Human Closure Sign-Off

### 5.1 Equation-to-`file:line` Map
| `SPEC.md` Rule | Code Location | Executed Expression |
| :--- | :--- | :--- |
| `A-01` (Harmonic, Box & Stretched FD Hamiltonians) | `src/schrodinger_1d.py:16-18,50-52,65-67` | `main_diag = 1.0 / (dx * dx) + 0.5 * (omega * omega) * (xi * xi); off_diag = -0.5 / (h[1:-1] * np.sqrt(hbar[:-1] * hbar[1:]))` |
| `A-02` (Unitary CN propagator) | `src/schrodinger_1d.py:27-31` | `lhs = eye + 0.5j * dt * H; rhs = eye - 0.5j * dt * H; psi = np.linalg.solve(lhs, rhs @ psi)` |
| `A-03` (Spectral FFT kinetic & momentum) | `src/schrodinger_1d.py:76-77,85-86` | `k = 2.0 * math.pi * np.fft.fftfreq(arr.size, d=dx); np.fft.ifft(0.5 * (k * k) * np.fft.fft(arr))` |
| `A-04` (Free-particle split-step propagator) | `src/schrodinger_1d.py:94-96` | `phase = np.exp(-0.5j * (k * k) * (dt * n_steps)); np.fft.ifft(phase * np.fft.fft(arr))` |

### 5.2 7-Column Library & Built-In Behavior Table
| Call | `file:line` | Axis / Dim | Sign / Normalization | Boundary Stencil | dtype / Method & Defaults | NaN / Extrapolation Behavior |
| :--- | :---: | :---: | :--- | :--- | :--- | :--- |
| `np.fft.fftfreq` | `src/schrodinger_1d.py:76,85,94` | 1D `(N,)` | Cycles per unit length; multiplied by `2*pi` for angular `k` | Periodic FFT grid | Returns `float64` frequencies | Guarded `dx > 0`, `N >= 4` |
| `np.linalg.solve` | `src/schrodinger_1d.py:31` | `(m, m)` / `(m,)` | Dense LU (`complex128`) | Interior Dirichlet nodes | Explicit `complex128` arrays | Propagates `NaN`; nonsingular for Hermitian `H` |

### 5.3 Residual Limitations & Human Confirmation
- Uniform 1D grid with Dirichlet (FD) or periodic (FFT) BCs only; 3D/CAP/spin-orbit terms are out of scope (`DESIGN.md`).
- **Sealed-Solvers**: `src/schrodinger_1d.py` (57da89a709147a18e9132d90a62d4a34bce74c41faa431438b3a688ff2376ca3)
- **Human-Confirmed: YES** *(Challenge: PG5-7C2E9F10B4A6 · Closure-Digest: PG5SHA256-5cbba38a821ed59cb9ea9b69a083d6e6aa56c2d3ba9655779aeffaffdf5a0e6e · Reviewed equation map and 7-column library table; closed `quantum-1d`.)*
