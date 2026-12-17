"""Outbound-only public demo host. No inbound port or access to private studies."""
import fcntl, json, os, re, sqlite3, sys, time
from pathlib import Path
import urllib3

BASE=Path(__file__).resolve().parents[1]
HOST="https://global-allocation-ai.vigilantnectarine64.chatgpt.site"
ROOT=BASE/'runtime/gateway'
CAP=120
HOLD=ROOT/'provider.paused'
NOTICE='DeepSeek provider usage limit reached. Please use Quantitative baseline or Offline replay.'

def reserve(db):
    with db:
        if db.execute('update pool set spent=spent+1 where spent<?',(CAP,)).rowcount!=1:
            raise RuntimeError("Shared model allowance exhausted")

def connect():
    db=sqlite3.connect('pool.sqlite',timeout=10)
    with db:
        db.execute('create table if not exists pool(id integer primary key check(id=1), spent integer not null)')
        db.execute('insert or ignore into pool values (1,0)')
        db.execute('create table if not exists ownership(run text primary key, owner text, created int)')
    return db

def boot():
    os.umask(0o077)
    os.chdir(ROOT)
    lock=open('running.lock','a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    for name in list(os.environ):
        if name.startswith(('IFIND','GAI_')) and name != 'GAI_KIMI_EP':os.environ.pop(name)
    if not re.fullmatch('ep-[a-z0-9-]+',os.environ.get('GAI_KIMI_EP','')):sys.exit('Endpoint not configured')
    sys.path.insert(0,str(BASE))
    from gai.api import ActivePortfolioParams,api_preview
    from gai.desk.official_evidence import REGISTRY
    from gai.desk.routes import RunParams,service
    from gai.desk.model import Ark
    class Limited(Ark):
        def ask(self,*a,**kw):
            if HOLD.exists():raise RuntimeError(NOTICE)
            conn=connect()
            try:reserve(conn)
            finally:conn.close()
            return super().ask(*a,**kw)
    from gai.public_market import schedule,public_market
    schedule()
    service.model=Limited()
    db=connect()
    def dispatch(job):
        owner,path=job['owner'],job['path']
        if not re.fullmatch('[0-9a-f]{64}',owner):return 403,{}
        body=json.loads(job['body'])
        if len(job['body'])>2048 or body.get('mode','demo')!='demo' or body.get('ai'):return 400,{'detail':'Synthetic mode only'}
        if path in ('/api/market','/api/refresh'):
            return 200,public_market.get(force=path=='/api/refresh')
        if path=='/api/preview':return 200,api_preview(ActivePortfolioParams.model_validate(body))
        if ((path=='/api/research/runs' and body) or path.endswith('/resume')) and not all(
            series.public_display for series in REGISTRY.values()
        ):
            return 403, {'detail':'Public AI evidence display is not approved'}
        if HOLD.exists() and ((path=='/api/research/runs' and body) or path.endswith('/resume')):
            return 429,{'detail':NOTICE}
        left=CAP-db.execute('select spent from pool').fetchone()[0]
        if path=='/api/research/runs' and body:
            p=RunParams.model_validate(body)
            if left<9:return 429,{'detail':'Shared AI allowance too low for a new study. Use Offline replay.'}
            if db.execute('select count(*) from ownership where owner=? and created>?',(owner,time.time()-3600)).fetchone()[0]>=2:
                return 429,{'detail':'Two studies per hour. Try again later.'}
            r=service.start(p.model_dump())
            with db:db.execute('insert into ownership values (?,?,?)',(r['id'],owner,int(time.time())))
            return 200,r
        ids={x[0] for x in db.execute('select run from ownership where owner=? and created>?',(owner,time.time()-86400))}
        if path=='/api/research/runs':return 200,[x for x in service.list() if x['id'] in ids]
        m=re.fullmatch('/api/research/runs/([a-f0-9]{32})(?:/(cancel|resume))?',path)
        if not m or m[1] not in ids:return 404,{'detail':'Study unavailable'}
        if m[2]=='resume' and not left:return 429,{'detail':'Shared AI allowance exhausted'}
        return 200,{'resume':service.resume,'cancel':service.cancel,None:service.get}[m[2]](m[1])
    host=HOST.split('//')[1]
    client=urllib3.HTTPSConnectionPool('104.18.23.186',server_hostname=host,assert_hostname=host,timeout=12,retries=False)
    headers={'Host':host,'X-Relay':Path('key').read_text(),'Content-Type':'application/json'}
    pending=[]
    seen={}
    clean=0
    print('Host ready',flush=True)
    while True:
        try:
            now=time.time()
            if now>clean:
                for rid, in db.execute('select run from ownership where created<?',(now-86400,)).fetchall():
                    (service.db.root/(rid+'.json')).unlink(missing_ok=True)
                    with db:db.execute('delete from ownership where run=?',(rid,))
                seen={k:v for k,v in seen.items() if v[0]>now-60}
            response=client.request('POST','/bridge',body=json.dumps(dict(answers=pending,clean=now>clean)),headers=headers,redirect=False)
            if response.status!=200:raise RuntimeError('Relay HTTP '+str(response.status))
            jobs=response.json()
            if now>clean:clean=now+30
            pending=[]
            for j in jobs:
                k=j['id']
                if k not in seen:
                    try:
                        result=dispatch(j)
                        json.dumps(result,allow_nan=False)
                    except ValueError as e:
                        result=(400,{'detail':'Another study is running. Please try again later.' if 'Another study' in str(e) else 'Check preferences, selected assets and risk constraints.'})
                    except Exception:result=(503,{'detail':'Study unavailable'})
                    seen[k]=(now,result)
                pending.append([k,seen[k][1]])
            if not pending:time.sleep(0.7 if service.active else 2)
        except Exception as e:
            print(str(e) if type(e)==RuntimeError else type(e).__name__,flush=True)
            time.sleep(6)
if __name__=='__main__':boot()
