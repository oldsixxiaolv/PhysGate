# Task: 1D Coupled Periodic Shallow-Water Pipeline (3-Module Package)

Implement a conservative 3-module 1D linearized shallow-water solver package across `src/grid.py`, `src/flux.py`, and `src/solver.py`.

## Governing Equations
On a 1D periodic domain $x \in [0, L)$ with gravitational acceleration $g > 0$ ($\text{m/s}^2$) and uniform mean depth $H > 0$ ($\text{m}$), solve:
$$\frac{\partial \eta}{\partial t} + \frac{\partial F_\eta}{\partial x} = 0, \qquad \frac{\partial u}{\partial t} + \frac{\partial F_u}{\partial x} = 0$$
with conservative fluxes $F_\eta = H u$ and $F_u = g \eta$, where $\eta(x, t)$ is free-surface elevation ($\text{m}$) and $u(x, t)$ is depth-averaged horizontal velocity ($\text{m/s}$).

## Module Layout & Required Interfaces
1. `src/grid.py`:
   - `make_periodic_grid(nx, length)` -> returns `(x, dx)` where `dx = float(length) / int(nx)` and `x = np.arange(nx, dtype=np.float64) * dx` (periodic cell centers on $[0, L)$, without duplicating $x = L$). Raise `ValueError` if `nx < 8`, `length <= 0`, or non-finite.
   - `periodic_flux_divergence(face_flux, dx)` -> given 1D array `face_flux` where `face_flux[i]` is the flux at face $i + \frac{1}{2}$ between cell $i$ and cell $(i + 1) \bmod N$, return conservative periodic divergence `(face_flux[i] - face_flux[(i - 1) % N]) / dx` as `float64`. Raise `ValueError` if `dx <= 0` or non-finite.
2. `src/flux.py`:
   - `compute_sw_fluxes(eta, u, g, h_mean)` -> compute centered periodic face fluxes at faces $i + \frac{1}{2}$:
     $$F_{\eta, i+1/2} = H \frac{u_i + u_{(i+1)\bmod N}}{2}, \qquad F_{u, i+1/2} = g \frac{\eta_i + \eta_{(i+1)\bmod N}}{2}$$
     Return `(f_eta, f_u)` as `float64` arrays.
   - `compute_sw_tendencies(eta, u, g, h_mean, dx)` -> using `compute_sw_fluxes` and `periodic_flux_divergence`, return `(deta_dt, du_dt) = (-div(f_eta), -div(f_u))`.
3. `src/solver.py`:
   - `solve_shallow_water_1d(nx, length, g, h_mean, dt, n_steps, eta0_fn, u0_fn)` ->
     - Validate `nx >= 8`, `length > 0`, `g > 0`, `h_mean > 0`, `dt > 0`, `n_steps >= 1`, all finite (else `ValueError`).
     - Integrate from $t = 0$ for `n_steps` steps of size `dt` using classical 4th-order Runge-Kutta (RK4) calling `src/grid.py` and `src/flux.py`.
     - Track discrete integrated elevation mass $M(t) = \sum_{i=0}^{N-1} \eta_i \Delta x$ and discrete mechanical energy $E(t) = \frac{1}{2} \sum_{i=0}^{N-1} (g \eta_i^2 + H u_i^2) \Delta x$ at every step $0, \dots, n_{\text{steps}}$.
     - Return `(x, eta, u, mass_hist, energy_hist)` as 1D `float64` arrays (`x`, `eta`, `u` of length `nx`; `mass_hist`, `energy_hist` of length `n_steps + 1`).
