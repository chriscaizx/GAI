import numpy as np
import pytest
from pydantic import ValidationError
from gai.desk.coverage_policy import split_coverage, supplement, review_policy
from gai.desk.research import coverage, validate, decode_evidence
from gai.desk.quality import assess, check_ratings
from gai.desk.mapping import tilt, balanced
from gai.desk.graph import graph, packet
from gai.registry import CLASS

def test_partial_equity_universe_does_not_force_proxy_scores():
    universe = coverage(dict(classes=['Equity','Government'], exclude=['CN','US']))
    keys, held = split_coverage(universe)
    assert keys == list(dict.fromkeys(CLASS))
    assert [x['asset'] for x in held] == ['GB','EU','JP','DM','EM']
    assert all('score' not in x for x in held)
    verdict = dict(status='PASS',owner='assets',reason='Scoped evidence',repair='none',
                   evidence=['DGS10'],cycle='balanced',scores=dict.fromkeys(keys,0))
    assert validate('committee',verdict,{'DGS10'},keys)['status']=='PASS'
    for extra in ['GB','CN']:
        with pytest.raises(ValueError,match='Incomplete rating'):
            validate('committee',dict(verdict,scores={**verdict['scores'],extra:0}),{'DGS10'},keys)
    del verdict['scores']['Gold']
    with pytest.raises(ValueError,match='Incomplete rating'):
        validate('committee',verdict,{'DGS10'},keys)

def test_authorized_context_only():
    allow={'DEXCHUS','DEXUSUK','DTWEXBGS','DGS10'}
    assert supplement('CN',['GB','JP'],allow,['DGS10','DGS10'])==['DGS10','DEXCHUS','DEXUSUK','DTWEXBGS']
    assert supplement('GB',['Cash'],allow,[])==['DEXUSUK']
    assert supplement('CN',['EU'],{'DGS10'},['DGS10'])==['DGS10']
    with pytest.raises(ValueError):
        supplement('CN',[],allow,['OTHER'])

def test_not_rated_is_explicit_and_distinct_from_neutral():
    keys = list(dict.fromkeys(CLASS))
    scores = {k: (None if k in ('Equity','Credit','REITs') else -1) for k in keys}
    verdict = dict(status='PASS',owner='assets',reason='Scoped evidence',repair='none',
                   evidence=['DGS10'],cycle='balanced',scores=scores)
    out = validate('committee',verdict,{'DGS10'},keys)
    assert out['scores']['Equity'] is None and out['scores']['Gold']==-1
    # A null must still be an explicit entry for every coverage key.
    missing = {k:v for k,v in scores.items() if k!='Cash'}
    with pytest.raises(ValueError,match='Incomplete rating'):
        validate('committee',dict(verdict,scores=missing),{'DGS10'},keys)
    # Out-of-range and non-numeric markers are rejected; null is the only not-rated value.
    with pytest.raises(ValidationError):
        validate('committee',dict(verdict,scores={**scores,'Gold':3}),{'DGS10'},keys)
    with pytest.raises(ValidationError):
        validate('committee',dict(verdict,scores={**scores,'Gold':'NR'}),{'DGS10'},keys)
    book = {'views':[dict(asset='Equity',contrary=[],thesis='US macro proxy only',valuation='Direct valuation unobserved',
                          catalyst='No class catalyst',risk='Evidence gap persists',invalidate='Local earnings observed',
                          limits='Direct regional fundamentals unobserved',macro='US transmission only',
                          score=None,evidence=['DGS10'])],'scenarios':'Upside and downside pathways conditional'}
    out = validate('assets',book,{'DGS10'},['Equity'])
    assert out['views'][0]['score'] is None

def test_neutral_requires_evidenced_quality_not_missing_data():
    assert check_ratings([dict(asset='Equity',score=None,quality={'confidence':'Low'})])
    assert check_ratings([dict(asset='Government',score=0,quality={'confidence':'Medium'})])
    with pytest.raises(ValueError,match='Neutral'):
        check_ratings([dict(asset='Equity',score=0,quality={'confidence':'Low'})])

def test_true_neutral_supported_only_with_direct_evidenced_view():
    rows=[dict(id=k,date='2026-06-01',frequency='daily',status='observed',source='FRED')
          for k in ('DGS10','DGS2','CPIAUCSL','FEDFUNDS','UNRATE','DTWEXBGS')]
    gov=assess(dict(asset='Government',evidence=['DGS10','DGS2','CPIAUCSL','FEDFUNDS'],contrary=[]),rows,'2026-06-02')
    assert gov['confidence']=='Medium'
    assert check_ratings([dict(asset='Government',score=0,quality=gov)])
    eq=assess(dict(asset='Equity',evidence=['UNRATE','DGS10','FEDFUNDS'],contrary=[]),rows,'2026-06-02')
    assert eq['confidence']=='Low' and 'direct fundamentals incomplete' in eq['reasons']
    with pytest.raises(ValueError,match='Neutral'):
        check_ratings([dict(asset='Equity',score=0,quality=eq)])

def test_not_rated_does_not_trade_or_receive_funding():
    s = np.array([.5,.25,.25])
    delta = tilt(s,['Government','Gold','Equity'],['UST','GOLD','US'],
                 {'Government':-1,'Gold':None,'Equity':0},1.0)
    assert delta[0] < 0 and delta[2] > 0 and delta[1] == 0
    # A lone sell cannot fund a not-rated class; an evidenced neutral can receive it.
    assert np.allclose(balanced([-1,None],[.5,.5],.02),0)
    assert balanced([-1,0],[.5,.5],.02)[1] > 0

def test_construct_ignores_not_rated_class():
    from gai.desk.finance import construct
    from gai.daily import demo_case
    from scripts.compare11 import example
    p=dict(example('US'),reserve=0.,liquidity=0.,loss=None)
    views=[dict(asset=k,quality={'confidence':'Low'}) for k in ('Government','Gold','Equity')]
    a=dict(assets=dict(views=views),
           committee=dict(scores={'Government':-1,'Gold':None,'Equity':1},cycle='balanced'),
           strategist=dict(intensity='full'))
    q=construct(p,demo_case('US')[0],a)
    assert all(q['checks'].values())
    gold=next(r for r in q['rows'] if r['id']=='GOLD')
    assert gold['active']==0 and gold['impact']=='Not rated · no active view'
    assert any(r['active']!=0 for r in q['rows'] if r['id'] in ('UST','GOV','US'))

class CapLoop:
    def __init__(self,status="PASS"):
        self.r=dict(id='qa',repairs=[]); self.status=status; self.stages=[]
    def call(self,k):
        self.stages.append(k)
        if k=='committee':
            return dict(status=self.status,owner='assets',reason='Class evidence insufficient',
                        repair='Mark unsupported classes not rated',evidence=['DGS10'],
                        scores={'Equity':None},cycle='balanced')
        return dict(status='PASS')
    def repair(self,k,v,inv):
        self.r['repairs'].append(packet(self.r,k,v))

def test_committee_pass_with_not_rated_continues():
    c=CapLoop('PASS')
    graph(c)
    assert c.stages.count('committee')==1 and c.stages[-1]=='report'

def test_committee_exhausted_revision_blocks():
    c=CapLoop('REVISE')
    with pytest.raises(ValueError,match='Repair cap'):
        graph(c)
    assert c.stages.count('committee')==4

def test_review_policy_separates_not_rated_from_neutral():
    text=review_policy([{'asset':'GB'}])
    assert 'not rated' in text and 'Neutral 0' in text
    assert 'do not auto-PASS' in text and 'GB' in text