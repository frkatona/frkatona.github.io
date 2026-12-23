"""Study 20. Four independent thermostat stream pairs per Study 19 endpoint."""
import sys,os,ctypes,csv
from pathlib import Path
home=Path(__file__).resolve().parent
sys.path.insert(0,str(home.parent/'extension'))
from extend import prepare,names,seeds,launch,R,sha,ZipFile,json,ThreadPoolExecutor
out=R/'branches'
parents=list(seeds)
jobs=[(name,r) for r in range(1,5) for name in names]
def label(name,r):return f'{name}_r{r}'
def inputs(name,r):
    files,p=prepare(name)
    with ZipFile(R/'nanosecond/observations.zip') as z:
        head=name+'/'+str(json.loads(z.read('starts.json'))[-1])+'/'
        b=z.read(head+'end.restart')
        rec=json.loads(z.read(head+'meta.json'))
    with (R/'nanosecond/checks.csv').open() as f:
        expected=next(row['end_sha256'] for row in csv.DictReader(f) if row['mode']+'_'+row['seed']==name)
    assert sha(b)==expected==rec['end'] and rec['stop_ps']==1000
    files['start.restart']=b
    for key,v in files.items():
        if key!='start.restart':assert sha(v)==rec['inputs'][key]
    for key in p:
        if key not in ('steps','hotseed','coldseed'):assert p[key]==rec['params'][key]
    i=jobs.index((name,r))
    p.update(steps=320000,hotseed=61000017+10007*i,coldseed=83000033+10009*i)
    return files,p
def main():
    exe,root=map(lambda p:Path(p).resolve(),sys.argv[1:3])
    assert exe.is_file()
    data={j:inputs(*j) for j in jobs}
    streams=sorted(p[k] for _,p in data.values() for k in ('hotseed','coldseed'))
    assert len(streams)==48 and min(b-a for a,b in zip(streams,streams[1:]))>3
    assert len({sha(f['start.restart']) for f,_ in data.values()})==6
    for n in names:
        assert all(data[n,r][0]==data[n,1][0] for r in range(2,5))
    print('Verified 6 endpoints, 24 input sets and 48 distinct seed assignments.',flush=True)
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
