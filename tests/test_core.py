"""Independent numerical tests for gai.data.snapshot and gai.engine.solve."""

import math
import numpy as np
import pytest

from gai.data import snapshot
from gai.engine import solve


CLASSES = ["Equity", "Government", "Credit", "Gold", "Commodities", "REITs", "Cash"]
IDS = ["US", "CN", "GB", "EU", "JP", "DM", "EM", "UST", "GOV", "IG", "GOLD", "CMD", "REIT", "CASH"]


def base_p(**kw):
    p = {"country": "US", "capital": 100000, "target": 0.08, "risk": "Moderate",
         "classes": list(CLASSES[:-1]), "exclude": [], "mode": "demo", "ai": False}
    p.update(kw)
    return p


@pytest.fixture(scope="module")
def s():
    return snapshot("US", "demo")


@pytest.fixture(scope="module")
def z(s):
    return solve(base_p(), s)


def test_contract_shapes(z, s):
    assert list(z["meta"].keys()) == [k for k in s if k!="returns"]
    assert "returns" not in z["meta"]
    r = z["result"]
    for k in ["weights", "amounts", "rc"]:
        assert len(r[k]) == 14
    assert len(r["nav"]) == len(s["dates"]) + 1
    assert len(r["draw"]) == len(r["nav"])
    assert len(z["corr"]) == 14 and all(len(row) == 14 for row in z["corr"])
    assert len(z["recent"]) == 14


def test_cash_excess_sharpe(z, s):
    r = z["result"]
    R = np.array(s["returns"])
    w = np.array(r["weights"])
    cash = R[:, 13]
    excess = R - cash[:, None]
    port = excess @ w
    mu = port.mean() * 12
    sd = port.std(ddof=1) * math.sqrt(12)
    got = r["sharpe"]
    if sd < 1e-12:
        assert got is None
    else:
        assert abs(got - mu / sd) < 1e-6


def test_nav_and_drawdown(z, s):
    r = z["result"]
    w = np.array(r["weights"])
    R = np.array(s["returns"])
    port = R @ w
    nav = np.concatenate([[1.0], np.cumprod(1 + port)])
    assert np.allclose(r["nav"], nav, atol=1e-9)
    peak = np.maximum.accumulate(nav)
    draw = nav / peak - 1
    assert np.allclose(r["draw"], np.minimum(draw, 0), atol=1e-9)
    assert abs(r["dd"] - draw.min()) < 1e-9


def test_ledoit_wolf_vol(z, s):
    R = np.array(s["returns"])
    T, N = R.shape
    X = R - R.mean(axis=0)
    S = (X.T @ X) / T
    target = np.eye(N)*np.trace(S)/N
    delta = np.sum((S-target)**2)
    beta = np.sum(((X**2).T@(X**2))/T-S**2)/T
    shrink = min(1,beta/delta)
    shrunk = (1-shrink)*S + shrink*target
    w = np.array(z["result"]["weights"])
    vol = math.sqrt(max(w @ shrunk @ w, 0)) * math.sqrt(12)
    assert abs(z["result"]["vol"] - vol) < 1e-6


def test_rc_sums_to_one(z):
    rc = np.array(z["result"]["rc"])
    assert abs(rc.sum() - 1.0) < 1e-6 or np.allclose(rc, 0)
    assert np.all(np.isfinite(rc))


def test_amounts_and_capital(z):
    r = z["result"]
    cap = z["p"]["capital"]
    assert abs(sum(r["amounts"]) - cap) < 1e-2
    assert abs(sum(r["weights"]) - 1.0) < 1e-9
    assert np.allclose(np.array(r["amounts"]), np.array(r["weights"]) * cap, atol=.01,rtol=0)


def test_diversification_ratio(z, s):
    r = z["result"]
    R = np.array(s["returns"])
    from sklearn.covariance import LedoitWolf
    sigma = np.sqrt(np.diag(LedoitWolf().fit(R).covariance_)*12)
    w = np.array(r["weights"])
    dr = (w @ sigma) / r["vol"] if r["vol"] > 0 else None
    if dr is None:
        assert r["dr"] is None
    else:
        assert abs(r["dr"] - dr) < 1e-6


def test_benchmark_and_peers(z):
    for key in ["peers", "benchmark"]:
        assert isinstance(z[key], (list, dict))
    assert isinstance(z["benchmark"], dict)
    assert len(z["benchmark"]["weights"]) == 14


def test_exclusion_forces_zero(s):
    p = base_p(exclude=["US", "CN"])
    z = solve(p, s)
    w = z["result"]["weights"]
    assert w[0] == 0 and w[1] == 0
    # Non-equity still allowed
    assert sum(w[7:]) > 0


def test_target_invariance(s):
    z1 = solve(base_p(target=0.05), s)
    z2 = solve(base_p(target=0.10), s)
    assert np.allclose(z1["result"]["weights"], z2["result"]["weights"], atol=1e-9)


def test_infeasible_equity_only():
    s = snapshot("US", "demo")
    p = base_p(classes=["Equity"])
    with pytest.raises(ValueError):
        solve(p, s)


def test_frontier_monotonic(z):
    f = z["frontier"]
    assert len(f) > 0
    vols = [pt["vol"] for pt in f]
    rets = [pt["ret"] for pt in f]
    assert all(rets[i] <= rets[i + 1] + 1e-9 for i in range(len(rets) - 1))
    assert all(vols[i] <= vols[i + 1] + 1e-6 for i in range(len(vols) - 1))
    assert z["maxReturn"] >= max(rets) - 1e-9


@pytest.mark.parametrize("country", ["US", "CN", "GB"])
def test_country_snapshot(country):
    s = snapshot(country, "demo")
    assert s["currency"]
    assert "returns" in s
    assert len(s["returns"]) == len(s["dates"])
    assert all(len(row) == 14 for row in s["returns"])
