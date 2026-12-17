"""Operator-reviewed observations with fixed product and regional semantics."""
from datetime import date
import json
import os
from pathlib import Path
from urllib.parse import urlsplit

PINK_SHEET = Path(__file__).resolve().parents[2] / "skills/desk/data/pink-sheet-2026-12.json"

# ID -> (asset, region, family, unit, cadence, max age)
SERIES = {
    "VTI_PE": ("Equity", "US", "valuation", "multiple", "monthly", 100),
    "VTI_EARNINGS": ("Equity", "US", "earnings", "%", "quarterly", 200),
    "MCHI_PE": ("Equity", "CN", "valuation", "multiple", "monthly", 100),
    "MCHI_EARNINGS": ("Equity", "CN", "earnings", "%", "quarterly", 200),
    "CGB_3M": ("Cash", "CN", "short-rate", "%", "daily", 16),
    "CN_CPI": ("Cash", "CN", "inflation", "%", "monthly", 100),
    "GOLD_SPOT": ("Gold", "GLOBAL", "spot", "USD/oz", "monthly", 100),
    "COMMODITY_ENERGY": ("Commodities", "GLOBAL", "component", "index", "monthly", 100),
    "COMMODITY_AGRICULTURE": ("Commodities", "GLOBAL", "component", "index", "monthly", 100),
    "COMMODITY_METALS": ("Commodities", "GLOBAL", "component", "index", "monthly", 100),
    "COMMODITY_BROAD": ("Commodities", "GLOBAL", "spot-index", "index", "monthly", 100),
}


def valid_metadata(row):
    spec = SERIES.get(row.get("id"))
    if not spec:
        return False
    _, _, _, unit, cadence, days = spec
    if row.get("provenance") != "MANUAL_VERIFIED" or row.get("unit") != unit or row.get("frequency") != cadence:
        return False
    try:
        url = urlsplit(row["url"])
        rights = urlsplit(row["rightsUrl"])
        release = date.fromisoformat(row["releaseDate"])
        observed = date.fromisoformat(row["date"])
        expiry = date.fromisoformat(row["expires"])
        today = date.today()
        return (
            all(part.scheme == "https" and part.hostname and not part.username
                and not part.password and not part.query for part in (url, rights))
            and isinstance(row["source"], str) and bool(row["source"].strip())
            and row.get("permission") == "public research"
            and observed <= release <= today <= expiry
            and (today - observed).days <= days
        )
    except (KeyError, TypeError, ValueError):
        return False


def read_reviewed():
    """Load a local file which the operator has reviewed and cleared for external use."""
    path = os.getenv("GAI_REVIEWED_EVIDENCE_FILE")
    with PINK_SHEET.open(encoding="utf-8") as handle:
        bundled = {row["id"]: row for row in json.load(handle) if valid_metadata(row)}
    if not path:
        return list(bundled.values())
    with Path(path).open(encoding="utf-8") as handle:
        rows = json.load(handle)
    if not isinstance(rows, list) or any(not isinstance(row, dict) or not valid_metadata(row) for row in rows):
        raise ValueError("Invalid reviewed evidence file")
    if len({row["id"] for row in rows}) != len(rows):
        raise ValueError("Duplicate reviewed evidence ID")
    bundled.update((row["id"], row) for row in rows)
    return list(bundled.values())
