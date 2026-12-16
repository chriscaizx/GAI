import json
from datetime import datetime, timezone

import pytest

from gai.public_market import PublicMarket, _fetch


@pytest.fixture
def fake_providers(monkeypatch):
    calls = []

    def fake_fetch(url, *args, **kwargs):
        calls.append(url)
        if "ecb" in url.lower():
            return (b'<Cube><Cube time="2026-06-12">'
                    b'<Cube currency="USD" rate="1.12"/>'
                    b'<Cube currency="GBP" rate="0.85"/>'
                    b'<Cube currency="CNY" rate="7.8"/>'
                    b'<Cube currency="JPY" rate="160"/>'
                    b'<Cube currency="CHF" rate="0.95"/>'
                    b'</Cube><Cube time="2026-06-05">'
                    b'<Cube currency="USD" rate="1"/>'
                    b'<Cube currency="GBP" rate="0.8"/>'
                    b'<Cube currency="CNY" rate="7.5"/>'
                    b'<Cube currency="JPY" rate="150"/>'
                    b'<Cube currency="CHF" rate="0.9"/>'
                    b'</Cube></Cube>')
        if "/2026/" in url:
            return (b"Date,3 Mo,2 Yr,10 Yr,30 Yr\n"
                    b"06/12/2026,4.2,4.0,4.2,4.2\n"
                    b"06/05/2026,4.0,3.8,4.0,4.0\n")
        if "/2025/" in url:
            return b"Date,3 Mo,2 Yr,10 Yr,30 Yr\n"
        return b""

    monkeypatch.setattr("gai.public_market._fetch", fake_fetch)
    monkeypatch.setattr(
        "gai.public_market._utc_now",
        lambda: datetime(2026, 6, 14, 12, tzinfo=timezone.utc),
    )
    return calls


def test_public_market_changes(tmp_path, fake_providers):
    pm = PublicMarket(tmp_path / "cache.json")
    data = pm.get(force=False)
    assert data and "instruments" in data
    items = data["instruments"]

    # Currency: USD per euro +12%
    usd = next(i for i in items if "USD" in json.dumps(i) and "EUR" in json.dumps(i).upper())
    assert usd['changes']['1W']==pytest.approx(.12)
    assert usd['starts']['1W']=='2026-06-05'
    y10=next(i for i in items if '10 Yr' in i['name'])
    assert y10['changes']['1W']==pytest.approx(20)
    assert y10['status']==usd['status']=='Latest Available'
    assert all(i['changes']['1Y'] is None for i in items)

def test_cache_and_partial_failure(tmp_path, monkeypatch, fake_providers):
    pm = PublicMarket(tmp_path / "cache.json")
    pm.get(force=False)
    n1 = len(fake_providers)
    pm.get(force=False)
    assert len(fake_providers) == n1

    # advance 5 hours, one provider fails
    monkeypatch.setattr(
        "gai.public_market._utc_now",
        lambda: datetime(2026, 6, 14, 17, tzinfo=timezone.utc),
    )
    from gai import public_market
    orig = public_market._fetch
    state = {"failed": False}

    def flaky(url, *a, **kw):
        if "/2026/" in url and not state["failed"]:
            state["failed"] = True
            raise RuntimeError("provider down")
        return orig(url, *a, **kw)

    monkeypatch.setattr("gai.public_market._fetch", flaky)
    data = pm.get(force=False)
    items = data["instruments"]
    assert all(i['status']=='Stale' and i['price'] is not None for i in items if i['basis']=='Yield')
    assert items[0]['status']=='Latest Available' and data['warning']
