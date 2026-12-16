"""Rate table for the method-sensitivity run of Study 15.

Shifts Study 8's best-estimate quasi-RRHO rates (CCSD(T)/CBS barrier) by the difference in free energy of
activation between the PBE0-D3(BJ)/SVP and best-estimate summaries, interpolated in temperature:
    k_PBE0(T) = k_best(T) * exp(-[dG_PBE0(T) - dG_best(T)] / RT)

    python make_pbe0_rates.py ../../results/pathway ../../results/kinetics/pbe0_svp/rates_pbe0_svp.csv
"""
import csv
import json
import math
import sys
from pathlib import Path

import numpy as np

R_KCAL = 1.987204e-3


def main(pathway, out):
    pathway, out = Path(pathway), Path(out)
    with open(pathway / "rates.csv", newline="") as handle:
        rows = list(csv.DictReader(handle))
    temp = np.array([float(r["T_K"]) for r in rows])
    k_best = np.array([float(r["k_qrrho_s"]) for r in rows])
    best = json.loads((pathway / "rates_summary.json").read_text())["qrrho"]
    pbe0 = json.loads((pathway / "rates_pbe0_svp_summary.json").read_text())["qrrho"]
    at = sorted(best["dG_ts_kcal_at"], key=lambda key: float(key.split()[0]))
    t_points = np.array([float(key.split()[0]) for key in at])
    shift = np.array([pbe0["dG_ts_kcal_at"][key] - best["dG_ts_kcal_at"][key] for key in at])
    k_pbe0 = k_best * np.exp(-np.interp(temp, t_points, shift) / (R_KCAL * temp))
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["T_K", "k_qrrho_s"])
        for t, k in zip(temp, k_pbe0):
            writer.writerow([f"{t:.1f}", f"{k:.6e}"])
    half_life = math.log(2) / k_pbe0
    for name, seconds in (("1 h", 3600.0), ("1 s", 1.0), ("1 ms", 1e-3)):
        t_half = np.interp(-math.log(seconds), -np.log(half_life), temp)
        print(f"half-life {name}: {t_half:.1f} K (variant summary {pbe0['half_life_temperatures_K'][name]:.1f} K)")
    print(f"wrote {out}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
