"""Local market trend classifications. Never included in model context."""
from calendar import monthrange
from datetime import date, timedelta
from math import isfinite, prod
from statistics import fmean

from gai.registry import BASES, CLASS, IDS


def _valid_return(value):
    return type(value) in (int, float) and isfinite(value) and -1 < value < 1


def market_trends(snapshot, profile):
    """Rate the price direction of the eligible proxy basket in base currency."""
    currency = BASES.get(profile.get("country"))
    if (not currency or snapshot.get("currency") != currency
            or snapshot.get("mode") != "market"
            or snapshot.get("status") != "Verified observations"
            or list(snapshot.get("ids", [])) != IDS
            or not snapshot.get("source", "").startswith("iFinD")
            or not snapshot.get("basis")):
        return {}
    dates, returns = snapshot.get("dates"), snapshot.get("returns")
    if (not isinstance(dates, list) or not isinstance(returns, list)
            or len(dates) != len(returns) or len(dates) < 6):
        return {}
    try:
        ends = [date.fromisoformat(d) for d in dates[-6:]]
        observation = date.fromisoformat(snapshot["observation"])
    except (ValueError, TypeError, KeyError):
        return {}
    months = [d.year * 12 + d.month for d in ends]
    if (any(d.day != monthrange(d.year, d.month)[1] for d in ends)
            or months != list(range(months[-1] - 5, months[-1] + 1))
            or not 0 <= (observation - ends[-1]).days <= 40
            or months[-1] >= observation.year * 12 + observation.month):
        return {}
    rows = returns[-6:]
    if any(not isinstance(row, list) or len(row) != len(IDS) for row in rows):
        return {}

    excluded = set(profile.get("exclude", []))
    result = {}
    for asset in profile.get("classes", []):
        if asset == "Cash":
            continue
        indices = [i for i, (proxy, cls) in enumerate(zip(IDS, CLASS, strict=True))
                   if cls == asset and proxy not in excluded]
        if not indices or not all(_valid_return(row[i]) for row in rows for i in indices):
            continue
        average = [fmean(row[i] for i in indices) for row in rows]
        three, six = (prod(1 + ret for ret in average[-n:]) - 1 for n in (3, 6))
        label = "Mixed or flat"
        if min(three, six) > 0.005:
            label = "Positive"
        elif max(three, six) < -0.005:
            label = "Negative"
        result[asset] = {
            "label": label, "return3m": three, "return6m": six,
            "fromDate": (ends[0].replace(day=1) - timedelta(days=1)).isoformat(),
            "toDate": ends[-1].isoformat(), "currency": currency,
            "proxies": [IDS[i] for i in indices],
            "basis": snapshot["basis"].split(" · unremunerated local cash")[0],
            "source": snapshot["source"],
        }
    return result
