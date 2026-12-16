"""Climbing-image NEB at PBE0-D3(BJ)/def2-SVP with one Psi4 process per moving image.

    python neb_psi4.py REACTANT.xyz PRODUCT.xyz OUTDIR [--images 9] [--threads 3]

Run with the Psi4 environment's Python and ASE on PYTHONPATH. Stage 1 relaxes a plain band to
--fmax1 (default 0.10 eV/A); stage 2 turns on the climbing image and converges to --fmax (0.05).
Endpoints must be optimized minima with the same atom order. Rerunning resumes from OUTDIR/band.xyz.
The band uses Psi4's default (75, 302) DFT grid unless --grid says otherwise, since it only has to find
the path; the saddle is refined afterwards on the (99, 590) grid of pathway_common.OPTIONS.
Writes band.xyz (latest band), neb_log.csv (every force call), neb_profile.csv and neb_summary.json.
"""
import argparse
import csv
import json
import sys
import time
from pathlib import Path

import psi4  # noqa: F401  (on Windows this loads the conda LAPACK DLLs numpy.linalg needs)
import numpy as np
from ase.calculators.calculator import Calculator, all_changes
from ase.io import read, write
from ase.mep import NEB, NEBTools
from ase.optimize import FIRE

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pathway_common import KCAL_PER_EH, HARTREE_EV, key_distances, make_worker_calculator  # noqa: E402


def kabsch(reference, moved):
    """Rotation R with moved - centroid = (reference - centroid) @ R.T for a rigid motion."""
    a = reference - reference.mean(axis=0)
    b = moved - moved.mean(axis=0)
    u, _, vt = np.linalg.svd(a.T @ b)
    d = np.sign(np.linalg.det(u @ vt))
    return (u @ np.diag([1, 1, d]) @ vt).T, a, b


class RigidEndpoint(Calculator):
    """Energy and forces of an optimized endpoint, carried along when NEB re-aligns it."""
    implemented_properties = ["energy", "forces"]

    def __init__(self, positions, energy, forces):
        super().__init__()
        self.reference, self.energy, self.forces = positions.copy(), energy, forces.copy()

    def calculate(self, atoms=None, properties=("energy",), system_changes=all_changes):
        super().calculate(atoms, properties, system_changes)
        rotation, a, b = kabsch(self.reference, self.atoms.positions)
        if np.abs(a @ rotation.T - b).max() > 1e-4:
            raise RuntimeError("endpoint moved by more than a rigid rotation and translation")
        self.results = {"energy": self.energy, "forces": self.forces @ rotation.T}


def evaluate_once(atoms, tag, folder, threads, options):
    calc = make_worker_calculator(threads, tag, folder, options)
    atoms.calc = calc
    energy, forces = atoms.get_potential_energy(), atoms.get_forces()
    calc.close()
    return energy, forces


def write_profile(out, images, energies):
    """neb_profile.csv and climbing_image.xyz from a band and its energies (kcal/mol vs the reactant)."""
    path = np.concatenate([[0], np.cumsum([np.linalg.norm(images[i].positions - images[i - 1].positions) for i in range(1, len(images))])])
    with open(out / "neb_profile.csv", "w", newline="") as handle:
        w = csv.writer(handle)
        w.writerow(["image", "path_A", "energy_kcal_mol", "O_h-Si_e_A", "Si_e-O_f_A", "O_f-H_h_A", "O_h-H_h_A"])
        for i, (im, s, e) in enumerate(zip(images, path, energies)):
            d = key_distances(im.positions)
            w.writerow([i, round(s, 4), round(e, 4)] + [round(d[k], 4) for k in ("O_h-Si_e", "Si_e-O_f", "O_f-H_h", "O_h-H_h")])
    top = int(np.argmax(energies))
    write(out / "climbing_image.xyz", images[top])
    return top


def report_only(out):
    """Summarize a stopped run from band.xyz and the last neb_log.csv row, without new DFT."""
    images = read(out / "band.xyz", index=":")
    with open(out / "neb_log.csv", newline="") as handle:
        rows = list(csv.DictReader(handle))
    last = rows[-1]
    energies = [float(last[f"E{i}_kcal"]) for i in range(len(images))]
    top = write_profile(out, images, energies)
    stages = {stage: [r for r in rows if r["stage"] == stage] for stage in ("plain", "climb")}
    summary = {"images_moving": len(images) - 2, "stopped_early": True, "force_calls": len(rows),
               "stage_calls": {k: len(v) for k, v in stages.items()},
               "last_residual_eV_A": float(last["residual_eV_A"]), "last_stage": last["stage"],
               "climb_energy_range_kcal": [min(float(r[f"E{r['imax']}_kcal"]) for r in stages["climb"]),
                                           max(float(r[f"E{r['imax']}_kcal"]) for r in stages["climb"])] if stages["climb"] else None,
               "barrier_raw_kcal": max(energies), "reaction_energy_kcal": energies[-1], "highest_image": top,
               "highest_image_key_distances_A": key_distances(images[top].positions)}
    (out / "neb_summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("reactant")
    parser.add_argument("product")
    parser.add_argument("outdir")
    parser.add_argument("--images", type=int, default=9, help="moving images")
    parser.add_argument("--threads", type=int, default=3, help="Psi4 threads per image")
    parser.add_argument("--k", type=float, default=0.1, help="spring constant, eV/A^2")
    parser.add_argument("--fmax1", type=float, default=0.10)
    parser.add_argument("--fmax", type=float, default=0.05)
    parser.add_argument("--steps", type=int, default=600)
    parser.add_argument("--grid", default="75,302", help="DFT radial,spherical points for the band (path finding only)")
    parser.add_argument("--report-only", action="store_true", help="summarize a stopped run without new calculations")
    args = parser.parse_args()
    if args.report_only:
        return report_only(Path(args.outdir).resolve())

    out = Path(args.outdir).resolve()
    workers = out / "workers"
    workers.mkdir(parents=True, exist_ok=True)
    reactant, product = read(args.reactant), read(args.product)
    band_file = out / "band.xyz"
    radial, spherical = (int(v) for v in args.grid.split(","))
    options = {"dft_radial_points": radial, "dft_spherical_points": spherical}
    endpoint_file = out / "endpoints.json"
    ends = json.loads(endpoint_file.read_text()) if endpoint_file.exists() else {}
    if ends.get("grid") != args.grid:  # endpoint energies must come from the band's own grid
        ends = {"grid": args.grid}
        for name, atoms in (("reactant", reactant), ("product", product)):
            e, f = evaluate_once(atoms.copy(), f"end_{name}", workers, 8, options)
            ends[name] = {"energy_eV": e, "forces": f.tolist(), "max_force": float(np.linalg.norm(f, axis=1).max())}
        endpoint_file.write_text(json.dumps(ends))
    print(f"grid {args.grid}; endpoint max forces (eV/A):", {k: round(v["max_force"], 4) for k, v in ends.items() if k != "grid"}, flush=True)

    if band_file.exists():
        images = read(band_file, index=":")
        assert len(images) == args.images + 2, "band.xyz has a different image count"
        print(f"resuming from {band_file}", flush=True)
    else:
        images = [reactant] + [reactant.copy() for _ in range(args.images)] + [product]
    images[0].calc = RigidEndpoint(images[0].positions, ends["reactant"]["energy_eV"], np.array(ends["reactant"]["forces"]))
    images[-1].calc = RigidEndpoint(images[-1].positions, ends["product"]["energy_eV"], np.array(ends["product"]["forces"]))
    calcs = []
    for i in range(1, args.images + 1):
        calcs.append(make_worker_calculator(args.threads, f"img{i:02d}", workers, options))
        images[i].calc = calcs[-1]
    neb = NEB(images, k=args.k, climb=False, method="improvedtangent", parallel=True,
              remove_rotation_and_translation=True)
    if not band_file.exists():
        neb.interpolate(method="idpp")
        write(out / "band_initial.xyz", images)

    e0 = ends["reactant"]["energy_eV"]
    log_path = out / "neb_log.csv"
    new_log = not log_path.exists()
    log = open(log_path, "a", newline="")
    writer = csv.writer(log)
    if new_log:
        writer.writerow(["call", "stage", "seconds", "residual_eV_A", "imax"] + [f"E{i}_kcal" for i in range(len(images))])
    state = {"call": 0, "stage": "plain", "t": time.perf_counter()}

    def record():
        state["call"] += 1
        energies = [(im.get_potential_energy() - e0) / HARTREE_EV * KCAL_PER_EH for im in images]
        fmax = float(neb.get_residual())  # stored by the last force call; no new DFT
        now = time.perf_counter()
        writer.writerow([state["call"], state["stage"], round(now - state["t"], 1), round(fmax, 4), neb.imax]
                        + [round(e, 3) for e in energies])
        log.flush()
        state["t"] = now
        write(band_file, images)

    stages = [("plain", args.fmax1, False), ("climb", args.fmax, True)]
    converged = {}
    for name, fmax, climb in stages:
        state["stage"] = name
        neb.climb = climb
        opt = FIRE(neb, maxstep=0.1, logfile=str(out / f"fire_{name}.log"))
        opt.attach(record, interval=1)
        converged[name] = bool(opt.run(fmax=fmax, steps=args.steps))
        print(f"stage {name}: converged={converged[name]} after {opt.nsteps} steps", flush=True)
    for calc in calcs:
        calc.close()

    tools = NEBTools(images)
    barrier, delta = tools.get_barrier(fit=True)
    raw_barrier, _ = tools.get_barrier(fit=False)
    energies = [(im.get_potential_energy() - e0) / HARTREE_EV * KCAL_PER_EH for im in images]
    top = write_profile(out, images, energies)
    summary = {"images_moving": args.images, "spring_eV_A2": args.k, "grid": args.grid, "converged": converged,
               "barrier_fit_kcal": barrier / HARTREE_EV * KCAL_PER_EH, "barrier_raw_kcal": raw_barrier / HARTREE_EV * KCAL_PER_EH,
               "reaction_energy_kcal": delta / HARTREE_EV * KCAL_PER_EH, "highest_image": top,
               "highest_image_key_distances_A": key_distances(images[top].positions), "force_calls": state["call"]}
    (out / "neb_summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1), flush=True)


if __name__ == "__main__":
    main()
