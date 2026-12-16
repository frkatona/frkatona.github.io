"""Concept images for Studies 13-15.

    python make_concepts_13to15.py [name ...]     (no names: draw all)

Every panel evaluates the model stated in its function (harmonic oscillators, Hueckel tight binding,
a thinned Poisson process); none is a study result.
"""
import math
import sys

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch

from figstyle import (BLUE, GRAY, GREEN, LIGHT, ORANGE, PINK, SKY, VERMILION, arrow, ordered, panel_label, save,
                      schematic_axes)

HC_K = 1.438776877  # second radiation constant, cm K


def phonons_modes():
    fig, ax = plt.subplots()
    t = np.linspace(5, 1500, 600)
    modes = (200, 800, 1580)
    for nu, color in zip(modes, ordered(len(modes))):
        x = np.minimum(HC_K * nu / t, 300.0)
        c = x**2 * np.exp(-x) / (-np.expm1(-x)) ** 2
        ax.plot(t, c, color=color)
        t_half = float(np.interp(0.5, c, t))
        ax.text(t_half + 25, 0.46, f"{nu} cm$^{{-1}}$", color=color, fontsize=7.5, va="top")
    ax.axvline(300, color=LIGHT, lw=0.8, zorder=0)
    ax.text(310, 0.03, "300 K", fontsize=7.5, color=GRAY)
    ax.set_xlim(0, 1500)
    ax.set_ylim(0, 1.05)
    ax.set_xlabel("Temperature (K)")
    ax.set_ylabel("Heat capacity per mode / $k_\\mathrm{B}$")
    save(fig, "13_phonons_modes")


def phonons_finitedisp():
    fig, ax = schematic_axes(xlim=(-0.4, 9.2), ylim=(-0.6, 6.4), figsize=(3.8, 2.9))
    r = 0.62
    centres = [(0.6 + math.sqrt(3) * r * (i + 0.5 * (j % 2)), 0.6 + 1.5 * r * j) for j in range(6) for i in range(7)]
    pts = {}
    for cx, cy in centres:
        for k in range(6):
            p = (round(cx + r * math.cos(math.radians(30 + 60 * k)), 3), round(cy + r * math.sin(math.radians(30 + 60 * k)), 3))
            pts[p] = 1
    keys = list(pts)
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            if abs(math.dist(a, b) - r) < 0.01:
                ax.plot(*zip(a, b), color=LIGHT, lw=1.0, zorder=1)
    centre = min(keys, key=lambda p: math.dist(p, (4.4, 3.0)))
    for p in keys:
        ax.add_patch(Circle(p, 0.09, facecolor="#7f7f7f", edgecolor="none", zorder=3))
    ax.add_patch(Circle((centre[0] + 0.25, centre[1]), 0.13, facecolor=VERMILION, edgecolor="none", zorder=5))
    ax.add_patch(Circle(centre, 0.13, facecolor="none", edgecolor=VERMILION, lw=0.8, ls=(0, (2, 1)), zorder=5))
    for p in keys:
        d = math.dist(p, centre)
        if 0.1 < d < 1.25:
            u = (np.array(centre) - np.array(p)) / d
            arrow(ax, p, np.array(p) + 0.45 * u * (1.0 if d < 0.7 else 0.55), color=BLUE, lw=0.9, ms=6)
    ax.text(centre[0] + 0.45, centre[1] + 0.55, "displaced 0.01 Å", color=VERMILION, fontsize=7.5,
            bbox=dict(facecolor="white", edgecolor="none", pad=1.5), zorder=8)
    ax.text(4.4, -0.45, "forces on the neighbors give one column of force constants", ha="center", fontsize=7.5, color=GRAY)
    save(fig, "13_phonons_finitedisp")


def flake_huckel(m, beta=2.7):
    """Hueckel pi energies (eV) of the compact hexagonal flake with ring radius m (m=0 benzene)."""
    cc = 1.0
    a1 = np.array([math.sqrt(3) * cc, 0.0])
    a2 = np.array([math.sqrt(3) * cc / 2, 1.5 * cc])
    pts = []
    for i in range(-m, m + 1):
        for j in range(-m, m + 1):
            if max(abs(i), abs(j), abs(i + j)) <= m:
                c = i * a1 + j * a2
                for k in range(6):
                    p = c + cc * np.array([math.cos(math.radians(90 + 60 * k)), math.sin(math.radians(90 + 60 * k))])
                    if not any(np.linalg.norm(p - q) < 1e-6 for q in pts):
                        pts.append(p)
    pts = np.array(pts)
    d = np.linalg.norm(pts[:, None] - pts[None], axis=2)
    h = np.where(abs(d - cc) < 1e-6, -beta, 0.0)
    e = np.linalg.eigvalsh(h)
    n = len(pts)
    return n, e[n // 2] - e[n // 2 - 1]


def absorption_huckel():
    fig, ax = plt.subplots()
    sizes, gaps = [], []
    for m in range(0, 9):
        n, gap = flake_huckel(m)
        sizes.append(n)
        gaps.append(gap)
    sizes, gaps = np.array(sizes), np.array(gaps)
    ax.plot(sizes, gaps, "o-", ms=4.5, mfc="white", mec=BLUE, color=BLUE, mew=1.1)
    ax.axhline(1.53, color=VERMILION, lw=0.9, ls=(0, (3, 2)))
    ax.text(sizes[0], 1.53 - 0.38, "808 nm photon, 1.53 eV", color=VERMILION, fontsize=7.5)
    for n, g, name in zip(sizes[:3], gaps[:3], ("benzene", "coronene", "circumcoronene")):
        ax.text(n * 1.12, g + 0.05, name, fontsize=7.5, color=GRAY)
    ax.set_xscale("log")
    ax.set_xlabel("Carbon atoms in the flake")
    ax.set_ylabel("Hückel HOMO–LUMO gap (eV)")
    ax.set_ylim(0, 5.8)
    save(fig, "14_absorption_huckel")
    cross = float(np.exp(np.interp(1.53, gaps[::-1], np.log(sizes[::-1]))))
    return {"sizes": sizes.tolist(), "gaps": [round(float(g), 3) for g in gaps], "N_at_1.53eV": cross}


def absorption_states():
    fig, ax = schematic_axes(xlim=(0, 10.4), ylim=(0, 6.2), figsize=(3.8, 2.6))
    for k in range(4):
        cx = 1.0 + k * 0.866 * 0.9 * 2
        ring = [(cx + 0.9 * math.cos(math.radians(30 + 60 * j)), 4.2 + 0.9 * math.sin(math.radians(30 + 60 * j))) for j in range(7)]
        ax.plot(*zip(*ring), color=GRAY, lw=1.3)
    arrow(ax, (0.3, 2.85), (6.7, 2.85), color=BLUE, both=True, ms=7)
    ax.text(3.5, 2.45, "L$_b$: along the long axis, weak", color=BLUE, ha="center", fontsize=7.5)
    arrow(ax, (7.3, 3.3), (7.3, 5.1), color=VERMILION, both=True, ms=7)
    ax.text(7.55, 4.2, "L$_a$: across,\nbright", color=VERMILION, fontsize=7.5, va="center")
    y_h, y_l = 0.55, 1.75
    for y, lab in ((y_h, "HOMO"), (y_l, "LUMO")):
        ax.plot([1.0, 2.6], [y, y], color="#000000", lw=1.4)
        ax.text(2.75, y, lab, va="center", fontsize=7.5)
    arrow(ax, (1.8, y_h + 0.08), (1.8, y_l - 0.08), color=GREEN, ms=7)
    ax.text(4.0, 1.15, "a larger π system lowers\nthe LUMO and raises the HOMO", fontsize=7.5, color=GRAY, va="center")
    save(fig, "14_absorption_states")


def kinetics_thinning():
    rng = np.random.default_rng(7)
    t = np.linspace(0, 1, 400)
    rate = 2 + 38 * np.exp(-((t - 0.25) / 0.12) ** 2)
    kmax = rate.max() * 1.05
    times, accepted = [], []
    s = 0.0
    while True:
        s += rng.exponential(1 / kmax)
        if s > 1:
            break
        r = 2 + 38 * math.exp(-((s - 0.25) / 0.12) ** 2)
        times.append(s)
        accepted.append(rng.random() < r / kmax)
    times, accepted = np.array(times), np.array(accepted)
    fig, ax = plt.subplots()
    ax.plot(t, rate, color=BLUE)
    ax.axhline(kmax, color=GRAY, lw=0.8, ls=(0, (3, 2)))
    ax.text(0.98, kmax + 1, "bound $k_\\mathrm{max}$", ha="right", fontsize=7.5, color=GRAY)
    ax.plot(times[accepted], np.full(accepted.sum(), -3), "|", ms=8, color=VERMILION, mew=1.2)
    ax.plot(times[~accepted], np.full((~accepted).sum(), -7), "|", ms=8, color="0.6", mew=1.0)
    ax.text(1.0, -3, "accepted", va="center", ha="left", fontsize=7.5, color=VERMILION)
    ax.text(1.0, -7, "rejected", va="center", ha="left", fontsize=7.5, color="0.45")
    ax.text(0.42, 30, "k(t) during a pulse", color=BLUE, fontsize=7.5)
    ax.set_xlim(0, 1.0)
    ax.set_ylim(-10, kmax + 6)
    ax.set_xlabel("Time (pulse units)")
    ax.set_ylabel("Rate (events per unit time)")
    save(fig, "15_kinetics_thinning")
    return {"candidates": int(len(times)), "accepted": int(accepted.sum())}


def kinetics_poisson():
    fig, ax = plt.subplots()
    lam = np.logspace(-4, 1.3, 300)
    ax.loglog(lam, -np.expm1(-lam), color=BLUE)
    ax.loglog(lam, lam, color=GRAY, lw=0.8, ls=(0, (3, 2)))
    ax.text(1.5e-4, 2.5e-2, "fraction ≈ ∫k dt\nwhen small", fontsize=7.5, color=GRAY)
    ax.text(1.5, 0.35, "saturates at 1", fontsize=7.5, color=BLUE)
    ax.set_ylim(1e-4, 2)
    ax.set_xlabel("Expected events per chain end, ∫k dt")
    ax.set_ylabel("Fraction of chain ends reacted")
    save(fig, "15_kinetics_poisson")


DRAW = [phonons_modes, phonons_finitedisp, absorption_huckel, absorption_states, kinetics_thinning, kinetics_poisson]




def spectra_vacf():
    """Toy velocity autocorrelation: three damped oscillators, and its Fourier transform."""
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.0, 2.4), gridspec_kw={"wspace": 0.35})
    t = np.linspace(0, 2000, 4001)                      # fs
    modes = ((150, 300, 0.5), (800, 400, 0.3), (1580, 600, 0.2))   # cm^-1, lifetime fs, weight
    c = sum(wt * np.cos(2 * np.pi * 2.99792458e-5 * nu * t) * np.exp(-t / tau) for nu, tau, wt in modes)
    a.plot(t, c, color=BLUE, lw=0.8)
    a.set_xlim(0, 400)
    a.set_xlabel("Time lag (fs)")
    a.set_ylabel("Velocity autocorrelation")
    panel_label(a, "(a)")
    spec = np.abs(np.fft.rfft(c * np.hanning(len(t))))
    nu = np.fft.rfftfreq(len(t), d=t[1] - t[0]) / 2.99792458e-5
    b.plot(nu, spec / spec.max(), color=BLUE)
    for nu0, _, _ in modes:
        b.text(nu0, 1.06 if nu0 == 150 else 0.75 if nu0 == 800 else 0.5, f"{nu0}", ha="center", fontsize=7.5, color=GRAY)
    b.set_xlim(0, 2000)
    b.set_ylim(0, 1.18)
    b.set_xlabel("Frequency (cm$^{-1}$)")
    b.set_ylabel("Density of states (normalized)")
    panel_label(b, "(b)")
    save(fig, "16_spectra_vacf")


def spectra_weight():
    fig, ax = plt.subplots()
    nu = np.linspace(1, 3300, 800)
    for temp, color in zip((300, 600, 1000), ordered(3)):
        x = HC_K * nu / temp
        ax.plot(nu, x**2 * np.exp(-x) / (-np.expm1(-x)) ** 2, color=color)
        x1 = HC_K * 1000 / temp
        ax.text(1030, x1**2 * math.exp(-x1) / (-math.expm1(-x1)) ** 2 + 0.03, f"{temp} K", color=color, fontsize=7.5)
    for nu0, name, y in ((208, "k$_B$T/h, 300 K", 1.13), (490, "Si–O–Si band", 1.05), (1580, "graphene G", 1.05), (2950, "C–H stretch", 1.05)):
        ax.axvline(nu0, color=LIGHT, lw=0.8, zorder=0)
        ax.text(nu0, y, name, fontsize=7, color=GRAY, ha="center", transform=ax.get_xaxis_transform())
    ax.set_xlim(0, 3300)
    ax.set_ylim(0, 1.05)
    ax.set_xlabel("Frequency (cm$^{-1}$)")
    ax.set_ylabel("Quantum weight (fraction of $k_\\mathrm{B}$)")
    save(fig, "16_spectra_weight")


DRAW += [spectra_vacf, spectra_weight]


if __name__ == "__main__":
    chosen = [f for f in DRAW if f.__name__ in sys.argv[1:]] or DRAW
    for draw in chosen:
        info = draw()
        if info:
            print(f"  {draw.__name__}: {info}")
