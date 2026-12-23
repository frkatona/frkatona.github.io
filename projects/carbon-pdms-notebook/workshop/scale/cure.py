"""Bardelli et al., J. Appl. Polym. Sci. (2021), DOI 10.1002/app.51013.
A model replay on neat material. The alpha_R=0 equation also admits a
stationary solution. Use the immediate-onset (vanishing seed) limit.
"""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
from scipy.integrate import cumulative_trapezoid,quad
from pathlib import Path
import csv
OUT=Path(__file__).resolve().parents[2]/'results/scale'
OUT.mkdir(parents=True,exist_ok=True)
def save(fn,rows):
    with (OUT/fn).open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
Rgas=8.314462618
def exposure(t,T,E,A):
    return cumulative_trapezoid(A*np.exp(-E/(Rgas*(273.15+T))),t,initial=0)
# m+n=2 with equal activation energies in both rate terms. For A1=0 the
# exact separated integral is (alpha/(1-alpha))**(n-1)/(n-1).
threshold=(.53/.47)**.28/.28
def rheology(t,T):
    h=exposure(t,T,71500.,4.8e8)
    z=(.28*h)**(1/.28)
    return z/(1+z),h
# Invert the calorimetric integral with an endpoint-dense table.
grid=1-np.exp(-np.linspace(0,32,120001))
dose=cumulative_trapezoid(np.exp(-.04*np.linspace(0,32,120001))/(7.2/29+grid**1.04),np.linspace(0,32,120001),initial=0)
def thermal(t,T):return np.interp(exposure(t,T,93500.,2.9e11),dose,grid)
def crossing(t,x,y):
    return float(np.interp(y,x,t)) if x[-1]>=y else None
def check():
    obs=[(1,130,2609,50),(2,130,1583,19),(4,130,995,30),(8,130,635,10),(8,65,1099,110),(8,75,791,27),(8,85,638,24)]
    rows=[]
    for beta,cap,mean,sd in obs:
        t=np.arange(0.,3900.01,.05)
        T=np.minimum(25+beta*np.maximum(0,t-60)/60,cap)
        a,h=rheology(t,T)
        c=thermal(t,T)
        pred=crossing(t,h,threshold)
        assert abs(pred-crossing(t,a,.53))<1.e-4
        assert abs(np.interp(.3,grid,dose)-quad(lambda x:1/((7.2/29+x**1.04)*(1-x)**.96),0,.30)[0])<1.e-6
        rows.append(dict(program=f'ramp{beta}' if cap==130 else f'hold{cap}',ramp_C_min=beta,limit_C=cap,observed_gel_s=mean,sd_s=sd,
            model_gel_s=pred,model_minus_data_s=pred-mean,percent_error=100*(pred/mean-1),
            alpha_C_at_observed_gel=np.interp(mean,t,c),alpha_C_at_model_gel=np.interp(pred,t,c),
            alpha_C_30pct_s=crossing(t,c,.30)))
    save('gel_check.csv',rows)
    print('Mean absolute error, seconds and %',np.mean([abs(x['model_minus_data_s']) for x in rows]),np.mean([abs(x['percent_error']) for x in rows]))
if __name__=='__main__':check()
