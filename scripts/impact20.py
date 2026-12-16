"""Controlled review with a common simulated panel. No model or private input."""
from gai.desk.finance import construct
from gai.daily import demo_case
from scripts.compare11 import example
import json

def compare():
    rows=[]
    for country in ['US','GB','CN']:
        s=demo_case(country)[0]
        for direction,refs,h,capital in [(0,1,5,100000),(1,1,5,100000),(1,2,5,100000),(-1,2,5,100000),(1,2,1,100000),(1,2,5,1000)]:
            p=dict(example(country),capital=capital,horizon=h,risk='Conservative',reserve=0,liquidity=0,loss=None)
            scores={'Equity':direction,'Government':-direction}
            a=dict(assets=dict(views=[dict(asset=k,evidence=['DGS10','DGS2'][:refs]) for k in scores]),
                   committee=dict(scores=scores,cycle='balanced'),strategist=dict(intensity='full'))
            z=construct(p,s,a)
            delta=sum(v['active'] for v in z['rows'] if v['id'] in ['US','CN','GB','EU','JP','DM','EM'])
            rows.append(dict(country=country,hash=s['hash'],score=direction,refs=refs,horizon=h,capital=capital,
                            equityDeltaPP=100*delta,extraCash=z['residual'],audit=z['audit'],checks=z['checks']))
    return rows
if __name__=='__main__':print(json.dumps(compare(),indent=2))
