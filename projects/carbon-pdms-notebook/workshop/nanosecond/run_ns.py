"""Extend the six verified 360 ps endpoints to 1 ns. No remapping or time reset."""
import sys,os,ctypes
from pathlib import Path
home=Path(__file__).resolve().parent
sys.path.insert(0,str(home.parent/'extension'))
from extend import prepare,names,ThreadPoolExecutor,launch,ZipFile,R,json,sha
out=R/'nanosecond'
def inputs(name,a=360,source=None):
    files,p=prepare(name)
    if a==360:
        with ZipFile(R/'extension/continuations.zip') as z:
            s=json.loads(z.read('starts.json'))[-1]
            key=f'{name}/{s}/'
            b=z.read(key+'end.restart')
            assert sha(b)==json.loads(z.read(key+'meta.json'))['end']
    else:
        assert source and a in range(380,1000,20)
        b=source
    files['start.restart']=b
    seed=int(name.split('_')[1])
    p.update(steps=(1000-a)*4000,hotseed=12000000+a*10000+seed,coldseed=25000000+a*10000+seed)
    return files,p
def main():
    exe,root=[Path(x).resolve() for x in sys.argv[1:3]]
    a=int(sys.argv[3]) if len(sys.argv)>3 else 360
    def run(n):
        source=None if a==360 else (Path(sys.argv[4])/n/f'checkpoint.{a*4000}').read_bytes()
        files,p=inputs(n,a,source)
        d=root/n
        if d.exists() and not (d/'done.json').is_file():raise FileExistsError(d)
        launch(d,files,exe,3,'in.extend',p)
    with ThreadPoolExecutor(6) as pool:list(pool.map(run,names))
if __name__=='__main__':
    if os.name=='nt':
        wake=ctypes.windll.kernel32.SetThreadExecutionState
        print('Temporary wake request:',bool(wake(0x80000001)),flush=True)
    try:main()
    finally:
        if os.name=='nt':wake(0x80000000)
