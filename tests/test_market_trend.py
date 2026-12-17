from copy import deepcopy

import pytest

from gai.desk.market_trend import market_trends
from gai.registry import IDS


def fixture():
    returns = [[0.02] * len(IDS) for _ in range(6)]
    for row in returns:
        row[IDS.index('CN')] = -0.20
        row[IDS.index('GOLD')] = -0.02
    snapshot = dict(
        mode='market', status='Verified observations', country='CN', currency='CNY', ids=list(IDS),
        source='iFinD CPS2 / ECB FX', basis='adjusted prices', observation='2026-12-15',
        dates=['2026-06-30','2026-07-31','2026-08-31','2026-09-30','2026-10-31','2026-11-30'],
        returns=returns, hash='fixture',
    )
    mandate = dict(country='CN', mode='market', classes=['Equity','Gold','Cash'], exclude=['CN'])
    return snapshot, mandate


def test_actual_window_compounding_and_eligible_proxy_filter():
    snapshot, mandate = fixture()
    before = deepcopy(snapshot)
    views = market_trends(snapshot, mandate)
    assert set(views) == {'Equity','Gold'}
    assert views['Equity']['currency'] == 'CNY'
    assert views['Equity']['label'] == 'Positive'
    assert 'CN' not in views['Equity']['proxies']
    assert views['Equity']['return3m'] == pytest.approx(1.02**3-1)
    assert views['Equity']['return6m'] == pytest.approx(1.02**6-1)
    assert views['Gold']['label'] == 'Negative'
    assert views['Gold']['return6m'] == pytest.approx(.98**6-1)
    assert snapshot == before


@pytest.mark.parametrize('patch', [
    {'mode':'demo'}, {'status':'Stale'}, {'observation':'2026-11-15'}, {'observation':'2027-02-01'},
    {'dates':['2026-06-30']*6}, {'returns':[[0.02]]*6},
])
def test_does_not_issue_trend_when_history_is_invalid(patch):
    snapshot, mandate = fixture()
    assert market_trends({**snapshot, **patch}, mandate) == {}


def test_asset_with_invalid_return_cannot_receive_trend():
    snapshot, mandate = fixture()
    snapshot['returns'][-1][IDS.index('GOLD')] = float('nan')
    assert set(market_trends(snapshot, mandate)) == {'Equity'}


def test_delivery_keeps_trend_local_and_never_creates_a_formal_score(monkeypatch):
    from gai.desk import controller, guard
    from gai.desk.graph import STAGES

    snapshot, profile = fixture()
    monkeypatch.setattr(controller, 'fresh', lambda _: snapshot)
    monkeypatch.setattr(guard, 'check_evidence', lambda *_, **kw: None)
    monkeypatch.setattr(guard, 'check_macro', lambda *_: None)
    keys, _ = controller.split_coverage(controller.coverage(profile))
    portfolio = {'checks': {'budget': True, 'volatility': True}}
    assets = {'views': [dict(asset=k, score=None, evidence=[], quality={'confidence':'Low'})
                        for k in keys]}
    artifacts = dict.fromkeys(STAGES, {})
    artifacts.update(assets=assets, committee={'status':'PASS','scores':dict.fromkeys(keys)},
                     risk={'status':'PASS'}, portfolio=portfolio)
    run = dict(artifacts=artifacts, profile=profile, snapshot=snapshot['hash'], private=True,
               created='2026-12-16T00:00:00Z', tools=[{'digest':controller.digest(portfolio)}])
    verified = controller.deliver(run)
    assert set(verified['marketTrends']) == {'Equity','Gold'}
    assert all(r['score'] is None for r in verified['ratings'])
    assert 'marketTrends' not in controller.deliver({**run, 'private': False})
    artifacts['risk'] = {'status':'BLOCKED'}
    with pytest.raises(ValueError, match='Incomplete reviews'):
        controller.deliver(run)
