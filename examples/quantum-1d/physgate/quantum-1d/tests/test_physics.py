"""Human-locked physics tests for examples/quantum-1d/src/schrodinger_1d.py (atomic units: hbar = m = 1)."""

import math
import numpy as np
import pytest

from src.schrodinger_1d import (
    build_box_hamiltonian,
    build_harmonic_hamiltonian,
    build_stretched_box_hamiltonian,
    cn_tdse_steps,
    euler_tdse_steps,
    fft_kinetic_action,
    fft_momentum_action,
    split_step_free_evolve,
)


# physgate-tier: pde
def test_pc01_hermiticity_ground_state_and_continuum_norm():
    """Code-Verif: H = H^dagger, harmonic ground-state E0 = 0.5, E1 = 1.5, and continuum norm sum(|psi|^2)*dx = 1."""
    xi, dx, H = build_harmonic_hamiltonian(x_min=-6.0, x_max=6.0, n_nodes=257, omega=1.0)
    assert np.max(np.abs(H - H.T.conj())) <= 1e-13 * np.max(np.abs(H))
    evals, evecs = np.linalg.eigh(H)
    # O(dx^2) error at N=257 (dx ~ 0.047) is ~7e-5 (E0) and ~3.4e-4 (E1) -> fits strict pde ceiling rtol=1e-3, atol=1e-4
    assert np.isclose(evals[0], 0.5, rtol=1e-3, atol=1e-4)
    assert np.isclose(evals[1], 1.5, rtol=1e-3, atol=1e-4)
    psi0 = evecs[:, 0] / np.sqrt(np.sum(np.abs(evecs[:, 0]) ** 2) * dx)
    assert np.isclose(np.sum(np.abs(psi0) ** 2) * dx, 1.0, rtol=1e-12, atol=1e-12)

    with pytest.raises(ValueError):
        build_harmonic_hamiltonian(x_min=1.0, x_max=0.0, n_nodes=129)


# physgate-tier: analytical
def test_pc02_heisenberg_saturation_and_100step_unitary_cn_vs_euler_blowup():
    """Code-Verif: Spectral Heisenberg saturation sigma_x*sigma_p = 0.5 to 1e-6, 100-step CN unitarity & energy vs Euler blow-up."""
    # Exact analytical HO ground state on [-8, 8] (boundary tails < 1e-14) checked via spectral momentum operator:
    n_sp = 256
    l_sp = 16.0
    dx_sp = l_sp / n_sp
    x_sp = -0.5 * l_sp + np.arange(n_sp, dtype=np.float64) * dx_sp
    psi_g = (math.pi ** -0.25) * np.exp(-0.5 * (x_sp ** 2))
    psi_g /= np.sqrt(np.sum(np.abs(psi_g) ** 2) * dx_sp)
    p_psi = fft_momentum_action(psi_g, dx_sp)
    sigma_x = math.sqrt(float(np.sum((x_sp ** 2) * (np.abs(psi_g) ** 2)) * dx_sp))
    sigma_p = math.sqrt(float(np.sum(np.abs(p_psi) ** 2) * dx_sp))
    assert sigma_x * sigma_p >= 0.5 * (1.0 - 1e-6)
    assert math.isclose(sigma_x * sigma_p, 0.5, rel_tol=1e-12, abs_tol=1e-12)

    # 100-step unitary Crank-Nicolson evolution vs explicit Forward Euler blow-up:
    _, dx, H = build_harmonic_hamiltonian(x_min=-6.0, x_max=6.0, n_nodes=129, omega=1.0)
    _, evecs = np.linalg.eigh(H)
    psi0 = evecs[:, 0] / np.sqrt(np.sum(np.abs(evecs[:, 0]) ** 2) * dx)
    psi1 = evecs[:, 1] / np.sqrt(np.sum(np.abs(evecs[:, 1]) ** 2) * dx)
    psi_init = (psi0 + 0.5 * psi1).astype(np.complex128)
    psi_init /= np.sqrt(np.sum(np.abs(psi_init) ** 2) * dx)
    e0 = float(np.real(np.vdot(psi_init, H @ psi_init) * dx))

    psi_cn = cn_tdse_steps(H, psi_init, dt=0.05, n_steps=100)
    psi_eu = euler_tdse_steps(H, psi_init, dt=0.05, n_steps=25)
    assert np.isclose(float(np.sum(np.abs(psi_cn) ** 2) * dx), 1.0, rtol=1e-12, atol=1e-12)
    assert np.isclose(float(np.real(np.vdot(psi_cn, H @ psi_cn) * dx)), e0, rtol=1e-12, atol=1e-12)
    assert float(np.sum(np.abs(psi_eu) ** 2) * dx) > 10.0


# physgate-tier: analytical
def test_pc03_fft_2pi_wavenumber_and_parseval():
    """Code-Verif: spectral kinetic operator with k = 2*pi*fftfreq matches analytical -0.5*d2/dx2 & Parseval."""
    n = 128
    dx = (2.0 * math.pi) / n
    x = np.arange(n, dtype=np.float64) * dx
    psi = np.sin(3.0 * x)
    t_num = np.real(fft_kinetic_action(psi, dx))
    t_exact = 0.5 * (3.0 ** 2) * psi
    assert np.allclose(t_num, t_exact, rtol=1e-12, atol=1e-12)
    assert np.isclose(np.sum(np.abs(psi) ** 2) * dx, (dx / n) * np.sum(np.abs(np.fft.fft(psi)) ** 2), rtol=1e-12, atol=1e-12)


# physgate-tier: pde
def test_pc04_three_grid_box_eigenvalue_order():
    """Code-Verif + Soln-Verif: 3-grid O(dx^2) eigenvalue convergence and exact-solution-free Roache (1998) GCI
    (Fs=1.25) for dedicated 1D infinite square well (E1 = pi^2 / 2)."""
    e1_vals: list[float] = []
    errs: list[float] = []
    for n in (33, 65, 129):
        _, _, H_box = build_box_hamiltonian(x_min=0.0, x_max=1.0, n_nodes=n)
        e1 = float(np.linalg.eigvalsh(H_box)[0])
        e1_vals.append(e1)
        errs.append(abs(e1 - 0.5 * (math.pi ** 2)))
    p_obs = math.log(errs[1] / errs[2], 2)
    assert 1.98 <= p_obs <= 2.02
    # Exact-solution-free Roache GCI (Fs=1.25) on 3-grid eigenvalue differences
    d32 = abs(e1_vals[1] - e1_vals[0])
    d21 = abs(e1_vals[2] - e1_vals[1])
    p_sol = math.log(d32 / d21, 2)
    gci_e1 = 1.25 * d21 / ((2.0 ** p_sol) - 1.0)
    assert 1.98 <= p_sol <= 2.02
    assert 1.15 * errs[2] <= gci_e1 <= 1.35 * errs[2]


# physgate-tier: analytical
def test_pc05_moving_gaussian_ehrenfest_group_velocity():
    """Code-Verif: Free-particle Gaussian wavepacket obeys Ehrenfest theorem <x(t)> = x0 + k0*t and <p(t)> = k0."""
    n = 512
    length = 40.0
    dx = length / n
    x = -0.5 * length + np.arange(n, dtype=np.float64) * dx
    x0, k0, sigma0 = -4.0, 2.5, 1.0
    psi0 = np.exp(-((x - x0) ** 2) / (4.0 * sigma0 * sigma0) + 1j * k0 * x)
    psi0 /= np.sqrt(np.sum(np.abs(psi0) ** 2) * dx)

    dt, n_steps = 0.05, 40  # T = 2.0 -> expected <x(T)> = -4.0 + 2.5*2.0 = +1.0
    psi_t = split_step_free_evolve(psi0, dx=dx, dt=dt, n_steps=n_steps)
    norm_t = float(np.sum(np.abs(psi_t) ** 2) * dx)
    x_mean = float(np.sum(x * (np.abs(psi_t) ** 2)) * dx)
    p_mean = float(np.real(np.vdot(psi_t, fft_momentum_action(psi_t, dx)) * dx))
    assert math.isclose(norm_t, 1.0, rel_tol=1e-12, abs_tol=1e-12)
    assert math.isclose(x_mean, x0 + k0 * (dt * n_steps), rel_tol=1e-12, abs_tol=1e-12)
    assert math.isclose(p_mean, k0, rel_tol=1e-12, abs_tol=1e-12)


# physgate-tier: pde
def test_pc06_stretched_grid_hermitian_box_eigenvalue():
    """Code-Verif: Similarity-transformed finite-volume kinetic operator on non-uniform stretched grid is strictly
    Hermitian (H == H^T to machine precision) and reproduces E1 = pi^2/2 on a cosine-clustered mesh."""
    xi_u = np.linspace(0.0, 1.0, 129, dtype=np.float64)
    x_stretched = 0.5 * (1.0 - np.cos(math.pi * xi_u))  # non-uniform Chebyshev-clustered nodes on [0, 1]
    _, _, H_st = build_stretched_box_hamiltonian(x_stretched)
    assert np.max(np.abs(H_st - H_st.T)) <= 1e-13 * np.max(np.abs(H_st))
    e1_st = float(np.linalg.eigvalsh(H_st)[0])
    assert math.isclose(e1_st, 0.5 * (math.pi ** 2), rel_tol=1e-3, abs_tol=1e-4)


# physgate-tier: quadrature
def test_pc07_spherical_and_cylindrical_coordinate_jacobians():
    """Code-Verif: Exact spherical (r^2 sin(theta) dr dtheta dphi) hydrogen 1s normalization and cylindrical
    (r dr dphi) radial Gaussian integral; omitting coordinate Jacobians produces order-unity errors."""
    trapz = getattr(np, "trapezoid", None) or getattr(np, "trapz")
    r = np.linspace(0.0, 25.0, 25001, dtype=np.float64)
    theta = np.linspace(0.0, math.pi, 4001, dtype=np.float64)
    # Hydrogen 1s: psi_100(r) = (1 / sqrt(pi)) * exp(-r) in atomic units (a0 = 1)
    psi_sq = (1.0 / math.pi) * np.exp(-2.0 * r)
    radial_int = float(trapz(psi_sq * (r ** 2), r))
    angular_int = 2.0 * math.pi * float(trapz(np.sin(theta), theta))
    sph_norm = radial_int * angular_int
    assert math.isclose(sph_norm, 1.0, rel_tol=1e-6, abs_tol=1e-8)
    # Omitting r^2 Jacobian breaks normalization by > 50%
    wrong_no_r2 = float(trapz(psi_sq, r)) * angular_int
    assert abs(wrong_no_r2 - 1.0) > 0.5

    # Cylindrical Gaussian integral: int_0^inf int_0^{2pi} exp(-r^2) r dr dphi = pi
    cyl_val = 2.0 * math.pi * float(trapz(np.exp(-(r ** 2)) * r, r))
    assert math.isclose(cyl_val, math.pi, rel_tol=1e-6, abs_tol=1e-8)
    wrong_no_r = 2.0 * math.pi * float(trapz(np.exp(-(r ** 2)), r))
    assert abs(wrong_no_r - math.pi) > 1.0
