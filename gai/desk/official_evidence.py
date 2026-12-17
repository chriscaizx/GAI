"""First-party, narrowly allowlisted observations for live research."""
from dataclasses import dataclass
from datetime import datetime, timezone
from threading import Lock
from time import monotonic

import requests

from .reviewed_evidence import valid_metadata
from .official_parsers import bls_points, treasury_points

TREASURY = 'https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/{year}/all?type=daily_treasury_yield_curve&field_tdr_date_value={year}&page&_format=csv'
TREASURY_REAL = TREASURY.replace('daily_treasury_yield_curve', 'daily_treasury_real_yield_curve')
BLS = 'https://api.bls.gov/publicAPI/v2/timeseries/data/'
TREASURY_TERMS = 'https://home.treasury.gov/subfooter/site-policies-and-notices'
BLS_TERMS = 'https://www.bls.gov/opub/copyright-information.htm'

@dataclass(frozen=True)
class EvidencePermission:
    provider: str
    owner: str
    series: str
    source_url: str
    rights_url: str
    license_version: str
    name: str
    unit: str
    frequency: str
    cache: bool
    local_compute: bool
    external_model: bool
    public_display: bool


def _treasury(series, name):
    return EvidencePermission('Treasury', 'U.S. Treasury', series, TREASURY,
                              TREASURY_TERMS, 'treasury-official-v1', name, '%', 'daily',
                              True, True, True, False)


def _bls(series, name, unit):
    return EvidencePermission('BLS', 'U.S. Bureau of Labor Statistics', series, BLS,
                              BLS_TERMS, 'bls-public-domain-v1', name, unit, 'monthly',
                              True, True, True, False)


REGISTRY = {
    'DFII10': EvidencePermission('TreasuryReal','U.S. Treasury','10 YR',TREASURY_REAL,
        TREASURY_TERMS,'treasury-real-official-v1','US 10-year real par yield from TIPS', '%', 'daily',
        True, True, True, False),
    'PAYEMS': _bls('CES0000000001', 'US seasonally adjusted nonfarm payroll employment', 'thousands'),
    'CPILFESL': _bls('CUSR0000SA0L1E', 'US CPI less food and energy, seasonally adjusted', 'index'),
    'DGS3MO': _treasury('3 Mo', 'US Treasury three-month par yield'),
    'DGS2': _treasury('2 Yr', 'US Treasury two-year par yield'),
    'DGS5': _treasury('5 Yr', 'US Treasury five-year par yield'),
    'DGS10': _treasury('10 Yr', 'US Treasury ten-year par yield'),
    'CPIAUCSL': _bls('CUSR0000SA0', 'US seasonally adjusted CPI', 'index'),
    'UNRATE': _bls('LNS14000000', 'US seasonally adjusted unemployment rate', '%'),
}
CAT = {key:(spec.name,spec.unit,spec.frequency) for key,spec in REGISTRY.items()}
_cache = {}
_lock = Lock()


def allowed_for_model(row):
    if row.get('provenance') == 'MANUAL_VERIFIED':
        return valid_metadata(row)
    spec = REGISTRY.get(row.get('id'))
    if spec is None or not spec.external_model:
        return False
    if spec.provider.startswith('Treasury'):
        year = str(row.get('date',''))[:4]
        if not year.isascii() or len(year)!=4 or not year.isdigit():
            return False
        expected_url=spec.source_url.format(year=year)
    else:
        expected_url=spec.source_url
    return all(row.get(k)==v for k,v in {
        'source':spec.provider, 'originalOwner':spec.owner, 'originalSeries':spec.series,
        'licenseVersion':spec.license_version, 'rightsUrl':spec.rights_url,
        'unit':spec.unit, 'frequency':spec.frequency, 'url':expected_url,
    }.items())


def _download(provider, stamp):
    if provider in ('Treasury','TreasuryReal'):
        template=TREASURY if provider=='Treasury' else TREASURY_REAL
        url=template.format(year=stamp.year)
        response = requests.get(url, timeout=12)
        response.raise_for_status()
        return url, response.text
    payload = {'seriesid':[s.series for s in REGISTRY.values() if s.provider=='BLS'],
               'startyear':str(stamp.year-1), 'endyear':str(stamp.year)}
    response = requests.post(BLS, json=payload, timeout=12)
    response.raise_for_status()
    return BLS, response.json()


def _cached_download(provider, now):
    key = (provider, now.year)
    with _lock:
        cached = _cache.get(key)
        if cached and monotonic()-cached[0] < 3600:
            return cached[1:]
        url, payload = _download(provider, now)
        retrieved = datetime.now(timezone.utc)
        _cache[key] = (monotonic(), url, payload, retrieved)
        return url, payload, retrieved


def collect_official(keys):
    now = datetime.now(timezone.utc)
    selected = list(dict.fromkeys(keys))
    if set(selected) - REGISTRY.keys():
        raise ValueError('Unknown official observation')
    batches = {}
    output = []
    for key in selected:
        spec = REGISTRY[key]
        row = {'id': key, 'indicator': spec.name, 'unit': spec.unit, 'frequency': spec.frequency,
               'source': spec.provider, 'originalOwner': spec.owner, 'originalSeries': spec.series,
               'licenseVersion': spec.license_version, 'rightsUrl': spec.rights_url,
               'permission': 'public research', 'status': 'unavailable'}
        try:
            if spec.provider not in batches:
                try:
                    batches[spec.provider] = _cached_download(spec.provider, now)
                except (requests.RequestException, ValueError):
                    batches[spec.provider] = None
            batch = batches[spec.provider]
            if batch:
                url, payload, retrieved = batch
                points = (treasury_points(payload,spec.series) if spec.provider.startswith('Treasury')
                          else bls_points(payload,spec.series))
                points = [(d,v) for d,v in points if d<=retrieved.date()]
                gap = 20 if spec.frequency=='daily' else 1
                freshness = 16 if spec.frequency=='daily' else 85
                if len(points)>gap and (retrieved.date()-points[-1][0]).days<=freshness:
                    (d,v),(p,w)=points[-1],points[-gap-1]
                    row.update(status='observed', date=d.isoformat(), value=v, previousDate=p.isoformat(),
                               previous=w, retrieved=retrieved.strftime('%Y-%m-%dT%H:%M:%SZ'),
                               url=url, releaseDate=None, historyStart=points[0][0].isoformat())
        except (ValueError, KeyError, TypeError):
            pass
        output.append(row)
    return output
