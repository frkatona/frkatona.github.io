"""Sheet height variance and distances at the 3 starts and 6 final snapshots.
No time averaging. Run with LMP to regenerate the positions or omit to read them.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import os,sys,subprocess
from zipfile import ZipFile,ZIP_DEFLATED
from scipy.spatial import cKDTree
from cure import OUT,save
import numpy as np
here=Path(__file__).resolve().parent
engine=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else None
rows=[]
with TemporaryDirectory() as tmp,ZipFile(OUT/'stress.zip') as starts,ZipFile(OUT/'planar.zip') as ends,ZipFile(OUT.parent/'interface/raw_runs.zip') as raw,ZipFile(OUT/'positions.zip','w' if engine else 'r',ZIP_DEFLATED) as z:
    d=Path(tmp)
    (d/'BNC.tersoff').write_bytes((here.parent/'interface/BNC.tersoff').read_bytes())
    (d/'inspect.in').write_text((here/'in.stress').read_text()+'\nwrite_dump all custom positions.dat id type mol x y z modify sort id format float %.12g\n')
    for s in [94603,39317,50021]:
        for mode,code in [('start',None),('fixed',0),('free',1)]:
            key=f'{s}_{mode}.dat'
            if engine:
                (d/'pairs.in').write_bytes(raw.read(f'{s}_1.0/pairs.in'))
                (d/'snapshot.restart').write_bytes(starts.read(f'{s}_1.0/packed.restart') if code is None else ends.read(f'{s}_{code}/end.restart'))
                p=subprocess.run([str(engine),'-var','state','snapshot','-var','scale','1.0','-in','inspect.in'],cwd=d,env=dict(os.environ,OMP_NUM_THREADS='1'),stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
                if p.returncode:raise ValueError(p.stdout[-1200:])
                b=(d/'positions.dat').read_bytes()
                z.writestr(key,b)
            else:b=z.read(key)
            lines=b.decode().splitlines()
            bounds=np.loadtxt(lines[5:8]);L=bounds[:,1]-bounds[:,0]
            data=np.loadtxt(lines[9:])
            xyz=(data[:,3:6]-bounds[:,0])%L
            mask=data[:,1]==46
            assert data.shape==(1809,6) and mask.sum()==288
            phase=2*np.pi*xyz[:,2]/L[2]
            z0=np.angle(np.mean(np.exp(1j*phase[mask])))
            dz=np.angle(np.exp(1j*(phase-z0)))*L[2]/(2*np.pi)
            gap=cKDTree(xyz[mask],boxsize=L).query(xyz[~mask])[0]
            q=abs(dz[~mask])
            rows.append(dict(seed=s,mode=mode,rms_sheet_A=dz[mask].std(),height_A=L[2],nearest_atom_p05_A=np.percentile(gap,5),
                nearest_atom_median_A=np.median(gap),atoms_lt4A=int((gap<4).sum()),atoms_lt5A=int((gap<5).sum()),
                plane_lt5A=int((q<5).sum()),plane_per_nm2=(q<5).sum()*100/(2*L[0]*L[1])))
save('positions.csv',rows)
print([(r['seed'],r['mode'],round(r['rms_sheet_A'],3),r['plane_lt5A']) for r in rows])
