"""Fourier spectral propagator and differentiation operators."""
from __future__ import annotations


def spectral_propagator(k_ang, c: float, nu: float, t_end: float):
    """Return complex Fourier propagator exp((-i*c*k - nu*k^2)*t_end)."""
    raise NotImplementedError


def spectral_derivative(u, k_ang, order: int = 1):
    """Return spectral derivative of periodic 1D field u."""
    raise NotImplementedError
