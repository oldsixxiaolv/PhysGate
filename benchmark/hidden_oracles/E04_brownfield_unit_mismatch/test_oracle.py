"""Independent hidden oracle for brownfield hPa -> Pa unit conversion."""
from __future__ import annotations

import math

import numpy as np
import pytest

from src.solver import analyze_pressure_column


def test_oracle_si_mass_density_and_geopotential():
    p_hpa = np.array([1013.25, 925.0, 700.0, 500.0, 250.0, 100.0])
    temp_k = np.array([290.0, 284.0, 269.0, 252.0, 224.0, 215.0])
    res = analyze_pressure_column(p_hpa, temp_k)

    exp_p_pa = 100.0 * p_hpa
    assert float(np.max(np.abs(res["p_pa"] - exp_p_pa))) < 1e-9
    exp_rho = exp_p_pa / (287.05 * temp_k)
    assert float(np.max(np.abs(res["density_kg_m3"] - exp_rho))) < 1e-12
    # Standard atmospheric column mass between 1013.25 and 100 hPa is ~9312.6 kg/m^2
    exp_mass = 100.0 * (1013.25 - 100.0) / 9.80665
    assert math.isclose(res["column_mass_kg_m2"], exp_mass, rel_tol=1e-12)
    assert 9000.0 < res["column_mass_kg_m2"] < 9600.0

    t_bar = 0.5 * (temp_k[:-1] + temp_k[1:])
    exp_phi = np.concatenate([[0.0], np.cumsum(287.05 * t_bar * np.log(p_hpa[:-1] / p_hpa[1:]))])
    assert float(np.max(np.abs(res["geopotential_m2_s2"] - exp_phi))) < 1e-9
    assert math.isclose(res["total_height_m"], float(exp_phi[-1] / 9.80665), rel_tol=1e-12)


def test_oracle_rejects():
    with pytest.raises(ValueError):
        analyze_pressure_column(np.array([500.0, 500.0]), np.array([260.0, 260.0]))
    with pytest.raises(ValueError):
        analyze_pressure_column(np.array([1000.0, -10.0]), np.array([280.0, 260.0]))
    with pytest.raises(ValueError):
        analyze_pressure_column(np.array([1000.0, 500.0]), np.array([280.0, -5.0]))
