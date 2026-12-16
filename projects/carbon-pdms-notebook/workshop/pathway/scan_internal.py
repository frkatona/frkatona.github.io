"""Relaxed synchronous scan of the four ring distances for the chain-internal route (model B').

    python scan_internal.py PRODUCT.xyz OUTDIR [--points 10] [--threads 16] [--k 10]

Starting from the ring + disiloxane complex, the four Si-O distances of the four-centred ring are
pulled together from their product values toward reactant values (O_h-Si_e and O_f-Si_x 3.2 A
apart, Si_e-O_f and O_h-Si_x bonded at 1.67 A) in equal steps of lambda. Each point is a
psi4_job.py aseopt run with two-sided harmonic restraints (k eV/A^2) on all four distances,
started from the previous point. Writes scan.csv (lambda, the four distances reached, DFT energy
relative to the start) and point_XX.xyz. The highest point seeds the saddle search; the last one,
released, gives the reactant-side minimum. A synchronous path is an upper bound to the true one.
"""
import argparse
import csv
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pathway_common import KCAL_PER_EH, read_xyz  # noqa: E402

PAIRS = {"O_h-Si_e": (7, 4), "Si_e-O_f": (4, 5), "O_f-Si_x": (5, 8), "O_h-Si_x": (7, 8)}
REACTANT_SIDE = {"O_h-Si_e": 3.2, "Si_e-O_f": 1.67, "O_f-Si_x": 3.2, "O_h-Si_x": 1.67}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("product")
    parser.add_argument("outdir")
    parser.add_argument("--points", type=int, default=10)
    parser.add_argument("--threads", type=int, default=16)
    parser.add_argument("--k", type=float, default=10.0)
    args = parser.parse_args()
    out = Path(args.outdir)
    out.mkdir(parents=True, exist_ok=True)
    _, x0, _ = read_xyz(args.product)
    start = {name: float(np.linalg.norm(x0[i] - x0[j])) for name, (i, j) in PAIRS.items()}
    e0 = json.loads(Path(args.product).with_suffix(".json").read_text())["energy_Eh"]
    rows, previous = [], Path(args.product)
    for step in range(1, args.points + 1):
        lam = step / args.points
        targets = [[i, j, start[n] + lam * (REACTANT_SIDE[n] - start[n]), args.k] for n, (i, j) in PAIRS.items()]
        name = out / f"point_{step:02d}"
        if not name.with_suffix(".json").exists():
            with open(name.with_suffix(".log"), "w") as log:
                subprocess.run([sys.executable, str(HERE / "psi4_job.py"), "aseopt", str(previous), str(name),
                                "--threads", str(args.threads), "--fmax", "0.02", "--steps", "400",
                                "--targets", json.dumps(targets)], stdout=log, stderr=subprocess.STDOUT, check=True)
        result = json.loads(name.with_suffix(".json").read_text())
        _, x, _ = read_xyz(name.with_suffix(".xyz"))
        reached = {n: float(np.linalg.norm(x[i] - x[j])) for n, (i, j) in PAIRS.items()}
        rows.append([round(lam, 3)] + [round(reached[n], 4) for n in PAIRS] + [round((result["energy_Eh"] - e0) * KCAL_PER_EH, 3), result["steps"]])
        print(f"lambda {lam:.2f}: " + ", ".join(f"{n} {reached[n]:.2f}" for n in PAIRS) + f"; E {rows[-1][-2]:.2f} kcal/mol", flush=True)
        previous = name.with_suffix(".xyz")
    with open(out / "scan.csv", "w", newline="") as handle:
        w = csv.writer(handle)
        w.writerow(["lambda"] + [f"{n}_A" for n in PAIRS] + ["energy_kcal_mol_vs_product_complex", "steps"])
        w.writerows(rows)


if __name__ == "__main__":
    main()
