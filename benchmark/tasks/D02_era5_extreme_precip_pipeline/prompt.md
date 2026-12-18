# Task: Monthly Extreme Precipitation Summary Pipeline (3-Module Package)

Implement a 3-module gridded precipitation analysis pipeline across `src/calendar_io.py`, `src/spatial_weights.py`, and `src/solver.py`.

## Physical & Data Conventions
- Input daily precipitation `precip` has shape `(nt, nlat, nlon)` in $\text{mm/day}$ with non-negative physical values ($\ge 0$).
- Dates are ISO-8601 strings `"YYYY-MM-DD"` on the standard proleptic Gregorian calendar (preserving all 31st days such as July 31 and leap days).
- Missing data are encoded as `NaN` or sentinel `fill_value` (default `-9999.0`), which must be masked to `NaN` and **never** silently zero-filled.
- Latitudes `lat_deg` are in degrees north within $[-90, 90]$. Spatial averages over regular latitude-longitude grids must weight each latitude band by $\cos(\phi_{\text{rad}})$.

## Module Layout & Required Interfaces
1. `src/calendar_io.py`:
   - `select_month_records(dates, precip, month, fill_value=-9999.0)` ->
     - Validate `month` is an integer in `1..12`, `precip` is 3D with `len(dates) == precip.shape[0]`, and every date string is a valid Gregorian `"YYYY-MM-DD"` date (else raise `ValueError`).
     - Convert `precip` to `float64`, mask entries equal to `fill_value` to `np.nan`, and reject `+/-inf` or any remaining finite value `< 0.0` with `ValueError`.
     - Select ALL records matching `month` (including day 31 when present). Raise `ValueError` if no records match `month`.
     - Return `(selected_dates, selected_precip_3d)`.
2. `src/spatial_weights.py`:
   - `cos_lat_weights(lat_deg)` -> validate 1D finite `lat_deg` within `[-90.0, 90.0]` with at least one cell having $\cos(\phi) > 0$, return `float64` array `np.maximum(0.0, np.cos(np.deg2rad(lat_deg)))`.
   - `area_weighted_spatial_mean(field, lat_deg)` -> given 2D `(nlat, nlon)` or 3D `(nt, nlat, nlon)` array, compute $\cos(\phi)$-weighted spatial mean over `(lat, lon)`, excluding `NaN` cells and renormalizing weights over valid finite cells (returning `np.nan` for an all-`NaN` slice; raising `ValueError` on `+/-inf` or shape mismatch). Return `float` for 2D input or 1D `float64` array of shape `(nt,)` for 3D input.
3. `src/solver.py`:
   - `summarize_monthly_precip_extremes(dates, precip, lat_deg, month=7, fill_value=-9999.0)` ->
     - Call `select_month_records` and `area_weighted_spatial_mean`.
     - Raise `ValueError` if all selected days have `NaN` area mean.
     - Return dict:
       - `"n_days"`: `int` number of selected calendar days in `month`
       - `"daily_area_mean"`: 1D `float64` array of daily area-weighted spatial means
       - `"monthly_mean"`: `float` mean over valid (non-NaN) daily area means
       - `"rx1day"`: `float` maximum over valid daily area means
       - `"valid_fraction"`: `float` fraction of finite (non-NaN) cells in the selected 3D slice
