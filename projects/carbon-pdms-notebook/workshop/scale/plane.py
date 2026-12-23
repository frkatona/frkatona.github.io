"""python plane.py LMP RUN_ROOT or python plane.py to replay block analysis."""
from cure import OUT,save
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import os,sys,subprocess,io,time
import numpy as np
here=Path(__file__).parent.resolve()
states=[(s,k) for s in (94603,39317,50021) for k in (0,1)]
if len(sys.argv)>1:
    exe,root=map(lambda x:Path(x).resolve(),sys.argv[1:3])
    with ZipFile(OUT/'stress.zip') as inp,ZipFile(OUT.parent/'interface/raw_runs.zip') as raw:
        for s,k in states:
            name=f'{s}_{k}';d=root/name;d.mkdir(parents=True,exist_ok=True)
            if (d/'end.restart').exists() and 'Total wall time:' in (d/'screen.log').read_text():continue
            (d/'packed.restart').write_bytes(inp.read(f'{s}_1.0/packed.restart'))
            (d/'pairs.in').write_bytes(raw.read(f'{s}_1.0/pairs.in'))
            (d/'BNC.tersoff').write_bytes((here.parent/'interface/BNC.tersoff').read_bytes())
            print('Starting',name,time.strftime('%H:%M:%S'),flush=True)
            with (d/'screen.log').open('w') as f:
                run=subprocess.run(['mpiexec','-n','3',str(exe),'-in',str(here/'in.plane'),'-var','scale','1.0','-var','relax',str(k)],cwd=d,env=dict(os.environ,OMP_NUM_THREADS='1'),stdout=f,stderr=subprocess.STDOUT)
            if run.returncode:raise ValueError((d/'screen.log').read_text()[-800:])
    with ZipFile(OUT/'planar.zip','w',ZIP_DEFLATED) as z:
        for s,k in states:
            for stem in ['plane.dat','log.lammps','screen.log','end.restart']:
                key=f'{s}_{k}/{stem}';z.write(root/key,key)
rows=[]
with ZipFile(OUT/'planar.zip') as z:
    for s,k in states:
        x=np.loadtxt(io.BytesIO(z.read(f'{s}_{k}/plane.dat')))
        assert x.shape==(120,9) and max(abs(x[:,1]-x[:,2]-x[:,3]))<1.e-4
        for a,b in [(0,40),(40,80),(80,120),(40,120)]:
            t,pressure,carbon,polymer,pz,lx,ly,lz,T=x[a:b].mean(axis=0)
            assert abs(lx/ly-2/np.sqrt(3))<1.e-7
            ref=1.4387*12*np.sqrt(3)
            if not k:assert abs(lx-ref)<1.e-6
            rows.append(dict(seed=s,mode=['fixed','free'][k],start_ps=a/10,stop_ps=b/10,pressure_atm=pressure,
               carbon_atm=carbon,polymer_atm=polymer,normal_atm=pz,mean_T_K=T,height_A=lz,
               effective_spacing_A=lx/(12*np.sqrt(3)),lateral_change_pct=100*(lx/ref-1)))
save('plane.csv',rows)
for r in rows:
    if r['stop_ps']-r['start_ps']==8:print(r['seed'],r['mode'],round(r['pressure_atm']),round(r['lateral_change_pct'],4))
