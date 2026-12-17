# Task: Spherical Grid Cell Areas and Area-Weighted Global Mean

Implement two functions in `src/solver.py`:
- `spherical_cell_areas(lat_deg, lon_deg, radius_m=6371008.7714)`
- `global_area_mean(field, lat_deg, lon_deg)`

## Specification
- Inputs: 1D strictly monotonic grid-center coordinates `lat_deg` (in `[-90, 90]`, length `>= 2`) and `lon_deg` (length `>= 2`), supporting both cell-centered grids and pole-centered global grids (e.g. `90, 87.5, ..., -90`).
- `spherical_cell_areas` returns a 2D `float64` array of shape `(len(lat_deg), len(lon_deg))` giving the exact spherical surface area (m^2) of each grid cell by inferring cell boundaries from centers.
- `global_area_mean` returns the NaN-aware area-weighted mean of 2D `field` of shape `(len(lat_deg), len(lon_deg))` (returning `np.nan` if all values are `NaN`).
- Raise `ValueError` for `< 2` coordinates, non-monotonic coordinates, `|lat_deg| > 90`, `radius_m <= 0`, non-finite coordinates, or shape mismatch.
