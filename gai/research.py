import numpy as np
def focus(facts, role, z):
    out = dict(facts)
    if role == 'market':
        recent = z['recent'][:-1]
        pos = sum(1 for r in recent if r > 0)
        out['evidence_recent_breadth'] = {'positive': pos, 'total': len(recent)}
    elif role == 'strategy':
        p = z.get('p', {})
        names = z['meta']['names']
        rw = z['result']['weights']
        sw = z['strategic']['weights']
        devs = sorted(
            ((names[i], (rw[i] - sw[i]) * 100) for i in range(len(names))),
            key=lambda x: abs(x[1]),
            reverse=True
        )[:3]
        out['method'] = p.get('method')
        out['horizon'] = p.get('horizon')
        out['top_deviations_pp'] = [{'name': n, 'dev_pp': round(d, 4)} for n, d in devs]
    elif role == 'risk':
        rc = z['result']['rc']
        driver = z['meta']['names'][int(np.argmax(rc))] if max(rc)>0 else None
        out['max_risk_driver'] = driver
    elif role == 'report':
        p = z.get('p', {})
        h = p.get('horizon')
        out['suitability_note'] = (
            f"Strategy profile targets a {h}-year horizon; "
            f"suitability should be assessed against the client's stated goal, "
            f"not drawdown tolerance."
        )
    return out

def explain(z):
    p = z['p']; m = z['meta']; r = z['result']; names = m['names']
    w = r['weights']; rc = r['rc']; base = z['strategic']['weights']
    i_max = max(range(len(w)), key=lambda i: w[i])
    changes = [ (w[i] - base[i]) * 100.0 for i in range(len(w)) ]
    i_chg = max(range(len(changes)), key=lambda i: abs(changes[i]))
    i_risk = max(range(len(rc)), key=lambda i: rc[i])
    triggers = "review if rates or correlations shift, risk tier changes, or horizon shortens"
    return [
        ' '.join(m['macro']) or 'No current macro signal. Strategic policy remains the reference.',
        f"Largest active sleeve: {names[i_max]} at {w[i_max]*100:.1f}%.",
        "No deviation from strategic weights." if abs(changes[i_chg])<1e-6 else f"Largest change vs strategic: {names[i_chg]} {changes[i_chg]:+.1f}pp.",
        f"{p['risk']} volatility cap {z['riskCap']:.0%}, {p['horizon']}y horizon. Month-end drawdown {r['dd']*100:.1f}%.",
        f"Estimated return {r['ret']*100:.1f}% ({(r['ret']-p['target'])*100:+.1f} pp) vs target {p['target']*100:.1f}% and max {z['maxReturn']*100:.1f}%.",
        "No dispersion in modeled returns." if max(rc)<=0 else f"Largest risk contributor: {names[i_risk]}; {triggers}.",
    ]
