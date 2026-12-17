import csv
import io
import math
from datetime import date, datetime
import calendar

def treasury_points(text, column):
    rows = list(csv.DictReader(io.StringIO(text)))
    seen = set()
    out = []
    for row in rows:
        row = {str(k).strip().casefold(): v for k,v in row.items()}
        raw_date = (row.get("date") or "").strip()
        raw_value = (row.get(column.casefold()) or "").strip()
        if not raw_date or not raw_value:
            continue
        try:
            d = datetime.strptime(raw_date, "%m/%d/%Y").date()
            v = float(raw_value)
        except (ValueError, TypeError):
            continue
        if d in seen:
            raise ValueError(f"duplicate date: {d}")
        if not math.isfinite(v):
            continue
        seen.add(d)
        out.append((d, v))
    return sorted(out)

def bls_points(body, series_id):
    payload = body
    if payload.get("status") != "REQUEST_SUCCEEDED":
        raise ValueError("BLS request did not succeed")
    seen = set()
    out = []
    for series in payload.get("Results", {}).get("series", []):
        if series.get("seriesID") != series_id:
            continue
        for item in series.get("data", []):
            period = item.get("period")
            if period == "M13":
                continue
            if not isinstance(period, str) or len(period) != 3 or not period.startswith("M"):
                continue
            try:
                month = int(period[1:])
                year = int(item.get("year"))
                value = float(item.get("value"))
                if not 1 <= month <= 12:
                    continue
            except (ValueError, TypeError):
                continue
            key = (year, month)
            if key in seen:
                raise ValueError(f"duplicate period: {year}-{month:02d}")
            if not math.isfinite(value):
                continue
            seen.add(key)
            out.append((date(year, month, calendar.monthrange(year, month)[1]), value))
    return sorted(out)
