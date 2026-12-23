"""Run one two-point def2-TZVP slope after the initial four-case screen."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess,sys
root=Path(sys.argv[1]).resolve()
def run(gap):
    d=root/str(gap)
    d.mkdir(parents=True,exist_ok=True)
    if (d/'result.json').exists():return
    with (d/'driver.log').open('w') as log:
        subprocess.run([sys.executable,str(Path(__file__).with_name('point.py')),'naphthalene','30',str(gap),'tzvp',str(d)],stdout=log,stderr=subprocess.STDOUT,check=True)
    print('done',gap,flush=True)
with ThreadPoolExecutor(2) as pool:list(pool.map(run,[2.375,2.425]))
