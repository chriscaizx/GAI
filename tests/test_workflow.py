import pytest,json
from gai import workflow as wf
from scripts.proof import proof
from gai.api import app
from fastapi.testclient import TestClient

@pytest.fixture
def client(tmp_path,monkeypatch):
    monkeypatch.setattr(wf,"DB",str(tmp_path/"runs.db"))
    with TestClient(app) as client:yield client

def test_handoff_recovery(client):
    r=proof()
    assert "skip saved role market" in r["final"]
    run=wf.get(r["id"])
    z=run["z"]
    for k in wf.ROLES:
        f=wf._scoped_facts(z,k,{'market':'probe'})
        assert 'amounts' not in json.dumps(f) and 'capital' not in json.dumps(f)
        if k=='risk':assert 'probe' not in json.dumps(f)
    saved=wf.create(z)
    wf.recover()
    assert wf.get(saved['id'])['status']=='PAUSED'
    wf.resume(saved['id'])
    wf.execute(saved['id'])
    assert wf.get(saved['id'])['status']=='COMPLETED'

def test_semantics():
    from pathlib import Path
    case=json.loads(Path("docs/evidence/semantic-reject.json").read_text())
    for k in ('risk','report'):
        with pytest.raises(wf._SchemaError):wf._validate_agent(k,case['reports'][k])
    assert not wf._evidence_ok('report',['result.invented'],{'result':{}})

def test_bad_output_blocked(client,monkeypatch):
    from gai import ark
    monkeypatch.setattr(ark,'ask',lambda p:'{}')
    p=dict(country='US',target=.12,risk='Moderate',capital=156.35,classes=['Government','Equity'],exclude=[],mode='demo',ai=True)
    assert client.post('/api/preview',json=dict(p,country='SG')).status_code==422
    assert client.post('/api/preview',json=p,headers={'origin':'https://example.com'}).status_code==403
    rid=client.post('/api/runs',json=p).json()['id']
    out=client.get('/api/runs/'+rid).json()
    assert out['status']=='BLOCKED' and not out['reports']
    assert sum(evt.startswith("attempt ") for evt in out['events'])==2

def test_recorded_drafts(client,monkeypatch):
    from pathlib import Path
    from gai import ark
    raw=json.loads(Path('docs/evidence/live.json').read_text())
    it=iter(raw['reports'].values())
    monkeypatch.setattr(ark,'ask',lambda p:next(it))
    out=proof(True)
    assert len(out['reports'])==4
    for role,report in out['reports'].items():
        assert report['text']!=raw['reports'][role]['text']
        assert report['evidence']==raw['reports'][role]['evidence']
        assert 'drawdown ratio' not in report['text'].lower()
    assert 'Lowest preset outcome' in out['reports']['risk']['text']
    assert 'exceeds' in out['reports']['report']['text']

def test_deadline_and_integrity(client,monkeypatch):
    p=dict(country='US',target=.12,risk='Moderate',capital=156.35,classes=['Government','Equity'],exclude=[],mode='demo',ai=False)
    z=client.post('/api/preview',json=p).json()
    rid=wf.create(z)['id']
    monkeypatch.setattr(wf,'_TIMEOUT',-1)
    wf.execute(rid)
    assert wf.get(rid)['status']=='EXHAUSTED'
    z['p']['target']=.01
    with wf._conn() as conn:
        conn.execute('update runs set z=? where id=?',(json.dumps(z),rid))
    with pytest.raises(RuntimeError,match='integrity'):wf.get(rid)

def test_fx_cutoff():
    from gai.providers import _asof_rate
    from datetime import date
    import pandas as pd
    df=pd.DataFrame(dict(rate=[1.,2.]),index=pd.to_datetime(['2025-01-01','2025-01-10']))
    assert _asof_rate(df,date(2025,1,3),'USD',5)==1
    with pytest.raises(RuntimeError):_asof_rate(df,date(2025,1,9),'USD',5)
    with pytest.raises(RuntimeError):_asof_rate(df,date(2024,12,31),'USD',5)
