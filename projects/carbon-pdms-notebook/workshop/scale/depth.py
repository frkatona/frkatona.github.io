"""At the surface gel criterion, how far has reaction progressed through the film?
Compare the source-facing surface with the film/silica boundary. Temperatures
above 130 C anywhere disqualify a history for cure reporting.
"""
from threshold import *
from cure import save
def run(n,h,dt,nq):
    t=np.arange(0,60+dt/2,dt)
    C,d,b,k,s,ht,hb=layer(n,h)
    m=np.zeros((2,n,len(t)))
    for q,w in zip(*gaussian(nq)):
        l,V=eigh_tridiagonal(d+q*q*k,b)
        E=V/np.sqrt(C[:,None])
        m+=w*((s[:2]@E)[:,None,:]*E[None,:n,:])@integral(l,t)
    def curve(F):
        if F==0:return np.ones((2,len(t)))*ambient
        return ambient+35000*F*(profile(n,-np.log1p(-F/.95))[:n]@m)
    def obj(F,i):
        return rheology(t,curve(F)[i])[1][-1]-threshold
    row=next(x for x in csv.DictReader((OUT/'thresholds.csv').open()) if x['layers']==str(n) and x['h_back']==str(h or 'fixed'))
    limit=float(row['maximum_tested_fraction'])
    assert np.max(curve(limit))<130.00001
    value=float(row['required_absorption'] or limit)
    a,b=curve(value)
    assert a[-1]>=b[-1]
    if row['required_absorption']:assert abs(obj(value,0))<1e-6
    F=brentq(obj,0,limit,args=(1,)) if obj(limit,1)>=0 else None
    return dict(layers=n,h_back=h or 'fixed',at_surface_gel=bool(row['required_absorption']),absorption=value,
        top_C=a[-1],interface_C=b[-1],R_surface=rheology(t,a)[0][-1],R_interface=rheology(t,b)[0][-1],
        C_interface=thermal(t,b)[-1],max_allowed_A=limit,R_interface_at_limit=rheology(t,curve(limit)[1])[0][-1],
        needed_A_interface_gel=F,surface_when_interface_gels_C=curve(F)[0,-1] if F else None)
if __name__=='__main__':
    save('depth.csv',[run(n,h,dt,q) for h in (10,250,None) for n,dt,q in [(16,.2,76),(40,.1,108)]])
