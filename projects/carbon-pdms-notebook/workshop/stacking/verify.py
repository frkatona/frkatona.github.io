"""Evaluate an isolated adjacent pair with LAMMPS to cross-check the lattice sum."""
from pathlib import Path
import csv
import subprocess
import re
import shutil
import sys
import numpy as np
from search import CELL, BOND, SHIFTS, OUT, save

HERE = Path(__file__).resolve().parent


def slab(uv, gap):
    # Rectangular supercell with both edge lengths greater than twice the cutoff.
    unit = np.array([CELL[0,0],2*CELL[1,1]])
    size = np.array([26,16])
    box = size*unit
    origin = np.indices(size).reshape(2,-1).T*unit
    xy = np.vstack([origin,origin+CELL[1],origin+BOND,origin+CELL[1]+BOND])
    lines = ["Flat graphene pair","",f"{2*len(xy)} atoms","2 atom types","",
             f"0 {box[0]} xlo xhi",f"0 {box[1]} ylo yhi","-35 40 zlo zhi","","Atoms # atomic",""]
    for layer in (0,1):
        positions = (xy+.01+layer*np.array(uv)@CELL)%box
        for i,(x,y) in enumerate(positions):
            lines.append(f"{i+1+layer*len(xy)} {layer+1} {x:.12f} {y:.12f} {layer*gap:.12f}")
    return "\n".join(lines)+"\n"


def main():
    exe=Path(sys.argv[1]).resolve()
    root=Path(sys.argv[2])
    with (OUT/"controls.csv").open() as stream:
        controls=list(csv.DictReader(stream))
    values=[]
    for row in controls:
        label=row["label"]
        folder=root/label
        folder.mkdir(parents=True,exist_ok=True)
        shutil.copy(HERE/"CC.KC",folder)
        (folder/"pair.data").write_text(slab(SHIFTS[label],float(row["d_A"])))
        (folder/"in.kc").write_text("""units metal
boundary p p f
atom_style atomic
read_data pair.data
mass * 12.011
pair_style hybrid/overlay kolmogorov/crespi/z 30.0
pair_coeff * * none
pair_coeff 1 2 kolmogorov/crespi/z CC.KC C C
neighbor 1 bin
run 0
variable peratom equal 2000*pe/atoms
print "Stacking_energy $(v_peratom:%.12f)"
""")
        result=subprocess.run([exe,"-in","in.kc"],cwd=folder,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        if result.returncode:
            raise RuntimeError(result.stdout[-750:])
        energy=float(re.search(r"Stacking_energy ([-0-9.]+)",result.stdout).group(1))
        error=energy-float(row["energy"])
        print(label,energy,error,flush=True)
        values.append(dict(label=label,energy_meV_atom=energy,difference_meV_atom=error))
        assert abs(error)<1e-5
    save("lammps.csv",values)


if __name__=="__main__":
    main()
