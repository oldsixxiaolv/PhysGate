# Physical Design Record (`DESIGN.md`) — 1D Quantum Mechanics (`quantum-1d`)

> **Task Slug**: `quantum-1d` · **Status**: Approved at `🛑 STOP GATE 1 & 2` · **Domain Pack**: `quantum-mechanics/quantum-mechanics.pack.md`

## 1. Physical Problem, Coordinate System & Units
- **Goal**: Build a concise, auditable 1D non-relativistic quantum mechanics solver (`src/schrodinger_1d.py`) supporting bound-state eigenproblems (harmonic oscillator & infinite square well), unitary time-dependent Schrödinger evolution (Crank–Nicolson vs. non-unitary Forward Euler contrast), spectral FFT kinetic/momentum operators, and free-particle moving Gaussian wavepacket propagation.
- **Unit System**: Atomic units ($\hbar = 1$, $m = 1$), dimensionless spatial coordinate $x$ and time $t$.
- **Continuum Normalization Convention**: Discrete wavefunctions represent samples of continuum $\psi(x)$ on uniform grid spacing $\Delta x$, normalized so $\sum_j |\psi_j|^2 \Delta x = 1$ (distinct from discrete eigenvector unit norm $\sum_j |v_j|^2 = 1$).

## 2. Governing Equations & Boundary Conditions
1. **Time-Independent Schrödinger Equation (TISE)**:
   $$\hat{H}\psi = \left(-\frac{1}{2}\frac{d^2}{dx^2} + V(x)\right)\psi = E\psi$$
   - Harmonic oscillator ($V(x) = \frac{1}{2}\omega^2 x^2$) on truncated domain $[x_{\min}, x_{\max}] = [-6, 6]$ (or $[-8, 8]$ for spectral tail checks) with homogeneous Dirichlet BCs $\psi(x_{\min}) = \psi(x_{\max}) = 0$.
   - Infinite square well ($V(x) = 0$ on $[0, L]$, $L = 1$) with homogeneous Dirichlet BCs $\psi(0) = \psi(L) = 0$, exact eigenvalues $E_n = n^2 \pi^2 / (2 L^2)$.
2. **Time-Dependent Schrödinger Equation (TDSE)**:
   $$i\frac{\partial \psi}{\partial t} = \hat{H}\psi$$
   - Unitary Crank–Nicolson step: $(I + \frac{i\Delta t}{2}\hat{H})\psi^{n+1} = (I - \frac{i\Delta t}{2}\hat{H})\psi^n$, preserving $\|\psi\|_2^2$ and $\langle \hat{H}\rangle$ to floating-point precision for arbitrary $\Delta t > 0$.
3. **Spectral Operators & Free-Particle Split-Step Propagator (Periodic Domain $[0, L)$)**:
   - Angular wavenumber $k_m = 2\pi\,\mathrm{fftfreq}(N, d=\Delta x)$ (explicit $2\pi$ factor mandatory!).
   - Kinetic operator $\hat{T}\psi = \mathcal{F}^{-1}\!\left(\frac{1}{2}k^2\mathcal{F}\psi\right)$; momentum operator $\hat{p}\psi = \mathcal{F}^{-1}\!\left(k\mathcal{F}\psi\right)$; exact free evolution $\psi(t) = \mathcal{F}^{-1}\!\left(e^{-i\frac{1}{2}k^2 t}\mathcal{F}\psi(0)\right)$.

## 3. Confirmed Parameter & Physical Assumptions Table
| Symbol | Meaning | Value / Domain | Assumption / Guard |
| :--- | :--- | :--- | :--- |
| $\hbar, m$ | Reduced Planck constant & mass | $1.0, 1.0$ | Atomic units throughout |
| $\omega$ | Harmonic angular frequency | $\omega > 0$ | Raises `ValueError` if $\omega \le 0$ |
| $N, \Delta x$ | Grid nodes & uniform spacing | $N \ge 5$ (FD), $N \ge 4$ (FFT) | Uniform grid; real symmetric $\hat{H} = \hat{H}^\dagger$ |
| $\Delta t$ | Time step | $\Delta t > 0$ | Unconditionally unitary under CN; Euler exposed only as instability contrast |

## 4. Rejected Alternatives & Edge Regimes
- **Rejected**: Explicit Forward Euler for production TDSE (amplification $|1 - i E_k\Delta t|^2 = 1 + (E_k\Delta t)^2 > 1$ blows up unconditionally; kept solely as an explicit contrast function `euler_tdse_steps`).
- **Rejected**: Reusing `build_harmonic_hamiltonian(..., omega=1e-9)` as an infinite square well proxy; dedicated `build_box_hamiltonian` isolates the pure Dirichlet kinetic operator cleanly.
- **Rejected**: Omitting the $2\pi$ factor in `np.fft.fftfreq` or calling `np.dot` (non-conjugating) instead of `np.vdot` for complex inner products.
- **Tricky Regimes to Audit**: 100-step CN norm/energy drift, Heisenberg ground-state saturation ($\sigma_x\sigma_p = \frac{1}{2}$ to $10^{-6}$ via spectral $\hat{p}$), moving Gaussian Ehrenfest trajectory $\langle x(t)\rangle = x_0 + k_0 t$, and 3-grid infinite-well $O(\Delta x^2)$ eigenenergy convergence.
