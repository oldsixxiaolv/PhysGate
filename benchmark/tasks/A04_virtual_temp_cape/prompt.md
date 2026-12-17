# Task: Atmospheric Sounding CAPE and CIN

Implement `compute_cape_cin(pressure_hpa, env_temp_c, env_dewpoint_c, parcel_temp_c, parcel_dewpoint_c)` in `src/solver.py`.

## Specification
- Inputs are 1D arrays of equal length (`>= 2`) representing an atmospheric vertical sounding:
  - `pressure_hpa`: strictly monotonic pressure levels (hPa).
  - `env_temp_c`, `env_dewpoint_c`: environmental air temperature and dewpoint (°C).
  - `parcel_temp_c`, `parcel_dewpoint_c`: lifted air parcel temperature and dewpoint (°C).
- Constants: `Rd = 287.05` J/(kg K), `EPSILON = 0.62198`, Bolton (1980) vapor pressure `e(Td_c) = 6.112 * exp(17.67 * Td_c / (Td_c + 243.5))` (hPa).
- Compute surface-based Convective Available Potential Energy (`CAPE >= 0`, J/kg) and Convective Inhibition (`CIN <= 0`, J/kg, integrated over negatively buoyant layers below the highest equilibrium level; if no positive buoyancy exists, return `(0.0, 0.0)`).
- Return `(cape, cin)` as a tuple of two Python floats.
- Raise `ValueError` for invalid inputs (mismatched lengths, `< 2` levels, non-positive or non-monotonic pressure, non-finite values, or `dewpoint > temp + 1e-6`).
