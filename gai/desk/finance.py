import numpy as np
from gai.optimizer import _make_constraints, _solve,_class_sleeves,allocation,_verify
from gai.registry import IDS,CLASS,NAMES,EQUITIES
from gai.policy import estimate
from gai.engine import _amounts
from .mapping import tilt,scenarios
from datetime import date,timedelta

def strategic(p, mu, cov):
    s0 = allocation(p, mu, cov)
    cap = _class_sleeves(p)['eq_sigma'] * {1: .70, 3: .85, 5: 1.0, 10: 1.0}[p['horizon']]
    hf = {1: .10, 3: .05, 5: 0.0, 10: 0.0}[p['horizon']]
    cfl = max(p['reserve'], p['liquidity'], hf)
    if p['country'] in ('GB', 'CN'):
        cfl = max(cfl, hf + .03)
    j=IDS.index('CASH')
    cons,bounds=_make_constraints(p,mu,cov,s0,extra_var=(cap-.00001)**2)
    if 'Cash' in p['classes']:
        bounds[j]=(cfl,1.)
        if p['country']!='US':
            s0=.97*s0
            s0[j]+=.03
    elif max(p['reserve'],p['liquidity']):raise ValueError('Cash required')
    def short(w):return max(0,p['target']-w@mu) if p['method']=='goal' else 0.
    objective=lambda w: .5*((w-s0)@(w-s0))+40*short(w)**2
    jac=lambda w:w-s0-80*short(w)*mu
    s=_solve(mu,cov,s0,objective,jac,cons,bounds,p)
    best=_solve(mu,cov,s,lambda w:-w@mu,lambda w:-mu,cons,bounds,p)
    return s,cap,cons,bounds,float(best@mu)

def confidence(v):
    if 'quality' in v:return v['quality']['confidence']
    # Frozen 2.0 reproduction only. Regional ratings remain provisional without local earnings evidence.
    return 'Medium' if len(set(v['evidence']))>=2 and v['asset'] not in EQUITIES else 'Low'

def construct(p,s,a, *, proposal=None):
    R=np.asarray(s['returns'])
    mu,cov=estimate(R,p['estimator'])
    strategic_w,cap,cons,bounds,maximum=strategic(p,mu,cov)
    scores = {}
    if proposal is None:
        views=a['assets']['views']
        for v in views:
            raw=a['committee']['scores'][v['asset']]
            if raw is None:
                # Not rated: insufficient evidence, no active view and no funded tilt.
                continue
            scores[v['asset']]=raw*{'High':1.,'Medium':.65,'Low':.25}[confidence(v)]
        intensity={'half':.5,'full':1.,'neutral':0.}[a['strategist']['intensity']]
        delta=tilt(strategic_w,CLASS,IDS,scores,intensity)
    else:
        goal = np.zeros(len(IDS))
        classes = np.array(CLASS)
        for name, weight in proposal.items():
            mask = classes == name
            eligible = (classes == name) & (np.array(bounds)[:,1] > 0)
            old = strategic_w[mask]
            if old.sum() > 0:
                goal[mask] = weight * old / old.sum()
            elif eligible.any():
                goal[eligible] = weight / eligible.sum()
        delta = goal - strategic_w

    def verify(w):_verify(w,cov,bounds,mu,cons,p)
    # Clip only binding individual directions, match funding and shrink to the risk cap.
    lo,hi=np.array(bounds).T
    movement=np.clip(delta,np.maximum(-.03,lo-strategic_w),np.minimum(.03,hi-strategic_w))
    buys=np.maximum(0,movement)
    sells=np.maximum(0,-movement)
    funded=min(buys.sum(),sells.sum(),.06)
    move=funded*(buys/max(buys.sum(),1e-12)-sells/max(sells.sum(),1e-12))
    def valid(w):
        if w@cov@w > (cap-.00000995)**2:return False
        try:verify(w)
        except ValueError:return False
        for c in set(CLASS):
            change=(w-strategic_w)[np.array(CLASS)==c].sum()
            if proposal is None and (abs(change)>.0400001 or change*scores.get(c,0)<-1e-8):return False
        return True
    if proposal is not None:
        objective = lambda w: .5 * np.sum((w-goal)**2)
        jac = lambda w: w-goal
        move = _solve(mu,cov,strategic_w,objective,jac,cons,bounds,p) - strategic_w
    scale=1.
    if not valid(strategic_w+move):
        l,h=0.,1.
        for _ in range(40):
            mid=(l+h)/2
            if valid(strategic_w+mid*move):l=mid
            else:h=mid
        scale=l
    w=strategic_w+scale*move
    verify(w)
    capital=p['capital']
    target=_amounts(w,capital)
    j=IDS.index('CASH')
    # Illustrative local ticket, no assertion of actual trading minimum.
    ticket={'US':50,'GB':40,'CN':350}[p['country']]
    lot=w.copy()
    for i in np.argsort(w):
        if i==j or not 0<w[i]*capital<ticket:continue
        trial=lot.copy()
        trial[j]+=lot[i]
        trial[i]=0
        if abs(trial[j]-w[j])<=.03 and abs(trial[i]-w[i])<=.03 and valid(trial):
            lot=trial
    amounts=_amounts(lot,capital)
    impl=np.asarray(amounts)/capital
    _verify(impl,cov,bounds,mu,cons[:-1],p)
    if abs(impl-w).max()>.030001:raise ValueError('Ticket rounding exceeds implementation tolerance')
    paths=scenarios(impl,CLASS,capital,(a['committee'] if proposal is None else a['macro'])['cycle'])
    worst_loss=max(x['loss'] for x in paths)
    vol=float(np.sqrt(max(0,impl@cov@impl)))
    if p['loss'] is not None and worst_loss/capital > p['loss'] + 1e-12:
        raise ValueError('Modeled scenario loss exceeds stated tolerance')
    rows=[]
    for i,k in enumerate(IDS):
        active=float(w[i]-strategic_w[i])
        impact='Within budget'
        if hi[i]==0:impact='Excluded by mandate'
        elif abs(active-delta[i])>1e-7:impact='Limited by risk, position bounds or available funding'
        elif abs(active)<1e-8 and (scores.get(k) or scores.get(CLASS[i])):impact='No eligible offset or strategic holding, or neutral budget'
        elif proposal is None and CLASS[i] not in scores and k not in scores:impact='Not rated · no active view'
        rows.append(dict(id=k,name=NAMES[i],strategic=float(strategic_w[i]),proposed=float(delta[i]),
                       active=active,weight=float(w[i]),amount=target[i],implemented=float(impl[i]),
                       implementationAmount=amounts[i],impact=impact))
    audit=dict(weights={k:round(float(x),6) for k,x in zip(IDS,impl)},cap=cap,vol=vol,
               hhi=float(impl@impl),goalFeasible=bool(maximum>=p['target']),
               stresses={x['name']:x['returnRate'] for x in paths})
    cents=round(capital*100)
    checks=dict(budget=all(sum(round(v*100) for v in col)==cents for col in [target,amounts]),
                volatility=bool(vol<=cap+1e-8),weights=valid(w),active=bool(proposal is not None or np.abs(w-strategic_w).sum()<=.120001),
                stress=all(abs(x['returnRate']-impl@x['shocks'])<1e-9 for x in paths))
    if not all(checks.values()):raise ValueError('Financial checks failed')
    return dict(currency=s['currency'],rows=rows,scenarios=paths,audit=audit,checks=checks,
                expected=float(impl@mu),gap=float(impl@mu-p['target']),maximum=maximum,
                ticket=ticket,residual=round(amounts[j]-target[j],2),worstScenarioLoss=worst_loss,
                riskShares=(impl*(cov@impl)/vol**2).tolist() if vol>1e-12 else None,
                activeBudget=scale,
                tacticalFunding={
                    'sources': [row['id'] for row in rows if row['active'] < -1e-8],
                    'destinations': [row['id'] for row in rows if row['active'] > 1e-8],
                })
