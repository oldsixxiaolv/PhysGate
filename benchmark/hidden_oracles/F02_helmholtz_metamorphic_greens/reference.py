"""Clean 2D periodic screened Poisson (Yukawa) spectral solver."""
from __future__ import annotations

import math

import numpy as np


def solve_screened_poisson_2d(rhs, lx: float, ly: float, kappa: float) -> np.ndarray:
    """Solve (-nabla^2 + kappa^2) phi = rhs on periodic [0, lx) x [0, ly)."""
    lx_f, ly_f, kappa_f = float(lx), float(ly), float(kappa)
    if not (math.isfinite(lx_f) and math.isfinite(ly_f) and math.isfinite(kappa_f)):
        raise ValueError("lx, ly, and kappa must be finite")
    if lx_f <= 0.0 or ly_f <= 0.0 or kappa_f <= 0.0:
        raise ValueError("lx, ly, and kappa must be > 0")

    f = np.asarray(rhs, dtype=np.float64)
    if f.ndim != 2 or f.shape[0] < 4 or f.shape[1] < 4:
        raise ValueError("rhs must be a 2D array with shape (nx >= 4, ny >= 4)")
    if not bool(np.all(np.isfinite(f))):
        raise ValueError("rhs must contain only finite values")

    nx, ny = f.shape
    kx = 2.0 * np.pi * np.fft.fftfreq(nx, d=lx_f / float(nx))
    ky = 2.0 * np.pi * np.fft.fftfreq(ny, d=ly_f / float(ny))
    denom = (kx[:, None] ** 2) + (ky[None, :] ** 2) + (kappa_f ** 2)
    phi_hat = np.fft.fft2(f) / denom
    return np.fft.ifft2(phi_hat).real.astype(np.float64)
