"""Single-point method ladder on the Study 8 stationary points, run as parallel psi4_job.py energy jobs.

    python ladder.py GEOMDIR OUTDIR [--workers 4] [--threads 8]

GEOMDIR holds reactant.xyz, ts.xyz, product.xyz, ring.xyz, silanol.xyz and optionally other
reactant-side conformers as reactant_<label>.xyz (DFT geometries). Each level runs on every geometry; finished jobs are skipped on a rerun. The focal-point
estimate combines the HF/cc-pV(Q+d)Z energy, the MP2 correlation energy extrapolated from (T+d)Z and
(Q+d)Z as X^-3, and a CCSD(T) - MP2 correction in cc-pV(D+d)Z, all frozen core. The coupled-cluster
step is capped at 1,900 MB because this Windows build of Psi4's fnocc module miscounts larger requests.
"""
import argparse
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
EH_KCAL = 627.509474
LEVELS = {
    "pbe0_svp": ("pbe0-d3bj/def2-svp", {}),
    "pbe0_tzvpp": ("pbe0-d3bj/def2-tzvpp", {}),
    "wb97m_tzvpp": ("wb97m-d3bj/def2-tzvpp", {}),
    "dsdpbep86_tzvpp": ("dsd-pbep86-d3bj/def2-tzvpp", {"freeze_core": True}),
    "mp2_tz": ("mp2/cc-pv(t+d)z", {"freeze_core": True}),
    "mp2_qz": ("mp2/cc-pv(q+d)z", {"freeze_core": True}),
    "ccsdt_dz": ("ccsd(t)/cc-pv(d+d)z", {"freeze_core": True, "cc_type": "df", "mp2_type": "df"}),
}


def run(job):
    name, level, geomdir, outdir, threads = job
    method, options = LEVELS[level]
    out = outdir / level / name
    if out.with_suffix(".json").exists():
        return json.loads(out.with_suffix(".json").read_text())
    memory = "1900 MB" if level.startswith("ccsdt") else "6 GB"
    command = [sys.executable, str(HERE / "psi4_job.py"), "energy", str(geomdir / f"{name}.xyz"), str(out),
               "--method", method, "--threads", str(threads), "--memory", memory, "--options", json.dumps(options)]
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out.with_suffix(".log"), "w") as log:
        code = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT).returncode
    if code:
        raise RuntimeError(f"{level} {name} failed; see {out.with_suffix('.log')}")
    return json.loads(out.with_suffix(".json").read_text())


def focal_point(e):
    """E(CCSD(T)/CBS) ~ HF/QZ + MP2corr(TQ, X^-3) + [CCSD(T) - MP2]/DZ, from the energy-job records."""
    hf_qz = e["mp2_qz"]["scf_total_energy"]
    corr_t, corr_q = e["mp2_tz"]["mp2_correlation_energy"], e["mp2_qz"]["mp2_correlation_energy"]
    corr_cbs = (4**3 * corr_q - 3**3 * corr_t) / (4**3 - 3**3)
    delta = e["ccsdt_dz"]["ccsdt_total_energy"] - e["ccsdt_dz"]["mp2_total_energy"]
    return hf_qz + corr_cbs + delta


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("geomdir")
    parser.add_argument("outdir")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--threads", type=int, default=8)
    parser.add_argument("--levels", default=",".join(LEVELS))
    args = parser.parse_args()
    geomdir, outdir = Path(args.geomdir).resolve(), Path(args.outdir).resolve()
    levels = args.levels.split(",")
    names = sorted(p.stem for p in geomdir.glob("*.xyz"))
    jobs = [(n, lv, geomdir, outdir, args.threads) for lv in levels for n in names]
    with ThreadPoolExecutor(args.workers) as pool:
        records = list(pool.map(run, jobs))
    energies = {}
    for (name, level, *_), rec in zip(jobs, records):
        energies.setdefault(name, {})[level] = rec
    table = {}
    for level in levels:
        if all(level in energies[n] for n in energies):
            table[level] = {n: energies[n][level]["energy_Eh"] for n in energies}
    if all(lv in levels for lv in ("mp2_tz", "mp2_qz", "ccsdt_dz")):
        table["focal_point"] = {n: focal_point(energies[n]) for n in energies}
        table["mp2_cbs"] = {n: energies[n]["mp2_qz"]["scf_total_energy"]
                            + (64 * energies[n]["mp2_qz"]["mp2_correlation_energy"] - 27 * energies[n]["mp2_tz"]["mp2_correlation_energy"]) / 37
                            for n in energies}
    relative = {}
    for lv, row in table.items():
        relative[lv] = {n: (e - row["reactant"]) * EH_KCAL for n, e in row.items() if n not in ("ring", "silanol")}
        if "ring" in row and "silanol" in row:  # ring + silanol at infinite separation
            relative[lv]["separated"] = (row["ring"] + row["silanol"] - row["reactant"]) * EH_KCAL
    (outdir / "ladder.json").write_text(json.dumps({"total_Eh": table, "kcal_vs_reactant": relative}, indent=1))
    for level, row in relative.items():
        print(f"{level:16s} " + "  ".join(f"{n} {v:7.2f}" for n, v in row.items()))


if __name__ == "__main__":
    main()
