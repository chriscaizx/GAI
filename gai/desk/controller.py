"""Single local operator. Private cases never enter durable storage without permission."""
import os,uuid,threading,time
from .store import Store
from .research import Session,digest,now,coverage,research_coverage
from .contracts import REVIEWED
from .coverage_policy import split_coverage
from .graph import graph,STAGES
from .model import Ark
from .codex_model import CodexRuntime, configured_model
from .byok import BYOK, DisabledModel
from .market_trend import market_trends
from .evidence_registry import v1_asset_status
from gai.daily import daily
from gai.registry import CLASS, IDS, ACTIVE_CLASSES, ACTIVE_METHODOLOGY, validate_active

METHODOLOGY = ACTIVE_METHODOLOGY

def fresh(p):
    s,_=daily.case(p['country'],p['mode'])
    if p['mode']=='market' and (daily.error or s['status']!='Verified observations'):
        raise ValueError('Refresh private data first')
    return s

def deliver(r):
    a=r['artifacts']
    if not all(k in a for k in STAGES) or a['committee']['status'] not in REVIEWED or a['risk']['status']!='PASS':
        raise ValueError('Incomplete reviews')
    snapshot=fresh(r['profile'])
    if r['snapshot']!=snapshot['hash']:raise ValueError('New snapshot. Restart.')
    from .guard import check_evidence,check_macro
    check_evidence(a["lookup"],now(),external=r.get("methodology")==ACTIVE_METHODOLOGY)
    check_macro(a['macro'],a['lookup'])
    if digest(a['portfolio'])!=r['tools'][-1]['digest']:raise ValueError('Candidate changed')
    if not all(a['portfolio']['checks'].values()):raise ValueError('Financial gate')
    if r.get('methodology')==ACTIVE_METHODOLOGY:
        retired={'IG','REIT'}
        if any(row['id'] in retired and any(abs(row[k]) > 1e-9 for k in
               ('weight','strategic','implemented','amount','implementationAmount'))
               for row in a['portfolio']['rows']):
            raise ValueError('Inactive asset in allocation')
    from .finance import confidence
    from datetime import timedelta
    result={k:a[k] for k in STAGES}
    keys,withheld=split_coverage(research_coverage(r['profile'], active=r.get('methodology')==ACTIVE_METHODOLOGY),a['lookup'])
    if set(a['committee']['scores'])!=set(keys):
        raise ValueError('Unverified class coverage')
    result['withheldRegions']=withheld
    if r['profile']['mode']=='market' and r['private']:
        result['marketTrends']=market_trends(snapshot,r['profile'])
    result['ratings']=[dict(v,confidence=confidence(v),approved=True,asof=r['created'][:10],
                       expiry=(now().date()+timedelta(days=30)).isoformat()) for v in a['assets']['views']]
    if r.get('methodology')==ACTIVE_METHODOLOGY:
        classes = dict(zip(IDS, CLASS))
        for view in result['ratings']:
            view['ratingDecision']=v1_asset_status(view,view.get('quality',{}).get('evidenceCoverage',{}))
            affected = [row for row in a['portfolio']['rows']
                        if row['id'] == view['asset'] or classes.get(row['id']) == view['asset']]
            applied = sum(row['active'] for row in affected)
            if view['score'] not in (None, 0):
                view['allocationDecision'] = (
                    'Tactical weight applied' if abs(applied) > 1e-8
                    else 'Strategic weight retained under the funding and risk constraints'
                )
            audit=view.get('ratingAudit')
            if audit is not None:
                audit['committeeScore']=a['committee']['scores'][view['asset']]
                audit['portfolioInputScore']=audit['committeeScore']
                audit['activeWeightChange']=applied
            view['approved']=view['ratingDecision']['status']=='APPROVED_RATING'
            if not view['approved']:
                view['expiry']=None
        result['sleeveRatings']=[v for v in result['ratings'] if v['asset'] not in ACTIVE_CLASSES]
        result['ratings']=[v for v in result['ratings'] if v['asset'] in ACTIVE_CLASSES]
    return result

def blocked_by_legacy_risk(r):
    return (r.get("methodology") == "3.0-autonomous" and r.get("status") == "BLOCKED"
            and r.get("stage") == "risk"
            and r["artifacts"].get("risk", {}).get("status") in ("REVISE", "BLOCKED")
            and r.get("error") == "Independent risk review did not approve this allocation.")


class Service:
    def __init__(self,store=None,model=None):
        self.db=store or Store('runtime/desk-market' if daily.token else 'runtime/desk')
        self.model=model or configured_model()
        self.lock=threading.RLock()
        self.active={}
        for r in self.db.all():
            if r['status']=='RUNNING':
                r.update(status='PAUSED',error='Process restarted. Resume from checkpoint.')
                self.db.save(r)
    def apply_model(self, model):
        with self.lock:
            if self.active:
                raise ValueError("Finish or cancel the active study before changing settings.")
            self.model = model

    def model_settings(self):
        with self.lock:
            chosen = self.model
            configured = isinstance(chosen, BYOK)
            ready = bool(chosen.routes()) if isinstance(chosen, Ark) else True
            return {"configured": configured, "provider": chosen.provider if ready else "No model configured",
                    "research": ready,
                    "defaultModel": chosen.default.config.model if configured else None,
                    "assignments": {role: adapter.config.model for role,adapter in chosen.assignments.items()} if configured else {}}

    def get(self,id):
        r=self.db.get(id)
        public = {k:v for k,v in r.items() if k not in ('artifacts','digest','legacyRiskReview')}
        if r.get("methodology") == "3.0-autonomous":
            artifacts = r.get("artifacts", {})
            public["canResumeRisk"] = blocked_by_legacy_risk(r)
            public["researchProgress"] = {k:artifacts[k] for k in ("macro", "assets") if k in artifacts}
        return public
    def list(self):
        return sorted([{k:r[k] for k in ('id','status','created')} for r in self.db.all()],key=lambda x:x['created'],reverse=True)
    def start(self,p):
        validate_active(p['country'],p['classes'])
        if isinstance(self.model,Ark) and not self.model.routes():raise ValueError('Configure a local research model')
        if 'Cash' not in p['classes'] and max(p['liquidity'],p['reserve']):raise ValueError('Cash required')
        from .autonomous30 import VERSION
        version = os.getenv("GAI_RESEARCH_VERSION", VERSION)
        if isinstance(self.model,(CodexRuntime,BYOK)) and version != VERSION:
            raise ValueError("This model provider uses the 3.0 workflow.")
        if version not in (VERSION, METHODOLOGY):
            raise ValueError("Unknown research version")
        try:
            s=fresh(p)
        except ValueError:
            if version != VERSION or p['mode'] != 'market':
                raise
            s=dict(hash=None, source="Market history unavailable", asof=None)
        r=dict(id=uuid.uuid4().hex,profile=p,private=p['mode']=='market' and os.getenv('GAI_SAVE_DERIVED')!='1',
               created=now().isoformat(),snapshot=s['hash'],source=s['source'],asof=s['asof'],methodology=version,
               budget=min(40,int(os.getenv('GAI_MAX_CALLS','24'))),deadline=time.time()+min(3600,int(os.getenv('GAI_SECONDS','1800'))),
               completed=[],events=[],tools=[],calls=[],repairs=[],artifacts={},stage='plan')
        return self.launch(r)
    def launch(self,r):
        with self.lock:
            if self.active:raise ValueError('Another study is running')
            if isinstance(self.model, Ark) and not self.model.routes():
                raise ValueError("Configure a local research model.")
            if r.get("customAPI") and not isinstance(self.model, BYOK):
                raise ValueError("Configure your custom API again before resuming.")
            if isinstance(self.model, BYOK):
                if r.get("methodology") != "3.0-autonomous":
                    raise ValueError("Custom API research uses the 3.0 workflow.")
                r["customAPI"] = True
            rid=r['id']
            token=threading.Event()
            r.update(status='RUNNING',error=None)
            self.db.save(r)
            self.active[rid]=token
            threading.Thread(target=self.work,args=(r,token),daemon=True).start()
            return self.get(rid)
    def work(self,r,token):
        from .autonomous30 import VERSION, AutonomousSession
        autonomous = r['methodology'] == VERSION
        ctx=(AutonomousSession if autonomous else Session)(r,self.db.save,self.model,token)
        try:
            if autonomous:
                ctx.run_workflow()
                ctx.check()
                result=ctx.delivery()
            else:
                graph(ctx)
                ctx.check()
                result=deliver(r)
            r.update(result=result,resultHash=digest(result),status='VERIFIED')
        except InterruptedError:r['status']='CANCELLED'
        except ValueError as e:r.update(status='BLOCKED',error=str(e)[:240])
        except RuntimeError as e:r.update(status='PAUSED',error=str(e)[:140])
        except Exception as e:r.update(status='FAILED',error='Internal validation error · '+type(e).__name__)
        finally:
            with self.lock:
                if token.is_set():
                    r.update(status='CANCELLED',error=None)
                    r.pop('result',None)
                self.active.pop(r['id'],None)
                ctx.event(r['status'])
    def cancel(self,id):
        with self.lock:
            if id not in self.active:raise ValueError('Not running')
            self.active[id].set()
            return self.get(id)
    def resume(self,id):
        with self.lock:
            r=self.db.get(id)
            legacy_risk = blocked_by_legacy_risk(r)
            if r['status']!='PAUSED' and not legacy_risk:raise ValueError('This run cannot resume')
            from .autonomous30 import VERSION
            if r.get('methodology') not in (METHODOLOGY, VERSION):raise ValueError('Older methodology. Start a new study.')
            if 'lookup' in r['artifacts']:
                from .guard import check_evidence
                check_evidence(r['artifacts']['lookup'],now(),external=True)
            if r['snapshot'] is not None and fresh(r['profile'])['hash']!=r['snapshot']:raise ValueError('New snapshot. Start a fresh study.')
            if r['methodology']==VERSION:
                from datetime import date
                from .research import digest
                artifacts=r['artifacts']
                if r['stage'] in ('risk','report') and not all(k in artifacts for k in ('macro','assets','strategist','portfolio')):
                    raise ValueError('Risk review checkpoint is incomplete.')
                for key in ('macroSources','assetsSources'):
                    for source in artifacts.get(key, ()):
                        if not 0 <= (now().date()-date.fromisoformat(source['date'])).days <= 120:
                            raise ValueError('Saved public research is out of date.')
                if sum(c.get('attemptsUsed',1) for c in r['calls']) >= r['budget']:
                    raise ValueError('Call budget exhausted.')
                if 'portfolio' in artifacts:
                    reference=r.get('portfolioHash')
                    current=digest(artifacts['portfolio'])
                    if reference and reference != current:
                        raise ValueError('Saved portfolio changed.')
                    r['portfolioHash']=current
                if legacy_risk:
                    r['legacyRiskReview'] = artifacts['risk']
                    artifacts.pop('risk')
                    artifacts.pop('report', None)
                    r['completed'] = [stage for stage in r['completed'] if stage not in ('risk', 'report')]
                if legacy_risk or r['deadline']<=time.time():
                    r['deadline']=time.time()+min(600,max(60,int(os.getenv('GAI_RESUME_SECONDS','420'))))
            if isinstance(self.model, Ark):
                self.model.reset_exhausted_routes()
            return self.launch(r)
service=Service()
