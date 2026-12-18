"""Calendar date filtering and missing-value masking for daily precipitation grids."""
from __future__ import annotations


def select_month_records(dates, precip, month: int, fill_value: float = -9999.0):
    """Filter daily records to all valid days in `month` and mask `fill_value` to NaN."""
    raise NotImplementedError
