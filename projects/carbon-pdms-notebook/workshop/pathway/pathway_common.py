"""Shared settings and helpers for the Study 8 siloxane ring-closure pathway.

Atom order for model B, HO-SiH2-(O-SiH2)2-O-SiH3 (0-based), kept identical in every geometry:
    0 Si_a  1 O_b  2 Si_c  3 O_d  4 Si_e (attacked)  5 O_f (leaving)  6 Si_g (SiH3 end)
    7 O_h (hydroxyl)  8 H_h (transferred)  9-10 H on Si_a  11-12 H on Si_c  13-14 H on Si_e
    15-17 H on Si_g
Reaction: O_h attacks Si_e while H_h moves to O_f, giving the ring (H2SiO)3 = atoms
0,1,2,3,4,7,9-14 and the silanol H3Si-OH = atoms 5,6,8,15-17.
"""
from pathlib import Path

import numpy as np

LEVEL = "pbe0-d3bj/def2-svp"
OPTIONS = {"scf_type": "df", "d_convergence": 1e-8, "e_convergence": 1e-8,
           "dft_radial_points": 99, "dft_spherical_points": 590}
HARTREE_EV = 27.211386245988
BOHR_A = 0.529177210903
KCAL_PER_EH = 627.509474
# The forming and breaking bonds of the four-centred step.
KEY_BONDS = {"O_h-Si_e": (7, 4), "Si_e-O_f": (4, 5), "O_f-H_h": (5, 8), "O_h-H_h": (7, 8)}
RING = [0, 1, 2, 3, 4, 7, 9, 10, 11, 12, 13, 14]
SILANOL = [5, 6, 8, 15, 16, 17]


def read_xyz(path):
    lines = Path(path).read_text().splitlines()
    n = int(lines[0])
    symbols, coords = [], []
    for line in lines[2:2 + n]:
        parts = line.split()
        symbols.append(parts[0])
        coords.append([float(v) for v in parts[1:4]])
    return symbols, np.array(coords), lines[1]


def write_xyz(path, symbols, coords, comment=""):
    body = "\n".join(f"{s:2s} {x:14.8f} {y:14.8f} {z:14.8f}" for s, (x, y, z) in zip(symbols, coords))
    Path(path).write_text(f"{len(symbols)}\n{comment}\n{body}\n")


def psi4_block(symbols, coords, charge=0, multiplicity=1):
    atoms = "\n".join(f"{s} {x:.10f} {y:.10f} {z:.10f}" for s, (x, y, z) in zip(symbols, coords))
    return f"{charge} {multiplicity}\n{atoms}\nunits angstrom\nsymmetry c1\nno_reorient\nno_com\n"


def key_distances(coords):
    return {name: float(np.linalg.norm(coords[i] - coords[j])) for name, (i, j) in KEY_BONDS.items()}


def setup_psi4(threads, output, memory="2 GB", options=None):
    import psi4
    psi4.set_num_threads(threads)
    psi4.set_memory(memory)
    psi4.core.set_output_file(str(output), False)
    psi4.set_options(dict(OPTIONS, **(options or {})))
    return psi4


def make_inprocess_calculator(psi4, output):
    """ASE calculator running Psi4 in this process, reusing the previous orbitals as the guess."""
    from ase.calculators.calculator import Calculator, all_changes

    class Psi4InProcess(Calculator):
        implemented_properties = ["energy", "forces"]

        def __init__(self):
            super().__init__()
            self.calls = 0

        def calculate(self, atoms=None, properties=("energy",), system_changes=all_changes):
            super().calculate(atoms, properties, system_changes)
            psi4.core.set_output_file(str(output), False)
            molecule = psi4.geometry(psi4_block(self.atoms.get_chemical_symbols(), self.atoms.positions), name="aseopt")
            psi4.set_options({"guess": "read" if self.calls else "sad"})
            try:
                gradient, wfn = psi4.gradient(LEVEL, molecule=molecule, return_wfn=True)
            except Exception:  # restart the SCF from scratch with damping
                psi4.set_options({"guess": "sad", "damping_percentage": 20, "maxiter": 300})
                gradient, wfn = psi4.gradient(LEVEL, molecule=molecule, return_wfn=True)
                psi4.core.set_global_option("DAMPING_PERCENTAGE", 0.0)
            self.calls += 1
            self.results = {"energy": wfn.energy() * HARTREE_EV, "forces": -np.array(gradient.np) * HARTREE_EV / BOHR_A}

    return Psi4InProcess()


class HarmonicDistance:
    """Two-sided ASE restraint 0.5 k (r - r0)^2 on one interatomic distance (ASE's Hookean is one-sided)."""

    def __init__(self, a1, a2, r0, k):
        self.indices, self.r0, self.k = [int(a1), int(a2)], float(r0), float(k)

    def adjust_positions(self, atoms, new):
        pass

    def get_removed_dof(self, atoms):
        return 0

    def _vector(self, positions):
        d = positions[self.indices[1]] - positions[self.indices[0]]
        return d, float(np.linalg.norm(d))

    def adjust_forces(self, atoms, forces):
        d, r = self._vector(atoms.positions)
        push = self.k * (r - self.r0) * d / r
        forces[self.indices[0]] += push
        forces[self.indices[1]] -= push

    def adjust_potential_energy(self, atoms):
        _, r = self._vector(atoms.positions)
        return 0.5 * self.k * (r - self.r0) ** 2

    def todict(self):
        return {"name": "HarmonicDistance", "kwargs": {"a1": self.indices[0], "a2": self.indices[1], "r0": self.r0, "k": self.k}}


def last_psi4_geometry(path, natom):
    """Last 'Geometry (in Angstrom)' block printed in a Psi4 output file."""
    lines = Path(path).read_text().splitlines()
    start = max(i for i, line in enumerate(lines) if "Geometry (in Angstrom)" in line)
    rows = [line.split() for line in lines[start + 4:start + 4 + natom]]
    return [r[0].capitalize() for r in rows], np.array([[float(v) for v in r[1:4]] for r in rows])


def _worker_main(conn, threads, tag, folder, options=None):
    """A persistent Psi4 process for one NEB image; it reuses its last orbitals as the next guess."""
    import os
    import time
    os.chdir(folder)
    psi4 = setup_psi4(threads, f"{tag}.out", options=options)
    calls = 0
    with open(f"{tag}.log", "a") as log:
        while True:
            message = conn.recv()
            if message is None:
                break
            symbols, coords = message
            start = time.perf_counter()
            psi4.core.set_output_file(f"{tag}.out", False)  # keep only the latest gradient's output
            molecule = psi4.geometry(psi4_block(symbols, coords), name=tag)
            psi4.set_options({"guess": "read" if calls else "sad"})
            try:
                gradient, wfn = psi4.gradient(LEVEL, molecule=molecule, return_wfn=True)
            except Exception:  # an orbital guess from a distant geometry can fail; restart cleanly
                psi4.set_options({"guess": "sad"})
                gradient, wfn = psi4.gradient(LEVEL, molecule=molecule, return_wfn=True)
            calls += 1
            energy = wfn.energy()
            log.write(f"{calls} {energy:.10f} {time.perf_counter() - start:.1f}\n")
            log.flush()
            conn.send((energy, np.array(gradient.np)))


def make_worker_calculator(threads, tag, folder, options=None):
    """ASE calculator that sends geometries to its own Psi4 process (thread-safe for NEB)."""
    import multiprocessing
    from ase.calculators.calculator import Calculator, all_changes

    class Psi4Worker(Calculator):
        implemented_properties = ["energy", "forces"]

        def __init__(self):
            super().__init__()
            context = multiprocessing.get_context("spawn")
            self.conn, child = context.Pipe()
            self.process = context.Process(target=_worker_main, args=(child, threads, tag, str(folder), options), daemon=True)
            self.process.start()

        def calculate(self, atoms=None, properties=("energy",), system_changes=all_changes):
            super().calculate(atoms, properties, system_changes)
            self.conn.send((self.atoms.get_chemical_symbols(), self.atoms.positions.copy()))
            energy, gradient = self.conn.recv()
            self.results = {"energy": energy * HARTREE_EV, "forces": -gradient * HARTREE_EV / BOHR_A}

        def close(self):
            if self.process.is_alive():
                self.conn.send(None)
                self.process.join(timeout=30)

    return Psi4Worker()
