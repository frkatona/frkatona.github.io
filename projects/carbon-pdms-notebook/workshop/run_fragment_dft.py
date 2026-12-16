"""Run the Study 6 queue in the Psi4 environment; completed points can be resumed."""
from concurrent.futures import ThreadPoolExecutor
import itertools
import json
from pathlib import Path
import subprocess
import sys

def main(root):
    root=root.resolve()
    script=Path(__file__).with_name('fragment_dft.py')
    def point(args):
        ring,tilt,gap,basis=args
        folder=root/f'{ring}_{tilt}_{gap:.1f}_{basis}'
        folder.mkdir(parents=True,exist_ok=True)
        result=folder/'result.json'
        if not result.exists():
            with (folder/'driver.log').open('w') as f:
                proc=subprocess.run([sys.executable,str(script),ring,str(tilt),str(gap),basis,str(folder)],stdout=f,stderr=subprocess.STDOUT)
            if proc.returncode:raise RuntimeError(f'{folder}: '+(folder/'driver.log').read_text()[-1800:])
        return json.loads(result.read_text())
    with ThreadPoolExecutor(max_workers=4) as pool:
        gaps=(2.0,2.4,2.6,2.8,3.2,3.7,4.4,5.5)
        rows=list(pool.map(point,itertools.product(['benzene'],[0,50],gaps,['svp'])))
        extra=[]
        for tilt in [0,50]:
            minimum=min((r for r in rows if r['tilt_deg']==tilt),key=lambda r:r['interaction_kJ_mol'])
            pos=gaps.index(minimum['gap_A'])
            for gap in gaps[max(0,pos-1):pos+2]:extra.append(('benzene',tilt,gap,'tzvp'))
            extra.append(('naphthalene',tilt,gaps[pos],'svp'))
        list(pool.map(point,extra))
    print('Finished all distance, basis and ring-size checks.',flush=True)

if __name__=='__main__':main(Path(sys.argv[1]))
