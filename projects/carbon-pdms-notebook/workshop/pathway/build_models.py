"""Build starting geometries for model B in one shared atom order (see pathway_common.py).

    python build_models.py OUTDIR

Writes product_guess.xyz (ring + silanol held by an O-H...O bond), reactant_guess.xyz (the same
atoms with the ring opened at O_h-Si_e, H_h back on O_h and O_f bonded to Si_e), extended_guess.xyz
(the zigzag chain used for timing), ring_guess.xyz and silanol_guess.xyz (separated products).
These are rough hand-built starting points for DFT optimization, not minima.
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pathway_common import RING, SILANOL, key_distances, write_xyz  # noqa: E402

SIO, SIH, OH = 1.64, 1.47, 0.97
SYMBOLS = ["Si", "O", "Si", "O", "Si", "O", "Si", "O", "H"] + ["H"] * 9
Z = np.array([0.0, 0.0, 1.0])


def unit(v):
    return v / np.linalg.norm(v)


def rotate(v, axis, degrees):
    axis = unit(axis)
    t = math.radians(degrees)
    return v * math.cos(t) + np.cross(axis, v) * math.sin(t) + axis * np.dot(axis, v) * (1 - math.cos(t))


def silyl_hydrogens(si, axis, count):
    """Hydrogens on a silicon: count=3 for a SiH3 cap along axis, or 2 for a ring SiH2."""
    if count == 2:
        return [si + SIH * (math.cos(math.radians(55)) * axis + s * math.sin(math.radians(55)) * Z) for s in (1, -1)]
    p = unit(np.cross(axis, Z if abs(axis @ Z) < 0.9 else np.array([1.0, 0, 0])))
    q = np.cross(axis, p)
    tilt = math.radians(180 - 109.47)
    return [si + SIH * (math.cos(tilt) * axis + math.sin(tilt) * (math.cos(f) * p + math.sin(f) * q))
            for f in np.radians([0, 120, 240])]


def dioxy_hydrogens(si, o1, o2):
    """Two hydrogens on a silicon bonded to two oxygens, tetrahedral to both Si-O bonds."""
    u1, u2 = unit(o1 - si), unit(o2 - si)
    back, side = -unit(u1 + u2), unit(np.cross(u1, u2))
    half = math.radians(109.47 / 2)
    return [si + SIH * (math.cos(half) * back + s * math.sin(half) * side) for s in (1, -1)]


def product():
    xyz = np.zeros((18, 3))
    walk, heading, point = [0, 1, 2, 3, 4, 7], 0.0, np.zeros(3)
    for k, atom in enumerate(walk):  # planar Si3O3 ring: Si-O 1.64 A, O-Si-O 108 deg, Si-O-Si 132 deg
        xyz[atom] = point
        point = point + SIO * np.array([math.cos(math.radians(heading)), math.sin(math.radians(heading)), 0])
        heading += 72 if k % 2 == 0 else 48
    centre = xyz[walk].mean(axis=0)
    for si, hs in ((0, (9, 10)), (2, (11, 12)), (4, (13, 14))):
        xyz[list(hs)] = silyl_hydrogens(xyz[si], unit(xyz[si] - centre), 2)
    edge_mid = (xyz[4] + xyz[7]) / 2
    xyz[5] = edge_mid + 2.7 * unit(edge_mid - centre)                     # silanol O beside the O_h-Si_e edge
    to_ring = unit(xyz[7] - xyz[5])
    xyz[8] = xyz[5] + OH * to_ring                                         # O_f-H ... O_h hydrogen bond
    away = unit(math.cos(math.radians(118)) * to_ring + math.sin(math.radians(118)) * unit(Z - (Z @ to_ring) * to_ring))
    xyz[6] = xyz[5] + SIO * away
    xyz[[15, 16, 17]] = silyl_hydrogens(xyz[6], away, 3)
    return xyz


def reactant(prod):
    xyz = prod.copy()
    shift = xyz[4] + SIO * unit(prod[5] - xyz[4]) - prod[5]
    xyz[[5, 6, 15, 16, 17]] += shift                                       # O_f bonded to Si_e, SiH3 follows
    swing = lambda angle: xyz[0] + rotate(prod[7] - xyz[0], Z, angle)     # swing O_h about Si_a, off Si_e
    sign = 1 if np.linalg.norm(swing(5) - xyz[4]) > np.linalg.norm(swing(-5) - xyz[4]) else -1
    angle = next(a for a in np.arange(0, 150, 0.5) if np.linalg.norm(swing(sign * a) - xyz[4]) >= 3.0)
    xyz[7] = swing(sign * angle)
    xyz[8] = xyz[7] + OH * unit(xyz[5] - xyz[7])                           # O_h-H ... O_f hydrogen bond
    xyz[[9, 10]] = dioxy_hydrogens(xyz[0], xyz[1], xyz[7])                 # re-seat H on Si_a and Si_e
    xyz[[13, 14]] = dioxy_hydrogens(xyz[4], xyz[3], xyz[5])
    return xyz


def extended():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import psi4
    from time_psi4 import MODEL_B
    molecule = psi4.geometry(MODEL_B)
    molecule.update_geometry()
    return molecule.geometry().np * psi4.constants.bohr2angstroms


def closest(xyz, bonded=1.8):
    gaps = np.linalg.norm(xyz[:, None] - xyz[None], axis=2) + 99 * np.eye(len(xyz))
    nonbonded = gaps[gaps > bonded]
    return float(gaps.min()), float(nonbonded.min())


def main(out):
    out.mkdir(parents=True, exist_ok=True)
    prod = product()
    react = reactant(prod)
    geometries = {"product_guess": prod, "reactant_guess": react}
    try:
        geometries["extended_guess"] = extended()
    except ImportError:
        print("psi4 not importable here; extended_guess.xyz skipped")
    for name, xyz in geometries.items():
        write_xyz(out / f"{name}.xyz", SYMBOLS, xyz, name)
        shortest, nonbonded = closest(xyz)
        print(f"{name}: shortest {shortest:.2f} A, shortest beyond 1.8 A {nonbonded:.2f} A, "
              + ", ".join(f"{k} {v:.2f}" for k, v in key_distances(xyz).items()))
    write_xyz(out / "ring_guess.xyz", [SYMBOLS[i] for i in RING], prod[RING], "ring_guess (H2SiO)3")
    write_xyz(out / "silanol_guess.xyz", [SYMBOLS[i] for i in SILANOL], prod[SILANOL], "silanol_guess H3SiOH")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
