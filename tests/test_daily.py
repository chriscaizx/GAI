import numpy as np
import pandas as pd
import pytest
from gai.daily import Daily, demo_case, derive
from gai.bookstore import BookStore
from gai.increment import merge,start_date
from gai.pulse import periods,monthly

def test_calendar():
    d=pd.DataFrame({'A':[100,104,110,130],'B':[None,98,None,102]},
      index=pd.to_datetime(['2025-01-24','2025-01-30','2025-01-31','2025-02-04']))
    x=periods(d,'2025-01-31')['1W']
    assert x[0]['value']==pytest.approx(.1) and x[1]['value'] is None
    assert periods(d,'2025-02-11')['1W'][0]['status']=='stale'
    assert monthly(d,'2025-02-05').iloc[0].tolist()==[110,98]

def test_incremental(tmp_path):
    store=BookStore(tmp_path)
    old=pd.DataFrame({'A':[10.,11.,12.],'B':[15.,np.nan,16.]},index=pd.date_range('2025-01-01',periods=3))
    new=old.iloc[1:].copy()
    new.A*=2
    result=merge(old,new,True)
    assert result.iloc[0].tolist()==[20,15]
    assert start_date(old,old.index[-1])==old.index[-1]-pd.Timedelta(days=10)
    store.save('old',dict(X=old));store.save('new',dict(X=result))
    assert store.load('old')['X'].equals(old) and store.load()['X'].equals(result)
    new.iloc[0,0]=23
    with pytest.raises(ValueError):merge(old,new,True)

def test_refresh_failure(monkeypatch):
    x=Daily();x.token='test'; x.cases={'US':demo_case('US')}
    before=x.cases
    def fail():raise RuntimeError('private failure')
    monkeypatch.setattr(x,'_update',fail)
    with pytest.raises(ValueError,match='Refresh failed'):x.refresh()
    assert x.cases is before and 'private failure' not in x.error
    with pytest.raises(ValueError,match='minute'):x.refresh()

def test_demo():
    for c in ('US','CN','GB'):
        s,market=demo_case(c)
        assert len(s['dates'])==156 and len(s['registry'])==14
        assert all(a['code'] is None for a in s['registry'])
        assert all(len(market[k])==14 for k in ['1W','1M','6M','1Y'])

def test_tick_budget(monkeypatch):
    import importlib
    mod=importlib.import_module('gai.daily')
    day=pd.Timestamp('2026-12-14')
    monkeypatch.setattr(mod,'today',lambda:day)
    x=Daily()
    x.enable('dummy')
    calls=[]
    monkeypatch.setattr(x,'_update',lambda:calls.append(day))
    x.tick(); x.tick()
    assert calls==[day]
    day+=pd.Timedelta(days=1)
    x.last_attempt=0
    x.tick()
    assert len(calls)==2 and x.count==1
    x.count=6
    x.last_attempt=0
    with pytest.raises(ValueError,match='budget'): x.refresh()

def test_rebuild_archive(tmp_path):
    from gai.universe import CODES
    dates=pd.bdate_range('2021-01-01','2025-12-31')
    ts=pd.Timestamp('2026-01-02 12:00:00')
    book=dict(funds=pd.DataFrame(100.,index=dates,columns=CODES),
              retrieval=pd.DataFrame({'version':[11]},index=[ts]))
    for c in ['USD','CNY','GBP']:
        book[c]=pd.DataFrame({'rate':1.},index=dates)
    x=Daily()
    x.store=BookStore(tmp_path)
    x.store.save(ts.isoformat(),book)
    version=ts.isoformat()+'Z'
    orig=derive(book,ts.normalize(),version)
    for country in orig:
        s,panels=x.restore(country,version)
        assert s['hash']==orig[country][0]['hash'] and panels==orig[country][1]
