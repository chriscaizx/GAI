import math

import pandas as pd
import pytest

from gai.providers import IFind


class _MockResponse:
    def __init__(self, status_code=200, payload=None):
        self.status_code = status_code
        self._payload = payload if payload is not None else {}

    def json(self):
        return self._payload


class _StubSession:
    def __init__(self):
        self.calls = []
        self._responses = []

    def queue(self, response):
        self._responses.append(response)

    def request(self, method, url, **kwargs):
        self.calls.append({"method": method, "url": url, "kwargs": kwargs})
        if not self._responses:
            raise AssertionError(f"Unexpected request to {url} with no queued response")
        return self._responses.pop(0)


def _auth_payload(token="fake-token"):
    return {"errorcode": 0, "data": {"access_token": token}}


def _history_payload(closes=(2,), codes=("X",), dates=("2025-01-02",)):
    tables = []
    for code, close in zip(codes, closes):
        tables.append(
            {
                "thscode": code,
                "time": list(dates),
                "table": {"close": list(close) if isinstance(close, (list, tuple)) else [close]},
            }
        )
    return {"errorcode": 0, "tables": tables}


def _make_provider(session):
    return IFind(refresh_token="fixture", session=session)


def _queue_auth(session, token="fake-token"):
    session.queue(_MockResponse(200, _auth_payload(token)))


def _queue_history(session, payload):
    session.queue(_MockResponse(200, payload))


def test_auth_url_hits_get_access_token_and_parses_token():
    session = _StubSession()
    _queue_auth(session, "abc")
    _queue_history(session, _history_payload())

    provider = _make_provider(session)
    df = provider.history(["X"], "2025-01-02", "2025-01-02")

    assert isinstance(df, pd.DataFrame)
    assert any("get_access_token" in call["url"] for call in session.calls)


def test_history_returns_dataframe_with_expected_values():
    session = _StubSession()
    _queue_auth(session)
    _queue_history(session, _history_payload(closes=(2,)))

    df = _make_provider(session).history(["X"], "2025-01-02", "2025-01-02", adjust=True)

    assert isinstance(df, pd.DataFrame)
    assert list(df["X"]) == [2]
    assert list(df.columns)==["X"]


def test_history_returns_copy_isolated_from_cache():
    session = _StubSession()
    _queue_auth(session)
    _queue_history(session, _history_payload(closes=(2,)))

    provider = _make_provider(session)
    df1 = provider.history(["X"], "2025-01-02", "2025-01-02", adjust=True)
    df1["X"] = 999

    # Second call should be served from cache; mutate first copy and verify isolation
    df2 = provider.history(["X"], "2025-01-02", "2025-01-02", adjust=True)

    assert list(df2["X"]) == [2]
    # Only one history request should have been issued (cache hit on second)
    history_calls = [c for c in session.calls if "get_access_token" not in c["url"]]
    assert len(history_calls) == 1


@pytest.mark.parametrize("bad_close", [float("nan"), float("inf"), float("-inf")])
def test_history_invalid_or_nonfinite_closes(bad_close):
    session = _StubSession()
    _queue_auth(session)
    payload = _history_payload(closes=([bad_close],))

    _queue_history(session,payload)
    with pytest.raises((ValueError, RuntimeError, TypeError)):
        _make_provider(session).history(["X"], "2025-01-02", "2025-01-02", adjust=True)


def test_quota_errorcode_4318_raises_runtime_error():
    session = _StubSession()
    _queue_auth(session)
    _queue_history(session, {"errorcode": -4318, "errmsg": "quota exceeded"})

    with pytest.raises(RuntimeError):
        _make_provider(session).history(["X"], "2025-01-02", "2025-01-02", adjust=True)


def test_http_401_triggers_retry_with_new_token():
    session = _StubSession()
    _queue_auth(session, "first-token")
    session.queue(_MockResponse(401, {}))  # history returns 401
    _queue_auth(session, "second-token")
    _queue_history(session, _history_payload(closes=(5,)))

    df = _make_provider(session).history(["X"], "2025-01-02", "2025-01-02", adjust=True)

    assert isinstance(df, pd.DataFrame)
    auth_calls = [c for c in session.calls if "get_access_token" in c["url"]]
    assert len(auth_calls) >= 2
    assert list(df["X"]) == [5]


def test_data_business_error_does_not_leak_errmsg():
    session = _StubSession()
    _queue_auth(session)
    _queue_history(
        session,
        {"errorcode": -4001, "errmsg": "secret-internal-detail-XYZ"},
    )

    with pytest.raises(RuntimeError) as exc_info:
        _make_provider(session).history(["X"], "2025-01-02", "2025-01-02", adjust=True)

    assert "secret-internal-detail-XYZ" not in str(exc_info.value)
