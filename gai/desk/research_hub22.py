"""Route first-party research observations and isolate local-only provider data."""
from datetime import datetime, timezone
from html.parser import HTMLParser
from functools import lru_cache
import os
import re
from urllib.parse import urljoin

import requests

from .china22 import parse_nbs_cpi
from .official_evidence import collect_official
from .reviewed_evidence import SERIES, read_reviewed
from .us22 import bea_points, edgar_facts

NBS = "https://www.stats.gov.cn/sj/zxfb/"
BEA = "https://apps.bea.gov/api/data/"
SEC = "https://data.sec.gov/"
NBS_TERMS = "https://www.stats.gov.cn/wzgl/202302/t20230217_1912857.html"
EDGAR_CONCEPTS = {
    "RevenueFromContractWithCustomerExcludingAssessedTax": "USD",
    "NetIncomeLoss": "USD", "OperatingIncomeLoss": "USD",
    "EarningsPerShareDiluted": "USD/shares", "NetCashProvidedByUsedInOperatingActivities": "USD",
    "PaymentsToAcquirePropertyPlantAndEquipment": "USD",
}

BUNDLES = ("DGS3MO", "DGS2", "DGS5", "DGS10", "DFII10", "CPIAUCSL", "CPILFESL", "PAYEMS")


def external_observations(requested):
    keys = list(dict.fromkeys([*requested, *BUNDLES]))
    official = collect_official(key for key in keys if key not in SERIES)
    reviewed = read_reviewed()
    present = {row["id"] for row in reviewed}
    unavailable = [{"id": key, "status": "unavailable"} for key in keys
                   if key in SERIES and key not in present]
    return official + reviewed + unavailable


class ReleaseLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.href = None
        self.body = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.href = dict(attrs).get("href")
            self.body = []

    def handle_data(self, data):
        if self.href:
            self.body.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self.href:
            self.links.append((self.href, "".join(self.body).strip()))
            self.href = None


def _day_bucket():
    return datetime.now(timezone.utc).date().isoformat()


def nbs_cpi():
    return _nbs_cpi(_day_bucket())


@lru_cache(maxsize=2)
def _nbs_cpi(day):
    response = requests.get(NBS, timeout=12, allow_redirects=False)
    if response.status_code != 200:
        raise ValueError("NBS release index unavailable")
    response.encoding = "utf-8"
    parser = ReleaseLinks()
    parser.feed(response.text)
    results = []
    for href, text in parser.links:
        url = urljoin(NBS, href)
        if not re.fullmatch(r"https://www\.stats\.gov\.cn/sj/zxfb/\d{6}/t\d{8}_\d+\.html", url):
            continue
        try:
            parsed = parse_nbs_cpi(text)
        except ValueError:
            continue
        if parsed:
            year, month, value = parsed
            observation = f"{year:04d}-{month:02d}"
            if observation <= day[:7]:
                results.append((observation, url, value))
    if not results:
        raise ValueError("No unambiguous headline CPI release")
    observation, url, value = max(results)
    return dict(evidence_id="NBS-CPI-YOY", asset_class="Macro", region="CN",
                instrument=None, indicator="Headline CPI year over year",
                value=value, unit="%", currency=None, frequency="monthly",
                observation_date=observation, release_date=None,
                retrieved_at=datetime.now(timezone.utc).isoformat(), source="NBS",
                source_url=url, original_provider="National Bureau of Statistics of China",
                evidence_type="macro", freshness_status="latest listed",
                quality_status="official release headline", permission_status="local only",
                rights_url=NBS_TERMS)


def bea_real_gdp():
    """Retrieve the NIPA real GDP level. Cache only in this process."""
    if not os.getenv("GAI_BEA_API_KEY"):
        raise ValueError("GAI_BEA_API_KEY missing")
    return _bea_real_gdp(_day_bucket())


@lru_cache(maxsize=2)
def _bea_real_gdp(day):
    try:
        response = requests.get(BEA, params=dict(UserID=os.environ["GAI_BEA_API_KEY"],
            method="GetData", DatasetName="NIPA", TableName="T10106", Frequency="Q",
            Year="LAST5", ResultFormat="JSON"), timeout=12, allow_redirects=False)
        if response.status_code != 200:
            raise ValueError
        rows = bea_points(response.json(), 1, "Q", day)
    except (ValueError, AttributeError, requests.RequestException):
        raise ValueError("BEA real GDP unavailable") from None
    if not rows:
        raise ValueError("BEA real GDP unavailable")
    return rows


def sec_sample(cik="0000320193", *, submissions=False):
    """One explicit SEC sample; never a broad-equity proxy."""
    identity = os.getenv("GAI_SEC_USER_AGENT", "").strip()
    if not re.fullmatch(r"[^@\r\n]+\s+[^\s@]+@[^\s@]+\.[^\s@]+", identity):
        raise ValueError("Configure GAI_SEC_USER_AGENT with organization and contact")
    if cik != "0000320193":
        raise ValueError("CIK not approved for the limited sample")
    return _sec_sample(cik, submissions, _day_bucket())


@lru_cache(maxsize=4)
def _sec_sample(cik, submissions, day):
    endpoint = "submissions" if submissions else "api/xbrl/companyfacts"
    try:
        response = requests.get(f"{SEC}{endpoint}/CIK{cik}.json",
                                headers={"User-Agent": os.environ["GAI_SEC_USER_AGENT"]},
                                timeout=12, allow_redirects=False)
        if response.status_code != 200:
            raise ValueError
        payload = response.json()
        if not isinstance(payload, dict) or str(payload.get("cik", "")).lstrip("0") != cik.lstrip("0"):
            raise ValueError
        if submissions:
            return list(payload["filings"]["recent"]["form"])
        return {concept: edgar_facts(payload, concept, unit, day)
                for concept, unit in EDGAR_CONCEPTS.items()}
    except (ValueError, KeyError, AttributeError, requests.RequestException):
        raise ValueError("SEC sample unavailable") from None
