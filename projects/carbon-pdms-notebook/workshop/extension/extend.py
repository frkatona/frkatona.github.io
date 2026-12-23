"""Continue the six thick boxes from the archived 100 ps states."""
import sys
from pathlib import Path
home=Path(__file__).resolve().parent
sys.path.insert(0,str(home.parent/'distance'))
from pack import launch,ZipFile,R,seeds,json,sha,ThreadPoolExecutor
dest=R/'extension'
names=[f'{m}_{s}' for s in seeds for m in ['near','far']]
def prepare(name,n=1040000):
    m,k=name.split('_')
    with ZipFile(R/'distance/observations.zip') as z:
        rec=json.loads(z.read(name+'/done.json'))
        b=z.read(name+'/end.restart')
        assert sha(b)==rec['end'] and rec['params']['steps']==400000 and rec['nproc']==3
    with ZipFile(R/'interface/raw_runs.zip') as z:
        files={'pairs.in':z.read(k+'_1.0/pairs.in'),'BNC.tersoff':(home.parent/'interface/BNC.tersoff').read_bytes()}
    assert all(sha(v)==rec['inputs'][key] for key,v in files.items())
    files.update({'start.restart':b,'in.extend':(home/'in.extend').read_bytes()})
    p=rec['params'].copy()
    p.update(steps=n,hotseed=600000+int(k),coldseed=800000+int(k))
    return files,p
if __name__=='__main__':
    exe,root=[Path(x).resolve() for x in sys.argv[1:3]]
    test='--test' in sys.argv
    def run(k):
        files,p=prepare(k,4000 if test else 1040000)
        launch(root/(('test_' if test else '')+k),files,exe,3,'in.extend',p)
    with ThreadPoolExecutor(6) as pool:list(pool.map(run,names[:1] if test else names))
