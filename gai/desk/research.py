"""Research model boundary. Never include the raw run, amounts or private metrics."""
import hashlib, json, threading, os, re, time
from datetime import datetime, timezone, timedelta
from concurrent.futures import ThreadPoolExecutor
from pydantic import ValidationError
from .model import Ark, ArkUnavailable
from .roles import ROOT,system,SCHEMA,ROLES,Book
from .contracts import View, REVIEWED
from .graph import packet
from .coverage_policy import split_coverage, supplement, review_policy
from .scope import review_scope, simulated_limits
from .quality import assess,check_revision,check_ratings
from .evidence_registry import review_proposed_rating, summarize_scope
from .guard import check_evidence,derived,check_macro
from .feeds import collect, CAT
from .official_evidence import CAT as FIRST_PARTY_CAT
from .reviewed_evidence import SERIES
from .research_hub22 import BUNDLES, external_observations
from gai.registry import CLASS, EQUITIES, ACTIVE_CLASSES, ACTIVE_METHODOLOGY, validate_active

OFFICIAL_CAT = FIRST_PARTY_CAT | {
    key: (f"Reviewed {region} {asset} {family}", unit, cadence)
    for key, (asset, region, family, unit, cadence, _) in SERIES.items()
}

def now():return datetime.now(timezone.utc)
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,allow_nan=False).encode()).hexdigest()
def coverage(p, active=False):
    if active:
        validate_active(p['country'], p['classes'])
        return list(ACTIVE_CLASSES)+[i for i in EQUITIES if i not in p['exclude'] and 'Equity' in p['classes']]
    return list(dict.fromkeys(CLASS))+[i for i in EQUITIES if i not in p['exclude'] and 'Equity' in p['classes']]

def research_coverage(profile, active):
    keys=coverage(profile, active=active)
    if active and 'Government' in profile['classes'] and 'UST' not in profile['exclude']:
        keys.append('UST')
    return keys

def spec(cls):
    props=cls.model_json_schema()['properties']
    return {k:v.get('enum',v.get('const',v.get('type'))) for k,v in props.items()} | (
        {'views':[spec(View)]} if cls is Book else {})
def decode_evidence(out,ids):
    # One stance per series. No ambiguous double-counted evidence.
    for view in out.get('views',[]):
        if not isinstance(view,dict):raise ValueError('Invalid research row')
        labels=view.pop('signals',None)
        if not isinstance(labels,dict) or (not labels and ('score' not in view or view['score'] is not None)) or 'contrary' in view or 'evidence' in view:
            raise ValueError('Use signals only, a map of observed code to support or counter.')
        if not set(labels)<=ids or not all(x in ('support','counter') for x in labels.values()):
            raise ValueError('Use exact permittedEvidence keys mapped to support or counter only.')
        view['evidence']=[k for k,v in labels.items() if v=='support']
        view['contrary']=[k for k,v in labels.items() if v=='counter']
    return out

def validate(stage,out,ids,keys):
    x=SCHEMA[stage].model_validate(out).model_dump()
    for obj in x.get('views',[x]):
        if 'evidence' in obj and not set(obj['evidence'])<=ids:raise ValueError('Unknown evidence ID')
        contrary=set(obj.get('contrary',[]))
        if not contrary<=ids or contrary.intersection(obj.get('evidence',[])):
            raise ValueError('For '+str(obj.get('asset'))[:16]+' use only observed IDs and separate contrary from support. Use [] if no distinct counterevidence.')
        for key,v in obj.items():
            if isinstance(v,str) and key!='asset' and re.search(r'\d+\.?\d*\s*%|guaranteed|risk.free profit|https?://',v,re.I):
                raise ValueError('Unsupported projection or link')
    if stage=='assets' and sorted(a['asset'] for a in x['views'])!=sorted(keys):
        from collections import Counter
        counts = Counter(view['asset'] for view in x['views'])
        missing = sorted(set(keys)-counts.keys())
        unexpected = len(counts.keys()-set(keys))
        repeated = sorted(k for k in keys if counts[k] > 1)
        raise ValueError(f'Use exact coverage keys. Missing: {missing}; extra keys: {unexpected}; duplicates: {repeated}.')
    if stage=='committee':
        if x['status'] in REVIEWED and set(x['scores'])!=set(keys):
            raise ValueError('Incomplete rating decision')
        if x['supplementalCodes'] and (x['status']!='REVISE' or
                set(x['supplementalCodes'])-OFFICIAL_CAT.keys()):
            raise ValueError('Supplemental codes require REVISE and first-party allowlist membership')

    return x

class Session:
    repair_limits = {'committee': 2, 'risk': 3}

    def __init__(self,r,save,model,cancel):
        self.r,self.save,self.model,self.cancel=r,save,model,cancel
        self.lock=threading.RLock()
        self.a=r['artifacts']
        self.p=r['profile']
        self.universe=research_coverage(self.p, active=r.get("methodology")==ACTIVE_METHODOLOGY)
        self.keys,self.withheld=split_coverage(self.universe,self.a.get("lookup"))
    def check(self):
        if self.cancel.is_set():raise InterruptedError
        if time.time()>self.r['deadline']:raise ValueError('Time budget exhausted')
    def event(self,msg):
        with self.lock:
            self.r['events'].append(dict(time=now().isoformat(),stage=self.r['stage'],message=msg))
            self.save(self.r)
    def instructions(self, stage, tool):
        return system(stage, tool)

    def calls_used(self):
        return sum(call.get("attemptsUsed", 1) for call in self.r["calls"])

    def ask(self,stage,data,tool=None, *, phase=None, schema=None, validator=None):
        sys=self.instructions(stage, bool(tool))
        with self.lock:
            self.check()
            r=self.r
            remaining = r['budget'] - self.calls_used()
            deadline = r['deadline']
            if stage == "risk" and r.get("methodology") == "3.0-autonomous":
                remaining -= 1  # Reserve one call for synthesis if analysis falls back.
                deadline -= 60  # Leave time for synthesis.
            if remaining<=0:raise ValueError('Call budget exhausted')
            role = "Investment Risk Analyst" if stage == "risk" and r.get("methodology") == "3.0-autonomous" else ROLES[stage]
            rec=dict(role=role,stage=stage,kind='function' if tool else 'research',
                     inputHash=digest(data),promptHash=digest(sys),time=now().isoformat(),status='submitted')
            r['calls'].append(rec)
            self.event(role+' · '+rec['kind']+' submitted')
        started = time.monotonic()
        limit = 384 if tool or phase == 'search' else (2400 if r.get('methodology') == '3.0-autonomous' else 6500) if stage=='assets' else 3200 if stage=='macro' else 1800
        try:
            if isinstance(self.model, Ark):
                out,info=self.model.for_stage(stage).ask(sys,data,limit,tool,stage=phase or stage,deadline=deadline,
                                        max_attempts=remaining,schema=schema,validator=validator)
            else:
                out,info=self.model.ask(sys,data,limit,tool)
                if validator:
                    out = validator(out)
        except ArkUnavailable as exc:
            with self.lock:
                rec.update(status='failed',errorCode=exc.code,durationSeconds=round(time.monotonic()-started,3),
                           attemptsUsed=sum(not a.get('skipped') for a in exc.attempts),
                           fallbackAttempts=exc.attempts)
                if exc.attempts:
                    rec['model']=exc.attempts[-1]['model']
                self.event(f'{exc.code} · {exc}')
            label = role
            reason = "timed out" if exc.code == "TIMEOUT" else str(exc)
            raise RuntimeError(f'{label}: {reason}. Resume from {stage}. [{exc.code}]') from None
        except ValueError:
            with self.lock:
                rec.update(status='failed',errorCode='SCHEMA_ERROR',durationSeconds=round(time.monotonic()-started,3))
                self.event('SCHEMA_ERROR · model response failed validation')
            raise
        except Exception:
            with self.lock:
                rec.update(status='failed',errorCode='TRANSPORT_ERROR',durationSeconds=round(time.monotonic()-started,3))
                self.event('TRANSPORT_ERROR · model call failed')
            raise RuntimeError(f'{stage}: model transport failed. Resume from {stage}.') from None
        with self.lock:
            rec.update(info,status='received',elapsedSeconds=round(time.monotonic()-started,3))
            self.check()
        return out
    def lookup(self):
        active=self.r.get('methodology')==ACTIVE_METHODOLOGY
        catalog=OFFICIAL_CAT if active else CAT
        def worker(role):
            key=role+'Request'
            if key in self.a:return self.a[key]
            tool=ROOT/(role+('-v1' if active else '')+'.json')
            allowed=json.loads(tool.read_text())[0]['parameters']['properties']['codes']['items']['enum']
            from .quality import choose_codes
            def retry(owner):
                with self.lock:self.event('Revision required · '+owner+' must use permitted series')
            codes=choose_codes(self.ask,role,tool,allowed,self.a['plan'][role],catalog,retry)
            with self.lock:
                self.a[key]=codes
                self.event(role+' selected '+', '.join(codes))
            return codes
        with ThreadPoolExecutor(2) as pool:requests=list(pool.map(worker,['macro','assets']))
        self.check()
        allowed=set()
        for role in ('macro','assets'):
            allowed.update(json.loads((ROOT/(role+'.json')).read_text())[0]['parameters']['properties']['codes']['items']['enum'])
        requested=requests[0]+requests[1]
        if active:
            codes=list(dict.fromkeys([*requested,*BUNDLES]))
            observations=external_observations(requested)
        else:
            codes=supplement(self.p['country'],self.universe,allowed.intersection(CAT),requested)
            observations=collect(codes)
        ids=sorted(check_evidence(observations,now(),external=active))
        self.r['tools'].append(dict(tool='lookup',requested=requests,supplemental=[k for k in codes if k not in requested],returned=ids,time=now().isoformat()))
        if (len(ids)<2 if active else len(ids)<4 or any(not set(group)&set(ids) for group in requests)):
            raise RuntimeError('Insufficient fresh public observations')
        return observations
    def research(self,stage):
        a,p=self.a,self.p
        active=self.r.get('methodology')==ACTIVE_METHODOLOGY
        if active and 'lookup' in a:
            check_evidence(a['lookup'],now(),external=True)
            self.keys,self.withheld=split_coverage(self.universe,a['lookup'])
        facts=[{k:v for k,v in x.items() if k in ('id','indicator','unit','date','previousDate','value','previous','source','originalSeries','frequency','releaseDate','retrieved','provenance','url')}
               for x in a.get('lookup',[]) if x['status']=='observed']
        payload=dict(date=self.r['created'][:10],profile={k:p[k] for k in ('country','risk','horizon','classes','exclude','method')},
                     liquidityRequired=bool(p['reserve'] or p['liquidity']),goalBand='higher' if p['target']>.08 else 'standard',lossScreen=p['loss'] is not None,
                     coverage=self.keys,coveragePolicy=review_policy(self.withheld),observations=facts,observedChanges=derived(a.get("lookup",[])),requiredFields=spec(SCHEMA[stage]),
                     format='All fields required. Text strings 3-350 chars. evidence arrays of exact indicator codes. scores object keyed by coverage. Keep each asset text under twelve words. No numerical claims.')
        if active:
            payload['availability']=sorted(OFFICIAL_CAT.keys()-{v['id'] for v in facts})
            payload['scopeNotes']='Use the eligible observations and per-asset evidence scopes. Disclose absent regions. No fabricated values or rankings. UST refers only to the IEF sleeve; never carry it over to global Government. USD Cash can assess opportunity cost, never actual investor cash return.'
        for k in dict(plan=[],macro=['plan'],assets=['plan','macro'],committee=['plan','macro','assets'],
                      strategist=['macro','assets','committee'],risk=['macro','assets','committee','strategist'],
                      report=['macro','assets','committee','strategist','risk'])[stage]:
            payload[k]=a[k]
        if active and 'assets' in payload:
            # Decision makers receive validated scores. The analyst's pre-validation
            # proposal stays in the local audit trail.
            book = payload['assets']
            views = []
            for asset_view in book['views']:
                view = {key: value for key, value in asset_view.items() if key != 'ratingAudit'}
                quality = dict(view.get('quality', {}))
                withheld = quality.pop('ratingWithheld', None)
                if withheld:
                    view['validationNote'] = withheld['reason']
                view['quality'] = quality
                views.append(view)
            payload['assets'] = dict(book, views=views)
        if stage=='strategist':
            payload['format']+=' No digits, percent signs or numbers in rationale. Acknowledge risk, mandate cash floor, possible shortfall and any requested remediation qualitatively. If score evidence is weak reduce intensity. Never claim a guaranteed outcome.'
        if stage=='report':
            payload['format']+=' No numerical or percentage claims or weights. Only qualitative conclusions. See local table for facts.'
        if stage in ('risk','strategist','report'):
            payload.update(review_scope(p["classes"],p["exclude"]))
            payload['mandateRules']='The ceiling applies ONLY to model annual portfolio volatility. Review current positioning and forward scenarios. Never veto based on historical drawdown. The optional loss screen applies only to modeled scenarios. Review concentrations separately. Investor may request a high cash reserve. Goal is a feasibility question. Identify significant adverse risk independently.'
            payload['scope']='Licensed portfolio details withheld. Audit public research, proposed directions and mandate only. Local gates exclusively handle private financial risks.' if p['mode']=='market' else 'Simulated risk panel, no claim of current performance.'
            if p['mode']=='demo':
                payload['requestedCashFloor']=max(p['liquidity'],p['reserve'])
                if stage!='strategist':
                    audit=dict(a['portfolio']['audit'])
                    audit['annualVolatilityCeiling']=audit.pop('cap')
                    payload['simulation']=audit
                    payload["simulationRules"]=simulated_limits(p,a["portfolio"])
        if stage in ('macro','committee'):
            payload['format']+=' cycle MUST be exactly one lowercase string: growth, slowdown, balanced.'
        if self.r['repairs'] and stage not in ('committee','risk','report'):
            payload['repair']={k:v for k,v in self.r['repairs'][-1].items() if k in ('problem','evidence','requiredRepair','owner','acceptance')}
        payload['format']+=' Replace field types with content. Only keys in requiredFields, no extra keys. Enum arrays mean choose ONE literal. Evidence must always be a list of exact indicator IDs, not a single string. Use 3-350 chars per text field.'
        if stage=='plan':
            payload['format']='Exactly {"focus":"brief mandate","macro":"assign a macro question","assets":"assign an asset question"}. Three strings only, no additional keys.'
        if stage=='strategist':
            payload['format']+=' Output ONLY {"tool":"optimize","intensity":"half","rationale":"brief English reason"}. intensity must be full or half or neutral. Explain in fewer than fifty words. Identify a committee-approved underweight or neutral funding sleeve in the rationale when available. Keep strategic weights when funding is unavailable. Address prior findings.'
        if stage=='assets':
            payload['gaps']={k:v['missingDirect'][:2] for k,v in json.loads((ROOT/'catalog.json').read_text()).items() if k in self.keys}
            payload['permittedEvidence']=sorted(v['id'] for v in facts)
            fields=payload['requiredFields']['views'][0]
            del fields['evidence'],fields['contrary']
            fields['signals']='object mapping each relevant observed ID to support or counter'
            payload['format']='Return JSON with views and scenarios. Copy each asset key verbatim from coverage, one row for every key including null scores. UST and Government are distinct rows when both appear. Each text 3-8 words. Each signals is a JSON object. For missing evidence set score null, signals {}, and describe the gap. Give support only when a matching observation is present. Add counter entries for opposing indications when observed. Keys only from permittedEvidence. No separate evidence or contrary fields. Only assess the requested asset classes. Scope proxy views to documented transmission channels and disclose missing direct inputs. Never claim local fundamentals from US data. No unsupported valuations. Apply repair instructions to scores. score is an integer -2 to 2, or null (not rated) when evidence is insufficient for that class; use null, never 0, for an unrated class. Neutral 0 requires sufficient evidenced quality; otherwise mark null.'
            payload['evidenceCoverage']={
                k: summarize_scope(k,a['lookup'],self.r['created'][:10],p['country'],scoped=active)
                for k in self.keys
            }
            payload['format'] += ' Set ratingBasis to TACTICAL for bounded direct evidence or FUNDAMENTAL for valuation and earnings. Use MACRO_ONLY or NOT_RATED with null. Numeric scores require direct cited support in this scope. Use null for macro-only or insufficient evidence. Include contextual citations separately as research rationale. UST requires DGS2 and DGS10 as support plus same-date DGS5, DGS3MO or DFII10 as support or counter. USD Cash requires DGS3MO as support and headline or core CPI as support or counter. Use scores from -1 to 1 for these two scoped views. Explain tradeoffs; do not equate the cash proxy with earned return.'
            payload['exampleSignals']={payload['permittedEvidence'][0]:'support',payload['permittedEvidence'][1]:'counter'}
        if stage=='macro':
            payload['format'] += ' Follow observedChanges. When unemployment falls, do not describe observed jobs or growth weakness based on that indicator. Place unsupported downside hypotheses only in the bear scenario.'
        if stage=='committee':payload['format']+=' scores is an object mapping ONLY every class coverage key to the integer proposed in views, or null where the view is marked not rated. A null score is explicit insufficient evidence, distinct from evidenced Neutral 0. PASS or PASS_WITH_LIMITATIONS must keep the validated scores including nulls. Use PASS_WITH_LIMITATIONS when unavailable direct evidence is adequately disclosed. A scope-qualified TACTICAL view is an eligible bounded departure from strategic weights. Do not require a fundamental rating for that view. An eligibility adjustment only withholds the score. Still require revision for unsupported narrative conclusions; if inconsistent or unsupported request REVISE. supplementalCodes may request up to four useful unobserved allowlisted codes on REVISE, otherwise [].'
        if stage=='committee':
            checked={v['id'] for v in a.get('lookup', [])}
            payload['supplementalAllowlist']=sorted(FIRST_PARTY_CAT.keys()-checked)
            payload['format'] += ' Only supplementalAllowlist may be requested. Disclose unavailable evidence for null ratings without requesting it again.'
        if stage in ('committee','risk'):payload['format']+=' owner is always one of macro, assets, strategist even on PASS. Prioritize the actual responsible author. repair string "none" for PASS.'
        if stage in ('committee','risk') and self.r['repairs']:
            payload['review']={'instruction':'Explicitly check the requested correction in current artifacts and explain resolution in reason. REVISE or BLOCKED if unresolved.', 'finding':payload['repair'] if 'repair' in payload else {k:self.r['repairs'][-1][k] for k in ('problem','requiredRepair','evidence')}}
        for attempt in range(2):
            try:
                response=self.ask(stage,payload)
                ids={v['id'] for v in facts}
                if stage=='assets':response=decode_evidence(response,ids)
                x=validate(stage,response,ids,self.keys)
                if stage=='committee' and set(x['supplementalCodes'])-set(payload['supplementalAllowlist']):
                    raise ValueError('Supplement unavailable. Use no supplemental codes outside the current allowlist. Review existing evidence and disclose gaps for null scores.')
                if stage=='assets':
                    for view in x['views']:
                        view['quality']=assess(view,a['lookup'],self.r['created'][:10],scoped=active)
                        review_proposed_rating(view,a['lookup'],self.r['created'][:10],p['country'],scoped=active)
                    check_ratings(x['views'])
                check_revision(stage,x,self.r['repairs'],digest)
                if stage=='macro':check_macro(x,a['lookup'])
                if stage=='committee' and x['status'] in REVIEWED:
                    if x['scores']!={v['asset']:v['score'] for v in a['assets']['views']} or x['cycle']!=a['macro']['cycle']:
                        raise ValueError('PASS must confirm proposed scores and cycle exactly. Otherwise REVISE.')
                return x
            except (RuntimeError,ValueError) as err:

                reason=str(err)[:155] if type(err)==ValueError else 'Model or schema failure. Return complete JSON.'
                if isinstance(err,ValueError) and "budget exhausted" in str(err):raise
                if isinstance(err,ValidationError):
                    reason=str([(e['loc'],e['type']) for e in err.errors()[:4]])[:190]
                if reason=='Unsupported projection or link':reason='Remove all numbers, percentages, URLs and guarantees from prose.'
                if attempt:raise RuntimeError('Handoff '+stage+' · '+reason) from None
                payload['correction']=reason
                self.event('Retry · '+reason)
    def call(self,stage):
        self.check()
        if stage in self.a:return self.a[stage]
        self.r['stage']=stage
        self.event('Working')
        if stage=='lookup':out=self.lookup()
        elif stage=='portfolio':
            from .finance import construct
            from gai.daily import daily
            s,_=daily.case(self.p['country'],self.p['mode'])
            if s['hash']!=self.r['snapshot']:raise ValueError('Snapshot changed. Start a new study.')
            out=construct(self.p,s,self.a)
            self.r['tools'].append(dict(tool='optimize',time=now().isoformat(),digest=digest(out)))
        else:out=self.research(stage)
        self.check()
        self.a[stage]=out
        self.r['completed'].append(stage)
        self.event('Checkpoint · '+(out.get('status','accepted') if isinstance(out,dict) else 'observations checked'))
        return out
    def repair(self,stage,v,invalidate):
        notice=packet(self.r,stage,v)
        notice['owner']=invalidate[0]
        notice['artifactId']=invalidate[0]
        notice['superseded']={k:digest(self.a[k]) for k in invalidate if k in self.a}
        self.r['repairs'].append(notice)
        if stage=='committee' and v.get('supplementalCodes'):
            existing = {row['id']:row for row in self.a['lookup']}
            attempted = {code for entry in self.r['tools'] if entry['tool']=='research-supplement'
                         for code in entry['requested']}
            codes = [code for code in dict.fromkeys(v['supplementalCodes'])
                     if existing.get(code, {}).get('status')!='observed' and code not in attempted]
            if not codes:
                raise ValueError('Requested supplemental observations already checked')
            added = [row for row in external_observations(codes) if row['id'] in codes and row['status']=='observed']
            check_evidence(added, now(), external=True)
            self.r['tools'].append(dict(tool='research-supplement', requested=codes,
                                       returned=[row['id'] for row in added], time=now().isoformat()))
            if not added:
                self.event('Supplement unavailable · no new evidence')
                raise ValueError('No new observations for requested mandatory supplement')
            existing.update({row['id']:row for row in added})
            self.a['lookup'] = list(existing.values())
            self.event('Supplement validated · '+', '.join(row['id'] for row in added))
        for k in invalidate:
            self.a.pop(k,None)
            if k in self.r['completed']:self.r['completed'].remove(k)
        self.event('Revision required · '+notice['owner'])
