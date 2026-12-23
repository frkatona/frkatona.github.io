"""Transient 3D heat conduction for a Gaussian beam on a laterally infinite bilayer.
Run film.py to regenerate all exposure and convergence tables. Units SI internally.
"""
import os
for flag in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):os.environ[flag]='1'
from cure import save,rheology,thermal,crossing
import numpy as np
from scipy.linalg import eigh_tridiagonal
from scipy.special import j0,roots_legendre
from scipy.signal import fftconvolve
# Top and bottom h are linear coefficients for heat loss to a 25 C bath.
ambient=25.
K1,C1=.16,1.42e6
K2,C2=1.38,2200*772
width=.005
def gaussian(n):
    # Inverse 2D Fourier transform of an exp(-2r²/w²) Gaussian. Integrate
    # over u=(q w)^2/8, q in rad/m. Truncation at 32 discards exp(-32).
    z,wt=roots_legendre(n)
    u=16*(1+z)
    return np.sqrt(8*u)/width,16*wt*np.exp(-u)
def layer(n,h_bottom,film=2.e-4,glass=.001,h_top=10.,uniform=False):
    dz=np.r_[np.full(n,film/n),np.full(2*n,glass/(2*n))]
    k=np.repeat([K1,K1 if uniform else K2],[n,2*n])
    cap=dz*np.repeat([C1,C1 if uniform else C2],[n,2*n])
    res=dz/(2*k)
    f=1/(res[:-1]+res[1:])
    ht=h_top/(1+h_top*res[0])
    hb=1/res[-1] if h_bottom is None else h_bottom/(1+h_bottom*res[-1])
    diagonal=(np.r_[ht,f]+np.r_[f,hb])/cap
    other=-f/np.sqrt(cap[1:]*cap[:-1])
    kplane=k*dz/cap
    # Reconstruct top surface and film/substrate interface from neighboring centers.
    sensor=np.zeros((3,len(dz)))
    sensor[0,0]=1-ht*res[0]
    sensor[1,n-1:n+1]=[res[n],res[n-1]]/(res[n-1]+res[n])
    sensor[2,-1]=1-hb*res[-1]
    return cap,diagonal,other,kplane,sensor,ht,hb
def profile(n,depth):
    # depth is optical thickness mu*d. Relative power, normalized to one.
    a=np.zeros(3*n)
    a[:n]=-np.diff(np.exp(-depth*np.linspace(0,1,n+1)))/(-np.expm1(-depth))
    assert abs(a.sum()-1)<2e-14
    return a
def modes(layer,q,p):
    cap,d,b,k,s,ht,hb=layer
    l,V=eigh_tridiagonal(d+q*q*k,b)
    assert l.min()>0
    E=V/np.sqrt(cap[:,None])
    proj=(s@E)*(E.T@p)
    return l,proj
def integral(l,T):
    return -np.expm1(-l[:,None]*np.atleast_1d(T))/l[:,None]
def energy_check(lay,p,t):
    # q=0 gives the integral over the entire plane. Check 1 unit of input per second.
    C,d,b,k,s,ht,hb=lay
    w,V=eigh_tridiagonal(d,b)
    E=V/np.sqrt(C[:,None])
    f=integral(w,t)[:,0]
    a=E.T@p
    stored=C@E@(a*f)
    losses=(ht*E[0]+hb*E[-1])@(a*(t-f)/w)
    return abs(1-(stored+losses)/t)
def response(n=16,nq=68,dt=.01,h=250,depth=1.,film=.0002,uniform=False):
    lay=layer(n,h,film,h_top=0. if uniform else 10.,uniform=uniform)
    p=profile(n,depth) if not uniform else lay[0]/lay[0].sum()
    error=energy_check(lay,p,60.) if not uniform else 0.
    # Stationary source active for 60 s. Evaluate at the center and one beam radius off axis.
    t=np.arange(round(90/(5*dt))+1)*5*dt
    T=np.zeros((2,3,t.size))
    # Moving source travels from -3 w to +3 w, crossing center at 1.5 s, then switches off.
    # Use the exact response of each mode to a rectangular bin with the spot at its midpoint.
    t2=np.arange(round(8/dt)+1)*dt
    tm=t2[1:]-.5*dt
    dist=(tm-1.5)*.01
    U=np.zeros((2,3,t2.size))
    freq,weights=gaussian(nq)
    for q,ww in zip(freq,weights):
        l,A=modes(lay,q,p)
        H=A@(np.exp(-l[:,None]*np.maximum(0,t-60))*integral(l,np.minimum(60,t)))
        T+=ww*np.array([1.,j0(q*width)])[:,None,None]*H
        ker=(A*integral(l,dt)[:,0])@np.exp(-l[:,None]*t2[:-1])
        line=j0(q*np.hypot(dist[None,:],np.array([0.,width])[:,None]))*(tm<=3.)
        U[:,:,1:]+=ww*fftconvolve(line[:,None,:],ker[None,:,:],axes=-1)[:,:,:len(tm)]
    assert np.min(T)>-1.e-9 and np.min(U)>-1.e-9
    return [(t,T),(t2,U)],error
def test_uniform():
    # Insulate the top and approximate insulation below by h=1e-6.
    # Uniform depth heating in identical materials reduces to the 2D analytic solution.
    (stat,move),_=response(6,86,.01,h=1.e-6,uniform=True)
    t,A=stat
    b=8*(K1/C1)/width**2
    exact=np.log((1+b*np.minimum(t,90))/(1+b*np.maximum(t-60,0)))/(b*C1*.0012)
    assert np.max(abs(A[0,0]-exact))/max(exact)<1.e-6
    u,B=move
    from scipy.integrate import quad
    def ref(x):
        def kernel(y):
            a=1+b*(x-y)
            return np.exp(-2*((y-1.5)*.01/width)**2/a)/a/(C1*.0012)
        return quad(kernel,0,min(x,3),epsabs=1e-13)[0]
    err=max(abs(B[0,0,int(round(x/.01))]-ref(x)) for x in (.75,1.5,2,4,8))/max(B[0,0])
    assert err<1.e-4
    return np.max(abs(A[0,0]-exact))/max(exact),err
def main():
    homog=test_uniform()
    summary=[];series=[];checks=[];cache={}
    # Absorbed fraction and profile shape can be varied independently. The baseline
    # assumes 5% reflection and optical depth giving a film absorptance of 35%.
    D0=-np.log(1-.35/.95)
    cases=[('reference',250,D0,.0002),('weak_sink',10,D0,.0002),('fixed_back',None,D0,.0002),
           ('skin',250,6.,.0002),('thin',250,D0/2,.0001),('thick',250,D0*2,.0004)]
    for case,h,D,f in cases:
        fine,e=response(16,76,.01,h,D,f)
        cache[case]=fine
        for (t,A),mode,power in zip(fine,('stationary','scan'),(3.5,18.)):
            for frac in ([.95*(-np.expm1(-D))] if case in ('thin','thick') else ([.1,.35,.75] if case!='skin' else [.35])):
                T=ambient+A*power*1e4*frac
                top=T[0,0]; under=T[0,1]
                valid=top.max()<=130
                # Scope is the irradiation interval, including the scan wings.
                end=60 if mode=='stationary' else 3
                j=np.argmin(abs(t-end))
                r,H=rheology(t,top)
                g=crossing(t,r,.53) if valid else None
                c=thermal(t,top)
                summary.append(dict(case=case,beam=mode,film_um=round(f*1e6),peak_incident_W_cm2=power,
                    h_back='fixed' if h is None else h,absorptance=round(float(frac),8),optical_depth=D,
                    peak_surface_C=max(top),peak_at_s=t[np.argmax(top)],peak_interface_C=max(under),
                    peak_edge_C=max(T[1,0]),peak_back_C=max(T[0,2]),end_surface_C=top[j],final_C=top[-1],
                    energy_error=e,model_envelope=valid,gel_by_end_s=g if g is not None and g<=end else '',
                    gel_by_final_s=g if g is not None else '',R_end=r[j] if valid else '',C_end=c[j] if valid else '',
                    C_final=c[-1] if valid else '',R_final=r[-1] if valid else ''))
                if abs(frac-.35)<1.e-6:
                    for i in range(len(t)):
                        series.append(dict(case=case,beam=mode,t_s=t[i],surface_C=top[i],interface_C=under[i],offaxis_C=T[1,0,i],
                            back_C=T[0,2,i],R=r[i] if valid else '',C=c[i] if valid else ''))
        print(case,round(e,13),flush=True)
    for case,h,D,f in cases:
        high,e=response(28,110,.005,h,D,f)
        for (t,A),(t2,B),mode,power in zip(cache[case],high,('stationary','scan'),(3.5,18.)):
            assert np.allclose(t,t2[::2])
            checks.append(dict(case=case,mode=mode,energy_error=e,uniform_CW_relative=homog[0],uniform_scan_relative=homog[1],
                           max_all_sensors_change_K_per_absorptance=np.max(abs(A-B[:,:,::2]))*power*1e4,
                           peak_surface_change_K_per_absorptance=abs(A[0,0].max()-B[0,0].max())*power*1e4))
    save('film.csv',summary);save('film_traces.csv',series);save('film_checks.csv',checks)
if __name__=='__main__':main()
