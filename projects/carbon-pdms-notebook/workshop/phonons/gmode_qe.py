"""Study 13 DFT check: graphene's Raman-active G mode (in-plane optical, Gamma) by frozen phonons in pw.x.

    python gmode_qe.py PATH_TO_PW OUTDIR [--threads 4]

PBE, PAW pseudopotential from ../periodic, 50/400 Ry, 24 x 24 x 1 k-mesh and Marzari-Vanderbilt smearing
of 0.01 Ry unless --kmesh/--degauss say otherwise, 15 A of vacuum. The G mode sits on a Kohn anomaly, so
its adiabatic frequency depends on k-sampling and smearing; run two settings to see how much. Step 1 fits the lattice constant to five energies; step 2 displaces the two
atoms of the cell by +/-u in opposite directions along x and fits force against displacement. The
frequency is omega = sqrt(k_eff / mu) with mu = m_C / 2 for the relative coordinate.
Writes gmode.json and keeps each pw.x run in its own folder.
"""
import argparse
import json
import math
import os
import re
import subprocess
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PSEUDO_DIR = (HERE.parent / "periodic").resolve()
RY_EV, BOHR_A = 13.605693123, 0.529177210903
AMU_KG, EV_J, ANG_M, C_CM = 1.66053906660e-27, 1.602176634e-19, 1e-10, 2.99792458e10
M_C = 12.011


KMESH, DEGAUSS = 24, 0.01


def write_input(folder, a, shift):
    """Atoms at (0,0) and (1/3,1/3) of a 60-degree cell; shift (A) moves atom 1 by +shift and atom 2 by -shift in x."""
    folder.mkdir(parents=True, exist_ok=True)
    h = a * math.sqrt(3) / 2
    second = np.array([a / 2, h / 3])          # (a1 + a2)/3 for a1 = (a,0), a2 = (a/2, h)
    text = f"""&control
 calculation='scf',prefix='gr',pseudo_dir='{PSEUDO_DIR.as_posix()}',outdir='./tmp',disk_io='none',tprnfor=.true.
/
&system
 ibrav=0,nat=2,ntyp=1,ecutwfc=50,ecutrho=400,input_dft='PBE',
 occupations='smearing',smearing='mv',degauss={DEGAUSS},
/
&electrons
 conv_thr=1.0d-10
/
ATOMIC_SPECIES
C 12.011 C.pbe-n-kjpaw_psl.1.0.0.UPF
CELL_PARAMETERS angstrom
{a:.8f} 0 0
{a / 2:.8f} {h:.8f} 0
0 0 15.0
ATOMIC_POSITIONS angstrom
C {shift:.8f} 0 7.5
C {second[0] - shift:.8f} {second[1]:.8f} 7.5
K_POINTS automatic
{KMESH} {KMESH} 1 0 0 0
"""
    (folder / "pw.in").write_text(text)


def run(exe, folder, threads):
    out = folder / "pw.out"
    if not out.exists() or "JOB DONE" not in out.read_text(errors="ignore"):
        with open(out, "w") as handle:
            subprocess.run([exe, "-in", "pw.in"], cwd=folder, stdout=handle, stderr=subprocess.STDOUT, check=True,
                           env=dict(os.environ, OMP_NUM_THREADS=str(threads), MKL_NUM_THREADS=str(threads)))
    text = out.read_text(errors="ignore")
    energy = float(re.findall(r"!\s+total energy\s+=\s+(-?\d+\.\d+)", text)[-1]) * RY_EV
    forces = [list(map(float, m)) for m in re.findall(r"atom\s+\d+ type\s+\d+\s+force =\s+(-?\d+\.\d+)\s+(-?\d+\.\d+)\s+(-?\d+\.\d+)", text)][:2]
    return energy, np.array(forces) * RY_EV / BOHR_A   # eV, eV/A


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("pw")
    parser.add_argument("outdir")
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--kmesh", type=int, default=24)
    parser.add_argument("--degauss", type=float, default=0.01, help="Ry")
    args = parser.parse_args()
    global KMESH, DEGAUSS
    KMESH, DEGAUSS = args.kmesh, args.degauss
    out = Path(args.outdir).resolve()
    grid = np.array([2.450, 2.458, 2.466, 2.474, 2.482])
    energies = []
    for a in grid:
        write_input(out / f"a_{a:.3f}", a, 0.0)
        energies.append(run(args.pw, out / f"a_{a:.3f}", args.threads)[0] / 2)
    c2, c1, _ = np.polyfit(grid, energies, 2)
    a0 = -c1 / (2 * c2)
    shifts = np.array([-0.010, -0.005, 0.005, 0.010])
    force_x = []
    for u in shifts:
        folder = out / f"u_{u:+.3f}"
        write_input(folder, a0, u)
        force_x.append(run(args.pw, folder, args.threads)[1][0, 0])
    slope = np.polyfit(2 * shifts, force_x, 1)[0]          # force on atom 1 vs relative displacement (eV/A^2)
    k_eff = -slope                                          # F1 = -k (u1 - u2) for the Gamma optical mode, so omega^2 = k / mu
    mu = M_C / 2 * AMU_KG
    omega = math.sqrt(k_eff * EV_J / ANG_M**2 / mu)
    result = {"kmesh": KMESH, "degauss_Ry": DEGAUSS, "lattice_constant_A": a0, "bond_A": a0 / math.sqrt(3), "energies_eV_per_atom": dict(zip(map(float, grid), energies)),
              "shifts_A": shifts.tolist(), "force_atom1_x_eV_A": force_x, "k_eff_eV_A2": k_eff,
              "g_mode_cm": omega / (2 * math.pi * C_CM)}
    (out / "gmode.json").write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
