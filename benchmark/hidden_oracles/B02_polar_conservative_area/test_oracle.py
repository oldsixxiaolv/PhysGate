"""Independent hidden oracle matching xESMF PR#498 pole-centered grid conservation."""
import math
import numpy as np
import pytest

from src.solver import global_area_mean, spherical_cell_areas

RE = 6371008.7714


@pytest.mark.parametrize("res", [2.5, 5.0, 10.0])
def test_oracle_pole_centered_global_area_exact(res):
    # ERA5/NCEP style pole-centered descending grid
    lat = np.arange(90.0, -90.0 - res / 4.0, -res)
    lon = np.arange(0.0, 360.0, res)
    areas = spherical_cell_areas(lat, lon, radius_m=RE)
    exact_sphere = 4.0 * math.pi * RE * RE
    # Unclipped bounds zero out polar rows and fail 4*pi*R^2!
    assert abs(float(np.sum(areas)) - exact_sphere) / exact_sphere < 1e-12
    # Polar cap cell area = R^2 * dlon_rad * (1 - sin(90 - res/2))
    exp_pole = (RE ** 2) * math.radians(res) * (1.0 - math.sin(math.radians(90.0 - res / 2.0)))
    assert abs(float(areas[0, 0]) - exp_pole) / exp_pole < 1e-12
    assert abs(float(areas[-1, 0]) - exp_pole) / exp_pole < 1e-12


def test_oracle_polar_anomaly_weighted_mean():
    # Field is 100 ONLY at the poles and 0 everywhere else; buggy zero polar area gives 0.0!
    res = 10.0
    lat = np.arange(90.0, -90.1, -res)
    lon = np.arange(0.0, 360.0, res)
    fld = np.zeros((lat.size, lon.size))
    fld[0, :] = 100.0
    fld[-1, :] = 100.0
    got = global_area_mean(fld, lat, lon)
    # Exact fraction of sphere within 5 deg of both poles is 1 - sin(85 deg)
    exact = 100.0 * (1.0 - math.sin(math.radians(85.0)))
    assert abs(got - exact) < 1e-10


def test_oracle_cos2_sphere_integral_and_nan():
    res = 1.0
    lat = np.arange(-90.0, 90.1, res)
    lon = np.arange(0.0, 360.0, res)
    fld = np.cos(np.deg2rad(lat))[:, None] ** 2 * np.ones((1, lon.size))
    # Integral of cos^2(phi) over unit sphere / (4*pi) = 2/3
    assert abs(global_area_mean(fld, lat, lon) - 2.0 / 3.0) < 1e-4
    assert np.isnan(global_area_mean(np.full_like(fld, np.nan), lat, lon))


def test_oracle_rejects():
    with pytest.raises(ValueError):
        spherical_cell_areas([-91.0, 0.0, 91.0], [0.0, 10.0])
    with pytest.raises(ValueError):
        spherical_cell_areas([0.0, 10.0, 5.0], [0.0, 10.0])
