"""Small random-torsion conformer search for the model B reactant chain at the DFT level.

    python conformers.py START.xyz OUTDIR [--count 12] [--workers 8] [--threads 4] [--seed 20261211]

Each start rotates the seven backbone bonds of START.xyz (including the hydroxyl rotor) by random
multiples of 60 degrees, rejects starts with any non-bonded contact under 1.6 A, then runs
psi4_job.py aseopt (fmax 0.01 eV/A). Writes conformers.csv sorted by energy. This is a modest
stand-in for a CREST search, which needs xTB.
"""
import argparse
import csv
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pathway_common import KCAL_PER_EH, key_distances, read_xyz, write_xyz  # noqa: E402

BACKBONE = [(7, 0), (0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6)]  # O_h-Si_a ... O_f-Si_g


def bonds(symbols, xyz):
    radii = {"H": 0.32, "O": 0.66, "Si": 1.11}
    pairs = set()
    for i in range(len(xyz)):
        for j in range(i + 1, len(xyz)):
            if np.linalg.norm(xyz[i] - xyz[j]) < 1.25 * (radii[symbols[i]] + radii[symbols[j]]):
                pairs.add((i, j))
    return pairs


def side(pairs, n, i, j):
    """Atoms reached from j without crossing the bond i-j."""
    seen, stack = {j}, [j]
    while stack:
        a = stack.pop()
        for p, q in pairs:
            for u, v in ((p, q), (q, p)):
                if u == a and v not in seen and not (u == j and v == i):
                    seen.add(v)
                    stack.append(v)
    return sorted(seen - {j})


def rotate(xyz, axis_from, axis_to, atoms, degrees):
    axis = xyz[axis_to] - xyz[axis_from]
    axis /= np.linalg.norm(axis)
    t = np.radians(degrees)
    out = xyz.copy()
    for a in atoms:
        v = xyz[a] - xyz[axis_to]
        out[a] = xyz[axis_to] + v * np.cos(t) + np.cross(axis, v) * np.sin(t) + axis * np.dot(axis, v) * (1 - np.cos(t))
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("start")
    parser.add_argument("outdir")
    parser.add_argument("--count", type=int, default=12)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--seed", type=int, default=20261211)
    args = parser.parse_args()
    out = Path(args.outdir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    symbols, xyz0, _ = read_xyz(args.start)
    pairs = bonds(symbols, xyz0)
    rng = np.random.default_rng(args.seed)
    starts = []
    while len(starts) < args.count:
        xyz = xyz0.copy()
        angles = rng.integers(0, 6, len(BACKBONE)) * 60
        for (i, j), angle in zip(BACKBONE, angles):
            xyz = rotate(xyz, i, j, side(pairs, len(xyz), i, j), angle)
        gaps = np.linalg.norm(xyz[:, None] - xyz[None], axis=2)
        nonbonded = [gaps[i, j] for i in range(len(xyz)) for j in range(i + 1, len(xyz)) if (i, j) not in pairs]
        if min(nonbonded) >= 1.6:
            name = f"c{len(starts):02d}"
            write_xyz(out / f"{name}_start.xyz", symbols, xyz, f"{name} torsions {angles.tolist()}")
            starts.append((name, angles.tolist()))

    def job(item):
        name, angles = item
        target = out / name
        if not target.with_suffix(".json").exists():
            with open(target.with_suffix(".log"), "w") as log:
                subprocess.run([sys.executable, str(HERE / "psi4_job.py"), "aseopt", str(out / f"{name}_start.xyz"), str(target),
                                "--threads", str(args.threads), "--fmax", "0.01", "--steps", "400"],
                               stdout=log, stderr=subprocess.STDOUT)
        result = json.loads(target.with_suffix(".json").read_text()) if target.with_suffix(".json").exists() else {}
        return name, angles, result

    with ThreadPoolExecutor(args.workers) as pool:
        results = list(pool.map(job, starts))
    done = [(n, a, r) for n, a, r in results if r.get("converged")]
    e_min = min(r["energy_Eh"] for _, _, r in done)
    with open(out / "conformers.csv", "w", newline="") as handle:
        w = csv.writer(handle)
        w.writerow(["name", "start_torsions_deg", "energy_Eh", "relative_kcal_mol", "O_h-Si_e_A", "steps"])
        for n, a, r in sorted(done, key=lambda t: t[2]["energy_Eh"]):
            w.writerow([n, " ".join(map(str, a)), f"{r['energy_Eh']:.8f}", f"{(r['energy_Eh'] - e_min) * KCAL_PER_EH:.3f}",
                        f"{r['key_distances_A']['O_h-Si_e']:.3f}", r["steps"]])
    print(f"{len(done)} of {len(starts)} converged; lowest {min(done, key=lambda t: t[2]['energy_Eh'])[0]}")


if __name__ == "__main__":
    main()
