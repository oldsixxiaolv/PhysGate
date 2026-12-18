"""1D overdamped Langevin / Ornstein-Uhlenbeck Euler-Maruyama SDE solver."""
from __future__ import annotations


def simulate_ou_langevin(x0: float, gamma: float, diff_coeff: float, dt: float, n_steps: int, n_paths: int, seed: int):
    """Simulate n_paths Euler-Maruyama OU trajectories and return terminal positions x_final."""
    raise NotImplementedError
