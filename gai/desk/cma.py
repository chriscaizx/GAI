import math
from datetime import date

_SPECS = {
    "Equity":       ["dividend", "earningsGrowth", "repricing"],
    "Government":   ["yield", "duration", "yieldChange"],
    "Credit":       ["yield", "duration", "yieldChange", "spread", "creditLoss"],
    "REITs":        ["distribution", "rentGrowth", "financingDrag", "repricing"],
    "Cash":         ["interest"],
    "Gold":         ["spotChange", "carry"],
    "Commodities":  ["spotChange", "carry"],
}

def assumption(kind, inputs):
    if kind not in _SPECS:
        raise ValueError(f"unknown kind: {kind}")
    keys = _SPECS[kind]
    if not isinstance(inputs, dict) or set(inputs) != set(keys):
        raise ValueError(f"{kind} requires exactly {sorted(keys)}")
    vals = {}
    for k in keys:
        d = inputs[k]
        if not isinstance(d, dict) or set(d) != {"value", "source", "asof"}:
            raise ValueError(f"bad entry for {k}")
        v, s, a = d["value"], d["source"], d["asof"]
        if not isinstance(s, str) or not s:
            raise ValueError(f"bad source for {k}")
        if not isinstance(a, str) or len(a) != 10:
            raise ValueError(f"bad asof for {k}")
        try:
            date.fromisoformat(a)
        except Exception:
            raise ValueError(f"bad asof for {k}")
        if not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v):
            raise ValueError(f"nonfinite value for {k}")
        vals[k] = float(v)
    if "duration" in vals and not (0.0 <= vals["duration"] <= 40.0):
        raise ValueError("duration out of range")
    for k, v in vals.items():
        if k != "duration" and abs(v) > 1.0:
            raise ValueError(f"{k} out of range")
    if kind == "Equity":
        r = vals["dividend"] + vals["earningsGrowth"] + vals["repricing"]
    elif kind == "Government":
        r = vals["yield"] - vals["duration"] * vals["yieldChange"]
    elif kind == "Credit":
        r = (vals["yield"] - vals["duration"] * vals["yieldChange"]
             + vals["spread"] - vals["creditLoss"])
    elif kind == "REITs":
        r = (vals["distribution"] + vals["rentGrowth"]
             - vals["financingDrag"] + vals["repricing"])
    elif kind == "Cash":
        r = vals["interest"]
    else:
        r = vals["spotChange"] + vals["carry"]
    return float(r)
