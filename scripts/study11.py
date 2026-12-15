"""Opt-in synthetic agent proof only. No licensed data path."""
import json, tempfile, sys
from pathlib import Path
from scripts.compare11 import example
from gai.engine import solve
from gai.daily import demo_case
from gai import workflow as wf

def study(online):
    p=dict(example('CN'),risk='Conservative',method='goal',ai=online)
    z=solve(p,demo_case('CN')[0])
    with tempfile.TemporaryDirectory() as d:
        prior=wf.DB
        try:
            wf.DB=d+'/study.sqlite'
            rid=wf.create(z)['id']
            wf.execute(rid,fail_at='risk')
            a=wf.get(rid)
            if a['error']=='fail_at=risk':
                wf.resume(rid)
                wf.execute(rid)
            b=wf.get(rid)
            assert a['z']==b['z']==z
            return dict(input=p,status=b['status'],events=b['events'],reports=b['reports'],hash=wf._hash_z(z))
        finally:wf.DB=prior
if __name__=='__main__':
    online='--live' in sys.argv
    out=study(online)
    print(out['status'],out['events'])
    if '--save' in sys.argv:
        file='study11-live.json' if online else 'study11-local.json'
        Path('docs/evidence',file).write_text(json.dumps(out,indent=2)+'\n')
