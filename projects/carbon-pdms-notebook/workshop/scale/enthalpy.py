"""Revisit the pulse experiment with temperature-dependent carbon heat storage.
Same heat at fixed isolated-equivalent K as the previous linear model. Capacity is
scaled to equal 1.40 MJ/m3/K at 300 K, varying as the JANAF graphite Cp ratio.
"""
from cure import save,OUT
import csv,numpy as np
from scipy.integrate import solve_ivp,cumulative_trapezoid,trapezoid
from scipy.sparse import diags
from scipy.special import erf
def read(name):
    with (OUT.parent/name).open() as f:return list(csv.DictReader(f))
T,cp=np.loadtxt(OUT.parent/'phonons/janaf_graphite_cp.csv',delimiter=',',skiprows=1,unpack=True)
cp=cp[T>=300];T=T[T>=300];cp=cp/cp[0]
H=cumulative_trapezoid(cp,T,initial=0)
def inv(h):
    # Invert the integral of piecewise linear relative heat capacity.
    i=np.clip(np.searchsorted(H,h)-1,0,len(H)-2)
    b=(cp[i+1]-cp[i])/(T[i+1]-T[i])
    return T[i]-300+2*(h-H[i])/(cp[i]+np.sqrt(cp[i]**2+2*b*(h-H[i])))
def field(n,g,E,rect,variable,trace=None,history=None):
    radius=30e-9
    f=radius*np.geomspace(1,500,n+1)
    center=(f[1:]+f[:-1])/2
    cap=(4*np.pi/3)*np.r_[radius**3*1.4e6,np.diff(f**3)*1.42e6]
    res=np.diff(-1/np.r_[radius,center])/(4*np.pi*.16)
    res[0]+=1/(4*np.pi*radius**2*g*1.e6)
    h=1.e-9/res
    j=np.searchsorted(center,1.01*radius)
    assert 0<j<len(center)
    ratio=(1/center[j-1]-1/(1.01*radius))/(1/center[j-1]-1/center[j])
    gauss=rect=='gaussian'
    sigma=10/np.sqrt(8*np.log(2))
    center_time=6*sigma
    norm=erf(6/np.sqrt(2))
    def frac(t):return .5+.5*erf((t-center_time)/(np.sqrt(2)*sigma))/norm
    y=np.zeros(n+1)
    if not rect:y[0]=E
    def rhs(t,x,p):
        diff=x[:-1]-x[1:]
        if variable:diff[0]=inv(x[0])-x[1]
        q=diff*h
        v=(np.r_[0.,q]-np.r_[q,0.])/cap
        if gauss and p>0:p=E*np.exp(-.5*((t-center_time)/sigma)**2)/(sigma*np.sqrt(2*np.pi)*norm)
        if trace is not None and p:p=np.interp(t,*trace)
        v[0]+=p
        return v
    pat=diags([1,1,1],[-1,0,1],shape=(n+1,n+1),format='csc')
    peak=0.;tv=[];tips=[];balance=0
    phases=[(0.,10.,E/10),(10.,1e4,0.)] if rect else [(0.,1e4,0.)]
    if gauss:phases=[(0.,2*center_time,1.),(2*center_time,1.e4,0.)]
    if trace is not None:
        tt,rr=trace
        cum=cumulative_trapezoid(rr,tt,initial=0)
        phases=[(a,b,1.) for a,b in zip(tt,tt[1:])]+[(tt[-1],1.e4,0.)]
    for start,end,p in phases:
        ts=np.unique(np.r_[start,start+np.geomspace(1.e-6,end-start,2100),end])
        if trace is not None and p:ts=np.linspace(start,end,101)
        if gauss and p:ts=np.linspace(start,end,5101)
        sol=solve_ivp(rhs,(start,end),y,t_eval=ts,method='BDF',jac_sparsity=pat,rtol=2e-7,atol=1.e-8,args=(p,),max_step=(.15 if gauss and p else np.inf))
        assert sol.success and sol.y[0].max()<=H[-1]
        peak=max(peak,sol.y[0].max())
        tips.extend((1-ratio)*sol.y[j]+ratio*sol.y[j+1])
        tv.extend(ts)
        expected=E*np.minimum(ts/10,1.) if rect else E
        if gauss:expected=E*frac(ts)
        if trace is not None:
            if p:
                i=np.searchsorted(tt,start)
                expected=cum[i]+.5*(rr[i]+np.interp(ts,*trace))*(ts-start)
            else:expected=E
        balance=max(balance,np.max(abs((cap@sol.y)/cap[0]-expected))/E)
        y=sol.y[:,-1]
    assert balance<1.e-5
    if history is not None:history.extend(zip(tv,300+np.asarray(tips)))
    return 300+(inv(peak) if variable else peak),300+max(tips),tv[np.argmax(tips)],balance,trapezoid(tips,tv)
def main():
    ref=read('review/pulse_sensitivity.csv')
    branches={r['branch']:float(r['G_MW_m2K']) for r in ref}
    if (OUT.parent/'joint/windows.csv').exists():
        branches['joint']=float(next(r['G_phase_500'] for r in read('joint/windows.csv') if r['cell']=='pooled' and r['start_ps']=='0' and r['stop_ps']=='80'))
    rows=[]
    for br,g in branches.items():
        for E in (700,1300):
            for box in (False,True,'gaussian'):
                source='Gaussian10ns' if box=='gaussian' else ('10ns' if box else 'instant')
                core,p,_,balance,area=field(480,g,E,box,False)
                if br!='joint' and box!='gaussian':
                    r=next(r for r in ref if r['branch']==br and int(r['isolated_equivalent_K'])==300+E and r['shells']=='480' and r['source']==source)
                    assert abs(p-float(r['probe_peak_K']))<.03
                core2,p2,t2,balance2,area2=field(480,g,E,box,True)
                _,p3,_,balance3,area3=field(960,g,E,box,True)
                rows.append(dict(branch=br,G=g,label_K=300+E,source=source,constant_peak_core_K=core,
                   variable_peak_core_K=core2,constant_peak_PDMS_K=p,variable_peak_PDMS_K=p2,
                   variable_peak_ns=t2,grid_change_K=p2-p3,relative_energy_error=max(balance,balance2,balance3),area_K_ns=area2,constant_area_K_ns=area,grid_area_change_K_ns=area2-area3))
    save('enthalpy.csv',rows)
    print('max change, energy error',max(abs(r['grid_change_K']) for r in rows),max(r['relative_energy_error'] for r in rows))
if __name__=='__main__':main()
