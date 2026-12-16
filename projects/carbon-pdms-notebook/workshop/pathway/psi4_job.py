"""One Psi4 job on one geometry at PBE0-D3(BJ)/def2-SVP (settings in pathway_common.py).

    python psi4_job.py aseopt IN.xyz OUT [--fmax 0.002] [--restraints '[[7, 4, 3.0, 5.0]]']
                                                                   minimum by ASE BFGS in Cartesians; optional
                                                                   Hookean restraints [i, j, r0 A, k eV/A^2], 0-based
    python psi4_job.py opt    IN.xyz OUT [--threads 16]            minimum by optking (gau_tight); --optking adds constraints
    python psi4_job.py ts     IN.xyz OUT [--hessian H.hess]        transition state (RS-PRFO)
    python psi4_job.py freq   IN.xyz OUT                           Hessian, frequencies, normal modes
    python psi4_job.py irc    IN.xyz OUT --hessian H.hess --direction forward|backward
    python psi4_job.py energy IN.xyz OUT --method wb97m-d3bj/def2-tzvpp [--options '{...}']

Every job writes OUT.json (and OUT.xyz for opt, ts and irc, OUT.hess for freq) plus OUT.out.
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pathway_common import (BOHR_A, HARTREE_EV, LEVEL, key_distances, make_inprocess_calculator,  # noqa: E402
                            psi4_block, read_xyz, setup_psi4, write_xyz)


def write_hessian(path, hessian):
    """Cartesian Hessian (Eh/bohr^2) in the CFOUR FCMFINAL layout that optking reads."""
    n = hessian.shape[0]
    rows = [" ".join(f"{v:20.12e}" for v in hessian.reshape(-1)[i:i + 3]) for i in range(0, n * n, 3)]
    Path(path).write_text(f"{n // 3:5d}{n:5d}\n" + "\n".join(rows) + "\n")


def mode_bond_changes(coords, mode):
    """First-order change of each key bond length along a (Cartesian) normal-mode vector."""
    from pathway_common import KEY_BONDS
    out = {}
    for name, (i, j) in KEY_BONDS.items():
        r = coords[i] - coords[j]
        out[name] = float(np.dot(mode[i] - mode[j], r / np.linalg.norm(r)))
    return out


def vibrations(wfn, coords):
    info = wfn.frequency_analysis
    labels = list(info["TRV"].data)
    omega = np.array(info["omega"].data)
    modes = np.array(info["x"].data)  # columns: Cartesian displacements, not mass weighted
    keep = [k for k, lab in enumerate(labels) if lab == "V"]
    freqs = [float(-abs(omega[k].imag) if abs(omega[k].imag) > 1e-8 else omega[k].real) for k in keep]
    imaginary = [k for k in keep if abs(omega[k].imag) > 1e-8]
    result = {"frequencies_cm": freqs, "n_imaginary": len(imaginary)}
    if imaginary:
        k = max(imaginary, key=lambda m: abs(omega[m].imag))
        vector = modes[:, k].reshape(-1, 3)
        result["imaginary_mode"] = vector.tolist()
        result["imaginary_mode_bond_changes"] = mode_bond_changes(coords, vector)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("job", choices=("aseopt", "opt", "ts", "freq", "irc", "energy"))
    parser.add_argument("geometry")
    parser.add_argument("out")
    parser.add_argument("--threads", type=int, default=16)
    parser.add_argument("--memory", default="8 GB")
    parser.add_argument("--hessian", help="Cartesian Hessian file to start a ts or irc job")
    parser.add_argument("--direction", default="forward")
    parser.add_argument("--points", type=int, default=40)
    parser.add_argument("--method", default=LEVEL)
    parser.add_argument("--options", default="{}", help="extra Psi4 options as JSON")
    parser.add_argument("--charge", type=int, default=0)
    parser.add_argument("--fmax", type=float, default=0.002, help="aseopt force threshold, eV/A")
    parser.add_argument("--convergence", default="gau_tight", help="optking g_convergence for opt and ts")
    parser.add_argument("--steps", type=int, default=1000)
    parser.add_argument("--restraints", default="[]", help="aseopt Hookean restraints as JSON [[i, j, r0, k], ...]")
    parser.add_argument("--targets", default="[]", help="aseopt two-sided harmonic restraints as JSON [[i, j, r0, k], ...]")
    parser.add_argument("--optking", default="{}", help='extra optking keywords as JSON, e.g. {"ranged_distance": "8 5 2.9 3.1"}')
    args = parser.parse_args()

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    symbols, coords, _ = read_xyz(args.geometry)
    psi4 = setup_psi4(args.threads, out.with_suffix(".out"), args.memory, json.loads(args.options))
    molecule = psi4.geometry(psi4_block(symbols, coords, args.charge), name=out.name.replace("-", "_"))
    start = time.perf_counter()
    result = {"job": args.job, "input": str(args.geometry), "method": args.method if args.job == "energy" else LEVEL,
              "threads": args.threads, "psi4": psi4.__version__}

    if args.job == "aseopt":
        from ase import Atoms
        from ase.constraints import Hookean
        from ase.optimize import BFGS
        atoms = Atoms(symbols, positions=coords)
        atoms.calc = make_inprocess_calculator(psi4, out.with_suffix(".out"))
        from pathway_common import HarmonicDistance
        restraints, targets = json.loads(args.restraints), json.loads(args.targets)
        constraints = [Hookean(int(i), int(j), float(k), rt=float(r0)) for i, j, r0, k in restraints]
        constraints += [HarmonicDistance(i, j, r0, k) for i, j, r0, k in targets]
        if constraints:
            atoms.set_constraint(constraints)
        # ASE cannot read back a trajectory holding the custom HarmonicDistance restraint, so skip it then
        trajectory = None if targets else str(out.with_suffix(".traj"))
        opt = BFGS(atoms, maxstep=0.15, logfile=str(out.with_suffix(".bfgs")), trajectory=trajectory)
        converged = bool(opt.run(fmax=args.fmax, steps=args.steps))
        energy = atoms.calc.results["energy"] / HARTREE_EV
        force = float(np.linalg.norm(atoms.calc.results["forces"], axis=1).max())
        write_xyz(out.with_suffix(".xyz"), symbols, atoms.positions, f"aseopt {LEVEL} E={energy:.10f}")
        result.update(energy_Eh=energy, steps=opt.nsteps, converged=converged, max_dft_force_eV_A=force,
                      restraints=restraints, targets=targets, key_distances_A=key_distances(atoms.positions) if len(symbols) in (18, 21) else None)

    elif args.job in ("opt", "ts"):
        options = {"g_convergence": args.convergence, "geom_maxiter": 300}
        keywords = json.loads(args.optking)
        if args.job == "ts":
            options.update({"opt_type": "ts", "full_hess_every": -1 if args.hessian else 0})
            if args.hessian:
                keywords.update({"cart_hess_read": True, "hessian_file": str(Path(args.hessian).resolve())})
        psi4.set_options(options)
        energy, history = psi4.optimize(LEVEL, molecule=molecule, return_history=True, optimizer_keywords=keywords)
        final = molecule.geometry().np * BOHR_A
        write_xyz(out.with_suffix(".xyz"), symbols, final, f"{args.job} {LEVEL} E={energy:.10f}")
        result.update(energy_Eh=energy, steps=len(history["energy"]), key_distances_A=key_distances(final) if len(symbols) in (18, 21) else None)

    elif args.job == "freq":
        energy, wfn = psi4.frequency(LEVEL, molecule=molecule, return_wfn=True)
        write_hessian(out.with_suffix(".hess"), np.array(wfn.hessian().np))
        result.update(energy_Eh=energy, **vibrations(wfn, coords))
        result["masses_amu"] = [molecule.mass(i) for i in range(molecule.natom())]
        result["coordinates_A"] = coords.tolist()
        result["symbols"] = symbols

    elif args.job == "irc":
        import optking
        method, basis = LEVEL.split("/")  # optking's Psi4 wrapper takes the basis from the BASIS option
        psi4.set_options({"basis": basis, "opt_type": "irc", "irc_direction": args.direction, "irc_points": args.points,
                          "irc_step_size": 0.2, "g_convergence": "gau_tight"})
        output = optking.optimize_psi4(method, hessian_file=str(Path(args.hessian).resolve()), cart_hess_read=True)
        if "irc_rxn_path" not in output.get("extras", {}):
            raise RuntimeError(f"IRC failed: {output.get('error')}")
        path = [p for p in output["extras"]["irc_rxn_path"] if p]
        frames = [np.array(p["x"]).reshape(-1, 3) * BOHR_A for p in path]
        with open(out.with_suffix(".xyz"), "w") as handle:
            for p, xyz in zip(path, frames):
                handle.write(f"{len(symbols)}\nIRC step {p['step_number']} E={p['energy']:.10f}\n")
                handle.write("\n".join(f"{s:2s} {x:14.8f} {y:14.8f} {z:14.8f}" for s, (x, y, z) in zip(symbols, xyz)) + "\n")
        write_xyz(out.parent / f"{out.name}_last.xyz", symbols, frames[-1], f"last IRC point, {args.direction}")
        result.update(direction=args.direction, success=bool(output.get("success", True)),
                      points=[{"step": p["step_number"], "energy_Eh": p["energy"], "arc_length": p.get("arc_dist"),
                               "key_distances_A": key_distances(x)} for p, x in zip(path, frames)])

    else:
        energy = psi4.energy(args.method, molecule=molecule)
        result.update(energy_Eh=energy)
        for name in ("SCF TOTAL ENERGY", "MP2 TOTAL ENERGY", "MP2 CORRELATION ENERGY", "CCSD TOTAL ENERGY",
                     "CCSD CORRELATION ENERGY", "(T) CORRECTION ENERGY", "CCSD(T) TOTAL ENERGY", "DISPERSION CORRECTION ENERGY"):
            if psi4.core.has_scalar_variable(name):
                result[name.lower().replace(" ", "_").replace("(", "").replace(")", "")] = psi4.core.scalar_variable(name)

    result["seconds"] = round(time.perf_counter() - start, 1)
    out.with_suffix(".json").write_text(json.dumps(result, indent=1))
    print(json.dumps({k: v for k, v in result.items() if k not in ("imaginary_mode", "coordinates_A", "points")}, indent=1)[:3000])


if __name__ == "__main__":
    main()
