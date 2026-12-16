from __future__ import annotations

import csv
import io
import json
import math
import os
import threading
import time
import requests
from gai.fx import _shift_months, _stale
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from gai.fx import format_fx, parse_ecb

_ECB_URL = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.xml"
_TREASURY_URL = (
    "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/"
    "daily-treasury-rates.csv/{year}/all?type=daily_treasury_yield_curve"
    "&field_tdr_date_value={year}&page&_format=csv"
)
_TREASURY_TENORS = {
    "3 Mo": "3 Mo",
    "2 Yr": "2 Yr",
    "10 Yr": "10 Yr",
    "30 Yr": "30 Yr",
}
_CHANGE_OFFSETS = (("1W", 7), ("1M", 30), ("6M", 182), ("1Y", 365))
_TOLERANCE_DAYS = 5
_TTL = 4 * 3600
_FORCE_COOLDOWN = 60

_EMPTY = {"label": "Public Market", "warning": None, "instruments": []}


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _parse_date(s: str) -> date | None:
    s = (s or "").strip()
    for fmt in ("%m/%d/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


def _finite(v: Any) -> float | None:
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def _fetch(url: str, timeout: int = 30) -> bytes:
    r=requests.get(url,timeout=12)
    r.raise_for_status()
    return r.content


class PublicMarket:
    def __init__(self, path: Path = Path("runtime/public-market.json")) -> None:
        self.path = Path(path)
        self._lock = threading.Lock()
        self._last_force = 0.0
        self._cache: dict[str, Any] | None = None

    def _load(self) -> dict[str, Any] | None:
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data,dict) and isinstance(data.get("instruments"),list) else None
        except (OSError, json.JSONDecodeError):
            return None

    def _save(self, data: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(self.path.suffix + ".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, self.path)

    def _previous(self, prev: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        if not prev:
            return out
        for inst in prev.get("instruments") or []:
            if isinstance(inst, dict) and isinstance(inst.get("id"), str):
                out[inst["id"]] = inst
        return out

    def _fetch_fx(self, today: date, now: datetime) -> list[dict[str, Any]]:
        xml = _fetch(_ECB_URL)
        book = parse_ecb(xml, today)
        return format_fx(book, _iso(now), today)

    def _fetch_treasury_year(self, year: int, today: date) -> dict[str, list[tuple[date, dict[str, float]]]]:
        url = _TREASURY_URL.format(year=year)
        raw = _fetch(url).decode("utf-8", errors="replace")
        rows: dict[str, list[tuple[date, dict[str, float]]]] = {t: [] for t in _TREASURY_TENORS}
        seen: dict[str, set[date]] = {t: set() for t in _TREASURY_TENORS}
        reader = csv.DictReader(io.StringIO(raw))
        if not reader.fieldnames:
            return rows
        fields = {k.strip(): k for k in reader.fieldnames if k}
        date_col = fields.get("Date")
        if not date_col:
            return rows
        for row in reader:
            d = _parse_date(row.get(date_col, ""))
            if not d or d > today or d.year!=year:
                continue
            for tenor, col in _TREASURY_TENORS.items():
                src = fields.get(col)
                if not src:
                    continue
                v = _finite(row.get(src))
                if v is None or v <= 0 or v > 25:
                    continue
                if d in seen[tenor]:raise ValueError("duplicate yield")
                seen[tenor].add(d)
                rows[tenor].append((d, {"Yield": v}))
        for tenor in rows:
            rows[tenor].sort(key=lambda x: x[0])
        return rows

    def _merge_treasury(self, today: date, now: datetime) -> list[dict[str, Any]]:
        years = {today.year, today.year - 1}
        merged: dict[str, list[tuple[date, dict[str, float]]]] = {t: [] for t in _TREASURY_TENORS}
        for y in sorted(years):
            part = self._fetch_treasury_year(y, today)
            for t in merged:
                merged[t].extend(part.get(t, []))
        out = []
        stamp = _iso(now)
        for tenor in _TREASURY_TENORS:
            series = sorted({d: v for d, v in merged[tenor]}.items(), key=lambda x: x[0])
            if not series:
                continue
            latest_date, latest_val = series[-1]
            changes = dict.fromkeys(dict(_CHANGE_OFFSETS))
            starts={}
            for label, days in _CHANGE_OFFSETS:
                target = latest_date - timedelta(days=7) if label=="1W" else _shift_months(latest_date,{"1M":1,"6M":6,"1Y":12}[label])
                best = None
                for d, v in series:
                    if d <= target:
                        best = (d, v)
                if best and (target - best[0]).days <= _TOLERANCE_DAYS:
                    diff = (latest_val["Yield"] - best[1]["Yield"]) * 100.0
                    if math.isfinite(diff):
                        changes[label] = round(diff, 4)
                        starts[label]=best[0].isoformat()

            out.append({
                "id": f"ust-{tenor.lower().replace(' ', '-')}",
                "name": f"US Treasury {tenor} Yield",
                "assetClass": "Rate",
                "price": round(latest_val["Yield"], 4),
                "currency": "USD",
                "source": "U.S. Treasury",
                "observation": latest_date.isoformat(),
                "retrieved": stamp,
                "lastSuccessfulUpdate": stamp,
                "basis": "Yield",
                "status": "Stale" if _stale(latest_date,today) else "Latest Available",
                "availability": "Available",
                "changes": changes,
                "starts": starts,
            })
        return out

    def get(self, force: bool = False) -> dict[str, Any]:
        with self._lock:
            now = _utc_now()
            now_ts = now.timestamp()
            cached = self._cache or self._load()
            if cached and not force:
                cs = cached.get("_cached_at", 0)
                if isinstance(cs, (int, float)) and 0 <= now_ts - cs < _TTL:
                    result = {k: v for k, v in cached.items() if not k.startswith("_")}
                    return result
            if force and now_ts - self._last_force < _FORCE_COOLDOWN:
                if cached:
                    return {k: v for k, v in cached.items() if not k.startswith("_")}
                return dict(_EMPTY)
            self._last_force = now_ts

            prev_map = self._previous(cached)

            warning=[]
            today=now.date()
            fresh={}
            with ThreadPoolExecutor(2) as pool:
                tasks=[pool.submit(f,today,now) for f in (self._fetch_fx,self._merge_treasury)]
                for job in tasks:
                    try:
                        fresh.update({r['id']:r for r in job.result() if r['price'] is not None})
                    except Exception as exc:
                        warning.append('Refresh failed · '+type(exc).__name__)
            template=format_fx({},None,today)
            for tenor in _TREASURY_TENORS:
                template.append(dict(id='ust-'+tenor.lower().replace(' ','-'),name='US Treasury '+tenor+' Yield',
                    source='U.S. Treasury',basis='Yield',assetClass='Rate',currency='USD'))
            rows=[]
            for default in template:
                key=default['id']
                old=prev_map.get(key)
                item=fresh.get(key)
                if old and old.get('price') is not None and (not item or old['observation']>item['observation']):
                    item=dict(old,status='Stale')
                    warning.append(key+' · last valid observation retained')
                if not item:
                    warning.append(key+' unavailable')
                    item=missing(default)
                rows.append(item)
            from gai.registry import IDS,NAMES,CLASS
            rows.extend(missing(dict(id=k,name=n,assetClass=c,source='No public feed',currency=None,basis='Unavailable')) for k,n,c in zip(IDS,NAMES,CLASS))
            payload=dict(instruments=rows,label='Official FX & US yields · changes calculated by GAI. Portfolio proxies without distribution rights are unavailable.',
                         warning=' · '.join(warning),_cached_at=now_ts)
            self._cache=payload
            try:self._save(payload)
            except OSError:payload['warning']+=' · Disk cache unavailable'
            return {k:v for k,v in payload.items() if not k.startswith('_')}

def missing(item):
    return dict(item,price=None,status='Unavailable',availability='Unavailable',observation=None,
                retrieved=None,lastSuccessfulUpdate=None,changes=dict.fromkeys(dict(_CHANGE_OFFSETS)))

public_market=PublicMarket()

def schedule():
    def loop():
        while True:
            try:public_market.get()
            except Exception:pass
            time.sleep(900)
    threading.Thread(target=loop,daemon=True).start()
