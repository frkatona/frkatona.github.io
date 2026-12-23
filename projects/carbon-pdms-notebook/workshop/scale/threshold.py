"""Optical-depth sweep. Find the least absorptance yielding gel within the model envelope."""
from film import *
from scipy.optimize import brentq
from cure import threshold,OUT
import csv
def time_kernels(n,h,dt=.2,nq=72):
    # Map unit power absorbed in each of n film layers to peak-axis temperature history.
    t=np.arange(round(60/dt)+1)*dt
    C,d,b,k,s,ht,hb=layer(n,h)
    response_matrix=np.zeros((n,t.size))
    for q,weight in zip(*gaussian(nq)):
        l,V=eigh_tridiagonal(d+q*q*k,b)
        E=V/np.sqrt(C[:,None])
        response_matrix+=weight*(E[:n]*(s[0]@E))@integral(l,t)
    return t,response_matrix
def calculate(n,h,dt,nq):
    t,A=time_kernels(n,h,dt,nq)
    def surface(F):
        return ambient+3.5e4*F*(profile(n,-np.log1p(-F/.95))[:n]@A) if F>0 else np.full_like(t,ambient)
    def objective(F):return rheology(t,surface(F))[1][-1]-threshold
    limit=.949999
    if surface(limit).max()>130:limit=brentq(lambda x:np.max(surface(x))-130,0,limit)
    assert abs(max(surface(.35))-max(float(r['peak_surface_C']) for r in csv.DictReader((OUT/'film.csv').open())
              if r['case']=={None:'fixed_back',10:'weak_sink',250:'reference'}[h] and r['beam']=='stationary' and r['absorptance']=='0.35'))<.05
    F=brentq(objective,0,limit) if objective(limit)>=0 else None
    Cgoal=(brentq(lambda f:thermal(t,surface(f))[-1]-.30,0,limit)
           if thermal(t,surface(limit))[-1]>=.30 else None)
    return dict(thermal_30pct_fraction=Cgoal,h_back=h if h else 'fixed',layers=n,maximum_tested_fraction=limit,
       maximum_surface_C=max(surface(limit)),max_R=rheology(t,surface(limit))[0][-1],
       required_absorption=F,required_mu_per_mm=-np.log1p(-F/.95)/.2 if F else None,
       peak_when_gels_C=max(surface(F)) if F else None,C_when_gels=thermal(t,surface(F))[-1] if F else None)
if __name__=='__main__':
    rows=[calculate(n,h,dt,q) for h in (10,250,None) for n,dt,q in [(16,.2,76),(40,.1,108)]]
    save('thresholds.csv',rows)
    print(*rows[1::2],sep='\n')
