"""Figure 1 of Study 15: simulated TGA, Kissinger analysis and reacted fraction per laser pulse.

    python plot_kinetics.py [FOLDER]     (default: this folder; reads tga.csv, kissinger.csv, pulse.csv, kinetics.json)
"""
import csv
import json
import sys
from pathlib import Path

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent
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
R_KCAL = 1.987204259e-3


def rows(name):
    with open(HERE / name, newline="") as handle:
        return list(csv.DictReader(handle))


def label(ax, text):
    ax.text(-0.02, 1.04, text, transform=ax.transAxes, ha='right', va='bottom', fontweight='bold')


def ordered(n):
    return [plt.get_cmap("inferno")(v) for v in np.linspace(0.15, 0.85, n)]


def main():
    tga = rows("tga.csv")
    kis = rows("kissinger.csv")
    pulse = rows("pulse.csv")
    summary = json.loads((HERE / "kinetics.json").read_text())
    fig, axes = plt.subplots(1, 3, figsize=(7.0, 2.5), gridspec_kw={"wspace": 0.45})

    ax = axes[0]
    betas = ["2", "5", "10", "20"]
    for beta, color in zip(betas, ordered(len(betas))):
        sel = [r for r in tga if r["beta_K_min"] == beta]
        t = np.array([float(r["T_K"]) for r in sel])
        m = np.array([float(r["mass_fraction"]) for r in sel])
        ax.plot(t, m, color=color)
        ax.text(0.04, 0.42 - 0.1 * betas.index(beta), f"{beta} K/min", color=color, fontsize=7.5, transform=ax.transAxes)
    mc = [r for r in tga if r["beta_K_min"] == "kmc_10"]
    ax.plot([float(r["T_K"]) for r in mc][::4], [float(r["mass_fraction"]) for r in mc][::4], "o", ms=3.5, mfc="white",
            mec=ordered(4)[2], mew=0.9)
    t_all = [float(r["T_K"]) for r in tga if r["beta_K_min"] in betas]
    m_all = np.array([float(r["mass_fraction"]) for r in tga if r["beta_K_min"] in betas])
    span = [t for t, m in zip(t_all, m_all) if 0.02 < m < 0.98]
    ax.set_xlim(min(span) - 40, max(span) + 60)
    ax.set_ylim(0, 1.05)
    ax.set_xlabel("Temperature (K)")
    ax.set_ylabel("Mass remaining (fraction)")
    label(ax, "(a)")

    ax = axes[1]
    tp = np.array([float(r["T_peak_K"]) for r in kis])
    beta = np.array([float(r["beta_K_min"]) / 60 for r in kis])
    x, y = 1000 / tp, np.log(beta / tp**2)
    ax.plot(x, y, "o", ms=4.5, mfc="white", mec=OKABE_ITO[0], mew=1.1)
    slope, intercept = np.polyfit(x, y, 1)
    xs = np.linspace(x.min() - 0.02, x.max() + 0.02, 10)
    ax.plot(xs, slope * xs + intercept, color="#404040", lw=0.8)
    ax.text(0.97, 0.95, f"$E_a$ = {summary['kissinger_Ea_kcal']:.1f} kcal mol$^{{-1}}$", transform=ax.transAxes, ha="right", va="top", fontsize=7.5)
    ax.set_xlabel("1000 / $T_\\mathrm{p}$ (K$^{-1}$)")
    ax.set_ylabel("ln($\\beta$ / $T_\\mathrm{p}^2$) (ln s$^{-1}$ K$^{-1}$)")
    label(ax, "(b)")

    ax = axes[2]
    peaks = np.array([float(r["peak_particle_K"]) for r in pulse])
    cols = [c for c in pulse[0] if c.startswith("reacted_fraction_")]
    colors = [OKABE_ITO[1]] + ordered(len(cols) - 1)
    for col, color in zip(cols, colors):
        f = np.array([float(r[col]) for r in pulse])
        ok = f > 1e-14
        if ok.any() and f[ok][-1] > 1e-12:
            ax.semilogy(peaks[ok], f[ok], color=color)
            name = col.replace("reacted_fraction_", "").replace("particle", "at the particle").replace("r=", "r = ")
            ax.text(peaks[ok][-1] + 10, f[ok][-1], name, color=color, fontsize=7, va="center")
    ax.set_xlim(peaks.min(), peaks.max() + 260)
    ax.set_ylim(1e-12, 2)
    ax.set_xlabel("Peak particle temperature (K)")
    ax.set_ylabel("Chain ends reacted per pulse")
    label(ax, "(c)")
    fig.savefig(HERE / "kinetics.png")
    print("wrote", HERE / "kinetics.png")


if __name__ == "__main__":
    main()
