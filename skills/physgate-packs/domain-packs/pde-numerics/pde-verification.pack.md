---
topic: "pde-numerics"
slug: "pde-verification"
kind: "constraint-pack"
title: "PDE & Scientific Numerics: MMS, Verification Tolerance Policy, Stiffness & Cancellation (偏微分方程与科学数值验证约束包)"
summary: "Method of Manufactured Solutions (MMS) 3-grid convergence, Roache (1998) GCI, algebraic vs. discretization error separation, PhysGate tolerance ceilings, CFL/stiffness stability, expm1/log1p cancellation guards, float64 broadcasting, and deterministic RNG."
keywords: ["pde", "mms", "convergence", "tolerance", "stiffness", "cfl", "cancellation", "float64", "rng"]
author: "oldsixxiaolv"
---

# Domain Physics Pack: PDE & Scientific Numerics Verification

> Distilled from ASME V&V 20, Oberkampf & Roy *Verification and Validation in Scientific Computing*, and recurring scientific-Python / SciCode numerical failure modes.

---

## 1. Scope & Recurring AI Failure Modes in PDE & Numerical Solvers

1. **Unbudgeted / Rubber-Stamped Tolerances (Tolerance Policy Violation)**:
   - Setting arbitrary `rtol=1e-2` or `atol=1e-1` to force a buggy solver to pass, instead of deriving tolerances from the actual error budget (rounding, truncation, solver residual, or experimental uncertainty $\pm u_{\text{exp}}$).
2. **Conflating Algebraic Residual with Discretization Error (or Skipping Near-Boundary Order)**:
   - Reporting a tiny linear-solver residual $\|A u - b\|_\infty \approx 10^{-15}$ as proof of PDE accuracy while an $O(h)$ boundary-lag bug silently degrades global or near-boundary accuracy; or checking only one grid instead of $\ge 3$ systematically refined grids ($p_{\text{obs}}$).
3. **Explicit-Time Blow-Up & Unchecked Stiffness**:
   - Using explicit Forward Euler at Fourier number $r = D\Delta t / \Delta x^2 > 0.5$ (or hyperbolic CFL $> 1$), causing silent `inf`/`nan` or oscillatory blow-up instead of verifying unconditional stability of implicit schemes (e.g., Crank–Nicolson / BDF) against an explicit contrast.
4. **Catastrophic Cancellation & Silent Dtype / Broadcasting Bugs**:
   - Evaluating $(1 + x)^k - 1$, $\ln(1 + x)$, or $e^x - 1$ naively at $|x| \sim 10^{-13}$ instead of `np.log1p` / `np.expm1`; silently downcasting `float32` inputs without promoting to `float64`; or accidentally broadcasting `(N, 1) + (N,)` into an `(N, N)` matrix.
5. **Non-Deterministic Stochastic Tests & Unseeded RNG**:
   - Calling global `np.random.rand()` / `random.random()` without an explicit `np.random.default_rng(seed)` handle, making Monte Carlo or noise-perturbation tests flaky and non-reproducible.

---

## 2. Must-Ask Socratic Questions for `/physgate-design` (Stages 1–2)

1. **Formal Order, Boundary Coupling & Tolerance Budget**:
   - *Technical*: What is the expected spatial/temporal order $(p_x, p_t)$, how are boundary conditions coupled at $t^{n+1/2}$ vs. $t^n$, and what is the numerical budget separating machine rounding ($\sim 10^{-14}$), iterative residual ($\le 10^{-4}\|e\|_{L_2}$), discretization truncation, and experimental uncertainty $\pm u_{\text{exp}}$?
   - *Plain-Language*: When we halve the grid spacing, by what factor should the error drop, and how tight can each test be without failing from normal floating-point rounding?
2. **Stiffness, Cancellation Regimes & Stochastic Reproducibility**:
   - *Technical*: Which parameter regimes are stiff ($r \gg 0.5$ or wide eigenvalue spread), which formulas suffer small-argument cancellation ($|x| \ll 1$), and do any randomized perturbations use an explicit `np.random.default_rng(seed)`?
   - *Plain-Language*: Are there extreme ratios or tiny perturbations where naive arithmetic loses precision or explodes, and are all random draws fixed with an explicit seed?

---

## 3. Candidate Physical Conditions for `/physgate-build` (`SPEC.md` & `tests/test_physics.py`)

### PhysGate Verification Tolerance Policy (Single Source of Truth — Mechanically Enforced by `gate.py audit-tolerances`, `gate.py lock`, and `gate.py cross-check --tier`)
| `gate.py --tier` | Verification Tier | Enforced Ceiling (`rtol`, `atol`) | Required Justification |
| :--- | :--- | :---: | :--- |
| `analytical` | Closed-form analytical / conservation identity (`float64`) | `rtol <= 1e-12`, `atol <= 1e-12` | Upper ceiling allowing moderate condition number ($\kappa \lesssim 10^4 \times \epsilon_{\text{mach}}$); tighten further per test when well-conditioned |
| `quadrature` | Quadrature / ODE / truncated infinite integral | `rtol <= 1e-6`, `atol <= 1e-8` | Cite explicit truncation tail + $O(h^p)$ step error |
| `pde` | Discretized PDE comparison (recommended 3-grid MMS $p_{\text{obs}} \in [p-0.05, p+0.08]$ & $\|R_{\text{alg}}\|_\infty \le 10^{-12}, \le 10^{-4}\|e\|_{L_2}$; `gate.py lock` AST-checks refinement loop + numeric-bounded `log(e1/e2)` assert) | `rtol <= 1e-3`, `atol <= 1e-4` | 3 nested grids ($h, h/2, h/4$) in asymptotic range |
| `validation` | Experimental / observational `Validation` | `rtol <= 1e-1`, `atol <= 1e-1` | Must cite published measurement source and exact $\pm u_{\text{exp}}$ uncertainty bar |

- **Core Mandatory Checks**:
  - **MMS 3-Grid Convergence & Solution-Difference Roache GCI**: Smooth non-trivial $\tilde{u}(x, t)$ exercising both interior stencil and time-varying boundary conditions; assert $p_{L_2}$, $p_{L_\infty}$, and near-boundary $p_{\text{bnd}}$, plus **exact-solution-free** Roache (1998, $F_s=1.25$) scalar-SRQ GCI on a scalar response $f_k$ (e.g., centerline $u_k(0.5)$: $\text{GCI}_{\text{SRQ}} = 1.25\,|f_3 - f_2|/(2^{p_{\text{SRQ}}}-1)$) alongside field-$L_2$ solution-difference GCI ($\text{GCI}_{L_2} = 1.25\,\|u_{h/4} - u_{h/2}\|_{L_2}/(2^{p_{\text{sol}}}-1)$). Annotate locked test functions with `# physgate-tier: <analytical|quadrature|pde|validation>` so `gate.py lock` mechanically enforces ceilings and rejects bare `np.allclose` calls.
  - **Explicit vs. Implicit Stiffness Contrast**: At $r = D\Delta t / \Delta x^2 = 50$, assert implicit Crank–Nicolson stays bounded and monotonic while explicit Forward Euler exceeds a blow-up threshold (proving the regime is genuinely stiff).
  - **Catastrophic Cancellation Guard**: Assert `np.expm1(x)` / `np.log1p(x)` matches Taylor series to `< 1e-12` at $|x| = 10^{-13}$ where naive `(1 + x) - 1` or `np.log(1 + x)` loses $> 10$ digits.
  - **Dtype, Shape & Deterministic RNG Guards**: Assert `float32` input promotes to `float64` output, mismatched array shapes raise `ValueError` (never silent `(N, N)` broadcasting), and seeded `np.random.default_rng(42)` perturbations reproduce bit-for-bit.

```python
import math
import numpy as np

# Live solver-invoking template (matches examples/heat-1d-mms/src/diffusion_1d.py):
# physgate-tier: pde
def test_scicode_small_step_precision_and_rng_contraction():
    from src.diffusion_1d import solve_diffusion_1d

    x = np.linspace(0.0, 1.0, 65, dtype=np.float64)
    u0 = np.sin(math.pi * x)
    dt_tiny, diffusivity = 1e-8, 0.25
    _, u_tiny, res = solve_diffusion_1d(u0=u0, diffusivity=diffusivity, t_final=dt_tiny, n_steps=1)
    assert res <= 1e-14
    mid = x.size // 2
    assert math.isclose(float((u_tiny[mid] - u0[mid]) / dt_tiny), -diffusivity * (math.pi ** 2) * float(u0[mid]), rel_tol=1e-3, abs_tol=1e-4)

    rng_a, rng_b = np.random.default_rng(42), np.random.default_rng(42)
    noise_a, noise_b = rng_a.normal(0.0, 1e-5, size=x.size), rng_b.normal(0.0, 1e-5, size=x.size)
    noise_a[0] = noise_a[-1] = noise_b[0] = noise_b[-1] = 0.0
    _, u_pa, _ = solve_diffusion_1d(u0=u0 + noise_a, diffusivity=diffusivity, t_final=0.2, n_steps=40)
    _, u_pb, _ = solve_diffusion_1d(u0=u0 + noise_b, diffusivity=diffusivity, t_final=0.2, n_steps=40)
    assert np.array_equal(u_pa, u_pb)
```

---

## 4. Must-Probe Tricky Regimes & Mutations for `/physgate-audit` (Blank Examiner)

- **Recommended Code Mutants**:
  1. **Boundary-Time Lag**: Evaluate Dirichlet BC at $t^n$ instead of $t^{n+1}$ (kills near-boundary $O(h^2)$ order without crashing);
  2. **Source Midpoint Drop**: Replace $\frac{1}{2}(S^n + S^{n+1})$ with $S^n$ (degrades Crank–Nicolson from $O(\Delta t^2)$ to $O(\Delta t)$);
  3. **Cancellation Regression**: Replace `np.log1p(-Gamma * z / T0)` with `np.log(1.0 - Gamma * z / T0)` at $\Gamma = 10^{-13}$;
  4. **Silent `float32` Downcast**: Drop `dtype=np.float64` promotion so accumulated rounding breaks tight `1e-12` tolerances.
- **Demanding Legal Exam Inputs**:
  - High Fourier stiffness ($r = 50, 200$) with smooth non-zero initial profile;
  - Fine-to-coarse 3-grid sweep ($N \in \{33, 65, 129\}$) checking both $\|e\|_{L_2}$ and $\|e\|_{L_\infty}$;
  - Tiny dimensionless parameter $|x| = 10^{-13}$ (cancellation edge) and `float32` caller arrays.

---

## 5. External Library & Discretization Gotchas for Stage 7 (`🛑 GATE 5`) & Equation X-Ray

| Library / Operator | Common Default Trap | Required Physical Check |
| :--- | :--- | :--- |
| `scipy.integrate.solve_ivp` | Default `rtol=1e-3, atol=1e-6` is orders of magnitude too loose for conservation or MMS | Explicitly set `rtol=1e-10, atol=1e-12` (or tighter than discretization budget) and verify step-size convergence |
| `np.gradient` / finite-difference BCs | One-sided first-order boundary stencils silently drop global $O(h^2)$ to $O(h)$ near walls | Always measure near-boundary error $p_{\text{bnd}}$ alongside interior $p_{L_2}$ |
| `np.allclose` defaults | Default `rtol=1e-5, atol=1e-8` silently masks large errors on small numbers (`1e-9`) | Always specify explicit `rtol` and `atol` justified by the PhysGate Tolerance Policy table above |
| NumPy broadcasting `(N, 1) + (N,)` | Silently creates `(N, N)` outer-sum matrix instead of raising `ValueError` | Assert `arr.ndim == 1` and exact shape equality before arithmetic |
| `np.random.seed()` global state | Shared mutable state leaks across tests and breaks parallel execution | Use explicit local `rng = np.random.default_rng(seed)` instances |

---

## 6. Executable Physics Equation Self-Check (`gate.py packs --validate`)

```python physgate-pack-check
import math
import numpy as np

# 1. Real 3-grid 1D Poisson FD solve (-u'' = pi^2 sin(pi x), u(0)=u(1)=0) -> observed p_L2 ~ 2.00 + algebraic residual + Roache (1998) GCI
grids = [17, 33, 65]
u_sols = []
l2_errs = []
for n in grids:
    h = 1.0 / (n - 1)
    x = np.linspace(0.0, 1.0, n, dtype=np.float64)
    xi = x[1:-1]
    m = xi.size
    a = (2.0 * np.eye(m) - np.eye(m, k=1) - np.eye(m, k=-1)) / (h * h)
    b = (math.pi ** 2) * np.sin(math.pi * xi)
    ui = np.linalg.solve(a, b)
    alg_res = float(np.max(np.abs(a @ ui - b))) / float(np.max(np.abs(b)))
    assert alg_res < 1e-12
    u = np.zeros(n, dtype=np.float64)
    u[1:-1] = ui
    u_sols.append(u)
    l2_errs.append(float(math.sqrt(h * float(np.sum((u[1:-1] - np.sin(math.pi * xi)) ** 2)))))

p_obs = math.log(l2_errs[1] / l2_errs[2], 2)
assert 1.99 <= p_obs <= 2.01
d32 = float(math.sqrt((1.0 / 16.0) * float(np.sum((u_sols[1][::2][1:-1] - u_sols[0][1:-1]) ** 2))))
d21 = float(math.sqrt((1.0 / 32.0) * float(np.sum((u_sols[2][::2][1:-1] - u_sols[1][1:-1]) ** 2))))
p_sol = math.log(d32 / d21, 2)
gci_fine = 1.25 * d21 / ((2.0 ** p_sol) - 1.0)
assert 1.99 <= p_sol <= 2.01
assert 1.20 <= (gci_fine / l2_errs[2]) <= 1.30
```
