"""Project model-selected evidence onto trusted facts. Never publish draft prose."""
def publish(role, draft, z):
    p, m, r = z['p'], z['meta'], z['result']
    names, weights = m['names'], r['weights']
    def leader(values):
        index = max(range(len(values)), key=values.__getitem__)
        return f"{names[index]} ({values[index]:.1%})"
    worst, label = min((sum(a*b for a,b in zip(weights, s['shock'])), s['name'])
                       for s in z['scenarios'])
    intro = {
        'market': f"Last month in {m['currency']}, the strongest sleeve was {leader(z['recent'])}.",
        'strategy': f"The {p['risk']} policy starts from strategic weights and respects your basket. The largest allocation is {leader(weights)}.",
        'risk': f"Historical peak-to-trough change was {r['dd']:.1%}. Estimated annual volatility is {r['vol']:.1%}.",
        'report': f"Annual estimate {r['ret']:.1%} versus return goal {p['target']:.1%}. " +
                  ("The goal exceeds the estimated feasible maximum." if p['target']>z['maxReturn']+1e-8 else
                   "The estimate falls short of the goal." if p['target']>r['ret'] else "The goal is within the estimate.")
    }
    cards = {
        'recent': f"The weakest sleeve was {names[z['recent'].index(min(z['recent']))]} ({min(z['recent']):.1%}).",
        'source': m['source']+'.', 'asof': f"Sample ends {m['asof']}.",
        'result': f"Largest signed share of variance: {leader(r['rc'])}.",
        'benchmark': f"The reference portfolio experienced a drawdown of {z['benchmark']['dd']:.1%}.",
        'scenarios': f"Lowest preset outcome: {label} ({worst:+.1%}).",
        'market_text': "Recent leadership does not change strategic weights.",
        'handoffs': "Review the independent risk check before relying on the allocation.",
        'return_goal_check': f"Model ceiling: {z['maxReturn']:.1%}.",
        'warnings': ' '.join(z['warnings'])
    }
    if 'rationale' in z:
        advice=z['rationale']
        cards.update(top_deviations_pp=advice[2],max_risk_driver=advice[5],
          suitability_note=advice[3],horizon=advice[3],
          evidence_recent_breadth=f"{sum(x>0 for x in z['recent'][:-1])} of {len(weights)-1} non-cash sleeves rose.")
        if role=='strategy':intro[role]+=' '+advice[2]
        if role=='market':intro[role]+=' '+advice[0]
        if role=='risk':intro[role]+=' '+advice[5]
        if role=='report':intro[role]+=' '+advice[3]
    keys = list(dict.fromkeys(e.split('.')[0] for e in draft['evidence']))
    parts = [intro[role]] + [cards[k] for k in keys if cards.get(k) and cards[k] not in intro[role]]
    if role == 'report':
        parts.append("In-sample estimates can change. Returns are not guaranteed.")
    return dict(text=' '.join(parts), evidence=draft['evidence'],
                source='DeepSeek evidence selection · rule-rendered facts' if p.get('ai') and m['mode']=='demo' else 'Offline rules',
                **({'verdict':draft['verdict']} if role=='risk' else {}))
