---
topic: "classical-mechanics"
slug: "symplectic-dynamics"
kind: "constraint-pack"
title: "Classical & Hamiltonian Mechanics: Symplectic Integrators, Conservation Laws & Phase-Space Invariants (经典与哈密顿力学：辛积分、守恒律与相空间不变量)"
summary: "Velocity-Verlet / Stormer-Verlet vs. explicit Euler energy drift, angular momentum L = r x p conservation, Kepler two-body period & eccentricity, Virial theorem, and Liouville phase-space volume preservation (det J = 1)."
keywords: ["hamiltonian", "symplectic", "verlet", "kepler", "angular-momentum", "virial", "liouville", "mechanics", "ode"]
author: "oldsixxiaolv"
---

# Domain Physics Pack: Classical & Hamiltonian Symplectic Dynamics

> Load via `/physgate-packs` when building N-body, molecular dynamics, orbital mechanics, oscillator, or conservative Hamiltonian ODE solvers.

---

## 1. Scope & Recurring AI Failure Modes in Classical Mechanics

1. **Secular Energy Drift from Non-Symplectic Integrators**:
   - Using explicit Forward Euler (or loose default `solve_ivp` RK45 with `rtol=1e-3`) on conservative Hamiltonian systems causes monotone energy growth/decay ($H(t)$ drifts linearly or exponentially instead of oscillating boundedly around $H(0)$).
2. **Broken Leapfrog / Velocity-Verlet Staggering**:
   - Updating position using the old velocity without the half-step acceleration term $\frac{1}{2}a(x_n)\Delta t^2$, or computing $a(x_{n+1})$ from $x_n$, silently collapses 2nd-order symplectic Velocity-Verlet into non-symplectic 1st-order Euler.
3. **Angular Momentum & Center-of-Mass Non-Conservation**:
   - Asymmetric force loops (violating Newton's 3rd law $\mathbf{F}_{ij} = -\mathbf{F}_{ji}$) or non-central force typos break $\mathbf{L} = \mathbf{r}\times\mathbf{p}$ and total momentum $\mathbf{P} = \sum m_i \mathbf{v}_i$.
4. **Coordinate / Unit Confusion ($G M$ vs. $g$, Radians vs. Degrees)**:
   - Mixing orbital radius $r$ with semi-major axis $a$ in Kepler's 3rd law $T = 2\pi\sqrt{a^3/\mu}$, or dropping $r^2$ in central-force effective potential $V_{\text{eff}}(r) = V(r) + L^2/(2mr^2)$.

---

## 2. Stage 1–2 Design Checklist (`DESIGN.md` Must Pin)

- **Hamiltonian & Units**: Explicit $H(q, p) = T(p) + V(q)$, mass/gravitational parameter $\mu = GM$, and SI or natural units ($G = m = 1$).
- **Integrator Class**: Explicitly state symplectic order (e.g., 2nd-order Velocity-Verlet / Störmer-Verlet, 4th-order Yoshida, or Gauss–Legendre implicit Runge–Kutta) and step-size stability limit ($\omega \Delta t < 2$ for harmonic Verlet).
- **Exact Invariants**: Total energy $H$ (bounded oscillation $O(\Delta t^2)$ for symplectic), linear momentum $\mathbf{P}$, angular momentum $\mathbf{L}$, Runge–Lenz vector $\mathbf{A}$ (Kepler), and Jacobian determinant $\det(\partial(q_{n+1}, p_{n+1})/\partial(q_n, p_n)) = 1$.

---

## 3. Mandatory Physical Conditions (`SPEC.md` & Locked `tests/test_physics.py`)

| ID | Physical Condition | Required Quantitative Test | Tier |
| :--- | :--- | :--- | :---: |
| `CM-01` | **Symplectic Bounded Energy vs. Euler Drift** | Over $\ge 10$ periods, Velocity-Verlet energy error stays bounded $O(\Delta t^2)$ with zero secular drift while Forward Euler blows up | `quadrature` |
| `CM-02` | **Time-Reversibility** | Integrating forward $N$ steps then reversing $p \to -p$ (or $\Delta t \to -\Delta t$) for $N$ steps recovers $(q_0, -p_0)$ to `rtol=1e-12` | `analytical` |
| `CM-03` | **Exact Angular Momentum Conservation** | For any central potential $V(\|\mathbf{r}\|)$, $\|\mathbf{L}(t) - \mathbf{L}(0)\| \le 10^{-12} \|\mathbf{L}(0)\|$ at every step under Velocity-Verlet | `analytical` |
| `CM-04` | **Kepler Period & 2nd-Order Convergence** | 3-step refinement ($\Delta t, \Delta t/2, \Delta t/4$) verifies $p_{\text{obs}} \approx 2.0$ on elliptic Kepler orbit and matches $T = 2\pi\sqrt{a^3/\mu}$ | `pde` |
| `CM-05` | **Phase-Space Liouville Volume ($\det J = 1$)** | Jacobian of one symplectic step has $|\det J - 1| \le 10^{-12}$ | `analytical` |

---

## 4. Stage 5 Adversarial Audit Recipe (`AUDIT_REPORT.md`)

- **Recommended Physics Mutants**:
  1. Drop the $\frac{1}{2}a_n\Delta t^2$ term in Velocity-Verlet position update (breaks 2nd-order convergence & time-reversibility);
  2. Replace $a(x_{n+1})$ with $a(x_n)$ in the second half-kick (destroys symplectic energy bound & angular momentum);
  3. Flip sign on centrifugal/gravitational acceleration ($+\mu \mathbf{r}/r^3$ instead of $-\mu \mathbf{r}/r^3$).
- **Demanding Legal Exam Regimes**:
  - High-eccentricity Kepler orbit ($e = 0.7$) probing strong periapsis curvature;
  - Long-horizon integration ($100$ orbital periods) confirming zero secular energy drift;
  - Near-stability harmonic step ($\omega\Delta t = 1.9$ stable vs. $\omega\Delta t = 2.1$ unstable).

---

## 5. External Library & Numerical Gotchas for Stage 7 (`🛑 GATE 5`)

| Library / Operator | Common Default Trap | Required Physical Check |
| :--- | :--- | :--- |
| `scipy.integrate.solve_ivp` | Default `method="RK45"`, `rtol=1e-3, atol=1e-6` is non-symplectic and produces visible secular energy drift in orbits | Never use default `solve_ivp` for long-time Hamiltonian conservation; use symplectic integrators or tighten `rtol=1e-11, atol=1e-13` and monitor $\Delta H(t)$ |
| `np.cross(r, p)` | 2D inputs return scalar z-component while 3D inputs return `(3,)` vector | Pin array shape `(3,)` explicitly in `float64` |
| Force softening $\sqrt{r^2 + \epsilon^2}$ | Non-zero softening $\epsilon$ breaks exact Kepler $1/r$ closed orbits and Runge–Lenz conservation | Document $\epsilon = 0$ for analytical Kepler tests and verify $\epsilon \to 0$ limit |

---

## 6. Executable Physics Equation Self-Check (`gate.py packs --validate`)

```python physgate-pack-check
import math
import numpy as np

# 1. Velocity-Verlet vs Forward Euler on harmonic oscillator H = 0.5*(p^2 + q^2) over 20 periods
dt = 0.05
n_steps = int(round(20.0 * 2.0 * math.pi / dt))
q_v, p_v = 1.0, 0.0
q_e, p_e = 1.0, 0.0
h0 = 0.5 * (p_v * p_v + q_v * q_v)
max_verlet_dh = 0.0
for _ in range(n_steps):
    # Velocity-Verlet (symplectic 2nd-order)
    a_n = -q_v
    q_v = q_v + p_v * dt + 0.5 * a_n * (dt * dt)
    a_np1 = -q_v
    p_v = p_v + 0.5 * (a_n + a_np1) * dt
    max_verlet_dh = max(max_verlet_dh, abs(0.5 * (p_v * p_v + q_v * q_v) - h0))
    # Explicit Forward Euler (non-symplectic)
    q_e, p_e = q_e + p_e * dt, p_e - q_e * dt
assert max_verlet_dh < 1e-3
assert 0.5 * (p_e * p_e + q_e * q_e) > 10.0 * h0

# 2. Exact time-reversibility of Velocity-Verlet to machine precision
q_b, p_b = q_v, -p_v
for _ in range(n_steps):
    a_n = -q_b
    q_b = q_b + p_b * dt + 0.5 * a_n * (dt * dt)
    p_b = p_b + 0.5 * (a_n - q_b) * dt
assert math.isclose(q_b, 1.0, rel_tol=1e-11, abs_tol=1e-11)
assert math.isclose(-p_b, 0.0, rel_tol=1e-11, abs_tol=1e-11)

# 3. Exact 2D Kepler angular momentum conservation L_z = x*vy - y*vx & Liouville det(J) = 1
r = np.array([1.0, 0.0], dtype=np.float64)
v = np.array([0.0, 0.8], dtype=np.float64)  # elliptic orbit (e = 0.36)
L0 = float(r[0] * v[1] - r[1] * v[0])
dt_k = 0.01
for _ in range(500):
    a0 = -r / (float(np.dot(r, r)) ** 1.5)
    r = r + v * dt_k + 0.5 * a0 * (dt_k * dt_k)
    a1 = -r / (float(np.dot(r, r)) ** 1.5)
    v = v + 0.5 * (a0 + a1) * dt_k
L1 = float(r[0] * v[1] - r[1] * v[0])
assert math.isclose(L1, L0, rel_tol=1e-12, abs_tol=1e-12)

# Symplectic harmonic Verlet transfer matrix M has exact det(M) == 1
M = np.array([[1.0 - 0.5 * dt * dt, dt], [-dt * (1.0 - 0.25 * dt * dt), 1.0 - 0.5 * dt * dt]], dtype=np.float64)
assert math.isclose(float(np.linalg.det(M)), 1.0, rel_tol=1e-14, abs_tol=1e-14)
```
