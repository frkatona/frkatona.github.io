"""Study 21. Reuse 24 Study 20 controls and switch only the sink bounds."""
import sys,os,ctypes,csv,json
from pathlib import Path
home=Path(__file__).resolve().parent
sys.path.insert(0,str(home.parent/'branches'))
import run_branches as old
from run_branches import jobs,label,names,parents,ThreadPoolExecutor,launch,R,sha,ZipFile
out=R/'crossover'
modes=('near','far')
def other(m):return {'near':'far','far':'near'}[m]
def inputs(name,r):
    h,k=name.split('_')
    files,p=old.inputs(name,r)
    with ZipFile(old.out/'observations.zip') as ctrl:
        rec=json.loads(ctrl.read(label(name,r)+'/done.json'))
        assert rec['nproc']==3 and rec['params']==p
        assert rec['inputs']=={key:sha(v) for key,v in files.items()}
        assert rec['end']==sha(ctrl.read(label(name,r)+'/end.restart'))
        alt=json.loads(ctrl.read(label(other(h)+'_'+k,r)+'/done.json'))['params']
    assert all(p[key]==alt[key] for key in ['LX','LY','LZ','steps'])
    p.update(low=alt['low'],high=alt['high'])
    assert {k for k,v in p.items() if v!=rec['params'][k]}=={'low','high'}
    assert abs(p['high']-p['low']-3)<1.e-7
    return files,p
def main():
    exe,root=map(lambda p:Path(p).resolve(),sys.argv[1:3])
    assert exe.is_file()
    data={j:inputs(*j) for j in jobs}
    assert len({sha(f['start.restart']) for f,_ in data.values()})==6
    assert len({p[k] for _,p in data.values() for k in ('hotseed','coldseed')})==48
    print('Verified 24 controls and 6 shared restart states. Only low and high changed.',flush=True)
    if '--check' in sys.argv:return
    def run(j):
        d=root/label(*j)
        if d.exists() and not (d/'done.json').is_file():raise FileExistsError(d)
        files,params=data[j]
        launch(d,files,exe,3,'in.extend',params)
    with ThreadPoolExecutor(6) as pool:list(pool.map(run,jobs))
if __name__=='__main__':
    if os.name=='nt':
        wake=ctypes.windll.kernel32.SetThreadExecutionState
        print('Temporary wake request',bool(wake(0x80000001)),flush=True)
    try:main()
    finally:
        if os.name=='nt':wake(0x80000000)
