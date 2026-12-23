"""python waveform.py pulse.csv G_MW_m2K output.csv
The trace must contain the power actually absorbed by ONE 30 nm radius particle in W.
Knots are linearly connected, followed by zero input. Output extends to 10 microseconds.
"""
import sys
from enthalpy import *
def run(t,p,g,dest=None):
    cap=4*np.pi/3*(30.e-9)**3*1.4e6
    if not (len(t)>=2 and np.isfinite(t).all() and t[0]==0 and t[-1]<10000 and np.all(np.diff(t)>0) and np.isfinite(p).all() and min(p)>=0 and np.isfinite(g) and g>0):raise ValueError('Check times, absorbed power and conductance')
    rate=p*1.e-9/cap
    E=trapezoid(rate,t)
    if not (0<E<=H[-1]):raise ValueError('Integrated heat outside the graphite table')
    values=[]
    for n in (480,960):
        history=[]
        values.append(field(n,g,E,True,True,(t,rate),history))
    if dest:
        with Path(dest).open('x',newline='') as f:
            w=csv.writer(f);w.writerow(['time_ns','probe_K']);w.writerows(dict(history).items())
    print('Energy (J)',E*cap)
    print('Core K, probe K, peak ns, relative energy residual, rise integral K ns',values)
    return values
if __name__=='__main__':
    from pathlib import Path
    if sys.argv[1]=='check':
        cap=4*np.pi/3*(30.e-9)**3*1.4e6
        v=run(np.array([0.,10.]),np.ones(2)*cap*700/1.e-8,71.72273379328531)
        assert abs(v[0][1]-396.92996)<.01
        v=run(np.array([0.,5.,10.]),np.array([0.,2.,0.])*cap*700/1.e-8,71.72273379328531)
        assert abs(v[0][1]-v[1][1])<.01
    else:
        rows=list(csv.DictReader(open(sys.argv[1],encoding='utf-8-sig')))
        t,p=np.array([[r['time_ns'],r['absorbed_W_per_particle']] for r in rows],float).T
        run(t,p,float(sys.argv[2]),sys.argv[3])
