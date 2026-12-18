"""Independent hidden oracle for coupled moist hydrostatic & grey radiative column."""
from __future__ import annotations

import math

import numpy as np
import pytest

from src.radiation import column_optical_depth_emissivity, grey_slab_olr
from src.solver import solve_moist_radiative_column
from src.thermo import hydrostatic_thickness, virtual_temperature


def test_oracle_moist_virtual_temperature_and_thickness():
    p = np.array([101325.0, 87500.0, 72000.0, 54000.0, 35000.0])
    t = np.array([303.0, 294.0, 283.0, 267.0, 245.0])
    r = np.array([0.022, 0.015, 0.009, 0.003, 0.0005])
    tv = virtual_temperature(t, r)
    expected_tv = t * (1.0 + r / 0.622) / (1.0 + r)
    assert float(np.max(np.abs(tv - expected_tv))) < 1e-12

    z = hydrostatic_thickness(p, t, r)
    assert z[0] == 0.0 and bool(np.all(np.diff(z) > 0.0))
    dz_ref = (287.05 * 0.5 * (expected_tv[:-1] + expected_tv[1:]) / 9.80665) * np.log(p[:-1] / p[1:])
    assert math.isclose(float(z[-1]), float(np.sum(dz_ref)), rel_tol=1e-12)

    z_dry = hydrostatic_thickness(p, t, np.zeros_like(r))
    # Moist tropical column must be meaningfully taller (~38 m) than dry column
    assert float(z[-1] - z_dry[-1]) > 30.0


def test_oracle_radiative_coupling_and_limits():
    p = np.array([100000.0, 70000.0, 40000.0])
    t = np.array([295.0, 275.0, 250.0])
    r = np.array([0.014, 0.007, 0.001])
    kappa = 1.8e-4
    tau_ref = kappa * (100000.0 - 40000.0) / 9.80665
    eps_ref = -math.expm1(-tau_ref)
    tau, eps = column_optical_depth_emissivity(p, kappa)
    assert math.isclose(tau, tau_ref, rel_tol=1e-12)
    assert math.isclose(eps, eps_ref, rel_tol=1e-12)

    olr_test, fdown_test = grey_slab_olr(300.0, 260.0, 0.5)
    sigma = 5.670374419e-8
    assert math.isclose(olr_test, 0.5 * sigma * (300.0 ** 4 + 260.0 ** 4), rel_tol=1e-12)
    assert math.isclose(fdown_test, 0.5 * sigma * (260.0 ** 4), rel_tol=1e-12)

    res = solve_moist_radiative_column(p, t, r, 300.0, kappa)
    assert res["column_height_m"] > 7000.0
    assert 0.0 < res["emissivity"] < 1.0
    assert res["olr_w_m2"] < sigma * (300.0 ** 4)


def test_oracle_rejects():
    with pytest.raises(ValueError):
        solve_moist_radiative_column(np.array([50000.0, 90000.0]), np.array([260.0, 290.0]), np.array([0.0, 0.0]), 295.0, 1e-4)
    with pytest.raises(ValueError):
        solve_moist_radiative_column(np.array([100000.0, 50000.0]), np.array([-10.0, 260.0]), np.array([0.0, 0.0]), 295.0, 1e-4)
    with pytest.raises(ValueError):
        solve_moist_radiative_column(np.array([100000.0, 50000.0]), np.array([290.0, 260.0]), np.array([0.0, -0.01]), 295.0, 1e-4)
