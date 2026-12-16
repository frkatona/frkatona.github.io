"""Table-of-contents images: for each study, a sketch of the test (left) and its key result (right).

    python make_toc.py                # all sixteen
    python make_toc.py interface      # only these studies

Every result panel reads the notebook's archived result files (../results); the sketches are illustrative.
Output: <study>.png beside this script, all on the same 5.0 x 2.05 in canvas so the contents grid lines up.
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "insights"))
import make_insights as mi  # noqa: E402  (also applies the notebook's plot style)
from make_insights import rows, load, col, openpts, BLUE, VERMILION, GREEN, PINK, ORANGE, SKY, GRAY, LIGHT, ordered  # noqa: E402
from figstyle import atom, bond, arrow  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Circle, FancyArrowPatch, Polygon, Rectangle  # noqa: E402
import numpy as np  # noqa: E402

SHEET = "#f4f2e9"   # the contents page's image frame colour
INK = "#2b2b2b"
CARBON = "#404040"
SIZE = (5.0, 2.05)


# ---------------------------------------------------------------- canvas and drawing helpers
def tile():
    fig = plt.figure(figsize=SIZE, facecolor=SHEET)
    sk = fig.add_axes([0.005, 0.04, 0.36, 0.92])
    sk.set(xlim=(0, 10), ylim=(0, 10.2), aspect="equal")
    sk.axis("off")
    fig.patches.append(FancyArrowPatch((0.372, 0.5), (0.425, 0.5), transform=fig.transFigure, arrowstyle="-|>",
                                       mutation_scale=11, color="#8a8a8a", lw=1.3))
    ax = fig.add_axes([0.545, 0.26, 0.43, 0.66])
    ax.set_facecolor("none")
    ax.tick_params(labelsize=8)
    return fig, sk, ax


def finish(fig, name):
    fig.savefig(HERE / f"{name}.png", dpi=300, facecolor=SHEET, bbox_inches=None)
    plt.close(fig)
    print(f"wrote {name}.png")


def label(ax, x, y, text, color=INK, size=8, **kw):
    ax.text(x, y, text, color=color, fontsize=size, ha=kw.pop("ha", "center"), va=kw.pop("va", "center"), **kw)


def edge_sheet(ax, x0, x1, y, amp=0.18, color=CARBON, atoms=True):
    """Graphene seen edge-on: a zigzag row of carbon atoms."""
    xs = np.arange(x0, x1 + 1e-9, 0.42)
    ys = y + amp * (-1) ** np.arange(len(xs))
    ax.plot(xs, ys, color=color, lw=1.3, zorder=3)
    if atoms:
        for x, yy in zip(xs, ys):
            ax.add_patch(Circle((x, yy), 0.12, color=color, zorder=4))


def chain(ax, x0, x1, y, amp=0.45, waves=2.0, phase=0.0, beads=True, color="#7f7f7f"):
    """A PDMS chain: a wavy Si-O backbone with alternating silicon and oxygen beads."""
    x = np.linspace(x0, x1, 120)
    yy = y + amp * np.sin(2 * np.pi * waves * (x - x0) / (x1 - x0) + phase)
    ax.plot(x, yy, color=color, lw=1.1, zorder=2)
    if beads:
        for k, xb in enumerate(np.linspace(x0, x1, 9)):
            yb = y + amp * np.sin(2 * np.pi * waves * (xb - x0) / (x1 - x0) + phase)
            atom(ax, (xb, yb), "Si" if k % 2 == 0 else "O", scale=0.95, z=4)


def hexagon(ax, cx, cy, r, color=CARBON, lw=1.2, fill="none", rot=0.0, z=3, alpha=1.0):
    ang = np.deg2rad(rot + 30 + 60 * np.arange(6))
    ax.add_patch(Polygon(np.c_[cx + r * np.cos(ang), cy + r * np.sin(ang)], closed=True, fc=fill, ec=color, lw=lw, zorder=z, alpha=alpha))


def honeycomb(ax, x0, y0, cols, rows_, r, color=CARBON, lw=1.0, alpha=1.0, z=3):
    w = math.sqrt(3) * r
    for j in range(rows_):
        for i in range(cols):
            hexagon(ax, x0 + i * w + (w / 2 if j % 2 else 0), y0 + j * 1.5 * r, r, color=color, lw=lw, alpha=alpha, z=z)


def benzene(ax, cx, cy, r=0.75):
    ang = np.deg2rad(30 + 60 * np.arange(6))
    pts = np.c_[cx + r * np.cos(ang), cy + r * 0.42 * np.sin(ang)]   # tilted view of a flat ring
    for k in range(6):
        bond(ax, pts[k], pts[(k + 1) % 6], color=CARBON, lw=1.4)
    for p in pts:
        atom(ax, p, "C", scale=0.9)
        h = np.array([cx, cy]) + (p - np.array([cx, cy])) * 1.45
        bond(ax, p, h, color="#9e9e9e", lw=0.9)
        atom(ax, h, "H", scale=0.9)


def siloxane(ax, cx, cy, tilt=0.0, s=1.0):
    """Hexamethyldisiloxane: Si-O-Si with three methyl groups on each silicon."""
    t = np.deg2rad(tilt)
    rot = lambda v: np.array([cx, cy]) + s * np.array([v[0] * np.cos(t) - v[1] * np.sin(t), v[0] * np.sin(t) + v[1] * np.cos(t)])
    si1, o, si2 = rot((-1.0, 0)), rot((0, 0.45)), rot((1.0, 0))
    for si in (si1, si2):
        bond(ax, si, o, color="#9e9e9e", lw=1.4)
    for si, sign in ((si1, -1), (si2, 1)):
        for v in ((sign * 0.75, -0.55), (sign * 0.2, -0.85), (sign * 0.85, 0.35)):
            c = si + s * np.array([v[0] * np.cos(t) - v[1] * np.sin(t), v[0] * np.sin(t) + v[1] * np.cos(t)])
            bond(ax, si, c, color="#9e9e9e", lw=1.1)
            atom(ax, c, "C", scale=0.85)
        atom(ax, si, "Si", scale=1.05)
    atom(ax, o, "O", scale=1.0)


def heat_arrow(ax, p, q, lw=1.4):
    arrow(ax, p, q, color=VERMILION, lw=lw, ms=9)


def wavy(ax, p, q, color=VERMILION, waves=4, amp=0.25):
    p, q = np.array(p, float), np.array(q, float)
    d = q - p
    n = np.array([-d[1], d[0]]) / np.linalg.norm(d)
    s = np.linspace(0, 1, 200)
    pts = p + np.outer(s, d) + np.outer(amp * np.sin(2 * np.pi * waves * s) * (s < 0.9), n)
    ax.plot(pts[:, 0], pts[:, 1], color=color, lw=1.3)
    arrow(ax, pts[-12], q, color=color, lw=1.3, ms=9)


def number_tag(ax, x, y, text, color=VERMILION, **kw):
    ax.text(x, y, text, color=color, fontsize=kw.pop("size", 8.5), fontweight="bold", **kw)


# ---------------------------------------------------------------- 1 contact
def contact():
    fig, sk, ax = tile()
    edge_sheet(sk, 0.6, 9.4, 2.0)
    for k in range(3):
        hexagon(sk, 1.6 + 3.2 * k, 1.0, 0.55, color="#9e9e9e", lw=0.8)
    p, q = (3.8, 5.6), (6.0, 6.3)
    bond(sk, p, q, color="#7f7f7f", lw=2.0)
    atom(sk, p, "bead", scale=1.6)
    atom(sk, q, "bead", scale=1.6)
    arrow(sk, (2.4, 2.5), (2.4, 5.6), color=GRAY, both=True, lw=0.9, ms=7)
    label(sk, 1.7, 4.1, "h", size=9, style="italic")
    label(sk, 5.0, 8.6, "lie flat or wander?", size=8, color=GRAY)
    data = rows("contact/summary.csv")
    for temp, color in zip((300, 350), ordered(2, 0.25, 0.7)):
        sub = [r for r in data if float(r["temperature_K"]) == temp]
        x = col(sub, "depth_scale")
        y = col(sub, "mc_probability") * 100
        ax.plot(x, y, color=color, lw=0.9)
        openpts(ax, x, y, color, ms=4.5)
        ax.text(1.23, y[-1], f"{temp} K", color=color, fontsize=8, va="center")
    y300 = col([r for r in data if float(r["temperature_K"]) == 300], "mc_probability") * 100
    number_tag(ax, 0.79, 33, f"{y300[0]:.1f}% → {y300[-1]:.1f}%", va="center")
    ax.set_xlim(0.75, 1.33)
    ax.set_ylim(5, 38)
    ax.set_xticks([0.8, 1.0, 1.2], ["0.8×", "1.0×", "1.2×"])
    ax.set_xlabel("Well depth", fontsize=8.5)
    ax.set_ylabel("Contact (%)", fontsize=8.5)
    finish(fig, "contact")


# ---------------------------------------------------------------- 2 geometry
def geometry():
    fig, sk, ax = tile()
    honeycomb(sk, 1.3, 1.4, 4, 2, 0.7, color=CARBON, lw=1.0)
    honeycomb(sk, 1.3 + 0.61, 5.6, 4, 2, 0.7, color=BLUE, lw=1.0)
    arrow(sk, (8.9, 2.0), (8.9, 6.2), color=GRAY, both=True, lw=0.9, ms=7)
    label(sk, 9.5, 4.1, "d", size=9, style="italic", ha="left")
    label(sk, 4.6, 9.2, "A over B, c = 2d", size=8, color=GRAY)
    means = [col(rows(p), "sheet_stress_eq_N_m").mean() for p in ("proxy/runs.csv", "proxy/lattice_1.42A/runs.csv")]
    ax.barh([1, 0], means, color=[BLUE, VERMILION], height=0.55)
    for y, v in zip([1, 0], means):
        ax.text(v - 0.08, y, f"{v:.2f}".replace("-", "−"), va="center", ha="right", fontsize=8)
    ax.axvline(0, color="0.5", lw=0.8)
    ax.set_yticks([1, 0], ["1.4589 Å\n(model's own)", "1.42 Å\n(measured)"], fontsize=8)
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(-3.3, 0.3)
    ax.set_xlabel("Sheet stress (N m$^{-1}$)", fontsize=8.5)
    number_tag(ax, -3.2, 1.45, "wrong bond: sheet buckles", size=8, va="center")
    ax.set_ylim(-0.5, 1.75)
    finish(fig, "geometry")


# ---------------------------------------------------------------- 3 bulk
def bulk():
    fig, sk, ax = tile()
    sk.add_patch(Rectangle((1.0, 1.0), 8.0, 8.0, fc="none", ec=GRAY, lw=1.0, ls=(0, (4, 2))))
    for k, (y, ph) in enumerate(((2.2, 0.0), (3.9, 1.3), (5.6, 2.4), (7.4, 0.7))):
        chain(sk, 1.5, 8.5, y, amp=0.45, waves=1.5 + 0.3 * k, phase=ph)
    label(sk, 5.0, 9.7, "periodic melt, 300 K", size=8, color=GRAY)
    bench = load("bulk/benchmark.json")
    model = next(v for k, v in bench.items() if "density" in k.lower() and isinstance(v, (int, float)))
    ax.barh([1, 0], [model, 0.96], color=[BLUE, "#9e9e9e"], height=0.55)
    for y, v in zip([1, 0], [model, 0.96]):
        ax.text(v + 0.02, y, f"{v:.3f}" if y else "0.96", va="center", fontsize=8)
    ax.set_yticks([1, 0], ["COMPASS", "measured"], fontsize=8)
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(0, 1.45)
    ax.set_ylim(-0.5, 1.8)
    ax.set_xlabel("Density (g cm$^{-3}$)", fontsize=8.5)
    number_tag(ax, 0.02, 1.55, f"+{(model / 0.96 - 1) * 100:.0f}% too dense", va="center")
    finish(fig, "bulk")


# ---------------------------------------------------------------- 4 proxy
def proxy():
    fig, sk, ax = tile()
    edge_sheet(sk, 1.0, 9.0, 5.0, color=VERMILION)
    for y in (2.0, 3.2, 6.9, 8.1):
        for x in np.arange(1.2, 9.0, 0.9):
            sk.add_patch(Circle((x + (0.45 if y in (3.2, 8.1) else 0), y), 0.3, fc="white", ec=BLUE, lw=0.9, zorder=3))
    heat_arrow(sk, (5.0, 5.4), (5.0, 6.4))
    heat_arrow(sk, (5.0, 4.6), (5.0, 3.6))
    label(sk, 5.0, 9.6, "hot sheet in bead chains", size=8, color=GRAY)
    ref = load("proxy/summary.json")["reference"]
    depths = sorted(ref["depths"], key=float)
    x = np.array([float(d) * 1000 for d in depths])
    ratio = np.array([ref["depths"][d]["tau_ps_this_window"] / ref["depths"][d]["tau_ps_reference"] for d in depths])
    lo = np.array([1 / ref["depths"][d]["rate_ratio_95"][1] for d in depths])
    hi = np.array([1 / ref["depths"][d]["rate_ratio_95"][0] for d in depths])
    ax.axhspan(1 / 1.2, 1.2, color=LIGHT, alpha=0.8, lw=0)
    openpts(ax, x, ratio, BLUE, yerr=[ratio - lo, hi - ratio], ms=4.5)
    ax.text(x[0] - 0.42, 0.45, "a ±20% effect", fontsize=7.5, color="0.35", va="center")
    number_tag(ax, x[0] - 0.42, 5.35, f"lattice fix: {ratio.min():.1f}–{ratio.max():.1f}× slower", va="center")
    ax.set_xlim(x[0] - 0.5, x[-1] + 0.5)
    ax.set_ylim(0, 5.8)
    ax.set_yticks([0, 1, 2, 3, 4, 5])
    ax.set_xticks(x)
    ax.set_xlabel("Well depth (meV)", fontsize=8.5)
    ax.set_ylabel("Cooling time ratio", fontsize=8.5)
    finish(fig, "proxy")


# ---------------------------------------------------------------- 5 interface
def interface():
    fig, sk, ax = tile()
    edge_sheet(sk, 1.0, 9.0, 5.1, color=VERMILION)
    for y, ph in ((2.0, 0.3), (3.3, 2.0), (6.9, 1.1), (8.2, 2.7)):
        chain(sk, 1.0, 9.0, y, amp=0.35, waves=2.2, phase=ph)
    heat_arrow(sk, (2.6, 5.5), (2.6, 6.6))
    heat_arrow(sk, (7.4, 4.7), (7.4, 3.6))
    label(sk, 5.0, 9.7, "hot graphene in PDMS", size=8, color=GRAY)
    sc = load("interface/summary.json")["scales"]
    x = np.array([s["scale"] for s in sc])
    g = np.array([s["G"] for s in sc])
    lo = np.array([s["G_95"][0] for s in sc])
    hi = np.array([s["G_95"][1] for s in sc])
    openpts(ax, x, g, BLUE, yerr=[g - lo, hi - g], ms=4.5)
    nominal = g[np.argmin(abs(x - 1.0))]
    number_tag(ax, 0.72, 31, f"G ≈ {nominal:.0f} MW m$^{{-2}}$ K$^{{-1}}$", va="center")
    ax.text(0.72, 26.6, "depth effect unresolved", fontsize=7.5, color="0.35", va="center")
    ax.set_xlim(0.7, 1.3)
    ax.set_ylim(0, 34)
    ax.set_xticks(x, [f"{v:.1f}×" for v in x])
    ax.set_xlabel("Well depth", fontsize=8.5)
    ax.set_ylabel("G (MW m$^{-2}$ K$^{-1}$)", fontsize=8.5)
    finish(fig, "interface")


# ---------------------------------------------------------------- 6 fragment
def fragment():
    fig, sk, ax = tile()
    benzene(sk, 5.0, 2.6, r=1.6)
    siloxane(sk, 5.0, 7.2, tilt=0, s=1.6)
    arrow(sk, (8.6, 3.0), (8.6, 5.7), color=GRAY, both=True, lw=0.9, ms=7)
    label(sk, 9.3, 4.35, "gap", size=8, color=GRAY, ha="left")
    d = next(r for r in rows("fragment/dft.csv") if r["ring"] == "benzene" and r["tilt_deg"] == "0" and r["basis"] == "svp" and r["gap_A"] == "2.8")
    vals = [float(d["PBE_CP_kJ_mol"]), float(d["D3BJ_kJ_mol"]), float(d["interaction_kJ_mol"])]
    ax.barh([2, 1, 0], vals, color=[VERMILION, GREEN, BLUE], height=0.6)
    for y, v in zip([2, 1, 0], vals):
        ax.text(v + (0.4 if v > 0 else -0.4), y, f"{v:+.1f}".replace("-", "−"), va="center", ha="left" if v > 0 else "right", fontsize=8)
    ax.axvline(0, color="0.5", lw=0.8)
    ax.set_yticks([2, 1, 0], ["PBE alone", "dispersion", "total"], fontsize=8)
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(-19, 5)
    ax.set_ylim(-0.6, 2.9)
    ax.set_xlabel("Energy at 2.8 Å (kJ mol$^{-1}$)", fontsize=8.5)
    finish(fig, "fragment")


# ---------------------------------------------------------------- 7 periodic
def periodic():
    fig, sk, ax = tile()
    for y, c, dx in ((2.3, CARBON, 0.0), (6.3, BLUE, 0.61)):
        honeycomb(sk, 1.2 + dx, y - 0.9, 5, 2, 0.7, color=c, lw=0.9, alpha=0.9)
    arrow(sk, (9.4, 2.0), (9.4, 6.2), color=GRAY, both=True, lw=0.9, ms=7)
    label(sk, 5.0, 9.4, "vary the layer spacing", size=8, color=GRAY)
    for method, color, name in (("pbe", VERMILION, "PBE"), ("d3bj", BLUE, "PBE-D3")):
        x, y = mi._periodic(method, "False")
        ax.plot(x, y, color=color, lw=1.1)
        i = int(np.argmin(y))
        ax.plot([x[i]], [y[i]], "o", mfc="white", mec=color, ms=5, mew=1.2)
        ax.text(*((4.2, 24) if method == "d3bj" else (4.45, 6)), f"{name}: {x[i]:.2f} Å", color=color, fontsize=8, ha="center", va="bottom")
    ax.set_ylim(-1, 32)
    ax.set_xlabel("Layer spacing (Å)", fontsize=8.5)
    ax.set_ylabel("Energy (meV/atom)", fontsize=8.5)
    finish(fig, "periodic")


# ---------------------------------------------------------------- 8 pathway
def pathway():
    fig, sk, ax = tile()
    # open chain end -> ring
    pts = [(0.8, 3.0), (1.9, 3.9), (3.0, 3.0), (4.1, 3.9)]
    for p, q in zip(pts, pts[1:]):
        bond(sk, p, q, color="#9e9e9e", lw=1.4)
    for k, p in enumerate(pts):
        atom(sk, p, "Si" if k % 2 == 0 else "O", scale=1.3)
    atom(sk, (4.1, 4.9), "H", scale=1.3)
    bond(sk, (4.1, 3.9), (4.1, 4.9), color="#9e9e9e", lw=1.2)
    ang = np.deg2rad(90 + 60 * np.arange(6))
    ring = np.c_[7.5 + 1.25 * np.cos(ang), 6.0 + 1.25 * np.sin(ang)]
    for k in range(6):
        bond(sk, ring[k], ring[(k + 1) % 6], color="#9e9e9e", lw=1.4)
    for k, p in enumerate(ring):
        atom(sk, p, "Si" if k % 2 == 0 else "O", scale=1.3)
    arrow(sk, (4.6, 3.2), (6.0, 4.6), color=VERMILION, lw=1.3, ms=9)
    label(sk, 3.0, 1.6, "chain end", size=8, color=GRAY)
    label(sk, 7.5, 8.2, "D3 ring", size=8, color=GRAY)
    rt = rows("pathway/rates.csv")
    t, hl = col(rt, "T_K"), col(rt, "half_life_qrrho_s")
    keep = (t >= 350) & (t <= 800)
    ax.plot(t[keep], hl[keep], color=VERMILION, lw=1.25)
    ax.set_yscale("log")
    for target, text in ((3600, "1 h"), (1e-3, "1 ms")):
        tt = np.interp(np.log10(target), np.log10(hl[::-1]), t[::-1])
        ax.plot([tt], [target], "o", mfc="white", mec=VERMILION, ms=4.5, mew=1.2)
        ax.text(tt + 14, target * 3, f"{text} at {tt:.0f} K", fontsize=8, color=INK, va="bottom")
    ax.set_yticks([1e-6, 1e-3, 1, 1e3, 1e6], ["1 µs", "1 ms", "1 s", "17 min", "12 d"])
    ax.set_xlim(350, 800)
    ax.set_xlabel("Temperature (K)", fontsize=8.5)
    ax.set_ylabel("Half-life", fontsize=8.5)
    finish(fig, "pathway")


# ---------------------------------------------------------------- 9 metadynamics
def metadynamics():
    fig, sk, ax = tile()
    x = np.linspace(0.6, 9.4, 300)
    well = 2.0 + 3.6 * (1 - np.exp(-((x - 2.6) / 1.1) ** 2) * 1.0) - 3.6 * 0 + 0.0 * x
    well = 5.6 - 3.4 * np.exp(-((x - 2.6) / 1.0) ** 2) - 0.25 * x / 9.4
    sk.plot(x, well, color=CARBON, lw=1.4)
    bias = 0.0 * x
    for c in (2.2, 2.7, 3.1, 2.5, 2.9):
        bias += 0.6 * np.exp(-((x - c) / 0.45) ** 2)
    sk.fill_between(x, well, well + bias, color=SKY, alpha=0.55, lw=0)
    sk.add_patch(Circle((2.6, well[np.argmin(abs(x - 2.6))] + 1.6), 0.35, color=BLUE, zorder=5))
    arrow(sk, (3.2, 4.3), (6.8, 5.9), color=VERMILION, lw=1.2, ms=8)
    label(sk, 2.6, 0.9, "bound", size=8, color=GRAY)
    label(sk, 7.8, 0.9, "lifted", size=8, color=GRAY)
    label(sk, 5.0, 9.2, "bias fills the well", size=8, color=GRAY)
    s = rows("metadynamics/summary.csv")
    depth = {"1": 50, "3": 150}
    for k, r in enumerate(s):
        v, e, ex = float(r["delta_10"]), float(r["delta_10_hw95"]), float(r["delta_10_exact"])
        ax.bar(k, ex, color=LIGHT, width=0.55)
        openpts(ax, [k], [v], BLUE, yerr=[e], ms=5)
        ax.text(k + 0.33, v, f"{v:.1f}", fontsize=8, va="center", color=BLUE)
    ax.set_xticks(range(len(s)), [f"{depth[r['scale']]} meV" for r in s])
    ax.tick_params(axis="x", length=0)
    ax.set_xlim(-0.6, 1.8)
    ax.set_ylim(0, 22)
    ax.set_ylabel("Lift cost (kJ mol$^{-1}$)", fontsize=8.5)
    ax.set_xlabel("Well depth per site", fontsize=8.5)
    ax.text(-0.5, 20.5, "bars: exact   ○: metadynamics", fontsize=7.5, color="0.35", va="center")
    finish(fig, "metadynamics")


# ---------------------------------------------------------------- 10 stacking
def stacking():
    fig, sk, ax = tile()
    honeycomb(sk, 1.6, 2.6, 4, 3, 0.75, color=CARBON, lw=1.0)
    honeycomb(sk, 1.6 + 0.65, 2.6 + 0.375 * 2, 4, 3, 0.75, color=BLUE, lw=1.0, alpha=0.85)
    label(sk, 5.0, 9.8, "40 random starts", size=8, color=GRAY)
    s = rows("stacking/search.csv")
    names = ["AA", "AB", "BA", "SP"]
    counts = [sum(r["nearest"] == n for r in s) for n in names]
    ax.bar(range(4), counts, color=[GRAY, BLUE, SKY, GRAY], width=0.6)
    for x, v in enumerate(counts):
        ax.text(x, v + 0.6, str(v), ha="center", fontsize=8)
    ax.set_xticks(range(4), names)
    ax.tick_params(axis="x", length=0)
    ax.set_ylim(0, 30)
    ax.set_ylabel("Relaxations", fontsize=8.5)
    ax.set_xlabel("Where each start ended", fontsize=8.5)
    number_tag(ax, -0.4, 27, f"all {sum(counts)}: Bernal (AB = BA)", va="center")
    finish(fig, "stacking")


# ---------------------------------------------------------------- 11 validation
def validation():
    fig, sk, ax = tile()
    benzene(sk, 2.6, 2.4, r=1.15)
    siloxane(sk, 2.6, 5.6, tilt=0, s=1.05)
    benzene(sk, 7.4, 2.4, r=1.15)
    siloxane(sk, 7.4, 5.9, tilt=50, s=1.05)
    label(sk, 2.6, 8.6, "fit 0°", size=8.5, color=BLUE)
    label(sk, 7.4, 8.6, "test 50°", size=8.5, color=VERMILION)
    model, ml = load("validation/model.json"), load("validation/mlip.json")
    labels = ["copy 0° curve", "2-parameter fit", "MACE-MP-0 (ML)", "MACE − 0° error"]
    ax.set_position([0.625, 0.26, 0.35, 0.66])
    vals = [ml["copy_0deg"]["mae"], model["test"]["mae"], ml["scores"]["50deg"]["mace_d3"]["mae"], ml["delta_from_0deg"]["mae"]]
    y = np.arange(4)[::-1]
    ax.barh(y, vals, color=["#9e9e9e", VERMILION, PINK, GREEN], height=0.6)
    for yy, v in zip(y, vals):
        ax.text(v + 0.05, yy, f"{v:.2f}", va="center", fontsize=8)
    ax.set_yticks(y, labels, fontsize=8)
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(0, 3.7)
    ax.set_xlabel("Error at 50° (kJ mol$^{-1}$)", fontsize=8.5)
    finish(fig, "validation")


# ---------------------------------------------------------------- 12 continuum
def continuum():
    fig, sk, ax = tile()
    for r, c in zip((4.0, 3.2, 2.4), ("#f3e3d6", "#efcfb8", "#e9b89c")):
        sk.add_patch(Circle((5.0, 5.0), r, fc=c, ec="none", zorder=1))
    sk.add_patch(Circle((5.0, 5.0), 1.5, fc=VERMILION, ec=CARBON, lw=1.0, zorder=2))
    for a in np.deg2rad([20, 140, 260]):
        heat_arrow(sk, (5.0 + 1.7 * np.cos(a), 5.0 + 1.7 * np.sin(a)), (5.0 + 3.6 * np.cos(a), 5.0 + 3.6 * np.sin(a)), lw=1.2)
    label(sk, 5.0, 5.0, "R", size=9, color="white", style="italic")
    label(sk, 5.0, 0.25, "10 ns pulse heats a sphere", size=8, color=GRAY)
    sw = rows("continuum/sweep.csv")
    gs = sorted({r["G_MW_m2K"] for r in sw}, key=float)
    gnom = gs[len(gs) // 2]
    sub = sorted((r for r in sw if r["G_MW_m2K"] == gnom), key=lambda r: float(r["radius_nm"]))
    rr, frac = col(sub, "radius_nm"), col(sub, "carbon_peak_fraction") * 100
    ax.plot(rr, frac, color=BLUE)
    openpts(ax, rr, frac, BLUE, ms=4)
    f30 = np.interp(np.log(30), np.log(rr), frac)
    ax.plot([30], [f30], "o", mfc=VERMILION, mec=VERMILION, ms=5)
    number_tag(ax, rr[0], 62, f"30 nm keeps {f30:.0f}%", va="center")
    ax.annotate("", (30, f30 + 3), (16, 56), arrowprops=dict(arrowstyle="-", color=VERMILION, lw=0.8))
    ax.set_xscale("log")
    ax.set_ylim(0, 100)
    ax.set_xlabel("Particle radius (nm)", fontsize=8.5)
    ax.set_ylabel("Energy kept (%)", fontsize=8.5)
    finish(fig, "continuum")


# ---------------------------------------------------------------- 13 phonons
def phonons():
    fig, sk, ax = tile()
    honeycomb(sk, 1.4, 2.0, 4, 4, 0.8, color=CARBON, lw=1.0)
    for (x, y, dx, dy) in ((2.8, 3.2, 0.9, 0.5), (5.6, 5.6, -0.8, 0.6), (4.2, 7.0, 0.9, -0.4), (7.0, 3.4, -0.6, -0.8)):
        arrow(sk, (x, y), (x + dx, y + dy), color=VERMILION, lw=1.2, ms=8)
    label(sk, 5.0, 9.8, "every vibration of the lattice", size=8, color=GRAY)
    hc = rows("phonons/heat_capacity.csv")
    t, lb, cl = col(hc, "T_K"), col(hc, "cv_J_mol_K Lindsay-Broido (BNC.tersoff)"), col(hc, "classical_3R_J_mol_K")
    jn = rows("phonons/janaf_graphite_cp.csv")
    jt, jc = col(jn, "T_K"), col(jn, "Cp_J_mol_K")
    keep = t <= 1500
    ax.plot(t[keep], cl[keep], color="0.45", lw=1.0, ls=(0, (4, 2)))
    ax.plot(t[keep], lb[keep], color=BLUE, lw=1.1)
    sel = jt <= 1500
    openpts(ax, jt[sel], jc[sel], INK, ms=3.5)
    c300 = float(np.interp(300, jt, jc))
    ax.text(1480, cl[0] + 1.2, "classical MD", fontsize=7.5, ha="right", color="0.35")
    number_tag(ax, 330, 3.0, f"300 K: classical MD {cl[0] / c300:.1f}× too high", va="center")
    ax.set_xlim(0, 1500)
    ax.set_ylim(0, 29)
    ax.set_xlabel("Temperature (K)", fontsize=8.5)
    ax.set_ylabel("C (J mol$^{-1}$ K$^{-1}$)", fontsize=8.5)
    finish(fig, "phonons")


# ---------------------------------------------------------------- 14 absorption
def absorption():
    fig, sk, ax = tile()
    honeycomb(sk, 2.3, 2.6, 4, 3, 0.85, color=CARBON, lw=1.0)
    wavy(sk, (0.6, 9.4), (3.6, 6.2), color=VERMILION)
    label(sk, 3.0, 9.6, "808 nm", size=8, color=VERMILION, ha="left")
    ex = rows("absorption/excitations.csv")
    flakes = [("benzene", "C$_6$"), ("coronene", "C$_{24}$"), ("circumcoronene", "C$_{54}$")]
    for k, (fn, color) in enumerate((("b3lyp", BLUE), ("lrc-wpbeh", VERMILION))):
        lows, brights = [], []
        for mol, _ in flakes:
            sub = [r for r in ex if r["molecule"] == mol and r["functional"] == fn]
            e = col(sub, "energy_eV")
            f = col(sub, "oscillator_strength")
            lows.append(e.min())
            brights.append(e[f > 0.01].min())
        xs = np.arange(3) + (k - 0.5) * 0.22
        ax.plot(xs, brights, "o", mfc="white", mec=color, ms=4.5, mew=1.2)
        ax.plot(xs, lows, "_", color=color, ms=8, mew=1.4)
    ax.text(1.15, 7.3, "B3LYP", color=BLUE, fontsize=7.5, va="center")
    ax.text(1.15, 6.5, "LRC-ωPBEh", color=VERMILION, fontsize=7.5, va="center")
    ax.axhline(1.534, color=VERMILION, lw=0.9, ls=(0, (3, 2)))
    ax.text(-0.45, 1.534 + 0.15, "808 nm", fontsize=7.5, color=VERMILION, ha="left", va="bottom")
    ax.set_xticks(range(3), [n for _, n in flakes])
    ax.tick_params(axis="x", length=0)
    ax.set_xlim(-0.5, 2.5)
    ax.set_ylim(0, 8)
    ax.set_ylabel("Excitation (eV)", fontsize=8.5)
    ax.set_xlabel("Flake  (○ bright, – lowest)", fontsize=8.5)
    finish(fig, "absorption")


# ---------------------------------------------------------------- 15 kinetics
def kinetics():
    fig, sk, ax = tile()
    sk.add_patch(Circle((2.6, 5.0), 1.7, fc=VERMILION, ec=CARBON, lw=1.0))
    for y, ph in ((2.2, 0.0), (5.0, 1.5), (7.8, 0.6)):
        chain(sk, 5.0, 9.6, y, amp=0.35, waves=1.3, phase=ph, beads=False)
    for x in (6.2, 7.6, 8.8):
        sk.add_patch(Circle((x, 6.4 + 0.3 * (x - 6)), 0.32, fc="none", ec=ORANGE, lw=1.2))
    heat_arrow(sk, (4.4, 5.0), (5.4, 5.0))
    label(sk, 2.6, 0.9, "hot particle", size=8, color=GRAY)
    label(sk, 7.4, 9.7, "rings released", size=8, color=GRAY)
    best, pbe = load("kinetics/kinetics.json")["tga"], load("kinetics/pbe0_svp/kinetics.json")["tga"]
    for data, color, name in ((best, BLUE, "CCSD(T) barrier"), (pbe, VERMILION, "PBE0 barrier")):
        b = np.array([r["beta_K_min"] for r in data])
        tp = np.array([r["T_peak_K"] for r in data])
        ax.plot(b, tp, color=color, lw=0.9)
        openpts(ax, b, tp, color, ms=4)
        ax.text(b[-1] * 1.12, tp[-1], name, color=color, fontsize=7.5, va="center")
    ax.set_xscale("log")
    ax.set_xticks([2, 5, 10, 20], ["2", "5", "10", "20"])
    ax.set_xlim(1.6, 110)
    ax.set_ylim(370, 530)
    t10 = {round(r["beta_K_min"]): r["T_peak_K"] for r in best}, {round(r["beta_K_min"]): r["T_peak_K"] for r in pbe}
    number_tag(ax, 1.75, 520, f"method shifts TGA peak {t10[0][10] - t10[1][10]:.0f} K", va="center", size=8)
    ax.set_xlabel("Heating rate (K/min)", fontsize=8.5)
    ax.set_ylabel("TGA peak (K)", fontsize=8.5)
    finish(fig, "kinetics")


# ---------------------------------------------------------------- 16 spectra
def spectra():
    fig, sk, ax = tile()
    sk.plot([5.0, 5.0], [0.9, 9.2], color="0.55", lw=0.9, ls=(0, (3, 2)))
    for k, (y, w) in enumerate(((8.0, 1.0), (6.0, 1.6), (4.0, 2.8), (2.0, 4.5))):
        x = np.linspace(0.6, 4.4, 160)
        color = ordered(4, 0.2, 0.8)[k]
        sk.plot(x, y + 0.38 * np.sin(2 * np.pi * w * (x - 0.6) / 3.8), color=color, lw=1.2)
        if k < 2:
            heat_arrow(sk, (4.6, y), (7.4, y), lw=2.0 - 0.7 * k)
        else:
            sk.plot([5.6, 6.2], [y - 0.35, y + 0.35], color="0.45", lw=1.0)
            sk.plot([5.6, 6.2], [y + 0.35, y - 0.35], color="0.45", lw=1.0)
    label(sk, 2.5, 9.6, "sheet vibrations", size=8, color=GRAY)
    label(sk, 7.6, 9.6, "into PDMS", size=8, color=GRAY)
    label(sk, 0.5, 8.0, "slow", size=7.5, color=GRAY, ha="right")
    label(sk, 0.5, 2.0, "fast", size=7.5, color=GRAY, ha="right")
    fl = rows("spectra/spectral_flux.csv")
    nu, cum = col(fl, "frequency_cm"), col(fl, "cumulative_fraction") * 100
    keep = nu <= 1800
    ax.plot(nu[keep], cum[keep], color=BLUE)
    c500 = float(np.interp(500, nu, cum))
    ax.plot([500, 500], [0, c500], color=VERMILION, lw=0.8, ls=(0, (3, 2)))
    ax.plot([500], [c500], "o", mfc="white", mec=VERMILION, ms=5, mew=1.2)
    number_tag(ax, 560, c500 - 16, f"{c500:.0f}% below 500 cm$^{{-1}}$", va="center")
    ax.set_xlim(0, 1800)
    ax.set_ylim(0, 105)
    ax.set_xlabel("Frequency (cm$^{-1}$)", fontsize=8.5)
    ax.set_ylabel("Heat carried (%)", fontsize=8.5)
    finish(fig, "spectra")


ALL = [contact, geometry, bulk, proxy, interface, fragment, periodic, pathway, metadynamics, stacking,
       validation, continuum, phonons, absorption, kinetics, spectra]

if __name__ == "__main__":
    wanted = set(sys.argv[1:])
    for fn in ALL:
        if not wanted or fn.__name__ in wanted:
            fn()
