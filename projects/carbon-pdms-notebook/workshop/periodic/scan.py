"""python scan.py PATH_TO_PW RUN_DIR (four concurrent single-process QE jobs)"""
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
PP='C.pbe-n-kjpaw_psl.1.0.0.UPF'
def point(job):
    method,d,fine=job
    folder=root/f'{method}_{d:.2f}_{fine}'
    folder.mkdir(parents=True,exist_ok=True)
    params=(60,480,'18 18 6') if fine else (40,326,'12 12 4')
    extra="vdw_corr='grimme-d3',dftd3_version=4,dftd3_threebody=.false.," if method=='d3bj' else ''
    inp=f"""&control
 calculation='scf',prefix='graphite',pseudo_dir='{HERE.as_posix()}',outdir='./tmp',disk_io='none'
/
&system
 ibrav=0,nat=4,ntyp=1,ecutwfc={params[0]},ecutrho={params[1]},input_dft='PBE',
 occupations='smearing',smearing='mv',degauss=0.01,{extra}
/
&electrons
 conv_thr=1.0d-9
/
ATOMIC_SPECIES
C 12.011 {PP}
CELL_PARAMETERS angstrom
2.46 0 0
-1.23 2.13042249330972 0
0 0 {2*d:.12f}
ATOMIC_POSITIONS crystal
C 0 0 0
C 0.333333333333 0.666666666667 0
C 0 0 0.5
C 0.666666666667 0.333333333333 0.5
K_POINTS automatic
{params[2]} 0 0 0
"""
    (folder/'pw.in').write_text(inp)
    start=time.perf_counter()
    with (folder/'pw.out').open('w') as f:
        proc=subprocess.run([exe,'-in','pw.in'],cwd=folder,stdout=f,stderr=subprocess.STDOUT,
                            env=dict(os.environ,OMP_NUM_THREADS='2',MKL_NUM_THREADS='2'))
    log=(folder/'pw.out').read_text(errors='replace')
    matches=re.findall(r'!\s+total energy\s+=\s+([-\d.]+) Ry',log)
    if proc.returncode or 'JOB DONE' not in log or 'convergence has been achieved' not in log or len(matches)!=1:
        raise RuntimeError(f'{folder}: {proc.returncode} {log[-700:]}')
    row=dict(method=method,d=d,fine=fine,energy_Ry=float(matches[0]),seconds=time.perf_counter()-start)
    (folder/'point.json').write_text(json.dumps(row))
    print(row,flush=True)
    return row

if __name__=='__main__':
    assert hashlib.sha256((HERE/PP).read_bytes()).hexdigest()=='8a25fbf64c4fa257c68c01dc9a96e5b23c6a5ac0b09f45f271e1c946a65ed657'
    exe=str(Path(sys.argv[1]).resolve())
    root=Path(sys.argv[2]).resolve()
    grid=[3.,3.15,3.30,3.35,3.45,3.60,3.8,4.1]
    pilot=point(('pbe',3.30,False))
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        rows=[pilot,*pool.map(point,[(m,d,False) for m in ('pbe','d3bj') for d in grid if (m,d)!=('pbe',3.30)])]
        for method in ['pbe','d3bj']:
            subset=[r for r in rows if r['method']==method]
            for d in [4.4,4.8,5.2,6.0]:
                if min(subset,key=lambda r:r['energy_Ry'])['d']<subset[-1]['d']:break
                subset.append(point((method,d,False)))
            ordered=sorted(subset,key=lambda r:r['d'])
            i=min(range(len(ordered)),key=lambda k:ordered[k]['energy_Ry'])
            list(pool.map(point,[(method,r['d'],True) for r in ordered[max(0,i-1):i+2]]))
