# Task: N-D Weighted Mean and Variance

Implement `weighted_mean_and_var(data, weights, axis=0)` in `src/solver.py`.

## Specification
- Inputs:
  - `data`: N-D NumPy array of any numeric or boolean dtype (may contain `NaN`s for floating types).
  - `weights`: broadcastable non-negative finite array of any numeric or boolean dtype.
  - `axis`: integer axis or `None` to reduce all axes.
- Return `(w_mean, w_var)` as `float64` arrays (or Python floats when reduced to scalar):
  - `w_mean = sum(w_i * x_i) / sum(w_i)` over finite data entries.
  - `w_var = sum(w_i * (x_i - w_mean)^2) / sum(w_i)` over finite data entries.
  - Return `np.nan` where total valid weight is zero.
- Raise `ValueError` if `weights` contains negative or non-finite values.
