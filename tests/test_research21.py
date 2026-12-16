import pytest
from gai.desk.quality import choose_codes, check_revision, assess

def _valid_codes():
    return {"DGS10": ("10Y", "%", "daily"), "DGS2": ("2Y", "%", "daily")}

def test_choose_codes_retries_once_on_invalid_then_dedupes():
    calls = []
    responses = [{"codes": ["BAD"]}, {"codes": ["DGS10", "DGS10"]}]
    def ask(role, payload, tool):
        calls.append((role, payload, tool))
        return responses.pop(0)
    out = choose_codes(ask, "role", "tool", ["DGS10"], "task", _valid_codes(), lambda role: None)
    assert out == ["DGS10"]
    assert len(calls) == 2

def test_choose_codes_repeated_invalid_raises():
    calls = []
    def ask(role, payload, tool):
        calls.append(1)
        return {"codes": ["BAD"]}
    with pytest.raises(ValueError):
        choose_codes(ask, "role", "tool", ["DGS10"], "task", _valid_codes(), lambda role: None)
    assert len(calls) == 2

def _packet(stage, digest):
    return {"owner": stage, "superseded": {stage: digest}, "reviewStage": "committee"}


def test_revision_does_not_resurrect_old_artifact():
    packets=[_packet('macro','old'),_packet('macro','later')]
    with pytest.raises(ValueError,match='Unchanged'):
        check_revision('macro','old',packets,str)
    assert check_revision('macro','new',packets,str)
    with pytest.raises(ValueError):
        check_revision('committee',{'status':'PASS','reason':'','evidence':[]},packets,str)

def test_quality_depends_on_drivers_freshness_and_dissent():
    codes=['DGS10','DGS2','CPIAUCSL','DFII10']
    rows=[dict(id=k,date='2026-06-01',frequency='daily',status='observed',source='FRED') for k in codes]
    view=dict(asset='Government',evidence=codes[:2])
    def rating():return assess(view,rows,'2026-06-02')['confidence']
    assert rating()=='Low'
    view['evidence']=['DGS10','CPIAUCSL','DFII10']
    assert rating()=='Medium'
    view['contrary']=['DGS2']
    assert rating()=='Low'
    view['contrary']=[]
    rows[0]['date']='2025-06-01'
    assert rating()=='Low'

def test_polarity_contract():
    from gai.desk.research import decode_evidence
    v=decode_evidence({'views':[{'signals':{'DGS10':'counter','DGS2':'support'}}]}, {'DGS10','DGS2'})['views'][0]
    assert v=={'contrary':['DGS10'],'evidence':['DGS2']}
    for label in ({'invented':'support'},{'DGS10':'neither'},{}):
        with pytest.raises(ValueError):
            decode_evidence({'views':[{'signals':label}]},{'DGS10'})

def test_independent_scenario_duration_credit_and_funding():
    from gai.desk.mapping import scenarios
    paths=scenarios([.25,.5,.25],['Government','Credit','Cash'],2000.,'balanced')
    stress=next(x for x in paths if x['name']=='Stress')
    expected=.25*(.03-6*.035)+.5*(.04-5*(.035+.05))
    assert stress['returnRate']==pytest.approx(expected)
    assert stress['loss']==pytest.approx(-2000*expected)
    assert stress['value']==pytest.approx(2000*(1+expected))
    assert sum(stress['drivers'].values())==pytest.approx(expected*2000)

def test_same_mandate_quality_adjusts_tilt():
    from gai.desk.finance import construct
    from gai.daily import demo_case
    from scripts.compare11 import example
    p=dict(example('US'),reserve=0.,liquidity=0.,loss=None)
    def exposure(level):
        scores={'Government':1,'Equity':-1}
        views=[dict(asset=k,quality={'confidence':level}) for k in scores]
        a=dict(assets=dict(views=views),committee=dict(scores=scores,cycle='balanced'),strategist=dict(intensity='full'))
        q=construct(p,demo_case('US')[0],a)
        assert all(q['checks'].values())
        assert all(r['weight']==pytest.approx(r['strategic']+r['active']) for r in q['rows'])
        return sum(r['active'] for r in q['rows'] if r['id'] in ('UST','GOV'))
    assert exposure('Medium')>exposure('Low')>0

def test_review_scope_separates_research_from_holdings():
    from gai.desk.scope import review_scope
    scope = review_scope(['Government', 'Cash', 'Gold'], ['UST'])
    assert scope['universe']['GOV'] == scope['universe']['UST'] == 'Government'
    assert set(scope['eligibleIds']) == {'GOV','GOLD','CASH'}
    assert len(set(scope['universe'].values())) == 7

def test_auditor_sees_distinct_bond_proxies_and_active_limits():
    from gai.desk.scope import simulated_limits
    p = dict(country='US',risk='Conservative',classes=['Government','Gold','Cash'],exclude=[])
    limits = simulated_limits(p,{'rows':[dict(id='GOV',strategic=.31,weight=.30)]})
    assert limits['maximumWeights']['GOV'] == limits['maximumWeights']['UST'] == 1
    assert limits['maximumWeights']['US'] == 0
    assert limits['instruments']['GOV'] != limits['instruments']['UST']
    assert limits['classActiveLimit'] == .04 and limits['target']['GOV'] == .30

@pytest.mark.parametrize('country',['US','GB','CN'])
def test_current_confidence_changes_funded_tilt(country):
    from gai.desk.finance import construct
    from gai.daily import demo_case
    from scripts.compare11 import example
    profile = dict(example(country),risk='Conservative',reserve=0.,liquidity=0.,loss=None)
    def move(score,confidence):
        scores = {'Government':score,'Gold':-score}
        views = [dict(asset=k,quality={'confidence':confidence}) for k in scores]
        q = construct(profile,demo_case(country)[0],dict(assets=dict(views=views),
            committee=dict(scores=scores,cycle='balanced'),strategist=dict(intensity='full')))
        assert all(q['checks'].values())
        return sum(row['active'] for row in q['rows'] if row['id'] in ('UST','GOV'))
    assert move(-1,'Low') < move(0,'Low') == 0
    assert 0 < move(1,'Low') < move(1,'Medium') <= .04
