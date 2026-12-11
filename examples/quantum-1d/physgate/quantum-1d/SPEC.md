# SPEC.md — Frozen Physical Conditions & Test Contract (Task 2)
- **Task**: 1D Quantum Harmonic Oscillator, Infinite Well, Unitary TDSE & Spectral FFT Propagator (`quantum-1d`) | **Mode**: Open | **Approved**: 2026-12-09
- **Solver Signature & Units**: `src/schrodinger_1d.py :: build_harmonic_hamiltonian(...)`, `build_box_hamiltonian(...)`, `cn_tdse_steps(...)`, `euler_tdse_steps(...)`, `fft_kinetic_action(...)`, `fft_momentum_action(...)`, `split_step_free_evolve(...)` (atomic units $\hbar = m = 1$)
- **Locked Test Suite**: `physgate/quantum-1d/tests/test_physics.py` | **SHA-256**: `4350f999daa0ed8d4efd88822c50d55929a8570865d9808a301feed1cd2873ab`

## 1. Governing Equations & Boundary Rules (`A-01..04`)
- `A-01`: 2nd-order Dirichlet Hamiltonians: harmonic $H_{ii} = \frac{1}{\Delta x^2} + \frac{1}{2}\omega^2 x_i^2$ and pure infinite-well `build_box_hamiltonian` $H_{ii} = \frac{1}{\Delta x^2}$, $H_{i,i\pm 1} = -\frac{1}{2\Delta x^2}$ ($\hat{H} = \hat{H}^\dagger$).
- `A-02`: Unitary Crank–Nicolson propagation $(I + \frac{i\Delta t}{2} H)\psi^{n+1} = (I - \frac{i\Delta t}{2} H)\psi^n$ conserving continuum norm $\sum |\psi_j|^2\Delta x = 1$ and $\langle H\rangle$.
- `A-03`: Spectral operators $\hat{T}\psi = \mathcal{F}^{-1}\!\left(\frac{1}{2}k^2\mathcal{F}\psi\right)$ and $\hat{p}\psi = \mathcal{F}^{-1}\!\left(k\mathcal{F}\psi\right)$ with angular wavenumber $k = 2\pi\,\text{fftfreq}(N, \Delta x)$.
- `A-04`: Free-particle unitary propagator $\psi(t) = \mathcal{F}^{-1}\!\left(e^{-i\frac{1}{2}k^2 t}\mathcal{F}\psi(0)\right)$ obeying Ehrenfest's theorem $\langle x(t)\rangle = x_0 + k_0 t$.

## 2. Approved Physical Conditions (`PC-01..05`)
| ID | Class / Axis | Physical Meaning (Tech + Plain) | Exact Criterion & Setup | Tolerance (`rtol`/`atol` + Budget) | Test Function |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `PC-01` | `Code-Verif` / Hermiticity & Spectrum | $\hat{H}=\hat{H}^\dagger$, harmonic levels $E_0=0.5, E_1=1.5$, continuum norm $=1$ | $x\in[-6,6], N=257, \omega=1$; invalid domain raises `ValueError` | `rtol=1e-3, atol=1e-4` ($O(\Delta x^2)$); norm `1e-12` | `test_pc01_hermiticity_ground_state_and_continuum_norm` |
| `PC-02` | `Code-Verif` / Unitarity & Heisenberg | Spectral ground-state Heisenberg saturation $\sigma_x\sigma_p = 0.5$ to `1e-12`; 100-step CN unitarity vs. Euler blow-up | Spectral HO on `[-8,8], N=256`; `dt=0.05`, `n_steps=100` CN vs. `25` Euler | $\sigma_x\sigma_p \ge 0.5(1-10^{-6})$ & `1e-12`; norm & $\langle H\rangle$ `1e-12`; Euler norm $> 10$ | `test_pc02_heisenberg_saturation_and_100step_unitary_cn_vs_euler_blowup` |
| `PC-03` | `Code-Verif` / Spectral FFT & Parseval | Angular $k=2\pi f$ matches $-\frac{1}{2}\psi''$ on $\sin(3x)$ + Parseval identity | $L=2\pi, N=128$ | `rtol=1e-12, atol=1e-12` | `test_pc03_fft_2pi_wavenumber_and_parseval` |
| `PC-04` | `Code-Verif` / 3-Grid Order | Dedicated `build_box_hamiltonian` infinite square well $E_1 = \pi^2/2$ converges at $O(\Delta x^2)$ | $N \in \{33, 65, 129\}, L=1$ | $p_{\text{obs}} \in [1.98, 2.02]$ | `test_pc04_three_grid_box_eigenvalue_order` |
| `PC-05` | `Code-Verif` / Ehrenfest Group Velocity | Moving free Gaussian wavepacket ($x_0=-4, k_0=2.5, T=2$) obeys $\langle x(T)\rangle = +1.0$ & $\langle p(T)\rangle = 2.5$ | $L=40, N=512, \Delta t=0.05, n_{\text{steps}}=40$ | Norm, $\langle x\rangle$, $\langle p\rangle$ `rtol=1e-12, atol=1e-12` | `test_pc05_moving_gaussian_ehrenfest_group_velocity` |
| `PC-06` | `Code-Verif` / Stretched-Grid Hermiticity | Similarity-transformed finite-volume kinetic operator on non-uniform cosine-stretched grid ($N=129$) is Hermitian and matches $E_1 = \pi^2/2$ | $x_j = \frac{1}{2}(1-\cos(\pi\xi_j))$ on $[0, 1]$ | $\|H - H^T\|_\infty \le 10^{-13}\|H\|_\infty$; $E_1$ `rtol=1e-3, atol=1e-4` (measured $7.3\times 10^{-6}$) | `test_pc06_stretched_grid_hermitian_box_eigenvalue` |
