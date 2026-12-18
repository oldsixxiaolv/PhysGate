# Task: 2D Periodic Screened Poisson (Modified Helmholtz / Yukawa) Solver

Implement `solve_screened_poisson_2d(rhs, lx, ly, kappa)` in `src/solver.py`.

## Governing Equation
On a 2D periodic rectangular domain $[0, L_x) \times [0, L_y)$ discretized on a uniform grid of shape `(nx, ny)` where axis 0 corresponds to $x$ (`dx = lx / nx`, `x[i] = i * dx`) and axis 1 corresponds to $y$ (`dy = ly / ny`, `y[j] = j * dy`), solve the screened Poisson (Yukawa / modified Helmholtz) PDE:
$$\left(-\nabla^2 + \kappa^2\right) \phi(x, y) = f(x, y)$$
with inverse screening length $\kappa > 0$ ($\text{m}^{-1}$) and source density $f = \text{rhs}$.

## Exact Periodic Spectral Specification
- Angular wavenumbers:
  $$k_x = 2\pi\,\text{fftfreq}(n_x, d=L_x/n_x) \quad (\text{axis 0}), \qquad k_y = 2\pi\,\text{fftfreq}(n_y, d=L_y/n_y) \quad (\text{axis 1})$$
- Spectral Green's operator:
  $$\hat{\phi}(k_x, k_y) = \frac{\hat{f}(k_x, k_y)}{k_x^2 + k_y^2 + \kappa^2}$$
- Return the real-valued 2D `float64` array `phi` of shape `(nx, ny)` via `np.fft.ifft2(phi_hat).real`.
- Raise `ValueError` if `rhs` is not a finite 2D array with `nx >= 4` and `ny >= 4`, or if `lx <= 0`, `ly <= 0`, `kappa <= 0`, or any scalar parameter is non-finite.
