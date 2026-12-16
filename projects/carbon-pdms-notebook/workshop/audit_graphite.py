"""Run beside graphite_scan.py. Requires ASE, matplotlib, NumPy and SciPy."""
import argparse
import csv
import json
import math
import platform
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile, ZIP_DEFLATED

import ase
from ase.io import read
from ase.neighborlist import neighbor_list
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


SPACINGS = (3.00, 3.15, 3.30, 3.45, 3.60, 3.80, 4.10)


def audit(model, d):
    assert model.get_chemical_symbols() == ["C"] * 4 and model.pbc.all()
    cell = np.asarray(model.cell)
    target = np.array([[2.46, 0, 0], [-1.23, 2.46*math.sqrt(3)/2, 0], [0, 0, 2*d]])
    basis = np.array([[0,0,0],[1/3,2/3,0],[0,0,.5],[2/3,1/3,.5]])
    np.testing.assert_allclose(cell, target, atol=1e-8, rtol=0)
    frac = model.get_scaled_positions(wrap=False)
    delta = frac - basis
    position_error = np.linalg.norm((delta - np.rint(delta)) @ cell, axis=1).max()
    assert position_error < 1e-8
    tiled = model.repeat((4,4,2))
    ii, lengths = neighbor_list("id", tiled, 1.65)
    coordination = np.bincount(ii, minlength=len(tiled))
    assert len(tiled) == 128 and np.all(coordination==3)
    np.testing.assert_allclose(lengths, 2.46/math.sqrt(3), atol=1e-8, rtol=0)
    xy = model.positions[:,:2]
    offsets = np.array([i*cell[0,:2]+j*cell[1,:2] for i in (-1,0,1) for j in (-1,0,1)])
    near = np.linalg.norm(xy[2:,None,None,:] - (xy[None,:2,None,:]+offsets[None,None,:,:]),axis=-1).min(axis=(1,2))
    np.testing.assert_allclose(np.sort(near),[0,2.46/math.sqrt(3)],atol=1e-8,rtol=0)
    return dict(d_A=d,c_A=cell[2,2],c_over_d=cell[2,2]/d,supercell_atoms=len(tiled),
                coordination_min=int(coordination.min()),coordination_max=int(coordination.max()),
                bond_mean_A=float(lengths.mean()),aligned_upper_sites=int((near<1e-8).sum()),
                upper_sites=2,cell_error_A=float(np.max(np.abs(cell-target))),
                position_error_A=float(position_error))


def draw(model, path):
    import matplotlib.lines as ml
    fig,(plan,side)=plt.subplots(1,2,figsize=(9,3.7),layout="constrained")
    tiled=model.repeat((4,4,1))
    pos=tiled.positions
    i,j=neighbor_list("ij",tiled,1.65)
    for layer, col, mark in [(0,"#25675f","o"),(1,"#a34c2f","x")]:
        mask=np.isclose(pos[:,2],layer*model.cell[2,2]/2)
        for u,v in zip(i,j):
            if u<v and mask[u] and np.linalg.norm(pos[u]-pos[v])<1.65:
                plan.plot(pos[[u,v],0],pos[[u,v],1],color=col,lw=.9,alpha=.75)
        plan.scatter(pos[mask,0],pos[mask,1],s=22,marker=mark,color=col,label=("Lower layer","Upper layer")[layer])
    plan.set(aspect="equal",xlim=(-1.9,4.35),ylim=(1.2,6.75),xlabel="x (Å)",ylabel="y (Å)",title="AB registry in plan view")
    fig.legend(handles=[ml.Line2D([],[],marker=m,color=c,ls="none",label=t) for m,c,t in
               [("o","#25675f","Lower layer"),("x","#a34c2f","Upper layer")]],loc="upper center",bbox_to_anchor=(.52,.99),fontsize=8,frameon=False)
    side.plot(SPACINGS,[2*x for x in SPACINGS],color="#25675f",marker="o")
    side.set(xlabel="Requested layer spacing d (Å)",ylabel="Read-back cell height c (Å)",title="Seven exported cells")
    for ax in (plan,side): ax.spines[["right","top"]].set_visible(False)
    fig.savefig(path,dpi=175);plt.close(fig)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=Path("../results/geometry"))
    args=parser.parse_args()
    dest=args.output.resolve()
    dest.mkdir(parents=True,exist_ok=True)
    data=dest/"structures"
    start=time.perf_counter()
    subprocess.run([sys.executable,str(Path(__file__).with_name("graphite_scan.py")),
                    "--pseudo","C_PBE_geometry_only.UPF","--ecutwfc","60","--ecutrho","480",
                    "--out",str(data)],check=True)
    rows=[]
    for d in SPACINGS:
        tag=f"{d:.2f}".replace(".","p")
        for name,fmt in [(f"POSCAR_{tag}","vasp"),(f"pbe_{tag}.in","espresso-in"),(f"d3bj_{tag}.in","espresso-in")]:
            row=audit(read(data/name,format=fmt),d)
            rows.append(dict(file=name,format=fmt,**row))
    elapsed=time.perf_counter()-start
    with (dest/"geometry_audit.csv").open("w",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)
    draw(read(data/"POSCAR_3p30",format="vasp"),dest/"geometry_audit.png")
    with ZipFile(dest/"structure_files.zip","w",ZIP_DEFLATED) as z:
        for row in rows: z.write(data/row["file"],row["file"])
    result=dict(ase=ase.__version__,python=platform.python_version(),elapsed_seconds=elapsed,
                files_checked=len(rows),spacings_A=SPACINGS,
                max_cell_error_A=max(r["cell_error_A"] for r in rows),
                max_position_error_A=max(r["position_error_A"] for r in rows),
                mean_bond_A=rows[0]["bond_mean_A"],energy_calculations=0)
    (dest/"run.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    main()
