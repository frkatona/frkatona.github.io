"""One figure for each Key insight on the study pages and for each cross-study thread.

    python make_insights.py                 # all figures
    python make_insights.py contact pathway # only these studies (or "threads")

Figures read the notebook's result files where an insight rests on a result; the few illustrative ones say so in
their captions (work/guide_build/insight_content.py). Output: <study>_<n>.png and thread_<n>.png beside this script.
"""
import csv
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "concepts"))
sys.path.insert(0, str(HERE.parent / "workshop"))
import figstyle as fs  # noqa: E402  (sets the rc style)
from figstyle import BLUE, VERMILION, GREEN, PINK, ORANGE, SKY, GRAY, LIGHT, ordered, schematic_axes, atom, bond, arrow  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

RES = HERE.parent / "results"
R_KCAL, R_J = 1.987204e-3, 8.314462618
KT300_KJ = R_J * 300 / 1000
HC_K = 1.438776877
FIGSIZE = (3.4, 2.5)


def rows(path):
    with open(RES / path, newline="") as handle:
        return list(csv.DictReader(handle))


def load(path):
    return json.loads((RES / path).read_text())


def col(data, key, cast=float):
    return np.array([cast(r[key]) for r in data])


def save(fig, name):
    fig.savefig(HERE / f"{name}.png")
    plt.close(fig)
    print(f"wrote {name}.png")


def openpts(ax, x, y, color, yerr=None, xerr=None, ms=5, **kw):
    ax.errorbar(x, y, yerr=yerr, xerr=xerr, fmt="o", mfc="white", mec=color, color=color, ms=ms, mew=1.2, capsize=0, **kw)


def qweight(nu, t):
    x = HC_K * np.asarray(nu, float) / t
    return x**2 * np.exp(-x) / (-np.expm1(-x)) ** 2


def hbars(ax, labels, values, colors, fmt="{:.1f}", xlabel="", pad=0.02):
    y = np.arange(len(labels))[::-1]
    ax.barh(y, values, color=colors, height=0.6)
    span = max(abs(v) for v in values)
    for yy, v in zip(y, values):
        ax.text(v + (pad * span if v >= 0 else -pad * span), yy, fmt.format(v), va="center", ha="left" if v >= 0 else "right", fontsize=8)
    ax.set_yticks(y, labels)
    ax.tick_params(axis="y", length=0)
    ax.set_xlabel(xlabel)


# ---------------------------------------------------------------- Study 1: contact
def contact_1():
    import contact_mc as mc
    kt = 8.617333262e-5 * 300
    tops = np.arange(6.0, 20.01, 1.0)
    probs = []
    for top in tops:
        mc.HEIGHT_MAX = top
        probs.append(mc.grid_probability(mc.SITE_DEPTH_EV, kt, nheight=int(64 * (top - mc.HEIGHT_MIN)), nangle=240))
    mc.HEIGHT_MAX = 12.0
    fig, ax = plt.subplots(figsize=FIGSIZE)
    ax.plot(tops, np.array(probs) * 100, color=BLUE)
    i = int(np.argmin(abs(tops - 12)))
    openpts(ax, [12], [probs[i] * 100], VERMILION)
    ax.annotate("Study 1's range\n(2–12 Å)", (12, probs[i] * 100), (13.6, probs[i] * 100 + 9), fontsize=8, color=VERMILION,
                arrowprops=dict(arrowstyle="-", color=VERMILION, lw=0.7))
    ax.set_xlabel("Highest sampled height (Å)")
    ax.set_ylabel("Contact probability (%)")
    ax.set_ylim(0, max(probs) * 100 * 1.15)
    save(fig, "contact_1")


def contact_2():
    data = rows("contact/summary.csv")
    fig, ax = plt.subplots(figsize=FIGSIZE)
    for temp, color in zip((300, 350), ordered(2, 0.25, 0.7)):
        sub_ = [r for r in data if float(r["temperature_K"]) == temp]
        x = np.array([float(r["depth_scale"]) for r in sub_])
        y = np.array([float(r["mc_probability"]) for r in sub_]) * 100
        e = np.array([float(r["ci95_halfwidth"]) for r in sub_]) * 100
        ax.plot(x, y, color=color, lw=0.9)
        openpts(ax, x, y, color, yerr=e)
        ax.text(1.215, y[-1], f"{temp} K", color=color, va="center", fontsize=8)
        if temp == 300:
            ax.annotate("", (1.2, y[2]), (1.2, y[1]), arrowprops=dict(arrowstyle="-|>", color=GRAY, lw=0.8, mutation_scale=8))
            ax.plot([1.0, 1.2], [y[1], y[1]], color=GRAY, lw=0.6, ls=(0, (2, 2)))
            ax.text(1.185, (y[1] + y[2]) / 2, f"+{y[2] - y[1]:.1f}\npoints", fontsize=8, ha="right", va="center", color=GRAY)
    ax.set_xlim(0.75, 1.3)
    ax.set_xticks([0.8, 1.0, 1.2], ["0.8×", "1.0×", "1.2×"])
    ax.set_xlabel("Well depth (relative to 0.05 eV)")
    ax.set_ylabel("Contact probability (%)")
    save(fig, "contact_2")


def contact_3():
    data = rows("contact/summary.csv")
    acc = col(data, "acceptance_mean") * 100
    diff = col(data, "mc_minus_reference_pp")
    hw = col(data, "ci95_halfwidth") * 100
    temps = col(data, "temperature_K")
    fig, ax = plt.subplots(figsize=FIGSIZE)
    ax.axhline(0, color="0.6", lw=0.8)
    for k, (temp, color) in enumerate(zip((300, 350), ordered(2, 0.25, 0.7))):
        m = temps == temp
        openpts(ax, acc[m], diff[m], color, yerr=hw[m])
        ax.text(0.03, 0.95 - 0.08 * k, f"{temp:.0f} K", transform=ax.transAxes, color=color, fontsize=8, va="top")
    ax.text(0.97, 0.05, "bars: 95% intervals", transform=ax.transAxes, ha="right", fontsize=7.5, color="0.4")
    ax.set_xlabel("Monte Carlo acceptance rate (%)")
    ax.set_ylabel("Monte Carlo − exact (% points)")
    ax.set_ylim(-0.6, 0.6)
    ax.set_xlim(acc.min() - 3, acc.max() + 3)
    save(fig, "contact_3")


# ---------------------------------------------------------------- Study 2: geometry
def geometry_1():
    fig, ax = schematic_axes(xlim=(0, 10), ylim=(0, 7.4), figsize=(3.9, 2.9))
    d = 2.2
    for k, (y, name, shift) in enumerate(((1.0, "A", 0.0), (1.0 + d, "B", 0.6), (1.0 + 2 * d, "A", 0.0))):
        xs = np.arange(1.0 + shift, 7.6, 1.2)
        ax.plot([0.8, 7.8], [y, y], color=LIGHT, lw=0.8, zorder=1)
        for x in xs:
            atom(ax, (x, y), "C", scale=1.25)
        ax.text(0.35, y, name, fontsize=9, va="center", ha="center", fontweight="bold", color=GRAY)
    arrow(ax, (8.4, 1.0), (8.4, 1.0 + d), color=BLUE, both=True)
    ax.text(8.7, 1.0 + d / 2, "d", color=BLUE, fontsize=9, va="center", style="italic")
    arrow(ax, (9.4, 1.0), (9.4, 1.0 + 2 * d), color=VERMILION, both=True)
    ax.text(9.7, 1.0 + d, "c = 2d", color=VERMILION, fontsize=9, va="center", rotation=90)
    ax.text(4.3, 6.75, "one repeating cell holds an A and a B layer", fontsize=8, ha="center", color=GRAY)
    save(fig, "geometry_1")


def geometry_2():
    fig, ax = plt.subplots(figsize=FIGSIZE)
    rng = np.random.default_rng(5)
    for k, (path, color, name) in enumerate((("proxy/runs.csv", BLUE, "1.4589 Å\n(model's own)"),
                                             ("proxy/lattice_1.42A/runs.csv", VERMILION, "1.42 Å\n(graphite, measured)"))):
        stress = col(rows(path), "sheet_stress_eq_N_m")
        x = k + rng.uniform(-0.15, 0.15, len(stress))
        ax.scatter(x, stress, s=12, facecolor="white", edgecolor=color, lw=0.9)
        ax.text(k, stress.min() - 0.12 if k else 0.12, f"mean {stress.mean():.2f}".replace("-", "−"), ha="center", va="top" if k else "bottom", fontsize=8, color=color)
    ax.axhline(0, color="0.6", lw=0.8)
    ax.set_xticks([0, 1], ["1.4589 Å\n(model's own)", "1.42 Å\n(graphite, measured)"])
    ax.tick_params(axis="x", length=0)
    ax.set_xlim(-0.6, 1.6)
    ax.set_ylim(-3.2, 0.7)
    ax.set_ylabel("In-plane sheet stress (N m$^{-1}$)")
    ax.text(1.0, 0.45, "compressed: buckles", ha="center", fontsize=7.5, color=VERMILION)
    save(fig, "geometry_2")


def _graphene(n=8, a=1.42):
    pts = []
    a1, a2 = np.array([1.5 * a, math.sqrt(3) / 2 * a]), np.array([1.5 * a, -math.sqrt(3) / 2 * a])
    for i in range(n):
        for j in range(n):
            o = i * a1 + j * a2
            pts += [o, o + np.array([a, 0.0])]
    cell = np.array([n * a1, n * a2])
    return np.array(pts), cell


def _neighbors(pts, cell, cut=1.6):
    inv = np.linalg.inv(cell.T)
    counts = []
    for p in pts:
        d = pts - p
        f = d @ inv.T
        f -= np.round(f)
        dist = np.linalg.norm(f @ cell, axis=1)
        counts.append(int(((dist > 0.1) & (dist < cut)).sum()))
    return np.array(counts)


def geometry_3():
    pts, cell = _graphene()
    cases = [("perfect", pts)]
    cases.append(("one atom missing", np.delete(pts, 40, axis=0)))
    moved = pts.copy()
    moved[40] += np.array([0.75, 0.0])
    cases.append(("one atom misplaced", moved))
    cases.append(("one atom duplicated", np.vstack([pts, pts[40] + np.array([0.05, 0.0])])))
    fig, ax = plt.subplots(figsize=FIGSIZE)
    width = 0.2
    for k, ((name, p), color) in enumerate(zip(cases, [GRAY, BLUE, VERMILION, GREEN])):
        c = _neighbors(p, cell)
        vals = [int((c == n).sum()) for n in range(1, 6)]
        x = np.arange(1, 6) + (k - 1.5) * width
        ax.bar(x, vals, width=width, color=color, label=name)
    ax.set_yscale("log")
    ax.set_ylim(0.6, 6000)
    ax.set_xticks(range(1, 6))
    ax.set_xlabel("Neighbors within 1.6 Å")
    ax.set_ylabel("Atoms")
    ax.legend(fontsize=7, loc="upper right", frameon=True, handlelength=1, borderpad=0.4)
    save(fig, "geometry_3")


# ---------------------------------------------------------------- Study 3: bulk
def bulk_1():
    fig, ax = plt.subplots(figsize=FIGSIZE)
    hbars(ax, ["COMPASS model", "commercial fluid"], [1.105, 0.96], [BLUE, GRAY], fmt="{:.3f}", xlabel="Density at 300 K (g cm$^{-3}$)")
    ax.set_xlim(0, 1.35)
    ax.text(0.03, 0.5, "+15% more polymer atoms per volume", transform=ax.transAxes, fontsize=8, color=VERMILION, ha="left", va="center")
    save(fig, "bulk_1")


def bulk_2():
    rg = col(rows("bulk/chains.csv"), "radius_of_gyration_A")
    fig, ax = plt.subplots(figsize=FIGSIZE)
    ax.hist(rg, bins=np.arange(10, 24.1, 1.0), color=SKY, edgecolor="white", lw=0.5)
    ax.axvline(rg.mean(), color=BLUE, lw=1.25)
    ax.axvline(16.8, color=VERMILION, lw=1.25, ls=(0, (3, 2)))
    ax.set_ylim(0, 13.5)
    ax.text(rg.mean() - 0.25, 13.2, f"melt mean\n{rg.mean():.1f} Å", color=BLUE, fontsize=8, ha="right", va="top")
    ax.text(17.05, 13.2, "ideal chain\n16.8 Å", color=VERMILION, fontsize=8, ha="left", va="top")
    ax.set_xlabel("Radius of gyration (Å)")
    ax.set_ylabel("Chains")
    save(fig, "bulk_2")


def bulk_3():
    th = rows("bulk/thermo.csv")
    t = col(th, "step") * 1e-3  # 1 fs steps -> ps
    rho = col(th, "density_g_cm3")
    fig, ax = plt.subplots(figsize=FIGSIZE)
    m, se = rho.mean(), rho.std(ddof=1) / math.sqrt(len(rho))
    ax.fill_between([t.min(), t.max()], m - 2 * se, m + 2 * se, color=LIGHT, alpha=0.7, lw=0)
    ax.plot(t, rho, color=BLUE, lw=0.9)
    openpts(ax, t, rho, BLUE, ms=3.5)
    ax.set_ylim(rho.min() - 0.002, rho.max() + 0.005)
    ax.text(0.02, 0.97, f"mean {m:.4f} ± {2 * se:.4f} g cm$^{{-3}}$ (naive 2 SE, gray)", transform=ax.transAxes, va="top", fontsize=7.5, color="0.35")
    ax.set_xlabel("Time (ps)")
    ax.set_ylabel("Density (g cm$^{-3}$)")
    save(fig, "bulk_3")


# ---------------------------------------------------------------- Study 4: proxy
def proxy_1():
    ref = load("proxy/summary.json")["reference"]
    fig, ax = plt.subplots(figsize=FIGSIZE)
    depths = sorted(ref["depths"], key=float)
    x = np.array([float(d) * 1000 for d in depths])
    ratio = np.array([ref["depths"][d]["tau_ps_this_window"] / ref["depths"][d]["tau_ps_reference"] for d in depths])
    lo = np.array([1 / ref["depths"][d]["rate_ratio_95"][1] for d in depths])
    hi = np.array([1 / ref["depths"][d]["rate_ratio_95"][0] for d in depths])
    ax.axhspan(1 / 1.2, 1.2, color=LIGHT, alpha=0.8, lw=0)
    ax.text(7.75, 1.0, "±20%: the size of\nthe effect studied", fontsize=7.5, va="center", color="0.35")
    openpts(ax, x, ratio, BLUE, yerr=[ratio - lo, hi - ratio])
    for xx, v in zip(x, ratio):
        ax.text(xx + 0.15, v, f"{v:.1f}×", fontsize=8, va="center", color=BLUE)
    ax.set_xlim(4.2, 9.6)
    ax.set_ylim(0, 5)
    ax.set_xticks(x)
    ax.set_xlabel("Well depth (meV)")
    ax.set_ylabel("Cooling time, relaxed ÷ 1.42 Å sheet")
    save(fig, "proxy_1")


def proxy_2():
    runs = rows("proxy/runs.csv")
    summ = load("proxy/summary.json")
    fig, ax = plt.subplots(figsize=FIGSIZE)
    depths = sorted({r["depth_eV"] for r in runs})
    rng = np.random.default_rng(3)
    for k, d in enumerate(depths):
        tau = np.array([float(r["tau_ps"]) for r in runs if r["depth_eV"] == d and r["resolved"] == "True"])
        x = k + rng.uniform(-0.18, 0.18, len(tau))
        ax.scatter(x, tau, s=12, facecolor="white", edgecolor=SKY, lw=0.9, zorder=2)
        s = summ["depths"][k]
        openpts(ax, [k + 0.32], [s["tau_ps"]], BLUE, yerr=[[s["tau_ps"] - s["tau_95_ps"][0]], [s["tau_95_ps"][1] - s["tau_ps"]]], zorder=3)
    ax.set_yscale("log")
    ax.set_xticks(range(len(depths)), [f"{float(d) * 1000:.1f}" for d in depths])
    ax.set_xlabel("Well depth (meV)")
    ax.set_ylabel("Cooling time (ps)")
    ax.text(0.02, 0.97, "single releases (light)\nall 16, resampled (dark, 95%)", transform=ax.transAxes, va="top", fontsize=7.5, color=GRAY)
    ax.set_xlim(-0.5, 2.7)
    save(fig, "proxy_2")


def proxy_3():
    hc = rows("phonons/heat_capacity.csv")
    t = col(hc, "T_K")
    model = col(hc, "cv_J_mol_K Lindsay-Broido (BNC.tersoff)")
    janaf = rows("phonons/janaf_graphite_cp.csv")
    tj, cj = col(janaf, "T_K"), col(janaf, "Cp_J_mol_K")
    fig, ax = plt.subplots(figsize=FIGSIZE)
    ax.axhline(3 * R_J, color=VERMILION, lw=1.25)
    ax.text(1180, 3 * R_J + 0.6, "classical MD, 3R", color=VERMILION, fontsize=8, ha="right")
    keep = tj <= 1200
    ax.plot(tj[keep], cj[keep], color=GRAY)
    openpts(ax, tj[keep], cj[keep], GRAY, ms=4)
    ax.text(820, 13.3, "graphite (JANAF)", color=GRAY, fontsize=8)
    ax.axvspan(300, 350, color=LIGHT, alpha=0.8, lw=0)
    ax.text(325, 1.5, "Studies\n4 and 5", fontsize=7.5, ha="center", color="0.35")
    ax.set_xlim(0, 1200)
    ax.set_ylim(0, 28)
    ax.set_xlabel("Temperature (K)")
    ax.set_ylabel("Heat capacity (J mol$^{-1}$ K$^{-1}$)")
    save(fig, "proxy_3")


# ---------------------------------------------------------------- Study 5: interface
def interface_1():
    summ = load("interface/summary.json")
    g = next(s for s in summ["scales"] if abs(s["scale"] - 1.0) < 1e-9) if any(abs(s["scale"] - 1.0) < 1e-9 for s in summ["scales"]) else summ["scales"][0]
    kappa = 0.16
    r = np.logspace(0, 3, 300) * 1e-9
    fig, ax = plt.subplots(figsize=FIGSIZE)
    for gv, ls in ((g["G_95"][0], (0, (3, 2))), (g["G"], "-"), (g["G_95"][1], (0, (3, 2)))):
        share = 1 / (1 + gv * 1e6 * r / kappa)
        ax.plot(r * 1e9, share * 100, color=BLUE, lw=1.25 if ls == "-" else 0.8, ls=ls)
    lk = kappa / (g["G"] * 1e6) * 1e9
    ax.axvline(lk, color=VERMILION, lw=0.8)
    ax.text(lk * 1.12, 82, f"κ/G ≈ {lk:.1f} nm", color=VERMILION, fontsize=8)
    ax.text(1.2, 12, "interface\nlimits", fontsize=8, color=GRAY)
    ax.text(150, 62, "polymer\nlimits", fontsize=8, color=GRAY)
    ax.set_xscale("log")
    ax.set_xlabel("Particle radius (nm)")
    ax.set_ylabel("Share of resistance at the interface (%)")
    ax.set_ylim(0, 100)
    save(fig, "interface_1")


def interface_2():
    cells = [r for r in rows("interface/cells.csv") if r["G"]]
    fig, ax = plt.subplots(figsize=FIGSIZE)
    scales = sorted({r["scale"] for r in cells})
    for k, (sc, color) in enumerate(zip(scales, ordered(len(scales)))):
        ok = [r for r in cells if r["scale"] == sc and r["resolved"] == "True"]
        bad = [r for r in cells if r["scale"] == sc and r["resolved"] != "True"]
        openpts(ax, col(ok, "contacts_per_nm2"), col(ok, "G"), color)
        if bad:
            ax.scatter(col(bad, "contacts_per_nm2"), col(bad, "G"), marker="x", s=22, color=color, lw=1)
        ax.text(0.98, 0.95 - 0.08 * k, f"{float(sc):.1f}× depth", transform=ax.transAxes, color=color, fontsize=8, ha="right", va="top")
    x, y = col(cells, "contacts_per_nm2"), col(cells, "G")
    ax.text(0.02, 0.95, f"r = {np.corrcoef(x, y)[0, 1]:.2f} (all {len(cells)} cells;\n× = decay not resolved)", transform=ax.transAxes, fontsize=7.5, va="top")
    ax.set_yscale("log")
    ax.set_xlabel("Contact density (nm$^{-2}$)")
    ax.set_ylabel("Release conductance G (MW m$^{-2}$ K$^{-1}$)")
    save(fig, "interface_2")


def interface_3():
    c = [r for r in rows("interface/curves.csv") if r["scale"] == "1.0"]
    seeds = sorted({r["seed"] for r in c})
    t = np.array([float(r["time_ps"]) for r in c if r["seed"] == seeds[0]])
    dt = np.mean([np.array([float(r["sheet_K"]) - float(r["PDMS_K"]) for r in c if r["seed"] == s]) for s in seeds], axis=0)
    dt = dt / dt[:20].mean()
    fig, ax = plt.subplots(figsize=FIGSIZE)
    ax.plot(t, dt, color=VERMILION, lw=0.9)
    ax.plot(t / 2.9, dt, color=BLUE, lw=0.9)
    ax.text(44, 0.62, "classical heat capacity\n(as simulated)", color=VERMILION, fontsize=8)
    ax.text(31, 0.98, "same G, quantum heat\ncapacity: 2.9× faster", color=BLUE, fontsize=8, va="top")
    ax.set_xlim(0, 80)
    ax.set_ylim(-0.1, 1.15)
    ax.set_xlabel("Time after release (ps)")
    ax.set_ylabel("Sheet − polymer ΔT (normalized)")
    save(fig, "interface_3")


# ---------------------------------------------------------------- Study 6: fragment
def fragment_1():
    d = [r for r in rows("fragment/dft.csv") if r["ring"] == "benzene" and r["tilt_deg"] == "0" and r["basis"] == "svp"]
    d.sort(key=lambda r: float(r["gap_A"]))
    gap = col(d, "gap_A")
    fig, ax = plt.subplots(figsize=FIGSIZE)
    ax.axhline(0, color="0.6", lw=0.8)
    for key, color, name, xy in (("PBE_CP_kJ_mol", VERMILION, "PBE alone", (2.62, 10)), ("D3BJ_kJ_mol", GREEN, "D3 dispersion", (2.42, -24.5)),
                                 ("interaction_kJ_mol", BLUE, "total", (3.25, -13.5))):
        v = col(d, key)
        ax.plot(gap, v, color=color)
        openpts(ax, gap, v, color, ms=4)
        ax.text(*xy, name, color=color, fontsize=8, va="center")
    ax.set_ylim(-30, 25)
    ax.set_xlim(2.3, 5.0)
    ax.set_xlabel("Gap above the ring (Å)")
    ax.set_ylabel("Interaction energy (kJ mol$^{-1}$)")
    save(fig, "fragment_1")


def fragment_2():
    fig, ax = plt.subplots(figsize=FIGSIZE)
    labels = ["Study 1 site (0.05 eV)", "one siloxane contact", "with naphthalene"]
    vals = [0.05 * 96.485 / KT300_KJ, 12.5 / KT300_KJ, 16.6 / KT300_KJ]
    hbars(ax, labels, vals, [SKY, BLUE, GREEN], fmt="{:.1f} kT", xlabel="Binding energy at 300 K (units of $k_\\mathrm{B}T$)")
    ax.axvline(1, color="0.6", lw=0.8, ls=(0, (3, 2)))
    ax.set_xlim(0, 8.6)
    save(fig, "fragment_2")


def fragment_3():
    d = [r for r in rows("fragment/dft.csv") if r["tilt_deg"] == "0" and r["basis"] == "svp"]
    fig, ax = plt.subplots(figsize=FIGSIZE)
    for ring, color in (("benzene", BLUE), ("naphthalene", GREEN)):
        sub = sorted((r for r in d if r["ring"] == ring), key=lambda r: float(r["gap_A"]))
        if len(sub) > 1:
            ax.plot(col(sub, "gap_A"), col(sub, "interaction_kJ_mol"), color=color, lw=0.9)
        openpts(ax, col(sub, "gap_A"), col(sub, "interaction_kJ_mol"), color)
        best = min(sub, key=lambda r: float(r["interaction_kJ_mol"]))
        ax.text(float(best["gap_A"]) + 0.12, float(best["interaction_kJ_mol"]) - 1.2, f"{ring}  {float(best['interaction_kJ_mol']):.1f}", color=color, fontsize=8, va="top")
    ax.axhline(0, color="0.6", lw=0.8)
    ax.set_ylim(-20, 10)
    ax.set_xlim(2.3, 5.0)
    ax.set_xlabel("Gap above the ring (Å)")
    ax.set_ylabel("Interaction energy (kJ mol$^{-1}$)")
    save(fig, "fragment_3")


# ---------------------------------------------------------------- Study 7: periodic
def _periodic(method, fine):
    d = [r for r in rows("periodic/energies.csv") if r["method"] == method and r["fine"] == fine]
    d.sort(key=lambda r: float(r["d"]))
    return col(d, "d"), col(d, "relative_meV_atom")


def periodic_1():
    fig, ax = plt.subplots(figsize=FIGSIZE)
    for method, color, name, xy in (("pbe", VERMILION, "PBE", (4.25, 8)), ("d3bj", BLUE, "PBE-D3(BJ)", (3.62, 25))):
        x, y = _periodic(method, "False")
        ax.plot(x, y, color=color)
        openpts(ax, x, y, color, ms=4)
        i = int(np.argmin(y))
        ax.annotate(f"{name}: {x[i]:.2f} Å", (x[i], y[i]), xy, fontsize=8, color=color,
                    arrowprops=dict(arrowstyle="-", color=color, lw=0.7))
    ax.set_xlabel("Interlayer spacing (Å)")
    ax.set_ylabel("Energy above minimum (meV per atom)")
    ax.set_ylim(-1, 30)
    save(fig, "periodic_1")


def periodic_2():
    fig, ax = plt.subplots(figsize=FIGSIZE)
    for fine, color, name in (("False", BLUE, "standard"), ("True", VERMILION, "fine")):
        x, y = _periodic("d3bj", fine)
        keep = (x > 3.1) & (x < 3.65)
        openpts(ax, x[keep], y[keep], color)
        i = int(np.argmin(y))
        c = np.polyfit(x[i - 1:i + 2], y[i - 1:i + 2], 2)
        xs = np.linspace(3.22, 3.53, 80)
        ax.plot(xs, np.polyval(c, xs), color=color, lw=0.9)
        xm = -c[1] / (2 * c[0])
        ax.plot([xm], [np.polyval(c, xm) - 0.12], marker="^", color=color, ms=5)
        ax.text(0.02, 0.97 - 0.09 * (fine == "True"), f"{name} settings: minimum {xm:.3f} Å", transform=ax.transAxes, ha="left", va="top", fontsize=8, color=color)
    ax.axvline(3.35, color="0.5", lw=0.7, ls=(0, (3, 2)))
    ax.text(3.36, 2.35, "lowest scan point\nand experiment, 3.35 Å", fontsize=7.5, ha="left", color="0.35")
    ax.set_xlim(3.12, 3.65)
    ax.set_ylim(-0.4, 3.6)
    ax.set_xlabel("Interlayer spacing (Å)")
    ax.set_ylabel("Energy above minimum (meV per atom)")
    save(fig, "periodic_2")


def periodic_3():
    fig, ax = plt.subplots(figsize=FIGSIZE)
    curv = {}
    for fine, color, name in (("False", BLUE, "standard"), ("True", VERMILION, "fine")):
        x, y = _periodic("d3bj", fine)
        i = int(np.argmin(y))
        lo, hi = max(i - 1, 0), min(i + 2, len(x))
        c = np.polyfit(x[lo:hi], y[lo:hi], 2)
        curv[name] = 2 * c[0]
        openpts(ax, x[lo:hi], y[lo:hi], color)
        xs = np.linspace(3.2, 3.55, 60)
        ax.plot(xs, np.polyval(c, xs) - np.polyval(c, -c[1] / (2 * c[0])), color=color, lw=0.9)
        ax.text(3.555, np.polyval(c, 3.55) - np.polyval(c, -c[1] / (2 * c[0])), f"{name}: {2 * c[0]:.0f} meV Å$^{{-2}}$", color=color, fontsize=8, va="center")
    ax.set_xlim(3.18, 3.85)
    ax.set_xlabel("Interlayer spacing (Å)")
    ax.set_ylabel("Energy above minimum (meV per atom)")
    save(fig, "periodic_3")


# ---------------------------------------------------------------- Study 8: pathway
def pathway_1():
    f = load("pathway/frequencies.json")
    fig, ax = plt.subplots(figsize=FIGSIZE)
    for k, (key, color, name) in enumerate((("reactant", VERMILION, "first structure (planar start)"), ("prereactive", BLUE, "folded conformer"))):
        nu = np.array(sorted(f[key]["frequencies_cm"]))[:12]
        x = np.arange(1, len(nu) + 1) + (k - 0.5) * 0.36
        ax.bar(x, nu, width=0.34, color=color)
        ax.text(0.03, 0.97 - 0.09 * k, name, transform=ax.transAxes, color=color, fontsize=8, va="top")
    ax.axhline(0, color="0.3", lw=0.8)
    ax.text(7.7, -95, "7 imaginary modes,\nshown as negative", fontsize=8, color=VERMILION, ha="left", va="center")
    ax.set_ylim(-150, 470)
    ax.set_xlabel("Vibrational mode, lowest first")
    ax.set_ylabel("Frequency (cm$^{-1}$)")
    ax.set_xticks([1, 4, 8, 12])
    save(fig, "pathway_1")


def pathway_2():
    f = load("pathway/frequencies.json")
    to_kcal = 627.5094740631
    e0 = f["prereactive"]["energy_Eh"]
    first, ts = (f["reactant"]["energy_Eh"] - e0) * to_kcal, (f["ts"]["energy_Eh"] - e0) * to_kcal
    fig, ax = plt.subplots(figsize=FIGSIZE)
    for x, e, name, color in ((0, first, "first\nstructure", VERMILION), (1, 0.0, "folded\nconformer", BLUE), (2.6, ts, "transition\nstate", GRAY)):
        ax.plot([x - 0.3, x + 0.3], [e, e], color=color, lw=2)
        ax.text(x, e - 2.2, name, color=color, fontsize=8, ha="center", va="top")
    arrow(ax, (2.15, first), (2.15, ts), color=VERMILION, both=True)
    ax.text(2.07, (first + ts) / 2, f"{ts - first:.1f}", color=VERMILION, fontsize=8, ha="right", va="center")
    arrow(ax, (3.1, 0), (3.1, ts), color=BLUE, both=True)
    ax.text(3.18, ts / 2, f"{ts:.1f}", color=BLUE, fontsize=8, va="center")
    ax.plot([0.3, 2.3], [first, first], color=VERMILION, lw=0.5, ls=(0, (2, 2)))
    ax.plot([1.3, 2.3], [0, 0], color=BLUE, lw=0.5, ls=(0, (2, 2)))
    ax.set_xlim(-0.5, 3.7)
    ax.set_ylim(-6, 31)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.set_ylabel("Energy (kcal mol$^{-1}$, PBE0-D3/SVP)")
    save(fig, "pathway_2")


def pathway_3():
    de = np.linspace(0, 10, 200)
    fig, ax = plt.subplots(figsize=FIGSIZE)
    for t, color in zip((500, 700, 900), ordered(3)):
        y = np.exp(de / (R_KCAL * t))
        ax.plot(de, y, color=color)
        ax.text(10.15, y[-1], f"{t} K", color=color, fontsize=8, va="center")
    openpts(ax, [5], [math.exp(5 / (R_KCAL * 700))], VERMILION)
    ax.annotate(f"{math.exp(5 / (R_KCAL * 700)):.0f}× at 700 K", (5, math.exp(5 / (R_KCAL * 700))), (1.0, 900), fontsize=8, color=VERMILION,
                arrowprops=dict(arrowstyle="-", color=VERMILION, lw=0.7))
    ax.set_yscale("log")
    ax.set_xlim(0, 11.2)
    ax.set_xlabel("Error in the barrier (kcal mol$^{-1}$)")
    ax.set_ylabel("Factor error in the rate")
    save(fig, "pathway_3")


def pathway_4():
    neb = rows("pathway/neb_profile.csv")
    ts = load("pathway/ladder.json")["kcal_vs_reactant"]["pbe0_svp"]["ts"]
    p, e = col(neb, "path_A"), col(neb, "energy_kcal_mol")
    fig, ax = plt.subplots(figsize=FIGSIZE)
    ax.plot(p, e, color=VERMILION, lw=0.9)
    openpts(ax, p, e, VERMILION, ms=4)
    ax.axhline(ts, color=BLUE, lw=1.0, ls=(0, (3, 2)))
    k = int(np.argmax(e))
    ax.text(p[k] + 0.25, e[k] + 0.3, f"band's highest image {e[k]:.1f}", color=VERMILION, fontsize=8, va="bottom")
    ax.text(p[0], ts + 0.8, f"refined saddle {ts:.1f}\n(one imaginary mode, −483 cm$^{{-1}}$)", color=BLUE, fontsize=8, ha="left", va="bottom")
    ax.set_ylim(-2, 38)
    ax.set_xlabel("Distance along the band (Å)")
    ax.set_ylabel("Energy (kcal mol$^{-1}$)")
    save(fig, "pathway_4")


FIGURES = {
    "contact": [contact_1, contact_2, contact_3],
    "geometry": [geometry_1, geometry_2, geometry_3],
    "bulk": [bulk_1, bulk_2, bulk_3],
    "proxy": [proxy_1, proxy_2, proxy_3],
    "interface": [interface_1, interface_2, interface_3],
    "fragment": [fragment_1, fragment_2, fragment_3],
    "periodic": [periodic_1, periodic_2, periodic_3],
    "pathway": [pathway_1, pathway_2, pathway_3, pathway_4],
}

# ---------------------------------------------------------------- Study 9: metadynamics
def metadynamics_1():
    s = next(r for r in rows("metadynamics/summary.csv") if r["scale"] == "1")
    fig, ax = plt.subplots(figsize=FIGSIZE)
    labels = ["segment centre\nbelow the cutoff", "both ends\nbelow the cutoff"]
    vals = [float(s["center_contact"]) * 100, float(s["contact"]) * 100]
    errs = [float(s["center_contact_hw95"]) * 100, float(s["contact_hw95"]) * 100]
    ax.bar([0, 1], vals, yerr=errs, color=[SKY, BLUE], width=0.55, error_kw=dict(capsize=0, lw=1, ecolor=GRAY))
    for x, v in zip([0, 1], vals):
        ax.text(x, v + 2.5, f"{v:.0f}%", ha="center", fontsize=8)
    ax.set_xticks([0, 1], labels)
    ax.tick_params(axis="x", length=0)
    ax.set_ylim(0, 50)
    ax.set_ylabel("Share of samples in contact (%)")
    save(fig, "metadynamics_1")


def metadynamics_2():
    reps = rows("metadynamics/replicas.csv")
    fig, ax = plt.subplots(figsize=FIGSIZE)
    for k, sc in enumerate(sorted({r["scale"] for r in reps}, key=float)):
        sub = [r for r in reps if r["scale"] == sc]
        c, b = col(sub, "control_trips"), col(sub, "biased_trips")
        for cc, bb in zip(c, b):
            ax.plot([k * 3, k * 3 + 1], [cc, bb], color=LIGHT, lw=0.8, zorder=1)
        openpts(ax, np.full(len(c), k * 3.0), c, GRAY, ms=4.5)
        openpts(ax, np.full(len(b), k * 3.0 + 1), b, BLUE, ms=4.5)
    ax.set_xticks([0, 1, 3, 4], ["plain", "biased", "plain", "biased"])
    ax.text(0.5, -0.24, "50 meV per site", transform=ax.get_xaxis_transform(), ha="center", fontsize=8, color=GRAY)
    ax.text(3.5, -0.24, "3× deeper well", transform=ax.get_xaxis_transform(), ha="center", fontsize=8, color=GRAY)
    ax.set_xlim(-0.6, 4.6)
    ax.set_ylabel("Round trips per 500 ps window")
    save(fig, "metadynamics_2")


def metadynamics_3():
    s = next(r for r in rows("metadynamics/summary.csv") if r["scale"] == "1")
    tops = np.array([9, 10, 12])
    val = np.array([float(s[f"delta_{t}"]) for t in tops])
    hw = np.array([float(s[f"delta_{t}_hw95"]) for t in tops])
    exact = np.array([float(s[f"delta_{t}_exact"]) for t in tops])
    fig, ax = plt.subplots(figsize=FIGSIZE)
    ax.plot(tops, exact, color=GRAY, lw=0.9, ls=(0, (3, 2)))
    ax.text(12.1, exact[-1] + 0.12, "exact", color=GRAY, fontsize=8)
    openpts(ax, tops, val, BLUE, yerr=hw)
    ax.text(9.1, val[0] + 0.15, "metadynamics", color=BLUE, fontsize=8)
    ax.set_xticks(tops, ["7–9", "7–10", "7–12"])
    ax.set_xlim(8.5, 13)
    ax.set_ylim(0, 3)
    ax.set_xlabel("Heights counted as lifted (Å)")
    ax.set_ylabel("Lifting penalty (kJ mol$^{-1}$)")
    save(fig, "metadynamics_3")


# ---------------------------------------------------------------- Study 10: stacking
def stacking_1():
    s = rows("stacking/search.csv")
    names = sorted({r["nearest"] for r in s})
    counts = [sum(r["nearest"] == n for r in s) for n in names]
    fig, ax = plt.subplots(figsize=FIGSIZE)
    ax.bar(range(len(names)), counts, color=[BLUE, SKY][: len(names)], width=0.55)
    for x, v in enumerate(counts):
        ax.text(x, v + 0.5, str(v), ha="center", fontsize=8)
    ax.set_xticks(range(len(names)), names)
    ax.set_ylim(0, 27)
    ax.set_xlabel("Where each of the 40 random starts ended")
    ax.set_ylabel("Relaxations")
    ax.text(0.5, 24.5, "mirror images of one Bernal stacking", ha="center", fontsize=8, color=GRAY)
    save(fig, "stacking_1")


def stacking_2():
    p = rows("stacking/perturbations.csv")
    fig, ax = plt.subplots(figsize=FIGSIZE)
    ax.axhline(0, color="0.6", lw=0.8)
    for k, (lab, color) in enumerate(zip(("AA", "SP", "AB", "BA"), (VERMILION, ORANGE, BLUE, SKY))):
        sub = [r for r in p if r["label"] == lab]
        x, y = col(sub, "displacement_A"), col(sub, "energy_change") * 1000  # meV -> µeV per atom
        openpts(ax, x + (k - 1.5) * 0.002, y, color)
        ax.text(0.47, 0.95 - 0.08 * k, lab, transform=ax.transAxes, ha="left", va="top", color=color, fontsize=8)
    ax.text(0.5, 0.06, "below zero: the start\nwas not a minimum", transform=ax.transAxes, fontsize=7.5, color=VERMILION, ha="center")
    ax.set_xlim(-0.03, 0.03)
    ax.set_xlabel("Sideways displacement (Å)")
    ax.set_ylabel("Energy change (µeV per atom)")
    save(fig, "stacking_2")


def stacking_3():
    s = rows("stacking/slide.csv")
    x = col(s, "bond_lengths")
    fig, ax = plt.subplots(figsize=FIGSIZE)
    for key, color, name in (("fixed", VERMILION, "spacing held at 3.35 Å"), ("relaxed", BLUE, "spacing relaxed")):
        y = col(s, key)
        ax.plot(x, y, color=color)
        k = int(np.argmax(y))
        ax.text(0.75 if key == "fixed" else 0.95, 15.6 if key == "fixed" else 11.0, f"{name}: AA {y[k]:.1f}", color=color, fontsize=8)
    ax.set_xlim(0, x.max())
    ax.set_ylim(-0.5, 17)
    ax.set_xlabel("Sideways slide (C–C bond lengths)")
    ax.set_ylabel("Energy above AB (meV per atom)")
    save(fig, "stacking_3")


# ---------------------------------------------------------------- Study 11: validation
def validation_1():
    p = sorted((r for r in rows("validation/predictions.csv") if r["split"] == "test"), key=lambda r: float(r["gap_A"]))
    gap = col(p, "gap_A")
    model, copy = abs(col(p, "residual")), abs(col(p, "copy_residual"))
    fig, ax = plt.subplots(figsize=FIGSIZE)
    ax.plot(gap, model, color=VERMILION, lw=0.8)
    openpts(ax, gap, model, VERMILION)
    ax.plot(gap, copy, color=BLUE, lw=0.8)
    openpts(ax, gap, copy, BLUE)
    wins = int((copy < model).sum())
    ax.text(0.97, 0.95, "fitted model", transform=ax.transAxes, ha="right", va="top", color=VERMILION, fontsize=8)
    ax.text(0.97, 0.86, "copy of the 0° curve", transform=ax.transAxes, ha="right", va="top", color=BLUE, fontsize=8)
    ax.text(0.03, 0.06, f"the copy is closer at {wins} of {len(p)} gaps", transform=ax.transAxes, fontsize=7.5, color="0.35")
    ax.set_yscale("log")
    ax.set_xlabel("Gap above the ring, 50° tilt (Å)")
    ax.set_ylabel("Error against DFT (kJ mol$^{-1}$)")
    save(fig, "validation_1")


def validation_2():
    rng = np.random.default_rng(1234)
    true = lambda x: 12 * ((1 - np.exp(-1.7 * (x - 3.0))) ** 2 - 1)
    xt = np.array([2.6, 2.8, 3.2, 3.7, 4.4, 5.5])
    yt = true(xt) + rng.normal(0, 0.6, len(xt))
    xs = np.linspace(2.6, 5.5, 300)
    fig, ax = plt.subplots(figsize=FIGSIZE)
    ax.plot(xs, true(xs), color="black", lw=1.0, ls=(0, (3, 2)))
    c5 = np.polyfit(xt, yt, 5)
    ax.plot(xs, np.polyval(c5, xs), color=VERMILION)
    openpts(ax, xt, yt, BLUE)
    rms = math.sqrt(np.mean((np.polyval(c5, xs) - true(xs)) ** 2))
    ax.text(0.97, 0.06, f"degree 5: zero training error,\n{rms:.1f} kJ mol$^{{-1}}$ RMS from the true curve", transform=ax.transAxes, ha="right", fontsize=7.5, color=VERMILION)
    ax.text(5.45, true(5.45) + 0.9, "true curve", ha="right", fontsize=7.5)
    ax.set_xlabel("Separation (Å)")
    ax.set_ylabel("Energy (kJ mol$^{-1}$)")
    save(fig, "validation_2")


def validation_3():
    res = rows("validation/resamples.csv")
    ratio, mult = col(res, "ratio"), col(res, "multiplicity")
    lim = load("validation/cooling.json")["limits"]["ratio"]
    jack = load("validation/diagnostics.json")["small_sample"]["ratio_log_jackknife_t95"]
    fig, ax = plt.subplots(figsize=FIGSIZE)
    bins = np.linspace(0.3, 3.0, 55)
    ax.hist(ratio, bins=bins, weights=mult / mult.sum(), color=SKY, edgecolor="white", lw=0.4)
    for v in lim:
        ax.axvline(v, color=BLUE, lw=1.0, ls=(0, (3, 2)))
    ax.axvline(1, color=GRAY, lw=0.8)
    top = ax.get_ylim()[1]
    ax.set_ylim(0, top * 1.22)
    yb = top * 1.1
    ax.plot(jack, [yb, yb], color="0.25", lw=1.0)
    for v in jack:
        ax.plot([v, v], [yb - top * 0.03, yb + top * 0.03], color="0.25", lw=1.0)
    ax.text(jack[1] + 0.05, yb, f"t interval: {jack[0]:.2f}–{jack[1]:.2f}", color="0.25", fontsize=7.5, va="center")
    ax.text(lim[1] + 0.05, top * 0.85, f"bootstrap 95%:\n{lim[0]:.2f}–{lim[1]:.2f}", color=BLUE, fontsize=7.5, va="top")
    ax.text(2.22, top * 0.52, "8 independent\npreparations,\nnot 51,200\nreadings", fontsize=7.5, color=GRAY, va="top")
    ax.set_xlabel("Conductance ratio, 1.2× ÷ 0.8× depth")
    ax.set_ylabel("Share of resamples")
    save(fig, "validation_3")


def validation_4():
    d = load("validation/diagnostics.json")
    gaps = np.array([2.4, 2.8, 3.2, 3.7, 4.4, 5.5])
    loo = np.array(d["leave_one_gap_out_0deg"]["residuals"])
    test = np.array(d["held_out_50deg"]["residuals"])
    fig, ax = plt.subplots(figsize=FIGSIZE)
    ax.axhline(0, color=GRAY, lw=0.8)
    ax.plot(gaps, loo, color=BLUE, lw=0.8)
    openpts(ax, gaps, loo, BLUE)
    ax.plot(gaps, test, color=VERMILION, lw=0.8)
    openpts(ax, gaps, test, VERMILION)
    ax.text(5.55, 0.95, f"50°, held out\nMAE {d['held_out_50deg']['mae']:.2f}, all positive", color=VERMILION, fontsize=7.5, ha="right", va="bottom")
    ax.text(5.55, -0.75, f"0°, one gap left out\nMAE {d['leave_one_gap_out_0deg']['mae']:.2f}, mixed signs", color=BLUE, fontsize=7.5, ha="right", va="top")
    ax.set_xlim(2.2, 5.7)
    ax.set_ylim(-2.6, 7.4)
    ax.set_xticks(gaps)
    ax.set_xlabel("Lowest atom above the ring (Å)")
    ax.set_ylabel("Prediction − DFT (kJ mol$^{-1}$)")
    save(fig, "validation_4")


def validation_5():
    m = rows("validation/mlip.csv")
    gaps = np.array([2.4, 2.8, 3.2, 3.7, 4.4, 5.5])
    get = lambda tilt, key: np.array([float(next(r[key] for r in m if int(r["tilt_deg"]) == tilt and float(r["gap_A"]) == g)) for g in gaps])
    fit50 = get(50, "two_parameter_fit") - get(50, "DFT")
    fig, ax = plt.subplots(figsize=FIGSIZE)
    ax.axhline(0, color=GRAY, lw=0.8)
    for tilt, color in ((0, BLUE), (50, SKY)):
        e = get(tilt, "residual")
        ax.plot(gaps, e, color=color, lw=0.8)
        openpts(ax, gaps, e, color)
    ax.plot(gaps, fit50, color=VERMILION, lw=0.8)
    openpts(ax, gaps, fit50, VERMILION)
    ax.text(2.48, 6.1, "two-parameter fit, 50°", color=VERMILION, fontsize=7.5, va="center")
    ax.text(3.35, -5.4, "MACE-MP-0 + D3, 0°", color=BLUE, fontsize=7.5, va="center")
    ax.text(3.35, -7.0, "MACE-MP-0 + D3, 50°", color=SKY, fontsize=7.5, va="center")
    ax.set_xlim(2.2, 5.7)
    ax.set_ylim(-9.5, 7.5)
    ax.set_yticks([-8, -4, 0, 4])
    ax.set_xticks(gaps)
    ax.set_xlabel("Lowest atom above the ring (Å)")
    ax.set_ylabel("Prediction − DFT (kJ mol$^{-1}$)")
    save(fig, "validation_5")


# ---------------------------------------------------------------- Study 12: continuum
def continuum_1():
    kappa, g = 0.16, 16e6
    r = np.logspace(0, 2.7, 300) * 1e-9
    fig, ax = plt.subplots(figsize=FIGSIZE)
    ax.plot(r * 1e9, kappa / (g * r), color=BLUE)
    ax.plot(r * 1e9, kappa / (3 * g * r), color=VERMILION)
    ax.axhline(1, color="0.6", lw=0.8)
    for x, color, xy in ((kappa / g * 1e9, BLUE, (14, 1.5)), (kappa / (3 * g) * 1e9, VERMILION, (1.1, 0.22))):
        ax.plot([x], [1], marker="o", mfc="white", mec=color, ms=5, mew=1.2)
        ax.text(*xy, f"equal at {x:.1f} nm", color=color, fontsize=8)
    ax.text(60, 0.24, "resistances:\ninterface ÷ polymer", color=BLUE, fontsize=8)
    ax.text(1.1, 0.03, "times:\ninterface ÷ diffusion", color=VERMILION, fontsize=8)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Particle radius (nm)")
    ax.set_ylabel("Ratio")
    save(fig, "continuum_1")


def continuum_2():
    p = rows("continuum/pulse.csv")
    gs = sorted({r["G_MW_m2K"] for r in p}, key=float)
    fig, ax = plt.subplots(figsize=FIGSIZE)
    for gv, color in zip(gs, ordered(len(gs))):
        sub = [r for r in p if r["G_MW_m2K"] == gv]
        t, c = col(sub, "time_ns"), col(sub, "carbon_fraction")
        keep = t <= 40
        ax.plot(t[keep], c[keep], color=color)
        k = int(np.argmax(c))
        ax.text(t[k] + 0.8, c[k], f"G = {float(gv):.0f}", color=color, fontsize=7.5, va="center")
    ax.axvspan(0, 10, color=LIGHT, alpha=0.6, lw=0)
    ax.text(5, ax.get_ylim()[1] * 0.92, "beam on", ha="center", fontsize=8, color="0.35")
    ax.set_xlim(0, 40)
    ax.set_xlabel("Time (ns)")
    ax.set_ylabel("Share of the pulse energy in the carbon")
    save(fig, "continuum_2")


# ---------------------------------------------------------------- Study 13: phonons
def phonons_1():
    d = [r for r in rows("phonons/dos.csv") if r["potential"].startswith("Lindsay")]
    nu, g = col(d, "frequency_cm"), col(d, "dos_per_cm")
    w = qweight(nu, 300)
    fig, ax = plt.subplots(figsize=FIGSIZE)
    ax.fill_between(nu, 0, g * 1000, color=LIGHT, lw=0)
    ax.fill_between(nu, 0, g * w * 1000, color=BLUE, lw=0, alpha=0.85)
    share = (g * w).sum() / g.sum()
    ax.text(0.03, 0.95, f"gray: all modes (classical MD)\nblue: heat they hold at 300 K\n= {share:.0%} of classical", transform=ax.transAxes, va="top", fontsize=7.5)
    ax.set_xlim(0, 1800)
    ax.set_ylim(bottom=0)
    ax.set_xlabel("Frequency (cm$^{-1}$)")
    ax.set_ylabel("Density of states (10$^{-3}$/cm$^{-1}$)")
    save(fig, "phonons_1")


def phonons_2():
    hc = rows("phonons/heat_capacity.csv")
    t = col(hc, "T_K")
    lb, t89 = col(hc, "cv_J_mol_K Lindsay-Broido (BNC.tersoff)"), col(hc, "cv_J_mol_K Tersoff 1989 (SiC.tersoff)")
    ph = load("phonons/phonons.json")
    fig, ax = plt.subplots(figsize=FIGSIZE)
    keep = t <= 1500
    ax.plot(t[keep], lb[keep], color=BLUE)
    ax.plot(t[keep], t89[keep], color=VERMILION)
    g1 = ph["Lindsay-Broido (BNC.tersoff)"]["max_cm"]
    g2 = next(v for k, v in ph.items() if k.startswith("Tersoff"))["max_cm"]
    ax.text(1480, 6.0, f"Lindsay–Broido (G mode {g1:.0f} cm$^{{-1}}$)", color=BLUE, fontsize=7.5, ha="right")
    ax.text(1480, 4.0, f"Tersoff 1989 (G mode {g2:.0f} cm$^{{-1}}$)", color=VERMILION, fontsize=7.5, ha="right")
    ax.axvline(300, color="0.6", lw=0.8, ls=(0, (3, 2)))
    ax.text(310, 2, "300 K: both 7.4", fontsize=7.5, color="0.35")
    ax.set_xlim(0, 1500)
    ax.set_ylim(0, 25)
    ax.set_xlabel("Temperature (K)")
    ax.set_ylabel("Heat capacity (J mol$^{-1}$ K$^{-1}$)")
    save(fig, "phonons_2")


def phonons_3():
    a, b = load("phonons/gmode_k24.json"), load("phonons/gmode_k36.json")
    ea, eb = np.array(list(a["energies_eV_per_atom"].values())), np.array(list(b["energies_eV_per_atom"].values()))
    de = np.max(abs((eb - eb.min()) - (ea - ea.min()))) * 1000
    fig, ax = plt.subplots(figsize=FIGSIZE)
    x = [0, 1]
    openpts(ax, x, [a["g_mode_cm"], b["g_mode_cm"]], BLUE)
    ax.plot(x, [a["g_mode_cm"], b["g_mode_cm"]], color=BLUE, lw=0.9)
    ax.axhline(1575, color=GRAY, lw=0.8, ls=(0, (3, 2)))
    ax.text(1.55, 1576.5, "measured 1575", fontsize=8, color=GRAY, va="bottom", ha="right")
    ax.text(0.03, 0.06, f"relative energies changed by at most\n{de:.2f} meV per atom between the settings", transform=ax.transAxes, fontsize=7.5, color="0.35")
    for xx, v in zip(x, [a["g_mode_cm"], b["g_mode_cm"]]):
        ax.text(xx + 0.05, v - 3, f"{v:.0f}", fontsize=8, color=BLUE, va="top")
    ax.set_xticks(x, [f"{a['kmesh']}×{a['kmesh']} k-points\n{a['degauss_Ry']} Ry smearing", f"{b['kmesh']}×{b['kmesh']} k-points\n{b['degauss_Ry']} Ry smearing"])
    ax.set_xlim(-0.4, 1.6)
    ax.set_ylim(1500, 1590)
    ax.set_ylabel("PBE G-mode frequency (cm$^{-1}$)")
    save(fig, "phonons_3")


# ---------------------------------------------------------------- Study 14: absorption
def absorption_1():
    sp = rows("absorption/spectra.csv")
    e = col(sp, "energy_eV")
    fig, ax = plt.subplots(figsize=FIGSIZE)
    for mol, color in zip(("benzene", "coronene", "circumcoronene"), ordered(3, 0.15, 0.7)):
        y = col(sp, f"{mol}|lrc-wpbeh|ideal")
        ax.plot(e, y / y.max(), color=color)
        ax.text(e[np.argmax(y)], 1.04 + 0.1 * (mol == "circumcoronene"), mol, color=color, fontsize=7.5, ha="center")
        yb = col(sp, f"{mol}|b3lyp|ideal")
        ax.plot(e, yb / yb.max(), color=color, lw=0.7, ls=(0, (3, 2)))
    ax.axvline(1.534, color=VERMILION, lw=1.0)
    ax.text(1.6, 0.6, "808 nm", color=VERMILION, fontsize=8)
    ax.text(8.0, 1.3, "solid: LRC-ωPBEh;  dashed: B3LYP", ha="right", va="top", fontsize=7, color="0.35")
    ax.set_xlim(1.0, 8.0)
    ax.set_ylim(0, 1.33)
    ax.set_xlabel("Photon energy (eV)")
    ax.set_ylabel("Absorption (normalized)")
    save(fig, "absorption_1")


def absorption_2():
    ac = [r for r in rows("absorption/acenes.csv") if r["molecule"] == "naphthalene"]
    get = lambda fn, st, key: float(next(r for r in ac if r["functional"] == fn and r["state"] == st)[key])
    cols_ = [("experiment", get("b3lyp", "La", "expt_eV"), get("b3lyp", "Lb", "expt_eV"), GRAY),
             ("B3LYP", get("b3lyp", "La", "this_work_eV"), get("b3lyp", "Lb", "this_work_eV"), BLUE),
             ("LRC-ωPBEh", get("lrc-wpbeh", "La", "this_work_eV"), get("lrc-wpbeh", "Lb", "this_work_eV"), VERMILION)]
    fig, ax = plt.subplots(figsize=FIGSIZE)
    for k, (name, la, lb, color) in enumerate(cols_):
        for e, st, ls in ((la, "L$_a$", "-"), (lb, "L$_b$", (0, (3, 1.5)))):
            ax.plot([k - 0.3, k + 0.3], [e, e], color=color, lw=2, ls=ls)
            ax.text(k + 0.33, e, st, fontsize=8, va="center", color=color)
    ax.set_xticks(range(3), [c[0] for c in cols_])
    ax.tick_params(axis="x", length=0)
    ax.set_xlim(-0.5, 2.7)
    ax.set_ylim(3.95, 4.9)
    ax.set_ylabel("Naphthalene excitation energy (eV)")
    ax.text(1.0, 4.12, "wrong order", ha="center", fontsize=7.5, color=BLUE)
    save(fig, "absorption_2")


def absorption_3():
    ex = [r for r in rows("absorption/excitations.csv") if r["molecule"].startswith("circumcoron") and r["functional"] == "lrc-wpbeh"]
    e, f = col(ex, "energy_eV"), col(ex, "oscillator_strength")
    fig, ax = plt.subplots(figsize=FIGSIZE)
    markerline, stems, base = ax.stem(e, f, linefmt="-", markerfmt="o", basefmt=" ")
    plt.setp(stems, color=BLUE, lw=1.0)
    plt.setp(markerline, mfc="white", mec=BLUE, ms=4, mew=1.1)
    low = int(np.argmin(e))
    ax.annotate(f"lowest state {e[low]:.2f} eV,\nf = {f[low]:.3f} (dark)", (e[low], 0), (e[low] - 0.15, f.max() * 0.55), fontsize=7.5, color=VERMILION,
                arrowprops=dict(arrowstyle="-", color=VERMILION, lw=0.7))
    ax.axvline(1.534, color=VERMILION, lw=0.8, ls=(0, (3, 2)))
    ax.text(1.58, f.max() * 0.95, "808 nm", fontsize=7.5, color=VERMILION)
    ax.set_xlim(1.3, max(e) + 0.2)
    ax.set_xlabel("Excitation energy of circumcoronene (eV)")
    ax.set_ylabel("Oscillator strength")
    save(fig, "absorption_3")


def absorption_4():
    fits = load("absorption/absorption.json")["flake_fits"]
    fig, ax = plt.subplots(figsize=FIGSIZE)
    x = np.linspace(0, 0.43, 100)
    for fn, color, name in (("b3lyp", BLUE, "B3LYP"), ("lrc-wpbeh", VERMILION, "LRC-ωPBEh")):
        f = fits[fn]["lowest"]
        pts = np.array(f["points"])
        openpts(ax, 1 / np.sqrt(pts[:, 0]), pts[:, 1], color)
        ax.plot(x, f["a_eV"] + f["b_eV"] * x, color=color, lw=0.9)
        ax.text(0.42, 0.95 if fn == "lrc-wpbeh" else 0.45, f"{name}: {f['a_eV']:.1f} eV at infinite size", color=color, fontsize=7.5, ha="right")
    openpts(ax, [0], [0], GRAY, ms=6)
    ax.text(0.012, -0.05, "graphene: no gap", fontsize=7.5, color=GRAY, va="top")
    ax.axhline(1.534, color="0.5", lw=0.7, ls=(0, (3, 2)))
    ax.text(0.42, 1.6, "808 nm", ha="right", fontsize=7.5, color="0.4")
    ax.set_xlim(-0.01, 0.43)
    ax.set_ylim(-0.5, 6)
    ax.set_xlabel("1/√N$_\\mathrm{C}$")
    ax.set_ylabel("Lowest excitation (eV)")
    save(fig, "absorption_4")


# ---------------------------------------------------------------- Study 16: spectra
def spectra_1():
    vd, fl = rows("spectra/vdos.csv"), rows("spectra/spectral_flux.csv")
    nu = col(vd, "frequency_cm")
    s, p = col(vd, "sheet_modes_per_cm"), col(vd, "PDMS_modes_per_cm")
    s, p = s / np.trapezoid(s, nu), p / np.trapezoid(p, nu)
    nf, q = col(fl, "frequency_cm"), col(fl, "flux_fraction_per_cm_smoothed")
    fig, ax = plt.subplots(figsize=FIGSIZE)
    ax.fill_between(nu, 0, np.minimum(s, p) * 1000, color=LIGHT, lw=0)
    ax.plot(nf[nf < 1800], q[nf < 1800] * 1000 * 0.5, color=VERMILION, lw=1.1)
    ax.text(260, 2.3, "heat current\n(scaled ½)", color=VERMILION, fontsize=7.5)
    ax.text(900, 1.0, "shared vibrations\n(overlap of the two\ndensities of states)", color="0.35", fontsize=7.5)
    ax.set_xlim(0, 1800)
    ax.set_ylim(0, 3.2)
    ax.set_xlabel("Frequency (cm$^{-1}$)")
    ax.set_ylabel("Per unit frequency (10$^{-3}$/cm$^{-1}$)")
    save(fig, "spectra_1")


def spectra_2():
    sp = load("spectra/spectra.json")
    qf = sp["spectral_flux"]["quantum_factor_mean"]
    sheet = sp["heat_capacity_J_mol_atoms_K"]["sheet"] / (3 * R_J)
    pdms = sp["PDMS_cp_J_g_K_quantum"] / sp["PDMS_cp_J_g_K_classical"]
    fig, ax = plt.subplots(figsize=FIGSIZE)
    hbars(ax, ["interface conductance", "PDMS heat capacity", "carbon heat capacity"], [qf, pdms, sheet], [GREEN, BLUE, VERMILION], fmt="{:.2f}",
          xlabel="Quantum ÷ classical value at 300 K")
    ax.axvline(1, color="0.5", lw=0.8, ls=(0, (3, 2)))
    ax.set_xlim(0, 1.15)
    save(fig, "spectra_2")


def spectra_3():
    cq = load("spectra/spectra.json")["heat_capacity_kB_per_atom"]
    names = ["H", "C (methyl)", "O", "Si", "sheet"]
    fig, ax = plt.subplots(figsize=FIGSIZE)
    hbars(ax, ["PDMS H", "PDMS C", "PDMS O", "PDMS Si", "graphene C"], [cq[n] for n in names], [ORANGE, GRAY, VERMILION, SKY, BLUE], fmt="{:.2f}",
          xlabel="Heat capacity at 300 K ($k_\\mathrm{B}$ per atom)")
    ax.axvline(3, color="0.5", lw=0.8, ls=(0, (3, 2)))
    ax.text(2.95, 4.45, "classical 3", ha="right", fontsize=7.5, color="0.4")
    ax.set_xlim(0, 3.2)
    save(fig, "spectra_3")


def spectra_4():
    reps = rows("spectra/replications.csv")
    cells = [(r["seed"], float(r["release_G"]), float(r["G"])) for r in reps]
    cells.append(("87413", 87.5, 93.4))
    cells.sort(key=lambda c: c[1])
    fig, ax = plt.subplots(figsize=FIGSIZE)
    for k, (seed, rel, sus) in enumerate(cells):
        ax.plot([rel, sus], [k, k], color=LIGHT, lw=1.5, zorder=1)
        openpts(ax, [rel], [k], GRAY, zorder=2)
        openpts(ax, [sus], [k], BLUE, zorder=2)
    ax.set_yticks(range(len(cells)), [f"cell {c[0]}" for c in cells])
    ax.tick_params(axis="y", length=0)
    ax.text(0.02, 1.02, "one 80 ps release (Study 5)", transform=ax.transAxes, color=GRAY, fontsize=7.5)
    ax.text(0.98, 1.02, "220 ps sustained heating", transform=ax.transAxes, color=BLUE, fontsize=7.5, ha="right")
    ax.set_xscale("log")
    ax.set_xlim(7, 160)
    ax.set_xlabel("Conductance G (MW m$^{-2}$ K$^{-1}$)")
    save(fig, "spectra_4")


def spectra_5():
    tb = rows("spectra/trial_20ps_blocks.csv")
    nu = col(tb, "frequency_cm")
    keys = [k for k in tb[0] if k.startswith("block")]
    cum = np.array([col(tb, k) for k in keys])
    fig, ax = plt.subplots(figsize=FIGSIZE)
    for k, c in enumerate(cum):
        ax.plot(nu, c / c[-1] * 100, color=SKY, lw=0.8)
    pooled = cum.mean(axis=0)
    ax.plot(nu, pooled / pooled[-1] * 100, color=BLUE, lw=1.5)
    ax.axhline(100, color="0.6", lw=0.6)
    ax.text(0.1, 0.17, "dark: average the blocks first", transform=ax.transAxes, fontsize=7.5, color=BLUE)
    ax.text(0.1, 0.08, "light: each block divided by its own total", transform=ax.transAxes, fontsize=7.5, color=SKY)
    ax.set_xlim(0, 1500)
    ax.set_ylim(-500, 700)
    ax.set_xlabel("Frequency (cm$^{-1}$)")
    ax.set_ylabel("Heat carried below (%)")
    save(fig, "spectra_5")


# ---------------------------------------------------------------- Study 15: kinetics
def kinetics_1():
    rs = load("pathway/rates_summary.json")
    rt = rows("pathway/rates.csv")
    t, k = col(rt, "T_K"), col(rt, "k_qrrho_s")
    m = (t >= 430) & (t <= 510)
    ea = -np.polyfit(1 / t[m], np.log(k[m]), 1)[0] * R_KCAL
    kis = load("kinetics/kinetics.json")["kissinger_Ea_kcal"]
    labels = ["electronic barrier", "activation enthalpy, 500 K", "Arrhenius slope, 430–510 K", "Kissinger, simulated TGA"]
    vals = [rs["electronic_kcal_vs_reactant"]["ts"], rs["qrrho"]["dH_ts_kcal_at"]["500 K"], ea, kis]
    fig, ax = plt.subplots(figsize=FIGSIZE)
    hbars(ax, labels, vals, [GRAY, SKY, BLUE, GREEN], fmt="{:.1f}", xlabel="Energy (kcal mol$^{-1}$)")
    ax.set_xlim(0, 38)
    save(fig, "kinetics_1")


def kinetics_2():
    kis = load("kinetics/kinetics.json")["kissinger_Ea_kcal"]
    fig, ax = plt.subplots(figsize=FIGSIZE)
    openpts(ax, [0], [kis], BLUE)
    openpts(ax, [1], [42], GRAY, yerr=[3])
    ax.annotate("", (0.5, 42), (0.5, kis), arrowprops=dict(arrowstyle="<->", color=VERMILION, lw=0.9))
    ax.text(0.55, (42 + kis) / 2, f"{42 - kis:.0f} kcal mol$^{{-1}}$ the\none-step model\nleaves out", fontsize=7.5, color=VERMILION, va="center")
    ax.set_xticks([0, 1], ["model,\nKissinger", "PDMS,\nmeasured"])
    ax.tick_params(axis="x", length=0)
    ax.set_xlim(-0.5, 1.6)
    ax.set_ylim(25, 48)
    ax.set_ylabel("Apparent activation energy (kcal mol$^{-1}$)")
    save(fig, "kinetics_2")


def kinetics_3():
    best, pbe = load("kinetics/kinetics.json")["tga"], load("kinetics/pbe0_svp/kinetics.json")["tga"]
    fig, ax = plt.subplots(figsize=FIGSIZE)
    for data, color, name in ((best, BLUE, "CCSD(T) barrier"), (pbe, VERMILION, "PBE0-D3 barrier")):
        b = np.array([r["beta_K_min"] for r in data])
        tp = np.array([r["T_peak_K"] for r in data])
        ax.plot(b, tp, color=color, lw=0.9)
        openpts(ax, b, tp, color)
        ax.text(23.5, tp[-1], name, color=color, fontsize=8, va="center")
    ax.annotate("", (10, 490), (10, 408), arrowprops=dict(arrowstyle="<->", color=GRAY, lw=0.8))
    ax.text(10.6, 449, "83 K", fontsize=8, color=GRAY, va="center")
    ax.set_xscale("log")
    ax.set_xticks([2, 5, 10, 20], ["2", "5", "10", "20"])
    ax.set_xlim(1.6, 75)
    ax.set_ylim(370, 520)
    ax.set_xlabel("Heating rate (K/min)")
    ax.set_ylabel("Peak mass-loss temperature (K)")
    save(fig, "kinetics_3")


def kinetics_4():
    fig, ax = plt.subplots(figsize=FIGSIZE)
    for folder, color, name in (("kinetics", VERMILION, "G = 20"), ("kinetics/g85", BLUE, "G = 85")):
        h = rows(f"{folder}/pulse_history.csv")
        t = col(h, "time_s") * 1e9
        part, near = col(h, "particle_rise_fraction"), col(h, "rise_fraction_r=1.01R")
        keep = t <= 4
        ax.plot(t[keep], 300 + 700 * part[keep], color=color, lw=0.8, ls=(0, (3, 2)))
        ax.plot(t[keep], 300 + 700 * near[keep], color=color, lw=1.25)
        k = int(np.argmax(near))
        ax.text(1.25, 720 if name == "G = 85" else 335, f"{name}: polymer peaks at {300 + 700 * near[k]:.0f} K", color=color, fontsize=7.5)
    ax.text(0.98, 0.95, "dashed: particle\nsolid: polymer 0.3 nm out", transform=ax.transAxes, ha="right", va="top", fontsize=7.5, color="0.35")
    ax.set_xlim(0, 4)
    ax.set_ylim(290, 1020)
    ax.set_xlabel("Time after heating (ns)")
    ax.set_ylabel("Temperature (K)")
    save(fig, "kinetics_4")


# ---------------------------------------------------------------- cross-study threads (new figures)
def thread_4():
    kt = {300: R_KCAL * 300, 700: R_KCAL * 700}
    items = [("Study 1 site, 0.05 eV", 0.05 * 23.0605, 300), ("one siloxane contact, Study 6", 12.5 / 4.184, 300),
             ("ring-closure barrier, 700 K", 32.6, 700), ("ring-closure barrier, 300 K", 32.6, 300)]
    fig, ax = plt.subplots(figsize=FIGSIZE)
    vals = [e / kt[t] for _, e, t in items]
    hbars(ax, [n for n, _, _ in items], vals, [SKY, BLUE, ORANGE, VERMILION], fmt="{:.1f} kT", xlabel="Energy in units of $k_\\mathrm{B}T$")
    ax.set_xscale("log")
    ax.set_xlim(0.8, 200)
    ax.axvline(1, color="0.5", lw=0.8, ls=(0, (3, 2)))
    save(fig, "thread_4")


def thread_8():
    items = [("well depth ±20% (the effect\nStudies 4–5 set out to measure)", 1.2, LIGHT),
             ("graphene G mode,\ntwo Tersoff potentials", 2472 / 1689, BLUE),
             ("graphite stiffness,\ntwo numerical settings", 170 / 128, BLUE),
             ("flake size absorbing 808 nm,\nB3LYP vs LRC-ωPBEh", 457 / 147, BLUE),
             ("ring-closure rate at 700 K,\nPBE0 vs CCSD(T) barrier", math.exp(5.3 / (R_KCAL * 700)), VERMILION),
             ("conductance of one cell,\nrelease vs sustained", 79.2 / 10.3, VERMILION)]
    fig, ax = plt.subplots(figsize=(3.4, 2.9))
    hbars(ax, [n for n, _, _ in items], [v for _, v, _ in items], [c for _, _, c in items], fmt="{:.1f}×", xlabel="Ratio between the two estimates")
    ax.set_xscale("log")
    ax.set_xlim(1, 300)
    ax.tick_params(axis="y", labelsize=7.5)
    save(fig, "thread_8")


FIGURES.update({
    "metadynamics": [metadynamics_1, metadynamics_2, metadynamics_3],
    "stacking": [stacking_1, stacking_2, stacking_3],
    "validation": [validation_1, validation_2, validation_3, validation_4, validation_5],
    "continuum": [continuum_1, continuum_2],
    "phonons": [phonons_1, phonons_2, phonons_3],
    "absorption": [absorption_1, absorption_2, absorption_3, absorption_4],
    "spectra": [spectra_1, spectra_2, spectra_3, spectra_4, spectra_5],
    "kinetics": [kinetics_1, kinetics_2, kinetics_3, kinetics_4],
    "threads": [thread_4, thread_8],
})


if __name__ == "__main__":
    wanted = sys.argv[1:] or list(FIGURES)
    for key in wanted:
        for draw in FIGURES[key]:
            draw()
