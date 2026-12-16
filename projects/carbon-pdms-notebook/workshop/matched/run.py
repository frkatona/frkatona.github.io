"""Run the matched study. Python run.py PATH_TO_LMP RUN_FOLDER [--ranks 6]."""
from pathlib import Path
import argparse,os,sys,hashlib,json,subprocess,time
from concurrent.futures import ThreadPoolExecutor
from zipfile import ZipFile
import numpy as np

HERE=Path(__file__).resolve().parent
SEEDS=(94603,39317,50021)
STEPS=320000
def sha(s):return hashlib.sha256(s).hexdigest()

def run(cell,block,branch):
    folder=ROOT/f'{cell}_{block}_{branch}'
    folder.mkdir(parents=True,exist_ok=True)
    with ZipFile(HERE/'starts.zip') as z:
        inputs={k:z.read(str(cell)+'/'+k) for k in ('start.restart','BNC.tersoff','pairs.in')}
    if block:
        inputs['start.restart']=(ROOT/f'{cell}_{block-1}_drive/end.restart').read_bytes()
    inputs['in.matched']=(HERE/'in.matched').read_bytes()
    marker=folder/'done.json'
    sig=dict(cell=cell,block=block,branch=branch,ranks=RANKS,steps=STEPS,
             hotseed=200000+cell+10*block,coldseed=400000+cell+10*block,
             sha256={n:sha(s) for n,s in inputs.items()})
    if marker.exists():
        prev=json.loads(marker.read_text())
        assert all(sig[k]==prev[k] for k in sig)
        assert sha((folder/'end.restart').read_bytes())==prev['end_sha256']
        return
    for name,raw in inputs.items():(folder/name).write_bytes(raw)
    (folder/'start.json').write_text(json.dumps(sig,indent=2))
    cmd=(['mpiexec','-n',str(RANKS)] if RANKS>1 else [])+[str(EXE),'-in','in.matched','-log','lammps.log','-var','steps',str(STEPS),
        '-var','drive',str(int(branch=='drive')),'-var','hotseed',str(sig['hotseed']),'-var','coldseed',str(sig['coldseed'])]
    print('starting',folder.name,time.strftime('%H:%M:%S'),flush=True)
    start=time.perf_counter()
    with (folder/'screen.log').open('w') as f:
        p=subprocess.run(cmd,cwd=folder,env=dict(os.environ,OMP_NUM_THREADS='1'),stdout=f,stderr=subprocess.STDOUT)
    log=(folder/'screen.log').read_text(errors='replace')
    if p.returncode or 'Total wall time:' not in log:raise RuntimeError(folder.name+' '+log[-900:])
    for name,begin,ncols in [('flux.dat',400,4),('energy.dat',0,6)]:
        dat=np.loadtxt(folder/name)
        assert np.all(np.isfinite(dat)) and dat.shape[1]==ncols
        assert np.array_equal(dat[:,0],np.arange(begin,STEPS+1,400))
    sig.update(seconds=time.perf_counter()-start,end_sha256=sha((folder/'end.restart').read_bytes()))
    tmp=folder/'done.tmp'
    tmp.write_text(json.dumps(sig,indent=2))
    tmp.replace(marker)
    print('complete',folder.name,round(sig['seconds'],1),flush=True)

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('exe',type=Path)
    cli.add_argument('root',type=Path)
    cli.add_argument('--ranks',type=int,default=6)
    cli.add_argument('--jobs',type=int,default=3)
    args=cli.parse_args()
    EXE,ROOT,RANKS=args.exe.resolve(),args.root.resolve(),args.ranks
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        for block in range(4):
            todo=[(cell,block,branch) for branch in ('drive','release') for cell in SEEDS]
            list(pool.map(lambda t:run(*t),todo))
