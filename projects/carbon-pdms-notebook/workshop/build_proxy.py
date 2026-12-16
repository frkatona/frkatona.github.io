"""Build a periodic carbon sheet surrounded by short, flexible bead chains.

python build_proxy.py [--bond 1.4589] [--out proxy.data]

--bond is the C-C bond of the flat sheet. Use the length at which a bare sheet of the
chosen carbon potential carries no in-plane stress (in.proxy-lattice). The spacing of
the bead layers shrinks with the sheet area so the matrix density does not change.
"""
import argparse
from math import sqrt
from pathlib import Path
from random import Random


REFERENCE_BOND = 1.42  # bond for which the bead layout was designed


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--bond", type=float, default=1.4589)
    parser.add_argument("--out", type=Path, default=Path(__file__).with_name("proxy.data"))
    args = parser.parse_args()
    rng = Random(29)
    bond_cc = args.bond
    ax, ay = sqrt(3) * bond_cc, 3 * bond_cc
    nx, ny = 12, 8
    lx, ly = nx * ax, ny * ay
    beads, rows, layers_per_face = 6, 7, 4
    gap, dz = 4.4, 5.0 * (REFERENCE_BOND / bond_cc)**2  # constant bead density
    lz = 2 * (gap + (layers_per_face - 0.5) * dz)
    mid = lz / 2
    atoms, bonds = [], []
    cell = [(0, 0), (ax/2, bond_cc/2), (ax/2, 1.5*bond_cc), (0, 2*bond_cc)]
    for i in range(nx):
        for j in range(ny):
            for x, y in cell:
                atoms.append((0, 1, i*ax + x, j*ay + y, mid))
    molecule = 0
    for face in (-1, 1):
        for layer in range(layers_per_face):
            for row in range(rows):
                molecule += 1
                phase = rng.uniform(0.15, 0.75)
                for bead in range(beads):
                    x = (bead + phase) * lx/beads
                    y = (row + 0.35 + 0.25*(layer % 2)) * ly/rows + rng.uniform(-0.15, 0.15)
                    z = mid + face*(gap + dz*layer) + rng.uniform(-0.10, 0.10)
                    atoms.append((molecule, 2, x, y, z))
                    if bead > 0:
                        bonds.append((len(atoms) - 1, len(atoms)))
    target = args.out
    with target.open("w", encoding="ascii", newline="\n") as output:
        output.write("Graphene and six-bead chains, teaching model\n\n")
        output.write(f"{len(atoms)} atoms\n{len(bonds)} bonds\n\n2 atom types\n1 bond types\n\n")
        for axis, length in zip("xyz", (lx, ly, lz)):
            output.write(f"0.0 {length:.9f} {axis}lo {axis}hi\n")
        output.write("\nMasses\n\n1 12.011\n2 74.15\n\nAtoms # molecular\n\n")
        for index, (mol, kind, x, y, z) in enumerate(atoms, 1):
            output.write(f"{index} {mol} {kind} {x:.8f} {y:.8f} {z:.8f}\n")
        output.write("\nBonds\n\n")
        for index, (a, b) in enumerate(bonds, 1):
            output.write(f"{index} 1 {a} {b}\n")
    print(f"{len(atoms)} sites, {len(bonds)} bonds, two faces of {lx*ly:.2f} square Angstroms.")


if __name__ == "__main__":
    main()
