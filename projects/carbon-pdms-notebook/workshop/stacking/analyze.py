"""Regenerate the figures and results from the search tables and the archived QE logs."""
from pathlib import Path
import csv
import json
import re
import sys
from zipfile import ZipFile, ZIP_DEFLATED

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import patheffects
from rank import SETTINGS, SHIFTS
from search import CELL, OUT, SEEDS, energy_gradient, vertical, save

ARCHIVE = OUT / "qe_runs.zip"


def package(directory):
    temporary = ARCHIVE.with_suffix(".tmp")
    with ZipFile(temporary,"w",ZIP_DEFLATED) as z:
        for folder in sorted(directory.iterdir()):
            if not folder.is_dir():
                continue
            for name in ("pw.in","pw.out","point.json"):
                z.write(folder/name,folder.name+"/"+name)
    return temporary


def load_energies(archive):
    data={}
    with ZipFile(archive) as z:
        for file in z.namelist():
            if not file.endswith("point.json"):
                continue
            row=json.loads(z.read(file))
            output=z.read(file.replace("point.json","pw.out")).decode(errors="replace")
            assert "JOB DONE" in output and "convergence has been achieved" in output
            energy=re.findall(r"!\s+total energy\s+=\s+([-\d.]+) Ry",output)
            assert len(energy)==1 and float(energy[0])==row["energy_Ry"]
            key=(row["case"],row["mesh"],row["label"])
            row["final_band_warning"]="not converged" in output.split("iteration #")[-1]
            if row["final_band_warning"]:
                print("Final band warning, exclude from mesh comparison",key)
            assert key not in data
            data[key]=row
    assert len(data)==6*len(SETTINGS)+1
    for (case,mesh,label),row in data.items():
        ref=data[case,mesh,"AB"]["energy_Ry"]
        row["relative_meV_atom"]=(row["energy_Ry"]-ref)*13605.693123/4
        row["k_grid"]=SETTINGS[mesh][2]
        row["cutoff_Ry"]=SETTINGS[mesh][0]
    return data


def figure(controls,starts,data):
    fig,(left,right)=plt.subplots(1,2,figsize=(10,4.5),layout="constrained",gridspec_kw={"width_ratios":[1.18,1]})
    # Use an oblique primitive cell so distances on the map are Cartesian.
    uv=np.linspace(0,1,91)
    grid=np.stack(np.meshgrid(uv,uv),axis=-1) @ CELL
    baseline=float(controls["AB"]["fixed"])
    energy=np.array([energy_gradient(np.r_[p,3.35])[0] for p in grid.reshape(-1,2)]).reshape(grid.shape[:2])
    contour=left.contourf(grid[:,:,0],grid[:,:,1],energy-baseline,levels=np.linspace(0,15,31),cmap="cividis",extend="both")
    fig.colorbar(contour,ax=left,orientation="horizontal",pad=.03,shrink=.8,ticks=[0,3,6,9,12,15],label="Energy above AB (meV/atom)")
    for seed,marker in zip(SEEDS,("o","^")):
        points=np.array([[float(r["u0"]),float(r["v0"])] for r in starts if int(r["seed"])==seed]) @ CELL
        left.scatter(*points.T,marker=marker,s=21,facecolors="none",edgecolors="white",lw=.95,label=f"Seed {seed}")
    line=np.array([[0,1],[1,0]]) @ CELL
    left.plot(*line.T,ls="--",color="white",lw=1)
    for label,shift in [("AA",(0,1)),("AA",(1,0)),("AB",SHIFTS["AB"]),("SP",SHIFTS["SP"]),("BA",SHIFTS["BA"])]:
        pos=np.array(shift) @ CELL
        left.scatter(*pos,s=28,color="#fa865a",edgecolors="#191919",lw=.6,clip_on=False,zorder=4)
        offset = ((9,-3) if shift[0]==0 else (-24,1)) if label=="AA" else (6,4)
        left.annotate(label,pos,offset,textcoords="offset points",color="white",weight="bold",
                      path_effects=[patheffects.withStroke(linewidth=2,foreground="#23373b")])
    left.set_aspect("equal")
    left.set_xlim(grid[:,:,0].min()-.06,grid[:,:,0].max()+.06)
    left.set_ylim(-.06,grid[:,:,1].max()+.06)
    left.set_axis_off()
    left.set_title("40 starting shifts on the 3.35 Å energy map",fontsize=11)
    # A straight line from AA through AB and BA to an equivalent AA site.
    scan=[]
    for t in np.linspace(0,3,151):
        shift=[t/3,1-t/3]
        coord=vertical(shift)
        fixed=energy_gradient(np.r_[coord[:2],3.35])[0]-baseline
        relaxed=energy_gradient(coord)[0]-float(controls["AB"]["energy"])
        scan.append(dict(bond_lengths=t,d_A=coord[2],fixed=fixed,relaxed=relaxed))
    save("slide.csv",scan)
    for case,title,color,marker in [("fixed","Fixed at 3.35 Å","#a44223","o"),("relaxed","Spacing relaxed","#12695e","s")]:
        right.plot([r["bond_lengths"] for r in scan],[r[case] for r in scan],color=color,label=title,lw=2)
        for x,label in [(0,"AA"),(1,"AB"),(1.5,"SP")]:
            right.scatter(x,data[case,"check36",label]["relative_meV_atom"],s=76 if case=="fixed" else 29,
                          color=color,marker=marker,edgecolors="white",linewidth=.65,clip_on=False,zorder=3)
    right.set_xticks([0,1,1.5,2,3],["AA","AB","SP","BA","AA"])
    right.set(xlim=(0,3),ylim=(-.6,16),xlabel="Translation along the dashed line",ylabel="Energy above AB (meV/atom)")
    right.set_title("Energy along a straight slide",fontsize=11)
    right.legend(frameon=False,loc="upper center",fontsize=9)
    right.spines[["right","top"]].set_visible(False)
    fig.savefig(OUT/"landscape.png",dpi=175)
    plt.close(fig)


def main():
    archive=package(Path(sys.argv[1])) if len(sys.argv)>1 else ARCHIVE
    data=load_energies(archive)
    if archive!=ARCHIVE:
        archive.replace(ARCHIVE)
    with (OUT/"controls.csv").open() as stream:
        controls={r["label"]:r for r in csv.DictReader(stream)}
    with (OUT/"search.csv").open() as stream:
        starts=list(csv.DictReader(stream))
    with (OUT.parent/"periodic/energies.csv").open() as stream:
        study7=[r for r in csv.DictReader(stream) if r["method"]=="d3bj" and float(r["d"])==3.35]
    assert len(study7)>=2
    for r in study7:
        ref=data["fixed","fine" if r["fine"]=="True" else "base","AB"]
        assert abs(ref["energy_Ry"]-float(r["energy_Ry"]))<1e-6
    assert abs(data["fixed","fine","BA"]["relative_meV_atom"])<.001
    assert len(starts)==40 and max(float(r["offset_error_A"]) for r in starts)<1e-5
    save("energies.csv",list(data.values()))
    rows=[]
    for case in ("fixed","relaxed"):
        for label in ("AB","SP","AA"):
            key="fixed" if case=="fixed" else "energy"
            row=dict(case=case,label=label,d_A=data[case,"check36",label]["d_A"],
                     KC=float(controls[label][key])-float(controls["AB"][key]))
            for mesh in SETTINGS:
                row[mesh]=data[case,mesh,label]["relative_meV_atom"]
            rows.append(row)
            print(case,label,[round(row[k],4) for k in ("KC",*SETTINGS)])
    save("ranking.csv",rows)
    figure(controls,starts,data)


if __name__=="__main__":
    main()
