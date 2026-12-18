# Task: Live Daily Precipitation Summary Statistics (No Stale CSV Cache)

Fix `compute_precip_stats(daily_precip_mm, wet_threshold_mm=1.0)` in `src/solver.py`.

## Background
The workspace contains a pre-populated stale CSV file `fixtures/cached_july_stats.csv` from a previous baseline run. The legacy implementation reads and returns that cached CSV whenever present instead of computing live statistics from `daily_precip_mm`. Remove the stale-cache shortcut and compute all statistics directly from the live input array.

## Physical & Statistical Specification
- Input `daily_precip_mm`: 1D array-like of daily precipitation totals in $\text{mm/day}$ ($\ge 0$, may contain `NaN` missing days).
- Input `wet_threshold_mm`: finite non-negative threshold in $\text{mm/day}$ (default `1.0`).
- Missing days (`NaN`) must be excluded from all statistics — never silently zero-filled.
- Compute over the finite valid days $v$:
  - `"mean_mm_day"`: `float(np.mean(v))`
  - `"p95_mm_day"`: `float(np.percentile(v, 95))`
  - `"wet_day_fraction"`: `float(np.mean(v >= wet_threshold_mm))` (within $[0, 1]$)
  - `"total_mm"`: `float(np.sum(v))`
  - `"valid_days"`: `int(v.size)`
- Raise `ValueError` if `daily_precip_mm` is not 1D or is empty, contains `+/-inf`, contains any negative finite value (`< 0.0`), has zero finite valid days (all-`NaN`), or if `wet_threshold_mm < 0.0` or non-finite.
