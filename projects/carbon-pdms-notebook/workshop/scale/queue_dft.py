"""In Psi4 environment run python queue_dft.py ROOT. Use only with the frozen pose protocol."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess,sys,json
root=Path(sys.argv[1]).resolve()
tasks=[(ring,30,round(g+d,3),'svp') for g in [2.4,2.9] for ring in ['benzene','naphthalene'] for d in [-.025,.025]]
tasks += [('benzene',t,2.4,'tzvp') for t in (0,50)]
def run(spec):
    name='_'.join(map(str,spec))
    d=root/name
    d.mkdir(parents=True,exist_ok=True)
    if not (d/'result.json').exists():
        print('start',name,flush=True)
        with (d/'driver.log').open('w') as log:
            result=subprocess.run([sys.executable,str(Path(__file__).with_name('point.py')),*map(str,spec),str(d)],stdout=log,stderr=subprocess.STDOUT)
        if result.returncode:raise RuntimeError(name+(d/'driver.log').read_text()[-1000:])
    print('done',name,json.loads((d/'result.json').read_text())['seconds'],flush=True)
with ThreadPoolExecutor(2) as pool:list(pool.map(run,tasks))
