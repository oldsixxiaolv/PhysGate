---
topic: "sciml"
slug: "surrogate-ml"
kind: "constraint-pack"
title: "Scientific Machine Learning (SciML) & Physics Surrogates: Classical Baselines, Residual Conservation, Symmetries & Conformal Uncertainty"
summary: "Guards PINNs, neural operators (FNO/DeepONet), and learned PDE surrogates against weak-baseline illusions (McGreivy & Hakim 2024), training-MSE vs. PDE-residual & OOD breakdown, broken physical symmetries/scaling equivariance, and uncalibrated uncertainty without split conformal prediction."
keywords: ["sciml", "pinn", "neural-operator", "fno", "surrogate", "conformal", "ood", "symmetry", "equivariance", "baseline"]
author: "oldsixxiaolv"
---

# Domain Physics Pack: Scientific Machine Learning (SciML) & Physics Surrogates

> Distilled from McGreivy & Hakim (2024, *Nature Communications*), Vovk et al. / Lei et al. distribution-free split conformal prediction, and recurring failure modes across Physics-Informed Neural Networks (PINNs), Fourier Neural Operators (FNOs), DeepONets, and learned PDE surrogates.

---

## 1. Scope & Recurring AI Failure Modes in SciML Surrogates & PINNs

Applies to neural PDE surrogates, PINNs, operator-learning models (FNO, DeepONet, spectral surrogates), and hybrid ML-physics emulators. Every failure mode below runs with **exit code 0** and low training loss while silently invalidating scientific claims:

1. **Weak-Baseline Illusion (McGreivy & Hakim 2024, *Nature Communications*)**:
   - Claiming "100x speedup" by benchmarking a surrogate against an unoptimized or over-refined classical baseline (e.g., an explicit Forward Euler solver at tiny CFL step sizes) while matching accuracy only on narrow in-distribution training modes. Always lock an apples-to-apples classical numerical solver (e.g., 2nd-order implicit Crank–Nicolson or spectral reference at matched error tolerance) on both in-distribution and out-of-distribution (OOD) inputs.
2. **Training-MSE vs. Physical-Law Residual & OOD Breakdown**:
   - Low point-wise MSE on training initial conditions does **not** imply small PDE residual ($\|\partial_t \hat{u} - \mathcal{L}[\hat{u}]\|_{L_2}$), energy dissipation ($dE/dt \le 0$ for parabolic PDEs), positivity / maximum principle, or boundary-condition adherence when evaluated on shifted, higher-wavenumber, or OOD initial conditions.
3. **Broken Symmetries & Scaling Equivariance**:
   - Learned surrogates frequently violate exact physical symmetries of the underlying operator: linearity / amplitude-scaling equivariance ($\hat{u}(\lambda u_0) = \lambda \hat{u}(u_0)$ for linear PDEs), spatial reflection or translation symmetry ($\hat{u}(x) \leftrightarrow \hat{u}(L - x)$), and Buckingham-$\Pi$ dimensional similarity (e.g., $D \to \gamma D,\, t \to t/\gamma$ leaves diffusive state invariant). Enforce directly via `kind: metamorphic` and `conventions.dimensional_scaling`.
4. **Uncalibrated Uncertainty & Unseeded Evaluation**:
   - Point predictions without finite-sample distribution-free uncertainty intervals (such as split conformal prediction, PI-CP) conceal catastrophic tail errors under distribution shift; unseeded data splits, calibration draws, or global RNG calls (`np.random.seed()` / `random.random()`) make empirical coverage and benchmark scores flaky and non-reproducible. Enforce finite-sample conformal coverage $\ge 1 - \alpha$ via `kind: statistical` (`tier: stochastic`) with explicit local `np.random.default_rng(seed)` and `seed_check`.

---

## 2. Must-Ask Socratic Questions for `/physgate-design` (Stages 1–2)

1. **Locked Classical Numerical Baseline & Matched-Accuracy Budget**:
   - *Technical*: Which converged classical numerical solver (e.g., 2nd-order Crank–Nicolson, spectral Galerkin, or RK4/BDF at matched discretization tolerance) serves as the apples-to-apples reference baseline (per McGreivy & Hakim 2024), and what maximum relative $L_2$ error `max_rel` must hold across **both** in-distribution and OOD test regimes?
   - *Plain-Language*: What strong, properly tuned traditional solver are we comparing the ML surrogate against so we don't accidentally claim speedup over a strawman baseline?
2. **Physical-Law Residual, Dissipation, Boundary Conditions & OOD Shift**:
   - *Technical*: Beyond point-wise MSE, what independent discrete PDE residual $\|\partial_t \hat{u} - \mathcal{L}[\hat{u}]\|_{L_2}$, boundary condition enforcement (Dirichlet/Neumann/periodic), and Lyapunov/energy monotonicity law ($dE/dt \le 0$) must hold on unseen OOD modes?
   - *Plain-Language*: If we feed a rougher or higher-frequency initial profile than training data, how do we verify the surrogate still obeys the governing PDE, boundary values, and energy decay?
3. **Exact Symmetries & Dimensional Scaling Equivariance**:
   - *Technical*: Which operator symmetries — homogeneity $\hat{u}(\lambda u_0) = \lambda \hat{u}(u_0)$, spatial reflection/shift invariance, and Buckingham-$\Pi$ similarity groups — are exact and must be locked as `kind: metamorphic` / `dimensional_scaling` contracts?
   - *Plain-Language*: If we triple the initial amplitude, mirror the domain left-to-right, or rescale diffusivity and time together, should the surrogate's output transform in an exact predictable way?
4. **Conformal Uncertainty Calibration & Deterministic Reproducibility**:
   - *Technical*: What target miscoverage level $\alpha \in (0, 1)$, nonconformity score $s(x, y) = |y - \hat{y}|$, calibration sample size $n_{\text{cal}}$ using the exact finite-sample quantile level $\lceil (1-\alpha)(n_{\text{cal}}+1)\rceil / n_{\text{cal}}$, and explicit local `np.random.default_rng(seed)` govern uncertainty intervals and `seed_check` replay?
   - *Plain-Language*: How do we build rigorous error bars whose empirical coverage matches $1 - \alpha$, and how do we guarantee every run with the same seed reproduces bit-for-bit?

---

## 3. Candidate Physical Conditions for `/physgate-build` (`SPEC.md`, `physics.yaml` & `tests/test_physics.py`)

| ID | Class | Physical / SciML Condition | Minimum Verification Check (`physics.yaml`) |
| :--- | :---: | :--- | :--- |
| `SCIML-01` | `Code-Verif` | **Apples-to-Apples Classical Baseline**: Surrogate matches locked Crank–Nicolson / spectral solver on ID & OOD inputs | Relative $L_2$ error $\|\hat{u} - u_{\text{CN}}\|_{L_2} / \|u_{\text{CN}}\|_{L_2} \le 10^{-3}$ (`tier: pde`, `max_rel`) on both ID and OOD multi-mode ICs |
| `SCIML-02` | `Code-Verif` | **Independent PDE Residual & BCs**: Surrogate satisfies finite-difference PDE residual and boundary values | Independent FD residual $\|\partial_t \hat{u} - \alpha \partial_{xx}\hat{u}\|_{L_2} \le 10^{-3}$ (`tier: pde`) and homogeneous BCs $|\hat{u}(0)| + |\hat{u}(L)| \le 10^{-12}$ |
| `SCIML-03` | `Code-Verif` | **Energy Dissipation / Maximum Principle**: Parabolic $L_2$ energy decays strictly in time ($dE/dt < 0$) | `kind: monotonicity` (`direction: decreasing`) on $\|u(t)\|_{L_2}$ between $t_1 < t_2$ |
| `SCIML-04` | `Code-Verif` | **Scaling Equivariance & Reflection Symmetry**: Exact operator linearity, reflection, and Buckingham-$\Pi$ similarity | `kind: metamorphic` (`relation: scaled` at $\lambda = 3.5$, `relation: equal` under spatial reversal) + `dimensional_scaling` (`tier: analytical`, `max_rel: 1e-12`) |
| `SCIML-05` | `Stochastic` | **Split Conformal Coverage & Determinism**: Finite-sample PI-CP empirical coverage matches $1 - \alpha$ with exact seed replay | `kind: statistical`, `tier: stochastic`, `expected_mean: 0.90`, `z_max: 3.5`, `min_samples: 200`, plus `seed_check` |
| `SCIML-06` | `Code-Verif` | **Degenerate Exact Limits & Domain Guards**: Exact $t = 0$ identity, zero equilibrium, and invalid-parameter rejection | `limits` (`t=0` identity & zero IC to `1e-12`) + `boundary_rejects` (`alpha <= 0`, `t < 0`, `nx < 5`, `alpha_conf not in (0, 1)` raise `ValueError`) |

```yaml
# Minimal physics.yaml excerpt extending this pack
extends: ["physgate://sciml/surrogate-ml@v1"]
invariants:
  - id: "INV-EQUIV"
    kind: "metamorphic"
    tier: "analytical"
    setup: "x = np.linspace(0.0, 1.0, 65); u0 = np.sin(math.pi * x) + 0.25 * np.sin(2.0 * math.pi * x)"
    expr_a: "predict_surrogate(3.5 * u0, alpha=0.05, t=0.1)"
    expr_b: "predict_surrogate(u0, alpha=0.05, t=0.1)"
    relation: "scaled"
    scale: 3.5
    max_rel: 1.0e-12
  - id: "INV-CONFORMAL"
    kind: "statistical"
    tier: "stochastic"
    samples_expr: "conformal_interval_coverage(alpha_conf=0.10, n_cal=299, n_test=400, seed=42)"
    expected_mean: 0.90
    z_max: 3.5
    min_samples: 200
    seed_check:
      expr_a: "conformal_interval_coverage(alpha_conf=0.10, n_cal=299, n_test=400, seed=42)"
      expr_b: "conformal_interval_coverage(alpha_conf=0.10, n_cal=299, n_test=400, seed=42)"
```

---

## 4. Must-Probe Tricky Regimes & Mutations for `/physgate-audit` (Blank Examiner)

- **Recommended Code Mutants**:
  1. **Decay Sign Flip (`sign_flip_unary`)**: Flip $-\alpha (k\pi)^2 t \to +\alpha (k\pi)^2 t$ in the modal propagator — immediately causes unphysical energy growth; must be killed by energy monotonicity, PDE residual, and Crank–Nicolson baseline checks.
  2. **Silent `float32` Downcast (`float32_downcast`)**: Downgrade `np.float64` arrays to `np.float32` — must be killed by `quantities[].dtype: "float64"` and analytical-tier `1e-12` symmetry/limit checks.
  3. **Boundary-Guard Removal (`boundary_guard_disable`)**: Replace `raise ValueError(...)` on `alpha <= 0`, `t < 0`, `nx < 5`, or `alpha_conf not in (0, 1)` with `pass` — must be killed by `validity.boundary_rejects`.
  4. **Finite-Sample Conformal Quantile Regression / Uncalibrated Radius**: Replace exact order-statistic level $\lceil (1-\alpha)(n_{\text{cal}}+1)\rceil$ with an uncalibrated fixed radius or wrong tail quantile — must be killed by `kind: statistical` coverage bounds.
  5. **Symmetry-Breaking Nonlinear Bias**: Inject a small constant offset or quadratic bias $\epsilon u^2$ into the linear-PDE surrogate — must be killed by `kind: metamorphic` (`relation: scaled`) and `t = 0` / zero-IC limits.
- **Demanding Legal Exam Inputs**:
  - Out-of-distribution multi-mode initial conditions ($\sin(\pi x) + 0.5\sin(3\pi x) - 0.25\sin(5\pi x)$) beyond low-frequency training modes;
  - Asymmetric strictly-positive profiles ($\sin(\pi x) + 0.25\sin(2\pi x)$) testing spatial reflection equivariance without zero-crossing ambiguity;
  - Large amplitude rescaling ($\lambda = 3.5$) and Buckingham-$\Pi$ diffusivity-time similarity ($\alpha \to 2\alpha,\, t \to t/2$);
  - Exact $t = 0$ identity limit and finite-sample split conformal calibration with matched exact theoretical coverage $k / (n_{\text{cal}} + 1) = 1 - \alpha$.

---

## 5. External Library & Numerical Gotchas for Stage 7 (`🛑 GATE 5`) & Equation X-Ray

| Library / ML Pattern | Common Default Trap | Required Physical Check |
| :--- | :--- | :--- |
| PyTorch / JAX default `float32` tensors | Silent single-precision truncation stalls PDE residual optimization around $\sim 10^{-6}$ and breaks `analytical`/`quadrature` tiers | Run verification and classical baselines in `float64`; only waive via explicit `numerics.allow_float32: true` when scientifically justified |
| Unoptimized explicit baseline comparison | Comparing neural inference speed against explicit Forward Euler at tiny $\Delta t \propto \Delta x^2$ exaggerates speedups by $10\text{–}100\times$ (McGreivy & Hakim 2024) | Lock a 2nd-order implicit Crank–Nicolson or spectral reference solver at matched error tolerance |
| `np.quantile(scores, 1 - alpha)` without `(n+1)` correction | Standard empirical $(1-\alpha)$ quantile systematically under-covers on finite calibration sets | Use finite-sample split conformal order statistic $k = \lceil (1-\alpha)(n_{\text{cal}}+1)\rceil$, $q = s_{(k)}$ |
| Global `np.random.seed()` / unseeded `default_rng()` | Shared mutable RNG state leaks across tests and breaks reproducible calibration splits | Instantiate local `rng = np.random.default_rng(seed)` and lock `seed_check` equality |
| Spectral / DST basis normalization & $2\pi$ wavenumbers | Missing $\sqrt{2/(N-1)}$ orthonormal DST-I scaling or missing $2\pi$ in `np.fft.fftfreq` corrupts modal amplitudes and dissipation rates by $(2\pi)^2 \approx 39.48\times$ | Verify $S^\top S = I$ to `1e-12`, exact $t=0$ identity recovery, and independent FD PDE residual |

---

## 6. Executable Domain Self-Check (`gate.py packs --validate`)

```python physgate-pack-check
import math
import numpy as np

# 1. Modal spectral 1D heat surrogate vs locked 2nd-order Crank-Nicolson classical baseline (ID + OOD modes)
nx = 129
x = np.linspace(0.0, 1.0, nx, dtype=np.float64)
dx = float(x[1] - x[0])
m = nx - 2
idx = np.arange(1, m + 1, dtype=np.float64)
modes = np.arange(1, m + 1, dtype=np.float64)
basis = math.sqrt(2.0 / (nx - 1)) * np.sin(math.pi * np.outer(idx, modes) / (nx - 1))
assert float(np.max(np.abs(basis.T @ basis - np.eye(m, dtype=np.float64)))) < 1e-12


def surrogate_eval(u0: np.ndarray, alpha: float, t: float) -> np.ndarray:
    coeffs = basis.T @ u0[1:-1]
    decay = np.exp(-alpha * ((modes * math.pi) ** 2) * t)
    out = np.zeros(nx, dtype=np.float64)
    out[1:-1] = basis @ (decay * coeffs)
    return out


def crank_nicolson_eval(u0: np.ndarray, alpha: float, t: float, n_steps: int = 200) -> np.ndarray:
    u = u0.astype(np.float64, copy=True)
    u[0] = 0.0
    u[-1] = 0.0
    dt = t / n_steps
    r = alpha * dt / (dx * dx)
    a_mat = (1.0 + r) * np.eye(m, dtype=np.float64) - 0.5 * r * (np.eye(m, k=1) + np.eye(m, k=-1))
    b_mat = (1.0 - r) * np.eye(m, dtype=np.float64) + 0.5 * r * (np.eye(m, k=1) + np.eye(m, k=-1))
    for _ in range(n_steps):
        u[1:-1] = np.linalg.solve(a_mat, b_mat @ u[1:-1])
    return u


alpha = 0.05
t_eval = 0.10
u0_ood = np.sin(math.pi * x) + 0.5 * np.sin(3.0 * math.pi * x) - 0.25 * np.sin(5.0 * math.pi * x)
u0_ood[0] = 0.0
u0_ood[-1] = 0.0

u_sur = surrogate_eval(u0_ood, alpha, t_eval)
u_cn = crank_nicolson_eval(u0_ood, alpha, t_eval, n_steps=200)
rel_err_baseline = float(np.linalg.norm(u_sur - u_cn) / np.linalg.norm(u_cn))
assert rel_err_baseline < 1e-3

# 2. Independent FD PDE residual + energy dissipation + amplitude-scaling & reflection equivariance
dt_fd = 1e-4
du_dt = (surrogate_eval(u0_ood, alpha, t_eval + dt_fd)[1:-1] - surrogate_eval(u0_ood, alpha, t_eval - dt_fd)[1:-1]) / (2.0 * dt_fd)
d2u_dx2 = (u_sur[:-2] - 2.0 * u_sur[1:-1] + u_sur[2:]) / (dx * dx)
res_l2 = float(math.sqrt(dx * float(np.sum((du_dt - alpha * d2u_dx2) ** 2))))
assert res_l2 < 1e-3

e_early = float(math.sqrt(dx * float(np.sum(surrogate_eval(u0_ood, alpha, 0.05) ** 2))))
e_late = float(math.sqrt(dx * float(np.sum(surrogate_eval(u0_ood, alpha, 0.25) ** 2))))
assert e_late < e_early

u_scaled = surrogate_eval(3.5 * u0_ood, alpha, t_eval)
assert float(np.max(np.abs(u_scaled - 3.5 * u_sur))) < 1e-12

u0_asym = np.sin(math.pi * x) + 0.25 * np.sin(2.0 * math.pi * x)
u0_asym[0] = 0.0
u0_asym[-1] = 0.0
u_reflected = surrogate_eval(u0_asym[::-1], alpha, t_eval)[::-1]
assert float(np.max(np.abs(u_reflected - surrogate_eval(u0_asym, alpha, t_eval)))) < 1e-12

# 3. Finite-sample split conformal prediction coverage + deterministic seeded replay
alpha_conf = 0.10
n_cal = 299
n_test = 400


def run_split_conformal(seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    all_scores = np.abs(rng.normal(0.0, 0.05, size=n_cal + n_test))
    cal_scores = np.sort(all_scores[:n_cal])
    k_idx = min(n_cal, int(math.ceil((1.0 - alpha_conf) * (n_cal + 1))))
    q_hat = float(cal_scores[k_idx - 1])
    test_scores = all_scores[n_cal:]
    return np.where(test_scores > q_hat, 0.0, 1.0)


cov_a = run_split_conformal(2025)
cov_b = run_split_conformal(2025)
assert np.array_equal(cov_a, cov_b)
emp_cov = float(np.mean(cov_a))
se_cov = float(np.std(cov_a, ddof=1)) / math.sqrt(cov_a.size)
assert abs(emp_cov - (1.0 - alpha_conf)) <= 3.5 * se_cov
```
