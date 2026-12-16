import math
import datetime as dt
import xml.etree.ElementTree as ET
import pandas as pd


TARGET_CURRENCIES = ("USD", "GBP", "CNY", "JPY", "CHF")
CURRENCY_NAMES = {
    "USD": "US Dollar",
    "GBP": "British Pound",
    "CNY": "Chinese Yuan",
    "JPY": "Japanese Yen",
    "CHF": "Swiss Franc",
}
HORIZONS = {"1W": 7, "1M": 30, "6M": 182, "1Y": 365}
RECENT_CALENDAR_DAYS = 440
MAX_BUS_DAYS_FOR_START = 5
STALE_BUS_DAYS = 3


def _local_name(tag: str) -> str:
    if "}" in tag:
        return tag.rsplit("}", 1)[1]
    return tag


def parse_ecb(raw: bytes, today: dt.date) -> dict[str, dict[str, float]]:
    try:
        root = ET.fromstring(raw)
    except ET.ParseError:
        return {}

    book: dict[str, dict[str, float]] = {}
    seen: set[tuple[str, dt.date]] = set()
    cutoff = today - dt.timedelta(days=RECENT_CALENDAR_DAYS)

    for cube in root.iter():
        if _local_name(cube.tag) != "Cube":
            continue
        t = cube.get("time")
        if not t:
            continue
        try:
            d = dt.date.fromisoformat(t)
        except ValueError:
            continue
        if d > today or d < cutoff:
            continue
        for child in cube:
            if _local_name(child.tag) != "Cube":
                continue
            cur = child.get("currency")
            rate = child.get("rate")
            if cur not in TARGET_CURRENCIES:
                continue
            if not rate:
                continue
            try:
                r = float(rate)
            except (TypeError, ValueError):
                continue
            if not math.isfinite(r) or not 0.01 < r < 1000: raise ValueError("Invalid FX units")
            key = (cur, d)
            if key in seen: raise ValueError("Duplicate FX observation")
            seen.add(key)
            book.setdefault(cur, {})[d.isoformat()] = r

    return book


def _asof(dates: list[dt.date], target: dt.date, max_bus: int = MAX_BUS_DAYS_FOR_START) -> dt.date | None:
    cand = [d for d in dates if d <= target]
    if not cand:
        return None
    latest = max(cand)
    if latest == target:
        return latest
    bus = 0
    cur = latest
    while cur < target:
        cur = cur + dt.timedelta(days=1)
        if cur.weekday() < 5:
            bus += 1
            if bus > max_bus:
                return None
    return latest


def _stale(last: dt.date, today: dt.date) -> bool:
    if last >= today:
        return False
    bus = 0
    cur = last
    while cur < today:
        cur = cur + dt.timedelta(days=1)
        if cur.weekday() < 5:
            bus += 1
            if bus > STALE_BUS_DAYS:
                return True
    return False


def _shift_months(today: dt.date, months: int) -> dt.date:
    ts = pd.Timestamp(today) - pd.DateOffset(months=months)
    return ts.date()


def format_fx(book: dict[str, dict[str, float]], retrieved: str, today: dt.date) -> list[dict]:
    horizon_targets: dict[str, dt.date] = {
        "1W": today - dt.timedelta(days=7),
        "1M": _shift_months(today, 1),
        "6M": _shift_months(today, 6),
        "1Y": _shift_months(today, 12),
    }

    out: list[dict] = []
    for cur in TARGET_CURRENCIES:
        series = book.get(cur, {})
        if not series:
            out.append({
                "id": f"fx-{cur.lower()}-eur",
                "name": f"{CURRENCY_NAMES[cur]} per Euro",
                "assetClass": "FX",
                "price": None,
                "currency": cur,
                "source": "ECB statistics · eurofxref",
                "observation": None,
                "retrieved": retrieved,
                "lastSuccessfulUpdate": None,
                "basis": "foreign units per euro",
                "status": "Unavailable",
                "availability": "Unavailable",
                "changes": {h: None for h in HORIZONS},
            })
            continue

        dates = sorted(dt.date.fromisoformat(k) for k in series)
        last = dates[-1]
        stale = _stale(last, today)
        status = "Stale" if stale else "Latest Available"

        end = last
        starts = {}
        changes: dict[str, float | None] = {}
        for h, target in horizon_targets.items():
            target = last-dt.timedelta(days=7) if h=="1W" else _shift_months(last,{"1M":1,"6M":6,"1Y":12}[h])
            start = _asof(dates, target)
            starts[h] = start.isoformat() if start else None
            if start and end and start < end:
                sv = series.get(start.isoformat())
                ev = series.get(end.isoformat())
                if sv and ev and math.isfinite(sv) and math.isfinite(ev) and sv > 0 and ev > 0:
                    changes[h] = round(ev / sv - 1, 6)
                else:
                    changes[h] = None
            else:
                changes[h] = None

        out.append({
            "id": f"fx-{cur.lower()}-eur",
            "name": f"{CURRENCY_NAMES[cur]} per Euro",
            "assetClass": "FX",
            "price": series[last.isoformat()],
            "currency": cur,
            "source": "ECB statistics · eurofxref",
            "observation": last.isoformat(),
            "retrieved": retrieved,
            "lastSuccessfulUpdate": retrieved, "starts": starts,
            "basis": "foreign units per euro",
            "status": status,
            "availability": "Unavailable" if stale else "Available",
            "changes": changes,
        })
    return out
