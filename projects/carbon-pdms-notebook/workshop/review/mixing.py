"""Counterfactual pair mixing on unchanged coordinates. No relaxation or dynamics."""
from zipfile import ZipFile, Path as ZPath
from pathlib import Path
import sys,re
import numpy as np
from compare import R,save
W=R.parent/'workshop'
sys.path.insert(0,str(W/'matched'))
from extract import frames

def forces(ar,L,e,s):
    c=ar[:,1]==46
    d=ar[c,None,2:5]-ar[None,~c,2:5]
    d-=L*np.rint(d/L)
    rr=np.sum(d*d,axis=-1)
    u=(s*s/rr)**3
    U=np.sum(4*e*u*(u-1)*(rr<100))
    f=(24*e*u*(2*u-1)*(rr<100)/rr)[:,:,None]*d
    out=np.empty_like(ar[:,2:5])
    out[c]=f.sum(axis=1)
    out[~c]=-f.sum(axis=0)
    return U,out

def compare():
    rows=[]
    with ZipFile(R/'matched/runs.zip') as z,ZipFile(W/'matched/starts.zip') as starts:
        for path in sorted(z.namelist()):
            if not path.endswith('_drive/forces.dump'):continue
            seed,block,_=path.split('/')[0].split('_')
            inp=starts.read(seed+'/pairs.in').decode()
            step,L,ar=next(frames(ZPath(z,path),11))
            assert step==0 and min(L)>20
            coeff={int(i):(float(e),float(s)) for i,e,s in
                re.findall(r'pair_coeff (\d+) 46 lj/cut \$\(v_scale\*([.\d]+)\) ([.\d]+)',inp)}
            types=ar[ar[:,1]!=46,1].astype(int)
            eps,sig=np.array([coeff[i] for i in types]).T
            radii=np.array([{6:3.851,13:2.886,39:3.5,44:4.295}[i] for i in types])
            assert np.max(abs(np.sqrt(3.851*radii)/2**(1/6)-sig))<6e-11
            alt=(3.851+radii)/2/2**(1/6)
            alt[types==6]=sig[types==6]
            U,F=forces(ar,L,eps,sig)
            U2,F2=forces(ar,L,eps,alt)
            err=np.linalg.norm(F-ar[:,-3:])/np.linalg.norm(F)
            assert err<1e-9
            rows.append(dict(cell=seed,split=int(block)+1,force_rebuild_rel=err,
                 sigma_CH_change_pct=100*(alt[types==13][0]/sig[types==13][0]-1),
                 force_difference_pct=100*np.linalg.norm(F2-F)/np.linalg.norm(F),
                 geometric_U_kcal_mol=U,arithmetic_U_kcal_mol=U2))
    assert len(rows)==12
    save('mixing.csv',rows)
    for k in list(rows[0])[2:]:
        v=[x[k] for x in rows]
        print(k,min(v),np.mean(v),max(v))
if __name__=='__main__':compare()
