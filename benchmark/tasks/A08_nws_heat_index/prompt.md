# Task: US National Weather Service (NWS) Heat Index

Implement `heat_index_nws(temp_c, rel_humidity_pct, thresh_c=20.0)` in `src/solver.py`.

## Specification
- Inputs: air temperature `temp_c` (°C) and relative humidity `rel_humidity_pct` (%, in `[0, 100]`), scalars or broadcastable NumPy arrays.
- Compute the official US National Weather Service (NWS) Heat Index (Steadman / Rothfusz 1990 procedure) and return a `float64` NumPy array in **°C** matching the broadcasted input shape.
- Mask points where `temp_c <= thresh_c` (default `20.0` °C) as `np.nan`, and preserve any input `NaN`s.
- Raise `ValueError` if any finite `rel_humidity_pct` is outside `[0, 100]`.
