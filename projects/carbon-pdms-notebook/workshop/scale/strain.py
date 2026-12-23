"""Instantaneous affine sensitivity of the 24 packed endpoints. No equilibration."""
from cure import OUT,save
from zipfile import ZipFile,ZIP_DEFLATED
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np,csv,os,sys,subprocess
here=Path(__file__).resolve().parent
engine=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else None
template=(here/'in.stress').read_text()
scales=[1.,.997,1.003]
# Deform all coordinates relative to their original box center.
stages=[template]
for prev,curr in zip(scales,scales[1:]):
    stages.append(f'change_box all x scale {curr/prev:.15g} y scale {curr/prev:.15g} remap units box\nrun 0\n')
rows=[]
with (OUT/'stress.csv').open() as f:base=[r for r in csv.DictReader(f) if r['state']=='packed']
with TemporaryDirectory() as tmp,ZipFile(OUT/'stress.zip') as zs,ZipFile(OUT.parent/'interface/raw_runs.zip') as inp,ZipFile(OUT/'strain.zip','w' if engine else 'r',ZIP_DEFLATED) as z:
    d=Path(tmp)
    (d/'in.strain').write_text('\n'.join(stages))
    (d/'BNC.tersoff').write_bytes((here.parent/'interface/BNC.tersoff').read_bytes())
    for b in base:
        key=b['seed']+'_'+b['scale']
        if engine:
            (d/'pairs.in').write_bytes(inp.read(key+'/pairs.in'))
            (d/'packed.restart').write_bytes(zs.read(key+'/packed.restart'))
            r=subprocess.run([str(engine),'-var','scale',b['scale'],'-var','state','packed','-in','in.strain'],cwd=d,env=dict(os.environ,OMP_NUM_THREADS='1'),stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
            if r.returncode:raise ValueError(r.stdout[-700:])
            raw=r.stdout
            z.writestr(key+'.log',raw)
        else:raw=z.read(key+'.log')
        ls=raw.decode(errors='replace').splitlines()
        vals=[list(map(float,ls[i+1].split())) for i,l in enumerate(ls) if 'v_sxy' in l and 'Pxx' in l]
        assert len(vals)==3 and abs(vals[0][4]-float(b['sheet_contribution_atm']))<1e-5
        for f,v in zip(scales,vals):
            _,x,y,zz,s,p,sz,pz,L=v
            assert abs(x*.5+y*.5-s-p)<1.e-4
            rows.append(dict(seed=b['seed'],scale=b['scale'],factor=f,bond_A=f*1.4387,lateral_atm=(x+y)/2,
                             sheet_contribution_atm=s,PDMS_contribution_atm=p))
save('strain.csv',rows)
for f in scales:
    a=[r for r in rows if r['factor']==f]
    print(f,np.mean([r['lateral_atm'] for r in a]),np.mean([r['sheet_contribution_atm'] for r in a]))
