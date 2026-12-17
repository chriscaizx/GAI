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
        raw = [row for future in futures for row in future.result()]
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
