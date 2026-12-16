"""Study 14: lowest singlet excitations of polycyclic aromatic hydrocarbons (PAHs) with TDDFT in Psi4.

    python pah_tddft.py build OUTDIR                       write ideal planar geometries (C-C 1.42 A, C-H 1.09 A)
    python pah_tddft.py opt MOLECULE OUTDIR [--threads 8]  B3LYP/def2-SVP geometry (symmetry kept by Psi4)
    python pah_tddft.py td MOLECULE OUTDIR --functional b3lyp|lrc-wpbeh [--per-irrep 3] [--threads 8] [--geometry ideal]

Molecules: acenes naphthalene..pentacene (benchmark against experiment) and compact flakes benzene,
coronene, circumcoronene, circumcircumcoronene. TDDFT is full linear response (not Tamm-Dancoff) in
def2-SVP; each state's transition dipole is classified as polarized along the long or short in-plane axis.
Writes OUTDIR/<molecule>.xyz, <molecule>_opt.xyz/json and <molecule>_<functional>.json.
"""
import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

CC, CH = 1.42, 1.09
A1 = np.array([math.sqrt(3) * CC, 0.0])
A2 = np.array([math.sqrt(3) * CC / 2, 1.5 * CC])
ACENES = {"naphthalene": 2, "anthracene": 3, "tetracene": 4, "pentacene": 5}
FLAKES = {"benzene": 0, "coronene": 1, "circumcoronene": 2, "circumcircumcoronene": 3}
HARTREE_EV = 27.211386245988


def ring_centres(name):
    if name in ACENES:
        return [k * A1 for k in range(ACENES[name])]
    m = FLAKES[name]
    centres = []
    for i in range(-m, m + 1):
        for j in range(-m, m + 1):
            if max(abs(i), abs(j), abs(i + j)) <= m:
                centres.append(i * A1 + j * A2)
    return centres


def build(name):
    """Carbon atoms are the vertices of fused hexagons (pointy-top); H on every two-coordinate carbon."""
    carbons = []
    for c in ring_centres(name):
        for k in range(6):
            ang = math.radians(90 + 60 * k)
            p = c + CC * np.array([math.cos(ang), math.sin(ang)])
            if not any(np.linalg.norm(p - q) < 1e-3 for q in carbons):
                carbons.append(p)
    carbons = np.array(carbons)
    carbons -= carbons.mean(axis=0)
    hydrogens = []
    for i, p in enumerate(carbons):
        nb = [q for j, q in enumerate(carbons) if j != i and np.linalg.norm(p - q) < CC + 0.05]
        if len(nb) == 2:
            out = 2 * p - nb[0] - nb[1]
            hydrogens.append(p + CH * out / np.linalg.norm(out))
    symbols = ["C"] * len(carbons) + ["H"] * len(hydrogens)
    xyz = np.vstack([carbons, np.array(hydrogens)])
    return symbols, np.c_[xyz, np.zeros(len(xyz))]


def write_xyz(path, symbols, xyz, comment=""):
    body = "\n".join(f"{s} {x:.8f} {y:.8f} {z:.8f}" for s, (x, y, z) in zip(symbols, xyz))
    Path(path).write_text(f"{len(symbols)}\n{comment}\n{body}\n")


def read_xyz(path):
    lines = Path(path).read_text().splitlines()
    n = int(lines[0])
    rows = [l.split() for l in lines[2:2 + n]]
    return [r[0] for r in rows], np.array([[float(v) for v in r[1:4]] for r in rows])


def psi4_setup(threads, output, memory="6 GB"):
    import psi4
    psi4.set_num_threads(threads)
    psi4.set_memory(memory)
    psi4.core.set_output_file(str(output), False)
    psi4.set_options({"basis": "def2-svp", "scf_type": "df", "d_convergence": 1e-7, "e_convergence": 1e-8})
    return psi4


def geometry(psi4, symbols, xyz):
    return psi4.geometry("0 1\n" + "\n".join(f"{s} {x:.8f} {y:.8f} {z:.8f}" for s, (x, y, z) in zip(symbols, xyz))
                         + "\nunits angstrom\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("job", choices=("build", "opt", "td"))
    parser.add_argument("molecule", nargs="?")
    parser.add_argument("outdir", nargs="?")
    parser.add_argument("--functional", default="b3lyp")
    parser.add_argument("--per-irrep", type=int, default=3)
    parser.add_argument("--threads", type=int, default=8)
    parser.add_argument("--irreps", choices=("all", "inplane"), default="all",
                        help="inplane: roots only in B2u and B3u, the in-plane-polarized irreps of a planar D2h molecule")
    parser.add_argument("--geometry", choices=("opt", "ideal"), default="opt",
                        help="td on the optimized geometry or on the ideal graphene-lattice one")
    args = parser.parse_args()
    if args.job == "build":
        out = Path(args.molecule)  # first positional is the output folder for "build"
        out.mkdir(parents=True, exist_ok=True)
        for name in list(ACENES) + list(FLAKES):
            symbols, xyz = build(name)
            write_xyz(out / f"{name}.xyz", symbols, xyz, f"{name} ideal planar, C-C {CC} A, C-H {CH} A")
            print(name, symbols.count("C"), symbols.count("H"))
        return
    out = Path(args.outdir)
    start = time.perf_counter()
    if args.job == "opt":
        symbols, xyz = read_xyz(out / f"{args.molecule}.xyz")
        psi4 = psi4_setup(args.threads, out / f"{args.molecule}_opt.out")
        mol = geometry(psi4, symbols, xyz)
        psi4.set_options({"g_convergence": "gau", "geom_maxiter": 100})
        energy = psi4.optimize("b3lyp/def2-svp", molecule=mol)
        final = mol.geometry().np * 0.529177210903
        write_xyz(out / f"{args.molecule}_opt.xyz", [mol.symbol(i).capitalize() for i in range(mol.natom())], final,
                  f"{args.molecule} B3LYP/def2-SVP E={energy:.10f}")
        cc = [np.linalg.norm(final[i] - final[j]) for i in range(mol.natom()) for j in range(i) if
              mol.symbol(i) == mol.symbol(j) == "C" and np.linalg.norm(final[i] - final[j]) < 1.6]
        result = {"energy_Eh": energy, "point_group": mol.schoenflies_symbol(), "cc_min_A": min(cc), "cc_max_A": max(cc)}
    else:
        from psi4.driver.procrouting.response.scf_response import tdscf_excitations
        suffix = "" if args.geometry == "opt" else "_ideal"
        symbols, xyz = read_xyz(out / (f"{args.molecule}_opt.xyz" if args.geometry == "opt" else f"{args.molecule}.xyz"))
        psi4 = psi4_setup(args.threads, out / f"{args.molecule}_{args.functional}{suffix}.out")
        mol = geometry(psi4, symbols, xyz)
        psi4.set_options({"save_jk": True})          # the response solver reuses the SCF's JK object
        energy, wfn = psi4.energy(args.functional, molecule=mol, return_wfn=True)
        nirrep = wfn.nirrep()
        states = [args.per_irrep] * nirrep if nirrep > 1 else args.per_irrep * 4
        if args.irreps == "inplane" and nirrep == 8:           # Psi4 D2h order: Ag B1g B2g B3g Au B1u B2u B3u
            states = [0] * 6 + [args.per_irrep] * 2
        res = tdscf_excitations(wfn, states=states, r_convergence=1e-4)
        coords = wfn.molecule().geometry().np
        heavy = coords[[i for i in range(wfn.molecule().natom()) if wfn.molecule().symbol(i) == "C"]]
        centred = heavy - heavy.mean(axis=0)
        evals, evecs = np.linalg.eigh(centred.T @ centred)
        long_axis, short_axis = evecs[:, 2], evecs[:, 1]
        roots = []
        for r in res:
            dip = np.array(r["ELECTRIC DIPOLE TRANSITION MOMENT (LEN)"])
            along = abs(dip @ long_axis)
            across = abs(dip @ short_axis)
            roots.append({"energy_eV": r["EXCITATION ENERGY"] * HARTREE_EV, "f": r["OSCILLATOR STRENGTH (LEN)"],
                          "symmetry": r["SYMMETRY"], "dipole_long": float(along), "dipole_short": float(across),
                          "polarization": "long" if along > across else "short" if across > 1e-3 else "dark"})
        roots.sort(key=lambda d: d["energy_eV"])
        result = {"functional": args.functional, "basis": "def2-SVP", "geometry": args.geometry, "point_group": mol.schoenflies_symbol(),
                  "n_carbon": symbols.count("C"), "n_hydrogen": symbols.count("H"), "states_requested": states,
                  "ground_energy_Eh": energy, "roots": roots, "axis_ratio": float(math.sqrt(evals[2] / max(evals[1], 1e-9)))}
    result["seconds"] = round(time.perf_counter() - start, 1)
    result["threads"] = args.threads
    tag = "opt" if args.job == "opt" else args.functional + ("" if args.geometry == "opt" else "_ideal")
    (out / f"{args.molecule}_{tag}.json").write_text(json.dumps(result, indent=1))
    print(json.dumps({k: v for k, v in result.items() if k != "roots"}))
    if args.job == "td":
        for r in result["roots"][:8]:
            print(f"  {r['energy_eV']:.3f} eV  f={r['f']:.4f}  {r['symmetry']:>12s}  {r['polarization']}")


if __name__ == "__main__":
    main()
