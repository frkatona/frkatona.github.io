"""Time the Study 8 DFT levels on model B before planning the pathway runs.

Run with the Python of the Psi4 environment, from an empty working folder:
    python time_psi4.py [--model B|C] [--cc] [--threads 16] [--out timing.json]

Model B is the hydrogen-capped chain HO-SiH2-(O-SiH2)2-O-SiH3 (18 atoms), built here as an
extended zigzag from a Z-matrix (Si-O 1.64 A, Si-H 1.48 A, O-H 0.96 A, Si-O-Si 145 deg,
O-Si-O 109.5 deg). Model C (45 atoms) replaces each Si-H of B with a staggered methyl
(Si-C 1.87 A, C-H 1.09 A). The geometries only set the cost; they are not optimized.
--cc adds a frozen-core DF-CCSD(T)/cc-pVDZ energy, the coupled-cluster check planned for B.
"""
import argparse
import json
import platform
import time

import numpy as np
import psi4

MODEL_B = """
0 1
Si
O   1 1.64
Si  2 1.64 1 145.0
O   3 1.64 2 109.5 1 180.0
Si  4 1.64 3 145.0 2 180.0
O   5 1.64 4 109.5 3 180.0
Si  6 1.64 5 145.0 4 180.0
O   1 1.64 2 109.5 3 180.0
H   8 0.96 1 120.0 2 180.0
H   1 1.48 2 109.5 8 120.0
H   1 1.48 2 109.5 8 -120.0
H   3 1.48 2 109.5 4 120.0
H   3 1.48 2 109.5 4 -120.0
H   5 1.48 4 109.5 6 120.0
H   5 1.48 4 109.5 6 -120.0
H   7 1.48 6 109.5 5 180.0
H   7 1.48 6 109.5 16 120.0
H   7 1.48 6 109.5 16 -120.0
symmetry c1
"""


SI_H = {9: 0, 10: 0, 11: 2, 12: 2, 13: 4, 14: 4, 15: 6, 16: 6, 17: 6}  # 0-based H index -> its Si


def methylate(molecule):
    """Return model C as an XYZ block: every Si-H of model B becomes a methyl group."""
    xyz = molecule.geometry().np * psi4.constants.bohr2angstroms
    symbols = [molecule.symbol(i) for i in range(molecule.natom())]
    atoms = [(symbols[i], xyz[i]) for i in range(len(xyz)) if i not in SI_H]
    tilt = np.radians(180.0 - 109.47)
    for h, si in SI_H.items():
        u = (xyz[h] - xyz[si]) / np.linalg.norm(xyz[h] - xyz[si])
        p = np.cross(u, xyz[si] - xyz[si - 1 if si else 1]); p /= np.linalg.norm(p)
        q = np.cross(u, p)
        carbon = xyz[si] + 1.87 * u
        atoms.append(("C", carbon))
        for phi in np.radians([60.0, 180.0, 300.0]):
            atoms.append(("H", carbon + 1.09 * (np.cos(tilt) * u + np.sin(tilt) * (np.cos(phi) * p + np.sin(phi) * q))))
    coords = np.array([a[1] for a in atoms])
    gaps = np.linalg.norm(coords[:, None] - coords[None], axis=2) + 99 * np.eye(len(coords))
    hydrogens = [i for i, a in enumerate(atoms) if a[0] == "H"]
    closest_hh = gaps[np.ix_(hydrogens, hydrogens)].min()
    block = "0 1\n" + "\n".join(f"{s} {x:.6f} {y:.6f} {z:.6f}" for s, (x, y, z) in atoms) + "\nsymmetry c1\nno_reorient\nno_com"
    return block, float(closest_hh)


def timed(label, call):
    start = time.perf_counter()
    value = call()
    seconds = time.perf_counter() - start
    print(f"{label}: {seconds:.1f} s", flush=True)
    return value, seconds


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--model", choices=("B", "C"), default="B")
    parser.add_argument("--cc", action="store_true", help="add DF-CCSD(T)/cc-pVDZ (frozen core)")
    parser.add_argument("--threads", type=int, default=16)
    parser.add_argument("--out", default=None, help="default timing_<model>.json")
    args = parser.parse_args()
    psi4.set_num_threads(args.threads)
    psi4.set_memory("12 GB")
    psi4.core.set_output_file(f"time_psi4_{args.model}.out", False)
    molecule = psi4.geometry(MODEL_B, name="model_b")
    closest_hh = None
    if args.model == "C":
        molecule.update_geometry()
        block, closest_hh = methylate(molecule)
        print(f"Model C built; closest H-H contact {closest_hh:.2f} A", flush=True)
        molecule = psi4.geometry(block, name="model_c")
    psi4.set_options({"scf_type": "df", "d_convergence": 1e-8})
    rows = {}
    energy, rows["pbe0-d3bj/def2-svp energy"] = timed("PBE0-D3(BJ)/def2-SVP energy", lambda: psi4.energy("pbe0-d3bj/def2-svp", molecule=molecule))
    grad, rows["pbe0-d3bj/def2-svp gradient"] = timed("PBE0-D3(BJ)/def2-SVP gradient", lambda: psi4.gradient("pbe0-d3bj/def2-svp", molecule=molecule))
    big, rows["pbe0-d3bj/def2-tzvpp energy"] = timed("PBE0-D3(BJ)/def2-TZVPP energy", lambda: psi4.energy("pbe0-d3bj/def2-tzvpp", molecule=molecule))
    result = dict(model={"B": "B, HO-SiH2-(O-SiH2)2-O-SiH3, extended zigzag",
                         "C": "C, HO-SiMe2-(O-SiMe2)2-O-SiMe3, extended zigzag"}[args.model],
                  atoms=molecule.natom(), closest_hh_A=closest_hh, threads=args.threads,
                  psi4=psi4.__version__, machine=platform.processor(), seconds=rows,
                  energy_svp_Eh=energy, energy_tzvpp_Eh=big, max_gradient_Eh_bohr=float(abs(grad.np).max()))
    if args.cc:
        psi4.set_memory("1900 MB")  # this Windows fnocc build miscounts larger allocations and stops
        psi4.set_options({"cc_type": "df", "freeze_core": True})
        cc, rows["df-ccsd(t)/cc-pvdz energy"] = timed("DF-CCSD(T)/cc-pVDZ energy", lambda: psi4.energy("ccsd(t)/cc-pvdz", molecule=molecule))
        result["energy_ccsd_t_dz_Eh"] = cc
        result["basis_functions_cc_pvdz"] = psi4.core.BasisSet.build(molecule, "ORBITAL", "CC-PVDZ").nbf()
    with open(args.out or f"timing_{args.model}.json", "w") as handle:
        json.dump(result, handle, indent=2)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
