"""Study 11. Fit only six points at zero tilt. Score the untouched 50 degree curve."""
import csv
import json
from pathlib import Path
import sys
from time import perf_counter
from zipfile import ZipFile
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from fragment_scan import make_fragments, place_fragment, coordinate_lines

OUT=HERE.parents[1]/'results/validation'
SRC=OUT.parent/'fragment'
GAPS=(2.4,2.8,3.2,3.7,4.4,5.5)
EXTRA=(2.0,2.6)
# Pair minimum distance in angstrom and well depth in kcal/mol, as in Study 6.
PARAMS={'C':(3.851,.105),'H':(2.886,.044),'O':(3.5,.060),'Si':(4.295,.402)}


def design(tilt,gap,archive):
    ring,mol=make_fragments()
    placed=place_fragment(mol,tilt,gap)
    assert len(ring)==12 and len(placed)==27
    assert abs(min(p[2] for e,p in placed)-gap)<1e-12
    saved=archive.read(f'benzene_{tilt}_{gap}_svp/AB.geom').decode().splitlines()
    assert saved[1:40]==coordinate_lines(ring+placed).splitlines()
    terms=[]
    for a,p in ring:
        for b,q in placed:
            dist=np.linalg.norm(p-q)
            x=np.sqrt(PARAMS[a][0]*PARAMS[b][0])
            depth=np.sqrt(PARAMS[a][1]*PARAMS[b][1])*4.184
            u=(x/dist)**6
            terms.append((depth*u*u,-2*depth*u))
    return np.sum(terms,axis=0)


def fit(X,y):
    # E = depth_scale * [length_scale^12 * X1 + length_scale^6 * X2].
    coeff,_,rank,_=np.linalg.lstsq(X,y,rcond=None)
    assert rank==2 and np.all(coeff>0)
    length=(coeff[0]/coeff[1])**(1/6)
    depth=coeff[1]**2/coeff[0]
    assert np.allclose(coeff,depth*np.array([length**12,length**6]))
    return coeff,depth,length


def score(pred,true):
    err=pred-true
    best=int(pred.argmin())
    ref=int(true.argmin())
    flat=bool(np.ptp(pred)==0)
    return dict(mae=np.abs(err).mean(),bias=err.mean(),rmse=np.sqrt(np.mean(err**2)),
                max_abs=np.abs(err).max(),gap_A=None if flat else GAPS[best],
                gap_error_A=None if flat else GAPS[best]-GAPS[ref],
                min_energy=pred.min(),min_error=pred.min()-true.min())


def main():
    start=perf_counter()
    OUT.mkdir(exist_ok=True,parents=True)
    with (SRC/'dft.csv').open() as stream:
        rows=[r for r in csv.DictReader(stream) if r['ring']=='benzene' and r['basis']=='svp']
    keys=[(a,g) for a in (0,50) for g in GAPS+EXTRA]
    labels={(int(r['tilt_deg']),float(r['gap_A'])):r for r in rows}
    assert len(rows)==len(labels)==16 and set(keys)==set(labels)
    with ZipFile(SRC/'psi4_logs.zip') as archive:
        X={k:design(*k,archive) for k in keys}
    def target(k):
        r=labels[k]
        y=float(r['interaction_kJ_mol'])
        assert np.isclose(y,float(r['PBE_CP_kJ_mol'])+float(r['D3BJ_kJ_mol']))
        return y
    train=[(0,g) for g in GAPS]
    A=np.array([X[k] for k in train])
    y=np.array([target(k) for k in train])
    coeff,depth,length=fit(A,y)
    predictions={k:float(X[k]@coeff) for k in keys}
    # Holdout labels enter only after generating every prediction.
    result=[]
    for a,g in keys:
        k=(a,g)
        obs=target(k)
        pred=predictions[k]
        result.append(dict(split=('extra' if g in EXTRA else 'fit' if a==0 else 'test'),
                           tilt_deg=a,gap_A=g,DFT=obs,prediction=pred,residual=pred-obs,
                           copy_zero_deg=target((0,g)),copy_residual=target((0,g))-obs,
                           zero_energy=0.,X12=X[k][0],X6=X[k][1]))
    with (OUT/'predictions.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=result[0])
        w.writeheader()
        w.writerows(result)
    actual=np.array([target((50,g)) for g in GAPS])
    test=np.array([predictions[50,g] for g in GAPS])
    info=dict(depth_scale=depth,distance_scale=length,coefficients=coeff.tolist(),
              train=score(A@coeff,y),test=score(test,actual),copy=score(y,actual),
              zero=score(np.zeros_like(actual),actual),DFT=score(actual,actual),
              seconds=perf_counter()-start)
    (OUT/'model.json').write_text(json.dumps(info,indent=2))
    print(json.dumps(info,indent=2))

if __name__=='__main__':
    main()
