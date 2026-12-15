import numpy as np

def metrics(r, rf):
    r = np.asarray(r, dtype=float)
    n = len(r)
    nav = np.r_[100., 100. * np.cumprod(1 + r)]
    draw = nav / np.maximum.accumulate(nav) - 1
    cumulative = float(nav[-1] / 100. - 1)
    cagr = float((nav[-1] / 100.) ** (12. / n) - 1) if n > 0 else None
    vol = float(np.std(r, ddof=1) * np.sqrt(12)) if n > 1 else None
    dd = float(np.min(draw))
    sharpe = None
    if rf is not None and len(rf) == n and not any(x is None for x in rf) and n > 1:
        rf_arr = np.asarray(rf, dtype=float)
        excess = r - rf_arr
        std = np.std(excess, ddof=1)
        if std > 1e-12:
            sharpe = float(np.mean(excess) / std * np.sqrt(12))
    calmar = float(cagr / abs(dd)) if (cagr is not None and dd < 0) else None
    return dict(nav=nav.tolist(), draw=draw.tolist(), cumulative=cumulative,
                cagr=cagr, vol=vol, dd=dd, sharpe=sharpe, calmar=calmar)


def windows(dates, portfolio, domestic, global6040, rf):
    result = {}
    for key, m in [('1Y', 12), ('3Y', 36), ('5Y', 60), ('10Y', 120), ('Max', len(portfolio))]:
        if m > len(portfolio) or m <= 0:
            continue
        rp = portfolio[-m:]
        rf_w = rf[-m:] if rf is not None else None
        dom = domestic[-m:]
        dom_ok = not any(x is None for x in dom)
        result[key] = {
            'dates': dates[-(m + 1):],
            'series': [
                metrics(rp, rf_w),
                metrics(dom, rf_w) if dom_ok else None,
                metrics(global6040[-m:], rf_w),
            ],
        }
    return result

def step(prev, wi, r):
    wi = np.asarray(wi, dtype=float)
    r = np.asarray(r, dtype=float)
    if prev is None:
        turnover = 1.0
    else:
        prev = np.asarray(prev, dtype=float)
        turnover = 0.5 * np.abs(wi - prev).sum()
    realized = float(wi @ r)
    nextprev = wi * (1 + r) / (1 + realized)
    return turnover, realized, nextprev

def history(p, s, w, bm):
    import numpy as np
    from gai.policy import select
    R = np.asarray(s['returns'])
    dates = [s['start_date']] + s['dates']
    domestic = s['domestic']
    rf = s['rf']
    G = (R @ bm).tolist()
    simulation = windows(dates, (R @ w).tolist(), domestic, G, rf)
    trades = []
    realized_list = []
    prev = None
    error = None
    T = R.shape[0]
    i = 36
    try:
        while i < T:
            wi = select(p, R[i-36:i])
            turnover, realized, prev = step(prev, wi, R[i])
            trades.append(dict(date=dates[i], weights=wi.tolist(), turnover=float(turnover)))
            realized_list.append(realized)
            i += 1
        walk = windows(dates[36:], realized_list, domestic[36:], G[36:], rf[36:])
    except ValueError as e:
        walk = {}
        error = str(e)
        trades = []
    return dict(simulation=simulation, walk=walk, trades=trades, error=error)
