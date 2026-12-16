"""The only model boundary. Never include the raw run, amounts or private metrics."""
import hashlib, json, threading, os, re, time
from datetime import datetime, timezone, timedelta
from concurrent.futures import ThreadPoolExecutor
from pydantic import ValidationError
from .roles import ROOT,system,SCHEMA,ROLES,Book
from .contracts import View
from .graph import packet
from .guard import check_evidence,derived,check_macro
from .feeds import collect, CAT
from gai.registry import CLASS, EQUITIES

def now():return datetime.now(timezone.utc)
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,allow_nan=False).encode()).hexdigest()
def coverage(p):
    return list(dict.fromkeys(CLASS))+[i for i in EQUITIES if i not in p['exclude'] and 'Equity' in p['classes']]

def spec(cls):
    props=cls.model_json_schema()['properties']
    return {k:v.get('enum',v.get('const',v.get('type'))) for k,v in props.items()} | (
        {'views':[spec(View)]} if cls is Book else {})
def validate(stage,out,ids,keys):
    x=SCHEMA[stage].model_validate(out).model_dump()
    for obj in x.get('views',[x]):
        if 'evidence' in obj and not set(obj['evidence'])<=ids:raise ValueError('Unknown evidence ID')
        for key,v in obj.items():
            if isinstance(v,str) and key!='asset' and re.search(r'\d+\.?\d*\s*%|guaranteed|risk.free profit|https?://',v,re.I):
                raise ValueError('Unsupported projection or link')
    if stage=='assets' and sorted(a['asset'] for a in x['views'])!=sorted(keys):
        raise ValueError('Each coverage key must appear exactly once')
    if stage=='committee' and x['status']=='PASS' and set(x['scores'])!=set(keys):
        raise ValueError('Incomplete rating decision')
    return x

class Session:
    def __init__(self,r,save,model,cancel):
        self.r,self.save,self.model,self.cancel=r,save,model,cancel
        self.lock=threading.RLock()
        self.a=r['artifacts']
        self.p=r['profile']
        self.keys=coverage(self.p)
    def check(self):
        if self.cancel.is_set():raise InterruptedError
        if time.time()>self.r['deadline']:raise ValueError('Time budget exhausted')
    def event(self,msg):
        with self.lock:
            self.r['events'].append(dict(time=now().isoformat(),stage=self.r['stage'],message=msg))
            self.save(self.r)
    def ask(self,stage,data,tool=None):
        sys=system(stage,bool(tool))
        with self.lock:
            self.check()
            r=self.r
            if len(r['calls'])>=r['budget']:raise ValueError('Call budget exhausted')
            rec=dict(role=ROLES[stage],stage=stage,kind='function' if tool else 'research',
                     inputHash=digest(data),promptHash=digest(sys),time=now().isoformat(),status='submitted')
            r['calls'].append(rec)
            self.event(ROLES[stage]+' · '+rec['kind']+' submitted')
        try:
            out,info=self.model.ask(sys,data,256 if tool else 5600 if stage=='assets' else 1500,tool)
        except Exception:
            with self.lock:
                rec.update(status='failed')
                self.event('Model or JSON error')
            raise RuntimeError('Model unavailable or unreadable response') from None
        with self.lock:
            rec.update(info,status='received')
            self.check()
        return out
    def lookup(self):
        def worker(role):
            key=role+'Request'
            if key in self.a:return self.a[key]
            tool=ROOT/(role+'.json')
            allowed=json.loads(tool.read_text())[0]['parameters']['properties']['codes']['items']['enum']
            out=self.ask(role,dict(task=self.a['plan'][role],available={k:CAT[k][0] for k in allowed},
                                    instruction='Choose all relevant series, including cross-border transmission.'),tool)
            codes=out['codes']
            if not codes or not set(codes)<=set(allowed):raise ValueError('Tool outside approved catalog')
            with self.lock:
                self.a[key]=codes
                self.event(role+' selected '+', '.join(codes))
            return codes
        with ThreadPoolExecutor(2) as pool:requests=list(pool.map(worker,['macro','assets']))
        self.check()
        observations=collect(requests[0]+requests[1])
        ids=sorted(check_evidence(observations,now()))
        self.r['tools'].append(dict(tool='lookup',requested=requests,returned=ids,time=now().isoformat()))
        if len(ids)<4 or any(not set(group)&set(ids) for group in requests):
            raise RuntimeError('Insufficient fresh public observations')
        return observations
    def research(self,stage):
        a,p=self.a,self.p
        facts=[{k:v for k,v in x.items() if k in ('id','indicator','unit','date','previousDate','value','previous')}
               for x in a.get('lookup',[]) if x['status']=='observed']
        payload=dict(date=self.r['created'][:10],profile={k:p[k] for k in ('country','risk','horizon','classes','exclude','method')},
                     liquidityRequired=bool(p['reserve'] or p['liquidity']),goalBand='higher' if p['target']>.08 else 'standard',lossScreen=p['loss'] is not None,
                     coverage=self.keys,observations=facts,observedChanges=derived(a.get("lookup",[])),requiredFields=spec(SCHEMA[stage]),
                     format='All fields required. Text strings 3-350 chars. evidence arrays of exact indicator codes. scores object keyed by coverage. Keep each asset text under twelve words. No numerical claims.')
        for k in dict(plan=[],macro=['plan'],assets=['plan','macro'],committee=['plan','macro','assets'],
                      strategist=['macro','assets','committee'],risk=['macro','assets','committee','strategist'],
                      report=['macro','assets','committee','strategist','risk'])[stage]:
            payload[k]=a[k]
        if stage=='strategist':
            payload['format']+=' No digits, percent signs or numbers in rationale. Acknowledge risk, mandate cash floor, possible shortfall and any requested remediation qualitatively. If score evidence is weak reduce intensity. Never claim a guaranteed outcome.'
        if stage=='report':
            payload['format']+=' No numerical or percentage claims or weights. Only qualitative conclusions. See local table for facts.'
        if stage in ('risk','strategist','report'):
            payload['mandateRules']='The ceiling applies ONLY to model annual portfolio volatility. Review current positioning and forward scenarios. Never veto based on historical drawdown. The optional loss screen applies only to modeled scenarios. Review concentrations separately. Investor may request a high cash reserve. Goal is a feasibility question. Identify significant adverse risk independently.'
            payload['scope']='Licensed portfolio details withheld. Audit public research, proposed directions and mandate only. Local gates exclusively handle private financial risks.' if p['mode']=='market' else 'Simulated risk panel, no claim of current performance.'
            if p['mode']=='demo':
                payload['requestedCashFloor']=max(p['liquidity'],p['reserve'])
                if stage!='strategist':
                    audit=dict(a['portfolio']['audit'])
                    audit['annualVolatilityCeiling']=audit.pop('cap')
                    payload['simulation']=audit
        if stage in ('macro','committee'):
            payload['format']+=' cycle MUST be exactly one lowercase string: growth, slowdown, balanced.'
        if self.r['repairs'] and stage not in ('committee','risk','report'):
            payload['repair']={k:v for k,v in self.r['repairs'][-1].items() if k in ('problem','evidence','requiredRepair','owner','acceptance')}
        payload['format']='Replace field types with content. Only keys in requiredFields, no extra keys. Enum arrays mean choose ONE literal. Evidence must always be a list of exact indicator IDs, not a single string. Use 3-350 chars per text field.'
        if stage=='plan':
            payload['format']='Exactly {"focus":"brief mandate","macro":"assign a macro question","assets":"assign an asset question"}. Three strings only, no additional keys.'
        if stage=='strategist':
            payload['format']+=' Output ONLY {"tool":"optimize","intensity":"half","rationale":"brief English reason"}. intensity must be full or half or neutral. Explain in fewer than fifty words. Address any prior finding based on actual mandate rules.'
        if stage=='assets':
            payload['format']+=' One object per coverage key in views. asset is the exact key. evidence is list of codes. score is an integer. Use 3 to 9 words per string except asset and evidence. Regional views need direct evidence. Treat FX transmission as tentative. DM means Canada, EU euro area, EM emerging ex China.'
        if stage=='committee':payload['format']+=' scores is an object mapping every coverage key to the integer proposed in views. If inconsistent request REVISE.'
        if stage in ('committee','risk'):payload['format']+=' owner is always one of macro, assets, strategist even on PASS. Prioritize the actual responsible author. repair string "none" for PASS.'
        if stage in ('committee','risk') and self.r['repairs']:
            payload['review']='Fresh re-review. Evaluate only current artifacts. The older version was discarded.'
        for attempt in range(2):
            try:
                x=validate(stage,self.ask(stage,payload),{v['id'] for v in facts},self.keys)
                if stage=='macro':check_macro(x,a['lookup'])
                if stage=='committee' and x['status']=='PASS':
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
        notice['superseded']={k:digest(self.a[k]) for k in invalidate if k in self.a}
        self.r['repairs'].append(notice)
        for k in invalidate:
            self.a.pop(k,None)
            if k in self.r['completed']:self.r['completed'].remove(k)
        self.event('Revision required · '+notice['owner'])
