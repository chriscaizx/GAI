"""Local only. Emit coverage, never prices, levels, returns or tokens."""
from gai.bridge import warm, VERIFIED
from gai.engine import solve
import json
from datetime import datetime,timezone
def verify():
    report={"utc":datetime.now(timezone.utc).isoformat(),**warm()}
    for country,s in VERIFIED.items():
        p=dict(country=country,risk='Moderate',classes=['Equity','Government','Credit','Gold','REITs','Cash'],capital=100000,target=.08,exclude=[],ai=False,mode='market')
        z=solve(p,s)
        assert abs(sum(z['result']['weights'])-1)<1e-8 and z['result']['vol']<=.14000001
        report[country]=dict(months=len(s['dates']),start=s['start_obs'],end=s['end_obs'],columns=len(s['ids']),math='passed')
    return report
if __name__=='__main__':
    try: print(json.dumps(verify(),indent=2))
    except Exception as exc: print(type(exc).__name__,str(exc)[:90] if type(exc) in (ValueError,RuntimeError) else 'transport error');raise SystemExit(1)
