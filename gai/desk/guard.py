from datetime import datetime, timezone
import math

def check_evidence(rows, now):
    seen = set()
    observed = set()
    required = {"id","status","frequency","date","previousDate","retrieved","unit","value","previous","source","permission"}
    for r in rows:
        if not isinstance(r, dict) or not r.get('id'):
            raise ValueError("missing keys")
        rid = r["id"]
        if rid in seen:
            raise ValueError("duplicate")
        seen.add(rid)
        if r["status"] == "unavailable":
            continue
        if not required.issubset(r) or r['permission']!='public research' or r['source']!='FRED':
            raise ValueError('invalid source')
        if r["status"] != "observed":
            raise ValueError("bad status")
        freq = r["frequency"]
        if freq not in ("daily","monthly"):
            raise ValueError("bad frequency")
        if not r["unit"] or not isinstance(r["unit"], str):
            raise ValueError("empty unit")
        for k in ("value","previous"):
            v = r[k]
            if not isinstance(v,(int,float)) or not math.isfinite(v):
                raise ValueError("nonfinite")
        try:
            d = datetime.strptime(r["date"], "%Y-%m-%d").replace(tzinfo=timezone.utc)
            pd_ = datetime.strptime(r["previousDate"], "%Y-%m-%d").replace(tzinfo=timezone.utc)
        except Exception:
            raise ValueError("bad date")
        if d > now or pd_ >= d:
            raise ValueError("future")
        max_age = 16 if freq == "daily" else 85
        if (now - d).days > max_age:
            raise ValueError("stale")
        rt = r["retrieved"]
        if not isinstance(rt,str) or not rt.endswith("Z"):
            raise ValueError("bad retrieved")
        try:
            rdt = datetime.fromisoformat(rt[:-1]).replace(tzinfo=timezone.utc)
        except Exception:
            raise ValueError("bad retrieved")
        if rdt>now or d>rdt or (now - rdt).total_seconds() > 86400:
            raise ValueError("retrieval stale")
        observed.add(rid)
    return observed
