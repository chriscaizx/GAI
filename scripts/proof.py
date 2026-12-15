"""Exercise interrupted agent handoffs on a synthetic, anonymous example."""
from gai import workflow as wf
from gai.engine import solve
from gai.data import snapshot
from pathlib import Path
import json,sys,tempfile
def proof(live=False):
    p=dict(country='CN',capital=100000,target=.12,risk='Moderate',classes=['Equity','Government','Credit','Gold','REITs','Cash'],exclude=[],mode='demo',ai=live)
    z=solve(p,snapshot('CN','demo'))
    rid=wf.create(z)['id']
    wf.execute(rid,fail_at='risk')
    before=wf.get(rid)
    print(before['status'],before['events'],flush=True)
    if before['status']=='PAUSED' and before['error']=='fail_at=risk':
        wf._known_good_z.clear()
        wf.resume(rid)
        wf.execute(rid)
    after=wf.get(rid)
    print(after['status'],after['events'],flush=True)
    assert before['z']==after['z']==z
    assert after['status']=='COMPLETED' and len(after['reports'])==4
    assert list(before['reports'])==['market','strategy']
    assert all(after['reports'][k]==v for k,v in before['reports'].items())
    return dict(input=p,id=rid,paused=before['events'],final=after['events'],reports=after['reports'],unchanged=wf._hash_z(z))
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d:
        wf.DB=d+'/demo.sqlite'
        out=proof('--live' in sys.argv)
        if '--save' in sys.argv:
            Path('docs/evidence/'+('live' if '--live' in sys.argv else 'local')+'.json').write_text(json.dumps(out,indent=2)+'\n')
