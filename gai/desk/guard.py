from datetime import datetime, timezone
import math

from .official_evidence import allowed_for_model

def check_evidence(rows, now, *, external=False):
    seen = set()
    observed = set()
    required = {"id","status","frequency","date","retrieved","unit","value","source","permission"}
    for r in rows:
        if not isinstance(r, dict) or not r.get('id'):
            raise ValueError("missing keys")
        rid = r["id"]
        if rid in seen:
            raise ValueError("duplicate")
        seen.add(rid)
        if r["status"] == "unavailable":
            continue
        if not required.issubset(r) or r['permission']!='public research' or not (allowed_for_model(r) or (not external and r['source'] == 'FRED')):
            raise ValueError('invalid source')
        if r["status"] != "observed":
            raise ValueError("bad status")
        freq = r["frequency"]
        if freq not in ("daily","weekly","monthly","quarterly","annual"):
            raise ValueError("bad frequency")
        if not r["unit"] or not isinstance(r["unit"], str):
            raise ValueError("empty unit")
        v=r["value"]
        if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v): raise ValueError("nonfinite")
        if r.get("previous") is not None:
            prior=r["previous"]
            if isinstance(prior,bool) or not isinstance(prior,(int,float)) or not math.isfinite(prior): raise ValueError("nonfinite")
        if (r.get("previous") is None) != (r.get("previousDate") is None):
            raise ValueError("Incomplete prior observation")
        try:
            d = datetime.strptime(r["date"], "%Y-%m-%d").replace(tzinfo=timezone.utc)
            release = datetime.fromisoformat(r["releaseDate"]).replace(tzinfo=timezone.utc) if r.get("releaseDate") else None
            pd_ = datetime.strptime(r["previousDate"], "%Y-%m-%d").replace(tzinfo=timezone.utc) if r.get("previousDate") else None
        except Exception:
            raise ValueError("bad date")
        if d > now or (pd_ is not None and pd_ >= d):
            raise ValueError("future")
        max_age = {"daily":16,"weekly":28,"monthly":100,"quarterly":200,"annual":550}[freq]
        if (now - d).days > max_age:
            raise ValueError("stale")
        rt = r["retrieved"]
        if not isinstance(rt,str) or not rt.endswith("Z"):
            raise ValueError("bad retrieved")
        try:
            rdt = datetime.fromisoformat(rt[:-1]).replace(tzinfo=timezone.utc)
        except Exception:
            raise ValueError("bad retrieved")
        if rdt>now or d>rdt or (release is not None and not d <= release <= rdt) or (r.get("provenance") != "MANUAL_VERIFIED" and (now - rdt).total_seconds() > 86400):
            raise ValueError("retrieval stale")
        observed.add(rid)
    return observed

def derived(rows):
    q={r['id']:r for r in rows if r['status']=='observed'}
    facts={k:('up' if v['value']>v['previous'] else 'down' if v['value']<v['previous'] else 'flat')
           for k,v in q.items() if v.get('previous') is not None}
    if {'DGS10','DGS2'}<=q.keys() and q['DGS10']['date']==q['DGS2']['date']:
        for field in ['value','previous']:
            if any(q[k].get(field) is None for k in ('DGS10','DGS2')):
                continue
            if field == 'previous' and q['DGS10'].get('previousDate') != q['DGS2'].get('previousDate'):
                continue
            facts['tenMinusTwoBp_'+field]=round(100*(q['DGS10'][field]-q['DGS2'][field]),3)
    return facts

def check_macro(macro,rows):
    import re
    facts=derived(rows)
    text=' '.join(macro[k] for k in ['summary','regime','drivers','countries','policy']).lower()
    if facts.get('tenMinusTwoBp_value',-1)>0 and facts.get('tenMinusTwoBp_previous',-1)>0:
        if re.search(r'less inverted|still inverted|remains inverted|inversion eased|inversion narrowed|inverted curve',text):
            raise ValueError('The US ten minus two spread was positive on both dates. Describe flattening or steepening only.')
    if facts.get('UNRATE')=='down' and re.search(r'softer (?:labor|jobs)|unemployment (?:up|rose|higher)|weakening labor',text):
        raise ValueError('Unemployment fell. Jobs or growth weakness needs independent data. Label hypotheses.')
