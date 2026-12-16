"""Exact paired resampling of Study 5, preserving the eight matched preparations."""
import csv
import itertools
import json
import math
from pathlib import Path
import sys
from time import perf_counter
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'interface'))
from analyze_interface import fit, conductance_rate, table

OUT=HERE.parents[1]/'results/validation'
SRC=OUT.parent/'interface'
SCALES=(0.8,1.2)


def read(name):
    with (SRC/name).open() as stream:
        return list(csv.DictReader(stream))


def main():
    start=perf_counter()
    OUT.mkdir(parents=True,exist_ok=True)
    cells={(float(r['scale']),int(r['seed'])):r for r in read('cells.csv')}
    seeds=sorted({s for scale,s in cells})
    assert len(seeds)==8 and len(cells)==24
    traces={(scale,s):[] for scale in SCALES for s in seeds}
    for r in read('curves.csv'):
        if r['seed']=='mean': continue
        key=(float(r['scale']),int(r['seed']))
        if key in traces:
            traces[key].append((float(r['time_ps']),float(r['sheet_K'])-float(r['PDMS_K'])))
    series=np.array([[traces[a,s] for s in seeds] for a in SCALES])
    times=series[0,0,:,0]
    assert np.allclose(series[:,:,:,0],np.arange(1,3201)*.025)
    def values(name):
        return np.array([[float(cells[a,s][name]) for s in seeds] for a in SCALES])
    area=values('face_area_A2')
    assert np.allclose(area,area[0,0])
    cv=np.stack([values('capacity_sheet'),values('capacity_PDMS')],axis=-1)
    contacts=values('contacts_per_nm2')
    def sample(draw):
        g=[]
        for i in range(2):
            curve=series[i,draw,:,1].mean(axis=0)
            k=fit(times,curve,.025,80.)['rate']
            g.append(conductance_rate(cv[i,draw,:].mean(axis=0),k,area[0,0]))
        assert min(g)>0
        return dict(G08=g[0],G12=g[1],ratio=g[1]/g[0],
                    contact_change=np.mean((contacts[1]-contacts[0])[draw]))
    full=sample(list(range(8)))
    original=json.loads((SRC/'summary.json').read_text())['ratios']['1.2/0.8']
    assert abs(full['ratio']-original['point'])<1e-7
    deleted=[dict(omitted_seed=s,**sample([j for j in range(8) if j!=i]))
             for i,s in enumerate(seeds)]
    table(OUT/'omit_one.csv',deleted)
    # Sorted draws are sufficient. Count the distinct permutations of each draw.
    rows=[]
    for draw in itertools.combinations_with_replacement(range(8),8):
        counts=np.bincount(draw,minlength=8)
        weight=math.factorial(8)//math.prod(math.factorial(n) for n in counts)
        rows.append(dict(counts=' '.join(map(str,counts)),multiplicity=weight,**sample(list(draw))))
    assert len(rows)==6435 and sum(r['multiplicity'] for r in rows)==8**8
    table(OUT/'resamples.csv',rows)
    def limits(name):
        x=sorted(rows,key=lambda r:r[name])
        c=np.cumsum([r['multiplicity'] for r in x])
        return [x[np.searchsorted(c,q*8**8)][name] for q in (.025,.975)]
    mean_change=sum(r['multiplicity']*r['contact_change'] for r in rows)/8**8
    assert np.isclose(mean_change,full['contact_change'])
    result=dict(seeds=seeds,full=full,draws=8**8,unique=len(rows),
                limits={k:limits(k) for k in full},seconds=perf_counter()-start)
    (OUT/'cooling.json').write_text(json.dumps(result,indent=2))
    print(result)

if __name__=='__main__':
    main()
