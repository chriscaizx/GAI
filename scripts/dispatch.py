"""Development only. Explicit public task packets, never customer payloads."""
from pathlib import Path
import json, os, hashlib, subprocess, datetime, sys
def run(job):
    d=Path('docs/evidence/jobs')
    p=d/(job+'.txt')
    model='doubao' if job.startswith('ui') else 'kimi'
    ep=os.environ['GAI_'+model.upper()+'_EP']
    env={k:os.environ[k] for k in ['PATH','HOME','TMPDIR','LANG'] if k in os.environ}
    env.update(VE_CALLER_TYPE='ai_agent',VE_CALLER_NAME='codex',VE_SKILL_NAME='volcengine-ark')
    rec=dict(job=job,worker=model,start=str(datetime.datetime.now(datetime.timezone.utc)))
    try:
        r=subprocess.run(['ve','arkcli','+chat','--model',ep,'--thinking','disabled','--max-output-tokens','8500','--format','json','--no-progress',p.read_text()],capture_output=True,env=env,timeout=300)
        rec['exit']=r.returncode
        if r.returncode: print(job,'CLI failed',flush=True);return
        x=json.loads(r.stdout)
        if x.get('status') != 'completed' or not (x.get('model') == 'kimi-k3-1-pro-261024' if model == 'kimi' else (x.get('model') or '').startswith('doubao-')):
            raise ValueError('Unexpected provider response')
        raw=x.get('content','')
        rec.update(model=x.get('model'),status=x.get('status'),tokens=x.get('usage',{}).get('total_tokens'),sha256=hashlib.sha256(raw.encode()).hexdigest())
        Path('runtime',job+'.out').write_text(raw)
    except Exception as e:rec['error']=type(e).__name__
    finally:
        rec['end']=str(datetime.datetime.now(datetime.timezone.utc))
        (d/(job+'.json')).write_text(json.dumps(rec,indent=2)+'\n')
        print(rec,flush=True)
if __name__=='__main__':
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(4) as ex:list(ex.map(run,sys.argv[1:]))
