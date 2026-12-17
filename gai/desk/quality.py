from datetime import date

def assess(view, rows, asof, *, scoped=False):
    if scoped:
        from .official_evidence import allowed_for_model
        cited = set(view["evidence"]) | set(view.get("contrary", []))
        accepted = [row for row in rows if row["id"] in cited and allowed_for_model(row)]
        return {"confidence": "Low", "reasons": [], "support": sorted(view["evidence"]),
                "contrary": sorted(view.get("contrary", [])),
                "freshness": sorted(row["id"] for row in accepted),
                "sourceQuality": sorted({row["source"] for row in accepted}),
                "assumption": view.get("macro", "Research judgment")}

    c = view.get("asset", "Equity")
    ev = set(view.get("evidence", []))
    con = set(view.get("contrary", []))
    fam = {
        "UNRATE": "labor", "CPIAUCSL": "inflation", "PCEPI": "inflation",
        "FEDFUNDS": "policy", "DGS3MO": "rates", "DGS2": "rates",
        "DGS10": "rates", "DFII10": "realrates", "DCOILWTICO": "commodity",
        "DEXCHUS": "fx", "DEXUSUK": "fx", "DTWEXBGS": "fx", "M2SL": "money",
    }
    rel = {
        "Equity": {"labor", "inflation", "policy", "rates", "money"},
        "Government": {"policy", "rates", "realrates", "inflation"},
        "Credit": {"labor", "inflation", "policy", "rates", "money"},
        "Gold": {"realrates", "fx", "inflation"},
        "Commodities": {"commodity", "fx", "inflation"},
        "REITs": {"rates", "realrates", "inflation", "labor"},
        "Cash": {"policy", "rates", "money"},
    }.get(c, set())
    asof_d = date.fromisoformat(asof)
    byid = {r["id"]: r for r in rows}
    fresh, qual, proxy = set(), [], []
    for code in ev:
        r = byid.get(code)
        if not r or r.get("status") != "observed":
            continue
        try:
            age = (asof_d - date.fromisoformat(r["date"])).days
        except Exception:
            continue
        if age < 0:
            continue
        f = r.get("frequency", "")
        lim = {"D": 7, "W": 21, "M": 45}.get(f[:1].upper(), 45)
        if age <= lim:
            fresh.add(code)
        qual.append(r.get("source", "unknown"))
    fams = {fam[x] for x in fresh if x in fam}
    rel_fams = fams & rel
    nonrel = fams - rel
    if nonrel and not rel_fams:
        proxy.append("non-regional view but evidence is regional/off-family")
    unavail = [x for x in ev if (byid.get(x) or {}).get("status") == "unavailable"]
    if unavail:
        proxy.append("unavailable evidence: " + ",".join(sorted(unavail)))
    if c in ("Equity", "Credit", "REITs") and "DTWEXBGS" not in ev and "DEXCHUS" not in ev:
        proxy.append("no FX/global proxy included")
    sources_ok = bool(qual) and all(q=="FRED" for q in qual)
    direct = bool(fresh & {"Government":{"DGS10","DGS2"},"Cash":{"DGS3MO","FEDFUNDS"},"Commodities":{"DCOILWTICO"}}.get(c,set()))
    if not direct: proxy.append("direct fundamentals incomplete")
    ok = (
        len(rel_fams) >= 3
        and direct
        and bool(fresh)
        and not con
        and not proxy
        and sources_ok
    )
    conf = "Medium" if ok else "Low"
    reasons = []
    if len(rel_fams) < 3:
        reasons.append(f"relevant families insufficient: {sorted(rel_fams)}")
    if not fresh:
        reasons.append("no fresh evidence")
    if con:
        reasons.append(f"contrary present: {sorted(con)}")
    if proxy:
        reasons.extend(proxy)
    if not sources_ok:
        reasons.append("source quality insufficient")
    if conf == "Low" and not reasons:
        reasons.append("criteria not met")
    return {
        "confidence": conf,
        "reasons": reasons,
        "support": sorted(ev),
        "contrary": sorted(con),
        "freshness": sorted(fresh),
        "sourceQuality": sorted(set(qual)),
        "assumption": view.get("macro","Proxy evidence only"),
    }

def check_ratings(views):
    """A Neutral (0) score asserts balanced evidence and needs evidenced Medium quality.

    A missing or weak evidence base must be marked null (not rated), never 0.
    """
    for view in views:
        if view.get('score') == 0 and (view.get('quality') or {}).get('confidence') != 'Medium':
            raise ValueError(
                f"{view.get('asset')} Neutral requires evidenced quality. "
                "Use null for not rated when evidence is insufficient, or a cautious directional score with limits.")
    return True

def check_revision(stage, artifact, repairs, digest):
    for packet in repairs:
        if packet['owner'] == stage and digest(artifact) == packet['superseded'].get(stage):
            raise ValueError("Unchanged repair")
        if packet['reviewStage'] == stage and artifact['status'] in ('PASS', 'PASS_WITH_LIMITATIONS'):
            if not artifact.get('reason') or not artifact.get('evidence'):
                raise ValueError("Missing reason or evidence")
    return True

def choose_codes(ask, role, tool, allowed, task, catalog, on_retry):
    labels = {k:catalog[k][0] for k in allowed}
    prompt = f"Task: {task}. Choose codes ONLY from allowed={list(labels)} (labels: {labels}). "
    prompt += "Return dict {'codes': [nonempty list of strings, each an exact allowed code]}."
    def valid(resp):
        c = resp.get("codes") if isinstance(resp, dict) else None
        return isinstance(c, list) and c and all(isinstance(x, str) and x in allowed for x in c)
    r = ask(role, {'instruction':prompt}, tool)
    if not valid(r):
        on_retry(role)
        fix = (f"INVALID. Retry once. Task: {task}. Return exactly {{'codes': [..]}} with a NONEMPTY list; "
               f"every item must be one exact string from allowed={list(labels)}. No other keys/values.")
        r = ask(role, {'instruction':fix}, tool)
        if not valid(r):
            raise ValueError("invalid code selection after retry")
    seen, out = set(), []
    for x in r["codes"]:
        if x not in seen:
            seen.add(x); out.append(x)
    return out
