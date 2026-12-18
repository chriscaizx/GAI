"""Read-only local market pulse; never modifies a research snapshot."""
from datetime import datetime, timezone
import threading
import time

import pandas as pd

from gai.increment import merge
from gai.providers import IFind
from gai.public_market import missing, public_market
from gai.pulse import periods
from gai.registry import IDS, NAMES, CLASS
from gai.universe import CODES


class HomeMarket:
    def __init__(self):
        self.token = None
        self.book = None
        self.rows = []
        self.warning = None
        self.lock = threading.Lock()
        self.day = None
        self.attempts = 0
        self.attempted = None
        self.full_refresh = False

    def enable(self, token):
        self.token = token

    def refresh(self, force=False):
        if not self.token:
            return
        with self.lock:
            now = datetime.now(timezone.utc)
            today = pd.Timestamp(now.date())
            cutoff = today - pd.Timedelta(days=1)
            if self.day != today:
                self.day, self.attempts = today, 0
            if self.attempts and (not force and not self.warning):
                return
            if self.attempts >= 3 or (
                self.attempts and time.monotonic() - self.attempted < (900 if force else 3600)
            ):
                return
            self.attempts += 1
            self.attempted = time.monotonic()
            start = cutoff - pd.DateOffset(years=1) - pd.Timedelta(days=10)
            old = self.book
            if old is not None and not self.full_refresh:
                start = max(start, min(old[c].last_valid_index() for c in CODES) - pd.Timedelta(days=10))
            client = IFind(self.token)
            try:
                fresh = client.history(CODES, str(start.date()), str(cutoff.date()), adjust=True)
                if fresh.index.max() > cutoff:
                    raise ValueError("Future observation")
                candidate = merge(None if self.full_refresh else old, fresh, adjusted=True)
                candidate = candidate.loc[cutoff-pd.DateOffset(years=1)-pd.Timedelta(days=10):cutoff]
                performance = periods(candidate, cutoff)
                retrieved = now.isoformat()
                rows = []
                for i, code in enumerate(CODES):
                    series = candidate[code].dropna()
                    observed = series.index[-1]
                    lag = (cutoff-observed).days
                    rows.append(dict(id=IDS[i], name=NAMES[i], assetClass=CLASS[i], currency="USD",
                                     price=float(series.iloc[-1]), source="iFinD",
                                     basis="CPS2 adjusted close · USD listing",
                                     observation=str(observed.date()), retrieved=retrieved,
                                     lastSuccessfulUpdate=retrieved,
                                     status="Stale" if lag > 4 else "Latest Available",
                                     availability="Available",
                                     changes={p:data[i]["value"] for p,data in performance.items()},
                                     starts={p:data[i]["start"] for p,data in performance.items()}))
                self.book, self.rows = candidate, rows
                self.warning, self.full_refresh = None, False
            except Exception as exc:
                self.warning = ("iFinD quota exhausted" if "quota" in str(exc).lower() else
                                "iFinD refresh failed · " + type(exc).__name__)
                self.full_refresh = isinstance(exc, ValueError)
                if "quota" in str(exc).lower():
                    self.attempts = 3
            finally:
                client.close()

    def get(self, force=False):
        if not self.token:
            return public_market.get(force=force)
        self.refresh(force)
        # The existing public provider supplies a cash-rate reference and macro context.
        public = public_market.get(force=force)
        with self.lock:
            rows = [dict(row, status="Stale") if self.warning else dict(row) for row in self.rows]
            if not rows:
                rows = [missing(dict(id=k, name=n, assetClass=c, source="iFinD",
                                     currency="USD", basis="Adjusted close unavailable"))
                        for k,n,c in zip(IDS,NAMES,CLASS) if k != "CASH"]
            warnings = [self.warning] if self.warning else []
        macro = [x for x in public["instruments"] if x["assetClass"] in ("Rate", "FX")]
        cash = next((x for x in macro if x["id"] == "ust-3-mo"), None)
        rows.append(dict(cash, id="CASH", name="US Treasury 3M yield · cash reference", assetClass="Cash")
                    if cash else missing(dict(id="CASH", name="US Treasury 3M yield · cash reference",
                    assetClass="Cash", currency="USD", basis="Yield", source="U.S. Treasury")))
        rows.extend(x for x in macro if x["id"] != "ust-3-mo")
        if any(x["status"] == "Unavailable" for x in macro):
            warnings.append("Some official macro observations unavailable")
        return dict(instruments=rows, label="Daily closing data · local iFinD ETF proxies · USD · official rate and FX references",
                    warning=" · ".join(warnings) or None)

    def schedule(self):
        if self.token:
            def loop():
                while True:
                    self.refresh()
                    time.sleep(900)
            threading.Thread(target=loop, daemon=True).start()


home_market = HomeMarket()
