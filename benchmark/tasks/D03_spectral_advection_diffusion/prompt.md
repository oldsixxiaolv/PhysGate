# Task: 1D Periodic Fourier Spectral Advection-Diffusion Pipeline (3-Module Package)

Implement a 3-module 1D periodic Fourier spectral solver across `src/wavenumbers.py`, `src/operators.py`, and `src/solver.py`.

## Governing Equation
On a 1D periodic domain $x \in [0, L)$ with advection speed $c \in \mathbb{R}$ ($\text{m/s}$) and diffusivity $\nu \ge 0$ ($\text{m}^2/\text{s}$):
$$\frac{\partial u}{\partial t} + c \frac{\partial u}{\partial x} = \nu \frac{\partial^2 u}{\partial x^2}$$
In Fourier space, each angular wavenumber mode $k_m = \frac{2\pi m}{L}$ ($\text{rad/m}$) evolves exactly as:
$$\hat{u}(k_m, t) = \hat{u}(k_m, 0) \exp\!\left((-i c k_m - \nu k_m^2) t\right)$$

## Module Layout & Required Interfaces
1. `src/wavenumbers.py`:
   - `angular_wavenumbers(nx, length)` -> validate `nx >= 4` (int), `length > 0` (finite), and return the 1D `float64` array of **angular** wavenumbers $k = 2\pi \cdot \text{fftfreq}(n_x, d=L/n_x)$ in $\text{rad/m}$.
2. `src/operators.py`:
   - `spectral_propagator(k_ang, c, nu, t_end)` -> validate `c` finite, `nu >= 0` finite, `t_end >= 0` finite, `k_ang` finite 1D array; return `complex128` array $\exp((-i c k - \nu k^2) t_{\text{end}})$.
   - `spectral_derivative(u, k_ang, order=1)` -> validate `order` is an int $\ge 0$ and shapes match; return real-valued `float64` spectral derivative $\mathcal{F}^{-1}((i k)^{\text{order}} \mathcal{F}(u))$.
3. `src/solver.py`:
   - `solve_spectral_advection_diffusion(nx, length, c, nu, t_end, u0_fn)` ->
     - Validate `nx >= 4`, `length > 0`, `nu >= 0`, `t_end >= 0`, `c` finite (else raise `ValueError`).
     - Construct periodic grid `x = np.arange(nx, dtype=np.float64) * (length / nx)` and evaluate `u0 = np.asarray(u0_fn(x), dtype=np.float64)` (must be finite 1D of length `nx`).
     - Compute `k_ang = angular_wavenumbers(nx, length)` and `prop = spectral_propagator(k_ang, c, nu, t_end)`, propagate `u0` via FFT/IFFT, and return `(x, u_final)` as two 1D `float64` arrays of length `nx`.
