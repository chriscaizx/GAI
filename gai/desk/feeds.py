import pandas as pd, requests
from datetime import datetime, timedelta

def fetch(code, catalog, now):
    desc, unit, freq = catalog[code]
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={code}"
    r = requests.get(url, timeout=16)
    r.raise_for_status()
    df=pd.read_csv(pd.io.common.StringIO(r.text),na_values=['.'])
    if len(df.columns)!=2 or df.columns[1]!=code or df.columns[0] not in ('DATE','observation_date'):
        raise ValueError('bad columns')
    df.columns=['DATE',code]
    df.DATE=pd.to_datetime(df.DATE,errors='raise',utc=True)
    if df.DATE.isna().any() or df.DATE.duplicated().any() or (df.DATE>now).any():
        raise ValueError('calendar')
    df=df.dropna().sort_values('DATE')
    lag=20 if freq=='daily' else 1
    last,prev=df.iloc[-1],df.iloc[-1-lag]
    lastdate=last.DATE
    if (now-lastdate).days>(16 if lag==20 else 85):raise ValueError('stale')
    val=float(last[code])
    if not all(-100<float(x)<1e7 for x in (val,prev[code])):raise ValueError('range')
    return {"id": code, "indicator": desc, "unit": unit, "frequency": freq,
            "date": lastdate.strftime("%Y-%m-%d"),
            "previousDate": prev["DATE"].strftime("%Y-%m-%d"),
            "value": val, "previous": float(prev[code]),
            "source": "FRED", "url": url,
            "retrieved": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "release": None, "currency": {"DCOILWTICO":"USD","DEXCHUS":"CNY","DEXUSUK":"USD"}.get(code), "status": "observed",
            "permission": "public research"}

from datetime import timezone
from concurrent.futures import ThreadPoolExecutor
import json, time, threading
from .roles import ROOT
CAT={
 'PCEPI':('US personal consumption price index','index','monthly'),
 'M2SL':('US M2 seasonally adjusted','USD billions','monthly'),
 'DGS3MO':('US Treasury three month','%','daily'),
 'UNRATE':('US unemployment rate','%','monthly'),
 'CPIAUCSL':('US urban consumer prices SA','index','monthly'),
 'FEDFUNDS':('Effective federal funds','%','monthly'),
 'DGS10':('US Treasury ten year','%','daily'),
 'DGS2':('US Treasury two year','%','daily'),
 'DFII10':('US real ten year','%','daily'),
 'DCOILWTICO':('WTI Cushing spot','USD/bbl','daily'),
 'DEXCHUS':('Yuan per US dollar','CNY/USD','daily'),
 'DEXUSUK':('Dollars per pound','USD/GBP','daily'),
 'DTWEXBGS':('Nominal broad dollar','index','daily')}
cache={}
lock=threading.Lock()
def observe(k):
    if k not in CAT:raise ValueError('Unapproved series')
    with lock:
        if k in cache and time.time()-cache[k][0]<3600:
            return dict(cache[k][1],reuse='Public observation within one hour')
    for _ in range(2):
        try:
            row=fetch(k,CAT,datetime.now(timezone.utc))
            with lock:cache[k]=time.time(),row
            return row
        except (requests.RequestException,ValueError,IndexError):continue
    return dict(id=k,status='unavailable')
def collect(keys):
    with ThreadPoolExecutor(5) as pool:return list(pool.map(observe,sorted(set(keys))))
