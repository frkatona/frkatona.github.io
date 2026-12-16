"""Study 14 analysis: tabulate TDDFT excitations, benchmark the acenes, and extrapolate the compact flakes.

    python analyze_pah.py GEOMDIR OUTDIR

Reads <molecule>_<functional>[_ideal].json from pah_tddft.py. Acene La/Lb assignment: La is the lowest
state polarized across the short axis, Lb the lowest polarized along the long axis. For the compact
flakes the size scaling is fitted as E = a + b / sqrt(N_C) through benzene, coronene and circumcoronene, all
on the ideal graphene lattice (C-C 1.42 A), and solved for E = 1.53 eV (808 nm). Writes excitations.csv, acenes.csv, flakes.csv, spectra.csv and
absorption.json.
"""
import csv
import json
import math
import sys
from pathlib import Path

import numpy as np

ACENES = ["naphthalene", "anthracene", "tetracene", "pentacene"]
RINGS = {"naphthalene": 2, "anthracene": 3, "tetracene": 4, "pentacene": 5}
FLAKES = ["benzene", "coronene", "circumcoronene"]
FUNCTIONALS = ["b3lyp", "lrc-wpbeh"]
LASER_EV = 1239.84198 / 808
# Experimental band maxima (Biermann and Schmidt 1980, as tabulated by Grimme and Parac 2003) and the
# full-TDDFT values of Richard and Herbert 2011, read from their Table S1 (eV).
REFERENCE = {
    "naphthalene": {"La": {"expt": 4.66, "b3lyp": 4.35, "lrc-wpbeh": 4.66}, "Lb": {"expt": 4.13, "b3lyp": 4.44, "lrc-wpbeh": 4.59}},
    "anthracene": {"La": {"expt": 3.60, "b3lyp": 3.18, "lrc-wpbeh": 3.53}, "Lb": {"expt": 3.64, "b3lyp": 3.83, "lrc-wpbeh": 4.02}},
    "tetracene": {"La": {"expt": 2.88, "b3lyp": 2.41, "lrc-wpbeh": 2.78}, "Lb": {"expt": 3.39, "b3lyp": 3.45, "lrc-wpbeh": 3.65}},
    "pentacene": {"La": {"expt": 2.37, "b3lyp": 1.86, "lrc-wpbeh": 2.26}, "Lb": {"expt": 3.12, "b3lyp": 3.18, "lrc-wpbeh": 3.41}},
}


def load(geom, molecule, functional, ideal=False):
    path = geom / f"{molecule}_{functional}{'_ideal' if ideal else ''}.json"
    return json.loads(path.read_text()) if path.exists() else None


def main(geom, out):
    geom, out = Path(geom), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    rows, acene_rows, flake_rows, spectra = [], [], [], {}
    for molecule in ACENES + FLAKES + ["circumcoronene"]:
        for functional in FUNCTIONALS:
            for ideal in (False, True):
                rec = load(geom, molecule, functional, ideal)
                if rec is None:
                    continue
                for k, r in enumerate(rec["roots"]):
                    rows.append([molecule, functional, "ideal" if ideal else "optimized", rec["n_carbon"], k + 1,
                                 round(r["energy_eV"], 4), round(r["f"], 5), r["symmetry"], r["polarization"]])
    seen = set()
    rows = [r for r in rows if not (tuple(r[:5]) in seen or seen.add(tuple(r[:5])))]
    with open(out / "excitations.csv", "w", newline="") as handle:
        w = csv.writer(handle)
        w.writerow(["molecule", "functional", "geometry", "n_carbon", "root", "energy_eV", "oscillator_strength", "symmetry", "polarization"])
        w.writerows(rows)

    errors = {f: {"La": [], "Lb": []} for f in FUNCTIONALS}
    for molecule in ACENES:
        for functional in FUNCTIONALS:
            rec = load(geom, molecule, functional)
            if rec is None:
                continue
            la = next((r for r in rec["roots"] if r["polarization"] == "short"), None)
            lb = next((r for r in rec["roots"] if r["polarization"] == "long"), None)
            for state, r in (("La", la), ("Lb", lb)):
                if r is None:
                    continue
                ref = REFERENCE[molecule][state]
                acene_rows.append([molecule, RINGS[molecule], functional, state, round(r["energy_eV"], 3), round(r["f"], 4),
                                   ref["expt"], ref[functional], round(r["energy_eV"] - ref["expt"], 3)])
                errors[functional][state].append(r["energy_eV"] - ref["expt"])
    with open(out / "acenes.csv", "w", newline="") as handle:
        w = csv.writer(handle)
        w.writerow(["molecule", "rings", "functional", "state", "this_work_eV", "f", "expt_eV", "richard_herbert_eV", "error_vs_expt_eV"])
        w.writerows(acene_rows)

    fits = {}
    for functional in FUNCTIONALS:
        series = {"lowest": [], "bright": []}
        for molecule in FLAKES:
            for ideal in (False, True):
                rec = load(geom, molecule, functional, ideal)
                if rec is None:
                    continue
                lowest = rec["roots"][0]
                bright = next((r for r in rec["roots"] if r["f"] > 0.05), None)
                flake_rows.append([molecule, functional, "ideal" if ideal else "optimized", rec["n_carbon"],
                                   round(lowest["energy_eV"], 3), round(lowest["f"], 4),
                                   round(bright["energy_eV"], 3) if bright else "", round(bright["f"], 4) if bright else ""])
                if ideal:                                     # the size series uses the ideal lattice for every flake
                    series["lowest"].append((rec["n_carbon"], lowest["energy_eV"]))
                    if bright:
                        series["bright"].append((rec["n_carbon"], bright["energy_eV"]))
                energies = np.linspace(0.5, 8.5, 801)
                spec = sum(r["f"] * np.exp(-0.5 * ((energies - r["energy_eV"]) / 0.15) ** 2) for r in rec["roots"])
                spectra[f"{molecule}|{functional}|{'ideal' if ideal else 'optimized'}"] = spec
        fits[functional] = {}
        for kind, pts in series.items():
            if len(pts) >= 2:
                n = np.array([p[0] for p in pts], float)
                e = np.array([p[1] for p in pts])
                b, a = np.polyfit(1 / np.sqrt(n), e, 1)
                n_laser = (b / (LASER_EV - a)) ** 2 if LASER_EV > a and b > 0 else None
                fits[functional][kind] = {"points": pts, "a_eV": a, "b_eV": b, "N_at_1.53eV": n_laser,
                                          "diameter_nm_at_1.53eV": (2 * math.sqrt(n_laser * 2.62 / math.pi) / 10) if n_laser else None}
    with open(out / "flakes.csv", "w", newline="") as handle:
        w = csv.writer(handle)
        w.writerow(["molecule", "functional", "geometry", "n_carbon", "lowest_eV", "lowest_f", "lowest_bright_eV", "lowest_bright_f"])
        w.writerows(flake_rows)
    energies = np.linspace(0.5, 8.5, 801)
    with open(out / "spectra.csv", "w", newline="") as handle:
        w = csv.writer(handle)
        keys = list(spectra)
        w.writerow(["energy_eV"] + keys)
        for i, e in enumerate(energies):
            w.writerow([round(float(e), 3)] + [round(float(spectra[k][i]), 5) for k in keys])
    summary = {"laser_eV": LASER_EV, "acene_mean_abs_error_eV": {f: {s: float(np.mean(np.abs(v))) if v else None for s, v in d.items()} for f, d in errors.items()},
               "acene_mean_signed_error_eV": {f: {s: float(np.mean(v)) if v else None for s, v in d.items()} for f, d in errors.items()},
               "flake_fits": fits}
    (out / "absorption.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
