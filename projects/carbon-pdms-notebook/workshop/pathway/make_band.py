"""Starting band for the NEB: resample a chain of geometries at equal Cartesian spacing.

    python make_band.py OUT.xyz N FIRST.xyz MIDDLE1.xyz ... LAST.xyz

Each geometry is aligned onto the previous one (Kabsch), the piecewise-linear path through them is
divided into N + 1 equal segments, and the N + 2 points are written as an ASE-readable multi-frame
file. Used to seed the reaction-step NEB with the chemical segment of the full-path band instead of
a fresh interpolation.
"""
import sys
from pathlib import Path

import psi4  # noqa: F401  (on Windows this loads the conda LAPACK DLLs numpy.linalg needs)
import numpy as np
from ase import Atoms
from ase.io import write

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pathway_common import read_xyz  # noqa: E402


def align(moving, target):
    a, b = moving - moving.mean(0), target - target.mean(0)
    u, _, vt = np.linalg.svd(a.T @ b)
    d = np.sign(np.linalg.det(u @ vt))
    return a @ (u @ np.diag([1, 1, d]) @ vt) + target.mean(0)


def main(out, n, paths):
    symbols, chain = None, []
    for path in paths:
        s, x, _ = read_xyz(path)
        symbols = symbols or s
        assert s == symbols, f"{path} has a different atom order"
        chain.append(x if not chain else align(x, chain[-1]))
    lengths = np.array([np.linalg.norm(chain[i + 1] - chain[i]) for i in range(len(chain) - 1)])
    cumulative = np.concatenate([[0], np.cumsum(lengths)])
    frames = []
    for target in np.linspace(0, cumulative[-1], n + 2):
        k = min(np.searchsorted(cumulative, target, side="right") - 1, len(lengths) - 1)
        t = (target - cumulative[k]) / lengths[k]
        frames.append(Atoms(symbols, positions=(1 - t) * chain[k] + t * chain[k + 1]))
    write(out, frames)
    print(f"{len(frames)} frames, path length {cumulative[-1]:.2f} A, segment lengths {np.round(lengths, 2).tolist()}")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), sys.argv[3:])
