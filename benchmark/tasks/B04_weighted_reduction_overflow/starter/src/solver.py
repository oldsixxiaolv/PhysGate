"""Overflow-safe, NaN-aware weighted mean and variance."""
from __future__ import annotations


def weighted_mean_and_var(data, weights, axis=0):
    """Compute float64 (weighted_mean, weighted_var) along axis without small-int overflow."""
    raise NotImplementedError
