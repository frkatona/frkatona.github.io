"""Saddle guess for the chain-internal route: model B with its transferring H replaced by SiH3.

    python build_internal.py MODEL_B_TS.xyz MODEL_B_OPEN.xyz OUTDIR

Writes OUTDIR/ts_guess.xyz (below), OUTDIR/open_guess.xyz (model B's open-chain conformer with the
hydroxyl H replaced by SiH3 along the O-H direction, Si-O 1.65 A) and OUTDIR/disiloxane_guess.xyz
(the O_f, Si_g, Si_x fragment of the saddle guess with Si_x-O_f reset to 1.65 A).

Model B' is H3Si-O-(SiH2-O)3-SiH3 (21 atoms), the same chain as model B but capped by a silyl group
instead of a hydroxyl hydrogen. Its ring closure is a four-centred Si2O2 exchange: O_h attacks Si_e
while the cap Si_x moves from O_h to O_f, giving (H2SiO)3 and disiloxane H3Si-O-SiH3. This is the
"intramolecular, cyclic, four-centred transition state" Thomas and Kendrick proposed for chains
without hydroxyl ends. Atom order: model B's, with index 8 (H_h) now Si_x and its hydrogens appended
as 18-20, so pathway_common.KEY_BONDS still reads O_h-Si_e, Si_e-O_f, O_f-Si_x and O_h-Si_x.
Si_x is placed in the O_h-Si_e-O_f plane, 1.90 A from both oxygens, opposite Si_e; its hydrogens
point away from the ring. The guess is meant for a constrained pre-optimization, not as a saddle.
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pathway_common import read_xyz, write_xyz  # noqa: E402

SIO_TS, SIH = 1.90, 1.48


def unit(v):
    return v / np.linalg.norm(v)


def silyl_cap(symbols, x, si_x):
    """Return symbols and coordinates with H_h (index 8) replaced by Si at si_x and three H appended."""
    o_h = x[7]
    u = unit(si_x - o_h)
    p = unit(np.cross(u, x[0] - o_h))
    q = np.cross(u, p)
    tilt = math.radians(180 - 109.47)
    hydrogens = [si_x + SIH * (math.cos(tilt) * u + math.sin(tilt) * (math.cos(f) * p + math.sin(f) * q))
                 for f in np.radians([60.0, 180.0, 300.0])]
    return symbols[:8] + ["Si"] + symbols[9:] + ["H", "H", "H"], np.vstack([x[:8], si_x, x[9:], hydrogens])


def main(source, open_source, outdir):
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    s_open, x_open, _ = read_xyz(open_source)
    sym, xyz = silyl_cap(s_open, x_open, x_open[7] + 1.65 * unit(x_open[8] - x_open[7]))
    write_xyz(outdir / "open_guess.xyz", sym, xyz, "model B' open chain: model B open conformer, O-H replaced by O-SiH3")
    out = outdir / "ts_guess.xyz"
    symbols, x, _ = read_xyz(source)
    assert len(symbols) == 18 and symbols[8] == "H", "expects a model B geometry"
    o_h, si_e, o_f = x[7], x[4], x[5]
    mid = (o_h + o_f) / 2
    half = np.linalg.norm(o_h - o_f) / 2
    u = unit(mid - si_e)                                     # in plane, away from Si_e
    si_x = mid + u * math.sqrt(SIO_TS**2 - half**2)
    n = unit(np.cross(o_h - si_e, o_f - si_e))               # ring normal
    w = np.cross(n, u)
    hydrogens = [si_x + SIH * (0.5 * u + 0.866 * (math.cos(p) * n + math.sin(p) * w))
                 for p in np.radians([0.0, 120.0, 240.0])]
    symbols = symbols[:8] + ["Si"] + symbols[9:] + ["H", "H", "H"]
    coords = np.vstack([x[:8], si_x, x[9:], hydrogens])
    write_xyz(out, symbols, coords, "model B' saddle guess: SiH3 in place of the transferring H")
    frag = [5, 6, 8, 15, 16, 17, 18, 19, 20]                  # O_f, Si_g, Si_x and their hydrogens
    dis = coords[frag].copy()
    shift = dis[0] + 1.65 * unit(dis[2] - dis[0]) - dis[2]    # pull Si_x (and its H) to 1.65 A from O_f
    dis[[2, 6, 7, 8]] += shift
    write_xyz(outdir / "disiloxane_guess.xyz", [symbols[i] for i in frag], dis, "disiloxane H3Si-O-SiH3 guess")
    gaps = np.linalg.norm(coords[:, None] - coords[None], axis=2) + 99 * np.eye(len(coords))
    print(f"Si_x-O_h {np.linalg.norm(si_x - o_h):.2f} A, Si_x-O_f {np.linalg.norm(si_x - o_f):.2f} A, "
          f"Si_x-Si_e {np.linalg.norm(si_x - si_e):.2f} A; closest non-bonded heavy/H contacts:")
    heavy = [i for i, s in enumerate(symbols) if s != "H"]
    pairs = sorted((gaps[i, j], i, j) for i in range(len(coords)) for j in range(i + 1, len(coords))
                   if gaps[i, j] > (1.75 if i in heavy and j in heavy else 1.55))
    for g, i, j in pairs[:6]:
        print(f"  {symbols[i]}{i}-{symbols[j]}{j} {g:.2f}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
