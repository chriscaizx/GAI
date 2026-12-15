import pandas as pd
import numpy as np


def join_adjusted(old, new, adjusted):
    # Validate same columns
    if list(old.columns) != list(new.columns):
        raise ValueError("old and new must have identical columns")

    # Check latest-date regression per column
    for col in old.columns:
        old_last = old[col].dropna().index.max() if old[col].notna().any() else None
        new_last = new[col].dropna().index.max() if new[col].notna().any() else None
        if old_last is not None and new_last is not None and new_last < old_last:
            raise ValueError(f"Date regression in column {col!r}: new latest {new_last} < old latest {old_last}")

    # Require overlap per column
    for col in old.columns:
        old_dates = old[col].dropna().index
        new_dates = new[col].dropna().index
        common = old_dates.intersection(new_dates)
        if len(common) == 0:
            raise ValueError(f"No overlap for column {col!r}")

    if not adjusted:
        return new.combine_first(old).sort_index()

    scaled_cols = {}
    for col in old.columns:
        old_ser = old[col].dropna()
        new_ser = new[col].dropna()
        common = old_ser.index.intersection(new_ser.index)
        ratios = new_ser.loc[common] / old_ser.loc[common]
        ratios = ratios.replace([np.inf, -np.inf], np.nan).dropna()
        if len(ratios) == 0:
            raise ValueError(f"No valid ratio for column {col!r}")
        med = ratios.median()
        # Reject inconsistent overlap
        rel_dev = (ratios - med).abs() / abs(med) if med != 0 else (ratios - med).abs()
        if (rel_dev > 5e-4).any():
            raise ValueError(f"Inconsistent overlap for column {col!r} (median ratio {med})")
        scaled_cols[col] = old[col] * med

    scaled_old = pd.DataFrame(scaled_cols, index=old.index).reindex(columns=new.columns)
    return new.combine_first(scaled_old).sort_index()


def merge(old, new, adjusted=False):
    if new is None or len(new) == 0:
        raise ValueError("new cannot be empty")
    if not isinstance(new, pd.DataFrame) or new.index.has_duplicates:
        raise ValueError("new must be DataFrame with unique dates")
    for c in new.columns:
        s = new[c]
        v = s.dropna()
        if len(v) == 0:
            raise ValueError(f"new column {c} is empty")
        if not np.all(np.isfinite(v)) or not np.all(v > 0):
            raise ValueError(f"new column {c} has invalid values")
    new = new.sort_index()

    if old is None or len(old) == 0:
        return _validate_ordered(new.copy())

    if not isinstance(old, pd.DataFrame) or old.index.has_duplicates:
        raise ValueError("old must be DataFrame with unique dates")
    old = old.sort_index()

    return join_adjusted(old[new.columns], new, adjusted)

def _validate_ordered(df):
    for c in df.columns:
        v = df[c].dropna()
        if len(v) == 0:
            raise ValueError(f"column {c} empty after merge")
        if not np.all(np.isfinite(v)) or not np.all(v > 0):
            raise ValueError(f"column {c} invalid values after merge")
        if not v.index.is_monotonic_increasing:
            raise ValueError(f"column {c} not ordered")
    return df


def start_date(old, end):
    end = pd.Timestamp(end)
    if old is None or len(old) == 0:
        return end - pd.Timedelta(days=5 * 365 - 9)
    latest = []
    for c in old.columns:
        s = old[c].dropna()
        if len(s):
            latest.append(s.index[-1])
    if not latest:
        return end - pd.Timedelta(days=5 * 365 - 9)
    mind = min(latest)
    return mind - pd.Timedelta(days=10)
