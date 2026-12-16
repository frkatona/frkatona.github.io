"""Analyze Study 4 releases with bootstrap intervals over velocity seeds.

python analyze_proxy.py RUN_DIRECTORY RESULTS_DIRECTORY [--reference OTHER_RESULTS] [--no-archive]

RUN_DIRECTORY holds the eps_DEPTH_seed_SEED folders written by run_proxy.py. The script fits a
single exponential with zero asymptote to the seed-averaged carbon-minus-matrix temperature
difference at each well depth, resamples seeds (the same draw at every depth, because the
seeds are paired across depths) and refits, and writes:

  runs.csv        one row per release: fitted time, start and end differences, sheet stress,
                  pressures, energy checks and timings
  fits.csv        fitted times for every seed and for the mean trace over several windows
  curves.csv      mean phase temperatures per depth and every single-release difference
  bootstrap.csv   refitted rate and amplitude of the mean trace for each draw
  summary.json    point estimates, 95% intervals and ratios between depths
  trajectories.zip  logs and temperature files (unless --no-archive)

With --reference, the folder of an analysis of the same seeds on another cell (for example the
1.42 A lattice), summary.json also reports seed-paired ratios of the two cells' cooling rates.
If the two releases differ in length, both are fitted over the shorter one.
"""
import argparse
import csv
import itertools
import json
import re
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

import numpy as np
from scipy.optimize import minimize_scalar

DT_PS = 0.0005          # in.cooling timestep
SITES = 720
DRAWS, RNG_SEED = 4000, 20261210
FULL = (0.05, 200.0)    # main fit window for 200 ps releases


def fit(t, delta, start, end):
    """Least-squares exponential with zero asymptote; returns tau, resolved flag, rmse."""
    tau, resolved, rmse, _, _ = fit_full(t, delta, start, end)
    return tau, resolved, rmse


def fit_full(t, delta, start, end):
    mask = (t >= start) & (t <= end)
    x, y = t[mask] - start, delta[mask]

    def amplitude(rate):
        basis = np.exp(-x * rate)
        return max(0., np.dot(y, basis) / np.dot(basis, basis))

    def residual(rate):
        return np.mean((y - amplitude(rate) * np.exp(-x * rate))**2)
    optimum = minimize_scalar(residual, bounds=(0, 20), method='bounded')
    rate = min([0., optimum.x, 20.], key=residual)
    tau = 1 / rate if rate else None
    resolved = bool(tau is not None and .05 < tau <= end - start)
    return tau, resolved, float(np.sqrt(residual(rate))), float(rate), float(amplitude(rate))


def windows(length):
    if length > 20:
        return [(.05, length), (.05, length / 2), (2., .75 * length), (5., length), (.05, 20.)]
    return [(.05, 20.), (.05, 10.), (1., 20.), (2., 15.)]


def thermo_blocks(log):
    """Return the thermo tables of a LAMMPS log as (column names, rows) in run order."""
    blocks, lines = [], log.splitlines()
    for i, line in enumerate(lines):
        if line.split()[:1] == ['Step']:
            names, rows = line.split(), []
            for row in lines[i + 1:]:
                parts = row.split()
                if len(parts) != len(names):
                    break
                try:
                    rows.append([float(v) for v in parts])
                except ValueError:
                    break
            blocks.append((names, np.array(rows)))
    return blocks


def column(block, name):
    names, rows = block
    return rows[:, names.index(name)] if name in names else None


def interval(values):
    finite = np.asarray(values, float)
    return [float(np.quantile(finite, .025)), float(np.quantile(finite, .975))]


def as_tau(rate):
    return float('inf') if rate <= 0 else 1 / rate


def run_folders(src):
    found = {}
    for folder in src.glob('eps_*_seed_*'):
        m = re.fullmatch(r'eps_([\d.]+)_seed_(\d+)', folder.name)
        if m and (folder / 'cooling_release.dat').exists():
            found[(m.group(1), int(m.group(2)))] = folder
    depths = sorted({d for d, _ in found}, key=float)
    try:
        from run_proxy import SEEDS
    except ImportError:
        SEEDS = ()
    seeds = sorted({s for _, s in found}, key=lambda s: (SEEDS.index(s) if s in SEEDS else len(SEEDS), s))
    missing = [(d, s) for d, s in itertools.product(depths, seeds) if (d, s) not in found]
    if missing:
        raise SystemExit(f'Missing releases: {missing}')
    return depths, seeds, found


def cell_geometry(folder):
    text = (folder / 'proxy.data').read_text()
    lo_hi = {ax: float(b) - float(a) for a, b, ax in re.findall(r'(\S+) (\S+) ([xyz])lo [xyz]hi', text)}
    carbon = re.findall(r'^\d+ 0 1 (\S+) (\S+) \S+$', text, re.M)
    xs = sorted({round(float(x), 6) for x, _ in carbon})
    return dict(lx_A=lo_hi['x'], ly_A=lo_hi['y'], lz_A=lo_hi['z'], face_area_A2=lo_hi['x'] * lo_hi['y'],
                bond_A=round(lo_hi['x'] / (12 * 3**.5), 6), carbon_atoms=len(carbon), carbon_columns=len(xs))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('runs', type=Path)
    parser.add_argument('out', type=Path)
    parser.add_argument('--reference', type=Path, help='results folder of the same seeds on another cell')
    parser.add_argument('--no-archive', action='store_true')
    args = parser.parse_args()
    src, out = args.runs, args.out
    out.mkdir(parents=True, exist_ok=True)
    depths, seeds, folders = run_folders(src)
    geometry = cell_geometry(folders[depths[0], seeds[0]])

    traces, rows, t = {}, [], None
    for depth, seed in itertools.product(depths, seeds):
        folder = folders[depth, seed]
        raw = np.loadtxt(folder / 'cooling_release.dat')
        assert raw.ndim == 2 and raw.shape[1] == 4 and np.isfinite(raw).all()
        assert np.array_equal(raw[:, 0], np.arange(1, len(raw) + 1) * 100)
        t_run = raw[:, 0] * DT_PS
        if t is None:
            t = t_run
        assert np.array_equal(t, t_run), folder
        traces[depth, seed] = raw[:, 1:]
        delta = raw[:, 1] - raw[:, 2]
        log = (folder / 'lammps.log').read_text(errors='ignore')
        blocks = thermo_blocks(log)
        eq, hold, release = blocks[-3], blocks[-2], blocks[-1]
        half = len(eq[1]) // 2

        def mean_of(block, name, start=0):
            values = column(block, name)
            return None if values is None else float(values[start:].mean())
        tau, resolved, rmse = fit(t, delta, *FULL[:1], t[-1])
        energy = raw[:, 3]
        wall = re.search(r'Total wall time: (\d+):(\d+):(\d+)', log).groups()
        loop = re.findall(r'Loop time of ([\d.e+-]+) on 1 procs for (\d+) steps', log)[-1]
        rows.append(dict(
            depth_eV=depth, seed=seed, tau_ps=tau, resolved=resolved, rmse_K=rmse,
            first_delta_K=float(delta[:20].mean()), last20ps_delta_K=float(delta[t > t[-1] - 20].mean()),
            sheet_stress_eq_N_m=mean_of(eq, 'v_sheet_N_m', half), sheet_stress_hold_N_m=mean_of(hold, 'v_sheet_N_m'),
            sheet_stress_release_N_m=mean_of(release, 'v_sheet_N_m'),
            pressure_eq_atm=mean_of(eq, 'Press', half), normal_pressure_eq_atm=mean_of(eq, 'Pzz', half),
            energy_drift_meV_site=float((energy[-1] - energy[0]) * 1000 / SITES),
            energy_range_meV_site=float(np.ptp(energy) * 1000 / SITES),
            wall_s=sum(a * int(b) for a, b in zip((3600, 60, 1), wall)), release_loop_s=float(loop[0])))

    with (out / 'runs.csv').open('w', newline='') as handle:
        w = csv.DictWriter(handle, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    delta = {d: np.array([traces[d, s][:, 0] - traces[d, s][:, 1] for s in seeds]) for d in depths}
    with (out / 'fits.csv').open('w', newline='') as handle:
        w = csv.writer(handle)
        w.writerow(['depth_eV', 'seed', 'start_ps', 'end_ps', 'tau_ps', 'tau_within_window', 'rmse_K'])
        for d in depths:
            for label, curve in zip([*seeds, 'mean'], [*delta[d], delta[d].mean(axis=0)]):
                for a, b in windows(t[-1]):
                    w.writerow([d, label, a, b, *fit(t, curve, a, b)])

    with (out / 'curves.csv').open('w', newline='') as handle:
        w = csv.writer(handle)
        w.writerow(['t_ps', *(f'{k}_{d}' for d in depths for k in ('T_carbon_mean_K', 'T_matrix_mean_K')),
                    *(f'dT_{d}_{s}' for d in depths for s in seeds)])
        means = [np.mean([traces[d, s][:, j] for s in seeds], axis=0) for d in depths for j in (0, 1)]
        singles = [delta[d][i] for d in depths for i in range(len(seeds))]
        for k in range(len(t)):
            w.writerow([f'{t[k]:.2f}', *(f'{m[k]:.4f}' for m in means), *(f'{v[k]:.4f}' for v in singles)])

    rng = np.random.default_rng(RNG_SEED)
    draws = rng.integers(0, len(seeds), size=(DRAWS, len(seeds)))
    boot = {}
    with (out / 'bootstrap.csv').open('w', newline='') as handle:
        w = csv.writer(handle)
        w.writerow(['depth_eV', 'draw', 'rate_per_ps', 'amplitude_K'])
        for d in depths:
            rates = []
            for i, pick in enumerate(draws):
                _, _, _, rate, amp = fit_full(t, delta[d][pick].mean(axis=0), FULL[0], t[-1])
                rates.append(rate)
                w.writerow([d, i, rate, amp])
            boot[d] = np.array(rates)

    summary = dict(geometry=geometry, release_ps=float(t[-1]), seeds=seeds, bootstrap_draws=DRAWS,
                   bootstrap_rng_seed=RNG_SEED, depths=[])
    for d in depths:
        tau, resolved, rmse, rate, amp = fit_full(t, delta[d].mean(axis=0), FULL[0], t[-1])
        mine = [r for r in rows if r['depth_eV'] == d]
        single = [r['tau_ps'] for r in mine if r['resolved']]

        def spread(key):
            values = [r[key] for r in mine if r[key] is not None]
            return dict(mean=float(np.mean(values)), min=float(min(values)), max=float(max(values))) if values else None
        summary['depths'].append(dict(
            depth_eV=d, releases=len(seeds), tau_ps=tau, resolved=resolved, rmse_K=rmse,
            rate_per_ps=rate, amplitude_K=amp, rate_95=interval(boot[d]),
            tau_95_ps=sorted(as_tau(r) for r in interval(boot[d])),
            fit_window_tau_ps={f'{a:g}-{b:g}': fit(t, delta[d].mean(axis=0), a, b)[0] for a, b in windows(t[-1])},
            first_delta_K=float(delta[d][:, :20].mean()), last20ps_delta_K=float(delta[d][:, t > t[-1] - 20].mean()),
            single_resolved=len(single), single_tau_median_ps=float(np.median(single)) if single else None,
            single_tau_range_ps=[float(min(single)), float(max(single))] if single else None,
            sheet_stress_eq_N_m=spread('sheet_stress_eq_N_m'), sheet_stress_release_N_m=spread('sheet_stress_release_N_m'),
            normal_pressure_eq_atm=spread('normal_pressure_eq_atm'),
            max_abs_drift_meV_site=max(abs(r['energy_drift_meV_site']) for r in mine),
            max_range_meV_site=max(r['energy_range_meV_site'] for r in mine),
            wall_s=[min(r['wall_s'] for r in mine), max(r['wall_s'] for r in mine)]))

    summary['depth_ratios'] = {}
    point = {e['depth_eV']: e['rate_per_ps'] for e in summary['depths']}
    for a, b in itertools.combinations(depths, 2):
        ratio = boot[b] / np.where(boot[a] > 0, boot[a], np.nan)
        summary['depth_ratios'][f'{b}/{a}'] = dict(
            rate_ratio=point[b] / point[a] if point[a] > 0 else None,
            rate_ratio_95=interval(ratio[np.isfinite(ratio)]),
            fraction_above_1=float(np.mean(boot[b] > boot[a])))

    if args.reference:
        ref_summary = json.loads((args.reference / 'summary.json').read_text())
        if ref_summary['seeds'] != seeds:
            raise SystemExit('The reference analysis used different seeds.')
        ref_boot = {}
        with (args.reference / 'bootstrap.csv').open() as handle:
            for r in csv.DictReader(handle):
                ref_boot.setdefault(r['depth_eV'], []).append(float(r['rate_per_ps']))
        ref_point = {e['depth_eV']: e['rate_per_ps'] for e in ref_summary['depths']}
        length = min(ref_summary['release_ps'], float(t[-1]))
        own_boot, own_point = boot, point
        if (ref_summary['bootstrap_rng_seed'], ref_summary['bootstrap_draws']) != (RNG_SEED, DRAWS):
            raise SystemExit('The reference used different bootstrap draws, so the ratios would not be paired.')
        if length < t[-1] - 1e-9:  # refit this cell over the reference's shorter release
            keep = t <= length + 1e-9
            own_point = {d: fit_full(t[keep], delta[d][:, keep].mean(axis=0), FULL[0], length)[3] for d in depths}
            own_boot = {d: np.array([fit_full(t[keep], delta[d][pick][:, keep].mean(axis=0), FULL[0], length)[3]
                                     for pick in draws]) for d in depths}
        summary['reference'] = dict(folder=args.reference.name, bond_A=ref_summary['geometry']['bond_A'],
                                    compared_over_ps=length, depths={})
        for d in depths:
            theirs = np.array(ref_boot[d])
            ratio = own_boot[d] / np.where(theirs > 0, theirs, np.nan)
            summary['reference']['depths'][d] = dict(
                tau_ps_this_window=as_tau(own_point[d]), tau_ps_reference=as_tau(ref_point[d]),
                rate_ratio=own_point[d] / ref_point[d] if ref_point[d] > 0 else None,
                rate_ratio_95=interval(ratio[np.isfinite(ratio)]),
                fraction_faster=float(np.mean(own_boot[d] > theirs)))

    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    if not args.no_archive:
        with ZipFile(out / 'trajectories.zip', 'w', ZIP_DEFLATED) as archive:
            for (d, s), folder in sorted(folders.items(), key=lambda kv: (float(kv[0][0]), kv[0][1])):
                for name in ('lammps.log', 'cooling_release.dat'):
                    archive.write(folder / name, f'{folder.name}/{name}')
    for e in summary['depths']:
        print(f"{e['depth_eV']} eV: tau {e['tau_ps']:.1f} ps (95% {e['tau_95_ps'][0]:.1f}-{e['tau_95_ps'][1]:.1f}), "
              f"single resolved {e['single_resolved']}/{e['releases']}, sheet stress {e['sheet_stress_eq_N_m']}")
    print(json.dumps(summary['depth_ratios']))
    if args.reference:
        print(json.dumps(summary['reference']))


if __name__ == '__main__':
    main()
