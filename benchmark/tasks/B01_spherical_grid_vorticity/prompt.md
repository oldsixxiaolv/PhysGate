# Task: Spherical Relative Vorticity on a Regular Lat-Lon Grid

Implement `spherical_relative_vorticity(lat_deg, lon_deg, u, v)` in `src/solver.py`.

## Specification
- Inputs:
  - `lat_deg`: 1D strictly monotonic latitudes in degrees inside `(-90, 90)` (length `>= 3`).
  - `lon_deg`: 1D strictly monotonic longitudes in degrees (length `>= 3`).
  - `u`, `v`: 2D arrays of shape `(len(lat_deg), len(lon_deg))` for eastward and northward wind velocity (m/s).
- Earth radius `RE = 6371008.7714` m.
- Return the 2D array of vertical relative vorticity $\zeta$ (s^-1) on the spherical Earth using 2nd-order finite differences.
- Raise `ValueError` for invalid grid shapes, non-monotonic coordinates, `|lat_deg| >= 90`, `< 3` points per axis, or non-finite inputs.
