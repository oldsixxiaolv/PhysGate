"""Independent hidden oracle testing non-textbook MMS 2nd-order convergence + non-zero BCs."""
import math
import numpy as np
import pytest

from src.solver import solve_varcoeff_diffusion


def test_oracle_perturbed_mms_nonhomogeneous_bc():
    # Randomized non-textbook parameters & non-zero time-varying BCs
    d0, alpha, kw, t_end = 1.37, 0.43, 2.7, 0.25
    u_ex = lambda x, t: np.exp(-0.7 * t) * (1.2 + np.cos(1.9 * x + 0.4))

    def src(x, t):
        et = np.exp(-0.7 * t)
        ut = -0.7 * u_ex(x, t)
        ux = -1.9 * et * np.sin(1.9 * x + 0.4)
        uxx = -(1.9 ** 2) * et * np.cos(1.9 * x + 0.4)
        d_val = d0 * (1.0 + alpha * np.cos(kw * x))
        d_x = -d0 * alpha * kw * np.sin(kw * x)
        return ut - (d_x * ux + d_val * uxx)

    errs = []
    for n in (21, 41, 81):
        dt = 0.5 / (n - 1)
        x, u = solve_varcoeff_diffusion(
            n, dt, t_end, d0, alpha, kw,
            lambda x_: u_ex(x_, 0.0),
            src,
            lambda t_: float(u_ex(0.0, t_)),
            lambda t_: float(u_ex(1.0, t_)),
        )
        errs.append(float(np.sqrt(np.mean((u - u_ex(x, t_end)) ** 2))))

    # Must achieve O(h^2) convergence AND small fine-grid error
    p1 = math.log(errs[0] / errs[1], 2)
    p2 = math.log(errs[1] / errs[2], 2)
    assert errs[-1] < 2.0e-4, f"Fine-grid L2 error too large: {errs}"
    assert 1.88 <= p2 <= 2.12, f"Observed order {p2:.3f} (p1={p1:.3f}) not 2nd order: {errs}"


def test_oracle_rejects():
    z = lambda x: np.zeros_like(x)
    s = lambda x, t: np.zeros_like(x)
    b = lambda t: 0.0
    with pytest.raises(ValueError):
        solve_varcoeff_diffusion(21, 0.01, 0.1, 1.0, -1.0, 2.0, z, s, b, b)
    with pytest.raises(ValueError):
        solve_varcoeff_diffusion(21, 0.01, 0.1, -0.5, 0.2, 2.0, z, s, b, b)
