"""Read Study 5 releases and matched Study 16 powers. Window and omitted-cell fits."""
from pathlib import Path
import sys, csv, json
import numpy as np
from scipy.optimize import least_squares
from zipfile import ZipFile
R=Path(__file__).resolve().parents[2]/'results'
HERE=R/'review'
HERE.mkdir(exist_ok=True)
def data(name):
    with (R/name).open() as f:return list(csv.DictReader(f))
def save(name,rows):
    with (HERE/name).open('w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=rows[0])
        out.writeheader()
        out.writerows(rows)

def fit(t,y):
    # Independently minimize the unweighted difference versus the mean release trace.
    def resid(p):return p[0]*np.exp(-(t-t[0])/p[1])-y
    fit=least_squares(resid,[50.,40.],bounds=(0,np.inf),ftol=1e-13,xtol=1e-13)
    return fit.x[1]
if __name__=='__main__':
    cells=data('interface/cells.csv')
    out=[]
    traces={}
    with ZipFile(R/'interface/raw_runs.zip') as z:
        for c in cells:
            name=c['seed']+'_'+c['scale']
            with z.open(name+'/release.dat') as f:
                a=np.loadtxt(f)
            assert a.shape==(3200,4)
            traces[name]=a[:,1]-a[:,2]
    for sc in ('0.8','1.0','1.2'):
        group=[r for r in cells if r['scale']==sc]
        s=[r['seed'] for r in group]
        y=np.array([traces[k+'_'+sc] for k in s])
        t=a[:,0]*.00025
        caps=np.array([[float(c[k]) for k in ('capacity_sheet','capacity_PDMS')] for c in group])
        area=float(group[0]['face_area_A2'])
        for stop in [10,20,40,60,80]:
            mask=t<=stop
            for drop in ['none',*s]:
                keep=np.array([seed!=drop for seed in s])
                cap=caps[keep].mean(axis=0)
                tau=fit(t[mask],y[keep].mean(axis=0)[mask])
                G=(1/(1/cap).sum())*4184/6.02214076e23/(tau*1e-12*2*area*1e-20)/1e6
                out.append(dict(scale=sc,stop_ps=stop,omitted=drop,tau_ps=tau,G=G))
                if drop=='none':print('transient',sc,stop,round(tau,2),round(G,2))
    save('release_windows.csv',out)
