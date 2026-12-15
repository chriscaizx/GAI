# gai/data.py
"""Deterministic synthetic market data and verified market-data import factory."""
from __future__ import annotations
import json, hashlib
from pathlib import Path
import numpy as np
import calendar
import datetime

IDS = ["US","CN","GB","EU","JP","DM","EM","UST","GOV","IG","GOLD","CMD","REIT","CASH"]
NAMES = [
    "US Equity","China Equity","UK Equity","Europe ex UK Equity","Japan Equity",
    "Other Developed Equity","Emerging ex China Equity","US Treasury","Non-US Government",
    "Global Credit","Gold","Broad Commodities","Global REITs","Local Cash",
]
EQUITY = IDS[:7]
COUNTRIES = ("US","CN","GB")
CURR = {"US":"USD","CN":"CNY","GB":"GBP"}
BASES = {"US":"USD","CN":"CNY","GB":"GBP"}
ALLOWED_BASIS = {"total_return","price_return","cash","adjustment_requested"}

def _month_ends(start_y=2021, start_m=1, n=60):
    """Return n consecutive month-end ISO dates starting with (start_y, start_m)."""
    out = []
    y, m = start_y, start_m
    for _ in range(n):
        last = calendar.monthrange(y, m)[1]
        out.append(datetime.date(y, m, last).isoformat())
        m += 1
        if m > 12:
            m = 1
            y += 1
    return out

def _canonical_hash(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",",":")).encode()).hexdigest()

def _cumprod_nav(r):
    nav = [1.0]
    for x in r: nav.append(nav[-1] * (1.0 + x))
    return nav

def _draw(nav):
    d = [0.0]
    peak = nav[0]
    for v in nav[1:]:
        peak = max(peak, v)
        d.append(v/peak - 1.0)
    return d

def _fx_multiplier(country, T, rng):
    """Simulated FX path: convert foreign-currency (USD) asset into base currency.
    Multipliers are (1 + r) each period, not cumulative — caller uses per-period ratio."""
    base = CURR[country]
    if base == "USD":
        return np.ones(T)
    vol = {"CNY":0.006,"GBP":0.008}[base]
    drift = rng.normal(0, 0.0015, T)
    rets = drift + rng.normal(0, vol, T)
    return 1.0 + rets

STRESS_MONTHS = {8: -0.9, 9: -1.1, 22: -0.85, 33: -1.0, 46: -0.7}  # extra SD shock

def _simulate(country, T=60, seed=20210101):
    # Same USD seed for all countries so USD-return components share the same draw.
    rng = np.random.default_rng(seed)
    # latent factors
    f = rng.normal(0, 1, (T, 4))
    # loading matrix 14 x 4 (equity-mkt, rates, credit, commodity)
    W = np.array([
        [0.055,0.00,0.00,0.002],   # US
        [0.060,0.00,0.00,0.003],   # CN
        [0.052,0.00,0.00,0.002],   # GB
        [0.055,0.00,0.00,0.002],   # EU
        [0.055,0.00,0.00,0.002],   # JP
        [0.055,0.00,0.00,0.002],   # DM
        [0.070,0.00,0.00,0.003],   # EM
        [0.000,0.020,0.00,0.00],   # UST
        [0.000,0.022,0.00,0.00],   # GOV
        [0.010,0.008,0.015,0.00],  # IG
        [0.000,0.000,0.00,0.045],  # GOLD
        [0.010,0.00,0.00,0.040],   # CMD
        [0.045,0.010,0.005,0.005], # REIT
        [0.000,0.00,0.00,0.00],    # CASH
    ])
    mu = W @ f.T
    mu = mu.T
    idio_sd = np.array([0.012,0.016,0.012,0.012,0.012,0.010,0.020,
                        0.004,0.005,0.008,0.030,0.030,0.018,0.0001])
    # Separate RNG for idiosyncratic using same seed mix (country-independent)
    rng_idio = np.random.default_rng(seed + 1)
    idio = rng_idio.normal(0, 1, (T, 14)) * idio_sd
    rets = mu + idio
    mu_ann = np.array([0.075,0.055,0.055,0.055,0.045,0.050,0.065,
                      0.020,0.018,0.030,0.030,0.020,0.045,0.025])
    rets += mu_ann/12.0
    for t, s in STRESS_MONTHS.items():
        if t < T:
            rets[t] += np.array([s*0.012]*7 + [-s*0.001,-s*0.001, s*0.005, s*0.01, s*0.01, s*0.01, 0.0])
    # Country-specific local cash rate (annualized -> monthly), separate RNG
    rng_cash = np.random.default_rng(seed + sum(map(ord, country)) + 7)
    cash_ann = {"US":0.025,"CN":0.020,"GB":0.030}[country]
    rets[:, 13] = cash_ann/12.0 + rng_cash.normal(0, 0.0002, T)
    # FX path uses country-specific RNG
    rng_fx = np.random.default_rng(seed + sum(map(ord, country)) + 13)
    fx = _fx_multiplier(country, T, rng_fx)
    returns = []
    for t in range(T):
        row = []
        for i, r in enumerate(rets[t]):
            if i == 13:
                row.append(float(r))
            else:
                # monthly FX multiplier (1+fx_ret) applies to gross foreign return
                row.append(float((1.0 + r) * fx[t] - 1.0))
        returns.append(row)
    return np.array(returns)

def _validate(returns, dates, meta, sources):
    T = len(dates)
    if not (36 <= T <= 60):
        raise ValueError("dates length must be 36..60")
    now = datetime.date.today()
    parsed = [datetime.date.fromisoformat(d) for d in dates]
    for i, d in enumerate(parsed):
        if d >= now:
            raise ValueError("dates must be strictly in past")
        last = calendar.monthrange(d.year, d.month)[1]
        if d.day != last:
            raise ValueError("dates must be month ends")
        if i > 0:
            py, pm = parsed[i-1].year, parsed[i-1].month
            ey, em = (py, pm+1) if pm < 12 else (py+1, 1)
            if (d.year, d.month) != (ey, em):
                raise ValueError("dates must be consecutive months")
    arr = np.asarray(returns, dtype=float)
    if arr.shape != (T, 14):
        raise ValueError("returns must be T x 14")
    if not np.all(np.isfinite(arr)):
        raise ValueError("non-finite returns")
    if np.any(arr <= -1.0):
        raise ValueError("returns must be > -1")
    if np.any(np.abs(arr) > 0.5):
        raise ValueError("extreme return > 50%")
    seen_codes = set()
    for col in meta:
        if col["code"] in seen_codes:
            raise ValueError(f"duplicate code {col['code']}")
        seen_codes.add(col["code"])
        if not isinstance(col["code"], str) or not col["code"].strip():
            raise ValueError("bad code")
        if col["basis"] not in ALLOWED_BASIS: raise ValueError("bad basis")
        if col["provider"] not in sources: raise ValueError("provider not in sources")
        ts = col.get("timestamp")
        if not isinstance(ts, str):
            raise ValueError("timestamp required")
        try:
            stamp = datetime.datetime.fromisoformat(ts.replace("Z","+00:00"))
            if stamp.tzinfo is None or stamp>datetime.datetime.now(datetime.timezone.utc): raise ValueError("invalid timestamp")
        except Exception:
            raise ValueError("timestamp must be ISO format")
    return arr

def make_snapshot(country, dates, returns, sources):
    """Factory for pre-converted local imports. sources: {provider: {...}} with
    fields code, provider, base, basis, timestamp for each column. No disk/network."""
    if country not in COUNTRIES:
        raise ValueError("country must be US, CN, or GB")
    if not isinstance(dates, list) or not isinstance(returns, list):
        raise ValueError("dates and returns must be lists")
    if not isinstance(sources, dict):
        raise ValueError("sources must be dict")
    meta_cols = []
    for col in IDS:
        key = f"{country}:{col}"
        if key not in sources:
            raise ValueError(f"missing source metadata for {key}")
        s = sources[key]
        for f in ("code","provider","base","basis","timestamp"):
            if f not in s: raise ValueError(f"source {key} missing {f}")
        if s["base"] != BASES[country]:
            raise ValueError(f"source {key} base mismatch")
        meta_cols.append({
            "code": s["code"], "provider": s["provider"],
            "base": s["base"], "basis": s["basis"],
            "timestamp": s["timestamp"],
        })
    arr = _validate(returns, dates, meta_cols, set(s["provider"] for s in sources.values()))
    body = {
        "ids": IDS, "names": NAMES, "dates": list(dates),
        "returns": arr.tolist(), "source": "imported_verified",
        "asof": dates[-1], "currency": BASES[country],
        "mode": "market", "notes": ["verified local import"],
        "sources": meta_cols,
    }
    h = _canonical_hash(body)
    return {**body, "hash": h}

def snapshot(country, mode):
    if country not in COUNTRIES:
        raise ValueError("country must be US, CN, or GB")
    if mode not in ("demo","market"):
        raise ValueError("mode must be demo or market")
    if mode == "market":
        from gai.bridge import VERIFIED
        if country in VERIFIED: return VERIFIED[country]
        p = Path("runtime/private") / f"{country.lower()}.json"
        if not p.exists():
            raise ValueError("market data unavailable; verified import required")
        with open(p, "r", encoding="utf-8") as f:
            raw = json.load(f)
        sources = raw.get("sources") if isinstance(raw, dict) else None
        dates = raw.get("dates") if isinstance(raw, dict) else None
        returns = raw.get("returns") if isinstance(raw, dict) else None
        if not (sources and dates and returns):
            raise ValueError("import file malformed")
        return make_snapshot(country, dates, returns, sources)
    dates = _month_ends(2021, 1, 60)
    returns = _simulate(country, 60).tolist()
    body = {
        "ids": IDS, "names": NAMES, "dates": dates,
        "returns": returns, "source": "synthetic_deterministic",
        "asof": dates[-1], "currency": BASES[country],
        "mode": "demo",
        "notes": ["deterministic correlated synthetic factors",
                  "FX applied to foreign-currency assets except local cash",
                  "fixed stress months applied"],
    }
    h = _canonical_hash(body)
    return {**body, "hash": h}
