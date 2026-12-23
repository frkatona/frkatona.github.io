"""Generate the secondary contacts after fixing the rotation convention."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from itertools import product
import subprocess,sys,json
root=Path(sys.argv[1]).resolve()
def run(spec):
    ring,axis,sign=spec
    name=f'{ring}_{axis}_{sign}'
    d=root/name
    d.mkdir(parents=True,exist_ok=True)
    if not (d/'result.json').exists():
        print('start',name,flush=True)
        with (d/'driver.log').open('w') as log:
            result=subprocess.run([sys.executable,str(Path(__file__).with_name('point.py')),ring,'30','2.4','svp',str(d),axis,str(sign)],cwd=d,stdout=log,stderr=subprocess.STDOUT)
        if result.returncode:raise RuntimeError(name+(d/'driver.log').read_text()[-1000:])
    print('done',name,json.loads((d/'result.json').read_text())['seconds'],flush=True)
with ThreadPoolExecutor(2) as pool:list(pool.map(run,product(['benzene','naphthalene'],['x','turn'],[-1,1])))
