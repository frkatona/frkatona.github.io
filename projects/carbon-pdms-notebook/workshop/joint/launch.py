"""Repeat the archived heated starts. Python launch.py PATH_TO_LMP NEW_RUN_FOLDER."""
from pathlib import Path
import argparse,os,sys,hashlib,json,subprocess,time
from concurrent.futures import ThreadPoolExecutor
from zipfile import ZipFile
import numpy as np

HERE=Path(__file__).resolve().parent
SEEDS=(94603,39317,50021)
STEPS=320000
def sha(s):return hashlib.sha256(s).hexdigest()

MATCH=HERE.parent/'matched'
ARCH=HERE.parents[1]/'results/matched'
BASE=json.loads((ARCH/'manifest.json').read_text())
DEST=ARCH.parent/'joint'
def inputs_for(cell,block):
    ref=BASE[f'{cell}_{block}_drive']
    with ZipFile(MATCH/'starts.zip') as z:
        inputs={k:z.read(str(cell)+'/'+k) for k in ('start.restart','BNC.tersoff','pairs.in')}
    if block:
        with ZipFile(ARCH/'runs.zip') as z:
            inputs['start.restart']=z.read(f'{cell}_{block-1}_drive/end.restart')
    inputs['in.matched']=(MATCH/'in.matched').read_bytes()
    assert {n:sha(v) for n,v in inputs.items()}==ref['sha256']
    original=inputs.pop('in.matched')
    inputs['in.joint']=(HERE/'in.joint').read_bytes()
    assert original.count(b'coldpoly langevin 300 300 100 ')==1
    assert inputs['in.joint']==original.replace(b'coldpoly langevin 300 300 100 ',b'coldpoly langevin 300 300 500 ').replace(b'sheet langevin 350 350 100 ',b'sheet langevin 350 350 500 ')
    return inputs,ref

def run(cell,block,branch):
    folder=ROOT/f'{cell}_{block}_{branch}'
    folder.mkdir(parents=True,exist_ok=True)
    inputs,ref=inputs_for(cell,block)
    assert RANKS==ref['ranks'] and STEPS==ref['steps']
    marker=folder/'done.json'
    sig=dict(cell=cell,block=block,branch=branch,ranks=RANKS,steps=STEPS,
             hotseed=ref['hotseed'],coldseed=ref['coldseed'],hot_damping_fs=500,cold_damping_fs=500,
             sha256={n:sha(s) for n,s in inputs.items()})
    if marker.exists():
        prev=json.loads(marker.read_text())
        assert all(sig[k]==prev[k] for k in sig)
        assert sha((folder/'end.restart').read_bytes())==prev['end_sha256']
        return
    for name,raw in inputs.items():(folder/name).write_bytes(raw)
    (folder/'start.json').write_text(json.dumps(sig,indent=2))
    cmd=(['mpiexec','-n',str(RANKS)] if RANKS>1 else [])+[str(EXE),'-in','in.joint','-log','lammps.log','-var','steps',str(STEPS),
        '-var','drive','1','-var','hotseed',str(sig['hotseed']),'-var','coldseed',str(sig['coldseed'])]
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
        if name=='energy.dat':assert np.all(np.ptp(dat[:,4:6],axis=0)>0)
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
    todo=[(cell,i,'joint') for i in range(4) for cell in SEEDS]
    for s,i,_ in todo:inputs_for(s,i)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        list(pool.map(lambda t:run(*t),todo))
