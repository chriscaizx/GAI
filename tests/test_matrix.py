"""Independent policy oracle, deliberately does not use optimizer constants."""
from itertools import product
import numpy as np
from sklearn.covariance import LedoitWolf
from gai.data import snapshot
from gai.optimizer import allocation

def test_policy_grid():
    count=fail=0
    for country in ['CN','US','GB']:
        s=snapshot(country,'demo')
        a=np.array(s['returns'])
        cov=LedoitWolf().fit(a).covariance_*12
        for risk,limit,cap,single in [('Conservative',.08,.3,.35),('Moderate',.14,.6,.45),('Aggressive',.22,.85,.55)]:
            for bits in list(product([0,1],repeat=7))[1:]:
                names='Equity Government Credit Gold Commodities REITs Cash'.split()
                classes=[n for n,x in zip(names,bits) if x]
                p=dict(country=country,risk=risk,classes=classes,exclude=[],capital=1000,target=.1)
                allowed=np.repeat(bits,[7,2,1,1,1,1,1])
                bounds=allowed*np.array([single]*7+[1,1,.3,.2,.05,single,1])
                capacity=sum(bounds[7:12])+bounds[13]+min(cap,sum(bounds[:7])+bounds[12])
                try:w=allocation(p,a.mean(0)*12,cov)
                except ValueError as e:
                    if capacity>=1-1e-10:
                        # Independent minimum variance oracle using a linear feasible start
                        from scipy.optimize import linprog,minimize
                        g=np.r_[np.ones(7),np.zeros(5),1.,0.]
                        b=list(zip(np.zeros(14),bounds))
                        x=linprog(np.zeros(14),[g],[cap],[np.ones(14)],[1],bounds=b,method='highs')
                        assert x.success
                        r=minimize(lambda q:100*q@cov@q,x.x,bounds=b,method='SLSQP',constraints=[dict(type='eq',fun=lambda q:q.sum()-1),dict(type='ineq',fun=lambda q:cap-g@q)],tol=1e-10)
                        assert r.success and r.fun>100*limit**2-1e-9,(country,classes,risk,str(e))
                    fail+=1
                    continue
                assert abs(sum(w)-1)<1e-8 and min(w)>=0 and np.all(w<=bounds+1e-8)
                assert sum(w[:7])+w[12]<=cap+1e-8 and np.sqrt(w@cov@w)<=limit+1e-8
                count+=1
    print('Policy grid:',count,'passed;',fail,'infeasible')
    assert count+fail==1143
