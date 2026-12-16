"""Concept images and supporting plots for Studies 7-12.

    python make_concepts_7to12.py [name ...]     (no names: draw all)

Study 7 reads ../results/periodic/energies.csv and Study 11 reads ../results/fragment/dft.csv. All other
panels evaluate the model stated in each function; those are illustrations, not study results.
"""
import csv
import math
import sys

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, RegularPolygon
from scipy.linalg import solve_banded

from figstyle import (BLUE, GRAY, GREEN, LIGHT, ORANGE, PINK, RESULTS, SKY, VERMILION, arrow, ordered, panel_label,
                      save, schematic_axes)

KT_300_KJ = 8.314462618e-3 * 300


def rows(path):
    with open(path, newline="") as handle:
        return list(csv.DictReader(handle))


# ---------------------------------------------------------------- Study 7: periodic DFT
def periodic_kspace():
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.0, 3.0), gridspec_kw={"wspace": 0.25})
    a_lat = 2.46
    b1 = 2 * math.pi / a_lat * np.array([1.0, -1 / math.sqrt(3)])
    b2 = 2 * math.pi / a_lat * np.array([0.0, 2 / math.sqrt(3)])
    n = 12
    pts = np.array([(i / n) * b1 + (j / n) * b2 for i in range(n) for j in range(n)])
    # fold each mesh point into the first Brillouin zone (nearest reciprocal-lattice point)
    shifts = np.array([m * b1 + k * b2 for m in (-1, 0, 1) for k in (-1, 0, 1)])
    folded = np.array([p - shifts[np.argmin(np.linalg.norm(p - shifts, axis=1))] for p in pts])
    kk = 4 * math.pi / (3 * a_lat)
    corners = np.array([[kk * math.cos(math.radians(60 * i)), kk * math.sin(math.radians(60 * i))] for i in range(7)])
    a.plot(corners[:, 0], corners[:, 1], color=GRAY, lw=1.0)
    a.plot(folded[:, 0], folded[:, 1], "o", ms=3.0, mfc="white", mec=BLUE, mew=0.9)
    a.plot([0], [0], "o", ms=4, color=VERMILION)
    a.text(0.08, -0.22, "Γ", color=VERMILION)
    a.text(corners[0, 0] + 0.08, corners[0, 1] + 0.1, "K", va="bottom")
    m = (corners[0] + corners[1]) / 2
    a.text(m[0] + 0.08, m[1] + 0.05, "M")
    arrow(a, (0, 0), b1 * 0.98, color=GREEN, ms=7)
    arrow(a, (0, 0), b2 * 0.98, color=GREEN, ms=7)
    a.text(*(b1 * 0.75 + [0.12, -0.15]), "$\\mathbf{b}_1$", color=GREEN)
    a.text(*(b2 * 0.75 + [0.12, 0]), "$\\mathbf{b}_2$", color=GREEN)
    a.set_aspect("equal")
    a.set_xlim(-3.4, 3.4)
    a.set_ylim(-3.4, 3.4)
    a.set_xlabel("$k_x$ (Å$^{-1}$)")
    a.set_ylabel("$k_y$ (Å$^{-1}$)")
    panel_label(a, "(a)")
    g = np.array([m_ * b1 + k_ * b2 for m_ in range(-7, 8) for k_ in range(-7, 8)])
    gmax = 9.0
    inside = np.linalg.norm(g, axis=1) <= gmax
    b.plot(g[~inside, 0], g[~inside, 1], "o", ms=2.4, color=LIGHT)
    b.plot(g[inside, 0], g[inside, 1], "o", ms=3.0, mfc="white", mec=BLUE, mew=0.9)
    t = np.linspace(0, 2 * math.pi, 300)
    b.plot(gmax * np.cos(t), gmax * np.sin(t), color=VERMILION, lw=1.0)
    b.text(gmax * 0.72, gmax * 0.78, "$\\hbar^2|\\mathbf{k}+\\mathbf{G}|^2/2m = E_\\mathrm{cut}$", color=VERMILION, fontsize=7.5)
    b.set_aspect("equal")
    b.set_xlim(-14, 14)
    b.set_ylim(-14, 14)
    b.set_xlabel("$G_x$ (Å$^{-1}$)")
    b.set_ylabel("$G_y$ (Å$^{-1}$)")
    panel_label(b, "(b)")
    save(fig, "07_periodic_kspace")


def periodic_pseudo():
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.0, 2.6), gridspec_kw={"wspace": 0.35})
    r = np.linspace(1e-3, 4.0, 800)
    zeta, rc = 3.25, 1.3
    u_ae = r * (2 - zeta * r) * np.exp(-zeta * r / 2)
    u_ae /= np.sqrt(np.trapezoid(u_ae**2, r))
    # nodeless pseudo-function r(c0 + c2 r^2 + c4 r^4) inside rc, matched in value, slope and curvature
    i = np.searchsorted(r, rc)
    h = r[1] - r[0]
    val, d1, d2 = u_ae[i], (u_ae[i + 1] - u_ae[i - 1]) / (2 * h), (u_ae[i + 1] - 2 * u_ae[i] + u_ae[i - 1]) / h**2
    m = np.array([[rc, rc**3, rc**5], [1, 3 * rc**2, 5 * rc**4], [0, 6 * rc, 20 * rc**3]])
    c = np.linalg.solve(m, [val, d1, d2])
    u_ps = np.where(r < rc, c[0] * r + c[1] * r**3 + c[2] * r**5, u_ae)
    a.plot(r, u_ae, color=GRAY, lw=1.0, ls=(0, (3, 2)))
    a.plot(r, u_ps, color=BLUE)
    a.axvline(rc, color=LIGHT, lw=0.8, zorder=0)
    a.axhline(0, color=LIGHT, lw=0.8, zorder=0)
    a.text(rc + 0.06, a.get_ylim()[0] * 0.85 if a.get_ylim()[0] < 0 else -0.5, "$r_c$", color=GRAY)
    a.text(0.25, 0.92, "all-electron 2s\n(one node)", transform=a.transAxes, fontsize=7.5, color=GRAY, va="top")
    a.text(0.62, 0.55, "pseudo (nodeless)", transform=a.transAxes, fontsize=7.5, color=BLUE)
    a.set_xlabel("Radius (bohr)")
    a.set_ylabel("$rR(r)$ (bohr$^{-1/2}$)")
    panel_label(a, "(a)")
    from scipy.special import erf
    v_ae = -6.0 / r
    v_ps = -4.0 * erf(r / 0.45) / r
    b.plot(r, v_ae, color=GRAY, lw=1.0, ls=(0, (3, 2)))
    b.plot(r, v_ps, color=BLUE)
    b.axvline(rc, color=LIGHT, lw=0.8, zorder=0)
    b.set_ylim(-20, 1)
    b.text(0.55, -16.5, "−Z/r, Z = 6", color=GRAY, fontsize=7.5)
    b.text(1.6, -5.0, "smooth, Z$_v$ = 4", color=BLUE, fontsize=7.5)
    b.set_xlabel("Radius (bohr)")
    b.set_ylabel("Potential (hartree)")
    panel_label(b, "(b)")
    save(fig, "07_periodic_pseudo")


def periodic_decomposition():
    data = [r for r in rows(RESULTS / "periodic/energies.csv") if r["fine"] == "False"]
    ry_mev_atom = 13605.693 / 4
    by = {}
    for r in data:
        by.setdefault(r["method"], {})[float(r["d"])] = float(r["energy_Ry"])
    common = sorted(set(by["pbe"]) & set(by["d3bj"]))
    ref = max(common)
    d = np.array(common)
    pbe = np.array([(by["pbe"][x] - by["pbe"][ref]) * ry_mev_atom for x in common])
    tot = np.array([(by["d3bj"][x] - by["d3bj"][ref]) * ry_mev_atom for x in common])
    disp = tot - pbe
    fig, ax = plt.subplots()
    for y, color in ((pbe, BLUE), (disp, VERMILION), (tot, "#000000")):
        ax.plot(d, y, "o-", ms=4.2, mfc="white", mec=color, color=color, mew=1.1, lw=1.0)
    ax.axhline(0, color=LIGHT, lw=0.8, zorder=0)
    ax.text(3.25, 33, "PBE", color=BLUE, fontsize=7.5)
    ax.text(3.6, disp[np.searchsorted(d, 3.6)] - 9, "D3(BJ) term", color=VERMILION, fontsize=7.5)
    ax.text(3.3, tot[np.searchsorted(d, 3.3)] + 5, "PBE-D3(BJ)", color="#000000", fontsize=7.5)
    ax.set_xlabel("Interlayer spacing d (Å)")
    ax.set_ylabel(f"Energy vs d = {ref:.1f} Å (meV atom$^{{-1}}$)")
    save(fig, "07_periodic_decomposition")
    return {"d_ref": ref, "disp_at_335": float(disp[np.argmin(abs(d - 3.35))])}


# ---------------------------------------------------------------- Study 8: reaction paths
MB = [(-200, -1, 0, -10, 1, 0), (-100, -1, 0, -10, 0, 0.5), (-170, -6.5, 11, -6.5, -0.5, 1.5), (15, 0.7, 0.6, 0.7, -1, 1)]


def muller_brown(x, y):
    return sum(A * np.exp(a * (x - x0) ** 2 + b * (x - x0) * (y - y0) + c * (y - y0) ** 2) for A, a, b, c, x0, y0 in MB)


def mb_grad(x, y):
    gx = gy = 0.0
    for A, a, b, c, x0, y0 in MB:
        e = A * np.exp(a * (x - x0) ** 2 + b * (x - x0) * (y - y0) + c * (y - y0) ** 2)
        gx = gx + e * (2 * a * (x - x0) + b * (y - y0))
        gy = gy + e * (b * (x - x0) + 2 * c * (y - y0))
    return gx, gy


def string_method(a, b, n=21, steps=6000, dt=2e-4):
    """Zero-temperature string method: steepest descent, then equal-arc reparametrization."""
    s = np.linspace(0, 1, n)[:, None]
    path = a + s * (b - a) + np.sin(np.pi * s) * np.array([[0.25, 0.6]])
    for _ in range(steps):
        gx, gy = mb_grad(path[:, 0], path[:, 1])
        path[1:-1] -= dt * np.stack([gx, gy], axis=1)[1:-1]
        seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
        seg /= seg[-1]
        path = np.stack([np.interp(np.linspace(0, 1, n), seg, path[:, k]) for k in range(2)], axis=1)
    return path


def pathway_pes():
    x, y = np.meshgrid(np.linspace(-1.6, 1.15, 400), np.linspace(-0.45, 2.05, 400))
    v = muller_brown(x, y)
    vmin = v.min()
    fig, ax = plt.subplots(figsize=(3.4, 2.9))
    im = ax.contourf(x, y, np.clip(v - vmin, 0, 200), levels=np.linspace(0, 200, 21), cmap="magma")
    ax.contour(x, y, np.clip(v - vmin, 0, 200), levels=np.linspace(0, 200, 21), colors="white", linewidths=0.25, alpha=0.5)
    a, c, b = np.array([-0.558, 1.442]), np.array([-0.050, 0.467]), np.array([0.623, 0.028])
    path = string_method(a, b, n=25)
    energy = muller_brown(path[:, 0], path[:, 1])
    ax.plot(path[:, 0], path[:, 1], "-", color=SKY, lw=1.0)
    ax.plot(path[:, 0], path[:, 1], "o", ms=3.2, mfc="white", mec=SKY, mew=0.9)
    peaks = [k for k in range(1, len(path) - 1) if energy[k] > energy[k - 1] and energy[k] > energy[k + 1]]
    for k in peaks:
        ax.plot(*path[k], "x", color="white", ms=6, mew=1.4)
    for p, label, off in ((a, "A", (-0.17, 0.0)), (c, "I", (-0.12, -0.12)), (b, "B", (0.08, -0.05))):
        ax.plot(*p, "o", ms=4, color="white")
        ax.text(p[0] + off[0], p[1] + off[1], label, color="white", fontweight="bold")
    cb = fig.colorbar(im, ax=ax, pad=0.03, fraction=0.06, ticks=[0, 50, 100, 150, 200])
    cb.set_label("Energy above minimum (arb. units)")
    ax.set_xlabel("Coordinate 1 (arb. units)")
    ax.set_ylabel("Coordinate 2 (arb. units)")
    save(fig, "08_pathway_pes")
    return {"images": len(path), "peaks": len(peaks)}


def pathway_eyring():
    kb, h, r = 1.380649e-23, 6.62607015e-34, 1.987204e-3
    t = np.linspace(350, 1100, 400)
    fig, ax = plt.subplots()
    barriers = (25, 30, 35, 40, 45)
    for dg, color in zip(barriers, ordered(len(barriers))):
        half = math.log(2) / (kb * t / h * np.exp(-dg / (r * t)))
        ax.semilogy(t, half, color=color)
        j = np.argmin(abs(half - 1e5)) if half.max() > 1e5 else 0
        ax.text(t[j] + 8, half[j] * 1.5, f"{dg}", color=color, fontsize=7.5)
    for text, value in (("1 h", 3600.0), ("1 s", 1.0), ("1 ms", 1e-3)):
        ax.axhline(value, color=LIGHT, lw=0.7, zorder=0)
        ax.text(1095, value * 1.5, text, ha="right", fontsize=7.5, color=GRAY)
    ax.text(0.98, 0.97, "labels: ΔG$^{‡}$ (kcal mol$^{-1}$)", transform=ax.transAxes, fontsize=7.5, color=GRAY, ha="right", va="top")
    ax.set_ylim(1e-6, 1e8)
    ax.set_xlim(350, 1100)
    ax.set_xlabel("Temperature (K)")
    ax.set_ylabel("Half-life (s)")
    save(fig, "08_pathway_eyring")


# ---------------------------------------------------------------- Study 9: metadynamics
def free_energy_1d(hh):
    """Morse-like adsorption well, 20 kJ/mol deep at 3.7 A, flat beyond about 7 A."""
    return 20.0 * ((1 - np.exp(-1.6 * (hh - 3.7))) ** 2 - 1)


def metad_fes():
    rng = np.random.default_rng(20261211)
    grid = np.linspace(2.8, 12.0, 461)
    dgrid = grid[1] - grid[0]
    force_true = -np.gradient(free_energy_1d(grid), dgrid)
    bias = np.zeros_like(grid)
    w0, sigma, gamma, stride = 0.5, 0.2, 10.0, 500
    diff, dt, steps = 1.0, 2e-3, 600_000      # A^2/ps, ps, steps -> 1.2 ns
    h, kt = 3.7, KT_300_KJ
    traj_t, traj_h, snapshots = [], [], {}
    keep = {150_000: None, 300_000: None, 600_000: None}
    for step in range(1, steps + 1):
        idx = min(max(int((h - grid[0]) / dgrid), 0), len(grid) - 2)
        f = force_true[idx] - (bias[idx + 1] - bias[idx]) / dgrid
        h += diff / kt * f * dt + math.sqrt(2 * diff * dt) * rng.normal()
        if h < grid[0]:
            h = 2 * grid[0] - h
        if h > grid[-1]:
            h = 2 * grid[-1] - h
        if step % stride == 0:
            height = w0 * math.exp(-bias[idx] / (kt * (gamma - 1)))
            bias += height * np.exp(-((grid - h) ** 2) / (2 * sigma**2))
            traj_t.append(step * dt / 1000)
            traj_h.append(h)
        if step in keep:
            snapshots[step] = bias.copy()
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.0, 2.6), gridspec_kw={"wspace": 0.35})
    a.plot(traj_t, traj_h, color=BLUE, lw=0.5)
    a.set_xlabel("Time (ns)")
    a.set_ylabel("Height (Å)")
    panel_label(a, "(a)")
    true = free_energy_1d(grid)
    b.plot(grid, true - true.min(), color="#000000", lw=1.0, ls=(0, (3, 2)))
    for k, ((step, bias_s), color) in enumerate(zip(sorted(snapshots.items()), ordered(len(snapshots)))):
        est = -gamma / (gamma - 1) * bias_s
        est -= est[(grid > 3.4) & (grid < 4.2)].min()
        b.plot(grid, est, color=color)
        b.text(0.97, 0.36 - 0.1 * k, f"after {step * dt / 1000:.1f} ns", transform=b.transAxes, color=color, ha="right", fontsize=7.5)
    b.text(0.97, 0.46, "true F(h), dashed", transform=b.transAxes, ha="right", fontsize=7.5)
    b.set_ylim(-2, 32)
    b.set_xlabel("Height (Å)")
    b.set_ylabel("Free energy (kJ mol$^{-1}$)")
    panel_label(b, "(b)")
    save(fig, "09_metad_fes")


def metad_hidden():
    hh, tilt = np.meshgrid(np.linspace(3.0, 9.0, 300), np.linspace(0, 90, 300))
    kt = KT_300_KJ
    well = 20.0 * ((1 - np.exp(-1.6 * (hh - 3.7))) ** 2 - 1)
    basins = -6.0 * np.exp(-((tilt - 10) / 12) ** 2) - 6.0 * np.exp(-((tilt - 75) / 12) ** 2)
    contact = np.exp(-((hh - 3.7) / 1.0) ** 2)
    f = well + contact * (basins + 10.0)          # two tilted adsorbed basins, only near contact
    f -= f.min()
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(7.0, 2.4), gridspec_kw={"wspace": 0.75, "width_ratios": [1.25, 1, 1]})
    im = a.pcolormesh(hh, tilt, np.clip(f, 0, 40), cmap="magma", shading="auto", rasterized=True)
    cb = fig.colorbar(im, ax=a, pad=0.03, fraction=0.07)
    cb.ax.set_title("F (kJ mol$^{-1}$)", fontsize=7.5, pad=5)
    a.set_xlabel("Height (Å)")
    a.set_ylabel("Tilt (°)")
    panel_label(a, "(a)")
    fh = -kt * np.log(np.exp(-f / kt).mean(axis=0))
    b.plot(hh[0], fh - fh.min(), color=GRAY)
    b.set_ylim(-1, 25)
    b.set_xlabel("Height (Å)")
    b.set_ylabel("F(h) (kJ mol$^{-1}$)")
    b.text(0.35, 0.85, "one well", transform=b.transAxes, fontsize=7.5, color=GRAY)
    panel_label(b, "(b)")
    bound = hh[0] < 4.5
    ft = -kt * np.log(np.exp(-f[:, bound] / kt).mean(axis=1))
    c.plot(tilt[:, 0], ft - ft.min(), color=BLUE)
    c.set_xlabel("Tilt (°), adsorbed")
    c.set_ylabel("F(tilt) (kJ mol$^{-1}$)")
    c.set_ylim(-0.3, 8)
    c.text(0.5, 0.97, "barrier hidden in F(h)", transform=c.transAxes, ha="center", va="top", fontsize=7.5, color=BLUE)
    panel_label(c, "(c)")
    save(fig, "09_metad_hidden")


# ---------------------------------------------------------------- Study 10: stacking search
A_LAT = 2.46
A1, A2 = np.array([A_LAT, 0.0]), np.array([A_LAT / 2, A_LAT * math.sqrt(3) / 2])


VIEW = (0.0, 6.2, 0.0, 5.0)


def honeycomb(ax, shift, color, n=5, lw=1.0, dot=7, z=3):
    pts = np.array([(i + f) * A1 + (j + f) * A2 + shift for i in range(-n, n + 1) for j in range(-n, n + 1) for f in (0, 1 / 3)])
    box = (VIEW[0] - 0.3, VIEW[1] + 0.3, VIEW[2] - 0.3, VIEW[3] + 0.3)
    keep = pts[(pts[:, 0] > box[0]) & (pts[:, 0] < box[1]) & (pts[:, 1] > box[2]) & (pts[:, 1] < box[3])]
    for i in range(len(keep)):
        for j in range(i + 1, len(keep)):
            if abs(np.linalg.norm(keep[i] - keep[j]) - A_LAT / math.sqrt(3)) < 0.05:
                ax.plot(*zip(keep[i], keep[j]), color=color, lw=lw, zorder=z)
    ax.scatter(keep[:, 0], keep[:, 1], s=dot, color=color, zorder=z + 1, linewidths=0)


def stacking_registries():
    fig, axes = plt.subplots(1, 3, figsize=(7.0, 2.4))
    for ax, (name, frac) in zip(axes, (("AA", 0.0), ("AB (Bernal)", 1 / 3), ("SP (saddle)", 1 / 2))):
        honeycomb(ax, np.zeros(2), "#9e9e9e", lw=1.4)
        honeycomb(ax, frac * (A1 + A2), BLUE, lw=0.9, z=5)
        ax.set(xlim=VIEW[:2], ylim=VIEW[2:], aspect="equal")
        ax.axis("off")
        ax.text(3.1, 5.25, name, ha="center", fontsize=8.5)
    axes[0].text(3.1, -0.35, "layers eclipsed", ha="center", va="top", color=GRAY, fontsize=7.5)
    axes[1].text(3.1, -0.35, "lower layer gray, upper blue", ha="center", va="top", color=GRAY, fontsize=7.5)
    save(fig, "10_stacking_registries")


def registry_energy(s, delta=10.0):
    """One-harmonic registry energy (meV/atom above AB): AA = delta, SP = delta/9."""
    g = 4 * math.pi / (math.sqrt(3) * A_LAT)
    bs = [g * np.array([math.cos(math.radians(30 + 120 * k)), math.sin(math.radians(30 + 120 * k))]) for k in range(3)]
    f = sum(np.cos(s[..., 0] * b[0] + s[..., 1] * b[1]) for b in bs)
    return delta * (f + 1.5) / 4.5, bs, g


def stacking_landscape():
    xs, ys = np.meshgrid(np.linspace(-0.6, 4.4, 300), np.linspace(-0.5, 3.4, 260))
    e, bs, g = registry_energy(np.stack([xs, ys], axis=-1))
    fig, ax = plt.subplots(figsize=(3.4, 2.8))
    im = ax.contourf(xs, ys, e, levels=np.linspace(0, 10, 21), cmap="magma")
    cb = fig.colorbar(im, ax=ax, pad=0.03, fraction=0.06, ticks=[0, 2, 4, 6, 8, 10])
    cb.set_label("E − E$_{AB}$ (meV atom$^{-1}$)")
    rng = np.random.default_rng(10)
    starts = rng.uniform([0, 0], [1, 1], (18, 2)) @ np.array([A1, A2])
    for s in starts:
        p, path = s.copy(), [s.copy()]
        for _ in range(400):
            grad = -10.0 / 4.5 * sum(np.sin(p @ b) * b for b in bs)
            p -= 0.004 * grad
            path.append(p.copy())
        path = np.array(path)
        ax.plot(path[:, 0], path[:, 1], color=SKY, lw=0.7)
        ax.plot(*path[0], "o", ms=2.8, mfc="white", mec=SKY, mew=0.8)
        ax.plot(*path[-1], "o", ms=3.2, color=SKY)
    for label, frac in (("AA", 0.0), ("AB", 1 / 3), ("BA", 2 / 3), ("SP", 1 / 2)):
        p = frac * (A1 + A2)
        ax.text(p[0] + 0.08, p[1] + 0.08, label, color="black" if label == "AA" else "white", fontsize=7.5, fontweight="bold")
    cell = np.array([[0, 0], A1, A1 + A2, A2, [0, 0]])
    ax.plot(cell[:, 0], cell[:, 1], color="white", lw=0.8, ls=(0, (3, 2)))
    ax.set_aspect("equal")
    ax.set_xlabel("Lateral shift x (Å)")
    ax.set_ylabel("Lateral shift y (Å)")
    save(fig, "10_stacking_landscape")


# ---------------------------------------------------------------- Study 11: validation
def validation_split():
    fig, ax = schematic_axes(xlim=(0, 10.5), ylim=(0, 4.2), figsize=(7.0, 2.0))
    boxes = [(0.1, "0° DFT curve\n(training)", BLUE), (2.75, "fit two\nparameters", GRAY),
             (5.4, "predict 50°\n(held out)", VERMILION), (8.05, "residuals\nand MAE", GREEN)]
    for x, text, color in boxes:
        ax.add_patch(FancyBboxPatch((x, 1.4), 2.25, 1.4, boxstyle="round,pad=0.08", facecolor="white", edgecolor=color, lw=1.2))
        ax.text(x + 1.125, 2.1, text, ha="center", va="center", fontsize=7.5, color=color)
    for x in (2.43, 5.08, 7.73):
        arrow(ax, (x, 2.1), (x + 0.3, 2.1), color=GRAY, ms=7)
    ax.text(5.25, 0.65, "no tuning after the held-out result is seen", ha="center", fontsize=7.5, color=GRAY, style="italic")
    save(fig, "11_validation_split")


def validation_overfit():
    rng = np.random.default_rng(1234)
    true = lambda x: 12 * ((1 - np.exp(-1.7 * (x - 3.0))) ** 2 - 1)
    x_train = np.array([2.6, 2.8, 3.2, 3.7, 4.4, 5.5])
    y_train = true(x_train) + rng.normal(0, 0.6, len(x_train))
    x_test = np.linspace(2.6, 5.5, 200)
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.0, 2.6), gridspec_kw={"wspace": 0.35})
    a.plot(x_test, true(x_test), color="#000000", lw=1.0, ls=(0, (3, 2)))
    degrees = range(1, 6)
    train_err, test_err = [], []
    for deg in degrees:
        coef = np.polyfit(x_train, y_train, deg)
        train_err.append(np.sqrt(np.mean((np.polyval(coef, x_train) - y_train) ** 2)))
        test_err.append(np.sqrt(np.mean((np.polyval(coef, x_test) - true(x_test)) ** 2)))
        if deg in (2, 5):
            color = BLUE if deg == 2 else VERMILION
            a.plot(x_test, np.polyval(coef, x_test), color=color)
            a.text(5.45, np.polyval(coef, 5.45) + (1.3 if deg == 5 else -2.2), f"degree {deg}", color=color, ha="right", fontsize=7.5)
    a.plot(x_train, y_train, "o", ms=4.5, mfc="white", mec="#000000", mew=1.1)
    a.set_ylim(-16, 10)
    a.set_xlabel("Separation (Å)")
    a.set_ylabel("Energy (kJ mol$^{-1}$)")
    panel_label(a, "(a)")
    b.plot(list(degrees), train_err, "o-", ms=4.5, mfc="white", mec=BLUE, color=BLUE, mew=1.1)
    b.plot(list(degrees), test_err, "o-", ms=4.5, mfc="white", mec=VERMILION, color=VERMILION, mew=1.1)
    b.set_ylim(0, max(test_err) * 1.25)
    b.text(4.95, 1.25, "training points", color=BLUE, fontsize=7.5, ha="right")
    b.text(4.9, test_err[-1] * 1.07, "held-out curve", color=VERMILION, fontsize=7.5, ha="right", va="bottom")
    b.set_xticks(list(degrees))
    b.set_xlabel("Polynomial degree")
    b.set_ylabel("RMS error (kJ mol$^{-1}$)")
    panel_label(b, "(b)")
    save(fig, "11_validation_overfit")


def validation_data():
    data = [r for r in rows(RESULTS / "fragment/dft.csv") if r["ring"] == "benzene" and r["basis"] == "svp"]
    fig, ax = plt.subplots()
    for tilt, color, label in (("0", BLUE, "0°: fit"), ("50", VERMILION, "50°: held out")):
        sel = sorted((r for r in data if r["tilt_deg"] == tilt), key=lambda r: float(r["gap_A"]))
        x = [float(r["gap_A"]) for r in sel]
        y = [float(r["interaction_kJ_mol"]) for r in sel]
        ax.plot(x, y, "o-", ms=4.5, mfc="white", mec=color, color=color, mew=1.1, lw=1.0)
        ax.text(5.45, y[-1] + (1.4 if tilt == "0" else -2.6), label, color=color, ha="right", fontsize=7.5)
    ax.axhline(0, color=LIGHT, lw=0.8, zorder=0)
    ax.set_ylim(-15, 10)
    ax.set_xlim(2.3, 5.65)
    ax.set_xlabel("Lowest siloxane atom above ring plane (Å)")
    ax.set_ylabel("Interaction energy (kJ mol$^{-1}$)")
    save(fig, "11_validation_data")


# ---------------------------------------------------------------- Study 12: continuum heat transfer
KAPPA_M, RHOC_M, RHOC_P = 0.16, 1.42e6, 1.4e6     # PDMS W/m/K and J/m^3/K; carbon J/m^3/K


def sphere_cooling(radius, g, t_end=1e-3, n=400, steps=1500):
    """Isothermal sphere (radius m) cooling through interface conductance g (W/m^2/K) into infinite PDMS.
    Finite volumes on log-spaced shells to 300 R, backward Euler on log-spaced times. Returns t, Tp/Tp0."""
    faces = radius * np.logspace(0, math.log10(300), n + 1)
    centres = 0.5 * (faces[1:] + faces[:-1])
    vol = 4 / 3 * math.pi * (faces[1:] ** 3 - faces[:-1] ** 3)
    cap = np.r_[RHOC_P * 4 / 3 * math.pi * radius**3, RHOC_M * vol]
    k_faces = KAPPA_M * 4 * math.pi * faces[1:-1] ** 2 / np.diff(centres)
    k0 = 1 / (1 / (g * 4 * math.pi * radius**2) + (centres[0] - radius) / (KAPPA_M * 4 * math.pi * radius**2))
    k_out = KAPPA_M * 4 * math.pi * faces[-1] ** 2 / (faces[-1] - centres[-1])
    links = np.r_[k0, k_faces]                       # between node i and i+1, node 0 = particle
    temp = np.zeros(n + 1)
    temp[0] = 1.0
    times = np.r_[0, np.logspace(math.log10(radius**2 / (KAPPA_M / RHOC_M) * 1e-4), math.log10(t_end), steps)]
    out = [1.0]
    for k in range(1, len(times)):
        dt = times[k] - times[k - 1]
        diag = cap / dt + np.r_[links, 0] + np.r_[0, links]
        diag[-1] += k_out
        ab = np.zeros((3, n + 1))
        ab[0, 1:] = -links
        ab[1] = diag
        ab[2, :-1] = -links
        temp = solve_banded((1, 1), ab, cap / dt * temp)
        out.append(temp[0])
    return times, np.array(out)


def half_time(t, y):
    k = np.argmax(y <= 0.5)
    return float(np.exp(np.interp(0.5, [y[k], y[k - 1]], [np.log(t[k]), np.log(t[k - 1])])))


def continuum_sphere():
    fig = plt.figure(figsize=(7.0, 2.6))
    ax = fig.add_axes([0.0, 0.05, 0.42, 0.9])
    ax.set(xlim=(-3.2, 3.2), ylim=(-2.6, 2.6), aspect="equal")
    ax.axis("off")
    for k, radius in enumerate(np.linspace(2.5, 1.15, 8)):
        ax.add_patch(Circle((0, 0), radius, facecolor=plt.get_cmap("Oranges")(0.08 + 0.05 * k), edgecolor="none"))
    ax.add_patch(Circle((0, 0), 1.0, facecolor=VERMILION, edgecolor="white", lw=2.5))
    ax.text(0, 0, "carbon\n$T_p$", ha="center", va="center", color="white", fontsize=8)
    ax.text(0, 1.18, "interface G", ha="center", fontsize=7.5, color=GRAY)
    ax.text(1.75, -2.2, "PDMS: κ, α", fontsize=7.5, color=GRAY)
    for ang in range(0, 360, 45):
        d = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))])
        arrow(ax, 1.15 * d, 1.85 * d, color=VERMILION, lw=0.8, ms=6)
    ax.text(-3.1, 2.3, "(a)", fontweight="bold")
    b = fig.add_axes([0.55, 0.2, 0.42, 0.72])
    radius, g = 30e-9, 20e6
    r = np.linspace(0, 6, 600) * radius
    ts_minus = radius * g / (KAPPA_M + radius * g)   # steady state: surface rise as a fraction of Tp
    profile = np.where(r < radius, 1.0, ts_minus * radius / np.maximum(r, radius))
    b.plot(r / radius, profile, color=VERMILION)
    b.annotate("", xy=(1.08, ts_minus), xytext=(1.08, 1.0), arrowprops=dict(arrowstyle="<|-|>", color=GRAY, lw=0.8, mutation_scale=6))
    b.text(1.25, (1 + ts_minus) / 2, "interface jump", fontsize=7.5, va="center", color=GRAY)
    b.text(3.0, 0.45, "falls as R/r in the matrix", fontsize=7.5, color=GRAY)
    b.set_xlim(0, 6)
    b.set_ylim(0, 1.08)
    b.set_xlabel("Radius r / R")
    b.set_ylabel("Steady temperature rise / $T_p$")
    panel_label(b, "(b)")
    save(fig, "12_continuum_sphere")
    return {"fraction_at_surface_R30nm_G20": ts_minus}


def continuum_cooling():
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.0, 2.6), gridspec_kw={"wspace": 0.35})
    radii = (10e-9, 30e-9, 100e-9)
    g = 20e6
    for radius, color in zip(radii, ordered(len(radii))):
        t, y = sphere_cooling(radius, g)
        a.semilogx(t[1:] * 1e9, y[1:], color=color)
        tau_g = RHOC_P * radius / (3 * g)
        a.semilogx(t[1:] * 1e9, np.exp(-t[1:] / tau_g), color=color, lw=0.8, ls=(0, (3, 2)))
        k = np.argmin(abs(y - 0.5))
        ypos = {10e-9: 0.80, 30e-9: 0.66, 100e-9: 0.52}[radius]
        a.text(t[np.argmin(abs(y - ypos))] * 1e9 * 1.6, ypos, f"{radius * 1e9:.0f} nm", color=color, fontsize=7.5, va="center")
    a.set_xlim(1e-3, 1e4)
    a.set_ylim(0, 1.02)
    a.set_xlabel("Time (ns)")
    a.set_ylabel("$T_p(t)/T_p(0)$")
    a.text(0.98, 0.97, "dashed: interface only", transform=a.transAxes, fontsize=7.5, color=GRAY, ha="right", va="top")
    panel_label(a, "(a)")
    rs = np.logspace(math.log10(2e-9), math.log10(1e-6), 10)
    for gval, color in zip((10e6, 50e6), (BLUE, GREEN)):
        th = [half_time(*sphere_cooling(rv, gval)) for rv in rs]
        b.loglog(rs * 1e9, np.array(th) * 1e9, "o", ms=4.2, mfc="white", mec=color, mew=1.1)
        b.loglog(rs * 1e9, math.log(2) * RHOC_P * rs / (3 * gval) * 1e9, color=color, lw=0.8, ls=(0, (3, 2)))
        b.text(*((2.1, 3.0) if gval == 10e6 else (40, 0.012)), f"G = {gval / 1e6:.0f} MW m$^{{-2}}$ K$^{{-1}}$", color=color, fontsize=7.5)
    th_perfect = [half_time(*sphere_cooling(rv, 1e13)) for rv in rs]
    b.loglog(rs * 1e9, np.array(th_perfect) * 1e9, color=GRAY, lw=1.0)
    b.text(200, 200, "perfect contact", color=GRAY, fontsize=7.5, ha="right")
    b.set_xlabel("Particle radius R (nm)")
    b.set_ylabel("Half-cooling time (ns)")
    panel_label(b, "(b)")
    save(fig, "12_continuum_cooling")
    crossover = {f"{gval / 1e6:.0f}": KAPPA_M / gval * 1e9 for gval in (10e6, 20e6, 50e6)}
    return {"Bi=1 radius nm (kappa/G)": crossover}


DRAW = [periodic_kspace, periodic_pseudo, periodic_decomposition, pathway_pes, pathway_eyring, metad_fes, metad_hidden,
        stacking_registries, stacking_landscape, validation_split, validation_overfit, validation_data,
        continuum_sphere, continuum_cooling]

if __name__ == "__main__":
    chosen = [f for f in DRAW if f.__name__ in sys.argv[1:]] or DRAW
    for draw in chosen:
        info = draw()
        if info:
            print(f"  {draw.__name__}: {info}")
