"""Symplectic Velocity-Verlet vs. Explicit Euler integrator for 2D Kepler & 1D oscillator systems."""

from __future__ import annotations

import math
import numpy as np


def kepler_accel(pos: np.ndarray, mu: float = 1.0) -> np.ndarray:
    """Central Newtonian gravitational acceleration a = -mu * r / |r|^3 in 2D."""
    r = np.asarray(pos, dtype=np.float64)
    if r.shape != (2,) or not np.all(np.isfinite(r)):
        raise ValueError("pos must be a finite 2D vector of shape (2,)")
    if not math.isfinite(mu) or mu <= 0.0:
        raise ValueError("gravitational parameter mu must be finite and > 0")
    r2 = float(r[0] * r[0] + r[1] * r[1])
    if r2 <= 0.0:
        raise ValueError("singular origin |r| = 0 in Kepler potential")
    inv_r3 = 1.0 / (r2 * math.sqrt(r2))
    return -mu * inv_r3 * r


def kepler_energy_and_angular_momentum(pos: np.ndarray, vel: np.ndarray, mu: float = 1.0) -> tuple[float, float]:
    """Return specific mechanical energy H = 0.5*|v|^2 - mu/|r| and z-angular momentum L_z = x*v_y - y*v_x."""
    r = np.asarray(pos, dtype=np.float64)
    v = np.asarray(vel, dtype=np.float64)
    if r.shape != (2,) or v.shape != (2,) or not (np.all(np.isfinite(r)) and np.all(np.isfinite(v))):
        raise ValueError("pos and vel must be finite 2D vectors")
    r_mag = math.hypot(float(r[0]), float(r[1]))
    if r_mag <= 0.0:
        raise ValueError("singular origin |r| = 0")
    energy = 0.5 * float(v[0] * v[0] + v[1] * v[1]) - mu / r_mag
    lz = float(r[0] * v[1] - r[1] * v[0])
    return energy, lz


def integrate_kepler(
    pos0: np.ndarray,
    vel0: np.ndarray,
    dt: float,
    n_steps: int,
    mu: float = 1.0,
    method: str = "verlet",
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Integrate 2D Kepler problem for n_steps with fixed step dt (positive or negative for time-reversal).

    Returns final (pos, vel) and full histories (energies, lz_values) of length n_steps + 1.
    """
    if not math.isfinite(dt) or dt == 0.0:
        raise ValueError("dt must be finite and non-zero")
    if not isinstance(n_steps, int) or n_steps < 1:
        raise ValueError("n_steps must be an integer >= 1")
    if method not in ("verlet", "euler"):
        raise ValueError("method must be 'verlet' or 'euler'")

    r = np.asarray(pos0, dtype=np.float64).copy()
    v = np.asarray(vel0, dtype=np.float64).copy()
    energies = np.empty(n_steps + 1, dtype=np.float64)
    lzs = np.empty(n_steps + 1, dtype=np.float64)
    energies[0], lzs[0] = kepler_energy_and_angular_momentum(r, v, mu=mu)

    if method == "verlet":
        a = kepler_accel(r, mu=mu)
        for i in range(1, n_steps + 1):
            v_half = v + 0.5 * dt * a
            r = r + dt * v_half
            a = kepler_accel(r, mu=mu)
            v = v_half + 0.5 * dt * a
            energies[i], lzs[i] = kepler_energy_and_angular_momentum(r, v, mu=mu)
    else:
        for i in range(1, n_steps + 1):
            a = kepler_accel(r, mu=mu)
            r = r + dt * v
            v = v + dt * a
            energies[i], lzs[i] = kepler_energy_and_angular_momentum(r, v, mu=mu)

    return r, v, energies, lzs


def harmonic_verlet_step_matrix(omega: float, dt: float) -> np.ndarray:
    """Exact one-step phase-space Jacobian M for 1D Velocity-Verlet on q'' = -omega^2 * q."""
    if not (math.isfinite(omega) and omega > 0.0 and math.isfinite(dt) and dt > 0.0):
        raise ValueError("omega and dt must be finite and > 0")
    if omega * dt >= 2.0:
        raise ValueError(f"Harmonic Verlet stability barrier violated: omega*dt={omega * dt:.4f} >= 2.0")
    w2 = omega * omega
    return np.array(
        [
            [1.0 - 0.5 * w2 * dt * dt, dt],
            [-w2 * dt * (1.0 - 0.25 * w2 * dt * dt), 1.0 - 0.5 * w2 * dt * dt],
        ],
        dtype=np.float64,
    )
