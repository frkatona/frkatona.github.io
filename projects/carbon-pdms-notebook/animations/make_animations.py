"""Animations from the notebook's stored simulation data.

    python make_animations.py                       # all three
    python make_animations.py interface pathway     # only these

  interface     Study 5: the sheet cools into PDMS. Temperature against distance from the sheet, pooled over all
                24 releases (the analysis definition of Study 5), beside the mean sheet and polymer temperatures.
  pathway       Study 8: a chain end bites off a D3 ring, following the intrinsic reaction coordinate
                (PBE0-D3(BJ)/def2-SVP) from reactant through the saddle to product.
  metadynamics  Study 9: well-tempered metadynamics fills the 150 meV well. The bias accumulates hill by hill on
                the exact free-energy profile while the segment's height trace starts to escape.

Inputs are the archived files under ../results, so the movies rebuild from the notebook alone. Each movie is
an H.264 MP4 (needs ffmpeg on the PATH) with a PNG poster frame. Frames use the notebook's plot style.
"""
import csv
import io
import re
import sys
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
RES = HERE.parent / "results"
sys.path.insert(0, str(HERE.parent / "concepts"))
import figstyle  # noqa: E402,F401  (sets the plot style)
from figstyle import BLUE, VERMILION, GREEN, ORANGE, SKY, GRAY, LIGHT  # noqa: E402
import matplotlib  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.animation import FuncAnimation, FFMpegWriter  # noqa: E402
from matplotlib.patches import Circle  # noqa: E402
import numpy as np  # noqa: E402

matplotlib.rcParams["savefig.bbox"] = "standard"   # fixed frame size for video
DPI = 150                                            # 7.0 in -> 1050 px wide
R_KCAL = 1.98720426e-3                               # kcal mol^-1 K^-1, as in Study 5's analysis
HARTREE_KCAL = 627.509474


def writer(fps):
    return FFMpegWriter(fps=fps, codec="libx264", bitrate=-1,
                        extra_args=["-pix_fmt", "yuv420p", "-crf", "22", "-movflags", "+faststart", "-preset", "slow"])


def finish(fig, anim, name, fps, poster_frame):
    anim.save(HERE / f"{name}.mp4", writer=writer(fps), dpi=DPI)
    anim._func(poster_frame)   # redraw the poster frame, then save it as the PNG shown before playback
    fig.savefig(HERE / f"{name}.png", dpi=DPI)
    plt.close(fig)
    print(f"wrote {name}.mp4 and {name}.png")


def panel_label(ax, text):
    ax.text(-0.02, 1.04, text, transform=ax.transAxes, ha="right", va="bottom", fontweight="bold")


# ---------------------------------------------------------------- Study 5: heat leaving the sheet
def read_profiles(text):
    """Per frame: time (ps), sheet kinetic energy sum and count, and PDMS count and kinetic energy in 1 A bins
    of distance from the mean sheet plane, folded over both faces (as analyze_interface.profile does)."""
    lines = text.splitlines()
    out, i = [], 0
    while i < len(lines):
        assert lines[i].startswith("ITEM: TIMESTEP")
        t = int(lines[i + 1]) * 0.00025
        n = int(lines[i + 3])
        lo, hi = map(float, lines[i + 7].split())
        assert lines[i + 8].split()[-3:] == ["type", "z", "c_kinetic"]
        arr = np.array([ln.split() for ln in lines[i + 9:i + 9 + n]], float)
        i += 9 + n
        carbon = arr[:, 0].astype(int) == 46
        lz = hi - lo
        phase = 2 * np.pi * (arr[:, 1] - lo) / lz
        origin = np.angle(np.exp(1j * phase[carbon]).mean())
        distance = abs(np.angle(np.exp(1j * (phase[~carbon] - origin)))) * lz / (2 * np.pi)
        edges = np.arange(int(lz / 2) + 1)
        count = np.histogram(distance, edges)[0]
        ke = np.histogram(distance, edges, weights=arr[~carbon, 2])[0]
        out.append((t, arr[carbon, 2].sum(), int(carbon.sum()), count, ke))
    return out


def interface():
    with ZipFile(RES / "interface/raw_runs.zip") as z:
        runs = sorted({n.split("/")[0] for n in z.namelist() if n.endswith("/profiles.dump")})
        assert len(runs) == 24, runs
        profiles = [read_profiles(z.read(f"{r}/profiles.dump").decode()) for r in runs]
        traces = [np.loadtxt(io.StringIO(z.read(f"{r}/release.dat").decode()), comments="#") for r in runs]
    nframe = min(len(p) for p in profiles)
    nbins = min(len(p[0][3]) for p in profiles)
    t = np.array([profiles[0][k][0] for k in range(nframe)])
    count = np.array([[sum(p[k][3][:nbins] for p in profiles)] for k in range(nframe)])[:, 0]
    ke = np.array([[sum(p[k][4][:nbins] for p in profiles)] for k in range(nframe)])[:, 0]
    sheet_ke = np.array([sum(p[k][1] for p in profiles) for k in range(nframe)])
    sheet_n = np.array([sum(p[k][2] for p in profiles) for k in range(nframe)])
    # Pool the 24 releases, then average 5 consecutive 1 ps frames so a few kelvin rise out of the noise.
    kernel = np.ones(5)
    smooth = lambda a: np.array([np.convolve(col, kernel, "same") for col in a.T]).T
    temp = np.divide(2 * smooth(ke), 3 * R_KCAL * smooth(count), out=np.full(ke.shape, np.nan), where=smooth(count) > 0)
    temp[:, count.mean(axis=0) < 30] = np.nan
    t_sheet = 2 * np.convolve(sheet_ke, kernel, "same") / (3 * R_KCAL * np.convolve(sheet_n, kernel, "same"))
    mid = np.arange(nbins) + 0.5
    ntr = min(len(tr) for tr in traces)
    tr_t = traces[0][:ntr, 0] * 0.00025
    tr_sheet = np.mean([tr[:ntr, 1] for tr in traces], axis=0)
    tr_pdms = np.mean([tr[:ntr, 2] for tr in traces], axis=0)

    fig, (a, b) = plt.subplots(1, 2, figsize=(7.0, 2.92), gridspec_kw={"width_ratios": [1.15, 1], "wspace": 0.32})
    fig.subplots_adjust(left=0.085, right=0.975, bottom=0.17, top=0.9)
    a.plot(mid, temp[0], color=LIGHT, lw=1.0)
    a.text(13.8, 289, "grey: polymer at release", color="0.5", fontsize=7.5, ha="right", va="center")
    prof, = a.plot([], [], color=BLUE, lw=1.4)
    sheet = a.errorbar([0], [t_sheet[0]], fmt="o", mfc="white", mec=VERMILION, mew=1.4, ms=7, color=VERMILION)
    sheet_pt = sheet[0]
    sheet_txt = a.text(0.5, t_sheet[0], "", color=VERMILION, fontsize=8, va="center")
    clock = a.text(0.97, 0.95, "", transform=a.transAxes, ha="right", va="top", fontsize=9)
    a.set_xlim(-0.6, 14)
    a.set_ylim(285, 365)
    a.set_xlabel("Distance from the sheet (Å)")
    a.set_ylabel("Temperature (K)")
    a.text(2.3, 289, "PDMS layers", color=BLUE, fontsize=8, va="center")
    panel_label(a, "(a)")
    b.plot(tr_t, tr_sheet, color=VERMILION, lw=0.6, alpha=0.25)
    b.plot(tr_t, tr_pdms, color=BLUE, lw=0.6, alpha=0.25)
    ls, = b.plot([], [], color=VERMILION, lw=1.4)
    lp, = b.plot([], [], color=BLUE, lw=1.4)
    cursor = b.axvline(0, color="0.6", lw=0.8)
    b.text(3, 358, "sheet", color=VERMILION, fontsize=8)
    b.text(3, 291, "all PDMS", color=BLUE, fontsize=8)
    b.set_xlim(0, 80)
    b.set_ylim(285, 365)
    b.set_xlabel("Time after release (ps)")
    b.set_ylabel("Mean temperature (K)")
    panel_label(b, "(b)")

    def draw(k):
        prof.set_data(mid, temp[k])
        sheet_pt.set_data([0], [t_sheet[k]])
        sheet_txt.set_position((0.5, t_sheet[k]))
        sheet_txt.set_text(f"sheet, {t_sheet[k]:.0f} K")
        clock.set_text(f"t = {t[k]:.0f} ps")
        keep = tr_t <= t[k]
        ls.set_data(tr_t[keep], tr_sheet[keep])
        lp.set_data(tr_t[keep], tr_pdms[keep])
        cursor.set_xdata([t[k], t[k]])
        return prof, sheet_pt, sheet_txt, clock, ls, lp, cursor

    anim = FuncAnimation(fig, draw, frames=nframe, interval=125)
    finish(fig, anim, "interface_heat", 8, 12)


# ---------------------------------------------------------------- Study 8: ring closure along the IRC
COVALENT = {"H": 0.31, "C": 0.76, "O": 0.66, "Si": 1.11}
DRAW = {"H": ("#bdbdbd", 0.20), "C": ("#404040", 0.30), "O": (VERMILION, 0.30), "Si": (ORANGE, 0.40)}


def read_xyz(path):
    lines = path.read_text().splitlines()
    frames, i = [], 0
    while i < len(lines) and lines[i].strip():
        n = int(lines[i])
        energy = float(re.search(r"E=(-?\d+\.\d+)", lines[i + 1])[1])
        rows = [ln.split() for ln in lines[i + 2:i + 2 + n]]
        frames.append((energy, [r[0] for r in rows], np.array([r[1:4] for r in rows], float)))
        i += 2 + n
    return frames


def kabsch(p, ref):
    pc, rc = p - p.mean(0), ref - ref.mean(0)
    u, _, vt = np.linalg.svd(pc.T @ rc)
    dmat = np.diag([1, 1, np.sign(np.linalg.det(u @ vt))])
    return pc @ (u @ dmat @ vt) + ref.mean(0)


MASS = {"H": 1.008, "C": 12.011, "O": 15.999, "Si": 28.086}
BOHR = 0.529177210903


def pathway():
    geo = RES / "pathway/geometries"
    back, fwd = read_xyz(geo / "irc_backward.xyz"), read_xyz(geo / "irc_forward.xyz")
    (e_react, _, react), = read_xyz_any(geo / "irc_backward_end.xyz")
    (e_prod, _, prod), = read_xyz_any(geo / "irc_forward_end.xyz")
    assert abs(back[0][0] - fwd[0][0]) < 1e-6, "both branches start at the saddle point"
    elements = back[0][1]
    ts = back[0][2]
    with (RES / "pathway/irc_profile.csv").open() as f:
        prof = list(csv.DictReader(f))
    side = lambda b: [r for r in prof if r["branch"] == b]
    assert len(side("backward")) == len(back) and len(side("forward")) == len(fwd)
    # Energies at the level used for the path, PBE0-D3(BJ)/def2-SVP, relative to the relaxed reactant.
    rel = lambda e: (e - e_react) * HARTREE_KCAL
    assert abs(rel(back[0][0]) - float(side("backward")[0]["energy_kcal_mol"])) < 0.01
    mass = np.array([MASS[e] for e in elements])
    mwdist = lambda x, y: float(np.sqrt((mass[:, None] * (x - kabsch(y, x)) ** 2).sum())) / BOHR
    # The stored IRC stops partway down each side; its ends were relaxed separately to the minima.
    nodes = [(react, float(side("backward")[-1]["arc_length"]) - mwdist(back[-1][2], react), 0.0, "leg")]
    nodes += [(x, float(r["arc_length"]), float(r["energy_kcal_mol"]), "irc") for (_, _, x), r in zip(back[::-1], side("backward")[::-1])]
    nodes += [(x, float(r["arc_length"]), float(r["energy_kcal_mol"]), "irc") for (_, _, x), r in list(zip(fwd, side("forward")))[1:]]
    nodes.append((prod, float(side("forward")[-1]["arc_length"]) + mwdist(fwd[-1][2], prod), rel(e_prod), "leg"))
    # The four atoms whose bonds change, found from the saddle-point distances in the IRC table.
    first = side("backward")[0]
    dist = np.linalg.norm(ts[:, None] - ts[None], axis=2)
    reacting = set()
    for name in ("O_h-Si_e", "Si_e-O_f", "O_f-H_h", "O_h-H_h"):
        e1, e2 = (part.split("_")[0] for part in name.split("-"))
        target = float(first[name + "_A"])
        _, i, j = min((abs(dist[i, j] - target), i, j) for i in range(len(ts)) for j in range(len(ts))
                      if i != j and elements[i] == e1 and elements[j] == e2)
        reacting |= {i, j}
    assert len(reacting) == 4
    centre = ts.mean(0)
    _, _, vt = np.linalg.svd(ts - centre)
    view = lambda x: (kabsch(x, ts) - centre) @ vt.T
    path_xyz, path_e, path_s, path_leg = [], [], [], []
    for (x0, s0, e0, k0), (x1, s1, e1, k1) in zip(nodes, nodes[1:]):
        leg = "leg" in (k0, k1)
        x0v, x1v = view(x0), view(x1)
        for f in np.linspace(0, 1, 16 if leg else 4, endpoint=False):
            path_xyz.append((1 - f) * x0v + f * x1v); path_e.append((1 - f) * e0 + f * e1)
            path_s.append((1 - f) * s0 + f * s1); path_leg.append(leg)
    path_xyz.append(view(nodes[-1][0])); path_e.append(nodes[-1][2]); path_s.append(nodes[-1][1]); path_leg.append(True)
    path_s, path_e = np.array(path_s), np.array(path_e)
    i_ts = int(np.argmax(path_e))
    hold = 14
    order = [0] * hold + list(range(i_ts)) + [i_ts] * (2 * hold) + list(range(i_ts, len(path_xyz))) + [len(path_xyz) - 1] * hold
    leg = np.array(path_leg)
    allxy = np.concatenate(path_xyz)

    fig = plt.figure(figsize=(7.0, 3.12))
    a = fig.add_axes([0.0, 0.02, 0.5, 0.88])
    b = fig.add_axes([0.6, 0.17, 0.37, 0.73])
    a.set_aspect("equal")
    a.axis("off")
    pad = 0.9
    a.set_xlim(allxy[:, 0].min() - pad, allxy[:, 0].max() + pad)
    a.set_ylim(allxy[:, 1].min() - pad, allxy[:, 1].max() + pad)
    label = fig.text(0.25, 0.955, "", ha="center", va="top", fontsize=9)
    fig.text(0.005, 0.955, "(a)", fontweight="bold", va="top")
    ns = np.array([n[1] for n in nodes]); ne = np.array([n[2] for n in nodes])
    b.plot(ns[1:-1], ne[1:-1], color=LIGHT, lw=1.3)
    b.plot(ns[:2], ne[:2], color=LIGHT, lw=1.1, ls=(0, (3, 2)))
    b.plot(ns[-2:], ne[-2:], color=LIGHT, lw=1.1, ls=(0, (3, 2)))
    trail, = b.plot([], [], color=VERMILION, lw=1.4)
    trail_in, = b.plot([], [], color=VERMILION, lw=1.2, ls=(0, (3, 2)))
    trail_out, = b.plot([], [], color=VERMILION, lw=1.2, ls=(0, (3, 2)))
    dot, = b.plot([], [], "o", mfc="white", mec=VERMILION, mew=1.4, ms=6, zorder=5)
    b.annotate(f"saddle point, {path_e[i_ts]:.1f}", (path_s[i_ts], path_e[i_ts]), (path_s[i_ts] + 0.6, path_e[i_ts] + 1.2), fontsize=7.5, color="0.3")
    b.text(ns[0], -3.4, "reactant", fontsize=7.5, color="0.3")
    b.text(ns[-1], ne[-1] - 3.4, "product", fontsize=7.5, color="0.3", ha="right")
    b.text(0.02, 0.97, "dashed: relaxed to the minimum", transform=b.transAxes, fontsize=7, color="0.45", va="top")
    b.set_xlabel("Reaction coordinate (amu$^{1/2}$ bohr)")
    b.set_ylabel("Energy (kcal mol$^{-1}$)")
    b.set_ylim(-5, 34)
    panel_label(b, "(b)")
    artists = []

    def stage(k):
        if k == 0: return "reactant: silanol chain end"
        if k == len(path_xyz) - 1: return "product: D3 ring and a shorter silanol chain"
        if abs(k - i_ts) <= 2: return "saddle point: H passes between the oxygens"
        return "the chain-end oxygen attacks silicon" if k < i_ts else "an Si–O bond breaks as the ring closes"

    def draw(idx):
        for art in artists:
            art.remove()
        artists.clear()
        k = order[idx]
        xyz = path_xyz[k]
        dist = np.linalg.norm(xyz[:, None] - xyz[None], axis=2)
        for i in range(len(xyz)):
            for j in range(i + 1, len(xyz)):
                bond = COVALENT[elements[i]] + COVALENT[elements[j]]
                if elements[i] == elements[j] == "H":
                    continue
                if i in reacting and j in reacting:
                    # Bonds that form or break fade with length and are dashed while stretched.
                    strength = np.clip((1.6 * bond - dist[i, j]) / (0.45 * bond), 0, 1)
                    if strength > 0:
                        whole = strength > 0.95
                        line, = a.plot(*xyz[[i, j], :2].T, color="#7f7f7f" if whole else VERMILION, lw=1.8,
                                       alpha=0.35 + 0.65 * strength, ls="-" if whole else (0, (2, 1.5)), zorder=2)
                        artists.append(line)
                elif dist[i, j] < 1.2 * bond:
                    line, = a.plot(*xyz[[i, j], :2].T, color="#7f7f7f", lw=1.8, zorder=2)
                    artists.append(line)
        for i in np.argsort(xyz[:, 2]):
            color, radius = DRAW[elements[i]]
            depth = (xyz[i, 2] - allxy[:, 2].min()) / np.ptp(allxy[:, 2])
            circ = Circle(xyz[i, :2], radius * (0.85 + 0.3 * depth), facecolor=color,
                          edgecolor="black" if i in reacting else "white", lw=1.1 if i in reacting else 0.6, zorder=3 + depth)
            a.add_patch(circ)
            artists.append(circ)
        label.set_text(stage(k))
        done = path_s <= path_s[k] + 1e-9
        first_leg = leg & (np.arange(len(leg)) < i_ts)
        irc = done & ~leg
        trail.set_data(path_s[irc], path_e[irc])
        sel = done & first_leg
        trail_in.set_data(np.append(path_s[sel], path_s[irc][:1]), np.append(path_e[sel], path_e[irc][:1]))
        sel = done & leg & ~first_leg
        trail_out.set_data(np.insert(path_s[sel], 0, path_s[irc][-1:]) if sel.any() else [], np.insert(path_e[sel], 0, path_e[irc][-1:]) if sel.any() else [])
        dot.set_data([path_s[k]], [path_e[k]])
        return artists + [label, trail, trail_in, trail_out, dot]

    anim = FuncAnimation(fig, draw, frames=len(order), interval=1000 / 24)
    finish(fig, anim, "pathway_ring_closure", 24, hold + i_ts + hold)


def read_xyz_any(path):
    """xyz frames whose comment line ends in E=<hartree>, whatever precedes it."""
    lines = path.read_text().splitlines()
    n = int(lines[0])
    energy = float(re.search(r"E=(-?\d+\.\d+)", lines[1])[1])
    rows = [ln.split() for ln in lines[2:2 + n]]
    return [(energy, [r[0] for r in rows], np.array([r[1:4] for r in rows], float))]


# ---------------------------------------------------------------- Study 9: the bias fills the well
def metadynamics():
    sys.path.insert(0, str(HERE.parent / "workshop/metadynamics"))
    import analyze as meta  # the study's own exact profile and state definitions
    run = "depth3_seed13823"
    with ZipFile(RES / "metadynamics/runs.zip") as z:
        biased = np.load(io.BytesIO(z.read(f"{run}/biased.npy")))
        plain = np.load(io.BytesIO(z.read(f"{run}/unbiased.npy")))
        hills = np.loadtxt(io.StringIO(z.read(f"{run}/biased.colvars.fill.hills.traj").decode()), comments="#")
    steps_per_ps = 250
    exact = meta.profile(meta.exact(3, 128)[1])        # kJ/mol on meta.MID, zero on the 8-11 A plateau
    h = meta.MID
    tb, hb = biased[:, 0] / steps_per_ps, biased[:, 1]
    tp, hp = plain[:, 0] / steps_per_ps, plain[:, 1]
    hill_t = hills[:, 0] / steps_per_ps
    gauss = np.exp(-0.5 * ((h[:, None] - hills[:, 1]) / hills[:, 2]) ** 2) * hills[:, 3] * 4.184  # kJ/mol per hill
    bias_cum = np.cumsum(gauss, axis=1)
    _, bound, lifted = meta.states(biased)
    plateau = (h >= 8) & (h <= 11)
    # Most filling happens in the first nanosecond, so frames are spaced more densely at early times.
    times = tb[-1] * np.linspace(0, 1, 241) ** 2.5
    window = 500.0   # ps, the length of the unbiased run, so both traces are judged over equal times
    _, pb, pl = meta.states(np.column_stack([plain, np.zeros(len(plain))]))
    plain_labels = pb[pb | pl]
    plain_trips = int(np.count_nonzero(np.diff(plain_labels)) // 2)

    fig, (a, b) = plt.subplots(1, 2, figsize=(7.0, 2.92), gridspec_kw={"width_ratios": [1, 1.25], "wspace": 0.3})
    fig.subplots_adjust(left=0.08, right=0.955, bottom=0.17, top=0.86)
    a.plot(h, exact, color="black", lw=1.3)
    fill = [a.fill_between(h, exact, exact, color=SKY, alpha=0.55, lw=0)]
    top, = a.plot(h, exact, color=BLUE, lw=1.1)
    ball, = a.plot([], [], "o", mfc=VERMILION, mec=VERMILION, ms=6, zorder=5)
    a.text(6.7, -11.5, "free energy F(h)", fontsize=7.5, ha="left")
    a.text(0.97, 0.06, "blue: F + bias, level at 8–11 Å", transform=a.transAxes, ha="right", fontsize=7.5, color=BLUE)
    a.set_xlim(2, 12)
    a.set_ylim(exact.min() - 2, 8)
    a.set_xlabel("Height of segment centre, h (Å)")
    a.set_ylabel("Energy (kJ mol$^{-1}$)")
    panel_label(a, "(a)")
    ghost, = b.plot([], [], color="0.6", lw=0.8)
    trace, = b.plot([], [], color=BLUE, lw=0.6)
    b.axhspan(7, 12, color=LIGHT, alpha=0.6, lw=0)
    b.text(1.01, 9.5, "lifted", transform=b.get_yaxis_transform(), fontsize=7.5, color="0.4", rotation=90, va="center")
    b.text(1.01, 3.7, "bound", transform=b.get_yaxis_transform(), fontsize=7.5, color="0.4", rotation=90, va="center")
    counter = b.text(1.0, 1.04, "", transform=b.transAxes, fontsize=8, ha="right", va="bottom")
    note = b.text(0.02, 0.95, "", transform=b.transAxes, fontsize=7.5, color="0.4", va="top", zorder=6,
                  bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="none", alpha=0.85))
    b.set_ylim(2, 12)
    b.set_xlabel("Simulated time (ps)")
    b.set_ylabel("h (Å)")
    panel_label(b, "(b)")

    def draw(k):
        tnow = times[k]
        nh = int(np.searchsorted(hill_t, tnow, side="right"))
        bias = bias_cum[:, nh - 1] if nh else np.zeros_like(h)
        bias = bias - bias[plateau].mean()        # the bias's level on the plateau is irrelevant to F
        fill[0].remove()
        fill[0] = a.fill_between(h, exact, exact + bias, color=SKY, alpha=0.55, lw=0)
        top.set_ydata(exact + bias)
        i = max(int(np.searchsorted(tb, tnow, side="right")) - 1, 0)
        hnow = hb[i]
        ball.set_data([hnow], [np.interp(hnow, h, exact + bias)])
        lo = max(tnow - window, 0.0)
        b.set_xlim(lo, lo + window)
        sel = (tb >= lo) & (tb <= tnow)
        trace.set_data(tb[sel], hb[sel])
        if lo < tp[-1]:
            ghost.set_data(tp, hp)
            note.set_text(f"grey: no bias, {plain_trips} round trips in 500 ps")
        else:
            ghost.set_data([], [])
            note.set_text("")
        labels = bound[:i + 1][(bound | lifted)[:i + 1]]
        trips = int(np.count_nonzero(np.diff(labels)) // 2) if len(labels) > 1 else 0
        counter.set_text(f"{tnow / 1000:.2f} ns · {nh:,} hills · {trips} round trips with bias")
        return fill[0], top, ball, trace, ghost, counter, note

    anim = FuncAnimation(fig, draw, frames=len(times), interval=50)
    finish(fig, anim, "metadynamics_filling", 20, 150)


ALL = {"interface": interface, "pathway": pathway, "metadynamics": metadynamics}

if __name__ == "__main__":
    for name in sys.argv[1:] or ALL:
        ALL[name]()
