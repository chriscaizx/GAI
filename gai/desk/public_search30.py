"""Bounded query search over live public publisher releases and approved data."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from email.utils import parsedate_to_datetime
from functools import lru_cache
import re
from time import monotonic
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree

import requests

from .guard import check_evidence
from .research_hub22 import external_observations

FEEDS = {
    "Federal Reserve": "https://www.federalreserve.gov/feeds/press_monetary.xml",
    "BEA": "https://apps.bea.gov/rss/rss.xml",
    "ECB": "https://www.ecb.europa.eu/rss/press.html",
}
PUBLIC_BRIEFS = (
    dict(title="China macroeconomic outlook and domestic demand",
         summary="The East Asia and Pacific update describes weak domestic demand in China and projects slower growth in 2027.",
         date="2026-10-06", publisher="World Bank",
         url="https://www.worldbank.org/en/publication/east-asia-and-pacific-economic-update"),
    dict(title="PBOC China monetary policy implementation",
         summary="The third-quarter central bank report discusses a moderately accommodative policy stance and the loan-pricing benchmark framework.",
         date="2026-11-23", publisher="People’s Bank of China, hosted by Ministry of Commerce",
         url="https://cif.mofcom.gov.cn/cif/html/upload/20261123141508627_2026%E5%B9%B4%E7%AC%AC%E4%B8%89%E5%AD%A3%E5%BA%A6%E4%B8%AD%E5%9B%BD%E8%B4%A7%E5%B8%81%E6%94%BF%E7%AD%96%E6%89%A7%E8%A1%8C%E6%8A%A5%E5%91%8A.pdf"),
    dict(title="Global equity earnings, concentration and government bond yields",
         summary="The IMF finds corporate earnings have supported equities and identifies technology concentration and sovereign yield shocks as financial risks.",
         date="2026-10-13", publisher="IMF",
         url="https://www.imf.org/en/publications/gfsr/issues/2026/10/13/global-financial-stability-report-october-2026/"),
)
LINK_DOMAINS = {"www.federalreserve.gov", "www.bea.gov", "apps.bea.gov", "www.ecb.europa.eu"}


def words(text):
    return set(re.findall(r"[a-z0-9]+|[\u4e00-\u9fff]", text.lower()))


def rank_releases(rows, query, today, limit=5):
    # Based on the Coze contribution. Require a match and sort deterministically.
    terms = words(query) - {"the", "a", "and", "or", "latest", "current"}
    ranked = []
    for row in rows:
        published = date.fromisoformat(row["date"])
        if not 0 <= (today - published).days <= 120:
            continue
        score = (5 * len(terms & words(row["title"]))
                 + 2 * len(terms & words(row["summary"]))
                 + len(terms & words(row["publisher"])))
        if score:
            ranked.append((score, row["date"], row["url"], row))
    return [item[3] for item in sorted(ranked, key=lambda item: item[:3], reverse=True)[:limit]]


def _feed(item):
    publisher, url = item
    try:
        with requests.get(url, timeout=9, allow_redirects=False, stream=True) as response:
            if response.status_code != 200:
                return []
            data = bytearray()
            for chunk in response.iter_content(16384):
                data.extend(chunk)
                if len(data) > 1_000_000:
                    return []
        if b"<!DOCTYPE" in data.upper() or b"<!ENTITY" in data.upper():
            return []
        root = ElementTree.fromstring(data)
    except (requests.RequestException, ElementTree.ParseError):
        return []
    rows = []
    for entry in root.findall(".//item")[:25]:
        link = urljoin(url, entry.findtext("link") or "")
        parts = urlsplit(link)
        if parts.scheme != "https" or parts.netloc not in LINK_DOMAINS:
            continue
        try:
            release = parsedate_to_datetime(entry.findtext("pubDate")).date().isoformat()
        except (TypeError, ValueError):
            continue
        title = entry.findtext("title") or ""
        summary = re.sub(r"<[^>]+>", " ", entry.findtext("description") or "")
        rows.append(dict(title=title[:180], summary=" ".join(summary.split())[:400],
                         url=link, date=release, publisher=publisher))
    return rows


@lru_cache(maxsize=3)
def _documents(bucket):
    from .research import now

    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(_feed, item) for item in FEEDS.items()]
        data_future = pool.submit(external_observations, ["UNRATE"])
        raw = list(PUBLIC_BRIEFS) + [row for future in futures for row in future.result()]
        try:
            for item in data_future.result():
                if not check_evidence([item], now(), external=True):
                    continue
                previous = f"; previous {item['previous']} on {item['previousDate']}" if item.get("previous") is not None else ""
                raw.append(dict(title=item["indicator"], summary=f"Observed {item['value']} {item['unit']}{previous}",
                                url=item["url"], date=item["date"], publisher=item["source"]))
        except (ValueError, KeyError, requests.RequestException):
            pass
    return raw


def web_search(query, today):
    if not isinstance(query, str) or not 3 <= len(query) <= 160:
        raise ValueError("Invalid research query")
    return rank_releases(_documents(int(monotonic() // 900)), query, today)
