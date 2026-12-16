"""Figure 1 of Study 14: acene benchmark, flake size scaling and broadened spectra.

    python plot_absorption.py        (reads acenes.csv, flakes.csv, spectra.csv, absorption.json; writes absorption.png)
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
COLORS = {"b3lyp": OKABE_ITO[0], "lrc-wpbeh": OKABE_ITO[1], "expt": "#000000"}
NAMES = {"b3lyp": "B3LYP", "lrc-wpbeh": "LRC-ωPBEh", "expt": "experiment"}
LASER = 1239.84198 / 808


def rows(name):
    with open(HERE / name, newline="") as handle:
        return list(csv.DictReader(handle))


def label(ax, text):
    ax.text(-0.02, 1.04, text, transform=ax.transAxes, ha='right', va='bottom', fontweight='bold')


def main():
    acenes = rows("acenes.csv")
    spectra = rows("spectra.csv")
    summary = json.loads((HERE / "absorption.json").read_text())
    fig, axes = plt.subplots(1, 3, figsize=(7.0, 2.5), gridspec_kw={"wspace": 0.42})

    ax = axes[0]
    for source in ("expt", "b3lyp", "lrc-wpbeh"):
        for state, ls in (("La", "-"), ("Lb", (0, (3, 2)))):
            sel = sorted((r for r in acenes if r["functional"] == ("b3lyp" if source == "expt" else source) and r["state"] == state),
                         key=lambda r: int(r["rings"]))
            x = [int(r["rings"]) for r in sel]
            y = [float(r["expt_eV"] if source == "expt" else r["this_work_eV"]) for r in sel]
            ax.plot(x, y, ls=ls, color=COLORS[source], lw=1.0, marker="o", ms=4, mfc="white", mec=COLORS[source], mew=1.0)
    ax.text(5.18, 2.0, "L$_a$", fontsize=8, va="center")
    ax.text(5.18, 3.3, "L$_b$", fontsize=8, va="center")
    for k, source in enumerate(("expt", "b3lyp", "lrc-wpbeh")):
        ax.text(0.98, 0.97 - 0.09 * k, NAMES[source], transform=ax.transAxes, ha="right", va="top", color=COLORS[source], fontsize=7.5)
    ax.set_xticks([2, 3, 4, 5])
    ax.set_xlim(1.8, 5.5)
    ax.set_xlabel("Rings in the acene")
    ax.set_ylabel("Excitation energy (eV)")
    label(ax, "(a)")

    ax = axes[1]
    fits = summary["flake_fits"]
    for fn in ("b3lyp", "lrc-wpbeh"):
        fit = fits.get(fn, {}).get("lowest")
        if not fit:
            continue
        n = np.array([p[0] for p in fit["points"]], float)
        e = np.array([p[1] for p in fit["points"]])
        ax.plot(1 / np.sqrt(n), e, "o", ms=4.5, mfc="white", mec=COLORS[fn], mew=1.1)
        xs = np.linspace(0, 1 / np.sqrt(6) * 1.02, 100)
        ax.plot(xs, fit["a_eV"] + fit["b_eV"] * xs, color=COLORS[fn], lw=0.8)
        if fit.get("N_at_1.53eV"):
            ax.plot([1 / np.sqrt(fit["N_at_1.53eV"])], [LASER], "x", color=COLORS[fn], ms=5, mew=1.1)
    ax.axhline(LASER, color=OKABE_ITO[1], lw=0.8, ls=(0, (3, 2)), alpha=0.7)
    ax.text(0.41, LASER - 0.38, "808 nm", color=OKABE_ITO[1], fontsize=7.5, ha="right")
    for nc, name in ((6, "C$_6$"), (24, "C$_{24}$"), (54, "C$_{54}$")):
        ax.text(1 / np.sqrt(nc), 0.25, name, ha="center", fontsize=7.5, color="0.35")
    ax.set_xlim(0, 0.43)
    ax.set_ylim(0, 6.5)
    ax.set_xlabel("$1/\\sqrt{N_\\mathrm{C}}$")
    ax.set_ylabel("Lowest excitation (eV)")
    label(ax, "(b)")

    ax = axes[2]
    energy = np.array([float(r["energy_eV"]) for r in spectra])
    keys = [k for k in spectra[0] if k.endswith("|lrc-wpbeh|ideal")]
    order = ["benzene", "coronene", "circumcoronene"]
    keys.sort(key=lambda k: order.index(k.split("|")[0]))
    colors = [plt.get_cmap("inferno")(v) for v in np.linspace(0.15, 0.75, len(keys))]
    for i, (key, color) in enumerate(zip(keys, colors)):
        y = np.array([float(r[key]) for r in spectra])
        ax.plot(energy, y / y.max(), color=color)
        peak = energy[np.argmax(y)]
        name = key.split("|")[0]
        big = name == "circumcoronene"
        ax.text(peak - 0.25 if big else peak, 1.14 if big else 1.04, name, color=color, fontsize=7.5, ha="left" if big else "center")
    ax.axvline(LASER, color=OKABE_ITO[1], lw=0.8, ls=(0, (3, 2)), alpha=0.7)
    ax.set_xlim(1.0, 8.5)
    ax.set_ylim(0, 1.25)
    ax.set_xlabel("Photon energy (eV)")
    ax.set_ylabel("Absorption (normalized)")
    label(ax, "(c)")
    fig.savefig(HERE / "absorption.png")
    print("wrote absorption.png")


if __name__ == "__main__":
    main()
