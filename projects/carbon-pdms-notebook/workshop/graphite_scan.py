"""Use ASE to write paired PBE and PBE-D3(BJ) Quantum ESPRESSO inputs."""
import argparse
import math
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pseudo", required=True, help="carbon PBE UPF filename inside ./pseudo")
    parser.add_argument("--ecutwfc", type=float, required=True, help="wavefunction cutoff, Ry")
    parser.add_argument("--ecutrho", type=float, required=True, help="density cutoff, Ry")
    parser.add_argument("--mesh", type=int, nargs=3, default=(12, 12, 4), metavar=("KX", "KY", "KZ"))
    parser.add_argument("--out", type=Path, default=Path("graphite"))
    args = parser.parse_args()
    if (Path(args.pseudo).name != args.pseudo or args.ecutwfc <= 0
            or args.ecutrho < args.ecutwfc or min(args.mesh) <= 0):
        parser.error("Use a UPF filename, positive mesh and cutoffs with ecutrho >= ecutwfc.")
    from ase import Atoms
    from ase.io import write

    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "pseudo").mkdir(exist_ok=True)
    (args.out / "tmp").mkdir(exist_ok=True)
    a = 2.46  # fixed experimental-scale in-plane lattice constant, Angstroms
    basis = [(0, 0, 0), (1/3, 2/3, 0), (0, 0, 0.5), (2/3, 1/3, 0.5)]
    for d in (3.00, 3.15, 3.30, 3.45, 3.60, 3.80, 4.10):
        cell = [(a, 0, 0), (-a/2, a*math.sqrt(3)/2, 0), (0, 0, 2*d)]
        graphite = Atoms("C4", scaled_positions=basis, cell=cell, pbc=True)
        tag = f"{d:.2f}".replace(".", "p")
        write(args.out / f"POSCAR_{tag}", graphite, format="vasp", direct=True)
        for method in ("pbe", "d3bj"):
            prefix = f"{method}_{tag}"
            settings = {"ecutwfc": args.ecutwfc, "ecutrho": args.ecutrho,
                        "input_dft": "PBE", "occupations": "smearing",
                        "smearing": "mv", "degauss": 0.01}
            if method == "d3bj":
                settings.update(vdw_corr="grimme-d3", dftd3_version=4)
            data = {"control": {"calculation": "scf", "pseudo_dir": "./pseudo",
                                "outdir": "./tmp", "prefix": prefix},
                    "system": settings, "electrons": {"conv_thr": 1e-9}}
            write(args.out / f"{prefix}.in", graphite, format="espresso-in",
                  input_data=data, kpts=tuple(args.mesh), crystal_coordinates=True,
                  pseudopotentials={"C": args.pseudo})
    print(f"Wrote 14 fixed-geometry inputs and 7 POSCAR files in {args.out}.")
    print(f"Place the UPF in {args.out / 'pseudo'}, then run pw.x from {args.out}.")


if __name__ == "__main__":
    main()
