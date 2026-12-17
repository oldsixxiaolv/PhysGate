# Task: Spherical Earth Geopotential <-> Geometric Height Conversion

Implement two functions in `src/solver.py`:
- `height_to_geopotential(height_m)`
- `geopotential_to_height(geopot_j_per_kg)`

## Specification
- Standard Earth constants: `G0 = 9.80665` (m/s^2), spherical Earth radius `RE = 6371008.7714` (m), so `G * M_e = G0 * RE**2`.
- Physical definition: geopotential relative to sea level is `Phi(z) = integral_0^z g(r) dr = G * M_e * (1/RE - 1/(RE + z))`, and `geopotential_to_height` is its inverse `z(Phi)`.
- Accept Python floats or NumPy arrays (`float32` or `float64`); preserve `float32` dtype when given `float32` inputs (as in satellite/reanalysis NetCDF profiles).
- Raise `ValueError` for non-finite inputs, `height_m <= -RE`, or `geopot_j_per_kg >= G0 * RE`.
