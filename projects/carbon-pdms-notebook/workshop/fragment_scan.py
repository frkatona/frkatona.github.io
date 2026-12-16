"""Write matched Psi4 and Gaussian inputs for a rigid benzene / HMDSO scan."""
import argparse
from math import cos, pi, radians, sin, sqrt
from pathlib import Path

import numpy as np


def other_tetrahedral_directions(axis, phase):
    """Three directions tetrahedral to a specified unit vector toward a neighbor."""
    ref = np.array([0.0, 0.0, 1.0]) if abs(axis[2]) < 0.9 else np.array([0.0, 1.0, 0.0])
    u = ref - axis * np.dot(axis, ref)
    u /= np.linalg.norm(u)
    v = np.cross(axis, u)
    for j in range(3):
        angle = phase + 2*pi*j/3
        yield -axis/3 + sqrt(8/9) * (cos(angle)*u + sin(angle)*v)


def make_fragments():
    ring = []
    for j in range(6):
        radial = np.array([cos(j*pi/3), sin(j*pi/3), 0.0])
        ring.extend([("C", 1.397*radial), ("H", 2.48*radial)])
    siloxane = [("O", np.zeros(3))]
    for side in (-1, 1):
        angle = radians(145/2)
        radial = np.array([side*sin(angle), cos(angle), 0.0])
        si = 1.63 * radial
        siloxane.append(("Si", si))
        for direction in other_tetrahedral_directions(-radial, radians(20*side)):
            c = si + 1.86 * direction
            siloxane.append(("C", c))
            for ch in other_tetrahedral_directions(-direction, radians(30)):
                siloxane.append(("H", c + 1.09*ch))
    return ring, siloxane


def place_fragment(fragment, tilt_deg, gap):
    angle = radians(tilt_deg)
    rotation = np.array([[cos(angle), 0, sin(angle)], [0, 1, 0],
                         [-sin(angle), 0, cos(angle)]])
    xyz = np.array([position for _, position in fragment]) @ rotation.T
    xyz[:, :2] -= xyz[:, :2].mean(axis=0)
    xyz[:, 2] += gap - xyz[:, 2].min()
    return [(atom[0], position) for atom, position in zip(fragment, xyz)]


def coordinate_lines(fragment, label=""):
    return "\n".join(f"{element}{label} {x: .8f} {y: .8f} {z: .8f}"
                     for element, (x, y, z) in fragment)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("fragments"))
    parser.add_argument("--basis", choices=("svp", "tzvp"), default="svp")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    ring, siloxane = make_fragments()
    for tilt in (0, 50):
        for gap in (2.4, 2.8, 3.2, 3.7, 4.4, 5.5):
            fragment = place_fragment(siloxane, tilt, gap)
            title = f"Rigid benzene + hexamethyldisiloxane, tilt {tilt} deg, gap {gap} Angstrom"
            name = f"t{tilt:02d}_z{round(10*gap):02d}_{args.basis}"
            psi = (f"# {title}\nmemory 4 GB\nmolecule dimer {{\n"
                   f"0 1\n{coordinate_lines(ring)}\n--\n0 1\n{coordinate_lines(fragment)}\n"
                   "units angstrom\nsymmetry c1\nno_reorient\nno_com\n}\n"
                   f"set {{\n basis def2-{args.basis}\n scf_type df\n e_convergence 1e-8\n}}\n"
                   "interaction = energy('pbe-d3bj', bsse_type='cp', return_total_data=False)\n"
                   "psi4.core.print_out(f'CP interaction (kJ/mol) = {interaction * 2625.4996:.6f}\\n')\n")
            gaussian = (f"%nprocshared=8\n%mem=4GB\n#p PBEPBE/Def2{args.basis.upper()} "
                        f"EmpiricalDispersion=GD3BJ Counterpoise=2 NoSymm SCF=Tight\n\n"
                        f"{title}\n\n0 1 0 1 0 1\n{coordinate_lines(ring, '(Fragment=1)')}\n"
                        f"{coordinate_lines(fragment, '(Fragment=2)')}\n\n")
            (args.out / f"{name}.dat").write_text(psi, encoding="ascii")
            (args.out / f"{name}.gjf").write_text(gaussian, encoding="ascii")
    print(f"Wrote 12 Psi4 inputs and the 12 matching Gaussian inputs to {args.out}.")


if __name__ == "__main__":
    main()
