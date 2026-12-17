import pytest
from fastapi.testclient import TestClient
from gai.api import app, PortfolioParams
from gai.daily import demo_case
from gai.desk.research import coverage
from gai.engine import solve
from gai.registry import ACTIVE_CLASSES, EQUITIES, IDS, registry
from scripts.compare11 import example

@pytest.mark.parametrize("country,currency", [("CN","CNY"),("US","USD")])
def test_active_scope_and_inactive_weights(country, currency):
    profile = dict(example(country),classes=list(ACTIVE_CLASSES))
    with TestClient(app) as client:
        cfg=client.get('/api/config').json()
        assert set(cfg['activeCountries'])=={'CN','US'}
        inactive={row['id'] for row in cfg['registry'] if not row['active']}
        assert inactive=={'IG','REIT'}
    result=solve(profile,demo_case(country)[0])
    weights=result['result']['weights']
    assert all(abs(weights[IDS.index(i)]) < 1e-10 for i in inactive)
    assert sum(weights)==pytest.approx(1)
    assert demo_case(country)[0]['currency']==currency
    assert set(ACTIVE_CLASSES)<=set(coverage(profile,active=True))
    assert 'GB' in EQUITIES

@pytest.mark.parametrize("patch", [{'country':'GB'},{'classes':['Credit']},{'classes':['REITs']}])
def test_new_ingress_refuses_legacy_mandate(patch):
    profile=dict(example('US'),classes=['Equity','Cash'],**{})
    profile.update(patch)
    assert PortfolioParams.model_validate(profile)
    with TestClient(app) as client:
        for path in ('/api/preview','/api/runs','/api/research/runs'):
            assert client.post(path,json=profile).status_code==422

def test_legacy_registry_and_snapshot_are_readable():
    assert demo_case('GB')[0]['currency']=='GBP'
    assert {'IG','REIT','GB'} <= {r['id'] for r in registry('GB','demo')}


@pytest.mark.parametrize("country,currency,capital", [
    ("CN","CNY",860.35), ("US","USD",815.63),
    ("CN","CNY",750000), ("US","USD",120000),
])
def test_unrated_preserves_strategic_weights_and_cents(country,currency,capital):
    from gai.desk.finance import construct
    profile=dict(example(country),classes=list(ACTIVE_CLASSES),capital=capital,
                 liquidity=0.,reserve=0.,loss=None,risk='Conservative')
    book=dict(assets={'views':[dict(asset=k,score=None) for k in ACTIVE_CLASSES]},
              committee={'scores':dict.fromkeys(ACTIVE_CLASSES),'cycle':'balanced'},
              strategist={'intensity':'full'})
    q=construct(profile,demo_case(country)[0],book)
    assert q['currency']==currency and all(q['checks'].values())
    assert all(row['active']==pytest.approx(0) for row in q['rows'])
    assert sum(round(row['implementationAmount']*100) for row in q['rows'])==round(capital*100)
    assert sum(row['implemented'] for row in q['rows'])==pytest.approx(1)
