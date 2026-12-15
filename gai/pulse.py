import pandas as pd
import numpy as np

def periods(levels, asof):
    cutoff = pd.Timestamp(asof)
    levels = levels.sort_index()
    idx = levels.index
    keys = {'1W': pd.DateOffset(weeks=1), '1M': pd.DateOffset(months=1),
            '6M': pd.DateOffset(months=6), '1Y': pd.DateOffset(years=1)}
    result = {}
    for key, offset in keys.items():
        rows = []
        for col in levels.columns:
            s = levels[col].dropna()
            if s.empty:
                rows.append(dict(start=None, end=None, value=None, status='missing'))
                continue
            valid_e = s.index[s.index <= cutoff]
            if len(valid_e) == 0:
                rows.append(dict(start=None, end=None, value=None, status='missing'))
                continue
            e = valid_e.max()
            target = e - offset
            valid_a = s.index[s.index <= target]
            if len(valid_a) == 0:
                rows.append(dict(start=None, end=None, value=None, status='missing'))
                continue
            a = valid_a.max()
            if (target - a).days > 5:
                rows.append(dict(start=None, end=None, value=None, status='missing'))
                continue
            pe = s.loc[e]
            pa = s.loc[a]
            if pe is None or pa is None or pa <= 0 or pe <= 0:
                rows.append(dict(start=None, end=None, value=None, status='missing'))
                continue
            status = 'ok' if (cutoff - e).days <= 4 else 'stale'
            rows.append(dict(start=a.strftime('%Y-%m-%d'),
                             end=e.strftime('%Y-%m-%d'),
                             value=float(pe / pa - 1.0),
                             status=status))
        result[key] = rows
    return result

def monthly(levels, cutoff):
    if not isinstance(levels, pd.DataFrame):
        levels = pd.DataFrame(levels)
    out = {}
    start = levels.index.min()
    end = pd.Timestamp(cutoff).replace(day=1) - pd.Timedelta(days=1)
    index = pd.date_range(start, end, freq='ME')
    for col in levels.columns:
        s = levels[col].dropna()
        s = s.reindex(index, method='ffill', tolerance=pd.Timedelta(days=5))
        out[col] = s
    return pd.DataFrame(out, index=index)


