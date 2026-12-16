"""Run from workshop: python fragment_screen.py ../results/fragment"""
import csv
from importlib.metadata import version
import json
import os
from pathlib import Path
import sys
import time

import numpy as np
from tblite.interface import Calculator
from fragment_scan import make_fragments, place_fragment

def energy(fragment):
    numbers = {'H':1, 'C':6, 'O':8, 'Si':14}
    calc = Calculator('GFN2-xTB', np.array([numbers[e] for e,x in fragment]),
                      np.array([x for e,x in fragment])/0.529177210903)
    calc.set('verbosity',0)
    calc.set('accuracy',0.1)
    return float(calc.singlepoint().get('energy'))

def main(out):
    out.mkdir(exist_ok=True,parents=True)
    start=time.perf_counter()
    ring,siloxane=make_fragments()
    ea,eb=energy(ring),energy(siloxane)
    rows=[]
    for tilt in (0,50):
        for gap in (1.8,2.0,2.2,2.4,2.6,2.8,3.0,3.2,3.7,4.4,5.5,15.0):
            tic=time.perf_counter()
            ed=energy(ring+place_fragment(siloxane,tilt,gap))
            rows.append([tilt,gap,ea,eb,ed,(ed-ea-eb)*2625.499639,time.perf_counter()-tic])
    with (out/'xtb.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['tilt_deg','gap_A','benzene_Eh','HMDSO_Eh','dimer_Eh','interaction_kJ_mol','wall_s'])
        w.writerows(rows)
    (out/'screen.json').write_text(json.dumps(dict(method='GFN2-xTB',tblite=version('tblite'),
        seconds=time.perf_counter()-start,omp_threads=os.environ.get('OMP_NUM_THREADS')),indent=2))

if __name__=='__main__':
    main(Path(sys.argv[1]))
