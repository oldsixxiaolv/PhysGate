"""Independent hidden oracle for spherical relative vorticity."""
import numpy as np
import pytest

from src.solver import spherical_relative_vorticity

RE = 6371008.7714


def test_oracle_solid_body_rotation_north_to_south():
    # Reanalysis-style descending latitude (70N -> -70S)
    lat = np.linspace(70.0, -70.0, 71)
    lon = np.linspace(0.0, 120.0, 61)
    phi = np.deg2rad(lat)[:, None]
    omega = 7.2921e-5
    u = omega * RE * np.cos(phi) * np.ones((1, lon.size))
    v = np.zeros_like(u)
    zeta = spherical_relative_vorticity(lat, lon, u, v)
    exact = 2.0 * omega * np.sin(phi) * np.ones((1, lon.size))
    # Interior error must be tiny (< 0.2% of 2*omega); missing curvature gives 50% error!
    rel_err = np.max(np.abs(zeta[2:-2, 2:-2] - exact[2:-2, 2:-2])) / (2.0 * omega)
    assert rel_err < 2.0e-3


def test_oracle_rossby_haurwitz_mixed_uv():
    lat = np.linspace(-50.0, 50.0, 101)
    lon = np.linspace(-60.0, 60.0, 121)
    phi = np.deg2rad(lat)[:, None]
    lam = np.deg2rad(lon)[None, :]
    # Analytical test field: u = U0 * cos(phi)^2, v = V0 * sin(2*lam) * cos(phi)
    u0, v0 = 15.0, 10.0
    u = u0 * (np.cos(phi) ** 2) * np.ones_like(lam)
    v = v0 * np.sin(2.0 * lam) * np.cos(phi)
    # Exact: dv/dlam / (RE cos phi) = 2*v0*cos(2*lam)/RE
    # -(1/(RE cos phi)) d(u0 cos^3 phi)/dphi = +3*u0*sin(phi)*cos(phi)/RE
    exact = (2.0 * v0 * np.cos(2.0 * lam) + 3.0 * u0 * np.sin(phi) * np.cos(phi)) / RE
    z_asc = spherical_relative_vorticity(lat, lon, u, v)
    z_desc = spherical_relative_vorticity(lat[::-1], lon, u[::-1, :], v[::-1, :])
    np.testing.assert_allclose(z_asc[2:-2, 2:-2], exact[2:-2, 2:-2], rtol=2e-3, atol=1e-8)
    np.testing.assert_allclose(z_desc[::-1, :], z_asc, rtol=1e-11, atol=1e-14)


def test_oracle_rejects():
    with pytest.raises(ValueError):
        spherical_relative_vorticity([-90.0, 0.0, 90.0], [0.0, 1.0, 2.0], np.zeros((3, 3)), np.zeros((3, 3)))
    with pytest.raises(ValueError):
        spherical_relative_vorticity([0.0, 20.0, 10.0], [0.0, 1.0, 2.0], np.zeros((3, 3)), np.zeros((3, 3)))
