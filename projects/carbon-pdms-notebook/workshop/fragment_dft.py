"""Run one Psi4 counterpoise calculation: python fragment_dft.py RING TILT GAP BASIS DIRECTORY."""
import json
import os
from pathlib import Path
import sys
import time
import numpy as np
import psi4
from dftd3.interface import DispersionModel, RationalDampingParam
from fragment_scan import coordinate_lines, make_fragments, place_fragment

def aromatic(ring, name):
    if name=='benzene': return ring
    if name!='naphthalene': raise ValueError(name)
    # Fuse a second ideal hexagon across the edge between carbons 0 and 1.
    centers=[np.zeros(3),ring[0][1]+ring[2][1]]
    carbons={}; hydrogens=[]
    for c in centers:
        for el,pos in ring:
            if el=='C': carbons[tuple(np.round(c+pos,6))]=c+pos
    for c in centers:
        for j in range(6):
            pos=c+ring[2*j][1]
            if sum(np.linalg.norm(pos-other)<1.5 for other in carbons.values())==3:
                hydrogens.append(('H',c+ring[2*j+1][1]))
    assert len(carbons)==10 and len(hydrogens)==8
    return [('C',p) for p in carbons.values()]+hydrogens

def d3(atoms):
    z={'C':6,'H':1,'Si':14,'O':8}
    model=DispersionModel(np.array([z[e] for e,p in atoms]),np.array([p for e,p in atoms])/0.529177210903)
    return float(model.get_dispersion(RationalDampingParam(method='pbe',atm=False),grad=False)['energy'])

def main(name,tilt,gap,basis,folder):
    folder.mkdir(parents=True,exist_ok=True)
    folder=folder.resolve()
    os.chdir(folder)
    start=time.perf_counter()
    ring,sil=make_fragments()
    ring=aromatic(ring,name)
    sil=place_fragment(sil,tilt,gap)
    psi4.set_num_threads(3)
    psi4.set_memory('2 GB')
    psi4.core.IOManager.shared_object().set_default_path(str(folder))
    psi4.core.set_output_file(str(folder/'scf.out'),False)
    psi4.set_options({'basis':'def2-'+basis,'scf_type':'df','reference':'rks',
                      'e_convergence':1e-8,'d_convergence':1e-8,'maxiter':120,
                      'dft_radial_points':75,'dft_spherical_points':302})
    energies=[]
    for label,parts in [('AB',ring+sil),('A',ring+[('@'+e,p) for e,p in sil]),('B',[('@'+e,p) for e,p in ring]+sil)]:
        geom='0 1\n'+coordinate_lines(parts)+'\nunits angstrom\nno_com\nno_reorient\nsymmetry c1'
        (folder/(label+'.geom')).write_text(geom+'\n')
        value=psi4.energy('pbe',molecule=psi4.geometry(geom))
        energies.append(float(value))
        psi4.core.clean()
    a,b,c=energies
    cp=(a-b-c)*2625.499639
    disp=(d3(ring+sil)-d3(ring)-d3(sil))*2625.499639
    row=dict(ring=name,tilt_deg=tilt,gap_A=gap,basis=basis,dimer_Eh=a,ghost_A_Eh=b,ghost_B_Eh=c,
             PBE_CP_kJ_mol=cp,D3BJ_kJ_mol=disp,interaction_kJ_mol=cp+disp,
             seconds=time.perf_counter()-start,psi4=psi4.__version__)
    (folder/'result.json').write_text(json.dumps(row,indent=2))
    print(json.dumps(row),flush=True)

if __name__=='__main__':main(sys.argv[1],int(sys.argv[2]),float(sys.argv[3]),sys.argv[4],Path(sys.argv[5]))
