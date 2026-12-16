"""Quantum ESPRESSO single points for Study 10. See README.md."""
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "results/stacking"
sys.path.insert(0, str(HERE.parent / "periodic"))
import scan

SHIFTS = {"AA": (0,0), "AB": (1/3,2/3), "BA": (2/3,1/3), "SP": (0.5,0.5)}
SETTINGS = {"base": (40,326,"12 12 4"), "fine": (60,480,"18 18 6"),
            "dense": (60,480,"24 24 8"), "cutoff": (80,640,"24 24 8"),
            "check30": (60,480,"30 30 8"),
            "check36": (60,480,"36 36 8")}


def deck(label, d, mesh):
    u,v = SHIFTS[label]
    cutoff, rho, grid = SETTINGS[mesh]
    return f"""&control
 calculation='scf',prefix='stack',pseudo_dir='{scan.HERE.as_posix()}',outdir='./tmp',disk_io='none'
/
&system
 ibrav=0,nat=4,ntyp=1,ecutwfc={cutoff},ecutrho={rho},input_dft='PBE',
 occupations='smearing',smearing='mv',degauss=0.01,vdw_corr='grimme-d3',
 dftd3_version=4,dftd3_threebody=.false.
/
&electrons
 conv_thr=1.0d-9
/
ATOMIC_SPECIES
C 12.011 {scan.PP}
CELL_PARAMETERS angstrom
2.46 0 0
-1.23 2.13042249330972 0
0 0 {2*d:.12f}
ATOMIC_POSITIONS crystal
C 0 0 0
C 0.333333333333 0.666666666667 0
C {u:.12f} {v:.12f} 0.5
C {(u+1/3)%1:.12f} {(v+2/3)%1:.12f} 0.5
K_POINTS automatic
{grid} 0 0 0
"""


def point(job):
    case,label,d,mesh = job
    folder = root / f"{case}_{label}_{mesh}"
    folder.mkdir(parents=True,exist_ok=True)
    inp = deck(label,d,mesh)
    marker = folder / "point.json"
    if marker.exists():
        if (folder/"pw.in").read_text()!=inp:
            raise RuntimeError(f"Different input in {folder}. Choose a fresh directory.")
        return
    (folder/"pw.in").write_text(inp)
    start = time.perf_counter()
    with (folder/"pw.out").open("w") as log:
        result = subprocess.run([exe,"-in","pw.in"],cwd=folder,stdout=log,stderr=subprocess.STDOUT,
                                env=dict(os.environ,OMP_NUM_THREADS="2",MKL_NUM_THREADS="2"))
    text = (folder/"pw.out").read_text(errors="replace")
    energy = re.findall(r"!\s+total energy\s+=\s+([-\d.]+) Ry",text)
    if result.returncode or "JOB DONE" not in text or "convergence has been achieved" not in text or len(energy)!=1:
        raise RuntimeError(f"{folder}: {text[-500:]}")
    row = dict(case=case,label=label,d_A=d,mesh=mesh,energy_Ry=float(energy[0]),seconds=time.perf_counter()-start)
    marker.write_text(json.dumps(row,indent=2))
    print(folder.name,energy[0],round(row["seconds"],1),flush=True)


if __name__=="__main__":
    exe = Path(sys.argv[1]).resolve()
    root = Path(sys.argv[2]).resolve()
    assert hashlib.sha256((scan.HERE/scan.PP).read_bytes()).hexdigest()=="8a25fbf64c4fa257c68c01dc9a96e5b23c6a5ac0b09f45f271e1c946a65ed657"
    jobs = [("fixed",label,3.35,mesh) for mesh in SETTINGS for label in SHIFTS if label!="BA" or mesh=="fine"]
    with (OUT/"controls.csv").open() as stream:
        controls = list(csv.DictReader(stream))
    jobs.extend(("relaxed",r["label"],float(r["d_A"]),mesh) for mesh in SETTINGS
                for r in controls if r["label"]!="BA")
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(point,jobs))
