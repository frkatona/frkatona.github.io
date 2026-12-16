"""Study 12. Run python pulse.py from any folder. Requires NumPy, SciPy and Matplotlib."""
import os
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
import csv
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.linalg import eigh_tridiagonal

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "workshop/kinetics"))
from pulse_kinetics import KAPPA_M, RHOC_M, RHOC_P

OUT = ROOT / "results/continuum"
DURATION = 10e-9
ALPHA = KAPPA_M / RHOC_M


def response(radius_nm, conductance, shells=240, samples=400, outer=300):
    """Exact-in-time step response of the finite-volume equations, per 1 K adiabatic rise."""
    radius = radius_nm * 1e-9
    g = conductance * 1e6
    faces = radius * np.geomspace(1, outer, shells + 1)
    centers = (faces[1:] + faces[:-1]) / 2
    capacity = 4 * np.pi / 3 * np.r_[RHOC_P * radius**3, RHOC_M * np.diff(faces**3)]
    boundary = 1 / (4 * np.pi * radius**2 * g)
    # Exact spherical resistance integral between adjacent cell centers.
    resistance = np.diff(-1 / np.r_[radius, centers]) / (4 * np.pi * KAPPA_M)
    resistance[0] += boundary
    links = 1 / resistance
    # Insulated outer boundary. Compare to a larger domain in the convergence test.
    diag = (np.r_[links, 0] + np.r_[0, links]) / capacity
    off = -links / np.sqrt(capacity[:-1] * capacity[1:])
    rates, vectors = eigh_tridiagonal(diag, off)
    rates[0] = 0  # uniform equilibrium mode
    on = np.linspace(0, DURATION, samples + 1)
    after = np.geomspace(1e-13, 100e-9, samples)
    times = np.r_[on, DURATION + after]
    exposure = np.minimum(times, DURATION)
    modes = np.empty((len(rates), len(times)))
    modes[0] = exposure
    decay = rates[1:, None]
    modes[1:] = -np.expm1(-decay * exposure) / decay * np.exp(-decay * (times - exposure))
    modes *= vectors[0, :, None] * np.sqrt(capacity[0]) / DURATION
    particle, first = (vectors[:2] @ modes) / np.sqrt(capacity[:2, None])
    surface = particle - boundary * links[0] * (particle - first)
    stored = (np.sqrt(capacity) @ vectors) @ modes / capacity[0]
    error = np.max(np.abs(stored - exposure / DURATION))
    assert error < 1e-6 and np.min(surface) > -1e-7
    return times, particle, surface, error


def write_csv(name, columns, rows):
    with (OUT / name).open("w", newline="") as stream:
        table = csv.writer(stream)
        table.writerow(columns)
        table.writerows(rows)


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    source = ROOT / "results/interface"
    baseline = next(x for x in json.loads((source / "summary.json").read_text())["scales"] if x["scale"] == 1)
    with (source / "bootstrap.csv").open() as stream:
        draws = np.array([float(row["G"]) for row in csv.DictReader(stream) if float(row["scale"]) == 1])
    levels = [*baseline["G_95"][:1], baseline["G"], baseline["G_95"][1]]
    radii = [5, 10, 20, 30, 50, 100, 200]
    results, traces, propagated = [], [], []
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), layout="constrained")
    for radius in radii:
        for g in levels:
            t, c, m, err = response(radius, g)
            results.append([radius, g, RHOC_P * radius / (3 * g * 1e6),
                            (radius * 1e-9)**2 / ALPHA * 1e9, c.max(), m.max(),
                            t[m.argmax()] * 1e9, err, radius / (radius + KAPPA_M * 1000 / g)])
            if radius == 30:
                traces.extend(zip([g] * len(t), t * 1e9, c, m))
                if g == baseline["G"]:
                    for series, color, label in [(c,"#b34322","Carbon"), (m,"#116b79","PDMS surface")]:
                        axes[0].plot(t*1e9, 100*series, color=color, label=label, lw=2)
        # Propagate each resampled mean-curve G via a log-spaced response grid.
        grid = np.geomspace(draws.min(), draws.max(), 41)
        peaks = np.array([[a.max() for a in response(radius, g)[1:3]] for g in grid])
        for phase, column in zip(["carbon", "PDMS"], peaks.T):
            vals = np.interp(np.log(draws), np.log(grid), column)
            coarse = np.interp(np.log(draws), np.log(grid[::2]), column[::2])
            propagated.append([radius, phase, len(draws), *np.percentile(vals,[2.5,50,97.5]),
                               np.max(abs(vals - coarse))])
    write_csv("sweep.csv", ["radius_nm","G_MW_m2K","interface_ns","diffusion_ns","carbon_peak_fraction",
              "PDMS_surface_peak_fraction","PDMS_peak_ns","energy_residual_fraction","CW_surface_over_carbon"], results)
    write_csv("pulse.csv", ["G_MW_m2K","time_ns","carbon_fraction","PDMS_surface_fraction"], traces)
    write_csv("bootstrap.csv", ["radius_nm","phase","draws","p025","median","p975","max_grid_change"], propagated)
    checks = []
    for radius in (5,30,200):
        for n, nt, outer in [(240,400,300),(480,400,300),(240,800,300),(480,800,600)]:
            t, c, m, err = response(radius, baseline["G"], n, nt, outer)
            checks.append([radius,n,nt,outer,c.max(),m.max(),err])
    write_csv("checks.csv", ["radius_nm","shells","samples_per_stage","outer_over_R","carbon_peak","PDMS_peak","energy_residual"], checks)
    scenarios = []
    with (ROOT / "results/spectra/replications.csv").open() as stream:
        for cell in csv.DictReader(stream):
            for key in ("release_G", "G"):
                g = float(cell[key])
                times, carbon, polymer, residual = response(30, g)
                scenarios.append([cell["seed"], key, g, carbon.max(), polymer.max(), residual])
    write_csv("protocols.csv", ["seed","protocol","G_MW_m2K","carbon_peak","PDMS_peak","energy_residual"], scenarios)
    axes[0].axvspan(0,10,color="#ddab49",alpha=.13)
    axes[0].set(xlim=(0,35),ylim=(0,None),xlabel="Time (ns)",ylabel="Rise (% of adiabatic rise)",title="30 nm radius · 10 ns of heating")
    for phase, color in [("carbon","#b34322"),("PDMS","#116b79")]:
        low, med, high = np.array([row[3:6] for row in propagated if row[1]==phase]).T * 100
        axes[1].fill_between(radii,low,high,color=color,alpha=.2)
        axes[1].plot(radii,med,"o-",color=color,label=phase)
    axes[1].set(xscale="log",xlabel="Radius (nm)",ylabel="Peak rise (% of adiabatic rise)",title="Variation from Study 5 conductance")
    axes[1].set_xticks(radii,labels=radii)
    for ax in axes:
        ax.spines[["right","top"]].set_visible(False)
        ax.legend(frameon=False)
    fig.savefig(OUT / "pulse.png",dpi=180)
    print("G",levels,"30 nm",results[10],"uncertainty",propagated[6:8],"max residual",max(row[7] for row in results))


if __name__ == "__main__":
    main()
