---
topic: "quantum-mechanics"
slug: "quantum-mechanics"
kind: "constraint-pack"
title: "Quantum Mechanics: Normalization, Hermiticity, Unitarity & Spectral Traps (量子力学物理约束包)"
summary: "Wavefunction norm conservation, Hamiltonian Hermiticity, unitary time evolution, 1D box & harmonic-oscillator analytical spectra, and FFT/eigensolver normalization traps."
keywords: ["quantum", "schrodinger", "unitarity", "hermitian", "eigenvalues", "fft", "normalization"]
author: "oldsixxiaolv"
---

# Domain Physics Pack: Quantum Mechanics & Spectral Solvers

> Distilled from recurring quantum-mechanics, time-dependent Schrödinger equation (TDSE), and spectral-solver failure modes in scientific Python.

---

## 1. Scope & Recurring AI Failure Modes in Quantum Solvers

1. **Missing Grid Measure $\Delta x$ / Jacobian in Wavefunction Normalization**:
   - Normalizing discrete vectors with `psi /= np.linalg.norm(psi)` ($\sum |\psi_j|^2 = 1$) instead of continuum norm $\int |\psi(x)|^2\,dx \approx \sum |\psi_j|^2 \Delta x = 1$ (or forgetting $r^2\,dr$ in radial 3D Schrödinger equations).
2. **Non-Unitary Time Stepping (Probability Drift or Blow-Up)**:
   - Advancing $i\hbar\partial_t \psi = \hat{H}\psi$ with explicit Forward Euler (which unconditionally amplifies every eigenmode by $1 + (E_n \Delta t / \hbar)^2 > 1$) instead of unitary Crank–Nicolson $(I + \frac{i\Delta t}{2\hbar}\hat{H})^{-1}(I - \frac{i\Delta t}{2\hbar}\hat{H})$ or split-operator Fourier propagation.
3. **Broken Hermiticity & Wrong Eigensolver (`eig` vs. `eigh`)**:
   - Building an asymmetric finite-difference kinetic operator on stretched grids ($h_i = x_{i+1}-x_i$) instead of the symmetric finite-volume / similarity-transformed stencil $H^{\text{sym}}_{i,i+1} = -\frac{\hbar^2}{2m}\frac{1}{h_i\sqrt{\bar{h}_i\bar{h}_{i+1}}}$ (with $\bar{h}_i = \frac{1}{2}(h_{i-1}+h_i)$ and $\tilde{\psi}_i = \sqrt{\bar{h}_i}\,\psi_i$), or calling `np.linalg.eig` instead of `scipy.linalg.eigh` / `np.linalg.eigh`, yielding spurious imaginary eigenvalues or unordered spectra.
4. **FFT Angular Wavenumber $k = 2\pi f$ & `fftshift` Factor-of-$2\pi$ Bugs**:
   - Using `np.fft.fftfreq(N, d=dx)` directly as $k$ instead of $k = 2\pi\,\text{fftfreq}(N, d=\Delta x)$ in the kinetic operator $\hat{T} = \frac{\hbar^2 k^2}{2m}$, producing a silent $(2\pi)^2 \approx 39.48\times$ kinetic-energy error.
5. **Sign & Phase Errors in Commutators and Expectation Values**:
   - Dropping the complex conjugate $\psi^*$ in $\langle\hat{A}\rangle = \int \psi^* \hat{A} \psi\,dx$ or failing to verify real expectation values ($\operatorname{Im}\langle\hat{H}\rangle = 0$) and Ehrenfest / Heisenberg bounds ($\Delta x\,\Delta p \ge \hbar/2$).

---

## 2. Must-Ask Socratic Questions for `/physgate-design` (Stages 1–2)

1. **Units, Normalization & Boundary Conditions**:
   - *Technical*: Are we working in SI ($\hbar = 1.054571817\times 10^{-34}\ \text{J}\cdot\text{s}$) or atomic units ($\hbar = m = 1$)? Is $\psi$ normalized in continuum measure ($\int |\psi|^2\,dV = 1$) or discrete $l^2$, and are BCs Dirichlet ($\psi=0$ hard walls), periodic (FFT), or absorbing (CAP)?
   - *Plain-Language*: Are we using SI or atomic units ($\hbar = m = 1$), do probabilities integrate to 1 with grid spacing $\Delta x$, and what happens when the wave packet hits the box edge?
2. **Propagator Class & Operator Structure**:
   - *Technical*: Is this a stationary eigenproblem (`eigh` / `eigsh`) or TDSE time propagation (Crank–Nicolson vs. split-operator FFT)? Is the potential $V(x, t)$ real (Hermitian $\hat{H}$) or complex absorbing?
   - *Plain-Language*: Are we solving for energy levels or watching a wave packet move in time, and should total probability stay strictly equal to 1 at every step?

---

## 3. Candidate Physical Conditions for `/physgate-build` (`SPEC.md` & `tests/test_physics.py`)

- **Hard Invariants & Structural Identities**:
  - **Hermiticity (`Code-Verif`)**: $\|\hat{H} - \hat{H}^\dagger\|_\infty \le 10^{-13}\,\|\hat{H}\|_\infty$ and $\max|\operatorname{Im}(E_n)| = 0$;
  - **Unitary Norm & Energy Conservation (`Code-Verif`)**: Under time-independent real $\hat{H}$, $|\int |\psi(t)|^2 dx - 1| \le 10^{-12}$ and $|\langle H(t)\rangle - \langle H(0)\rangle| \le 10^{-12}|\langle H(0)\rangle|$ across $\ge 100$ steps;
  - **Heisenberg Uncertainty Bound (`Code-Verif`)**: $\sigma_x \sigma_p \ge \frac{\hbar}{2}(1 - 10^{-6})$ for every normalized physical state.
- **Analytical Spectra & Grid Convergence**:
  - **1D Infinite Square Well ($V=0$, $L=1$, $\hbar=m=1$)**: Lowest eigenvalues $E_n = \frac{n^2 \pi^2}{2 L^2}$ converge at $O(\Delta x^2)$ across 3 grid refinements for centered 2nd-order finite differences;
  - **1D Quantum Harmonic Oscillator ($V = \frac{1}{2}\omega^2 x^2$, $\hbar=m=1$)**: Eigenvalues $E_n = (n + \frac{1}{2})\omega$ match to `< 1e-6` on well-resolved grids and saturate $\sigma_x \sigma_p = \frac{1}{2}$ in the ground state.
- **Nudge-Input Direction Checks *(Physical Monotonicity)***:
  - Increasing box width $L$ strictly lowers ground-state energy ($E_1 \propto 1/L^2$); increasing harmonic frequency $\omega$ strictly raises $E_0 = \frac{1}{2}\omega$ and narrows ground-state width $\sigma_x = (2\omega)^{-1/2}$.

```python
import numpy as np

# Live solver-invoking test template (matches `examples/quantum-1d/src/schrodinger_1d.py`, atomic units: hbar = m = 1):
def test_hermiticity_unitarity_and_harmonic_ground_state():
    from src.schrodinger_1d import build_harmonic_hamiltonian, cn_tdse_steps

    xi, dx, H = build_harmonic_hamiltonian(x_min=-6.0, x_max=6.0, n_nodes=129, omega=1.0)
    assert np.max(np.abs(H - H.T.conj())) <= 1e-13 * np.max(np.abs(H))
    evals, evecs = np.linalg.eigh(H)
    # Ground state E0 = 0.5 (O(dx^2) error at dx ~ 0.094 is ~3e-4 -> budget rtol=1e-3, atol=1e-4)
    assert np.isclose(evals[0], 0.5, rtol=1e-3, atol=1e-4)
    psi0 = evecs[:, 0] / np.sqrt(np.sum(np.abs(evecs[:, 0]) ** 2) * dx)
    psi_t = cn_tdse_steps(H, psi0, dt=0.05, n_steps=100)
    assert np.isclose(np.sum(np.abs(psi_t) ** 2) * dx, 1.0, rtol=1e-12, atol=1e-12)
```

---

## 4. Must-Probe Tricky Regimes & Mutations for `/physgate-audit` (Blank Examiner)

- **Recommended Code Mutants**:
  1. Drop the $2\pi$ factor in FFT wavenumber `k = np.fft.fftfreq(N, d=dx)` (breaks kinetic energy by $39.48\times$);
  2. Replace Crank–Nicolson with explicit Forward Euler (breaks norm conservation $|\psi|^2 = 1$);
  3. Drop `dx` from continuum normalization (`norm(psi) == 1` instead of `sqrt(sum(|psi|^2)*dx) == 1`);
  4. Flip sign in $-i \hat{H} \Delta t / \hbar$ phase factor (reverses group velocity of a moving Gaussian wave packet).
- **Demanding Legal Exam Inputs**:
  - Moving Gaussian wave packet with nonzero momentum $k_0 > 0$ checking $\langle x(t)\rangle = x_0 + (\hbar k_0 / m) t$ before wall reflection;
  - Asymmetric double-well potential testing near-degenerate tunneling splitting and strict orthogonality $|\langle\psi_0|\psi_1\rangle| \le 10^{-12}$;
  - 3-grid refinement ($N \in \{65, 129, 257\}$) verifying $p_{\text{obs}} \approx 2.0$ on eigenvalues.

---

## 5. External Library & Discretization Gotchas for Stage 7 (`🛑 GATE 5`) & Equation X-Ray

| Library / Operator | Common Default Trap | Required Physical Check |
| :--- | :--- | :--- |
| `np.fft.fftfreq(N, d=dx)` | Returns cycles/unit-length $f$, NOT angular wavenumber $k = 2\pi f$ | Always multiply by `2.0 * np.pi` before forming $\hat{T} = \hbar^2 k^2 / (2m)$ |
| `np.fft.fft` / `ifft` | Default `norm="backward"` puts $1/N$ only on `ifft`; Parseval requires explicit scaling | Verify Parseval: $\Delta x\sum |\psi_j|^2 = \frac{\Delta x}{N}\sum |\tilde{\psi}_k|^2$ (for `norm="backward"`), or use `norm="ortho"` ($\sum |\psi_j|^2 = \sum |\tilde{\psi}_k|^2$) |
| `np.linalg.eig` vs. `eigh` | `eig` returns unsorted complex pairs with rounding noise in $\operatorname{Im}(E)$ | Use `np.linalg.eigh` / `scipy.linalg.eigh` for Hermitian $\hat{H}$ and assert Hermiticity first |
| `scipy.sparse.linalg.eigsh` | Default `which="LM"` returns largest-magnitude (high-energy UV) modes, NOT ground state | Pass `which="SA"` or shift-invert `sigma=0.0, which="LM"` when seeking low-lying bound states |
| Complex inner product `np.dot(a, b)` | `np.dot` does NOT conjugate `a` (unlike `np.vdot(a, b)`) | Always use `np.vdot(psi, H @ psi) * dx` so $\langle\psi|\hat{H}|\psi\rangle$ conjugates bra $\psi^*$ |

---

## 6. Executable Physics Equation Self-Check (`gate.py packs --validate`)

```python physgate-pack-check
import math
import numpy as np

# 1. FFT angular wavenumber k = 2*pi*fftfreq matches -0.5 * d2/dx2 sin(3x) = 4.5 sin(3x)
n = 64
dx = (2.0 * math.pi) / n
x = np.arange(n, dtype=np.float64) * dx
psi = np.sin(3.0 * x)
k = 2.0 * math.pi * np.fft.fftfreq(n, d=dx)
t_psi = np.real(np.fft.ifft(0.5 * (k ** 2) * np.fft.fft(psi)))
assert np.allclose(t_psi, 4.5 * psi, rtol=1e-12, atol=1e-12)

# 2. Parseval identity for norm="backward" FFT & continuum norm
norm_x = float(np.sum(np.abs(psi) ** 2) * dx)
norm_k = float((dx / n) * np.sum(np.abs(np.fft.fft(psi)) ** 2))
assert math.isclose(norm_x, norm_k, rel_tol=1e-12, abs_tol=1e-12)

# 3. 1D box FD Hamiltonian: Hermiticity, O(h^2) ground-state E1 -> pi^2/2, & CN unitarity
e1_errs = []
for m in (31, 63):
    h_box = 1.0 / (m + 1)
    ham = (2.0 * np.eye(m) - np.eye(m, k=1) - np.eye(m, k=-1)) / (2.0 * h_box * h_box)
    assert np.allclose(ham, ham.T, rtol=1e-14, atol=1e-14)
    e1 = float(np.linalg.eigvalsh(ham)[0])
    e1_errs.append(abs(e1 - 0.5 * (math.pi ** 2)))
assert 1.98 <= math.log(e1_errs[0] / e1_errs[1], 2) <= 2.02
# Crank-Nicolson single-step unitarity on interior box state
eye_m = np.eye(31, dtype=np.complex128)
h_c = ((2.0 * np.eye(31) - np.eye(31, k=1) - np.eye(31, k=-1)) / (2.0 * (1.0 / 32.0) ** 2)).astype(np.complex128)
dt = 0.01
psi0 = np.sin(math.pi * np.linspace(0.0, 1.0, 33)[1:-1]).astype(np.complex128)
psi0 /= math.sqrt(float(np.vdot(psi0, psi0).real))
psi1 = np.linalg.solve(eye_m + 0.5j * dt * h_c, (eye_m - 0.5j * dt * h_c) @ psi0)
assert math.isclose(float(np.vdot(psi1, psi1).real), 1.0, rel_tol=1e-13, abs_tol=1e-13)
```
