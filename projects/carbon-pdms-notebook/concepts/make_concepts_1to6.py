"""Concept images and supporting plots for Studies 1-6.

    python make_concepts_1to6.py [name ...]     (no names: draw all)

Data-based panels read the CSV files in ../results/<study>/. Model-based panels evaluate the
model equations stated in each function. Outputs are PNG files beside this script.
"""
import csv
import math
import sys

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
from matplotlib.patches import Arc, Circle, FancyBboxPatch, Polygon, Rectangle

from figstyle import (BLUE, GRAY, GREEN, LIGHT, ORANGE, PINK, RESULTS, SKY, VERMILION, arrow, atom, bond,
                      ordered, panel_label, save, schematic_axes)

KB_EV = 8.617333262e-5


def rows(path):
    with open(path, newline="") as handle:
        return list(csv.DictReader(handle))


# ---------------------------------------------------------------- Study 1: Metropolis contact
Z_MIN, HALF, CONTACT, DEPTH = 3.7, 1.55, 4.5, 0.050


def site_energy(z, depth=DEPTH):
    r = Z_MIN / z
    return depth * ((2 / 3) * r**10 - (5 / 3) * r**4)


def fragment_energy(h, u, depth=DEPTH):
    return site_energy(h + HALF * u, depth) + site_energy(h - HALF * u, depth)


def contact_model():
    fig, ax = schematic_axes(xlim=(0, 10.5), ylim=(-0.9, 8.2), figsize=(3.8, 3.2))
    ax.add_patch(Rectangle((0.2, -0.6), 9.6, 0.6, facecolor=LIGHT, edgecolor="none"))
    for x in np.arange(0.5, 9.8, 0.62):
        ax.add_patch(Circle((x, -0.3), 0.15, facecolor="#7f7f7f", edgecolor="none"))
    ax.text(9.9, -0.3, "sheet", va="center", ha="left", fontsize=8, color=GRAY)
    ax.axhspan(0, CONTACT, xmin=0.02, xmax=0.93, color=SKY, alpha=0.14, lw=0)
    ax.axhline(Z_MIN, xmin=0.02, xmax=0.93, color=GRAY, lw=0.7, ls=(0, (3, 2)))
    ax.text(9.7, Z_MIN - 0.12, "site minimum, 3.7 Å", fontsize=7.5, color=GRAY, ha="right", va="top")
    ax.text(9.7, 0.35, "contact region: both sites below 4.5 Å", fontsize=7.5, color=BLUE, ha="right")
    centre, theta = np.array([3.9, 6.4]), math.radians(38)
    for shift, alpha in ((np.array([1.9, -0.7]), 0.30), (np.zeros(2), 1.0)):
        c = centre + shift
        tilt = theta - (math.radians(22) if shift.any() else 0.0)  # the trial copy is also rotated
        direction = np.array([math.sin(tilt), math.cos(tilt)])
        ends = [c - HALF * direction, c + HALF * direction]
        ax.plot(*zip(*ends), color=BLUE, lw=2.0, alpha=alpha, zorder=4)
        for e in ends:
            ax.add_patch(Circle(e, 0.32, facecolor=BLUE, edgecolor="white", lw=0.8, alpha=alpha, zorder=5))
    arrow(ax, centre + [0.55, 0.05], centre + [1.45, -0.45], color=VERMILION, lw=1.0)
    ax.text(6.55, 7.7, "trial move: accept with\nprobability min(1, e$^{-\\Delta U/k_BT}$)",
            fontsize=7.2, color=VERMILION, va="top")
    arrow(ax, (1.2, 0), (1.2, centre[1]), color=GRAY, both=True, ms=6)
    ax.plot([1.2, centre[0]], [centre[1], centre[1]], color=GRAY, lw=0.6, ls=":")
    ax.text(1.0, centre[1] / 2, "h", ha="right", va="center", fontsize=9, style="italic")
    ax.plot([centre[0], centre[0]], [centre[1], centre[1] + 1.9], color=GRAY, lw=0.7, ls=(0, (2, 2)))
    ax.add_patch(Arc(centre, 2.4, 2.4, theta1=90 - 38, theta2=90, color=GRAY, lw=0.8))
    ax.text(centre[0] + 0.32, centre[1] + 1.38, "θ", fontsize=9)
    save(fig, "01_contact_model")


def contact_landscape():
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.0, 2.6), gridspec_kw={"wspace": 0.62, "width_ratios": [1.05, 1]})
    u = np.linspace(-1, 1, 401)
    h = np.linspace(2.6, 9.0, 400)
    U, H = np.meshgrid(u, h)
    energy = fragment_energy(H, U) * 1000
    norm = TwoSlopeNorm(vcenter=0, vmin=-100, vmax=100)
    im = a.pcolormesh(U, H, np.clip(energy, -100, 100), cmap="RdBu_r", norm=norm, shading="auto", rasterized=True)
    boundary = CONTACT - HALF * np.abs(u)
    a.plot(u, boundary, color="black", lw=0.8)
    a.text(0, 3.95, "contact", ha="center", fontsize=8, color="white")
    cb = fig.colorbar(im, ax=a, pad=0.03, fraction=0.06)
    cb.set_label("U (meV)")
    a.set_xlabel("Orientation, cos θ")
    a.set_ylabel("Center height h (Å)")
    panel_label(a, "(a)")
    hh = np.linspace(2.0, 12.0, 1500)
    uu = np.linspace(-1, 1, 801)
    for (t, color) in zip((300, 350), ordered(2)):
        w = np.exp(-fragment_energy(hh[:, None], uu[None, :]) / (KB_EV * t)).mean(axis=1)
        p = w / np.trapezoid(w, hh)
        b.plot(hh, p, color=color)
        b.text(*((4.45, 0.40) if t == 300 else (5.5, 0.24)), f"{t} K", color=color, fontsize=8)
    b.axhline(1 / 10, color=GRAY, lw=0.8, ls=(0, (3, 2)))
    b.text(11.9, 0.1 + 0.03, "no attraction", ha="right", fontsize=7.5, color=GRAY)
    b.axvspan(2.0, CONTACT, color=SKY, alpha=0.15, lw=0)
    b.set_xlim(2, 12)
    b.set_ylim(bottom=0)
    b.set_xlabel("Center height h (Å)")
    b.set_ylabel("Probability density (Å$^{-1}$)")
    panel_label(b, "(b)")
    save(fig, "01_contact_landscape")


def contact_metropolis():
    fig, ax = plt.subplots()
    du = np.linspace(-40, 160, 500)
    for t, color in zip((300, 350), ordered(2)):
        kt = KB_EV * t * 1000
        ax.plot(du, np.minimum(1, np.exp(-du / kt)), color=color)
        ax.plot([kt], [math.exp(-1)], "o", ms=4.5, mfc="white", mec=color, mew=1.1)
        ax.text(*((kt + 8, math.exp(-1) + 0.07) if t == 350 else (kt - 6, math.exp(-1) - 0.09)), f"{t} K: $k_BT$ = {kt:.1f} meV",
                color=color, fontsize=7.5, ha="left" if t == 350 else "right")
    ax.axvline(0, color=LIGHT, lw=0.8, zorder=0)
    ax.text(-36, 0.62, "downhill:\nalways\naccepted", fontsize=7.5, color=GRAY)
    ax.set_xlabel("Energy change of a trial move, ΔU (meV)")
    ax.set_ylabel("Acceptance probability")
    ax.set_ylim(0, 1.08)
    save(fig, "01_contact_metropolis")


# ---------------------------------------------------------------- Study 2: periodic structures
A_LAT, D_LAYER = 2.46, 3.35
A1, A2 = np.array([A_LAT, 0.0]), np.array([A_LAT / 2, A_LAT * math.sqrt(3) / 2])


def layer_sites(basis, n=4):
    pts = []
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            for f in basis:
                pts.append((i + f[0]) * A1 + (j + f[1]) * A2)
    return np.array(pts)


def draw_honeycomb(ax, sites, color, lw=1.1, dot=0.09, box=None, alpha=1.0, z=3):
    keep = sites if box is None else sites[(sites[:, 0] > box[0]) & (sites[:, 0] < box[1]) & (sites[:, 1] > box[2]) & (sites[:, 1] < box[3])]
    for i in range(len(keep)):
        for j in range(i + 1, len(keep)):
            if abs(np.linalg.norm(keep[i] - keep[j]) - A_LAT / math.sqrt(3)) < 0.05:
                ax.plot(*zip(keep[i], keep[j]), color=color, lw=lw, alpha=alpha, zorder=z)
    ax.scatter(keep[:, 0], keep[:, 1], s=dot * 100, color=color, alpha=alpha, zorder=z + 1, linewidths=0)


def geometry_cell():
    fig = plt.figure(figsize=(7.0, 2.7))
    top = fig.add_axes([0.0, 0.0, 0.5, 0.92])
    side = fig.add_axes([0.55, 0.0, 0.45, 0.92])
    box = (-1.0, 8.6, -0.6, 6.6)
    for ax in (top, side):
        ax.axis("off")
        ax.set_aspect("equal")
    top.set(xlim=box[:2], ylim=box[2:])
    draw_honeycomb(top, layer_sites([(0, 0), (1 / 3, 1 / 3)]), "#9e9e9e", box=box)
    draw_honeycomb(top, layer_sites([(1 / 3, 1 / 3), (2 / 3, 2 / 3)]), BLUE, lw=0.9, box=box, z=4)
    origin = 1 * A1 + 1 * A2
    cell = np.array([origin, origin + A1, origin + A1 + A2, origin + A2, origin])
    top.plot(cell[:, 0], cell[:, 1], color=VERMILION, lw=1.3, zorder=6)
    arrow(top, origin, origin + A1, color=VERMILION, ms=7)
    arrow(top, origin, origin + A2, color=VERMILION, ms=7)
    top.text(*(origin + A1 / 2 - [0, 0.45]), "$\\mathbf{a}_1$", color=VERMILION, ha="center")
    top.text(*(origin + A2 / 2 - [0.45, 0]), "$\\mathbf{a}_2$", color=VERMILION, ha="center")
    top.set_ylim(box[2] - 0.9, box[3])
    top.text(box[0] + 0.1, box[2] - 0.55, "layer A", color="#7f7f7f", fontsize=8, va="center")
    top.text(box[0] + 1.6, box[2] - 0.55, "layer B", color=BLUE, fontsize=8, va="center")
    top.text(-0.9, 6.85, "(a)", fontweight="bold")
    side.set(xlim=(-0.5, 9.5), ylim=(-0.8, 8.2))
    xs = np.arange(0, 9.0, A_LAT / math.sqrt(3))
    for k, (z, color) in enumerate(((0, "#9e9e9e"), (D_LAYER, BLUE), (2 * D_LAYER, "#9e9e9e"))):
        side.plot([xs[0] - 0.2, xs[-1] + 0.2], [z, z], color=color, lw=1.0, zorder=2)
        offs = 0 if k != 1 else A_LAT / (2 * math.sqrt(3))
        pts = xs + offs
        pts = pts[pts <= xs[-1] + 0.2]
        side.scatter(pts, np.full_like(pts, z), s=14, color=color, zorder=3)
    side.add_patch(Rectangle((2.0, -0.35), A_LAT * 1.5, 2 * D_LAYER + 0.0, fill=False, edgecolor=VERMILION, lw=1.2, ls=(0, (4, 2))))
    arrow(side, (8.9, 0), (8.9, D_LAYER), color=GRAY, both=True, ms=6)
    side.text(9.1, D_LAYER / 2, "d", va="center", style="italic")
    arrow(side, (1.4, -0.35), (1.4, 2 * D_LAYER - 0.35), color=VERMILION, both=True, ms=6)
    side.text(1.2, D_LAYER + 1.4, "c = 2d", color=VERMILION, ha="right", va="center")
    side.text(-0.4, 8.1, "(b)", fontweight="bold")
    side.text(4.5, 7.55, "A–B–A stacking along c", ha="center", fontsize=8, color=GRAY)
    save(fig, "02_geometry_cell")


def geometry_fractional():
    fig, ax = schematic_axes(xlim=(-4.0, 7.9), ylim=(-2.4, 7.2), figsize=(3.8, 3.1))
    a1, a2 = np.array([2.6, 0.0]), np.array([1.3, 2.25])
    for i in range(-1, 2):
        for j in range(-1, 2):
            o = i * a1 + j * a2
            poly = np.array([o, o + a1, o + a1 + a2, o + a2, o])
            central = (i, j) == (0, 0)
            ax.plot(poly[:, 0], poly[:, 1], color=VERMILION if central else LIGHT, lw=1.3 if central else 0.8, zorder=2 if central else 1)
            for f, color in (((1 / 3, 1 / 3), GRAY), ((2 / 3, 2 / 3), BLUE)):
                p = o + f[0] * a1 + f[1] * a2
                ax.add_patch(Circle(p, 0.13, facecolor=color, alpha=1.0 if central else 0.28, edgecolor="none", zorder=3))
    p = (2 / 3) * a1 + (2 / 3) * a2
    arrow(ax, (0, 0), (2 / 3) * a1, color=GREEN, lw=1.0, ms=7)
    arrow(ax, (2 / 3) * a1, p, color=GREEN, lw=1.0, ms=7)
    ax.text(*((1 / 3) * a1 + [0, -0.38]), "$x_1\\mathbf{a}_1$", color=GREEN, ha="center", fontsize=8)
    ax.text(*((2 / 3) * a1 + (1 / 3) * a2 + [0.5, 0.42]), "$x_2\\mathbf{a}_2$", color=GREEN, fontsize=8)
    ax.text(-3.9, 7.1, "fractional (x$_1$, x$_2$) = (2/3, 2/3)\nCartesian r = x$_1$a$_1$ + x$_2$a$_2$\nimages: r + n$_1$a$_1$ + n$_2$a$_2$",
            fontsize=7.5, va="top", color=GRAY)
    save(fig, "02_geometry_fractional")


def geometry_neighbors():
    a3 = 2 * D_LAYER
    cell = np.array([[A_LAT, 0, 0], [A_LAT / 2, A_LAT * math.sqrt(3) / 2, 0], [0, 0, a3]])
    frac = np.array([[0, 0, 0], [1 / 3, 1 / 3, 0], [1 / 3, 1 / 3, 0.5], [2 / 3, 2 / 3, 0.5]])
    cart = frac @ cell
    shells = {"in-plane": {}, "interlayer": {}}
    for k, ri in enumerate(cart):
        for n1 in range(-4, 5):
            for n2 in range(-4, 5):
                for n3 in range(-1, 2):
                    for rj in cart:
                        d = rj + n1 * cell[0] + n2 * cell[1] + n3 * cell[2] - ri
                        r = np.linalg.norm(d)
                        if 0.1 < r < 4.6:
                            kind = "in-plane" if abs(d[2]) < 1e-6 else "interlayer"
                            key = round(r, 2)
                            shells[kind][key] = shells[kind].get(key, 0) + 1 / len(cart)
    fig, ax = plt.subplots()
    for (kind, data), color, off in zip(shells.items(), (GRAY, BLUE), (-0.025, 0.025)):
        r = np.array(sorted(data)) + off
        n = np.array([data[k] for k in sorted(data)])
        ax.vlines(r, 0, n, color=color, lw=1.6)
        ax.plot(r, n, "o", ms=3.6, mfc="white", mec=color, mew=1.0)
    ax.text(1.42, 3.4, "1.42", ha="center", fontsize=7.5, color=GRAY)
    ax.text(2.46, 6.4, "2.46", ha="center", fontsize=7.5, color=GRAY)
    ax.text(3.35, 1.45, "3.35", ha="center", fontsize=7.5, color=BLUE)
    ax.text(0.95, 9.3, "in-plane", color=GRAY, fontsize=8)
    ax.text(0.95, 8.5, "interlayer", color=BLUE, fontsize=8)
    ax.set_xlim(0.8, 4.6)
    ax.set_ylim(0, 10)
    ax.set_xlabel("Neighbor distance (Å)")
    ax.set_ylabel("Neighbors per atom")
    save(fig, "02_geometry_neighbors")


# ---------------------------------------------------------------- Study 3: bulk PDMS
def bulk_forcefield():
    fig, ax = schematic_axes(xlim=(0, 10.4), ylim=(-0.6, 7.2), figsize=(3.8, 2.9))
    si1, o, si2 = np.array([2.6, 3.6]), np.array([4.6, 4.6]), np.array([6.6, 3.6])
    o2 = np.array([8.6, 4.6])
    methyl = {"a": si1 + [-0.5, -1.4], "b": si1 + [-1.1, 1.0], "c": si2 + [0.5, -1.4], "d": si2 + [0.3, 1.5]}
    o0 = np.array([0.6, 4.6])
    for p, q in ((o0, si1), (si1, o), (o, si2), (si2, o2)):
        bond(ax, p, q)
    for key, c in methyl.items():
        bond(ax, si1 if key in "ab" else si2, c)
        atom(ax, c, "C", "C")
    for p in (o0, o, o2):
        atom(ax, p, "O", "O")
    for p in (si1, si2):
        atom(ax, p, "Si", "Si")
    mid = (si1 + o) / 2
    ax.annotate("bond stretch", xy=mid, xytext=(1.0, 6.6), fontsize=7.5, color=BLUE,
                arrowprops=dict(arrowstyle="-", color=BLUE, lw=0.7))
    ax.add_patch(Arc(o, 1.1, 1.1, theta1=207, theta2=333, color=GREEN, lw=1.2))
    ax.text(o[0], o[1] - 0.95, "angle bend", ha="center", fontsize=7.5, color=GREEN)
    ax.add_patch(Arc((o + si2) / 2, 0.9, 0.45, angle=-27, theta1=30, theta2=330, color=PINK, lw=1.0))
    ax.text(4.95, 5.35, "torsion", fontsize=7.5, color=PINK)
    ax.plot(*zip(methyl["a"], methyl["c"]), color=VERMILION, lw=0.9, ls=(0, (2, 2)))
    ax.text(4.6, 1.75, "nonbonded: van der Waals + Coulomb", ha="center", fontsize=7.5, color=VERMILION)
    ax.text(5.2, -0.35, "E = Σ bonds + Σ angles + Σ torsions + Σ pairs", ha="center", fontsize=8)
    save(fig, "03_bulk_forcefield")


def bulk_npt():
    fig, ax = schematic_axes(xlim=(0, 10.5), ylim=(0, 7))
    size, origin = 1.8, np.array([0.6, 0.8])
    rng = np.random.default_rng(3)
    path = np.cumsum(rng.normal(0, 0.23, (70, 2)), axis=0)
    path = (path - path.min(0)) / (path.max(0) - path.min(0)) * (size * 0.8) + size * 0.1
    for i in range(3):
        for j in range(3):
            o = origin + [i * size, j * size]
            central = (i, j) == (1, 1)
            ax.add_patch(Rectangle(o, size, size, fill=False, edgecolor=GRAY if central else LIGHT, lw=1.2 if central else 0.8))
            ax.plot(o[0] + path[:, 0], o[1] + path[:, 1], color=BLUE, lw=0.9, alpha=1.0 if central else 0.3)
    ax.text(origin[0] + 1.5 * size, origin[1] - 0.35, "periodic images", ha="center", fontsize=7.5, color=GRAY)
    x0 = 6.6
    ax.add_patch(Rectangle((x0, 3.9), 2.6, 1.6, facecolor="white", edgecolor=GRAY, lw=1.0))
    ax.add_patch(Rectangle((x0 + 0.1, 5.0), 2.4, 0.25, facecolor=LIGHT, edgecolor=GRAY, lw=0.8))
    arrow(ax, (x0 + 1.3, 6.4), (x0 + 1.3, 5.3), color=VERMILION, lw=1.2)
    ax.text(x0 + 1.5, 6.25, "barostat: volume moves\nuntil P = 1 atm", fontsize=7.5, color=VERMILION, va="center")
    ax.add_patch(FancyBboxPatch((x0 + 0.6, 1.4), 0.25, 1.6, boxstyle="round,pad=0.05", facecolor="white", edgecolor=GRAY))
    ax.add_patch(Circle((x0 + 0.725, 1.35), 0.27, facecolor=VERMILION, edgecolor=GRAY))
    ax.add_patch(Rectangle((x0 + 0.66, 1.4), 0.13, 1.0, facecolor=VERMILION, edgecolor="none"))
    ax.text(x0 + 1.25, 2.2, "thermostat: velocities\nnudged toward T = 300 K", fontsize=7.5, color=VERMILION, va="center")
    ax.text(x0 + 1.3, 4.35, "N, P, T fixed", ha="center", fontsize=8)
    save(fig, "03_bulk_npt")


def bulk_statistics():
    thermo = rows(RESULTS / "bulk/thermo.csv")
    chains = rows(RESULTS / "bulk/chains.csv")
    steps = np.array([float(r["step"]) for r in thermo])
    rho = np.array([float(r["density_g_cm3"]) for r in thermo])
    dt_ps = (steps[1] - steps[0]) / 1000.0  # 1 fs timestep
    keep = steps * 1e-3 >= 2.0
    prod = rho[keep]
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.0, 2.6), gridspec_kw={"wspace": 0.38})
    sizes = [1, 2, 3, 4, 5, 7]
    se = []
    for m in sizes:
        n = len(prod) // m
        means = prod[: n * m].reshape(n, m).mean(axis=1)
        se.append(means.std(ddof=1) / math.sqrt(n) * 1000)
    a.plot(np.array(sizes) * dt_ps, se, "o-", ms=4.5, mfc="white", mec=BLUE, color=BLUE, mew=1.1)
    a.set_xlabel("Block length (ps)")
    a.set_ylabel("Standard error (mg cm$^{-3}$)")
    a.set_ylim(bottom=0)
    a.text(0.97, 0.1, f"{len(prod)} samples after 2 ps", transform=a.transAxes, ha="right", fontsize=7.5, color=GRAY)
    panel_label(a, "(a)")
    rg = np.array([float(r["radius_of_gyration_A"]) for r in chains])
    b.hist(rg, bins=np.arange(8, 30, 1.5), histtype="step", color=BLUE, lw=1.25)
    mass = float(chains[0]["molar_mass_g_mol"])
    repeats = mass / 74.155
    ideal = math.sqrt(6.3 * 2 * repeats * 1.64**2 / 6)
    b.axvline(rg.mean(), color=BLUE, lw=0.8)
    b.axvline(ideal, color=GRAY, lw=0.8, ls=(0, (3, 2)))
    b.set_ylim(0, b.get_ylim()[1] * 1.05)
    b.text(0.99, 0.95, f"mean {rg.mean():.1f} Å", transform=b.transAxes, color=BLUE, fontsize=7.5, ha="right", va="top")
    b.text(0.99, 0.84, f"ideal {ideal:.1f} Å", transform=b.transAxes, color=GRAY, fontsize=7.5, ha="right", va="top")
    b.set_xlabel("Radius of gyration (Å)")
    b.set_ylabel("Chains")
    panel_label(b, "(b)")
    save(fig, "03_bulk_statistics")
    return {"repeats": repeats, "ideal_rg": ideal, "mean_rg": rg.mean(), "n_chains": len(rg), "n_prod": len(prod)}


# ---------------------------------------------------------------- Study 4: coarse-grained cooling
def proxy_mapping():
    fig = plt.figure(figsize=(7.0, 2.6))
    ax = fig.add_axes([0.0, 0.05, 0.5, 0.9])
    ax.set(xlim=(0, 10), ylim=(0, 7), aspect="equal")
    ax.axis("off")
    si, o = np.array([2.2, 3.6]), np.array([3.6, 3.6])
    c1, c2 = si + [-0.2, 1.3], si + [-0.2, -1.3]
    for p in (c1, c2, o):
        bond(ax, si, p)
    bond(ax, o, o + [0.9, 0.6])
    bond(ax, si, si + [-1.0, 0.0])
    for p in (c1, c2):
        atom(ax, p, "C", "C")
        for k in range(3):
            ang = math.radians(90 + 120 * k)
            atom(ax, p + 0.42 * np.array([math.cos(ang), math.sin(ang)]) * (1 if p[1] > si[1] else -1), "H", scale=0.9)
    atom(ax, si, "Si", "Si")
    atom(ax, o, "O", "O")
    ax.add_patch(Circle((2.6, 3.6), 1.95, fill=False, edgecolor=GRAY, lw=0.8, ls=(0, (3, 2))))
    ax.text(2.6, 0.95, "one repeat unit,\n10 atoms, 74 g/mol", ha="center", fontsize=7.5, color=GRAY)
    arrow(ax, (4.9, 3.6), (6.1, 3.6), color=VERMILION, lw=1.2)
    for k in range(6):
        p = np.array([6.6 + 0.62 * k, 3.6 + (0.28 if k % 2 else -0.28)])
        if k:
            bond(ax, prev, p, color=BLUE, lw=1.6)
        ax.add_patch(Circle(p, 0.3, facecolor=BLUE if k else ORANGE, edgecolor="white", lw=0.8, zorder=5))
        prev = p
    ax.text(8.15, 2.35, "six-bead chain;\none bead per repeat", ha="center", fontsize=7.5, color=BLUE)
    ax.text(0.1, 6.75, "(a)", fontweight="bold")
    b = fig.add_axes([0.62, 0.2, 0.36, 0.72])
    r = np.linspace(3.3, 10, 400)
    for scale, color in zip((0.8, 1.0, 1.2), ordered(3)):
        eps = 6.0 * scale
        v = 4 * eps * ((3.7 / r) ** 12 - (3.7 / r) ** 6)
        b.plot(r, v, color=color)
        rmin = 3.7 * 2 ** (1 / 6)
        b.text(rmin + 0.55, -eps - 0.25, f"{eps:.1f} meV", color=color, fontsize=7.5, va="top")
    b.axhline(0, color=LIGHT, lw=0.8, zorder=0)
    b.set_ylim(-8.5, 6)
    b.set_xlabel("Bead–carbon distance (Å)")
    b.set_ylabel("Pair energy (meV)")
    panel_label(b, "(b)")
    save(fig, "04_proxy_mapping")


def proxy_lumped():
    fig, ax = plt.subplots()
    t = np.linspace(0, 800, 400)
    cs, cm, tau = 1.0, 5.3, 200.0
    ts0, tm0 = 350.0, 300.0
    tf = (cs * ts0 + cm * tm0) / (cs + cm)
    dt = (ts0 - tm0) * np.exp(-t / tau)
    ts = tf + dt * cm / (cs + cm)
    tm = tf - dt * cs / (cs + cm)
    ax.plot(t, ts, color=VERMILION)
    ax.plot(t, tm, color=BLUE)
    ax.axhline(tf, color=GRAY, lw=0.7, ls=(0, (3, 2)))
    ax.text(790, ts[-1] + 1.2, "sheet", color=VERMILION, ha="right", fontsize=8)
    ax.text(790, tm[-1] - 1.2, "matrix", color=BLUE, ha="right", fontsize=8, va="top")
    ax.annotate("final temperature", xy=(560, tf), xytext=(560, 302.3), ha="center", fontsize=7.5, color=GRAY,
                arrowprops=dict(arrowstyle="-", color=GRAY, lw=0.6))
    ax.annotate("", xy=(tau, ts[np.searchsorted(t, tau)]), xytext=(tau, tm[np.searchsorted(t, tau)]),
                arrowprops=dict(arrowstyle="<|-|>", color=GRAY, lw=0.8, mutation_scale=7))
    ax.text(tau + 12, 313, "ΔT$_0$/e", fontsize=7.5, va="center")
    ax.text(790, 348, "$1/\\tau = G A\\,(1/C_\\mathrm{sheet} + 1/C_\\mathrm{matrix})$", fontsize=8, ha="right", va="top")
    ax.set_xlabel("Time after release (ps)")
    ax.set_ylabel("Temperature (K)")
    ax.set_xlim(0, 800)
    save(fig, "04_proxy_lumped")


def proxy_bootstrap():
    data = rows(RESULTS / "proxy/bootstrap.csv")
    depths = sorted({r["depth_eV"] for r in data}, key=float)
    fig, ax = plt.subplots()
    bins = np.linspace(50, 450, 41)
    for depth, color in zip(depths, ordered(len(depths))):
        tau = np.array([1 / float(r["rate_per_ps"]) for r in data if r["depth_eV"] == depth])
        weights = np.full(len(tau), 1000.0 / (len(tau) * (bins[1] - bins[0])))  # density in ns^-1
        ax.hist(np.clip(tau, bins[0], bins[-1]), bins=bins, histtype="step", color=color, lw=1.25, weights=weights)
    for depth, color, y in zip(depths, ordered(len(depths)), (14.8, 13.6, 12.4)):
        ax.text(445, y, f"{1000 * float(depth):.1f} meV", color=color, ha="right", fontsize=8)
    ax.set_xlabel("Bootstrap relaxation time τ (ps)")
    ax.set_ylabel("Probability density (ns$^{-1}$)")
    ax.set_xlim(50, 450)
    ax.set_ylim(bottom=0)
    save(fig, "04_proxy_bootstrap")


# ---------------------------------------------------------------- Study 5: interface cooling
def interface_kapitza():
    fig, ax = plt.subplots()
    xl = np.linspace(-6, -0.6, 50)
    xr = np.linspace(0.6, 6, 50)
    ax.axvspan(-0.6, 0.6, color=LIGHT, lw=0)
    ax.plot([-0.6, 0.6], [80, 80], color=VERMILION, lw=1.8)
    for x in (xl, xr):
        ax.plot(x, 52 - 4.2 * (np.abs(x) - 0.6), color=BLUE)
    ax.annotate("", xy=(0.75, 80), xytext=(0.75, 52), arrowprops=dict(arrowstyle="<|-|>", color=GRAY, lw=0.8, mutation_scale=7))
    ax.text(0.95, 66, "ΔT at the\ninterface", fontsize=7.5, va="center")
    arrow(ax, (1.3, 30), (3.6, 30), color=VERMILION, lw=1.1, ms=8)
    arrow(ax, (-1.3, 30), (-3.6, 30), color=VERMILION, lw=1.1, ms=8)
    ax.text(2.45, 33, "heat flux q", ha="center", fontsize=7.5, color=VERMILION)
    ax.text(0, 86, "sheet", ha="center", fontsize=8, color=VERMILION)
    ax.text(-3.6, 54, "PDMS", ha="center", fontsize=8, color=BLUE)
    ax.text(-5.8, 88, "$G = q\\,/\\,\\Delta T$", fontsize=9)
    ax.set_xlabel("Position across the cell (nm)")
    ax.set_ylabel("Temperature above bath (K)")
    ax.set_xlim(-6, 6)
    ax.set_ylim(20, 95)
    save(fig, "05_interface_kapitza")


def interface_packing():
    cells = rows(RESULTS / "interface/cells.csv")
    fig, ax = plt.subplots()
    scales = sorted({c["scale"] for c in cells}, key=float)
    for scale, color in zip(scales, ordered(len(scales))):
        sel = [c for c in cells if c["scale"] == scale]
        x = [float(c["contacts_per_nm2"]) for c in sel]
        y = [float(c["G"]) for c in sel]
        ax.plot(x, y, "o", ms=4.5, mfc="white", mec=color, mew=1.1)
    x = np.array([float(c["contacts_per_nm2"]) for c in cells])
    y = np.array([float(c["G"]) for c in cells])
    r = np.corrcoef(x, y)[0, 1]
    for scale, color, k in zip(scales, ordered(len(scales)), range(3)):
        ax.text(0.03, 0.84 - 0.09 * k, f"{float(scale):.1f}× well depth", transform=ax.transAxes, va="top", color=color, fontsize=7.5)
    ax.text(0.03, 0.95, f"Pearson r = {r:.2f}", transform=ax.transAxes, va="top", fontsize=7.5, color=GRAY)
    ax.set_xlabel("Atoms in contact with the sheet (nm$^{-2}$)")
    ax.set_ylabel("$G$ (MW m$^{-2}$ K$^{-1}$)")
    save(fig, "05_interface_packing")
    return {"pearson_r": r, "n": len(cells)}


# ---------------------------------------------------------------- Study 6: molecular adhesion
def fragment_counterpoise():
    fig, ax = schematic_axes(xlim=(0, 10.5), ylim=(-0.4, 5.6), figsize=(7.0, 2.4))
    titles = ("$E_{AB}$: dimer", "$E_A^{AB}$: ghost B", "$E_B^{AB}$: ghost A")
    for k, title in enumerate(titles):
        x0 = 0.4 + 3.55 * k
        hexagon = np.array([[x0 + 1.4 + 0.75 * math.cos(math.radians(a)), 1.5 + 0.75 * math.sin(math.radians(a))] for a in range(0, 360, 60)])
        a_ghost, b_ghost = k == 2, k == 1
        ax.add_patch(Polygon(hexagon, closed=True, facecolor="none" if a_ghost else GRAY, alpha=1.0 if not a_ghost else 1,
                             edgecolor=GRAY, lw=1.1, ls=(0, (2, 2)) if a_ghost else "-", zorder=3))
        sil = [(x0 + 0.7, 3.4), (x0 + 1.4, 3.0), (x0 + 2.1, 3.4)]
        for p, q in zip(sil, sil[1:]):
            ax.plot(*zip(p, q), color=ORANGE if not b_ghost else "#c8c8c8", lw=1.6, ls=(0, (2, 2)) if b_ghost else "-")
        for p, kind in zip(sil, ("Si", "O", "Si")):
            ax.add_patch(Circle(p, 0.2, facecolor="white" if b_ghost else (ORANGE if kind == "Si" else VERMILION),
                                edgecolor="#9e9e9e" if b_ghost else "white", lw=0.8, ls=(0, (2, 2)) if b_ghost else "-", zorder=4))
        ax.text(x0 + 1.4, 4.55, title, ha="center", fontsize=8)
        ax.text(x0 + 1.4, 0.3, ["A and B,\nfull dimer basis", "A alone,\nwith B's basis", "B alone,\nwith A's basis"][k],
                ha="center", fontsize=7, color=GRAY, va="center")
    ax.text(5.25, 5.3, "$E_\\mathrm{int} = E_{AB} - E_A^{AB} - E_B^{AB}$  (every term in the dimer basis)", ha="center", fontsize=8.5)
    save(fig, "06_fragment_counterpoise")


def fragment_damping():
    """One C...C pair with D3-like C6 = 18 Eh bohr^6 and C8 = 3 C6 Q, Q from r2r4 = 2.6 bohr^2-ish values."""
    bohr = 0.529177
    c6 = 18.0
    r0 = 3.5  # sqrt(C8/C6) in bohr, illustrative
    a1, a2, s8 = 0.4289, 4.4407, 0.7875  # D3(BJ) PBE parameters
    r_a = np.linspace(1.0, 6.0, 400)
    r = r_a / bohr
    eh_kj = 2625.4996
    undamped = -c6 / r**6 * eh_kj
    rcut = 1.217 * 2.9 / bohr
    zero = -c6 / r**6 / (1 + 6 * (r / rcut) ** -14) * eh_kj
    bj = -c6 / (r**6 + (a1 * r0 + a2) ** 6) * eh_kj
    fig, ax = plt.subplots()
    ax.plot(r_a, undamped, color=GRAY, ls=(0, (3, 2)), lw=1.0)
    ax.plot(r_a, zero, color=BLUE)
    ax.plot(r_a, bj, color=VERMILION)
    ax.text(2.85, -2.75, "undamped −C$_6$/r$^6$", color=GRAY, fontsize=7.5)
    ax.text(2.05, -0.2, "zero damping", color=BLUE, fontsize=7.5)
    ax.text(1.05, -1.25, "Becke–Johnson", color=VERMILION, fontsize=7.5)
    ax.set_ylim(-3.0, 0.15)
    ax.set_xlim(1.0, 6.0)
    ax.set_xlabel("C···C distance (Å)")
    ax.set_ylabel("C$_6$ dispersion energy (kJ mol$^{-1}$)")
    save(fig, "06_fragment_damping")


def fragment_decomposition():
    data = [r for r in rows(RESULTS / "fragment/dft.csv") if r["ring"] == "benzene" and r["basis"] == "svp" and r["tilt_deg"] == "0"]
    data.sort(key=lambda r: float(r["gap_A"]))
    gap = np.array([float(r["gap_A"]) for r in data])
    pbe = np.array([float(r["PBE_CP_kJ_mol"]) for r in data])
    d3 = np.array([float(r["D3BJ_kJ_mol"]) for r in data])
    tot = np.array([float(r["interaction_kJ_mol"]) for r in data])
    fig, ax = plt.subplots()
    for y, color, label, dy in ((pbe, BLUE, "PBE, counterpoise-corrected", 2.0), (d3, VERMILION, "D3(BJ) dispersion", -3.5),
                                (tot, "#000000", "total", -2.5)):
        ax.plot(gap, y, "o-", ms=4.2, mfc="white", mec=color, color=color, mew=1.1, lw=1.0)
    ax.axhline(0, color=LIGHT, lw=0.8, zorder=0)
    ax.text(2.75, 14, "PBE, counterpoise-corrected", color=BLUE, fontsize=7.5)
    ax.text(2.45, -25.5, "D3(BJ) dispersion", color=VERMILION, fontsize=7.5)
    ax.text(2.9, tot.min() - 3.2, "total", color="#000000", fontsize=7.5)
    ax.set_ylim(-32, 32)
    ax.set_xlim(2.3, 5.65)
    ax.set_xlabel("Lowest siloxane atom above ring plane (Å)")
    ax.set_ylabel("Energy (kJ mol$^{-1}$)")
    save(fig, "06_fragment_decomposition")


DRAW = [contact_model, contact_landscape, contact_metropolis, geometry_cell, geometry_fractional, geometry_neighbors,
        bulk_forcefield, bulk_npt, bulk_statistics, proxy_mapping, proxy_lumped, proxy_bootstrap,
        interface_kapitza, interface_packing, fragment_counterpoise, fragment_damping, fragment_decomposition]

if __name__ == "__main__":
    chosen = [f for f in DRAW if f.__name__ in sys.argv[1:]] or DRAW
    for draw in chosen:
        info = draw()
        if info:
            print(f"  {draw.__name__}: {info}")
