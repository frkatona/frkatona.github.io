"""Run in the Study 11 MACE environment. No DFT energy labels used."""
import sys,hashlib,os
from pathlib import Path
import numpy as np
import torch
torch.set_num_threads(1)
from ase import Atoms
from mace.calculators import mace_mp
from torch_dftd.torch_dftd3_calculator import TorchDFTD3Calculator
from cure import save
from itertools import product
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'validation'))
from mlip import SHA,KJ
model=Path(sys.argv[1])
assert hashlib.sha256(model.read_bytes()).hexdigest()==SHA[model.name]
calc=mace_mp(model=str(model),device='cpu',default_dtype='float64')
d3=TorchDFTD3Calculator(damping='bj',xc='pbe',abc=False,device='cpu',dtype=torch.float64)
def run(c,atoms,n):
    parts=[atoms.copy(),atoms[:n],atoms[n:]]
    for a in parts:a.calc=c
    e,x,y=[a.get_potential_energy() for a in parts]
    return (e-x-y)*KJ,parts[0].get_forces()[n:,2].sum()*KJ
rows=[]
if len(sys.argv)>3:
    for ring,axis,sign in product(['benzene','naphthalene'],['x','turn'],[-1,1]):
        n=12 if ring=='benzene' else 18
        p=Path(sys.argv[2])/f'{ring}_{axis}_{sign}'/'AB.geom'
        xyz=[s.split() for s in p.read_text().splitlines()[1:] if len(s.split())==4]
        atoms=Atoms([x[0] for x in xyz],positions=np.array([x[1:] for x in xyz],float))
        e,f=run(calc,atoms,n)
        disp,fd=run(d3,atoms,n)
        rows.append(dict(ring=ring,axis=axis,sign=sign,geometry_hash=hashlib.sha256(p.read_bytes()).hexdigest(),
                       MACE=e,D3=disp,total=e+disp))
    save('mace_axes.csv',rows)
    sys.exit()
for ring,gap in product(('benzene','naphthalene'),(2.4,2.9)):
    n=12 if ring=='benzene' else 18
    for d in (-.025,.025):
        g=round(gap+d,3)
        p=Path(sys.argv[2])/f'{ring}_30_{g}_svp'/'AB.geom'
        xyz=[s.split() for s in p.read_text().splitlines()[1:] if len(s.split())==4]
        atoms=Atoms([x[0] for x in xyz],positions=np.array([x[1:] for x in xyz],float))
        e,f=run(calc,atoms,n)
        disp,fd=run(d3,atoms,n)
        rows.append(dict(ring=ring,gap_A=g,geometry_hash=hashlib.sha256(p.read_bytes()).hexdigest(),
                    MACE=e,D3=disp,total=e+disp,analytic_normal_force=f+fd))
        print(ring,g,e+disp,f+fd,flush=True)
save('mace_predictions.csv',rows)
