import numpy as np
import pytest
from gai.desk.finance import construct
from gai.desk.research import validate
from gai.desk.graph import graph,packet
from gai.desk.store import Store
from gai.desk.feeds import observe
from gai.daily import demo_case
from scripts.compare11 import example

def case(country='US',score=1,refs=2,**kw):
    p={**example(country),'risk':'Conservative','reserve':0.,'liquidity':0.,'loss':None,**kw}
    votes={'Equity':score,'Government':-score}
    handoff=dict(assets=dict(views=[dict(asset=k,evidence=['DGS10','DGS2'][:refs]) for k in votes]),
                 committee=dict(scores=votes,cycle='balanced'),strategist=dict(intensity='full'))
    return construct(p,demo_case(country)[0],handoff)

def active(x):
    return sum(row['active'] for row in x['rows'] if row['id'] in ['US','CN','GB','EU','JP','DM','EM'])

@pytest.mark.parametrize('country',['US','GB','CN'])
def test_research_direction(country):
    neutral=case(country,0)
    low=case(country,1,1)
    med=case(country)
    reverse=case(country,-1)
    assert active(reverse)<active(neutral)==0
    assert 0<active(low)<active(med)
    assert med['audit']['vol']<=.08
    assert all(x['strategic']==y['strategic'] for x,y in zip(neutral['rows'],med['rows']))
    w=np.array([x['implemented'] for x in med['rows']])
    assert w.min()>=0 and w.sum()==pytest.approx(1)
    assert med['worstScenarioLoss']==pytest.approx(max(0,-min(x['returnRate'] for x in med['scenarios']))*100000)
    assert sum(med['riskShares'])==pytest.approx(1)
    assert med['audit']['vol']>case(country,horizon=1)['audit']['vol']

def test_capital_and_liquidity():
    a=case(capital=1000)
    b=case(capital=100000)
    assert [x['weight'] for x in a['rows']]==[x['weight'] for x in b['rows']]
    assert a['residual']>b['residual']
    assert case(reserve=.30)['audit']['weights']['CASH']>=.30
    assert case(exclude=['CN'])['audit']['weights']['CN']==0
    assert not case(target=.80,method='goal')['audit']['goalFeasible']
    with pytest.raises(ValueError):case(loss=.01)
    with pytest.raises(ValueError):case(classes=['Gold'])
    with pytest.raises(ValueError):case(classes=['Equity','Government'],reserve=.3)

def test_reject():
    with pytest.raises(ValueError):observe('file:///')
    with pytest.raises(ValueError):validate('report',dict(summary='abc',risks='abc',monitor='abc',evidence=['BAD']),{'DGS10'},[])
    with pytest.raises(ValueError):validate('plan',dict(focus='abc',macro='abc',assets='abc',weights={}),set(),[])

def test_private(tmp_path):
    s=Store(tmp_path)
    s.save(dict(id='a',private=True))
    assert not list(tmp_path.iterdir())
    s.save(dict(id='b',private=False))
    assert Store(tmp_path).get('b')['id']=='b'
    (tmp_path/'b.json').write_text('{}')
    with pytest.raises(KeyError):s.get('b')
    with pytest.raises(KeyError):s.get('../test')

class Loop:
    def __init__(self,n):
        self.r=dict(id='qa',repairs=[])
        self.n=n
        self.stages=[]
    def call(self,k):
        self.stages.append(k)
        bad=k=='committee' and self.n>0
        if bad:self.n-=1
        return dict(status='REVISE' if bad else 'PASS',owner='macro',reason='Missing release caveat',repair='Explain missing vintage',evidence=['CPIAUCSL'])
    def repair(self,k,v,inv):
        assert inv[0]=='macro'
        self.r['repairs'].append(packet(self.r,k,v))
def test_bounded():
    c=Loop(1)
    graph(c)
    assert c.stages.count('plan')==1 and c.stages.count('committee')==2
    c=Loop(5)
    with pytest.raises(ValueError):graph(c)
    assert len(c.r['repairs'])==3 and 'report' not in c.stages

def test_vintage_contract():
    from datetime import datetime,timezone
    from gai.desk.guard import check_evidence
    from gai.desk.cma import assumption
    now=datetime(2026,12,16,tzinfo=timezone.utc)
    row=dict(id='DGS10',date='2026-12-11',previousDate='2026-11-11',source='FRED',retrieved='2026-12-15T22:00:00Z',status='observed',frequency='daily',permission='public research',unit='%',value=4,previous=3.9)
    assert check_evidence([row,{'id':'other','status':'unavailable'}],now)=={'DGS10'}
    for change in [dict(date='2026-01-01'),dict(value=float('nan')),dict(date='2027-01-01'),dict(permission='private'),dict(retrieved='2027-01-01T00:00:00Z')]:
        with pytest.raises(ValueError):check_evidence([dict(row,**change)],now)
    data={k:dict(value=v,asof='2026-01-01',source='test fixture') for k,v in zip(('yield','duration','yieldChange'),(.05,5,.01))}
    assert assumption('Government',data)==pytest.approx(0)
    with pytest.raises(ValueError):assumption('Credit',data)

def test_unavailable_tools_and_model(tmp_path,monkeypatch):
    monkeypatch.setenv("GAI_RESEARCH_VERSION", "2.2-five-asset")
    import threading,time
    from gai.desk.controller import Service
    from gai.desk.research import Session,now
    class Broken:
        def ask(self,*args):raise RuntimeError('internal')
    p=dict(dict(example('US'),classes=['Government','Cash']),reserve=0,liquidity=0,loss=None)
    s=Service(Store(tmp_path),Broken())
    rid=s.start(p)['id']
    def wait():
        for _ in range(200):
            x=s.get(rid)
            if x['status']!='RUNNING':return x
            time.sleep(.015)
        pytest.fail('worker hung')
    x=wait()
    assert x['status']=='PAUSED' and len(x['calls'])==2 and 'result' not in x
    s.resume(rid)
    assert len(wait()['calls'])==4
    class Slow:
        def ask(self,*a):time.sleep(.1);raise RuntimeError()
    s.model=Slow()
    rid=s.start(p)['id']
    s.cancel(rid)
    assert wait()['status']=='CANCELLED'
    r=s.db.get(rid)
    r.update(status='RUNNING',budget=0)
    s.db.save(r)
    s=Service(Store(tmp_path),Broken())
    assert s.get(rid)['status']=='PAUSED'
    s.resume(rid)
    assert wait()['status']=='BLOCKED'
    r.update(budget=10,artifacts={'plan':{'macro':'prices','assets':'yield'}})
    ctx=Session(r,lambda r:None,Broken(),threading.Event())
    monkeypatch.setattr(ctx,'ask',lambda role,*args:dict(codes=['UNRATE' if role=='macro' else 'DGS10']))
    monkeypatch.setattr("gai.desk.research_hub22.read_reviewed", lambda: [])
    monkeypatch.setattr('gai.desk.research_hub22.collect_official',lambda keys:[])
    with pytest.raises(RuntimeError):ctx.lookup()
    r['artifacts']={'plan':{'macro':'test','assets':'test'}}
    ctx.a=r['artifacts']
    monkeypatch.setattr(ctx,'ask',lambda *args:dict(codes=['BAD']))
    with pytest.raises(ValueError):ctx.lookup()

def test_cio_independent_correction():
    from gai.desk.guard import check_macro
    rows=[dict(id=k,status='observed',value=v,previous=u,date='2026-12-11')
          for k,v,u in [('DGS10',4.9,5.1),('DGS2',4.7,4.8),('UNRATE',4,4.1)]]
    m=dict(summary='Yield curve flattened',regime='Mixed',countries='US',drivers='Firm dollar',policy='Stable')
    check_macro(m,rows)
    for error in ['Curve less inverted','Softer labor data']:
        with pytest.raises(ValueError):check_macro(dict(m,summary=error),rows)

def test_archived_result_and_recompute():
    import json
    from pathlib import Path
    from gai.desk.research import digest
    from gai.desk.guard import check_macro
    r=json.loads(Path('docs/evidence/gai20_runtime/replay.json').read_text())
    a=r['result']
    assert r['resultHash']==digest(a)
    assert a['risk']['status']==a['committee']['status']=='PASS'
    assert len(set(x['role'] for x in r['calls']))==5
    check_macro(a['macro'],a['lookup'])
    panel=demo_case(r['profile']['country'])[0]
    assert r['snapshot']==panel['hash']
    out=construct(r['profile'],panel,a)
    assert np.allclose([x['weight'] for x in a['portfolio']['rows']],[x['weight'] for x in out['rows']],atol=1e-8)
    assert sum(abs(x['active']) for x in out['rows'])>.001
    assert all(x['implementationAmount']==y['implementationAmount'] for x,y in zip(out['rows'],a['portfolio']['rows']))

@pytest.mark.parametrize('horizon,method', [(3,'goal'),(5,'strategic')])
def test_point_in_time_recommendation(horizon,method):
    args=dict(country='CN',score=0,risk='Moderate',horizon=horizon,method=method,
              classes=['Equity','Government','Gold','Cash'])
    q=case(**args)
    w=np.array([x['implemented'] for x in q['rows']])
    nav=np.r_[1,np.cumprod(1+np.array(demo_case('CN')[0]['returns'])@w)]
    assert (nav/np.maximum.accumulate(nav)-1).min() < -.40
    assert 'dd' not in q['audit'] and 'drawdownAmount' not in q
    threshold=q['worstScenarioLoss']/100000
    assert threshold < .40
    assert all(case(**args,loss=threshold)['checks'].values())
    with pytest.raises(ValueError,match='scenario loss'):
        case(**args,loss=threshold-.001)
