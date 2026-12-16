"""Collect a finished model B run folder into the notebook's results/pathway folder.

    python assemble_results.py RUNDIR RESULTSDIR

Copies the DFT geometries, the NEB band and profile, both IRC branches, the frequency records,
the method ladder, the rates and the conformer table; writes irc_profile.csv, frequencies.json and
summary.json; and zips the raw Psi4/ASE logs as runs.zip.
"""
import csv
import json
import shutil
import sys
import zipfile
from pathlib import Path

import psi4  # noqa: F401  (on Windows this loads the conda LAPACK DLLs numpy.linalg needs)
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pathway_common import KCAL_PER_EH, key_distances, read_xyz  # noqa: E402

# "reactant" is the hydrogen-bonded pre-reactive complex. "symmetric_chain" is the mirror-symmetric
# stationary point the planar zigzag start relaxed to (seven imaginary modes): kept only to document it.
GEOMETRIES = {"reactant": "opt/prereactive.xyz", "reactant_open": "opt/open.xyz", "product": "opt/product.xyz",
              "symmetric_chain": "opt/reactant.xyz",
              "ring": "opt/ring.xyz", "silanol": "opt/silanol.xyz", "ts": "ts/ts.xyz",
              "irc_forward_end": "opt/irc_forward_end.xyz", "irc_backward_end": "opt/irc_backward_end.xyz"}


def rmsd_aligned(a, b):
    a, b = a - a.mean(0), b - b.mean(0)
    u, _, vt = np.linalg.svd(a.T @ b)
    d = np.sign(np.linalg.det(u @ vt))
    return float(np.sqrt((((a @ (u @ np.diag([1, 1, d]) @ vt)) - b) ** 2).sum(1).mean()))


def main(run, res):
    run, res = Path(run), Path(res)
    (res / "geometries").mkdir(parents=True, exist_ok=True)
    for name, rel in GEOMETRIES.items():
        if (run / rel).exists():
            shutil.copyfile(run / rel, res / "geometries" / f"{name}.xyz")
    shutil.copyfile(run / "neb/band.xyz", res / "geometries/neb_band.xyz")
    for direction in ("forward", "backward"):
        shutil.copyfile(run / f"irc/{direction}.xyz", res / f"geometries/irc_{direction}.xyz")
    for name in ("neb/neb_profile.csv", "neb/neb_summary.json", "ladder/ladder.json", "rates/rates.csv",
                 "rates/rates_summary.json", "conformers/conformers.csv"):
        shutil.copyfile(run / name, res / Path(name).name)
    shutil.copyfile(run / "rates_pbe0_svp/rates_summary.json", res / "rates_pbe0_svp_summary.json")
    shutil.copyfile(run / "rates_pbe0_svp/rates.csv", res / "rates_pbe0_svp.csv")
    with zipfile.ZipFile(res / "geometries.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for path in sorted((res / "geometries").glob("*.xyz")):
            z.write(path, path.name)

    e_react = json.loads((run / GEOMETRIES["reactant"]).with_suffix(".json").read_text())["energy_Eh"]
    with open(res / "irc_profile.csv", "w", newline="") as handle:
        w = csv.writer(handle)
        w.writerow(["branch", "step", "arc_length", "energy_kcal_mol", "O_h-Si_e_A", "Si_e-O_f_A", "O_f-H_h_A", "O_h-H_h_A"])
        for direction, sign in (("backward", -1), ("forward", 1)):
            points = json.loads((run / f"irc/{direction}.json").read_text())["points"]
            for p in points:
                d = p["key_distances_A"]
                w.writerow([direction, p["step"], "" if p["arc_length"] is None else round(sign * abs(p["arc_length"]), 4),
                            round((p["energy_Eh"] - e_react) * KCAL_PER_EH, 4)] + [round(d[k], 4) for k in ("O_h-Si_e", "Si_e-O_f", "O_f-H_h", "O_h-H_h")])

    freqs = {}
    for path in sorted((run / "freq").glob("*.json")):
        rec = json.loads(path.read_text())
        keep = {k: rec[k] for k in ("energy_Eh", "frequencies_cm", "n_imaginary", "imaginary_mode_bond_changes") if k in rec}
        freqs[path.stem] = keep
    (res / "frequencies.json").write_text(json.dumps(freqs, indent=1))

    checks = {}
    for end in ("irc_forward_end", "irc_backward_end"):
        if (run / GEOMETRIES[end]).exists():
            _, x_end, _ = read_xyz(run / GEOMETRIES[end])
            e_end = json.loads((run / GEOMETRIES[end]).with_suffix(".json").read_text())["energy_Eh"]
            row = {}
            for ref in ("reactant", "product"):
                _, x_ref, _ = read_xyz(run / GEOMETRIES[ref])
                e_ref = json.loads((run / GEOMETRIES[ref]).with_suffix(".json").read_text())["energy_Eh"]
                row[ref] = {"rmsd_A": rmsd_aligned(x_end, x_ref), "energy_difference_kcal": (e_end - e_ref) * KCAL_PER_EH}
            row["key_distances_A"] = key_distances(x_end)
            checks[end] = row
    neb = json.loads((run / "neb/neb_summary.json").read_text())
    ts = json.loads((run / "ts/ts.json").read_text())
    summary = {"model": "B, HO-SiH2-(O-SiH2)2-O-SiH3", "level": "PBE0-D3(BJ)/def2-SVP geometries, (99,590) grid",
               "neb": neb, "ts_energy_kcal_vs_reactant": (ts["energy_Eh"] - e_react) * KCAL_PER_EH,
               "ts_key_distances_A": ts["key_distances_A"], "ts_frequencies": freqs.get("ts"), "irc_end_checks": checks}
    (res / "summary.json").write_text(json.dumps(summary, indent=1))

    with zipfile.ZipFile(res / "runs.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for path in sorted(run.rglob("*")):
            if path.is_file() and path.suffix in (".out", ".log", ".bfgs", ".json", ".xyz", ".csv", ".hess") \
                    and "workers" not in path.parts:  # per-image NEB scratch outputs hold only the last gradient
                z.write(path, path.relative_to(run).as_posix())
    print(json.dumps(summary, indent=1)[:4000])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
