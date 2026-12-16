"""Run a pilot or the matched two-site Study 9 ensemble. See README.md."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import contact_mc as model

EV_TO_KCAL = 23.060548
STEPS_PER_PS = 250
SEEDS = [13823, 19661, 29761, 37139, 40507, 53419, 61553, 71011]


def generate(folder, scale, index, duration):
    seed = SEEDS[index]
    h, cosine = [(3.8,0), (9.5,0.8), (4.1,-0.25), (8.0,-0.7)][index % 4]
    dx = model.HALF_LENGTH * math.sqrt(1-cosine**2)
    dz = model.HALF_LENGTH * cosine
    depth = scale * EV_TO_KCAL * model.SITE_DEPTH_EV
    (folder/"dimer.data").write_text(f"""Rigid two-site segment over a smooth plane

2 atoms
1 bonds
1 atom types
1 bond types

-20 20 xlo xhi
-20 20 ylo yhi
-10 30 zlo zhi

Masses

1 37.0775

Atoms # bond

1 1 1 {-dx} 0 {h-dz}
2 1 1 {dx} 0 {h+dz}

Bonds

1 1 1 2
""")
    config = """colvarsTrajFrequency 25
colvarsRestartFrequency 0
colvar {
 name height
 width 0.025
 lowerBoundary 1.5
 upperBoundary 14.5
 distanceZ {
  main { atomNumbers 1 2 }
  ref { dummyAtom (0.0, 0.0, 0.0) }
  axis (0.0, 0.0, 1.0)
  forceNoPBC yes
 }
}
colvar {
 name dz
 distanceZ {
  main { atomNumbers 2 }
  ref { atomNumbers 1 }
  axis (0.0, 0.0, 1.0)
  forceNoPBC yes
 }
}
"""
    (folder/"measure.conf").write_text(config)
    bias = config + """metadynamics {
 name fill
 colvars height
 hillWeight 0.10
 hillWidth 12.0
 newHillFrequency 125
 gridsUpdateFrequency 125
 wellTempered on
 biasTemperature 2100
 writeHillsTrajectory on
 outputEnergy on
}
"""
    (folder/"meta.conf").write_text(bias)
    (folder/"frozen.conf").write_text(bias.replace("newHillFrequency 125","newHillFrequency 100000000"))
    # Apply half the COM restoring force to each equal-mass site.
    (folder/"in.meta").write_text(f"""units real
atom_style bond
boundary p p f
bond_style harmonic
read_data dimer.data
bond_coeff 1 100.0 {2*model.HALF_LENGTH}
pair_style zero 5.0
pair_coeff * *
neighbor 2.0 bin
neigh_modify every 1 delay 0 check yes
timestep 4.0
variable h equal xcm(all,z)
variable ratio atom {model.Z_MINIMUM}/z
variable sheet atom (20.0/3)*{depth}*(v_ratio^10-v_ratio^4)/z
variable wall equal 20.0*(ternary(v_h<{model.HEIGHT_MIN},{model.HEIGHT_MIN}-v_h,0.0)-ternary(v_h>{model.HEIGHT_MAX},v_h-{model.HEIGHT_MAX},0.0))
variable force atom v_sheet+v_wall
fix surface all addforce 0 0 v_force
fix bath all langevin 300 300 500 {seed}
fix evolve all nve
fix measure all colvars measure.conf output unbiased tstat bath
fix constraint all shake 1.0e-9 40 0 b 1
thermo 25000
thermo_style custom step v_h
run {STEPS_PER_PS*500}
unfix constraint
unfix measure
reset_timestep 0
fix sample all colvars meta.conf output biased tstat bath
fix constraint all shake 1.0e-9 40 0 b 1
run {duration*STEPS_PER_PS}
unfix constraint
unfix sample
fix production all colvars frozen.conf input biased.colvars.state output frozen tstat bath
fix constraint all shake 1.0e-9 40 0 b 1
run {duration*STEPS_PER_PS}
""")
    return dict(seed=seed, scale=scale, initial_height=h, initial_cosine=cosine, duration_ps=duration)


def run_case(job):
    exe, root, scale, index, duration = job
    folder = root / f"depth{scale}_seed{SEEDS[index]}"
    folder.mkdir(parents=True,exist_ok=True)
    marker = folder/"run.json"
    if marker.exists():
        if json.loads(marker.read_text())["duration_ps"] != duration:
            raise ValueError("Use a fresh directory for a different duration")
        return
    info = generate(folder,scale,index,duration)
    start = time.perf_counter()
    with (folder/"screen.txt").open("w") as out:
        rc = subprocess.run([exe,"-in","in.meta"],cwd=folder,stdout=out,stderr=subprocess.STDOUT,
                            env=dict(os.environ,OMP_NUM_THREADS="1")).returncode
    info["seconds"] = time.perf_counter()-start
    log = (folder/"screen.txt").read_text(errors="replace")
    if rc or "Total wall time" not in log or not (folder/"biased.pmf").exists():
        raise RuntimeError(f"{folder}: {log[-650:]}")
    marker.write_text(json.dumps(info,indent=2))
    print(info,flush=True)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("executable",type=Path)
    ap.add_argument("directory",type=Path)
    ap.add_argument("--pilot",action="store_true")
    args=ap.parse_args()
    cases=[(1,0)] if args.pilot else [(s,i) for s in (1,3) for i in range(len(SEEDS))]
    tasks=[(args.executable.resolve(),args.directory.resolve(),s,i,100 if args.pilot else 10000) for s,i in cases]
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(run_case,tasks))
