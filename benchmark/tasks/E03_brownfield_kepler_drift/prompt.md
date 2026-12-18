# Task: Brownfield 2D Kepler Two-Body Orbit Integrator (Symplectic Fix)

Fix `integrate_kepler_orbit(x0, y0, vx0, vy0, mu, dt, n_steps)` in `src/solver.py`.

## Background
The existing brownfield implementation in `src/solver.py` uses Explicit Forward Euler. While it passes coarse single-step sanity checks, it suffers severe secular drift in both specific orbital energy and specific angular momentum over multi-orbit horizons and breaks time-reversibility. Upgrade the integrator to a 2nd-order symplectic, time-reversible Velocity Verlet (Störmer-Verlet) method.

## Governing Equations & Specification
- Planar gravitational two-body motion with gravitational parameter $\mu = GM > 0$:
  $$\frac{d\mathbf{r}}{dt} = \mathbf{v}, \qquad \frac{d\mathbf{v}}{dt} = -\frac{\mu}{|\mathbf{r}|^3}\mathbf{r}, \qquad \mathbf{r} = (x, y), \quad \mathbf{v} = (v_x, v_y)$$
- Conserved quantities computed at every step $0, \dots, n_{\text{steps}}$:
  - Specific orbital energy: $E = \frac{1}{2}(v_x^2 + v_y^2) - \frac{\mu}{\sqrt{x^2 + y^2}}$
  - Specific angular momentum: $L_z = x v_y - y v_x$
- Integration must support both forward (`dt > 0`) and backward (`dt < 0`) time stepping for time-reversibility verification; reject only `dt == 0`.
- Return `(x, y, vx, vy, energy, lz)` as six 1D `float64` arrays of shape `(n_steps + 1,)`.
- Raise `ValueError` if any parameter is non-finite, `mu <= 0`, `dt == 0`, `n_steps < 1` (or not an integer), or initial radius $\sqrt{x_0^2 + y_0^2} == 0$.
