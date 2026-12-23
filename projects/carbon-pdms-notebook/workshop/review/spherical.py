"""Equal absorbed energies, two time profiles. Independent infinite-medium Laplace check."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import csv,sys
from pathlib import Path
import numpy as np
from scipy.linalg import eigh_tridiagonal
from scipy.integrate import trapezoid
import mpmath as mp
from compare import HERE,R,data,save
rad=30e-9
k=.16
cap=1.4e6
cm=1.42e6
probe=1.01
dur=1e-8
final=1e-5
table=data('pathway/rates.csv')
T=np.array([float(r['T_K']) for r in table])
lograte=np.log([float(r['k_qrrho_s']) for r in table])
def rate(t):
    assert t.min()>299.9999 and t.max()<1500
    return np.exp(np.interp(1/t,(1/T)[::-1],lograte[::-1]))

def fields(G,ns,N,location=probe):
    # Spherical resistances and diagonalization. 0.3 nm fixed probe even on refined grids.
    g=G*1e6
    f=rad*np.geomspace(1,500,N+1)
    c=(f[1:]+f[:-1])/2
    C=4*np.pi/3*np.r_[cap*rad**3,cm*np.diff(f**3)]
    b=1/(4*np.pi*rad**2*g)
    res=np.diff(-1/np.r_[rad,c])/(4*np.pi*k)
    res[0]+=b
    h=1/res
    eig,v=eigh_tridiagonal((np.r_[0,h]+np.r_[h,0])/C,-h/np.sqrt(C[:-1]*C[1:]))
    eig[0]=0.
    plate=v[0]
    skin=plate-b*h[0]*(plate-v[1]*np.sqrt(C[0]/C[1]))
    ix=np.searchsorted(c,location*rad)
    if ix==0:raise ValueError('refine radial grid')
    ratio=(1/c[ix-1]-1/(rad*location))/(1/c[ix-1]-1/c[ix])
    sensor=np.sqrt(C[0])*((1-ratio)*v[ix]/np.sqrt(C[ix])+ratio*v[ix+1]/np.sqrt(C[ix+1]))
    w=np.array([plate,skin,sensor])*v[0]
    t=np.unique(np.r_[0,np.geomspace(1e-14,final,ns),np.linspace(0,dur,ns//2),dur+np.geomspace(1e-14,final-dur,ns//2)])
    t=t[t<=final]
    q=eig[:,None]
    decay=np.exp(-q*np.maximum(t-dur,0))
    impulse=w@np.exp(-q*t)
    box=w@(decay*(-np.expm1(-q*np.minimum(t,dur)))/np.where(q==0,1,q)/dur)
    box+=w[:,0,None]*np.minimum(t,dur)/dur
    return t,[impulse,box]

def reference(G,sec,location,box):
    # Laplace transform for the infinite exterior. At t=duration, a constant source
    # switched on at zero gives the same temperature as the end of the rectangular pulse.
    mp.mp.dps=26
    g=G*1e6
    def integrand(s):
        u=mp.sqrt(s*cm/k)
        hm=k*(1/rad+u)
        core=1/(s+3*g*hm/((g+hm)*rad*cap))
        if location>0:core*=g/(g+hm)*mp.exp(-u*rad*(location-1))/location
        if box:core/=dur*s
        return core
    return float(mp.invertlaplace(integrand,sec,method='dehoog'))

