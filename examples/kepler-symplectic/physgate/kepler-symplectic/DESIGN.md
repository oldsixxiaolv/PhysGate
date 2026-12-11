# Physics Design Document (`DESIGN.md`) — 2D Kepler Symplectic Integrator (`kepler-symplectic`)

## 1. Governing Equations & Non-Dimensional Units
- **2D Central Kepler Problem** ($\mu = G M = 1$, semi-major axis $a = 1$, period $T = 2\pi$):
  $$\ddot{\mathbf{r}} = -\frac{\mu\,\mathbf{r}}{|\mathbf{r}|^3}, \qquad H = \frac{1}{2}|\mathbf{v}|^2 - \frac{\mu}{|\mathbf{r}|}, \qquad L_z = x v_y - y v_x.$$
- **Eccentric Orbit Initialization**: Perihelion $\mathbf{r}_0 = (1 - e, 0)$, $\mathbf{v}_0 = \left(0, \sqrt{\frac{\mu(1+e)}{1-e}}\right)$ for $e \in [0, 1)$, giving exact $H_0 = -\frac{\mu}{2}$ and $L_{z,0} = \sqrt{\mu(1 - e^2)}$.

## 2. Numerical Scheme & Symplectic Invariants
- **Störmer–Verlet / Velocity-Verlet** (2nd-order, symplectic, time-reversible):
  $$\mathbf{v}_{n+1/2} = \mathbf{v}_n + \frac{\Delta t}{2}\mathbf{a}(\mathbf{r}_n), \quad \mathbf{r}_{n+1} = \mathbf{r}_n + \Delta t\,\mathbf{v}_{n+1/2}, \quad \mathbf{v}_{n+1} = \mathbf{v}_{n+1/2} + \frac{\Delta t}{2}\mathbf{a}(\mathbf{r}_{n+1}).$$
- **Explicit Euler Contrast**: Included strictly to verify that non-symplectic integration suffers secular energy & angular-momentum drift over long times.
- **Harmonic Transfer Matrix**: Exact one-step phase-space Jacobian $M(\omega, \Delta t)$ with $\det(M) = 1$ (Liouville volume preservation) and sharp stability barrier $\omega \Delta t < 2$.

## 3. Scope & Non-Goals
- Fixed-step 2D planar Kepler problem and linear harmonic Jacobian only; relativistic post-Newtonian corrections, 3-body chaos, and adaptive symplectic step-size control are out of scope.
