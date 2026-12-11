"""1D Quantum Mechanics reference solver (atomic units: hbar = m = 1) for quantum-mechanics.pack.md."""

from __future__ import annotations

import math
import numpy as np


def build_harmonic_hamiltonian(x_min: float = -6.0, x_max: float = 6.0, n_nodes: int = 129, omega: float = 1.0) -> tuple[np.ndarray, float, np.ndarray]:
    """Build 2nd-order Dirichlet finite-difference Hamiltonian H = -0.5 d^2/dx^2 + 0.5*omega^2*x^2 on interior nodes."""
    if n_nodes < 5 or x_max <= x_min or omega <= 0.0:
        raise ValueError("Require n_nodes >= 5, x_max > x_min, omega > 0")
    x = np.linspace(x_min, x_max, n_nodes, dtype=np.float64)
    dx = float(x[1] - x[0])
    xi = x[1:-1]
    main_diag = 1.0 / (dx * dx) + 0.5 * (omega * omega) * (xi * xi)
    off_diag = np.full(xi.size - 1, -0.5 / (dx * dx), dtype=np.float64)
    H = np.diag(main_diag) + np.diag(off_diag, 1) + np.diag(off_diag, -1)
    return xi, dx, H


def cn_tdse_steps(H: np.ndarray, psi0: np.ndarray, dt: float, n_steps: int) -> np.ndarray:
    """Advance i dpsi/dt = H psi via unitary Crank-Nicolson for n_steps."""
    if dt <= 0.0 or n_steps < 1:
        raise ValueError("dt > 0 and n_steps >= 1 required")
    eye = np.eye(H.shape[0], dtype=np.complex128)
    lhs = eye + 0.5j * dt * H
    rhs = eye - 0.5j * dt * H
    psi = np.asarray(psi0, dtype=np.complex128).copy()
    for _ in range(n_steps):
        psi = np.linalg.solve(lhs, rhs @ psi)
    return psi


def euler_tdse_steps(H: np.ndarray, psi0: np.ndarray, dt: float, n_steps: int) -> np.ndarray:
    """Explicit Forward Euler TDSE contrast (unconditionally non-unitary / norm-amplifying)."""
    psi = np.asarray(psi0, dtype=np.complex128).copy()
    for _ in range(n_steps):
        psi = psi - 1j * dt * (H @ psi)
    return psi


def build_box_hamiltonian(x_min: float = 0.0, x_max: float = 1.0, n_nodes: int = 129) -> tuple[np.ndarray, float, np.ndarray]:
    """Build pure 2nd-order Dirichlet infinite-well kinetic Hamiltonian H = -0.5 d^2/dx^2 on interior nodes."""
    if n_nodes < 5 or x_max <= x_min:
        raise ValueError("Require n_nodes >= 5 and x_max > x_min")
    x = np.linspace(x_min, x_max, n_nodes, dtype=np.float64)
    dx = float(x[1] - x[0])
    xi = x[1:-1]
    main_diag = np.full(xi.size, 1.0 / (dx * dx), dtype=np.float64)
    off_diag = np.full(xi.size - 1, -0.5 / (dx * dx), dtype=np.float64)
    H = np.diag(main_diag) + np.diag(off_diag, 1) + np.diag(off_diag, -1)
    return xi, dx, H


def build_stretched_box_hamiltonian(x_nodes: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Build similarity-transformed Hermitian finite-volume kinetic operator on a non-uniform stretched 1D grid:
    H^sym_{i,i} = 0.5 / hbar_i * (1/h_{i-1} + 1/h_i), H^sym_{i,i+1} = -0.5 / (h_i * sqrt(hbar_i * hbar_{i+1})),
    where h_k = x_{k+1} - x_k and hbar_i = 0.5 * (h_{i-1} + h_i) for interior nodes i = 1..N-2 (hbar = m = 1)."""
    x = np.asarray(x_nodes, dtype=np.float64)
    if x.ndim != 1 or x.size < 5 or not np.all(np.isfinite(x)) or np.any(np.diff(x) <= 0.0):
        raise ValueError("x_nodes must be strictly increasing finite 1D array with N >= 5")
    h = np.diff(x)  # length N - 1; h[k] = x[k+1] - x[k]
    hbar = 0.5 * (h[:-1] + h[1:])  # dual cell widths at interior nodes 1..N-2 (length N - 2)
    main_diag = 0.5 * (1.0 / h[:-1] + 1.0 / h[1:]) / hbar
    off_diag = -0.5 / (h[1:-1] * np.sqrt(hbar[:-1] * hbar[1:]))
    H = np.diag(main_diag) + np.diag(off_diag, 1) + np.diag(off_diag, -1)
    return x[1:-1], hbar, H


def fft_kinetic_action(psi: np.ndarray, dx: float) -> np.ndarray:
    """Apply spectral kinetic operator T = -0.5 d^2/dx^2 using angular wavenumber k = 2*pi*fftfreq(N, dx)."""
    arr = np.asarray(psi, dtype=np.complex128)
    if arr.ndim != 1 or arr.size < 4 or dx <= 0.0:
        raise ValueError("psi must be 1D (N >= 4) and dx > 0")
    k = 2.0 * math.pi * np.fft.fftfreq(arr.size, d=dx)
    return np.fft.ifft(0.5 * (k * k) * np.fft.fft(arr))


def fft_momentum_action(psi: np.ndarray, dx: float) -> np.ndarray:
    """Apply spectral momentum operator p = -i d/dx (hbar=1) using k = 2*pi*fftfreq(N, dx)."""
    arr = np.asarray(psi, dtype=np.complex128)
    if arr.ndim != 1 or arr.size < 4 or dx <= 0.0:
        raise ValueError("psi must be 1D (N >= 4) and dx > 0")
    k = 2.0 * math.pi * np.fft.fftfreq(arr.size, d=dx)
    return np.fft.ifft(k * np.fft.fft(arr))


def split_step_free_evolve(psi0: np.ndarray, dx: float, dt: float, n_steps: int) -> np.ndarray:
    """Exact unitary free-particle evolution exp(-i * 0.5 * k^2 * dt) per step on a periodic grid."""
    arr = np.asarray(psi0, dtype=np.complex128)
    if arr.ndim != 1 or arr.size < 4 or dx <= 0.0 or dt <= 0.0 or n_steps < 1:
        raise ValueError("Require 1D psi0 (N >= 4), dx > 0, dt > 0, n_steps >= 1")
    k = 2.0 * math.pi * np.fft.fftfreq(arr.size, d=dx)
    phase = np.exp(-0.5j * (k * k) * (dt * n_steps))
    return np.fft.ifft(phase * np.fft.fft(arr))
