import numpy as np
def balanced(scores, weights, step):
    # None marks a not-rated key: it neither trades nor absorbs funding as a neutral.
    raw = np.array([np.nan if x is None else float(x) for x in scores])
    rated = ~np.isnan(raw)
    values = np.where(rated, raw, 0.0)
    weights = np.asarray(weights, dtype=float)
    s = np.sign(values); w = np.where(weights > 1e-9, weights, 0.0)
    cap = np.where(w > 0, w, 0.0)
    desired = np.where((w > 1e-9) & rated, values * step, 0.0)
    des_sell = -np.clip(desired, None, 0); des_buy = np.clip(desired, 0, None)
    buy = des_buy
    sell = np.minimum(des_sell,cap)
    neut = (s == 0) & rated
    if buy.sum() == 0 and sell.sum() > 0:
        buy[neut] = np.minimum(np.minimum(w[neut], step), step)
    if sell.sum() == 0 and buy.sum() > 0:
        sell[neut] = np.minimum(w[neut], step)
    tb, ts = buy.sum(), sell.sum()
    m = min(tb, ts)
    if m <= 0: return np.zeros_like(values)
    b = buy * (m / tb) if tb > 0 else np.zeros_like(buy)
    sll = sell * (m / ts) if ts > 0 else np.zeros_like(sell)
    return b - sll

def tilt(s, classes, ids, scores, budget):
    cls=np.array(classes)
    names=list(dict.fromkeys(classes))
    sizes=np.array([s[cls==c].sum() for c in names])
    net=balanced([scores.get(c) for c in names],sizes,.02*budget)
    delta=np.zeros_like(s,dtype=float)
    for c,total,d in zip(names,sizes,net):
        if total>0:delta[cls==c]=s[cls==c]*d/total
    eq=cls=='Equity'
    delta[eq]+=balanced([scores.get(k) for k in np.array(ids)[eq]],(s+delta)[eq],.005*budget)
    invested=np.array(ids)
    if scores.get('Government') is None and 'UST' in scores and 'Cash' in scores:
        # An approved US Treasury sleeve may pair only with approved local cash.
        # The remaining international sovereign proxies stay at strategic weights.
        pair=np.isin(invested,['UST','CASH'])
        if pair.sum()==2 and not np.any(np.abs(delta[pair])>1e-12):
            scoped_scores=[scores['Cash' if k=='CASH' else k] for k in invested[pair]]
            delta[pair]+=balanced(scoped_scores,s[pair],.005*budget)
    return delta

def scenarios(w, classes, capital, cycle):
    """
    Generate scenario returns aligned to weights.

    Args:
        w: weights (numpy array or list)
        classes: class labels parallel to w
        capital: total capital
        cycle: 'growth', 'slowdown', or 'balanced'

    Returns:
        list of dicts with name, assumptions, shocks, returnRate, value, loss, drivers
    """
    w = np.asarray(w, dtype=float)
    classes = list(classes) if not isinstance(classes, list) else classes
    n = len(w)

    # Base return table per class
    base_returns = {
        'Equity': 0.07,
        'Government': 0.03,
        'Credit': 0.04,
        'Gold': 0.02,
        'Commodities': 0.03,
        'REITs': 0.05,
        'Cash': 0.0
    }

    # Cycle modifiers
    cycle_mods = {
        'growth': {'Equity': 0.03, 'Government': -0.01, 'Credit': 0.01,
                   'Gold': -0.01, 'Commodities': 0.02, 'REITs': 0.02},
        'slowdown': {'Equity': -0.04, 'Government': 0.02, 'Credit': -0.02,
                     'Gold': 0.02, 'Commodities': -0.01, 'REITs': -0.03},
        'balanced': {'Equity': 0.0, 'Government': 0.0, 'Credit': 0.0,
                     'Gold': 0.0, 'Commodities': 0.0, 'REITs': 0.0}
    }



    def make_scenario(name, dy, ds, inflation, policy, demand, supply, extra_shock=None):
        """Build a scenario with given yield spread moves."""
        assumptions_parts = [
            f"Inflation {inflation}",
            f"policy {policy}",
            f"demand {demand}",
            f"supply {supply}",
            f"yield {dy:+.2%}",
            f"spread {ds:+.2%}"
        ]
        if extra_shock:
            assumptions_parts.append(f"shock {extra_shock}")
        assumptions = ", ".join(assumptions_parts)

        mods=dict(zip(['Equity','Gold','Commodities','REITs'],{
            'Base':[cycle_mods[cycle][k] for k in ('Equity','Gold','Commodities','REITs')],
            'Bull':[.11,.01,.07,.10], 'Bear':[-.22,.06,-.15,-.15], 'Stress':[-.42,.13,-.28,-.33]}[name]))
        assumptions='12m · FX flat · '+assumptions
        class_rets = {}
        for c, base in base_returns.items():
            if c == 'Cash':
                class_rets[c] = 0.0
            elif c == 'Government':
                class_rets[c] = base - 6 * dy + mods.get(c, 0.0)
            elif c == 'Credit':
                class_rets[c] = base - 5 * (dy + ds) + mods.get(c, 0.0)
            else:
                class_rets[c] = base + mods.get(c, 0.0)

        # Build shocks aligned to w
        shocks = np.zeros(n)
        drivers = {}
        for i, c in enumerate(classes):
            ret = class_rets.get(c, 0.0)
            shocks[i] = ret
            contribution = w[i] * ret * capital
            drivers[c] = drivers.get(c, 0.0) + contribution

        # Portfolio return
        total_weight = w.sum()
        if total_weight > 0:
            port_ret = np.dot(w, shocks) / total_weight
        else:
            port_ret = 0.0

        value = capital * (1 + port_ret)
        loss = max(0.,capital - value)

        return {
            'name': name,
            'assumptions': assumptions,
            'shocks': shocks.tolist(),
            'returnRate': float(port_ret),
            'value': float(value),
            'loss': float(loss),
            'drivers': {k: float(v) for k, v in drivers.items()}
        }

    scenarios_list = [
        make_scenario("Base", 0.0, 0.0, "stable", "neutral", "stable", "stable"),
        make_scenario("Bull", -0.01, -0.01, "rising mildly", "accommodative",
                     "strong", "tight", "risk-on"),
        make_scenario("Bear", 0.02, 0.03, "elevated", "tightening",
                     "weak", "loose", "risk-off"),
        make_scenario("Stress", 0.035, 0.05, "high", "emergency",
                     "collapse", "disrupted", "liquidity-crisis"),
    ]

    return scenarios_list


