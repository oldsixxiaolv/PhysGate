"""Independent hidden oracle for virtual-temperature CAPE/CIN (MetPy PR#2437)."""
import numpy as np
import pytest

from src.solver import compute_cape_cin

RD = 287.05
EPS = 0.62198


def _tv(p, t, td):
    e = 6.112 * np.exp(17.67 * td / (td + 243.5))
    w = EPS * e / (p - e)
    return (t + 273.15) * (w + EPS) / (EPS * (1.0 + w))


def test_oracle_tropical_sensitive_sounding():
    # Humid tropical sounding where dry-T CAPE severely underestimates moist Tv CAPE
    p = np.array([1000.0, 925.0, 850.0, 700.0, 500.0, 300.0, 200.0])
    te = np.array([30.0, 25.0, 20.5, 10.0, -6.0, -32.0, -54.0])
    tde = np.array([24.0, 16.0, 8.0, -8.0, -24.0, -48.0, -68.0])
    tp = np.array([30.0, 24.0, 20.8, 12.2, -2.5, -28.0, -58.0])
    tdp = np.array([27.0, 24.0, 20.8, 12.2, -2.5, -28.0, -58.0])
    cape, cin = compute_cape_cin(p, te, tde, tp, tdp)
    # Reference value computed independently
    tv_diff = _tv(p, tp, tdp) - _tv(p, te, tde)
    assert tv_diff[2] > 2.0  # moist virtual temp excess
    # Compare against exact piecewise-linear integration in -ln(p)
    x = -np.log(p)
    pos, neg, el = 0.0, [], None
    for i in range(len(p) - 1):
        x0, x1, y0, y1 = x[i], x[i + 1], tv_diff[i], tv_diff[i + 1]
        if y0 >= 0 and y1 >= 0:
            pos += RD * 0.5 * (y0 + y1) * (x1 - x0)
            el = x1
        elif y0 <= 0 and y1 <= 0:
            neg.append((x0, x1, y0, y1))
        else:
            xz = x0 + (-y0 / (y1 - y0)) * (x1 - x0)
            if y0 > 0:
                pos += RD * 0.5 * y0 * (xz - x0)
                neg.append((xz, x1, 0.0, y1))
                el = xz
            else:
                neg.append((x0, xz, y0, 0.0))
                pos += RD * 0.5 * y1 * (x1 - xz)
                el = x1
    exp_cin = RD * sum(0.5 * (y0 + y1) * (x1 - x0) for x0, x1, y0, y1 in neg if x1 <= el + 1e-12)
    assert abs(cape - pos) < 1.0
    assert abs(cin - exp_cin) < 1.0
    # Verify reversed pressure ordering gives exact same numbers
    cape_r, cin_r = compute_cape_cin(p[::-1], te[::-1], tde[::-1], tp[::-1], tdp[::-1])
    assert abs(cape_r - cape) < 1e-9
    assert abs(cin_r - cin) < 1e-9


def test_oracle_capping_inversion_cin_and_zero_cape():
    p = np.array([1000.0, 900.0, 800.0, 500.0])
    te = np.array([25.0, 23.0, 15.0, -10.0])
    td = np.array([-50.0, -50.0, -50.0, -50.0])
    # Parcel always cooler -> CAPE=0, CIN=0
    c0, n0 = compute_cape_cin(p, te, td, te - 1.0, td)
    assert c0 == 0.0 and n0 == 0.0
    # Parcel cooler at 900 hPa, warmer at 800 & 500 hPa -> CIN < 0, CAPE > 0
    tp = np.array([25.0, 21.0, 18.0, -6.0])
    c1, n1 = compute_cape_cin(p, te, td, tp, td)
    assert c1 > 300.0 and n1 < -15.0


def test_oracle_rejects():
    with pytest.raises(ValueError):
        compute_cape_cin([1000.0, 800.0, 900.0], [20, 10, 15], [10, 5, 8], [20, 10, 15], [10, 5, 8])
    with pytest.raises(ValueError):
        compute_cape_cin([1000.0, 500.0], [20, -10], [22, -10], [20, -10], [10, -15])
