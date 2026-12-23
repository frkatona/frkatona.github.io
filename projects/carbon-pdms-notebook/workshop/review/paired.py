"""Enumerate the paired n=8 bootstrap for contacts and 80 ps conductance ratios."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import math,itertools,json
from zipfile import ZipFile
import numpy as np
from scipy.optimize import minimize_scalar
from compare import R,HERE,save,data
rows=data('interface/cells.csv')
seeds=sorted({r['seed'] for r in rows})
assert len(seeds)==8
n=len(seeds)
counts=np.array([np.bincount(ix,minlength=n) for ix in itertools.combinations_with_replacement(range(n),n)])
weight=np.array([math.factorial(n)//math.prod(math.factorial(a) for a in c) for c in counts])
assert weight.sum()==n**n and len(weight)==6435
def band(x):
    j=np.argsort(x)
    qq=np.searchsorted(np.cumsum(weight[j]),np.array([.025,.5,.975])*weight.sum())
    return x[j[qq]].tolist()
# Search a broad grid then refine the strongest projection onto an
# exponential, equivalent to minimizing SSE with a free positive amplitude.
def fit(t,Y):
    grid=np.r_[0.,np.geomspace(1.e-6,10.,600)]
    B=np.exp(-grid[:,None]*t)
    score=(B/np.linalg.norm(B,axis=1)[:,None])@Y.T
    jj=np.argmax(counts@score.T,axis=1)
    output=[]
    for c,j in zip(counts,jj):
        y=c@Y
        def cost(k):
            b=np.exp(-k*t)
            return -max(b@y,0.)/np.linalg.norm(b)
        lo,hi=grid[max(0,j-1)],grid[min(j+1,len(grid)-1)]
        sol=minimize_scalar(cost,bounds=(lo,hi),method='bounded',options={'xatol':1.e-11})
        output.append(min([sol.x,0.,10.],key=cost))
    return np.array(output)
allG={}
allC={}
actual=next(i for i,c in enumerate(counts) if (c==1).all())
with ZipFile(R/'interface/raw_runs.zip') as z:
    for scale in ['0.8','1.2']:
        traces=[]; cap=[]; contact=[]
        for seed in seeds:
            rec=next(r for r in rows if r['seed']==seed and r['scale']==scale)
            with z.open(seed+'_'+scale+'/release.dat') as f:
                a=np.loadtxt(f)
            traces.append(a[:,1]-a[:,2])
            cap.append([float(rec[k]) for k in ('capacity_sheet','capacity_PDMS')])
            contact.append(float(rec['contacts_per_nm2']))
        k=fit((a[:,0]-a[0,0])*.00025,np.array(traces))
        C=counts@np.array(cap)/n
        g=k/(1/C).sum(axis=1)*4184e6/(6.02214076e23*2*float(rec['face_area_A2'])*1e-20)
        ref=next(r for r in data('review/release_windows.csv') if r['scale']==scale and r['stop_ps']=='80' and r['omitted']=='none')
        assert np.isclose(g[actual],float(ref['G']),rtol=1e-5)
        allG[scale]=g
        allC[scale]=counts@np.array(contact)/n
assert np.all(allG['0.8']>0)
ratio=allG['1.2']/allG['0.8']
diff=allC['1.2']-allC['0.8']
out=dict(compositions=len(weight),ordered_resamples=int(weight.sum()),seeds=seeds,
         G_ratio=ratio[actual],ratio_percentiles=band(ratio),delta_contacts_nm2=diff[actual],contact_percentiles=band(diff))
print(out)
(HERE/'bootstrap.json').write_text(json.dumps(out,indent=2))
save('paired.csv',[dict(**dict(zip(('n_'+s for s in seeds),c)),multiplicity=w,G08=a,G12=b,ratio=r,delta_contacts_nm2=d)
                   for c,w,a,b,r,d in zip(counts,weight,allG['0.8'],allG['1.2'],ratio,diff)])
