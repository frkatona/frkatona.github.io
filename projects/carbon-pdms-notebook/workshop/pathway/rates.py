"""Thermochemistry and transition-state-theory rates for the Study 8 ring closure.

    python rates.py SPECIES.json OUTDIR

SPECIES.json maps names to {"freq": freq job JSON, "energy_Eh": electronic energy, "sigma": rotational
symmetry number}. Names used: reactant (the IRC-connected pre-reactive conformer), any other
reactant-side conformers as reactant_<label>, ts, product (ring-silanol complex), ring and silanol
(separated products).

Ideal gas at 1 bar, rigid rotor, harmonic oscillator. The vibrational entropy uses Grimme's
quasi-RRHO interpolation (w0 = 100 cm^-1, alpha = 4), which keeps very soft torsions from
dominating; plain RRHO values are written alongside. The rate is Eyring's,
k = kappa (kB T / h) exp(-dG/RT), measured from the lowest-G reactant conformer at each T, with
Wigner's tunnelling factor kappa = 1 + (h nu / kB T)^2 / 24 for the imaginary frequency nu.

The moments of inertia are taken about the centre of mass here. Do not use the thermochemistry that
Psi4 prints in the frequency outputs: the jobs run with no_com/no_reorient, and Psi4 then takes the
inertia tensor about the coordinate origin (checked on the silanol: its constants 0.708/0.0144/0.0142
cm-1 equal origin-based moments; the true ones are 2.545/0.453/0.444 cm-1), which inflates S_rot.
"""
import csv
import json
import math
import sys
from pathlib import Path

import numpy as np

KB = 1.380649e-23
H = 6.62607015e-34
C_CM = 2.99792458e10
NA = 6.02214076e23
AMU = 1.66053906660e-27
ANG = 1e-10
R_KCAL = 1.987204259e-3
EH_KCAL = 627.509474
P0 = 1e5
TEMPS = np.arange(300.0, 1501.0, 10.0)


def thermo(freq, energy_eh, sigma, temps, quasi=True):
    """Return G, H, S (kcal/mol, kcal/mol, kcal/mol/K) arrays over temps, plus the ZPE."""
    masses = np.array(freq["masses_amu"])
    xyz = np.array(freq["coordinates_A"])
    nu = np.array([f for f in freq["frequencies_cm"] if f > 0])
    m = masses.sum() * AMU
    centre = (masses[:, None] * xyz).sum(axis=0) / masses.sum()
    r = (xyz - centre) * ANG
    inertia = np.zeros((3, 3))
    for mi, ri in zip(masses * AMU, r):
        inertia += mi * (np.dot(ri, ri) * np.eye(3) - np.outer(ri, ri))
    moments = np.linalg.eigvalsh(inertia)
    theta_v = H * C_CM * nu / KB
    zpe = 0.5 * H * C_CM * nu.sum() * NA / 4184
    out = {"G": [], "H": [], "S": [], "zpe": zpe}
    for t in temps:
        q_trans_s = KB * (math.log((2 * math.pi * m * KB * t / H**2) ** 1.5 * KB * t / P0) + 2.5)
        q_rot_s = KB * (math.log(math.sqrt(math.pi * np.prod(8 * math.pi**2 * moments * KB * t / H**2)) / sigma) + 1.5)
        x = theta_v / t
        s_harm = KB * (x / np.expm1(x) - np.log1p(-np.exp(-x)))
        if quasi:
            mu = H / (8 * math.pi**2 * C_CM * nu)
            mu_eff = mu * 1e-44 / (mu + 1e-44)
            s_free = KB * (0.5 + np.log(np.sqrt(8 * math.pi**3 * mu_eff * KB * t / H**2)))
            weight = 1 / (1 + (100.0 / nu) ** 4)
            s_vib = weight * s_harm + (1 - weight) * s_free
        else:
            s_vib = s_harm
        e_vib = (KB * theta_v * (0.5 + 1 / np.expm1(x))).sum()
        enthalpy = (e_vib + 4 * KB * t) * NA / 4184                       # 3/2 trans + 3/2 rot + pV
        entropy = (q_trans_s + q_rot_s + s_vib.sum()) * NA / 4184
        out["H"].append(energy_eh * EH_KCAL + enthalpy)
        out["S"].append(entropy)
        out["G"].append(energy_eh * EH_KCAL + enthalpy - t * entropy)
    return {k: (np.array(v) if k != "zpe" else v) for k, v in out.items()}


def crossing(temps, values, target):
    """Temperature where a monotonically falling log10 half-life crosses log10(target)."""
    logs = np.log10(values)
    for i in range(len(temps) - 1):
        a, b = logs[i] - math.log10(target), logs[i + 1] - math.log10(target)
        if a >= 0 > b:
            return float(temps[i] + (temps[i + 1] - temps[i]) * a / (a - b))
    return None


def main(spec_path, outdir):
    spec = json.loads(Path(spec_path).read_text())
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    data = {}
    for name, item in spec.items():
        freq = json.loads(Path(item["freq"]).read_text())
        data[name] = {"freq": freq, "energy": item["energy_Eh"], "sigma": item.get("sigma", 1)}
    rows, summary = [], {"settings": "1 bar ideal gas, RRHO with Grimme quasi-RRHO entropy (w0 100 cm-1), Wigner tunnelling"}
    nu_ts = abs(min(data["ts"]["freq"]["frequencies_cm"]))
    for quasi in (True, False):
        th = {n: thermo(d["freq"], d["energy"], d["sigma"], TEMPS, quasi) for n, d in data.items()}
        reactants = [n for n in th if n.startswith("reactant")]
        g_ref = np.min([th[n]["G"] for n in reactants], axis=0)
        h_ref = np.array([th[min(reactants, key=lambda n: th[n]["G"][i])]["H"][i] for i in range(len(TEMPS))])
        dg = th["ts"]["G"] - g_ref
        dh = th["ts"]["H"] - h_ref
        kappa = 1 + (H * C_CM * nu_ts / (KB * TEMPS)) ** 2 / 24
        k = kappa * KB * TEMPS / H * np.exp(-dg / (R_KCAL * TEMPS))
        half = math.log(2) / k
        tag = "qrrho" if quasi else "rrho"
        for i, t in enumerate(TEMPS):
            row = next((r for r in rows if r["T_K"] == t), None)
            if row is None:
                row = {"T_K": t}
                rows.append(row)
            row.update({f"dG_ts_{tag}_kcal": round(dg[i], 3), f"dH_ts_{tag}_kcal": round(dh[i], 3),
                        f"kappa_wigner": round(kappa[i], 4), f"k_{tag}_s": float(f"{k[i]:.6g}"),
                        f"half_life_{tag}_s": float(f"{half[i]:.6g}"),
                        f"ref_conformer_{tag}": min(reactants, key=lambda n: th[n]["G"][i])})
            for n in th:
                if n not in ("ts",):
                    row[f"dG_{n}_{tag}_kcal"] = round(th[n]["G"][i] - g_ref[i], 3)
            if "ring" in th and "silanol" in th:
                row[f"dG_separated_{tag}_kcal"] = round(th["ring"]["G"][i] + th["silanol"]["G"][i] - g_ref[i], 3)
        window = (TEMPS >= 500) & (TEMPS <= 1000)
        slope, intercept = np.polyfit(1 / TEMPS[window], np.log(k[window]), 1)
        summary[tag] = {
            "Ea_500_1000K_kcal": -slope * R_KCAL, "log10_A_s": intercept / math.log(10),
            "half_life_temperatures_K": {label: crossing(TEMPS, half, target)
                                         for label, target in (("1 h", 3600.0), ("1 s", 1.0), ("1 ms", 1e-3))},
            "dG_ts_kcal_at": {f"{t:.0f} K": float(dg[TEMPS == t][0]) for t in (300, 500, 700, 900)},
            "dH_ts_kcal_at": {f"{t:.0f} K": float(dh[TEMPS == t][0]) for t in (300, 500, 700, 900)},
        }
        summary["zpe_kcal"] = {n: th[n]["zpe"] for n in th}
    summary["imaginary_frequency_cm"] = -nu_ts
    e0 = data["reactant"]["energy"]
    summary["electronic_kcal_vs_reactant"] = {n: (d["energy"] - e0) * EH_KCAL for n, d in data.items() if n not in ("ring", "silanol")}
    if "ring" in data and "silanol" in data:
        summary["electronic_kcal_vs_reactant"]["separated"] = (data["ring"]["energy"] + data["silanol"]["energy"] - e0) * EH_KCAL
    with open(out / "rates.csv", "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    (out / "rates_summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
