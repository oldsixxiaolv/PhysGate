"""Fourier spectral propagator and differentiation operators."""
from __future__ import annotations

import math

import numpy as np


def spectral_propagator(k_ang, c: float, nu: float, t_end: float) -> np.ndarray:
    """Return complex Fourier propagator exp((-i*c*k - nu*k^2)*t_end)."""
    c_f = float(c)
    nu_f = float(nu)
    t_f = float(t_end)
    if not (math.isfinite(c_f) and math.isfinite(nu_f) and math.isfinite(t_f)):
        raise ValueError("c, nu, and t_end must be finite")
    if nu_f < 0.0 or t_f < 0.0:
        raise ValueError("nu and t_end must be >= 0")
    k = np.asarray(k_ang, dtype=np.float64)
    if k.ndim != 1 or k.size < 4 or not bool(np.all(np.isfinite(k))):
        raise ValueError("k_ang must be a finite 1D array of length >= 4")
    return np.exp((-1j * c_f * k - nu_f * (k ** 2)) * t_f)


def spectral_derivative(u, k_ang, order: int = 1) -> np.ndarray:
    """Return real-valued spectral derivative of periodic 1D field u."""
    if isinstance(order, bool) or not isinstance(order, int) or order < 0:
        raise ValueError("order must be an integer >= 0")
    u_arr = np.asarray(u, dtype=np.float64)
    k = np.asarray(k_ang, dtype=np.float64)
    if u_arr.ndim != 1 or u_arr.shape != k.shape:
        raise ValueError("u and k_ang must be 1D arrays with matching shape")
    if not (bool(np.all(np.isfinite(u_arr))) and bool(np.all(np.isfinite(k)))):
        raise ValueError("u and k_ang must be finite")
    return np.fft.ifft(((1j * k) ** order) * np.fft.fft(u_arr)).real.astype(np.float64)
