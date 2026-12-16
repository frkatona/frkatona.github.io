"""Figure 1 of Study 13: graphene phonons from two Tersoff potentials and the heat capacity they imply.

    python plot_phonons.py        (reads the CSV/JSON files beside this script, writes phonons.png)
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
COLORS = {"Lindsay-Broido (BNC.tersoff)": OKABE_ITO[0], "Tersoff 1989 (SiC.tersoff)": OKABE_ITO[1]}
SHORT = {"Lindsay-Broido (BNC.tersoff)": "Lindsay–Broido", "Tersoff 1989 (SiC.tersoff)": "Tersoff 1989"}
G_MODE_EXPT = 1575.0   # Raman G line of single-crystal graphite (Tuinstra and Koenig 1970)
R_GAS = 8.314462618


def rows(name):
    with open(HERE / name, newline="") as handle:
        return list(csv.DictReader(handle))


def label(ax, text):
    ax.text(-0.02, 1.04, text, transform=ax.transAxes, ha='right', va='bottom', fontweight='bold')


def main():
    disp = rows("dispersion.csv")
    dos = rows("dos.csv")
    cv = rows("heat_capacity.csv")
    janaf = rows("janaf_graphite_cp.csv")
    info = json.loads((HERE / "phonons.json").read_text())
    gmode = {p.stem: json.loads(p.read_text())["g_mode_cm"] for p in sorted(HERE.glob("gmode_k*.json"))}

    fig, axes = plt.subplots(1, 3, figsize=(7.0, 2.5), gridspec_kw={"wspace": 0.55, "width_ratios": [1.2, 0.8, 1.1]})
    ax = axes[0]
    for pot, color in COLORS.items():
        sel = [r for r in disp if r["potential"] == pot]
        x = np.array([float(r["path_coordinate"]) for r in sel])
        x /= x.max()
        for b in range(6):
            ax.plot(x, [float(r[f"branch{b}_cm"]) for r in sel], color=color, lw=0.9)
    sp = info["Lindsay-Broido (BNC.tersoff)"]["special_points"]
    ticks = [0, sp["M"] / sp["G"], sp["K"] / sp["G"], 1.0]
    for t in ticks[1:-1]:
        ax.axvline(t, color="0.85", lw=0.6, zorder=0)
    ax.set_xticks(ticks)
    ax.set_xticklabels(["Γ", "M", "K", "Γ"])
    for k, (tag, value) in enumerate(gmode.items()):
        ax.plot([0.045 + 0.035 * k], [value], "o", ms=4.5, mfc="white", mec="#000000", mew=1.1, zorder=5)
    ax.plot([0.02], [G_MODE_EXPT], "x", ms=5, color="#000000", mew=1.1, zorder=5)
    ax.text(1.02, 2472, "Tersoff\n1989", color=COLORS["Tersoff 1989 (SiC.tersoff)"], fontsize=7.5, va="center", transform=ax.get_yaxis_transform())
    ax.text(1.02, 1689, "Lindsay–\nBroido", color=COLORS["Lindsay-Broido (BNC.tersoff)"], fontsize=7.5, va="center", transform=ax.get_yaxis_transform())
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 2600)
    ax.set_ylabel("Frequency (cm$^{-1}$)")
    label(ax, "(a)")

    ax = axes[1]
    for pot, color in COLORS.items():
        sel = [r for r in dos if r["potential"] == pot]
        f = np.array([float(r["frequency_cm"]) for r in sel])
        g = np.array([float(r["dos_per_cm"]) for r in sel])
        kernel = np.exp(-0.5 * (np.arange(-6, 7) / 2.0) ** 2)
        g = np.convolve(g, kernel / kernel.sum(), mode="same")
        ax.plot(g * 1000, f, color=color, lw=0.9)
    ax.set_ylim(0, 2600)
    ax.set_xlim(left=0)
    ax.set_xlabel("DOS (10$^{-3}$ per cm$^{-1}$)")
    ax.set_yticklabels([])
    label(ax, "(b)")

    ax = axes[2]
    t = np.array([float(r["T_K"]) for r in cv])
    for pot, color in COLORS.items():
        ax.plot(t, [float(r[f"cv_J_mol_K {pot}"]) for r in cv], color=color)
    ax.axhline(3 * R_GAS, color="0.4", lw=0.8, ls=(0, (3, 2)))
    ax.text(60, 3 * R_GAS + 0.6, "classical 3R", fontsize=7.5, color="0.35")
    tj = [float(r["T_K"]) for r in janaf]
    cj = [float(r["Cp_J_mol_K"]) for r in janaf]
    ax.plot(tj, cj, "o", ms=4.2, mfc="white", mec="#000000", mew=1.0)
    ax.text(700, 12.5, "graphite, JANAF (○)", fontsize=7.5)
    ax.set_xlim(0, 1520)
    ax.set_ylim(0, 27)
    ax.set_xlabel("Temperature (K)")
    ax.set_ylabel("Heat capacity (J mol$^{-1}$ K$^{-1}$)")
    label(ax, "(c)")
    fig.savefig(HERE / "phonons.png")
    print("wrote phonons.png")


if __name__ == "__main__":
    main()
