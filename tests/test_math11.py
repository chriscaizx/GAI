import numpy as np
import pytest
from gai.history import metrics, windows, step
from gai.policy import estimate


def test_metrics_scalar_and_lists():
    # Returns dict with scalar dd, list draw, list nav, sharpe, calmar
    out = metrics([-0.1, 0.1], [0.0, 0.0])
    assert isinstance(out, dict)
    assert np.isclose(out["dd"], -0.1)
    assert isinstance(out["draw"], list)
    assert len(out["draw"]) == 3
    assert np.isclose(out["draw"][0], 0.0)
    assert np.isclose(out["draw"][1], -0.1)
    assert np.isclose(out["draw"][2], -0.01)
    assert isinstance(out["nav"], list)
    assert "sharpe" in out and "calmar" in out


def test_metrics_sharpe_none_when_no_returns():
    out = metrics([0.01, 0.01], [None, None])
    assert out["sharpe"] is None


def test_windows_exact_keys_and_none_series():
    n = 37
    out = windows(
        list(range(n)),
        [0.01] * 36,
        [None] * 36,
        [0.02] * 36,
        [0.0] * 36,
    )
    assert isinstance(out, dict)
    assert set(out.keys()) == {"1Y", "3Y", "Max"}
    assert out["1Y"]["series"][1] is None


def test_step_returns_tuple_and_estimate_behavior():
    prev = np.array([0.5, 0.5])
    wi = np.array([0.6, 0.4])
    r = np.array([0.01, 0.02])
    result = step(prev, wi, r)
    assert isinstance(result, tuple)
    assert len(result) == 3
    turnover, pnl, next_drifted = result
    assert isinstance(turnover, (float, np.floating))
    assert isinstance(pnl, (float, np.floating))
    assert isinstance(next_drifted, np.ndarray)

    # estimate ignores first 4 rows, constant column has zero variance
    T = 40
    rng = np.random.default_rng(0)
    R = rng.normal(size=(T, 3)) * 0.01
    R[:, 2] = 0.5  # constant column
    est = estimate(R, estimator="mean")
    mu,cov=est
    assert mu.shape==(3,) and cov[-1,-1]==0


def test_step_tuple_consistency():
    prev = [0.2, 0.3, 0.5]
    wi = [0.3, 0.3, 0.4]
    r = [0.01, -0.02, 0.03]
    turnover, pnl, next_drifted = step(prev, wi, r)
    prev_a = np.asarray(prev)
    wi_a = np.asarray(wi)
    r_a = np.asarray(r)
    expected_turnover = float(0.5*np.sum(np.abs(wi_a - prev_a)))
    expected_pnl = float(np.dot(wi_a, r_a))
    expected_drifted = wi_a * (1.0 + r_a)/(1+expected_pnl)
    assert np.isclose(turnover, expected_turnover)
    assert np.isclose(pnl, expected_pnl)
    np.testing.assert_allclose(next_drifted, expected_drifted)


def test_estimate_uses_tail_after_four():
    T = 40
    rng = np.random.default_rng(1)
    R = rng.normal(size=(T, 2)) * 0.01
    est = estimate(R, estimator="mean")
    expected = np.mean(R[4:, :], axis=0)
    np.testing.assert_allclose(est[0], 12*expected)

def test_window_reset_and_ratios():
    p=[-.5]+[-.02,.03]*6
    rf=[.001]*13
    s=windows(list(range(14)),p,p,p,rf)['1Y']
    a=s['series'][0]
    assert s['dates'][0]==1 and all(x['nav'][0]==100 for x in s['series'])
    assert a['dd']==pytest.approx(-.02)
    assert a['calmar']==pytest.approx(((.98*1.03)**6-1)/.02)
    assert a['sharpe']==pytest.approx(.004*np.sqrt(12)/np.std(p[1:],ddof=1))

@pytest.mark.parametrize('method',['strategic','goal','tactical'])
def test_no_future_data(method):
    from gai.history import history
    from gai.daily import demo_case
    from copy import deepcopy
    p=dict(risk='Moderate',target=.09,method=method,classes=['Government','Equity','Cash','Gold'],exclude=['CN'])
    s=deepcopy(demo_case('US')[0])
    w=np.ones(14)/14
    a=history(p,s,w,w)
    s['returns'][55][0]=.4
    b=history(p,s,w,w)
    assert len(a['trades'])==120 and a['trades'][:20]==b['trades'][:20]
    assert len(a['walk']['10Y']['dates'])==121
    for t in a['trades']:
        assert t['weights'][1]<1e-8 and np.isclose(sum(t['weights']),1)
    assert a['trades'][0]['date']==s['dates'][35]

@pytest.mark.parametrize('country',['US','CN','GB'])
def test_goal_policy(country):
    from gai.daily import demo_case
    from gai.engine import solve
    from gai.policy import select
    s=demo_case(country)[0]
    p=dict(country=country,method='goal',target=.12,capital=100000.07,classes=['Equity','Credit','Government','Cash','Gold','REITs'],risk='Moderate',exclude=['JP'],horizon=1,estimator='shrink')
    z=solve(p,s)
    r=z['result']
    w=np.array(r['weights'])
    assert w.min()>=0 and w.sum()==pytest.approx(1) and w[4]==0
    assert sum(round(x*100) for x in r['amounts'])==10000007
    assert z['strategic']['ret']<r['ret']<=z['maxReturn']+1e-8<.12
    assert r['vol']<=.14+1e-8 and any('Short horizon' in x for x in z['warnings'])
    assert np.allclose(select(dict(p,target=0),s['returns']),z['strategic']['weights'])
    trial=select(dict(p,method='tactical'),s['returns'])
    assert max(abs(trial-z['strategic']['weights']))<=.02000001 and trial[4]==0
    mu,cov=estimate(np.asarray(s['returns']))
    assert np.sqrt(w@cov@w)==pytest.approx(r['vol'])
    assert all(x['nav'][0]==100 for x in z['history']['walk']['10Y']['series'])

def test_flat_cash():
    r=np.zeros((36,3));r[:,0]=np.linspace(-.02,.02,36)
    mu,cov=estimate(r)
    assert (cov[-1]==0).all() and mu[-1]==0
