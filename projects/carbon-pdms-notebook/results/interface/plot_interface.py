"""Draw the Study 5 figures from the tables beside this script.

python plot_interface.py [RESULTS_DIR]

Reads summary.json, curves.csv, bootstrap.csv, cells.csv and profiles.csv from RESULTS_DIR (default:
this folder) and the same tables for the original 1.42 A cells from RESULTS_DIR/original_1.42A/reanalysis.
Writes interface.png (cooling, conductance, density) and lattice_check.png (per-cell diagnostics).
"""
import csv
import json
import sys
from collections import defaultdict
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
FIT_GRAY, BAND_GRAY = '#404040', '#b0b0b0'

def rows(path):
    with open(path, newline='') as f:
        return list(csv.DictReader(f))

def panel_label(ax, text):
    ax.text(-0.02, 1.04, text, transform=ax.transAxes, ha='right', va='bottom', fontweight='bold')

def main(here):
    old = here / 'original_1.42A' / 'reanalysis'
    summary = json.loads((here / 'summary.json').read_text())
    old_summary = json.loads((old / 'summary.json').read_text())
    scales = [s['scale'] for s in summary['scales']]
    colors = dict(zip(scales, mpl.colormaps['inferno'](np.linspace(0.15, 0.85, len(scales)))))
    n_prep = summary['scales'][0]['preparations']

    # ---------- Figure 1: cooling, conductance, interfacial density ----------
    fig, axes = plt.subplots(1, 3, figsize=(7.0, 2.45), layout='constrained')
    ax = axes[0]
    traces = defaultdict(lambda: defaultdict(list))
    for r in rows(here / 'curves.csv'):
        traces[float(r['scale'])][r['seed']].append((float(r['time_ps']), float(r['sheet_K']) - float(r['PDMS_K'])))
    draws = defaultdict(list)
    for r in rows(here / 'bootstrap.csv'):
        draws[float(r['scale'])].append((float(r['rate_per_ps']), float(r['amplitude_K'])))
    for s in summary['scales']:
        scale = s['scale']
        data = np.array([np.array(v)[:, 1] for v in traces[scale].values()])
        t = np.array(next(iter(traces[scale].values())))[:, 0]
        mean = data.mean(axis=0)
        per_ps = round(1 / (t[1] - t[0]))
        tb, mb = t.reshape(-1, per_ps).mean(axis=1), mean.reshape(-1, per_ps).mean(axis=1)
        ax.plot(tb, mb, color=colors[scale], label=f'{scale:.1f}×')
        k, a = np.array(draws[scale]).T
        curves = a[:, None] * np.exp(-k[:, None] * (t - t[0]))
        lo, hi = np.percentile(curves, [2.5, 97.5], axis=0)
        ax.fill_between(t, lo, hi, color=BAND_GRAY, alpha=0.25, lw=0)
        f = s['mean_fit']
        ax.plot(t, f['amplitude'] * np.exp(-f['rate'] * (t - t[0])), color=FIT_GRAY, lw=0.8)
    ax.axhline(0, color='0.6', lw=0.6)
    ax.set_xlim(0, t[-1])
    ax.legend(loc='upper right', fontsize=7.5, handlelength=1.4, borderpad=0.4, labelspacing=0.3)
    ax.set(xlabel='Release time (ps)', ylabel=r'$T_\mathrm{sheet} - T_\mathrm{PDMS}$ (K)')
    panel_label(ax, '(a)')

    ax = axes[1]
    cells = rows(here / 'cells.csv')
    rng = np.random.default_rng(1)
    for s in summary['scales']:
        g = [float(c['G']) for c in cells if float(c['scale']) == s['scale']]
        ax.plot(s['scale'] - 0.035 + rng.uniform(-0.012, 0.012, len(g)), g, 'o', ms=2.6, mfc='0.55', mec='none')
    x = np.array(scales)
    g = np.array([s['G'] for s in summary['scales']])
    ci = np.array([s['G_95'] for s in summary['scales']]).T
    ax.errorbar(x, g, yerr=[g - ci[0], ci[1] - g], fmt='o', mfc='white', mec=OKABE_ITO[0], color=OKABE_ITO[0],
                ms=5, mew=1.2, capsize=0)
    og = [s['G'] for s in old_summary['scales']]
    ax.plot(np.array([s['scale'] for s in old_summary['scales']]) + 0.035, og, 'o', mfc='white', mec=OKABE_ITO[1],
            ms=5, mew=1.2)
    # Direct labels: corrected values above the 0.8x interval, original values above the 1.2x point.
    ax.text(min(scales) - 0.09, ci[1][0] + 14, f'Corrected lattice\n(n = {n_prep})', color=OKABE_ITO[0], ha='left', va='bottom', fontsize=7.5)
    ax.text(max(scales) + 0.035, og[-1] + 5, f"1.42 Å lattice\n(n = {old_summary['scales'][0]['preparations']})",
            color=OKABE_ITO[1], ha='right', va='bottom', fontsize=7.5)
    ax.set_xticks(scales, [f'{v:.1f}' for v in scales])
    ax.set_xlim(min(scales) - 0.12, max(scales) + 0.12)
    top = max(ci[1].max(), max(og), max(float(c['G']) for c in cells))
    ax.set_ylim(0, 1.08 * top)
    ax.set(xlabel='Cross well depth (× UFF)', ylabel=r'$G$ (MW m$^{-2}$ K$^{-1}$)')
    panel_label(ax, '(b)')

    ax = axes[2]
    prof = defaultdict(lambda: defaultdict(list))
    for r in rows(here / 'profiles.csv'):
        if r['window'] == 'all':
            prof[float(r['scale'])][r['seed']].append((float(r['distance_A']), float(r['density_g_cm3'])))
    for scale in scales:
        curves = [np.array(v) for v in prof[scale].values()]
        n = min(len(c) for c in curves)
        z = curves[0][:n, 0]
        ax.plot(z, np.mean([c[:n, 1] for c in curves], axis=0), color=colors[scale], label=f'{scale:.1f}×')
    ax.set_xlim(0, None); ax.set_ylim(0, None)
    ax.set(xlabel='Distance from sheet (Å)', ylabel=r'PDMS density (g cm$^{-3}$)')
    ax.legend(loc='upper right', fontsize=7.5, handlelength=1.4, borderpad=0.4, labelspacing=0.3)
    panel_label(ax, '(c)')
    fig.savefig(here / 'interface.png')
    plt.close(fig)

    # ---------- Figure 2: per-cell diagnostics, original vs corrected lattice ----------
    old_cells = rows(old / 'cells.csv')
    fig, axes = plt.subplots(1, 3, figsize=(7.0, 2.3), layout='constrained')
    specs = [('late_lateral_pressure_atm', 'In-plane pressure (atm)'),
             ('sheet_rms_height_A', 'RMS sheet height (Å)'),
             ('contacts_per_nm2', r'PDMS atoms within 5 Å (nm$^{-2}$)')]
    for ax, (key, label), tag in zip(axes, specs, '(a) (b) (c)'.split()):
        for data, color, offset, name in [(old_cells, OKABE_ITO[1], -0.04, '1.42 Å lattice'),
                                          (cells, OKABE_ITO[0], 0.04, 'Corrected lattice')]:
            xs = np.array([float(c['scale']) for c in data]) + offset
            ax.plot(xs, [float(c[key]) for c in data], 'o', mfc='white', mec=color, ms=4.5, mew=1.1, label=name)
        ax.set_xticks(scales, [f'{v:.1f}' for v in scales])
        ax.set_xlim(min(scales) - 0.12, max(scales) + 0.12)
        ax.set(xlabel='Cross well depth (× UFF)', ylabel=label)
        if key == 'late_lateral_pressure_atm': ax.axhline(0, color='0.6', lw=0.6)
        panel_label(ax, tag)
    axes[0].legend(loc='center right', fontsize=7.5, borderpad=0.4, labelspacing=0.3, handletextpad=0.2)
    fig.savefig(here / 'lattice_check.png')
    plt.close(fig)

if __name__ == '__main__':
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent)
