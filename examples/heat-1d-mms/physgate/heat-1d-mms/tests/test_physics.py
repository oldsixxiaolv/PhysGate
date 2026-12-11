"""Human-locked MMS, residual, stiffness, and array-safety tests for examples/heat-1d-mms/src/diffusion_1d.py."""

import math
import numpy as np
import pytest

from src.diffusion_1d import solve_diffusion_1d


def _mms_exact(x: np.ndarray, t: float) -> np.ndarray:
    return np.sin(math.pi * x) * math.exp(-t) + 0.3 * np.cos(2.0 * math.pi * x) * math.exp(-0.5 * t)


def _mms_source(x: np.ndarray, t: float, diffusivity: float) -> np.ndarray:
    # Exact symbolic residual S = du/dt - D d2u/dx2 for u(x,t) = sin(pi x) e^-t + 0.3 cos(2 pi x) e^-0.5t
    term1 = (-1.0 + diffusivity * (math.pi ** 2)) * np.sin(math.pi * x) * math.exp(-t)
    term2 = 0.3 * (-0.5 + diffusivity * (2.0 * math.pi) ** 2) * np.cos(2.0 * math.pi * x) * math.exp(-0.5 * t)
    return term1 + term2


# physgate-tier: pde
def test_pc01_mms_three_grid_order_interior_and_boundary():
    """Code-Verif + Soln-Verif: 3-grid MMS order (interior L2, Linf, near-boundary), exact-solution-free Roache (1998) GCI, and algebraic residual."""
    diffusivity, t_final = 0.25, 0.4
    grid_ns = [33, 65, 129]  # exact nested halving of dx = 1/(N-1)
    u_grids, l2_errs, linf_errs, bnd_errs, alg_res = [], [], [], [], []

    for n in grid_ns:
        dx = 1.0 / (n - 1)
        x0 = np.linspace(0.0, 1.0, n, dtype=np.float64)
        n_steps = (n - 1) * 2  # scale dt proportionally to dx so O(dx^2 + dt^2) = O(h^2)
        x, u_num, max_res = solve_diffusion_1d(
            u0=_mms_exact(x0, 0.0),
            diffusivity=diffusivity,
            t_final=t_final,
            n_steps=n_steps,
            bc_left=lambda t: float(_mms_exact(np.array([0.0]), t)[0]),
            bc_right=lambda t: float(_mms_exact(np.array([1.0]), t)[0]),
            source_fn=lambda xv, t: _mms_source(xv, t, diffusivity),
        )
        u_grids.append(u_num)
        u_ref = _mms_exact(x, t_final)
        err = np.abs(u_num - u_ref)
        l2_errs.append(float(math.sqrt(dx * float(np.sum(err[1:-1] ** 2)))))
        linf_errs.append(float(np.max(err[1:-1])))
        bnd_errs.append(float(max(err[1], err[-2])))
        alg_res.append(max_res)

    p_l2_1 = math.log(l2_errs[0] / l2_errs[1], 2)
    p_l2_2 = math.log(l2_errs[1] / l2_errs[2], 2)
    p_linf_2 = math.log(linf_errs[1] / linf_errs[2], 2)
    p_bnd_2 = math.log(bnd_errs[1] / bnd_errs[2], 2)
    # Formal Crank-Nicolson order is 2.0 in L2 and Linf; near-Dirichlet node err[1] scales as O(h^3) (>= 1.95)
    # and drops to ~1.0 under a 1st-order boundary lag bug.
    assert 1.95 <= p_l2_1 <= 2.08, f"Coarse L2 order {p_l2_1:.3f}"
    assert 1.95 <= p_l2_2 <= 2.08, f"Fine L2 order {p_l2_2:.3f}"
    assert 1.95 <= p_linf_2 <= 2.08, f"Fine Linf order {p_linf_2:.3f}"
    assert p_bnd_2 >= 1.95, f"Boundary-adjacent order degraded to {p_bnd_2:.3f}"

    # Soln-Verif (purely exact-solution-free GCI convergence & magnitude check on scalar SRQ u(0.5) & field L2):
    srq = [float(u[u.size // 2]) for u in u_grids]
    e_srq_32 = abs(srq[1] - srq[0])
    e_srq_21 = abs(srq[2] - srq[1])
    p_srq = math.log(e_srq_32 / e_srq_21, 2)
    gci_srq = 1.25 * e_srq_21 / ((2.0 ** p_srq) - 1.0)
    assert 1.95 <= p_srq <= 2.08, f"Scalar SRQ observed order {p_srq:.3f}"
    assert gci_srq <= 1e-4

    dx0, dx1 = 1.0 / (grid_ns[0] - 1), 1.0 / (grid_ns[1] - 1)
    diff_32 = float(math.sqrt(dx0 * float(np.sum((u_grids[1][::2][1:-1] - u_grids[0][1:-1]) ** 2))))
    diff_21 = float(math.sqrt(dx1 * float(np.sum((u_grids[2][::2][1:-1] - u_grids[1][1:-1]) ** 2))))
    p_sol = math.log(diff_32 / diff_21, 2)
    gci_fine = 1.25 * diff_21 / ((2.0 ** p_sol) - 1.0)
    assert 1.95 <= p_sol <= 2.08, f"Solution-difference observed order {p_sol:.3f}"
    assert gci_fine <= 1e-4

    # MMS GCI calibration check (uses manufactured truth separately to verify Fs=1.25 brackets true error tightly around 1.25x):
    true_srq_err = abs(srq[2] - float(_mms_exact(np.array([0.5]), t_final)[0]))
    assert 1.15 * true_srq_err <= gci_srq <= 1.35 * true_srq_err
    assert 1.15 * l2_errs[2] <= gci_fine <= 1.35 * l2_errs[2]

    # Soln-Verif: algebraic residual must sit orders of magnitude below discretization error.
    for res, disc in zip(alg_res, l2_errs):
        assert res is not None and res <= 1e-12 and res <= 1e-4 * disc

    # Separated spatial (h-only at fine fixed dt) and temporal (dt-only at fine fixed h) orders of accuracy:
    hx_errs = []
    for n_sp in (17, 33, 65):
        x0 = np.linspace(0.0, 1.0, n_sp, dtype=np.float64)
        x_s, u_s, _ = solve_diffusion_1d(
            u0=_mms_exact(x0, 0.0), diffusivity=diffusivity, t_final=t_final, n_steps=1024,
            bc_left=lambda t: float(_mms_exact(np.array([0.0]), t)[0]),
            bc_right=lambda t: float(_mms_exact(np.array([1.0]), t)[0]),
            source_fn=lambda xv, t: _mms_source(xv, t, diffusivity),
        )
        hx_errs.append(float(np.sqrt(np.mean((u_s - _mms_exact(x_s, t_final))[1:-1] ** 2))))
    p_space = math.log(hx_errs[1] / hx_errs[2], 2)
    assert 1.95 <= p_space <= 2.05, f"Separated spatial order {p_space:.3f}"

    # Separated temporal order (dt-only using quadratic-in-x exact-FD MMS u=(1+x(1-x))e^{-3t}, zero spatial truncation error):
    dt_errs = []
    x_tm = np.linspace(0.0, 1.0, 33, dtype=np.float64)
    u_tm_ex = lambda xv, tv: (1.0 + xv * (1.0 - xv)) * math.exp(-3.0 * tv)
    s_tm = lambda xv, tv: (-3.0 * (1.0 + xv * (1.0 - xv)) + 2.0 * diffusivity) * math.exp(-3.0 * tv)
    for n_tm in (8, 16, 32):
        x_t, u_t, _ = solve_diffusion_1d(
            u0=u_tm_ex(x_tm, 0.0), diffusivity=diffusivity, t_final=t_final, n_steps=n_tm,
            bc_left=lambda tv: math.exp(-3.0 * tv),
            bc_right=lambda tv: math.exp(-3.0 * tv),
            source_fn=s_tm,
        )
        dt_errs.append(float(np.sqrt(np.mean((u_t - u_tm_ex(x_t, t_final))[1:-1] ** 2))))
    p_time = math.log(dt_errs[1] / dt_errs[2], 2)
    assert 1.98 <= p_time <= 2.02, f"Separated temporal order {p_time:.3f}"


# physgate-tier: pde
def test_pc02_stiff_stability_monotonicity_and_array_guards():
    """Code-Verif: live solver explicit-euler blow-up vs crank-nicolson r=50 stability, float64 promotion, shape guards & D monotonicity."""
    n = 51
    x = np.linspace(0.0, 1.0, n, dtype=np.float32)  # intentionally pass float32 to test upcast preservation
    u0 = np.sin(math.pi * x)
    # dx = 0.02 -> r = D*dt/dx^2 = 1.0 * 0.02 / 0.0004 = 50.0 >> 0.5
    _, u_stiff, res_stiff = solve_diffusion_1d(u0=u0, diffusivity=1.0, t_final=0.2, n_steps=10, scheme="crank-nicolson")
    assert u_stiff.dtype == np.float64
    assert np.all(np.isfinite(u_stiff)) and np.max(np.abs(u_stiff)) < 1.0
    assert res_stiff <= 1e-12

    # Invoke the live solver's explicit-euler path at the exact same r = 50.0 to prove the regime is genuinely stiff:
    # explicit-euler solves no linear system, so its algebraic residual must be None (never fake 0.0).
    _, u_exp, res_exp = solve_diffusion_1d(u0=u0, diffusivity=1.0, t_final=0.2, n_steps=10, scheme="explicit-euler")
    assert res_exp is None
    assert (not np.all(np.isfinite(u_exp))) or float(np.max(np.abs(u_exp))) > 1e6

    # Nudge diffusivity upward -> faster decay -> strictly smaller peak amplitude
    _, u_slow, _ = solve_diffusion_1d(u0=u0, diffusivity=0.2, t_final=0.1, n_steps=20)
    _, u_fast, _ = solve_diffusion_1d(u0=u0, diffusivity=0.8, t_final=0.1, n_steps=20)
    assert float(np.max(u_fast)) < float(np.max(u_slow))

    # Reject bad shapes, non-positive diffusivity, and mismatched source shapes
    with pytest.raises(ValueError):
        solve_diffusion_1d(u0=np.zeros((5, 5)), diffusivity=0.1, t_final=0.1, n_steps=5)
    with pytest.raises(ValueError):
        solve_diffusion_1d(u0=u0, diffusivity=-0.1, t_final=0.1, n_steps=5)
    with pytest.raises(ValueError):
        solve_diffusion_1d(u0=u0, diffusivity=0.1, t_final=0.1, n_steps=5, source_fn=lambda xv, t: np.ones((xv.size, 1)))


# physgate-tier: pde
def test_pc03_small_step_precision_and_deterministic_rng_contraction():
    """Code-Verif: live solver small-step float64 tendency accuracy (dt=1e-8) and deterministic default_rng perturbation contraction."""
    x = np.linspace(0.0, 1.0, 65, dtype=np.float64)
    u_clean0 = np.sin(math.pi * x)
    # Invoke live solver at tiny dt = 1e-8 s: change (u - u0)/dt must match analytical decay rate -D*pi^2*sin(pi*x)
    # without catastrophic cancellation (float32 would lose all digits here).
    dt_tiny = 1e-8
    diffusivity = 0.25
    _, u_tiny, res_tiny = solve_diffusion_1d(u0=u_clean0, diffusivity=diffusivity, t_final=dt_tiny, n_steps=1)
    assert res_tiny <= 1e-14
    mid = x.size // 2
    num_rate = float((u_tiny[mid] - u_clean0[mid]) / dt_tiny)
    exact_rate = -diffusivity * (math.pi ** 2) * float(u_clean0[mid])
    # Spatial O(dx^2) error on sin(pi*x) at N=65 is ~2e-4 -> budget rtol=1e-3, atol=1e-4
    assert math.isclose(num_rate, exact_rate, rel_tol=1e-3, abs_tol=1e-4)

    # Deterministic seeded perturbation on initial condition must be bit-for-bit reproducible and contractive in Linf:
    rng1 = np.random.default_rng(42)
    rng2 = np.random.default_rng(42)
    noise1 = rng1.normal(0.0, 1e-5, size=x.size)
    noise2 = rng2.normal(0.0, 1e-5, size=x.size)
    noise1[0] = noise1[-1] = 0.0
    noise2[0] = noise2[-1] = 0.0
    _, u_clean, _ = solve_diffusion_1d(u0=u_clean0, diffusivity=diffusivity, t_final=0.2, n_steps=40)
    _, u_p1, _ = solve_diffusion_1d(u0=u_clean0 + noise1, diffusivity=diffusivity, t_final=0.2, n_steps=40)
    _, u_p2, _ = solve_diffusion_1d(u0=u_clean0 + noise2, diffusivity=diffusivity, t_final=0.2, n_steps=40)
    assert np.array_equal(u_p1, u_p2)
    assert float(np.max(np.abs(u_p1 - u_clean))) < float(np.max(np.abs(noise1)))


# physgate-tier: pde
def test_pc04_copper_diffusivity_analytical_eigenmode_benchmark():
    """Code-Verif (physical-scale analytical benchmark, NOT lab thermocouple data):
    Pure copper thermal diffusivity at T = 300 K: alpha_Cu = 1.17e-4 m^2/s (Incropera & DeWitt Table A.1), L = 1.0 m, t = 500 s.
    Verifies numerical eigenmode decay matches exact exp(-alpha_Cu * pi^2 * t) and sensitivity to alpha +/- 3e-6."""
    x = np.linspace(0.0, 1.0, 129, dtype=np.float64)
    u0 = np.sin(math.pi * x)
    mid = x.size // 2
    alpha_cu, t_final = 1.17e-4, 500.0
    exact_ratio = math.exp(-alpha_cu * (math.pi ** 2) * t_final)
    _, u_nom, _ = solve_diffusion_1d(u0=u0, diffusivity=alpha_cu, t_final=t_final, n_steps=200)
    _, u_lo_d, _ = solve_diffusion_1d(u0=u0, diffusivity=1.14e-4, t_final=t_final, n_steps=200)
    _, u_hi_d, _ = solve_diffusion_1d(u0=u0, diffusivity=1.20e-4, t_final=t_final, n_steps=200)
    # O(dx^2 + dt^2) discretization error at N=129, n_steps=200 is ~3e-5 -> budget rtol=1e-4, atol=1e-5
    assert math.isclose(float(u_nom[mid]), exact_ratio, rel_tol=1e-4, abs_tol=1e-5)
    assert float(u_hi_d[mid]) < float(u_nom[mid]) < float(u_lo_d[mid])


# physgate-tier: validation
def test_pc05_discretized_copper_asme_vv20_uncertainty_propagation():
    """Soln-Verif + ASME V&V 20 discretized-PDE uncertainty budget (uses Carslaw-Jaeger reference
    with ASTM E230 Type-K u_D = 0.5 K sensor budget, NOT claimed raw lab thermocouple data):
    combines live 3-grid CN Roache GCI (u_num), Incropera & DeWitt copper diffusivity uncertainty
    (u_in for alpha_Cu = 1.17e-4 +/- 0.03e-4 m^2/s), and u_D into u_val = sqrt(u_num^2 + u_in^2 + u_D^2),
    accepts Cu on |E| <= u_val with u_val / dT_ref <= 0.03, and rejects Al (alpha_Al = 9.71e-5) outside u_val."""
    dt0, t_final = 100.0, 500.0
    alpha_cu, alpha_al = 1.17e-4, 9.71e-5
    # 1. Live 3-grid CN GCI -> u_num
    mids = []
    for n, nt in [(33, 50), (65, 100), (129, 200)]:
        xg = np.linspace(0.0, 1.0, n, dtype=np.float64)
        _, ug, _ = solve_diffusion_1d(u0=dt0 * np.sin(math.pi * xg), diffusivity=alpha_cu, t_final=t_final, n_steps=nt)
        mids.append(float(ug[n // 2]))
    p_obs = math.log(abs(mids[1] - mids[0]) / abs(mids[2] - mids[1]), 2)
    u_num = 1.25 * abs(mids[2] - mids[1]) / ((2.0 ** p_obs) - 1.0)
    # 2. Material diffusivity uncertainty u_in (Incropera & DeWitt Table A.1, +/- 3e-6 m^2/s)
    x129 = np.linspace(0.0, 1.0, 129, dtype=np.float64)
    u0_129 = dt0 * np.sin(math.pi * x129)
    _, u_lo, _ = solve_diffusion_1d(u0=u0_129, diffusivity=alpha_cu - 3e-6, t_final=t_final, n_steps=200)
    _, u_hi, _ = solve_diffusion_1d(u0=u0_129, diffusivity=alpha_cu + 3e-6, t_final=t_final, n_steps=200)
    u_in = 0.5 * abs(float(u_lo[64]) - float(u_hi[64]))
    # 3. Sensor budget u_D = 0.5 K -> ASME V&V 20 RSS u_val
    t_ref, u_d = dt0 * math.exp(-alpha_cu * (math.pi ** 2) * t_final), 0.5
    u_val = math.sqrt((u_num ** 2) + (u_in ** 2) + (u_d ** 2))
    assert u_val / t_ref <= 0.03
    assert abs(mids[2] - t_ref) <= u_val
    # Discriminative model rejection: aluminum diffusivity MUST fail the exact same u_val bar!
    _, u_al, _ = solve_diffusion_1d(u0=u0_129, diffusivity=alpha_al, t_final=t_final, n_steps=200)
    assert abs(float(u_al[64]) - t_ref) > u_val
