"""Figure 1 of Study 8: reaction path, barrier by method and half-life of the ring-closure step (model B).

    python plot_pathway.py            (reads the files beside this script, writes pathway.png)

Inputs: irc_profile.csv, neb_profile.csv, summary.json, ladder.json, rates.csv, rates_pbe0_svp.csv,
rates_summary.json and rates_pbe0_svp_summary.json.
"""
import csv
import json
from pathlib import Path

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
OKABE_ITO = ['#0072B2', '#D55E00', '#009E73', '#CC79A7', '#E69F00', '#56B4E9', '#000000']
mpl.rcParams.update({
    'font.family': 'sans-serif', 'font.sans-serif': ['Arial'], 'mathtext.fontset': 'dejavusans',
    'font.size': 9, 'lines.linewidth': 1.25, 'axes.linewidth': 0.8,
    'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': False,
    'xtick.direction': 'out', 'ytick.direction': 'out', 'xtick.top': False, 'ytick.right': False,
    'xtick.minor.visible': False, 'ytick.minor.visible': False,
    'axes.prop_cycle': mpl.cycler(color=OKABE_ITO),
    'image.cmap': 'magma', 'legend.frameon': True,
    'figure.figsize': (3.4, 2.6), 'savefig.dpi': 300, 'savefig.format': 'png', 'savefig.bbox': 'tight',
})
GRAY = "#404040"
LEVELS = [("pbe0_svp", "PBE0/SVP"), ("pbe0_tzvpp", "PBE0/TZVPP"), ("wb97m_tzvpp", "ωB97M/TZVPP"),
          ("dsdpbep86_tzvpp", "DSD-PBEP86/TZVPP"), ("mp2_tz", "MP2/(T+d)Z"), ("mp2_qz", "MP2/(Q+d)Z"),
          ("mp2_cbs", "MP2/CBS"), ("ccsdt_dz", "CCSD(T)/(D+d)Z"), ("focal_point", "CCSD(T)/CBS est.")]
KEYS = ("O_h-Si_e_A", "Si_e-O_f_A")


def rows(name):
    with open(HERE / name, newline="") as handle:
        return list(csv.DictReader(handle))


def exchange(r):
    """Bond-exchange coordinate: breaking Si_e-O_f minus forming O_h-Si_e (A)."""
    return float(r[KEYS[1]]) - float(r[KEYS[0]])


def label(ax, text):
    ax.text(-0.02, 1.04, text, transform=ax.transAxes, ha='right', va='bottom', fontweight='bold')


def main():
    irc = sorted(rows("irc_profile.csv"), key=exchange)
    neb = rows("neb_profile.csv")
    summary = json.loads((HERE / "summary.json").read_text())
    ladder = json.loads((HERE / "ladder.json").read_text())["kcal_vs_reactant"]
    best, dft = rows("rates.csv"), rows("rates_pbe0_svp.csv")
    best_sum = json.loads((HERE / "rates_summary.json").read_text())["qrrho"]["half_life_temperatures_K"]

    fig, axes = plt.subplots(1, 3, figsize=(7.0, 2.5), gridspec_kw={"width_ratios": [1.2, 1.0, 1.05]})
    fig.subplots_adjust(wspace=0.75)

    ax = axes[0]  # (a) DFT energy along the bond-exchange coordinate
    ax.plot([exchange(r) for r in irc], [float(r["energy_kcal_mol"]) for r in irc], color=GRAY, lw=0.9, zorder=2)
    ax.plot([exchange(r) for r in neb], [float(r["energy_kcal_mol"]) for r in neb], "o", ms=4.2, mfc="white",
            mec=OKABE_ITO[0], mew=1.1, zorder=3)
    ts = summary["ts_key_distances_A"]
    checks = summary["irc_end_checks"]
    ends = {"R": (checks["irc_backward_end"]["key_distances_A"], 0.0),
            "TS": (ts, summary["ts_energy_kcal_vs_reactant"]),
            "P": (checks["irc_forward_end"]["key_distances_A"], checks["irc_forward_end"]["reactant"]["energy_difference_kcal"])}
    marks = {}
    for text, (d, e) in ends.items():
        x = d["Si_e-O_f"] - d["O_h-Si_e"]
        marks[text] = (x, e)
        ax.plot([x], [e], "s", ms=4.6, mfc="white", mec=OKABE_ITO[1], mew=1.2, zorder=4)
        offset = (7, -3) if text == "TS" else (0, 6)
        ax.annotate(text, (x, e), xytext=offset, textcoords="offset points", ha="left" if text == "TS" else "center",
                    va="bottom", color=OKABE_ITO[1])
    for last, end in ((irc[0], "R"), (irc[-1], "P")):  # end optimizations continue from the last IRC points
        ax.plot([exchange(last), marks[end][0]], [float(last["energy_kcal_mol"]), marks[end][1]], color=GRAY, lw=0.8, ls=":", zorder=1)
    ax.text(0.03, 0.98, "IRC", transform=ax.transAxes, ha="left", va="top", color=GRAY)
    ax.text(0.03, 0.88, "NEB band", transform=ax.transAxes, ha="left", va="top", color=OKABE_ITO[0])
    ax.set_xlabel(r"$d_\mathrm{Si_e{-}O_f} - d_\mathrm{O_h{-}Si_e}$ (Å)")
    ax.set_ylabel(r"$\Delta E$ (kcal mol$^{-1}$)")
    ax.set_ylim(-3, 38)
    label(ax, "(a)")

    ax = axes[1]  # (b) electronic barrier by method
    order = [(k, name) for k, name in LEVELS if k in ladder]
    y = np.arange(len(order))[::-1]
    ax.axvline(ladder["focal_point"]["ts"], color="0.75", lw=0.8, zorder=0)
    ax.plot([ladder[k]["ts"] for k, _ in order], y, "o", ms=4.5, mfc="white", mec=OKABE_ITO[1], mew=1.1, zorder=3)
    ax.set_yticks(y)
    ax.set_yticklabels([name for _, name in order], fontsize=7.5)
    ax.set_xlabel(r"$\Delta E^{\ddagger}$ (kcal mol$^{-1}$)")
    ax.set_xlim(26, 34.5)
    label(ax, "(b)")

    ax = axes[2]  # (c) half-life against temperature
    for data, color, style, text, where in ((best, OKABE_ITO[2], "-", "CCSD(T)/CBS", (600, 300.0)),
                                            (dft, OKABE_ITO[0], (0, (4, 2)), "PBE0/SVP", (310, 1e-5))):
        t = np.array([float(r["T_K"]) for r in data])
        half = np.array([float(r["half_life_qrrho_s"]) for r in data])
        keep = (t >= 300) & (t <= 1000)
        ax.semilogy(t[keep], half[keep], color=color, ls=style)
        ax.text(*where, text, color=color, fontsize=7.5, ha="left", va="center")
    for text, value in (("1 h", 3600.0), ("1 s", 1.0), ("1 ms", 1e-3)):
        ax.axhline(value, color="0.8", lw=0.6, zorder=0)
        ax.text(1000, value * 1.8, text, ha="right", va="bottom", fontsize=7.5, color="0.35")
        ax.plot([best_sum[text]], [value], "o", ms=4, mfc="white", mec=OKABE_ITO[2], mew=1.1, zorder=4)
    ax.set_xlim(300, 1000)
    ax.set_ylim(1e-7, 1e10)
    ax.set_xlabel("Temperature (K)")
    ax.set_ylabel("Half-life (s)")
    label(ax, "(c)")

    fig.savefig(HERE / "pathway.png")
    print(f"wrote {HERE / 'pathway.png'}")


if __name__ == "__main__":
    main()
