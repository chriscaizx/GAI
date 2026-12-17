"""gai.providers - standalone data providers.

IFind class with .history(), .latest(), .edb(), .fx() plus helpers for ECB
official ECB daily FX (EXR) and World Bank annual CPI inflation.

Design notes
------------
* Trustless standalone: only stdlib + requests + pandas.
* Session: trust_env=False, no redirects, timeouts, no logging of secrets.
* Auth: memory token via POST get_access_token with refresh_token header.
  Token TTL 1 hour.  Bounded auth retry only on HTTP 401/403; error -4318
  means quota exhausted -> stop category, return None, never print errmsg.
* iFinD response shape:
    tables=[{"thscode":"X","time":["YYYY-MM-DD"],"table":{"close":[123]}}]
  latest: table.latest is a list.  EDB: raw tables list only.
* Budget: 50k cells/request (dates*codes).  Per-request throttle.
* history(codes,start,end,adjust=False,monthly=False) -> pandas DataFrame
  with DatetimeIndex and one column per code; preserves each observed (code,date)
  without imputing missing dates.
* convert()  : monthly native prices to base via ECB FX per EUR.
* ECB URL   : /service/data/EXR/D.{CODE}.EUR.SP00.A  (CODE=USD,GBP,CNY,JPY)
* asof      : FX date <= requested date, max age 5 days, else reject.
* wb_inflation(country) -> dict(year,value) | None  (annual, FP.CPI.TOTL.ZG)
* WB base query uses '?' not '&' to start the query string.
"""

from __future__ import annotations

import csv
import io
import json
import threading
import time
from datetime import date, datetime, timedelta
from typing import Sequence

import pandas as pd
import requests

# --------------------------------------------------------------------------
# constants
# --------------------------------------------------------------------------
_IFIND_BASE = "https://quantapi.51ifind.com/api/v1"
_TOKEN_ENDPOINT = _IFIND_BASE + "/get_access_token"
_HISTORY_ENDPOINT = _IFIND_BASE + "/history_data"
_REALTIME_ENDPOINT = _IFIND_BASE + "/real_time_quotation"
_EDB_ENDPOINT = _IFIND_BASE + "/edb_service"
_BASIC_ENDPOINT = _IFIND_BASE + "/basic_data_service"

_ECB_BASE = "https://data-api.ecb.europa.eu/service/data/EXR"
_ECB_SERIES = "D.{code}.EUR.SP00.A"

_WB_BASE = "https://api.worldbank.org/v2/country/{c}/indicator/FP.CPI.TOTL.ZG"
_WB_FORMAT = "?format=json&per_page=200"

_MAX_CELLS = 50_000
_DEFAULT_TIMEOUT = 20
_THROTTLE_MIN_GAP = 0.20  # seconds between provider calls
_FX_MAX_AGE = 5  # days
_TOKEN_TTL = 3600  # seconds

_QUOTA_CODE = -4318


def _iso(d) -> str:
    if isinstance(d, str):
        return d
    if isinstance(d, (datetime, date)):
        return d.strftime("%Y-%m-%d")
    raise ValueError(f"bad date: {d!r}")


def _days(start: str, end: str) -> int:
    return (datetime.strptime(end, "%Y-%m-%d") - datetime.strptime(start, "%Y-%m-%d")).days + 1


class _QuotaExhausted(Exception):
    """Internal: iFinD reported -4318. Stop category, no errmsg printed."""


# --------------------------------------------------------------------------
# base session
# --------------------------------------------------------------------------
class _Session:
    """Thread-safe requests.Session with throttle and no redirects."""

    def __init__(self) -> None:
        self._s = requests.Session()
        self._s.trust_env = False
        self._s.max_redirects = 0
        self._lock = threading.Lock()
        self._last = 0.0

    def request(self, method: str, url: str, **kw) -> requests.Response:
        kw.setdefault("timeout", _DEFAULT_TIMEOUT)
        kw.setdefault("allow_redirects", False)
        with self._lock:
            wait = _THROTTLE_MIN_GAP - (time.monotonic() - self._last)
            if wait > 0:
                time.sleep(wait)
            self._last = time.monotonic()
        return self._s.request(method, url, **kw)

    def close(self) -> None:
        try:
            self._s.close()
        except Exception:
            pass


# --------------------------------------------------------------------------
# IFind
# --------------------------------------------------------------------------
class IFind:
    """Reusable iFind / iFinD client with caching and auth retry."""

    def __init__(self, refresh_token: str | None = None, session: _Session | None = None) -> None:
        import os
        self._refresh = refresh_token or os.environ.get("IFIND_REFRESH_TOKEN")
        if not self._refresh:
            raise ValueError("IFIND_REFRESH_TOKEN is required")
        self._http = session or _Session()
        self._token: str | None = None
        self._token_expiry: float = 0.0
        self._token_lock = threading.Lock()
        self._cache: dict[tuple, object] = {}
        self._cache_lock = threading.Lock()

    # ---- auth ----
    def _login(self) -> str:
        resp = self._http.request(
            "POST",
            _TOKEN_ENDPOINT,
            headers={"refresh_token": self._refresh, "Content-Type": "application/json"},
            json={},
        )
        if resp.status_code in (401, 403):
            raise RuntimeError("iFind auth rejected")
        if resp.status_code != 200:
            raise RuntimeError(f"iFind auth HTTP {resp.status_code}")
        try:
            body = resp.json()
        except Exception as exc:  # pragma: no cover
            raise RuntimeError("iFind auth non-JSON") from exc
        code = int(body.get("errorcode", -1))
        if code == _QUOTA_CODE:
            raise _QuotaExhausted()
        if code != 0:
            raise RuntimeError("iFind auth failed")
        tok = (body.get("data") or {}).get("access_token")
        if not tok:
            raise RuntimeError("iFind auth missing token")
        return tok

    def _token_get(self) -> str:
        with self._token_lock:
            now = time.monotonic()
            if self._token is None or now >= self._token_expiry:
                self._token = self._login()
                self._token_expiry = now + _TOKEN_TTL
            return self._token

    def _invalidate(self) -> None:
        with self._token_lock:
            self._token = None
            self._token_expiry = 0.0

    def _post(self, url: str, payload: dict) -> dict:
        """POST JSON with bounded auth retry on 401/403.

        Raises _QuotaExhausted on -4318 (caller decides whether to swallow).
        """
        if url not in (_HISTORY_ENDPOINT,_REALTIME_ENDPOINT,_EDB_ENDPOINT,_BASIC_ENDPOINT):
            raise ValueError("Endpoint is outside iFinD allowlist")
        attempts = 0
        while True:
            tok = self._token_get()
            resp = self._http.request(
                "POST",
                url,
                headers={
                    "access_token": tok,
                    "Content-Type": "application/json;charset=utf-8",
                    "Accept": "application/json",
                },
                data=json.dumps(payload, separators=(",", ":")),
            )
            if resp.status_code in (401, 403):
                attempts += 1
                self._invalidate()
                if attempts > 1:
                    raise RuntimeError(f"iFind auth retry exhausted ({resp.status_code})")
                continue
            if resp.status_code != 200:
                raise RuntimeError(f"iFind HTTP {resp.status_code}")
            try:
                body = resp.json()
            except Exception as exc:
                raise RuntimeError("iFind non-JSON response") from exc
            code = int(body.get("errorcode", -1))
            if code == _QUOTA_CODE:
                raise _QuotaExhausted()
            if code != 0:
                # never surface errmsg
                raise RuntimeError(f"iFind error code {code}")
            return body

    # ---- cache ----
    def _cache_get(self, key):
        with self._cache_lock:
            return self._cache.get(key)

    def _cache_set(self, key, val):
        with self._cache_lock:
            self._cache[key] = val

    # ---- public API ----
    def history(
        self,
        codes: Sequence[str],
        start: str,
        end: str,
        adjust: bool = False,
        monthly: bool = False,
    ) -> pd.DataFrame:
        codes = [str(c) for c in codes]
        if not codes:
            raise ValueError("codes empty")
        if len(set(codes)) != len(codes):
            raise ValueError("codes contain duplicates")
        start, end = _iso(start), _iso(end)
        cells = len(codes) * _days(start, end)
        if cells > _MAX_CELLS:
            raise ValueError(f"budget exceeded: {cells} cells > {_MAX_CELLS}")
        key = ("hist", tuple(codes), start, end, bool(adjust), bool(monthly))
        cached = self._cache_get(key)
        if isinstance(cached, pd.DataFrame):
            return cached.copy()

        para: dict[str, str] = {"Fill":"Omit"}
        if adjust:
            para["CPS"] = "2"
        # SampleInterval may still return daily rows. Select the actual last observation locally.
        payload = {
            "reqBody": {
                "codes": ",".join(codes),
                "indicators": "close",
                "startdate": start,
                "enddate": end,
                "functionpara": para,
            }
        }
        try:
            body = self._post(_HISTORY_ENDPOINT, payload)
        except _QuotaExhausted:
            raise RuntimeError("Quota exhausted (-4318)") from None
        tables = body.get("tables") or []
        idx: dict[str, dict[str, float]] = {}
        for t in tables:
            thscode = str(t.get("thscode") or "")
            times = t.get("time") or []
            table = t.get("table") or {}
            closes = table.get("close")
            if closes is None:
                continue
            if thscode not in codes:
                continue
            if len(times) != len(closes):
                raise RuntimeError(f"iFind length mismatch for {thscode}")
            col = idx.setdefault(thscode, {})
            for ts, v in zip(times, closes):
                if v is None:
                    raise RuntimeError(f"iFind null value for {thscode}@{ts}")
                d = str(ts)[:10]
                try:
                    f = float(v)
                except (TypeError, ValueError):
                    raise RuntimeError(f"iFind non-numeric for {thscode}@{ts}")
                if f != f or f in (float("inf"), float("-inf")):
                    raise RuntimeError(f"iFind non-finite for {thscode}@{ts}")
                if f <= 0:
                    raise RuntimeError(f"iFind non-positive for {thscode}@{ts}")
                if d in col:
                    # duplicate date for same code
                    raise RuntimeError(f"iFind duplicate {thscode}@{d}")
                col[d] = f

        missing = [c for c in codes if c not in idx or not idx[c]]
        if missing:
            raise RuntimeError(f"iFind missing codes: {', '.join(missing)}")

        all_dates = sorted({d for c in codes for d in idx[c]})
        if not all_dates:
            raise RuntimeError("iFind empty history")
        # Preserve each exchange calendar. No zero fill.
        ts_index = pd.to_datetime(all_dates)
        if ts_index.has_duplicates:
            raise RuntimeError("iFind duplicate dates in index")
        df = pd.DataFrame(index=ts_index, columns=codes, dtype=float)
        for c in codes:
            for d, v in idx[c].items():
                df.at[pd.Timestamp(d), c] = v
        df.index.name = "date"
        df = df.sort_index()
        if monthly:
            df = df.groupby(df.index.to_period("M")).tail(1)
        self._cache_set(key, df.copy())
        return df

    def latest(self, codes: Sequence[str]) -> pd.DataFrame:
        codes = [str(c) for c in codes]
        if not codes:
            raise ValueError("codes empty")
        if len(set(codes)) != len(codes):
            raise ValueError("codes contain duplicates")
        key = ("latest", tuple(codes))
        cached = self._cache_get(key)
        if isinstance(cached, pd.DataFrame):
            return cached.copy()
        payload = {"codes": ",".join(codes), "indicators": "latest"}
        try:
            body = self._post(_REALTIME_ENDPOINT, payload)
        except _QuotaExhausted:
            raise RuntimeError("Quota exhausted (-4318)") from None
        tables = body.get("tables") or []
        out: dict[str, float] = {}
        for t in tables:
            thscode = str(t.get("thscode") or "")
            if thscode not in codes:
                continue
            table = t.get("table") or {}
            # latest must request latest and parse table.latest
            vals = table.get("latest")
            if isinstance(vals, list):
                if not vals:
                    continue
                try:
                    v = float(vals[0])
                except (TypeError, ValueError):
                    raise RuntimeError(f"iFind bad latest for {thscode}")
            else:
                if vals is None:
                    continue
                try:
                    v = float(vals)
                except (TypeError, ValueError):
                    raise RuntimeError(f"iFind bad latest for {thscode}")
            if v != v or v in (float("inf"), float("-inf")):
                raise RuntimeError(f"iFind non-finite latest {thscode}")
            if v <= 0:
                raise RuntimeError(f"iFind non-positive latest {thscode}")
            if thscode in out:
                raise RuntimeError(f"iFind duplicate latest {thscode}")
            out[thscode] = v
        missing = [c for c in codes if c not in out]
        if missing:
            raise RuntimeError(f"iFind missing latest: {', '.join(missing)}")
        df = pd.DataFrame(
            {"close": [out[c] for c in codes]},
            index=pd.Index(codes, name="code"),
        )
        # do not persist latest
        return df

    def pe_snapshot(self, code: str, trade_date: str) -> float | None:
        """Retrieve one local A-share PE observation using verified TD, LT parameters."""
        import math, re
        if not re.fullmatch(r"[0-9]{6}\.(SH|SZ)", code):
            raise ValueError("Requires one mainland A-share code")
        if date.fromisoformat(trade_date).isoformat() != trade_date or date.fromisoformat(trade_date) > date.today():
            raise ValueError("Invalid trading date")
        field = "ths_pe_stock"
        payload = {"codes": code, "indipara": [{"indicator": field, "indiparams": [trade_date, "2"]}]}
        data = self._post(_BASIC_ENDPOINT, payload)
        rows = [row.get("table", {}).get(field) for row in data.get("tables", [])
                if row.get("thscode") == code]
        if len(rows) != 1 or not isinstance(rows[0], list) or len(rows[0]) != 1:
            return None
        value = rows[0][0]
        if type(value) in (int, float) and math.isfinite(value):
            return float(value)
        return None

    def edb(self, ids: Sequence[str], start: str, end: str):
        ids = [str(i) for i in ids]
        if not ids:
            raise ValueError("ids empty")
        if len(set(ids)) != len(ids):
            raise ValueError("ids contain duplicates")
        start, end = _iso(start), _iso(end)
        cells = len(ids) * _days(start, end)
        if cells > _MAX_CELLS:
            raise ValueError(f"budget exceeded: {cells} cells > {_MAX_CELLS}")
        key = ("edb", tuple(ids), start, end)
        cached = self._cache_get(key)
        if isinstance(cached, list):
            return list(cached)
        payload = {"indicators": ",".join(ids), "startdate": start, "enddate": end}
        try:
            body = self._post(_EDB_ENDPOINT, payload)
        except _QuotaExhausted:
            raise RuntimeError("Quota exhausted (-4318)") from None
        tables = body.get("tables")
        if not isinstance(tables, list):
            raise RuntimeError("EDB missing tables")
        self._cache_set(key, list(tables))
        return tables

    # ---- ECB FX ----
    def fx(self, code: str, start: str, end: str) -> pd.DataFrame:
        """Daily units per EUR of `code` (USD,GBP,CNY,JPY)."""
        code = code.upper()
        start, end = _iso(start), _iso(end)
        key = ("fx", code, start, end)
        cached = self._cache_get(key)
        if isinstance(cached, pd.DataFrame):
            return cached.copy()
        series = _ECB_SERIES.format(code=code)
        url = f"{_ECB_BASE}/{series}?startPeriod={start}&endPeriod={end}&format=csvdata"
        resp = self._http.request("GET", url, headers={"Accept": "text/csv"})
        if resp.status_code != 200:
            raise RuntimeError(f"ECB HTTP {resp.status_code}")
        text = resp.text
        if not text.strip():
            raise RuntimeError("ECB empty response")
        reader = csv.DictReader(io.StringIO(text))
        rows: dict[str, float] = {}
        for row in reader:
            d = row.get("TIME_PERIOD")
            v = row.get("OBS_VALUE")
            if not d or v in (None, ""):
                continue
            try:
                f = float(v)
            except (TypeError, ValueError):
                raise RuntimeError(f"ECB non-numeric {d}")
            if f != f or f in (float("inf"), float("-inf")):
                raise RuntimeError(f"ECB non-finite {d}")
            if f <= 0:
                raise RuntimeError(f"ECB non-positive {d}")
            if d in rows:
                raise RuntimeError(f"ECB duplicate {d}")
            rows[d] = f
        if not rows:
            raise RuntimeError("ECB no observations")
        df = pd.DataFrame({"rate": list(rows.values())}, index=pd.to_datetime(list(rows.keys())))
        df.index.name = "date"
        df = df.sort_index()
        self._cache_set(key, df.copy())
        return df

    def fx_asof(self, code: str, asof: str) -> float:
        """FX rate on or before `asof`, max age 5 days, else reject."""
        asof_d = datetime.strptime(_iso(asof), "%Y-%m-%d").date()
        start = (asof_d - timedelta(days=30)).isoformat()
        end = asof_d.isoformat()
        df = self.fx(code, start, end)
        return _asof_rate(df, asof_d, code.upper(), _FX_MAX_AGE)

    # ---- convert monthly native to base ----
    def convert(self, df: pd.DataFrame, native: str, base: str = "EUR") -> pd.DataFrame:
        """Convert native-currency monthly prices to base currency (per EUR).

        FX is defined per EUR (units of native per EUR).  Price_in_eur = price / fx(native)
        Price_in_base = price_in_eur * fx(base).  When native == base, returns df.
        EUR leg is supported: base="EUR" yields identity for the base factor.
        """
        native, base = native.upper(), base.upper()
        if native == base:
            return df.copy()
        if df.empty:
            return df.copy()
        start = df.index[0].date() - timedelta(days=7)
        end = df.index[-1].date() + timedelta(days=7)
        fx_native = None if native=="EUR" else self.fx(native, start.isoformat(), end.isoformat())
        if base == "EUR":
            fx_base = None
        else:
            fx_base = self.fx(base, start.isoformat(), end.isoformat())
        out = df.copy().astype(float)
        for ts in df.index:
            n_rate = 1. if native=="EUR" else _asof_rate(fx_native, ts.date(), native, _FX_MAX_AGE)
            if fx_base is None:
                b_rate = 1.0
            else:
                b_rate = _asof_rate(fx_base, ts.date(), base, _FX_MAX_AGE)
            out.loc[ts, :] = df.loc[ts, :].astype(float) / n_rate * b_rate
        return out

    # ---- cleanup ----
    def close(self) -> None:
        self._http.close()


def _asof_rate(df: pd.DataFrame, d: date, code: str, max_age: int) -> float:
    eligible = df[df.index.date <= d]
    if eligible.empty:
        raise RuntimeError(f"FX {code} no data <= {d}")
    last_date = eligible.index[-1].date()
    if (d - last_date).days > max_age:
        raise RuntimeError(f"FX {code} stale at {d}")
    return float(eligible["rate"].iloc[-1])


# --------------------------------------------------------------------------
# World Bank inflation
# --------------------------------------------------------------------------
def wb_inflation(country: str, session: _Session | None = None) -> dict | None:
    """Latest annual FP.CPI.TOTL.ZG -> {'year':int,'value':float} or None."""
    http = session
    own = False
    if http is None:
        http = _Session()
        own = True
    try:
        url = _WB_BASE.format(c=country.upper()) + _WB_FORMAT
        resp = http.request("GET", url, headers={"Accept": "application/json"})
        if resp.status_code != 200:
            return None
        try:
            body = resp.json()
        except Exception:
            return None
        if not isinstance(body, list) or len(body) < 2 or not body[1]:
            return None
        best = None
        for row in body[1]:
            v = row.get("value")
            y = row.get("date")
            if v is None or y is None:
                continue
            try:
                v = float(v)
                y = int(y)
            except (TypeError, ValueError):
                continue
            if v != v or v in (float("inf"), float("-inf")):
                continue
            if best is None or y > best["year"]:
                best = {"year": y, "value": v}
        return best
    finally:
        if own:
            http.close()
