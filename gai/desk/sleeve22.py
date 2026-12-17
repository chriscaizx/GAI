"""Eligibility for views on US Treasury exposure and USD cash opportunity cost."""
from datetime import date

from .official_evidence import allowed_for_model

SLEEVES = {
    "UST": ({"DGS2", "DGS10"}, {"DGS5", "DGS3MO", "DFII10"}),
    "Cash": ({"DGS3MO"}, {"CPIAUCSL", "CPILFESL"}),
}


def scoped_evidence(asset, rows, asof, country, supports=None):
    if asset not in SLEEVES or (asset == "Cash" and country != "US"):
        return None
    end = date.fromisoformat(asof)
    available = {}
    for row in rows:
        if row.get("status") != "observed" or not allowed_for_model(row):
            continue
        max_age = 7 if row["frequency"] == "daily" else 62
        age = (end - date.fromisoformat(row["date"])).days
        if 0 <= age <= max_age:
            available[row["id"]] = row
    required, corroborating = SLEEVES[asset]
    cited = required if supports is None else set(supports)
    minimum = required & available.keys() & cited
    extra = corroborating & available.keys()
    if asset == "UST" and minimum == required:
        day = available["DGS2"]["date"]
        if available["DGS10"]["date"] != day:
            minimum = set()
        extra = {key for key in extra if available[key]["date"] == day}
    eligible = minimum == required and bool(extra)
    return {
        "scope": "US Treasury IEF sleeve" if asset == "UST" else "USD cash opportunity cost",
        "state": "direct" if eligible else "macro" if available else "insufficient",
        "direct": sorted(minimum),
        "macro": sorted(extra),
        "missing": sorted(required - minimum) + (["corroborating observation"] if not extra else []),
        "strongAllowed": False,
    }
