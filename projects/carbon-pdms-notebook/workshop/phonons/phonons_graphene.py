"""Study 13: graphene phonons from two Tersoff carbon potentials, and the quantum heat capacity.

    python phonons_graphene.py OUTDIR [--supercell 7] [--qmesh 120]

Needs ASE 3.30 (PYTHONPATH) and the LAMMPS-format potential files beside the notebook's workshop
(interface/BNC.tersoff, SiC.tersoff). For each potential the script finds the static lattice constant of
a flat sheet, computes force constants by finite displacements in a supercell (ASE Phonons, 0.01 A),
samples the dispersion along Gamma-M-K-Gamma and on a dense q-mesh, and integrates the harmonic heat
capacity. Writes dispersion.csv, dos.csv, heat_capacity.csv and phonons.json to OUTDIR.
"""
import argparse
import csv
import json
import math
import time
from pathlib import Path

import numpy as np
from ase import Atoms
from ase.calculators.tersoff import Tersoff
from ase.phonons import Phonons

HERE = Path(__file__).resolve().parent
POTENTIALS = {"Lindsay-Broido (BNC.tersoff)": HERE.parent / "interface/BNC.tersoff",
              "Tersoff 1989 (SiC.tersoff)": HERE.parent / "SiC.tersoff"}
EV_TO_CM = 8065.543937
KB_EV = 8.617333262e-5
R_GAS = 8.314462618
TEMPS = np.r_[np.arange(20, 300, 10), np.arange(300, 1501, 25)].astype(float)


def sheet(a, vacuum=12.0):
    cell = [[a, 0, 0], [a / 2, a * math.sqrt(3) / 2, 0], [0, 0, vacuum]]
    return Atoms("C2", scaled_positions=[[0, 0, 0.5], [1 / 3, 1 / 3, 0.5]], cell=cell, pbc=True)


def lattice_constant(calc):
    """Static minimum of the energy per atom of a flat sheet (parabola through a fine scan)."""
    grid = np.linspace(2.40, 2.60, 41)
    energies = []
    for a in grid:
        atoms = sheet(a)
        atoms.calc = calc
        energies.append(atoms.get_potential_energy() / 2)
    k = int(np.argmin(energies))
    lo, hi = max(k - 3, 0), min(k + 4, len(grid))
    c2, c1, _ = np.polyfit(grid[lo:hi], energies[lo:hi], 2)
    return -c1 / (2 * c2), float(min(energies))


def heat_capacity(freqs_cm, temps):
    """Harmonic Cv per mole of atoms (J/mol/K) from frequencies on a uniform q-mesh (2 atoms per cell)."""
    nu = freqs_cm[freqs_cm > 1e-3] / EV_TO_CM          # eV
    n_modes_total = freqs_cm.size                      # 6 per q-point -> 3 per atom
    out = []
    for t in temps:
        x = nu / (KB_EV * t)
        c = (x**2 * np.exp(x) / np.expm1(x) ** 2).sum()
        out.append(3 * R_GAS * c / n_modes_total)
    return np.array(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("outdir")
    parser.add_argument("--supercell", type=int, default=7)
    parser.add_argument("--qmesh", type=int, default=120)
    args = parser.parse_args()
    out = Path(args.outdir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    summary, dispersion_rows, dos_rows, cv_rows = {}, [], [], {}
    for label, path in POTENTIALS.items():
        start = time.perf_counter()
        calc = Tersoff.from_lammps(path)
        a, e_min = lattice_constant(calc)
        atoms = sheet(a)
        tag = "bnc" if "BNC" in label else "sic"
        ph = Phonons(atoms, Tersoff.from_lammps(path), supercell=(args.supercell, args.supercell, 1), delta=0.01,
                     name=str(out / f"cache_{tag}"))
        ph.run()
        ph.read(acoustic=True)
        path_q = atoms.cell.bandpath("GMKG", npoints=241)
        bands = ph.band_structure(path_q.kpts) * EV_TO_CM
        x, special_x, names = path_q.get_linear_kpoint_axis()
        for k in range(len(x)):
            dispersion_rows.append([label, round(float(x[k]), 6)] + [round(float(f), 3) for f in bands[k]])
        n = args.qmesh
        q = np.array([[i / n, j / n, 0] for i in range(n) for j in range(n)])
        freqs = ph.band_structure(q).ravel() * EV_TO_CM          # q in reduced coordinates of the reciprocal cell
        hist, edges = np.histogram(freqs, bins=np.arange(0, 2601, 5), density=True)
        for lo, value in zip(edges[:-1], hist):
            dos_rows.append([label, lo + 2.5, float(value)])
        cv = heat_capacity(freqs, TEMPS)
        cv_rows[label] = cv
        gamma = ph.band_structure(np.array([[0, 0, 0]]))[0] * EV_TO_CM
        k_point = ph.band_structure(np.array([[2 / 3, 1 / 3, 0]]))[0] * EV_TO_CM  # K for this 60-degree cell
        summary[label] = {"lattice_constant_A": a, "bond_A": a / math.sqrt(3), "energy_per_atom_eV": e_min,
                          "gamma_cm": sorted(float(f) for f in gamma), "K_cm": sorted(float(f) for f in k_point),
                          "max_cm": float(freqs.max()), "min_cm_on_mesh": float(freqs.min()),
                          "cv_300K_J_mol_K": float(np.interp(300, TEMPS, cv)), "cv_1000K_J_mol_K": float(np.interp(1000, TEMPS, cv)),
                          "special_points": dict(zip(names, map(float, special_x))), "seconds": round(time.perf_counter() - start, 1),
                          "supercell": args.supercell, "qmesh": n, "delta_A": 0.01}
        print(label, json.dumps({k: v for k, v in summary[label].items() if k not in ("special_points",)}), flush=True)
    with open(out / "dispersion.csv", "w", newline="") as handle:
        w = csv.writer(handle)
        w.writerow(["potential", "path_coordinate"] + [f"branch{k}_cm" for k in range(6)])
        w.writerows(dispersion_rows)
    with open(out / "dos.csv", "w", newline="") as handle:
        w = csv.writer(handle)
        w.writerow(["potential", "frequency_cm", "dos_per_cm"])
        w.writerows(dos_rows)
    with open(out / "heat_capacity.csv", "w", newline="") as handle:
        w = csv.writer(handle)
        labels = list(cv_rows)
        w.writerow(["T_K"] + [f"cv_J_mol_K {lab}" for lab in labels] + ["classical_3R_J_mol_K"])
        for k, t in enumerate(TEMPS):
            w.writerow([t] + [round(float(cv_rows[lab][k]), 4) for lab in labels] + [round(3 * R_GAS, 4)])
    (out / "phonons.json").write_text(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
