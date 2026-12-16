"""Figure 1 of Study 16: densities of states, spectral heat current, its cumulative share, and the temperature profile.

    python plot_spectra.py        (reads vdos.csv, spectral_flux.csv and spectra.json beside this script)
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


def rows(name):
    with open(HERE / name, newline="") as handle:
        return list(csv.DictReader(handle))


def col(data, key):
    return np.array([float(r[key]) for r in data])


def label(ax, text):
    ax.text(-0.02, 1.04, text, transform=ax.transAxes, ha='right', va='bottom', fontweight='bold')


def main():
    vd, fl = rows("vdos.csv"), rows("spectral_flux.csv")
    summary = json.loads((HERE / "spectra.json").read_text())
    fig, axes = plt.subplots(2, 2, figsize=(7.0, 5.6), gridspec_kw={"wspace": 0.32, "hspace": 0.5})
    (a, b), (c, d) = axes

    nu = col(vd, "frequency_cm")
    sheet, pdms = col(vd, "sheet_modes_per_cm"), col(vd, "PDMS_modes_per_cm")
    sheet, pdms = sheet / np.trapezoid(sheet, nu), pdms / np.trapezoid(pdms, nu)
    a.fill_between(nu, 0, np.minimum(sheet, pdms) * 1000, color="0.82", lw=0, zorder=0)
    a.plot(nu, pdms * 1000, color=OKABE_ITO[0], lw=0.8)
    a.plot(nu, sheet * 1000, color=OKABE_ITO[1], lw=0.8)
    a.text(0.98, 0.96, "graphene sheet", color=OKABE_ITO[1], transform=a.transAxes, ha="right", va="top", fontsize=7.5)
    a.text(0.98, 0.86, "PDMS", color=OKABE_ITO[0], transform=a.transAxes, ha="right", va="top", fontsize=7.5)
    a.text(0.98, 0.76, "overlap (gray)", color="0.4", transform=a.transAxes, ha="right", va="top", fontsize=7.5)
    a.set_xlim(0, 3300)
    a.set_ylim(bottom=0)
    a.set_xlabel("Frequency (cm$^{-1}$)")
    a.set_ylabel("Density of states (10$^{-3}$/cm$^{-1}$)")
    label(a, "(a)")

    nf = col(fl, "frequency_cm")
    keep = nf <= 1500
    q, sem = col(fl, "flux_fraction_per_cm_smoothed") * 1000, col(fl, "sem_per_cm_smoothed") * 1000
    b.fill_between(nf[keep], (q - sem)[keep], (q + sem)[keep], color="0.82", lw=0)
    b.plot(nf[keep], q[keep], color="#404040", lw=1.0)
    b.axhline(0, color="0.6", lw=0.6, zorder=0)
    b.axvline(208.5, color="0.6", lw=0.6, ls=(0, (3, 2)), zorder=0)
    b.text(222, 0.93, "$k_\\mathrm{B}T/h$ at 300 K", transform=b.get_xaxis_transform(), fontsize=7.5, color="0.35")
    b.set_xlim(0, 1500)
    b.set_xlabel("Frequency (cm$^{-1}$)")
    b.set_ylabel("Heat-current share (10$^{-3}$/cm$^{-1}$)")
    label(b, "(b)")

    cum, cum_sem, w = col(fl, "cumulative_fraction"), col(fl, "cumulative_sem"), col(fl, "quantum_weight_300K")
    c.fill_between(nf[keep], (cum - cum_sem)[keep], (cum + cum_sem)[keep], color=OKABE_ITO[2], alpha=0.25, lw=0)
    c.plot(nf[keep], cum[keep], color=OKABE_ITO[2])
    c.plot(nf[keep], w[keep], color="0.45", lw=0.9, ls=(0, (3, 2)))
    c.text(880, 0.86, "share of heat current\ncarried below this\nfrequency", color=OKABE_ITO[2], fontsize=7.5, va="top")
    c.text(1030, 0.30, "quantum weight\nof a mode, 300 K", color="0.35", fontsize=7.5)
    c.set_xlim(0, 1500)
    c.set_ylim(0, 1.05)
    c.set_xlabel("Frequency (cm$^{-1}$)")
    c.set_ylabel("Fraction")
    label(c, "(c)")

    prof = summary["profile"]
    mid = np.array([(r["from_A"] + r["to_A"]) / 2 for r in prof["bins"]])
    temp = np.array([r["T_K"] for r in prof["bins"]])
    err = np.array([r["sem_K"] for r in prof["bins"]])
    near_slab = min(prof["sheet_to_cold_slab_centre_A"])
    d.axvspan(near_slab - 3, mid.max() + 0.5, color="0.9", lw=0, zorder=0)
    d.text(near_slab - 2.8, 352, "cold slab\n(nearer face)", fontsize=7.5, color="0.4", va="top")
    d.errorbar([0], [prof["sheet_T_K"]], fmt="o", mfc="white", mec=OKABE_ITO[1], color=OKABE_ITO[1], ms=5, mew=1.2, capsize=0)
    d.errorbar(mid, temp, yerr=err, fmt="o", mfc="white", mec=OKABE_ITO[0], color=OKABE_ITO[0], ms=5, mew=1.2, capsize=0)
    d.text(0.6, prof["sheet_T_K"] - 1.5, "sheet", color=OKABE_ITO[1], fontsize=7.5, va="top")
    d.text(5.5, 330, "PDMS", color=OKABE_ITO[0], fontsize=7.5)
    d.set_xlim(-0.8, mid.max() + 0.5)
    d.set_ylim(294, 356)
    d.set_xlabel("Distance from the sheet (Å)")
    d.set_ylabel("Temperature (K)")
    label(d, "(d)")
    fig.savefig(HERE / "spectra.png")
    print("wrote spectra.png")


if __name__ == "__main__":
    main()
