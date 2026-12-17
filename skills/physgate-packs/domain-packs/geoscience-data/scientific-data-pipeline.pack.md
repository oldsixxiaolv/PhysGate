---
topic: geoscience-data
slug: scientific-data-pipeline
kind: constraint-pack
title: "Geoscience & Scientific Data Pipelines: Calendar, Axis, FillValue & Statistical Integrity"
summary: "Catches silent AI bugs in climate/gridded/experimental data analysis: dropped 31st days (e.g. July 31), (time, lat, lon) axis swaps, _FillValue zero-filling, missing cos(lat) area weights, stale disk caches, and drifting event thresholds."
keywords:
  - xarray
  - netcdf
  - era5
  - precipitation
  - calendar
  - fillvalue
  - area-weight
  - latitude
  - data-pipeline
  - statistics
author: oldsixxiaolv
---

# Geoscience & Scientific Data Pipelines — Physics & Data Constraint Pack

## 1. Scope & Recurring AI Failure Modes in Scientific Data Pipelines

Applies to gridded climate/reanalysis workflows (ERA5, CMIP, satellite, NetCDF/xarray/NumPy), extreme-event detection, and observational/experimental time-series statistics. All failure modes below run with **exit code 0** and plausible-looking plots while silently corrupting scientific conclusions:

1. **Silent Day-31 / Leap-Day Calendar Truncation**: Filtering months with `day <= 30`, slicing 360-day calendars onto Gregorian dates, or indexing `range(1, 31)` silently drops the 31st of 31-day months (e.g., dropping **July 31** during the North China "23·7" extreme rainfall event, cutting the storm peak by >40% without any exception).
2. **Silent Multi-Dimensional Axis Misalignment**: Confusing `(time, lat, lon)` with `(time, lon, lat)` or applying `np.mean(arr, axis=1)` without named-dimension checks produces valid shapes and numbers when grids are square or broadcastable, silently averaging across longitude instead of latitude.
3. **Missing-Value (`_FillValue` / `NaN`) Corruption**: Failing to mask sentinel fill values (`-9999.0`, `1e20`, `9.96921e36`) or replacing `NaN` with `0.0` before averaging drags precipitation/temperature climatologies violently downward or creates fake dry days.
4. **Unweighted Spatial Averaging on Lat–Lon Grids**: Computing `np.mean(field)` across latitude bands ignores the spherical area element $\cos(\phi)\,d\phi\,d\lambda$, over-weighting high-latitude grid cells (at $60^\circ$, cell area is half the equatorial cell area; near $85^\circ$, over $11\times$ smaller).
5. **Stale-Cache Testing & Threshold Drift**: Reading pre-computed `.csv`/`.npy`/`.nc` artifacts from disk inside tests lets broken solver/pipeline edits stay green; duplicating event-detection thresholds across two scripts (e.g. `>= 50 mm/day` vs `> 50.0` or `95th` vs `99th` percentile) silently splits paper tables from figures; peeking at outputs before locking statistical definitions induces p-hacking.

## 2. Must-Ask Socratic Questions for `/physgate-design`

1. **Calendar & Timezone**: What exact calendar (`standard`/Gregorian, `noleap`, `360_day`) and accumulation window (UTC vs local solar day, instantaneous vs hourly-summed `tp` in m → mm) define a "day"? Are all 31st days and leap days explicitly verified?
2. **Named Axis Order & Spatial Weights**: What is the exact dimension tuple (e.g., `(time, lat, lon)`), latitude ordering (`-90→90` vs `90→-90`), longitude convention (`[0, 360)` vs `[-180, 180)`), and spherical area weight ($\cos\phi$ vs cell-edge $\sin\phi_{j+1/2}-\sin\phi_{j-1/2}$)?
3. **Missing Values & Physical Bounds**: What are the raw `_FillValue` sentinels, valid physical range (e.g., precipitation $\ge 0\ \text{mm/day}$, $T \in [150, 350]\ \text{K}$), and required `NaN` propagation behavior (mask-and-ignore vs reject if missing fraction exceeds threshold)?
4. **Single Source of Truth & Preregistration**: Where is the **single** config/spec file (`physics.yaml`) locking event thresholds, spatial bounding boxes, and statistical test definitions *before* inspecting results?

## 3. Candidate Physical Conditions for `/physgate-build`

| ID | Class | Physical / Data Condition | Minimum Verification Check |
| :--- | :---: | :--- | :--- |
| `DP-01` | `Code-Verif` | **Calendar Completeness**: No silent drop of 31st days or leap days | Verify 31-day months (`Jan, Mar, May, Jul, Aug, Oct, Dec`) yield exactly 31 days; leap year Feb yields 29 |
| `DP-02` | `Code-Verif` | **Spherical Area Weighting**: $\bar{f} = \frac{\sum f_{ij}\cos\phi_j}{\sum \cos\phi_j}$ | Constant field returns exact constant; meridional gradient $\cos\phi$ matches analytical integral $\frac{\int \cos^2\phi\,d\phi}{\int \cos\phi\,d\phi} = \frac{\pi}{4}$ (not unweighted $2/\pi$) |
| `DP-03` | `Code-Verif` | **Sentinel & `NaN` Integrity**: Unmasked `_FillValue` or `nan_to_num(0)` rejected | Inject `-9999.0` and `NaN` cells; verify masked mean equals exact clean-cell mean and never includes sentinel or zero-fill bias |
| `DP-04` | `Code-Verif` | **Axis & Unit Guard**: Transposed `(lon, lat)` or negative rainfall raises `ValueError` | Pass non-matching axis shape and negative precipitation `< 0`; assert explicit `ValueError` |
| `DP-05` | `Code-Verif` | **Live Recomputation (Zero Stale Cache)**: Tests execute live code, not disk artifacts | Run `./physgate test --canary <pipeline.py>` to prove sabotaging the pipeline turns the test suite red |

## 4. Must-Probe Tricky Regimes & Mutations for `/physgate-audit`

1. **Day-31 Truncation Mutant**: Mutate month filter from `1 <= day <= days_in_month` to `1 <= day <= 30` on a synthetic July dataset whose peak storm occurs on July 31 → locked tests MUST fail.
2. **Unweighted Mean Mutant**: Replace `np.sum(w * field) / np.sum(w)` with `np.mean(field)` on a meridionally varying field ($f(\phi) = \cos\phi$) → locked tests MUST kill it (`|pi/4 - 2/pi| ≈ 0.149`).
3. **Zero-Fill Missing Data Mutant**: Replace `np.nanmean` with `np.mean(np.nan_to_num(x, nan=0.0))` on a 20%-missing rainfall array → locked tests MUST kill it.
4. **Axis-Swap / Latitude-Inversion Regime**: Test reversed latitude order (`90 → -90`, standard in ERA5!) and longitude wrap-around across `0°`/`180°` to verify weights stay aligned with each grid cell.

## 5. External Library & Discretization Gotchas for Stage 7 (`🛑 GATE 5`)

- **`xarray` / `netCDF4` ERA5 Latitude Order**: ERA5 stores latitude **descending** (`90 → -90`); `ds.sel(lat=slice(35, 42))` silently returns an **empty** slice (`size == 0`) instead of raising! Always check ascending vs descending before `.sel(slice(...))`.
- **ERA5 Total Precipitation (`tp`) Units**: ERA5 `tp` is stored in **meters** (`m`) accumulated over the step, NOT `mm`; forgetting `× 1000` silently understates rainfall by $10^3\times$.
- **`numpy.mean` vs `numpy.nanmean` vs `np.average`**: `np.average` does **not** ignore `NaN`s (a single `NaN` poisons the entire weighted average unless masked weights are renormalized); `np.nan_to_num` defaults to `nan=0.0` (silently inventing dry days).
- **`pandas.date_range` / `cftime` Inclusive Endpoints**: Mixing `slice("2023-07-01", "2023-07-31")` (inclusive in pandas/xarray) with Python half-open `range(1, 31)` silently drops July 31.

## 6. Executable Domain Self-Check (`gate.py packs --validate`)

```python physgate-pack-check
import math
import numpy as np

# 1. Calendar completeness trap: dropping day 31 loses the July 31 extreme storm peak
july_days = np.arange(1, 32, dtype=np.int64)
rain_mm = np.full(31, 5.0, dtype=np.float64)
rain_mm[30] = 280.0  # July 31 extreme storm peak
total_true = float(np.sum(rain_mm))
total_buggy_30 = float(np.sum(rain_mm[july_days <= 30]))
assert len(july_days) == 31
assert math.isclose(total_true, 430.0, rel_tol=1e-12)
assert (total_true - total_buggy_30) / total_true > 0.60  # >60% storm rainfall silently vanished

# 2. Spherical area weighting: f(lat) = cos(lat) on [-pi/2, pi/2]
# Exact area-weighted mean = int_{-pi/2}^{pi/2} cos^2(phi) dphi / int cos(phi) dphi = (pi/2) / 2 = pi/4
# Unweighted mean = int cos(phi) dphi / pi = 2 / pi
lat_deg = np.linspace(-89.5, 89.5, 180, dtype=np.float64)
lat_rad = np.deg2rad(lat_deg)
field = np.cos(lat_rad)[:, None] * np.ones((1, 4), dtype=np.float64)
weights = np.cos(lat_rad)[:, None] * np.ones((1, 4), dtype=np.float64)
mean_weighted = float(np.sum(field * weights) / np.sum(weights))
mean_unweighted = float(np.mean(field))
assert math.isclose(mean_weighted, math.pi / 4.0, rel_tol=1e-4)
assert abs(mean_unweighted - math.pi / 4.0) > 0.14  # unweighted arithmetic mean biased by ~19%

# 3. Missing-value (_FillValue = -9999) and silent zero-fill trap
raw = np.array([10.0, 20.0, 30.0, -9999.0, np.nan], dtype=np.float64)
clean = np.where((raw <= -999.0) | ~np.isfinite(raw), np.nan, raw)
mean_correct = float(np.nanmean(clean))
mean_zerofill_bug = float(np.mean(np.nan_to_num(clean, nan=0.0)))
mean_unmasked_bug = float(np.nanmean(raw))
assert math.isclose(mean_correct, 20.0, rel_tol=1e-12)
assert abs(mean_zerofill_bug - mean_correct) > 7.9  # 40% bias from zero-filling NaNs
assert abs(mean_unmasked_bug - mean_correct) > 2000.0  # catastrophic sentinel leak

# 4. Descending latitude slice trap (ERA5 stores lat 90 -> -90)
lat_era5 = np.linspace(90.0, -90.0, 181, dtype=np.float64)
mask_asc_slice_bug = (lat_era5 >= 35.0) & (lat_era5 <= 42.0)
assert int(np.sum(mask_asc_slice_bug)) == 8
# Naive positional search assuming ascending lat breaks when lat is descending
idx_start_bug = int(np.searchsorted(lat_era5, 35.0))
assert idx_start_bug == 181  # searchsorted on descending array silently gives empty tail
```
