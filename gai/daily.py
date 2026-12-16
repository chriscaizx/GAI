"""Single operator daily book. Only publish complete, validated replacements."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from functools import lru_cache
from io import StringIO
from pathlib import Path
import time, threading, os
import numpy as np
import pandas as pd
import requests
from gai.registry import IDS, BASES, NAMES, BENCH, ACTIVE_BASES, registry
from gai.universe import CODES
from gai.increment import merge, start_date
from gai.bookstore import BookStore
from gai.pulse import monthly, periods
from gai.providers import IFind, wb_inflation
from gai.data import make_snapshot, _canonical_hash, _simulate

def today():
    return pd.Timestamp.now(tz='UTC').normalize().tz_localize(None)

def public_rates(end, countries=('US','GB')):
    """Ex post opportunity-cost series. No current rates in historical allocation."""
    url='https://stats.bis.org/api/v1/data/WS_CBPOL/M.'+'+'.join(countries)
    r=requests.get(url,params={'startPeriod':str(end.year-6)+'-01','format':'csv'},timeout=15)
    r.raise_for_status()
    data=pd.read_csv(StringIO(r.text))
    frame=data.pivot(index='TIME_PERIOD',columns='REF_AREA',values='OBS_VALUE')
    frame.index=pd.to_datetime(frame.index)+pd.offsets.MonthEnd(0)
    return frame.loc[:end,list(countries)].astype(float)

def china_rate(end):
    r=requests.get('https://fred.stlouisfed.org/graph/fredgraph.csv?id=IR3TIB01CNM156N',timeout=15)
    r.raise_for_status()
    x=pd.read_csv(StringIO(r.text),index_col=0,parse_dates=True)
    x.index=x.index+pd.offsets.MonthEnd(0)
    return x.rename(columns={'IR3TIB01CNM156N':'CN'}).loc[:end]

def make_case(country,levels,index,asof,stamp,mode,rate=None,macro=()):
    demo=mode=='demo'
    label,code,basis=BENCH[country]
    dates=monthly(levels,asof)
    if dates.isna().any().any():raise ValueError('Incomplete calendar month')
    R=dates.pct_change(fill_method=None).iloc[1:]
    name='Synthetic' if demo else 'iFinD CPS2 / ECB FX'
    sources={country+':'+k:dict(code=k if demo or k=='CASH' else CODES[i],
             base=BASES[country],basis='cash' if k=='CASH' else 'adjustment_requested',
             provider=name if k!='CASH' else 'cash',timestamp=stamp) for i,k in enumerate(IDS)}
    dt=R.index.strftime('%Y-%m-%d').tolist()
    s=make_snapshot(country,dt,R.values.tolist(),sources)
    start=dates.index[0].date().isoformat()
    if demo:s['sources']=[]
    domestic=pd.Series(np.nan,index=R.index)
    if index is not None:
        # Each market closes on its own calendar. Compare calendar month ends.
        x=monthly(index,asof).iloc[:,0].reindex(dates.index)
        domestic=x.pct_change(fill_method=None).iloc[1:]
    if domestic.dropna().abs().gt(.75).any():raise ValueError('Index outlier')
    rf=R.CASH if demo else pd.Series(np.nan,index=R.index)
    notes=list(macro)
    rate_label='Simulated cash' if demo else ('OECD via FRED 3m interbank' if country=='CN' else 'BIS policy rate')
    if rate is not None and not rate.dropna().empty:
        rate=rate.dropna().sort_index()
        if not rate.between(-10,50).all():raise ValueError('Unexpected rate units')
        # Only use the preceding month-end quote. No missing-data substitution.
        rf=rate.reindex(dates.index[:-1]).set_axis(R.index)/1200
        notes.append(f'{rate_label} · {rate.index[-1].date()} · {rate.iloc[-1]:.2f}% annual. Reference only.')
    clean=lambda v:[None if pd.isna(x) else float(x) for x in v]
    obs=levels.index.max()
    oldest=min(levels[k].last_valid_index() for k in IDS[:-1])
    status='Synthetic' if demo else ('Stale' if (asof-oldest).days>5 else 'Verified observations')
    comparison=('All series simulated, including the domestic reference.' if demo else
      f'{label} ({code}) · {basis}. ETF CPS2 requested, reinvestment unverified. Different income conventions. Do not infer excess performance.')
    b='Synthetic factors' if demo else 'ETF adjusted close requested · unconfirmed total return · unremunerated local cash'
    s.update(mode=mode,source=name,names=NAMES,registry=registry(country,mode,start,dt[-1]),
        start_date=start,observation=str(obs.date()),updated=stamp,status=status,basis=b,
        domestic=clean(domestic),rf=clean(rf),rateSource=rate_label,macro=notes,
        benchmark=label+(' · synthetic proxy' if demo else ' · '+code),comparison=comparison,
        notes=[comparison,b,'Currency conversion does not establish economic hedge or trading eligibility.',
        rate_label+' as prior-month reference. Sharpe unavailable when observations are missing.'])
    s['hash']=_canonical_hash({k:v for k,v in s.items() if k!='hash'})
    return s,periods(levels,asof-pd.Timedelta(days=1))

@lru_cache(maxsize=3)
def demo_case(country):
    # Long synthetic panel is separate from original 1.0 replay.
    days=pd.bdate_range('2012-12-31','2025-12-31')
    rng=np.random.default_rng(1103)
    R=_simulate(country,156)
    # Match each synthetic monthly return with simulated daily log increments.
    pieces=[np.zeros((1,len(IDS)))]
    for row,(_,group) in zip(R,pd.Series(days[1:]).groupby(days[1:].to_period('M'))):
        noise=rng.normal(0,.004,(len(group),len(IDS)));noise[:,-1]=0
        pieces.append(noise-noise.mean(0)+np.log1p(row)/len(group))
    levels=pd.DataFrame(100*np.exp(np.vstack(pieces).cumsum(0)),index=days,columns=IDS)
    local=levels[[country]].mul(np.exp(rng.normal(0,.001,len(days)).cumsum()),axis=0)
    panel,pulse=make_case(country,levels,local,pd.Timestamp('2026-01-01'),'2025-12-31T23:59:00Z','demo')
    if country=='US':
        # Preserve the exact 2.0 serialized synthetic floats across libm builds.
        import json
        frozen=json.loads(Path(__file__).with_name('demo_us_v20.json').read_text())
        if _canonical_hash({k:v for k,v in frozen.items() if k!='hash'})!=frozen['hash']:
            raise ValueError('Corrupt synthetic fixture')
        for key in ('returns','rf','domestic'):
            np.testing.assert_allclose(panel[key],frozen[key],atol=1e-13,rtol=0)
            panel[key]=frozen[key]
        panel['hash']=_canonical_hash({k:v for k,v in panel.items() if k!='hash'})
    return panel,pulse

def derive(book,asof,stamp,countries=tuple(BASES)):
    px=book['funds'][CODES].copy()
    px.columns=IDS[:-1]
    def fx(cur):
        return book[cur]['rate'].reindex(px.index,method='ffill',tolerance=pd.Timedelta(days=5))
    out={}
    for country in countries:
        base=BASES[country]
        panel=px.copy() if base=='USD' else px.mul(fx(base)/fx('USD'),axis=0)
        panel['CASH']=100.
        rates=book.get('china' if country=='CN' else 'bis')
        notes=[]
        if 'cpi'+country in book:
            row=book['cpi'+country]
            notes=[f'World Bank annual CPI inflation · {row.index[-1].year} · {row.iloc[-1,0]:.2f}%. Historical context, not a current forecast.']
        out[country]=make_case(country,panel,book.get('idx'+country),asof,stamp,'market',
            rates[country] if rates is not None and country in rates else None,notes)
    return out

class Daily:
    def __init__(self):
        self.book={}
        self.cases={}
        self.lock=threading.Lock()
        self.token=None
        self.store=None
        self.last_attempt=0
        self.error=None
        self.count=0
        self.day=None
        self.failed=[]
    def enable(self,token,persist=False):
        if not token:raise ValueError('Market credential missing')
        self.token=token
        if persist:
            Path('runtime/private').mkdir(parents=True,exist_ok=True,mode=0o700)
            self.store=BookStore('runtime/private')
            cached=self.store.load()
            if cached:
                self.book=cached
                ts=cached['retrieval'].index[0]
                self.cases=derive(cached,ts.normalize(),ts.isoformat()+'Z')
    def restore(self,country,updated):
        if not self.store:raise ValueError('No licensed archive')
        book=self.store.load(updated.removesuffix('Z'))
        if not book:raise ValueError('Unknown version')
        ts=book['retrieval'].index[0]
        if updated!=ts.isoformat()+'Z':raise ValueError('Timestamp mismatch')
        return derive(book,ts.normalize(),updated)[country]
    def refresh(self):
        if not self.token:raise ValueError('Start private mode with --market')
        if not self.lock.acquire(False):raise ValueError('Update already running')
        try:
            if time.monotonic()-self.last_attempt<60 and self.last_attempt:raise ValueError('Wait one minute before refreshing again')
            if self.day!=today():self.count=0;self.day=today()
            if self.count>=6:raise ValueError('Daily refresh budget exhausted')
            self.last_attempt=time.monotonic()
            self.count+=1
            try:
                self._update()
                self.error=None
            except Exception as e:
                self.error='Refresh failed · '+type(e).__name__+' · previous validated data retained if available'
                raise ValueError(self.error) from None
        finally:self.lock.release()
    def _update(self):
        asof=today()
        end=asof-pd.Timedelta(days=1)
        candidate=dict(self.book)
        self.failed=[]
        c=IFind(self.token)
        def fetch(k):
            old=self.book.get(k)
            start=start_date(old,end)
            a,b=str(start.date()),str(end.date())
            if k=='funds': df=c.history(CODES,a,b,adjust=True)
            elif k.startswith('idx'):df=c.history([BENCH[k[-2:]][1]],a,b)
            elif k=='bis':return public_rates(end, ('US',))
            elif k=='china':return china_rate(end)
            elif k.startswith('cpi'):
                row=wb_inflation(k[-2:])
                if not row:raise ValueError('CPI missing')
                return pd.DataFrame({'value':[float(row['value'])]},index=[pd.Timestamp(str(row['year'])+'-12-31')])
            else:df=c.fx(k,a,b)
            if df.index.max()>end:raise ValueError('Future date')
            return merge(old,df,k=='funds')
        required=('funds','USD','CNY')
        keys=[*required,'idxUS','idxCN','bis','china','cpiUS','cpiCN']
        def attempt(k):
            for i in range(2):
                try:return fetch(k)
                except Exception as exc:
                    if i or isinstance(exc,ValueError) or 'quota' in str(exc).lower():return None
                    time.sleep(.5)
        with ThreadPoolExecutor(4) as pool:
            for k,v in zip(keys,pool.map(attempt,keys)):
                if v is None:self.failed.append(k)
                else:candidate[k]=v
        c.close()
        if set(self.failed)&set(required):raise ValueError('Core market refresh incomplete')
        ts=pd.Timestamp.now(tz='UTC').tz_localize(None)
        candidate['retrieval']=pd.DataFrame({'version':[11]},index=[ts])
        cases=derive(candidate,asof,ts.isoformat()+'Z',ACTIVE_BASES)
        if self.store:self.store.save(ts.isoformat(),candidate)
        self.book,self.cases=candidate,cases
    def case(self,country,mode):
        if mode=='demo':return demo_case(country)
        cases=self.cases
        if country not in cases:raise ValueError(self.error or 'No market snapshot. Start with --market or explicitly choose Demo.')
        return cases[country]
    def tick(self):
        if self.day!=today() or (self.error and self.count<3):
            try:self.refresh()
            except ValueError:pass
    def loop(self):
        while True:
            time.sleep(900)
            self.tick()

daily=Daily()
