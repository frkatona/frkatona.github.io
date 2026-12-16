"""Study 15: chain-end unzipping kinetics under a heating ramp and under one laser heat pulse.

    python pulse_kinetics.py OUTDIR [--rates ../../results/pathway/rates.csv] [--column k_qrrho_s] [--g 20]

Input is k(T) for the silanol ring-closure step from Study 8 (rates.csv: T_K and a rate column in s^-1).
Model: hydroxyl-terminated chains with a Flory (most-probable) length distribution, number-average 50
repeat units; each chain end fires independently at k(T) and every event releases one D3 ring (3 units).
Part 1, thermogravimetry: mass remaining against temperature for linear ramps of 2, 5, 10 and 20 K/min,
from the exact Poisson expectation, checked by kinetic Monte Carlo (thinning algorithm) at 10 K/min, and a
Kissinger analysis of the peak mass-loss temperatures. Part 2, laser pulse: a carbon sphere (R = 30 nm,
G = 20 MW m^-2 K^-1) heated instantly to a peak temperature cools into PDMS; the fraction of chain ends that
react during the pulse is 1 - exp(-integral of k dt) at the interface and further out.
Writes tga.csv, kissinger.csv, pulse.csv and kinetics.json.
"""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
from scipy.linalg import solve_banded
from scipy.stats import poisson

R_KCAL = 1.987204259e-3
UNITS_PER_EVENT = 3
XN = 50
KAPPA_M, RHOC_M, RHOC_P = 0.16, 1.42e6, 1.4e6


class Rate:
    """log k interpolated in 1/T inside the table, Arrhenius extrapolation outside it."""

    def __init__(self, path, column):
        with open(path, newline="") as handle:
            rows = list(csv.DictReader(handle))
        self.t = np.array([float(r["T_K"]) for r in rows])
        self.lnk = np.log(np.array([float(r[column]) for r in rows]))
        lo = self.t <= self.t.min() + 200
        hi = self.t >= self.t.max() - 200
        self.fit_lo = np.polyfit(1 / self.t[lo], self.lnk[lo], 1)
        self.fit_hi = np.polyfit(1 / self.t[hi], self.lnk[hi], 1)

    def __call__(self, temp):
        temp = np.asarray(temp, dtype=float)
        inside = np.interp(1 / temp, (1 / self.t)[::-1], self.lnk[::-1])
        below = np.polyval(self.fit_lo, 1 / temp)
        above = np.polyval(self.fit_hi, 1 / temp)
        lnk = np.where(temp < self.t.min(), below, np.where(temp > self.t.max(), above, inside))
        return np.exp(lnk)


def flory_lengths(xn=XN, lmax=600):
    p = 1 - 1 / xn
    lengths = np.arange(UNITS_PER_EVENT, lmax + 1)
    number = (1 - p) * p ** (lengths - 1)
    mass = number * lengths
    return lengths, mass / mass.sum()


def mass_remaining(events_mean, lengths, mass_weight):
    """Expected mass fraction left when each chain has seen Poisson(2 * integral k dt) end events."""
    n_max = np.ceil(lengths / UNITS_PER_EVENT).astype(int)        # events that consume a chain of this length
    n = np.arange(n_max.max() + 1)
    out = np.empty(len(events_mean))
    for i, lam in enumerate(events_mean):
        pmf = poisson.pmf(n, lam)
        partial = np.concatenate([[0.0], np.cumsum(UNITS_PER_EVENT * n * pmf)])  # sum over n < m of units lost
        lost = partial[n_max] + poisson.sf(n_max - 1, lam) * lengths              # min(3N, L) in expectation
        out[i] = 1 - (mass_weight * lost / lengths).sum()
    return out


def tga(rate, beta_k_per_min, t0=300.0, t1=1100.0, n=2001):
    temps = np.linspace(t0, t1, n)
    beta = beta_k_per_min / 60.0
    k = rate(temps)
    integral = np.concatenate([[0], np.cumsum(0.5 * (k[1:] + k[:-1]) * np.diff(temps) / beta)])
    return temps, 2 * integral


def kmc_tga(rate, beta_k_per_min, chains=2000, seed=20261211, t0=300.0, t1=1100.0):
    """Gillespie with thinning: candidate events at the bound rate kmax, accepted with k(T)/kmax."""
    rng = np.random.default_rng(seed)
    lengths, weight = flory_lengths()
    number = weight / lengths
    chain_len = rng.choice(lengths, size=chains, p=number / number.sum())
    remaining = chain_len.astype(float).copy()
    active = list(range(chains))
    beta = beta_k_per_min / 60.0
    grid = np.linspace(t0, t1, 161)
    mass_curve = []
    for lo, hi in zip(grid[:-1], grid[1:]):
        dt = (hi - lo) / beta
        kmax = float(rate(hi))                     # k rises with T, so the interval's end bounds it
        t = 0.0
        while active:
            t += rng.exponential(1 / (kmax * 2 * len(active)))
            if t > dt:
                break
            if rng.random() < float(rate(lo + beta * t)) / kmax:
                j = int(rng.integers(len(active)))
                idx = active[j]
                remaining[idx] -= UNITS_PER_EVENT
                if remaining[idx] <= 0:
                    remaining[idx] = 0.0
                    active[j] = active[-1]
                    active.pop()
        mass_curve.append(remaining.sum() / chain_len.sum())
    return grid[1:], np.array(mass_curve)


def sphere_field(radius, g, t_end, n=300, steps=1500, probes=(1.0, 1.5, 2.0)):
    """Particle and matrix temperature rise (unit initial particle rise) at radii probes x R."""
    faces = radius * np.logspace(0, math.log10(300), n + 1)
    centres = 0.5 * (faces[1:] + faces[:-1])
    vol = 4 / 3 * math.pi * (faces[1:] ** 3 - faces[:-1] ** 3)
    cap = np.r_[RHOC_P * 4 / 3 * math.pi * radius**3, RHOC_M * vol]
    k_faces = KAPPA_M * 4 * math.pi * faces[1:-1] ** 2 / np.diff(centres)
    k0 = 1 / (1 / (g * 4 * math.pi * radius**2) + (centres[0] - radius) / (KAPPA_M * 4 * math.pi * radius**2))
    links = np.r_[k0, k_faces]
    k_out = KAPPA_M * 4 * math.pi * faces[-1] ** 2 / (faces[-1] - centres[-1])
    temp = np.zeros(n + 1)
    temp[0] = 1.0
    times = np.r_[0, np.logspace(math.log10(radius**2 / (KAPPA_M / RHOC_M) * 1e-4), math.log10(t_end), steps)]
    idx = [1 + int(np.argmin(abs(centres - p * radius))) for p in probes]
    history = [[1.0] + [0.0] * len(probes)]
    for k in range(1, len(times)):
        dt = times[k] - times[k - 1]
        diag = cap / dt + np.r_[links, 0] + np.r_[0, links]
        diag[-1] += k_out
        ab = np.zeros((3, n + 1))
        ab[0, 1:] = -links
        ab[1] = diag
        ab[2, :-1] = -links
        temp = solve_banded((1, 1), ab, cap / dt * temp)
        history.append([temp[0]] + [temp[i] for i in idx])
    return times, np.array(history), [float(centres[i - 1] / radius) for i in idx]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("outdir")
    parser.add_argument("--rates", default=str(Path(__file__).resolve().parents[2] / "results/pathway/rates.csv"))
    parser.add_argument("--column", default="k_qrrho_s")
    parser.add_argument("--g", type=float, default=20.0,
                        help="interface conductance for the pulse, MW m^-2 K^-1 (20: Study 5 release scale; about 85: Study 16 sustained heating)")
    args = parser.parse_args()
    out = Path(args.outdir)
    out.mkdir(parents=True, exist_ok=True)
    rate = Rate(args.rates, args.column)
    lengths, weight = flory_lengths()
    summary = {"rates_file": args.rates, "rate_column": args.column, "xn": XN, "units_per_event": UNITS_PER_EVENT}

    tga_rows, kissinger = [], []
    for beta in (2, 5, 10, 20):
        temps, lam = tga(rate, beta)
        mass = mass_remaining(lam, lengths, weight)
        dm = -np.gradient(mass, temps)
        t_peak = float(temps[np.argmax(dm)])
        t5 = float(np.interp(0.95, mass[::-1], temps[::-1]))
        t50 = float(np.interp(0.50, mass[::-1], temps[::-1]))
        kissinger.append({"beta_K_min": beta, "T_peak_K": t_peak, "T_5pct_K": t5, "T_50pct_K": t50})
        tga_rows += [[beta, round(float(t), 2), round(float(m), 6)] for t, m in zip(temps[::10], mass[::10])]
    x = np.array([1 / r["T_peak_K"] for r in kissinger])
    y = np.array([math.log(r["beta_K_min"] / 60 / r["T_peak_K"] ** 2) for r in kissinger])
    slope = np.polyfit(x, y, 1)[0]
    summary["kissinger_Ea_kcal"] = -slope * R_KCAL
    summary["tga"] = kissinger
    t_mc, m_mc = kmc_tga(rate, 10)
    temps10, lam10 = tga(rate, 10)
    mass10 = mass_remaining(lam10, lengths, weight)
    summary["kmc_vs_exact_max_abs_diff"] = float(np.max(abs(m_mc - np.interp(t_mc, temps10, mass10))))
    with open(out / "tga.csv", "w", newline="") as handle:
        w = csv.writer(handle)
        w.writerow(["beta_K_min", "T_K", "mass_fraction"])
        w.writerows(tga_rows)
        w.writerows([["kmc_10", round(float(t), 2), round(float(m), 6)] for t, m in zip(t_mc, m_mc)])
    with open(out / "kissinger.csv", "w", newline="") as handle:
        w = csv.DictWriter(handle, fieldnames=list(kissinger[0]))
        w.writeheader()
        w.writerows(kissinger)

    radius, g, ambient = 30e-9, args.g * 1e6, 300.0
    times, hist, probe_r = sphere_field(radius, g, 1e-5)
    pulse_rows, thresholds = [], {}
    for peak in np.arange(400, 1601, 25):
        rise = peak - ambient
        row = {"peak_particle_K": float(peak)}
        for j, label in enumerate(["particle"] + [f"r={p:.2f}R" for p in probe_r]):
            temp = ambient + rise * hist[:, j]
            k = rate(temp)
            integral = float(np.sum(0.5 * (k[1:] + k[:-1]) * np.diff(times)))
            row[f"reacted_fraction_{label}"] = -math.expm1(-integral)
            row[f"peak_K_{label}"] = float(temp.max())
        pulse_rows.append(row)
    for label in ["particle"] + [f"r={p:.2f}R" for p in probe_r]:
        frac = np.array([r[f"reacted_fraction_{label}"] for r in pulse_rows])
        peaks = np.array([r["peak_particle_K"] for r in pulse_rows])
        thresholds[label] = {f"{level:g}": (float(np.interp(math.log(level), np.log(np.maximum(frac, 1e-300)), peaks))
                                            if frac.max() >= level else None) for level in (1e-6, 1e-3, 0.01, 0.5)}
    summary["pulse"] = {"radius_m": radius, "G_W_m2K": g, "ambient_K": ambient, "probe_radii_over_R": probe_r,
                        "peak_particle_K_for_reacted_fraction": thresholds,
                        "time_to_halve_particle_rise_ns": float(np.interp(0.5, hist[::-1, 0], times[::-1]) * 1e9)}
    with open(out / "pulse.csv", "w", newline="") as handle:
        w = csv.DictWriter(handle, fieldnames=list(pulse_rows[0]))
        w.writeheader()
        w.writerows(pulse_rows)
    with open(out / "pulse_history.csv", "w", newline="") as handle:
        w = csv.writer(handle)
        w.writerow(["time_s", "particle_rise_fraction"] + [f"rise_fraction_r={p:.2f}R" for p in probe_r])
        for t, h in zip(times[::5], hist[::5]):
            w.writerow([f"{t:.6e}"] + [f"{v:.6f}" for v in h])
    (out / "kinetics.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
