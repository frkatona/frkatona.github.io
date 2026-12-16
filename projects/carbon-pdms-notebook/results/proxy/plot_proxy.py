"""Figures for Study 4 (bead-chain cooling). Run from anywhere: python plot_proxy.py

Reads summary.json, curves.csv, bootstrap.csv and runs.csv in this folder (corrected lattice) and
summary.json and runs.csv in lattice_1.42A/ (the same seeds on the original 1.42 A lattice).
Writes cooling.png next to this script.
"""
import csv
import json
from pathlib import Path

import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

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
HERE = Path(__file__).resolve().parent
OLD = HERE / 'lattice_1.42A'
BIN_PS = 2.0


def panel_label(ax, text):
    ax.text(-0.02, 1.04, text, transform=ax.transAxes, ha='right', va='bottom', fontweight='bold')


def read_csv(path):
    with open(path, newline='') as handle:
        return list(csv.DictReader(handle))


def load(folder):
    summary = json.loads((folder / 'summary.json').read_text())
    runs = read_csv(folder / 'runs.csv')
    boot = {}
    for r in read_csv(folder / 'bootstrap.csv'):
        boot.setdefault(r['depth_eV'], []).append((float(r['rate_per_ps']), float(r['amplitude_K'])))
    return summary, runs, {d: np.array(v) for d, v in boot.items()}


def binned(t, y):
    width = int(round(BIN_PS / (t[1] - t[0])))
    n = len(t) // width * width
    return t[:n].reshape(-1, width).mean(1), y[:n].reshape(-1, width).mean(1)


def main():
    new, new_runs, new_boot = load(HERE)
    old, old_runs, _ = load(OLD)
    depths = [e['depth_eV'] for e in new['depths']]
    mev = np.array([1000 * float(d) for d in depths])
    colors = dict(zip(depths, plt.cm.inferno(np.linspace(0.15, 0.85, len(depths)))))
    rows = read_csv(HERE / 'curves.csv')
    t = np.array([float(r['t_ps']) for r in rows])
    start = 0.05

    fig, axes = plt.subplots(1, 3, figsize=(7.0, 2.45), layout='constrained')
    ax = axes[0]
    tt = np.linspace(start, t[-1], 200)
    for e in new['depths']:
        d = e['depth_eV']
        cols = [k for k in rows[0] if k.startswith(f'dT_{d}_')]
        mean = np.array([np.mean([float(r[k]) for k in cols]) for r in rows])
        tb, mb = binned(t, mean)
        draws = new_boot[d]
        curves = draws[:, 1:2] * np.exp(-draws[:, 0:1] * (tt - start))
        ax.fill_between(tt, *np.quantile(curves, [0.025, 0.975], axis=0), color='0.85', alpha=0.25, lw=0)
        ax.plot(tb, mb, color=colors[d], label=f'{1000 * float(d):.1f} meV')
        ax.plot(tt, e['amplitude_K'] * np.exp(-e['rate_per_ps'] * (tt - start)), color='#404040', lw=0.8)
    ax.axhline(0, color='0.6', lw=0.6)
    ax.set_xlim(0, t[-1])
    ax.set_xlabel('Release time (ps)')
    ax.set_ylabel(r'$T_\mathrm{carbon} - T_\mathrm{matrix}$ (K)')
    ax.legend(loc='upper right', fontsize=7.5, handlelength=1.4, borderpad=0.4, labelspacing=0.3)
    panel_label(ax, '(a)')

    ax = axes[1]
    for summary, shift, color in ((new, -0.06, OKABE_ITO[0]), (old, 0.06, OKABE_ITO[1])):
        tau = np.array([e['tau_ps'] for e in summary['depths']])
        ci = np.array([e['tau_95_ps'] for e in summary['depths']]).T
        upper = np.where(np.isfinite(ci[1]), ci[1], np.nan)
        ax.errorbar(mev + shift, tau, yerr=[tau - ci[0], upper - tau], fmt='o', mfc='white', mec=color, color=color,
                    ms=5, mew=1.2, capsize=0)
    top = np.nanmax([v for s in (new, old) for e in s['depths'] for v in e['tau_95_ps'] if np.isfinite(v)])
    ax.set_ylim(0, 1.25 * top)
    ax.set_xlim(mev[0] - 0.6, mev[-1] + 0.6)
    ax.set_xticks(mev)
    ax.set_xlabel('Carbon–bead well depth (meV)')
    ax.set_ylabel(r'Mean-trace $\tau$ (ps)')
    ax.text(mev[0] - 0.5, 1.22 * top, f"Corrected lattice (n = {len(new['seeds'])})", color=OKABE_ITO[0],
            ha='left', va='top', fontsize=7.5)
    ax.text(mev[0] - 0.5, 1.12 * top, f"1.42 Å lattice (n = {len(old['seeds'])})", color=OKABE_ITO[1],
            ha='left', va='top', fontsize=7.5)
    panel_label(ax, '(b)')

    ax = axes[2]
    rng = np.random.default_rng(3)
    for runs, shift, color in ((new_runs, -0.15, OKABE_ITO[0]), (old_runs, 0.15, OKABE_ITO[1])):
        x = np.array([1000 * float(r['depth_eV']) for r in runs]) + shift + rng.uniform(-0.06, 0.06, len(runs))
        y = [float(r['sheet_stress_eq_N_m']) for r in runs]
        ax.plot(x, y, 'o', mfc='white', mec=color, ms=3.5, mew=0.9)
    ax.axhline(0, color='0.6', lw=0.6)
    ax.set_xlim(mev[0] - 0.6, mev[-1] + 0.6)
    ax.set_xticks(mev)
    ax.set_xlabel('Carbon–bead well depth (meV)')
    ax.set_ylabel('Sheet in-plane stress (N m$^{-1}$)')
    panel_label(ax, '(c)')
    fig.savefig(HERE / 'cooling.png')
    plt.close(fig)


if __name__ == '__main__':
    main()
