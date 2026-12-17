from datetime import datetime, timezone
import pytest
from gai.desk.official_parsers import treasury_points, bls_points
from gai.desk.official_evidence import REGISTRY, allowed_for_model
from gai.desk.guard import check_evidence
from gai.desk.evidence_registry import v1_asset_status
from gai.desk.research import decode_evidence


def test_parsers_reject_duplicate_dates_and_omit_unusable_values():
    assert len(treasury_points('Date,10 Yr\n12/01/2026,3.5\n12/02/2026,N/A\n','10 Yr')) == 1
    with pytest.raises(ValueError, match='duplicate'):
        treasury_points('Date,10 Yr\n12/01/2026,3.5\n12/01/2026,3.5\n','10 Yr')
    sample = dict(status='REQUEST_SUCCEEDED',Results={'series':[
        {'seriesID':'TEST','data':[dict(period='M13',year='2026',value='7'),
            dict(period='M02',year='2026',value='8')]}]})
    assert bls_points(sample,'TEST')[0][0].isoformat() == '2026-02-28'
    assert len(bls_points(sample,'TEST')) == 1


def test_fred_tag_does_not_authorize_kimi_and_private_rows_are_denied():
    spec=REGISTRY['DGS10']
    now=datetime(2026,12,16,tzinfo=timezone.utc)
    row=dict(id='DGS10',status='observed',value=4.,previous=3.9,date='2026-12-15',
             previousDate='2026-11-15',retrieved='2026-12-15T23:00:00Z',
             unit=spec.unit,frequency=spec.frequency,permission='public research',
             source=spec.provider,originalOwner=spec.owner,originalSeries=spec.series,
             licenseVersion=spec.license_version,rightsUrl=spec.rights_url,
             url=spec.source_url.format(year=2026))
    assert allowed_for_model(row)
    assert check_evidence([row],now,external=True)=={'DGS10'}
    for source in ('FRED','iFinD'):
        with pytest.raises(ValueError,match='source'):
            check_evidence([dict(row,source=source)],now,external=True)
    assert not allowed_for_model(dict(row,id='BAMLC0A0CM'))
    assert not allowed_for_model(dict(row,url='https://unapproved.example/series'))
    assert not spec.public_display


def test_unrated_views_may_have_no_citations_but_cannot_pass_as_neutral():
    assert not decode_evidence({'views':[dict(score=None,signals={})]},set())['views'][0]['evidence']
    with pytest.raises(ValueError):
        decode_evidence({'views':[dict(score=0,signals={})]},set())
    assert v1_asset_status({'score':None},{'state':'insufficient'})['status']=='NOT_RATED'
    assert v1_asset_status({'score':None},{'state':'macro'})['status']=='MACRO_ONLY'
    assert v1_asset_status({'score':0},{'state':'direct'})['status']=='APPROVED_RATING'


def test_one_equity_fundamental_keeps_provider_local(monkeypatch):
    from gai.providers import IFind
    p=IFind(refresh_token='fixture')
    sent=[]
    def fake(url,payload):
        sent.append((url,payload))
        return dict(tables=[dict(thscode='600519.SH',table={'ths_pe_stock':[30.]})])
    monkeypatch.setattr(p,'_post',fake)
    try:
        assert p.pe_snapshot('600519.SH','2026-12-16')==30.
        assert sent[0][0].endswith('/basic_data_service')
        assert sent[0][1]['indipara'][0]['indiparams']==['2026-12-16','2']
        with pytest.raises(ValueError):
            p.pe_snapshot('600519.SH,AAPL.O','2026-12-16')
        assert len(sent)==1
    finally:
        p.close()
