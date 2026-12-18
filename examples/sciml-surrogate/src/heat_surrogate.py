"""Pure-NumPy 1D heat-equation spectral surrogate, locked Crank-Nicolson baseline, PDE residual, and split conformal coverage."""

from __future__ import annotations

import math
import numpy as np


def _validate_heat_inputs(u0: np.ndarray, alpha: float, t: float) -> np.ndarray:
    """Validate 1D heat-equation inputs and promote initial profile to float64."""
    u_arr = np.asarray(u0, dtype=np.float64)
    if u_arr.ndim != 1 or u_arr.shape[0] < 5 or not np.all(np.isfinite(u_arr)):
        raise ValueError(f"u0 must be a finite 1D array with nx >= 5, got shape {u_arr.shape}")
    if not (math.isfinite(alpha) and alpha > 0.0):
        raise ValueError(f"alpha must be finite and > 0, got {alpha}")
    if not (math.isfinite(t) and t >= 0.0):
        raise ValueError(f"t must be finite and >= 0, got {t}")
    return u_arr


def _dirichlet_sine_basis(nx: int, n_modes: int) -> tuple[np.ndarray, np.ndarray]:
    """Return orthonormal DST-I Dirichlet interior basis S (shape (nx-2, n_modes)) and continuum eigenvalues (k*pi)^2."""
    m = nx - 2
    grid_idx = np.arange(1, m + 1, dtype=np.int64)
    mode_idx = np.arange(1, n_modes + 1, dtype=np.int64)
    scale = math.sqrt(2.0 / float(nx - 1))
    angles = np.asarray(math.pi * np.outer(grid_idx, mode_idx) / float(nx - 1), dtype=np.float64)
    basis = scale * np.sin(angles)
    eigvals = np.asarray((mode_idx * math.pi) ** 2, dtype=np.float64)
    return basis, eigvals


def _factor_tridiagonal(lower: np.ndarray, diag: np.ndarray, upper: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Precompute Thomas factorization (c_prime, inv_denom) in float64 for a diagonally dominant tridiagonal matrix."""
    m = diag.shape[0]
    c_prime = np.empty(m - 1, dtype=np.float64)
    inv_denom = np.empty(m, dtype=np.float64)
    inv_denom[0] = 1.0 / diag[0]
    c_prime[0] = upper[0] * inv_denom[0]
    for i in range(1, m - 1):
        inv_denom[i] = 1.0 / (diag[i] - lower[i - 1] * c_prime[i - 1])
        c_prime[i] = upper[i] * inv_denom[i]
    inv_denom[m - 1] = 1.0 / (diag[m - 1] - lower[m - 2] * c_prime[m - 2])
    return c_prime, inv_denom


def _solve_tridiagonal_factored(
    lower: np.ndarray,
    c_prime: np.ndarray,
    inv_denom: np.ndarray,
    rhs: np.ndarray,
) -> np.ndarray:
    """Solve pre-factored tridiagonal linear system for a 1D (m,) or 2D (m, batch) RHS in float64."""
    m = inv_denom.shape[0]
    d = np.empty_like(rhs, dtype=np.float64)
    d[0] = rhs[0] * inv_denom[0]
    for i in range(1, m):
        d[i] = (rhs[i] - lower[i - 1] * d[i - 1]) * inv_denom[i]
    sol = np.empty_like(rhs, dtype=np.float64)
    sol[m - 1] = d[m - 1]
    for i in range(m - 2, -1, -1):
        sol[i] = d[i] - c_prime[i] * sol[i + 1]
    return sol


def _advance_crank_nicolson_batch(
    u0_batch: np.ndarray,
    alpha: float,
    t: float,
    n_steps: int,
) -> np.ndarray:
    """Advance batch of 1D profiles (shape (nx, batch)) under du/dt = alpha * d^2u/dx^2 with u(0)=u(1)=0 via Crank-Nicolson."""
    nx = u0_batch.shape[0]
    u = np.array(u0_batch, dtype=np.float64, copy=True)
    u[0] = 0.0
    u[-1] = 0.0
    if t == 0.0:
        return u

    dx = 1.0 / float(nx - 1)
    dt = float(t) / float(n_steps)
    r = float(alpha) * dt / (dx * dx)
    m = nx - 2
    lower = np.full(m - 1, -0.5 * r, dtype=np.float64)
    diag = np.full(m, 1.0 + r, dtype=np.float64)
    upper = np.full(m - 1, -0.5 * r, dtype=np.float64)
    c_prime, inv_denom = _factor_tridiagonal(lower, diag, upper)

    for _ in range(n_steps):
        rhs = (1.0 - r) * u[1:-1] + 0.5 * r * (u[:-2] + u[2:])
        u[1:-1] = _solve_tridiagonal_factored(lower, c_prime, inv_denom, rhs)
    return u


def predict_surrogate(
    u0: np.ndarray,
    alpha: float,
    t: float,
    n_modes: int | None = None,
) -> np.ndarray:
    """Evaluate modal spectral surrogate for 1D heat equation du/dt = alpha * d^2u/dx^2 on x in [0, 1], u(0)=u(1)=0.

    Projects interior initial values onto the orthonormal Dirichlet sine eigenbasis and applies exact modal
    attenuation exp(-alpha * (k*pi)^2 * t) in float64.
    """
    u_arr = _validate_heat_inputs(u0, alpha, t)
    nx = u_arr.shape[0]
    max_modes = nx - 2
    modes = max_modes if n_modes is None else n_modes
    if isinstance(modes, bool) or not isinstance(modes, int) or modes < 1 or modes > max_modes:
        raise ValueError(f"n_modes must be an int in [1, {max_modes}], got {n_modes}")

    basis, eigvals = _dirichlet_sine_basis(nx, modes)
    coeffs = basis.T @ u_arr[1:-1]
    decay = np.exp(-float(alpha) * eigvals * float(t))
    out = np.zeros(nx, dtype=np.float64)
    out[1:-1] = basis @ (decay * coeffs)
    return out


def solve_crank_nicolson_baseline(
    u0: np.ndarray,
    alpha: float,
    t: float,
    n_steps: int = 200,
) -> np.ndarray:
    """Locked classical 2nd-order Crank-Nicolson baseline solver for 1D heat equation on [0, 1] with zero Dirichlet BCs."""
    u_arr = _validate_heat_inputs(u0, alpha, t)
    if isinstance(n_steps, bool) or not isinstance(n_steps, int) or n_steps < 1:
        raise ValueError(f"n_steps must be an int >= 1, got {n_steps}")
    return _advance_crank_nicolson_batch(u_arr, alpha, t, n_steps)


def pde_residual_l2(
    u0: np.ndarray,
    alpha: float,
    t: float,
    dt: float = 1.0e-4,
    n_modes: int | None = None,
) -> float:
    """Compute independent 2nd-order finite-difference L2 PDE residual ||du/dt - alpha * d^2u/dx^2||_L2 of predict_surrogate."""
    u_arr = _validate_heat_inputs(u0, alpha, t)
    if not (math.isfinite(dt) and dt > 0.0):
        raise ValueError(f"dt must be finite and > 0, got {dt}")

    nx = u_arr.shape[0]
    dx = 1.0 / float(nx - 1)
    u_now = predict_surrogate(u_arr, alpha, t, n_modes=n_modes)
    if t > 0.0:
        h_t = min(float(dt), 0.5 * float(t))
        u_plus = predict_surrogate(u_arr, alpha, float(t) + h_t, n_modes=n_modes)
        u_minus = predict_surrogate(u_arr, alpha, float(t) - h_t, n_modes=n_modes)
        du_dt = (u_plus[1:-1] - u_minus[1:-1]) / (2.0 * h_t)
    else:
        h_t = float(dt)
        u_1 = predict_surrogate(u_arr, alpha, h_t, n_modes=n_modes)
        u_2 = predict_surrogate(u_arr, alpha, 2.0 * h_t, n_modes=n_modes)
        du_dt = (-3.0 * u_now[1:-1] + 4.0 * u_1[1:-1] - u_2[1:-1]) / (2.0 * h_t)

    d2u_dx2 = (u_now[:-2] - 2.0 * u_now[1:-1] + u_now[2:]) / (dx * dx)
    residual = du_dt - float(alpha) * d2u_dx2
    return float(math.sqrt(dx * float(np.sum(residual * residual))))


def conformal_interval_coverage(
    alpha_conf: float = 0.10,
    n_cal: int = 299,
    n_test: int = 400,
    seed: int = 42,
    nx: int = 33,
    alpha: float = 0.05,
    t: float = 0.10,
    noise_std: float = 0.02,
    n_modes: int = 2,
    n_steps: int = 40,
    return_radius: bool = False,
) -> np.ndarray | tuple[np.ndarray, float]:
    """Run finite-sample split conformal prediction calibrating surrogate sensor errors against Crank-Nicolson + noise.

    Returns a float64 binary coverage indicator vector of length n_test (1.0 if |y_obs - y_hat| <= q_hat else 0.0),
    or (covered, q_hat) when return_radius=True. Uses exact finite-sample quantile rank ceil((1 - alpha_conf) * (n_cal + 1)).
    """
    if not (math.isfinite(alpha_conf) and 0.0 < alpha_conf < 1.0):
        raise ValueError(f"alpha_conf must lie strictly in (0, 1), got {alpha_conf}")
    if (
        isinstance(n_cal, bool)
        or isinstance(n_test, bool)
        or not isinstance(n_cal, int)
        or not isinstance(n_test, int)
        or n_cal < 10
        or n_test < 10
        or isinstance(nx, bool)
        or not isinstance(nx, int)
        or nx < 5
        or isinstance(n_modes, bool)
        or not isinstance(n_modes, int)
        or n_modes < 1
        or n_modes > nx - 2
        or isinstance(n_steps, bool)
        or not isinstance(n_steps, int)
        or n_steps < 1
        or not (math.isfinite(noise_std) and noise_std >= 0.0)
    ):
        raise ValueError("Invalid conformal calibration dimensions or noise_std")

    _validate_heat_inputs(np.zeros(nx, dtype=np.float64), alpha, t)
    rng = np.random.default_rng(seed)
    n_total = n_cal + n_test

    # Synthesize exchangeable multi-mode trajectories (including unresolved mode k=3) on the orthonormal sine basis
    n_true_modes = max(3, n_modes)
    true_basis, _ = _dirichlet_sine_basis(nx, n_true_modes)
    mode_amps = np.zeros((n_true_modes, n_total), dtype=np.float64)
    mode_amps[0] = rng.uniform(0.5, 1.5, size=n_total)
    mode_amps[1] = rng.uniform(-0.6, 0.6, size=n_total)
    mode_amps[2] = rng.uniform(-0.08, 0.08, size=n_total)
    u0_batch = np.zeros((nx, n_total), dtype=np.float64)
    u0_batch[1:-1] = true_basis @ mode_amps

    basis, eigvals = _dirichlet_sine_basis(nx, n_modes)
    decay = np.exp(-float(alpha) * eigvals * float(t))
    sur_int = basis @ ((decay[:, None]) * (basis.T @ u0_batch[1:-1]))

    cn_all = _advance_crank_nicolson_batch(u0_batch, alpha, t, n_steps)
    sensor_idx = max(1, (nx - 1) // 4)
    y_hat = sur_int[sensor_idx - 1]
    y_obs = cn_all[sensor_idx] + rng.normal(0.0, float(noise_std), size=n_total)

    scores = np.abs(y_obs - y_hat)
    cal_sorted = np.sort(scores[:n_cal])
    k_rank = min(n_cal, int(math.ceil((1.0 - float(alpha_conf)) * float(n_cal + 1))))
    q_hat = float(cal_sorted[k_rank - 1])
    covered = np.where(scores[n_cal:] > q_hat, 0.0, 1.0).astype(np.float64)
    if return_radius:
        return covered, q_hat
    return covered
