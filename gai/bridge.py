import pandas as pd
from datetime import datetime, timezone
from gai.providers import IFind, wb_inflation
from gai.universe import CODES, LABELS
from gai.data import make_snapshot, IDS, BASES

VERIFIED = {}
MACRO = {}


def warm():
    VERIFIED.clear()
    c = IFind()
    end = pd.Timestamp.utcnow().normalize().replace(day=1) - pd.Timedelta(days=1)
    start = (end - pd.DateOffset(years=4)).replace(day=1)
    statuses = {}
    df = c.history(CODES, start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d"),
                   adjust=True, monthly=True)
    idx = pd.DatetimeIndex(df.index).normalize()
    months = pd.date_range(start=start, end=end, freq="MS")
    if len(months) > 49:
        months = months[-49:]
    if len(months) != 49:
        for k in BASES:
            statuses[k] = "insufficient_history"
        return statuses
    rows = []
    for m in months:
        mask = (idx.year == m.year) & (idx.month == m.month)
        loc = idx[mask]
        if len(loc) != 1:
            for k in BASES:
                statuses[k] = "calendar_gap"
            return statuses
        rows.append(loc[0])
    obs = pd.DatetimeIndex(rows)
    try:
        px = df.reindex(obs)[list(CODES)]
    except Exception:
        for k in BASES:
            statuses[k] = "align_failed"
        return statuses
    if px.isna().any().any():
        for k in BASES:
            statuses[k] = "missing_prices"
        return statuses
    for country, base in BASES.items():
        try:
            conv = c.convert(px, "USD", base)
            conv = conv.reindex(obs)[list(CODES)]
            if conv.isna().any().any():
                statuses[country] = "fx_missing"
                continue
            ret = conv.pct_change(fill_method=None).iloc[1:]
            if len(ret) != 48:
                statuses[country] = "return_length"
                continue
            dates = [(d+pd.offsets.MonthEnd(0)).strftime("%Y-%m-%d") for d in ret.index]
            returns = [[float(x) for x in ret.iloc[i].tolist()] for i in range(len(ret))]
            if len(returns) != 48 or any(len(r) != 13 for r in returns):
                statuses[country] = "shape"
                continue
            rows14 = [r + [0.0] for r in returns]
            ts = datetime.now(timezone.utc).isoformat()
            sources = {}
            for j, cid in enumerate(IDS):
                code = CODES[j] if j < 13 else "CASH"
                provider = "iFinD CPS2" if j < 13 else "cash"
                basis = "adjustment_requested" if j < 13 else "cash"
                sources[f"{country}:{cid}"] = {
                    "code": code, "provider": provider, "base": base,
                    "basis": basis, "timestamp": ts,
                }
            snap = make_snapshot(country, dates, rows14, sources)
            if not isinstance(snap, dict):
                statuses[country] = "snapshot_failed"
                continue
            snap["names"] = list(LABELS)
            snap["observation_dates"] = [d.strftime("%Y-%m-%d") for d in obs[1:]]
            snap["start_obs"] = obs[0].strftime("%Y-%m-%d")
            snap["end_obs"] = obs[-1].strftime("%Y-%m-%d")
            snap["source"] = "iFinD CPS2 • ECB FX where applicable"
            snap["notes"] = [
                "adjusted=True requested; reinvestment not independently confirmed",
                "USD listings not economic exposure",
                "overlap and channel limitations apply",
                "cash base unremunerated (0%) and disclosed",
            ]
            import hashlib, json
            blob = json.dumps({"returns": rows14, "dates": dates, "sources": sources},
                              sort_keys=True, default=str)
            snap.pop("hash")
            snap["hash"] = hashlib.sha256(json.dumps(snap,sort_keys=True).encode()).hexdigest()
            VERIFIED[country] = snap
            statuses[country] = "ok"
        except Exception:
            statuses[country] = "failed"
    macro_status = {}
    for country in BASES:
        try:
            wb = wb_inflation(country)
            if wb and isinstance(wb, dict):
                MACRO[country] = [f"World Bank CPI inflation: {wb.get('year')} = {wb.get('value')}%"]
                macro_status[country] = "ok"
            else:
                MACRO[country] = ["World Bank series unavailable"]
                macro_status[country] = "missing"
        except Exception:
            MACRO[country] = ["World Bank series unavailable"]
            macro_status[country] = "failed"
    c.close()
    return {"countries": statuses, "macro": macro_status}
