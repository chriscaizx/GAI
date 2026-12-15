import numpy as np
from math import sqrt
from gai.optimizer import allocation, boundary


def _vol(w, cov):
    return float(sqrt(max(0.0, float(w @ cov @ w))))


def _amounts(w, capital):
    if capital is None:
        return [0.0] * len(w)
    cents = int(round(float(capital) * 100))
    raw = np.asarray(w, dtype=float) * cents
    base = np.floor(raw).astype(np.int64)
    rem = raw - base
    short = cents - int(base.sum())
    if short > 0:
        order = np.argsort(-rem, kind="stable")[:short]
        for i in order:
            base[i] += 1
    return [b / 100.0 for b in base]


def _rc(w, cov, vol):
    if vol <= 1e-12:
        return [0.0] * len(w)
    m = cov @ w
    contrib = w * m / (vol * vol)
    return [float(x) for x in contrib]


def _metrics(name, w, cov, mu, nav_ret, cash_idx, dates_len):
    w = np.asarray(w, dtype=float)
    rets = np.asarray(nav_ret, dtype=float)
    vol = _vol(w, cov)
    ret = float(w @ mu)
    if vol > 1e-12:
        drift = float(w @ np.sqrt(np.clip(np.diag(cov), 1e-12, None))) / vol
    else:
        drift = 0.0
    amounts = _amounts(w, None)
    rc = _rc(w, cov, vol)
    hhi = float(np.sum(w * w))
    nav = np.empty(dates_len + 1); draw = np.empty(dates_len + 1)
    nav[0] = 1.0; draw[0] = 0.0
    peak = 1.0
    for i in range(dates_len):
        x = float(rets[i]) if i < len(rets) else 0.0
        nav[i + 1] = nav[i] * (1.0 + x)
        peak = max(peak, nav[i + 1])
        draw[i + 1] = nav[i + 1] / peak - 1.0
    cagr = float(nav[-1] ** (12.0 / max(1, dates_len)) - 1.0)
    dd = float(np.min(draw))
    sharpe = None

    # rolling 12-month compounded returns
    rolling = []
    if rets.ndim == 1 and len(rets) >= 12:
        for i in range(len(rets) - 11):
            seg = rets[i:i + 12]
            rolling.append(float(np.prod(1.0 + seg) - 1.0))
    if rolling:
        p10, p50, p90 = np.percentile(rolling, [10, 50, 90])
        outlook = [float(p10), float(p50), float(p90)]
    else:
        outlook = [0.0, 0.0, 0.0]
    return {
        "name": name, "weights": [float(x) for x in w], "amounts": amounts,
        "ret": ret, "vol": vol, "cagr": cagr, "dd": dd, "sharpe": sharpe,
        "nav": [float(x) for x in nav], "draw": [float(x) for x in draw],
        "rc": rc, "hhi": hhi, "dr": drift,
        "outlook": outlook,
    }


def _portfolio_returns(w, rets):
    w = np.asarray(w, dtype=float)
    return rets @ w


def solve(p, s, frontier=True):
    ids = s["ids"]; n = len(ids)
    T = len(s["dates"])
    rets = np.asarray(s["returns"], dtype=float)
    if rets.shape != (T,n) or T<36 or not np.isfinite(rets).all() or np.abs(rets).max()>.5:
        raise ValueError("Invalid returns")
    from sklearn.covariance import LedoitWolf
    modern='method' in p and 'registry' in s
    if modern:
        from gai.policy import estimate,select
        from gai.history import history
        from gai.optimizer import _class_sleeves
        mu,cov=estimate(rets,p['estimator'])
    else:
        cov = LedoitWolf().fit(rets).covariance_*12
        mu = rets.mean(axis=0)*12
    def measure(name, w):
        r = rets @ w
        m = _metrics(name,w,cov,mu,r,n-1,T)
        m["amounts"] = _amounts(w,p["capital"])
        if modern and None in s['rf']:
            return m
        ex = r-(np.array(s['rf']) if modern else rets[:,-1])
        if ex.std(ddof=1)>1e-12:
            m["sharpe"]=float(ex.mean()/ex.std(ddof=1)*sqrt(12))
        return m
    w = allocation(p,mu,cov)
    if modern:
        strategic=measure("Strategic",w)
        goal=measure("Goal-aware",select(dict(p,method='goal'),rets))
        if p['method']=='goal':w=np.array(goal['weights'])
    metrics=measure(p["risk"],w)
    peers=[]
    warns=[]
    for tier in ("Conservative","Moderate","Aggressive"):
        try:
            peers.append(measure(tier,select(dict(p,risk=tier),rets) if modern else allocation(dict(p,risk=tier),mu,cov)))
        except ValueError:
            warns.append(tier+" has no verified solution for this basket.")
    bm=measure("60/40",np.r_[.6*np.array([.5,.1,.05,.15,.08,.05,.07]),.2,.2,np.zeros(5)])
    try:
        full=dict(p,classes=["Equity","Government","Credit","Gold","Commodities","REITs","Cash"],exclude=[])
        un=measure("Full universe",select(full,rets) if modern else allocation(full,mu,cov))
    except ValueError:
        un=None
    with np.errstate(invalid="ignore",divide="ignore"):
        corr=np.corrcoef(rets,rowvar=False)
    if not np.isfinite(corr).all():
        warns.append("Constant series have undefined correlations (blank).")
    max_ret,pts=boundary(p,mu,cov,w,frontier)
    if p['target']>max_ret+1e-8:
        warns.append("Target exceeds the estimated feasible range. Consider revisiting the goal.")
    elif p['target']>metrics['ret']:
        warns.append("The estimated return falls short of the target.")
    if max(metrics["rc"])>.5:
        warns.append("One sleeve accounts for over half of estimated portfolio risk.")
    is_us = p["country"]=="US"
    shocks = []
    base = np.zeros(n); base[:7] = -0.2
    shocks.append({"name": "global equity crash", "shock": [float(x) for x in base]})
    # recession
    base = np.zeros(n)
    base[:7] = -0.25; base[1] = -0.2; base[2] = -0.15
    base[7] = 0.05; base[8] = 0.05; base[9] = -0.05; base[12] = -0.1
    shocks.append({"name": "recession", "shock": [float(x) for x in base]})
    # inflation
    base = np.zeros(n)
    base[7] = -0.05; base[8] = -0.05; base[9] = -0.03
    base[10] = 0.15; base[11] = 0.12; base[12] = -0.05
    shocks.append({"name": "inflation", "shock": [float(x) for x in base]})
    # rate shock
    base = np.zeros(n)
    base[7] = -0.08; base[8] = -0.1; base[9] = -0.04
    base[12] = -0.1; base[0] = -0.05
    shocks.append({"name": "rate shock", "shock": [float(x) for x in base]})
    # FX appreciation (US base: non-US equity proxy else US equity + UST)
    base = np.zeros(n)
    base[1:7 if is_us else 1] = -.05
    if not is_us:
        base[[0,7]] = -.05
    shocks.append({"name": "FX appreciation proxy", "shock": [float(x) for x in base]})

    recent = [float(x) for x in rets[-1]] if T > 0 else [0.0] * n
    meta = {k: s[k] for k in s if k not in ("returns","rf","domestic")}
    z = {
        "p": dict(p),
        "meta": meta,
        "result": metrics,
        "peers": peers,
        "benchmark": bm,
        "unrestricted": un,
        "corr": [[float(x) if np.isfinite(x) else None for x in row] for row in corr],
        "frontier": pts,
        "maxReturn": max_ret,
        "warnings": warns,
        "scenarios": shocks,
        "recent": recent,
    }
    if modern:
        if p['horizon']==1 or (p['horizon']==3 and p['risk']!='Conservative'):
            warns.append("Short horizon: a drawdown may outlast your holding period. Review liquidity before investing.")
        if 'Stale' in meta['status']:warns.append('Stale snapshot. Review the observation date.')
        if None in s['rf']:warns.append('Incomplete local rate series. Affected Sharpe ratios are unavailable.')
        z.update(version="1.1",strategic=strategic,goal=goal,riskCap=_class_sleeves(p)['eq_sigma'],
                 history=history(p,s,w,np.array(bm['weights'])))
        from gai.research import explain
        z['rationale']=explain(z)
    return z
