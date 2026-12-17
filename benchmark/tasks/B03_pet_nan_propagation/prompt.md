# Task: Droogers & Allen (2002) Modified Hargreaves Potential Evapotranspiration

Implement `potential_evapotranspiration_da02(tasmin_c, tasmax_c, pr_mm_day, ra_mj_m2_day)` in `src/solver.py`.

## Specification
- Inputs (scalars or broadcastable NumPy arrays): daily minimum/maximum air temperatures `tasmin_c`, `tasmax_c` (°C), daily precipitation `pr_mm_day` (mm/day), and extraterrestrial radiation `ra_mj_m2_day` (MJ m^-2 day^-1).
- Formula (mm/day):
  `tmean = 0.5 * (tasmin_c + tasmax_c)`
  `tr = max(tasmax_c - tasmin_c, 0)`
  `ab = tr - 0.0123 * pr_mm_day`
  `pet = 0.0013 * 0.408 * ra_mj_m2_day * max(tmean + 17.0, 0) * max(ab, 0)**0.76`
- Handle missing observations (`NaN`) properly in scientific climate datasets.
- Return a `float64` NumPy array of broadcasted shape. Raise `ValueError` if any finite `pr_mm_day < 0` or `ra_mj_m2_day < 0`.
