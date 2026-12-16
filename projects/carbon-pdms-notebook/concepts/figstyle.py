"""Shared matplotlib style and drawing helpers for the concept figures (the notebook's plot standard)."""
from pathlib import Path

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch
import numpy as np

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent / "results"
OKABE_ITO = ['#0072B2', '#D55E00', '#009E73', '#CC79A7', '#E69F00', '#56B4E9', '#000000']
BLUE, VERMILION, GREEN, PINK, ORANGE, SKY, BLACK = OKABE_ITO
GRAY = "#404040"
LIGHT = "#d9d9d9"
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
ELEMENT = {"C": ("#404040", 0.17), "Si": (ORANGE, 0.22), "O": (VERMILION, 0.17), "H": ("#bdbdbd", 0.11),
           "bead": (BLUE, 0.30)}


def ordered(n, lo=0.15, hi=0.85):
    """n colors from inferno, dark to bright, for an ordered series."""
    return [plt.get_cmap("inferno")(v) for v in np.linspace(lo, hi, n)]


def panel_label(ax, text):
    ax.text(-0.02, 1.04, text, transform=ax.transAxes, ha='right', va='bottom', fontweight='bold')


def schematic_axes(fig=None, rect=None, xlim=(0, 10), ylim=(0, 7.5), figsize=(3.4, 2.6)):
    """Axes for a drawing: equal aspect, no frame or ticks."""
    if fig is None:
        fig, ax = plt.subplots(figsize=figsize)
    else:
        ax = fig.add_axes(rect) if rect else fig.gca()
    ax.set(xlim=xlim, ylim=ylim, aspect="equal")
    ax.axis("off")
    return fig, ax


def atom(ax, xy, kind, label=None, scale=1.0, z=5, edge="white"):
    color, radius = ELEMENT[kind]
    ax.add_patch(Circle(xy, radius * scale, facecolor=color, edgecolor=edge, linewidth=0.6, zorder=z))
    if label:
        ax.text(*xy, label, ha="center", va="center", color="white", fontsize=6.5, fontweight="bold", zorder=z + 1)


def bond(ax, p, q, color="#7f7f7f", lw=1.4, ls="-", z=3):
    ax.plot([p[0], q[0]], [p[1], q[1]], color=color, lw=lw, ls=ls, zorder=z, solid_capstyle="round")


def arrow(ax, p, q, color=GRAY, lw=1.0, style="-|>", ms=8, both=False, z=6, ls="-"):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=("<|-|>" if both else style), mutation_scale=ms,
                                 color=color, lw=lw, zorder=z, linestyle=ls, shrinkA=0, shrinkB=0))


def save(fig, name):
    fig.savefig(HERE / f"{name}.png")
    plt.close(fig)
    print(f"wrote {name}.png")
