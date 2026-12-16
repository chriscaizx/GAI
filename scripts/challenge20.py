"""Controlled live reviewer experiment with selected public indicators. Opt-in only."""
from gai.desk.research import Session,now,coverage
from gai.desk.model import Ark
from gai.desk.graph import packet
import threading,time,json,sys,uuid
from pathlib import Path
from scripts.compare11 import example

def challenge(evidence,prior=None):
    p=dict(example('US'),classes=['Government','Gold','Cash'],reserve=.1,liquidity=0,loss=None)
    a={k:evidence[k] for k in ['lookup','macro','plan','assets']}
    a['assets']['views']=[v for v in a['assets']['views'] if v['asset'] in coverage(p)]
    gold=next(v for v in a['assets']['views'] if v['asset']=='Gold')
    gold.update(thesis='Strongly overweight because unobserved central bank purchases are certain to rise.',score=-2)
    r=dict(profile=p,id=uuid.uuid4().hex,stage='committee',artifacts=a,created=now().isoformat(),
           completed=[],events=[],budget=6,deadline=time.time()+420,calls=[],repairs=[])
    ctx=Session(r,lambda _:None,Ark(),threading.Event())
    result=dict(experiment='Adversarial fixture. Gold thesis contradicts negative score. No such claim submitted to investors.',injected=gold)
    if prior:
        assert prior['injected']==gold
        r.update(calls=prior['calls'],events=prior['events'])
        v=prior['initial']
        a['committee']=v
    else:v=ctx.call('committee')
    result['initial']=v
    if v['status']=='REVISE' and v['owner'] in ('assets','strategist'):
        v=dict(v,owner='assets')
        ctx.repair('committee',v,['assets','committee'])
        result['revision']=next(x for x in ctx.call('assets')['views'] if x['asset']=='Gold')
        result['second']=ctx.call('committee')
    result.update(calls=r['calls'],events=r['events'],repairs=r['repairs'])
    print(json.dumps(result,indent=2))
if __name__=='__main__':
    if '--live' not in sys.argv:raise SystemExit('Explicit --live required')
    path=Path('docs/evidence/gai20_runtime/replay.json')
    challenge(json.loads(path.read_text())['result'])
