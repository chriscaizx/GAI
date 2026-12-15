"""Offline shadow test. Same synthetic universe and fees for every strategy."""
from gai.daily import demo_case
from gai.history import history
from gai.policy import select
from gai.engine import solve
import numpy as np
def example(country):
    return dict(country=country,capital=100000.,target=.08,horizon=5,estimator='shrink',method='strategic',
        classes=['Equity','Government','Credit','Gold','REITs','Cash'],risk='Moderate',exclude=[],mode='demo',ai=False)
if __name__=='__main__':
    print('Synthetic only | gross prior-36m walk | monthly rebalance | average turnover after initial purchase')
    for c in ('CN','US','GB'):
        s=demo_case(c)[0]
        p=example(c)
        z=solve(p,s)
        for method in ['strategic','goal','tactical']:
            h=history(dict(p,method=method),s,np.array(z['result']['weights']),np.array(z['benchmark']['weights']))
            a=h['walk']['Max']['series'][0]
            print(c,method,len(h['trades']),*(f'{k}={a[k]:.3%}' for k in ['cagr','vol','dd']),f"turnover={np.mean([t['turnover'] for t in h['trades'][1:]]):.3%}")
