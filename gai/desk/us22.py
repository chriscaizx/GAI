import math
from calendar import monthrange
from datetime import date


def _day(value):
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return date.fromisoformat(value[:10])
        except ValueError:
            return None
    return None


def _number(value):
    if isinstance(value, bool) or value is None:
        return None
    try:
        number = float(str(value).replace(",", "").strip())
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def bea_points(body, line, frequency, asof=None):
    """Parse caller-pinned NIPA table/line data; frequency is A, Q, or M."""
    frequency = str(frequency).upper()
    if frequency not in {"A", "Q", "M"} or not isinstance(body, dict):
        return []
    data = body.get("BEAAPI", {}).get("Results", {}).get("Data", [])
    if not isinstance(data, list):
        return []
    cutoff, rows, seen = _day(asof), [], set()
    for item in data:
        if not isinstance(item, dict) or str(item.get("LineNumber", "")) != str(line):
            continue
        period = str(item.get("TimePeriod", ""))
        if frequency == "Q" and len(period) == 6 and period[4] == "Q":
            year, part, suffix = period[:4], period[5:], "Q"
        elif frequency == "M" and len(period) == 7 and period[4] == "M":
            year, part, suffix = period[:4], period[5:], "M"
        elif frequency == "A" and len(period) == 4:
            year, part, suffix = period, "A", "A"
        else:
            continue
        try:
            if not year.isdigit() or (suffix == "Q" and part not in {"1", "2", "3", "4"}) or (suffix == "M" and not ("01" <= part <= "12")):
                continue
            end = date(int(year), 12, 31) if suffix == "A" else date(int(year), int(part) * 3 if suffix == "Q" else int(part), monthrange(int(year), int(part) * 3 if suffix == "Q" else int(part))[1])
        except ValueError:
            continue
        value = _number(item.get("DataValue"))
        if value is None or (cutoff and end > cutoff):
            continue
        key = (str(item.get("SeriesCode", "")), period)
        if key in seen:
            continue
        seen.add(key)
        rows.append({"series": key[0], "period": period, "date": end.isoformat(), "value": value})
    return rows


def edgar_facts(body, concept, unit, asof):
    if not isinstance(body, dict) or not isinstance(concept, str) or not isinstance(unit, str):
        return []
    cutoff = _day(asof)
    if cutoff is None:
        return []
    facts = body.get("facts", {}).get("us-gaap", {}).get(concept, {}).get("units", {}).get(unit, [])
    if not isinstance(facts, list):
        return []
    candidates = []
    for fact in facts:
        if not isinstance(fact, dict) or fact.get("form") not in {"10-K", "10-Q"}:
            continue
        start, end, filed = _day(fact.get("start")), _day(fact.get("end")), _day(fact.get("filed"))
        value = _number(fact.get("val"))
        if not start or not end or not filed or filed > cutoff or filed < end or end < start or value is None:
            continue
        days = (end - start).days + 1
        kind = "Q" if 80 <= days <= 100 else "A" if 350 <= days <= 380 else None
        if kind is None or (kind == "Q" and fact.get("fp") not in {"Q1", "Q2", "Q3", "Q4"}):
            continue
        candidates.append((kind, end, filed, str(fact.get("accn", "")), value))
    latest = {}
    for kind, end, filed, accession, value in candidates:
        key = (kind, end)
        if key not in latest or (filed, accession) > (latest[key][0], latest[key][1]):
            latest[key] = (filed, accession, value)
    return [{"end": end.isoformat(), "filed": filed.isoformat(), "tag": concept, "unit": unit, "frequency": kind, "value": value}
            for (kind, end), (filed, _, value) in sorted(latest.items(), key=lambda row: (row[0][1], row[0][0]))]
