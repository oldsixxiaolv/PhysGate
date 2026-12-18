"""Geoscience & climate data metrics with pole-safe spherical cell areas, NaN-safe PET, and ERA5 coordinate guards."""

from __future__ import annotations

import math
import numpy as np

EARTH_RADIUS_M = 6_371_000.0


def spherical_cell_area(
    lat_edges_deg: np.ndarray,
    lon_edges_deg: np.ndarray,
    radius_m: float = EARTH_RADIUS_M,
) -> np.ndarray:
    """Compute exact conservative spherical cell areas A_{i,j} = R^2 |dlon| |sin(lat_{i+1}) - sin(lat_i)| [m^2].

    Supports both ascending (-90 -> 90) and descending ERA5 (90 -> -90) latitude edges without polar singularities.
    """
    if not (math.isfinite(radius_m) and radius_m > 0.0):
        raise ValueError("radius_m must be finite and > 0")
    lat_e = np.asarray(lat_edges_deg, dtype=np.float64)
    lon_e = np.asarray(lon_edges_deg, dtype=np.float64)
    if lat_e.ndim != 1 or lat_e.size < 2 or not np.all(np.isfinite(lat_e)):
        raise ValueError("lat_edges_deg must be a finite 1D array with >= 2 edges")
    if lon_e.ndim != 1 or lon_e.size < 2 or not np.all(np.isfinite(lon_e)):
        raise ValueError("lon_edges_deg must be a finite 1D array with >= 2 edges")
    if float(np.min(lat_e)) < -90.0 - 1e-12 or float(np.max(lat_e)) > 90.0 + 1e-12:
        raise ValueError("lat_edges_deg must lie within [-90, 90] degrees")
    dlat = np.diff(lat_e)
    dlon = np.diff(lon_e)
    if not (np.all(dlat > 0.0) or np.all(dlat < 0.0)):
        raise ValueError("lat_edges_deg must be strictly monotonic")
    if not (np.all(dlon > 0.0) or np.all(dlon < 0.0)):
        raise ValueError("lon_edges_deg must be strictly monotonic")

    lat_rad = np.deg2rad(np.clip(lat_e, -90.0, 90.0))
    dlon_rad = np.abs(np.deg2rad(dlon))
    dsin_lat = np.abs(np.diff(np.sin(lat_rad)))
    return (radius_m * radius_m) * np.outer(dsin_lat, dlon_rad)


def area_weighted_mean(
    field: np.ndarray,
    lat_edges_deg: np.ndarray,
    lon_edges_deg: np.ndarray,
    fill_values: tuple[float, ...] = (-9999.0, 1.0e20),
) -> float:
    """Compute exact spherical-area-weighted spatial mean, masking NaN and sentinel _FillValue entries without zero-fill."""
    arr = np.asarray(field, dtype=np.float64)
    areas = spherical_cell_area(lat_edges_deg, lon_edges_deg)
    if arr.shape != areas.shape:
        raise ValueError(f"field shape {arr.shape} does not match grid cell shape {areas.shape}")
    mask = ~np.isfinite(arr)
    for fv in fill_values:
        mask = mask | (arr == float(fv))
    valid = ~mask
    if not np.any(valid):
        raise ValueError("field contains no valid (unmasked, finite) cells")
    w_valid = areas[valid]
    return float(np.sum(w_valid * arr[valid]) / np.sum(w_valid))


def potential_evapotranspiration_hargreaves(
    tmean_c: np.ndarray,
    tmin_c: np.ndarray,
    tmax_c: np.ndarray,
    ra_mm_day: np.ndarray,
) -> np.ndarray:
    """Compute NaN-preserving Hargreaves-Samani (1985) reference PET [mm/day].

    Strictly propagates NaN wherever any input is missing (never silently replaces NaN with 0.0).
    """
    tm = np.asarray(tmean_c, dtype=np.float64)
    tn = np.asarray(tmin_c, dtype=np.float64)
    tx = np.asarray(tmax_c, dtype=np.float64)
    ra = np.asarray(ra_mm_day, dtype=np.float64)
    if not (tm.shape == tn.shape == tx.shape == ra.shape):
        raise ValueError("All PET input arrays must have identical shapes")

    any_nan = np.isnan(tm) | np.isnan(tn) | np.isnan(tx) | np.isnan(ra)
    valid = ~any_nan
    if np.any(valid & (~np.isfinite(tm) | ~np.isfinite(tn) | ~np.isfinite(tx) | ~np.isfinite(ra))):
        raise ValueError("Infinite values are not allowed in PET inputs")
    if np.any(valid & (ra < 0.0)):
        raise ValueError("Extraterrestrial radiation ra_mm_day must be >= 0")
    if np.any(valid & (tx < tn)):
        raise ValueError("Daily tmax_c must be >= tmin_c on all valid days")

    out = np.full(tm.shape, np.nan, dtype=np.float64)
    if np.any(valid):
        tdiff = tx[valid] - tn[valid]
        raw = 0.0023 * ra[valid] * (tm[valid] + 17.8) * np.sqrt(tdiff)
        out[valid] = np.maximum(raw, 0.0)
    return out


def monthly_precip_summary(
    daily_precip_mm: np.ndarray,
    days: np.ndarray,
    month_days: int = 31,
    fill_values: tuple[float, ...] = (-9999.0, 1.0e20),
) -> dict[str, float]:
    """Summarize daily precipitation [mm/day] over a complete calendar month without day<=30 truncation or zero-fill."""
    precip = np.asarray(daily_precip_mm, dtype=np.float64)
    day_idx = np.asarray(days, dtype=np.int64)
    if precip.ndim != 1 or day_idx.ndim != 1 or precip.shape != day_idx.shape:
        raise ValueError("daily_precip_mm and days must be 1D arrays with identical length")
    if not isinstance(month_days, int) or isinstance(month_days, bool) or not (28 <= month_days <= 31):
        raise ValueError("month_days must be an integer in [28, 31]")
    expected_days = set(range(1, month_days + 1))
    present_days = set(int(d) for d in day_idx.tolist())
    if not expected_days.issubset(present_days):
        missing = sorted(expected_days - present_days)
        raise ValueError(f"Incomplete calendar month (expected 1..{month_days}); missing day(s): {missing}")

    mask = ~np.isfinite(precip)
    for fv in fill_values:
        mask = mask | (precip == float(fv))
    valid = ~mask
    if not np.any(valid):
        raise ValueError("No valid precipitation observations after masking _FillValue/NaN")
    vals = precip[valid]
    if float(np.min(vals)) < 0.0:
        raise ValueError("Valid precipitation values must be >= 0 mm/day")
    return {
        "total_mm": float(np.sum(vals)),
        "mean_mm": float(np.mean(vals)),
        "max_mm": float(np.max(vals)),
        "valid_days": float(vals.size),
    }


def slice_latitude_band(
    field: np.ndarray,
    lat_deg: np.ndarray,
    lat_min: float,
    lat_max: float,
) -> tuple[np.ndarray, np.ndarray]:
    """Slice a latitude band [lat_min, lat_max] safely for both ascending (-90..90) and descending ERA5 (90..-90) grids."""
    if not (math.isfinite(lat_min) and math.isfinite(lat_max) and lat_min <= lat_max):
        raise ValueError("Require finite lat_min <= lat_max")
    lat = np.asarray(lat_deg, dtype=np.float64)
    arr = np.asarray(field, dtype=np.float64)
    if lat.ndim != 1 or arr.shape[0] != lat.size:
        raise ValueError("lat_deg must be 1D and match field.shape[0]")
    sel = (lat >= lat_min) & (lat <= lat_max)
    if not np.any(sel):
        raise ValueError(f"Latitude band [{lat_min}, {lat_max}] selected 0 grid points")
    return lat[sel], arr[sel]
