"""Study 16 analysis: vibrational densities of states, quantum heat capacities and spectral heat flow.

    python analyze_spectra.py RUNDIR OUTDIR

RUNDIR holds vel_eq.dump, flux_1.dump ... flux_N.dump, flux_thermo.dat and lammps.log from in.spectra (LAMMPS real units:
velocities in A/fs, forces in kcal/mol/A, dumps every 16 steps of 0.25 fs = 4 fs).

* VDOS: mass-weighted velocity power spectra (Wiener-Khinchin), Hann window, normalized so each group
  integrates to 3N modes, smoothed with a 6 cm^-1 Gaussian.
* Quantum heat capacity: C = k_B * integral g(nu) x^2 e^x / (e^x - 1)^2 dnu, x = h nu / k_B T, at 300 K.
* Spectral heat flow (Saaskilahti et al.): q(nu) = -(1/2) Re[ sum_sheet F_i(nu).v_i(nu)* - sum_poly F_j(nu).v_j(nu)* ],
  with F the sheet-polymer cross force on each atom, computed for each 5 ps block and normalized so that it integrates to
  the block's mean power. The blocks are averaged before dividing by the mean power (a net current of a few kcal/mol/ps
  is small against the fluctuations, so single blocks can carry almost none), and standard errors use the ratio
  estimator. The mean power is checked against the thermostat tallies.
* Quantum weighting: <W> = integral q(nu) W(nu) / integral q(nu), the factor by which a heat current carried by
  these vibrations would shrink if each mode's heat capacity were quantum instead of classical.
Writes vdos.csv, spectral_flux.csv, spectra.json.
"""
import csv
import json
import math
import sys
from pathlib import Path

import numpy as np

DT_FS = 4.0
C_CM_PER_FS = 2.99792458e-5          # speed of light in cm/fs
HC_K = 1.438776877                    # cm K
KCAL_MOL_FS_TO_W = 4184 / 6.02214076e23 / 1e-15
MASS = {6: 12.01115, 13: 1.00797, 39: 15.9994, 44: 28.086, 46: 12.011}
NAME = {6: "C (methyl)", 13: "H", 39: "O", 44: "Si", 46: "C (sheet)"}
TEMP = 300.0


def read_dump(path, ncols):
    """Frames of a sorted 'dump custom': returns types (N,) and data (frames, N, ncols-2)."""
    frames, types = [], None
    with open(path) as handle:
        while True:
            line = handle.readline()
            if not line:
                break
            handle.readline(); handle.readline()
            n = int(handle.readline())
            for _ in range(5):
                handle.readline()
            block = np.fromstring("".join(handle.readline() for _ in range(n)), sep=" ").reshape(n, ncols)
            if types is None:
                types = block[:, 1].astype(int)
            frames.append(block[:, 2:].astype(np.float32))
    return types, np.array(frames)


def weight(nu_cm, temp=TEMP):
    x = np.where(nu_cm > 1e-6, HC_K * nu_cm / temp, 1e-6)
    return x**2 * np.exp(-x) / (-np.expm1(-x)) ** 2


def smooth(y, dnu, width_cm=6.0):
    k = np.arange(-int(4 * width_cm / dnu) - 1, int(4 * width_cm / dnu) + 2) * dnu
    kern = np.exp(-0.5 * (k / width_cm) ** 2)
    return np.convolve(y, kern / kern.sum(), mode="same")


def spectra(v, masses):
    """Mass-weighted power spectrum summed over atoms and directions; frequencies in cm^-1."""
    nt = v.shape[0]
    win = np.hanning(nt)[:, None, None]
    vf = np.fft.rfft(v * win, axis=0)
    power = (np.abs(vf) ** 2 * masses[None, :, None]).sum(axis=(1, 2))
    nu = np.fft.rfftfreq(nt, d=DT_FS) / C_CM_PER_FS
    return nu, power


AMU_A2_FS2_TO_KCAL_MOL = 1.66053907e-27 * 1e-10**2 / 1e-15**2 * 6.02214076e23 / 4184
KB_KCAL = 1.987204259e-3


def production_thermo(log):
    """Thermo rows (step temp c_ts c_tp f_hot f_sink etotal) of the last run in the log, the production stage."""
    lines = Path(log).read_text(errors="ignore").splitlines()
    start = max(i for i, line in enumerate(lines) if line.split()[:6] == ["Step", "Temp", "c_ts", "c_tp", "f_hot", "f_sink"])
    rows = []
    for line in lines[start + 1:]:
        if line.startswith("Loop time"):
            break
        parts = line.split()
        if len(parts) == 7 and parts[0].isdigit():
            rows.append([float(x) for x in parts])
    return np.array(rows)


BLOCK_FRAMES = 1250          # 5 ps of frames 4 fs apart


def block_result(types, data):
    """Spectral heat current of one block, normalized (Parseval) so that it integrates to the block's mean power."""
    vel, force = data[:, :, :3].astype(np.float64), data[:, :, 3:].astype(np.float64)
    sheet = types == 46
    masses = np.array([MASS[t] for t in types])
    n = vel.shape[0]
    q_t = -0.5 * ((force[:, sheet] * vel[:, sheet]).sum(axis=(1, 2)) - (force[:, ~sheet] * vel[:, ~sheet]).sum(axis=(1, 2)))
    vf, ff = np.fft.rfft(vel, axis=0), np.fft.rfft(force, axis=0)
    cross = (ff[:, sheet] * np.conj(vf[:, sheet])).sum(axis=(1, 2)) - (ff[:, ~sheet] * np.conj(vf[:, ~sheet])).sum(axis=(1, 2))
    wts = np.full(cross.shape, 2.0)
    wts[0] = 1.0
    if n % 2 == 0:
        wts[-1] = 1.0
    nu = np.fft.rfftfreq(n, d=DT_FS) / C_CM_PER_FS
    density = -0.5 * wts * cross.real / n**2 / (nu[1] - nu[0])      # kcal/mol/fs per cm^-1
    assert abs(density.sum() * (nu[1] - nu[0]) - q_t.mean()) <= 1e-6 * max(abs(q_t).mean(), 1e-12)
    kin = 0.5 * (masses[None, :, None] * vel**2).sum(axis=2) * AMU_A2_FS2_TO_KCAL_MOL
    return {"nu": nu, "density": density, "power": float(q_t.mean()), "atom_ke": kin.mean(axis=0),
            "t_sheet": float(kin[:, sheet].sum(axis=1).mean() / (1.5 * sheet.sum() * KB_KCAL)),
            "t_pdms": float(kin[:, ~sheet].sum(axis=1).mean() / (1.5 * (~sheet).sum() * KB_KCAL))}


def temperature_profile(pos_file, atom_ke, pm, pw, area, last=10, contact=5.0):
    """Polymer temperature against distance from the sheet, from the final positions and the per-atom kinetic energy of
    the last `last` blocks (50 ps; the atoms move a few angstrom in that time), and the steady-state conductance
    G = (heat flux per face) / (T_sheet - T of polymer atoms within `contact` angstrom of the sheet plane)."""
    pos = np.loadtxt(pos_file, skiprows=9)
    with open(pos_file) as handle:
        bounds = [handle.readline() for _ in range(8)][5:8]
    lz = float(bounds[2].split()[1]) - float(bounds[2].split()[0])
    types, z = pos[:, 1].astype(int), pos[:, 4]
    sheet = types == 46
    zs = z[sheet].mean()
    dist = np.abs((z - zs + lz / 2) % lz - lz / 2)
    temp_blocks = atom_ke[-last:] / (1.5 * KB_KCAL)                    # (blocks, atoms)
    temp = temp_blocks.mean(axis=0)
    rows = []
    for lo in np.arange(0.0, math.floor(lz / 2), 1.0):
        sel = (~sheet) & (dist >= lo) & (dist < lo + 1)
        if sel.sum() >= 5:
            rows.append({"from_A": float(lo), "to_A": float(lo + 1), "atoms": int(sel.sum()), "T_K": float(temp[sel].mean()),
                         "sem_K": float(temp_blocks[:, sel].mean(axis=1).std(ddof=1) / math.sqrt(last))})
    near = (~sheet) & (dist < contact)
    d_t = temp_blocks[:, sheet].mean(axis=1) - temp_blocks[:, near].mean(axis=1)
    flux = pm * KCAL_MOL_FS_TO_W / (2 * area * 1e-20)                 # W m^-2 per face
    flux_rel = pw.std(ddof=1) / math.sqrt(len(pw)) / pm
    dt_mean, dt_sem = float(d_t.mean()), float(d_t.std(ddof=1) / math.sqrt(last))
    g = flux / dt_mean / 1e6
    gap = (lz / 2 - zs) % lz                                          # in.spectra centres the cold slab at z = lz/2 (box units)
    to_slab = sorted([float(gap), float(lz - gap)])
    return {"bins": rows, "sheet_T_K": float(temp[sheet].mean()), "contact_A": contact, "contact_T_K": float(temp[near].mean()),
            "interface_drop_K": dt_mean, "interface_drop_sem_K": dt_sem, "flux_per_face_MW_m2": flux / 1e6,
            "G_steady_MW_m2K": g, "G_steady_sem": g * math.sqrt(flux_rel**2 + (dt_sem / dt_mean) ** 2),
            "sheet_z_A": float(zs), "box_lz_A": lz, "sheet_to_cold_slab_centre_A": to_slab}


def flux_blocks(run):
    """Results for every 5 ps block of flux_1.dump, flux_2.dump ... (or of one flux.dump), cached in .npz files beside them."""
    stems = {f.stem for pattern in ("flux_*.dump", "flux_*.npz") for f in run.glob(pattern)}
    files = [run / f"{stem}.dump" for stem in sorted(stems, key=lambda x: int(x.split("_")[1]))] or [run / "flux.dump"]
    for f in files:
        cache = f.with_suffix(".npz")
        if f.exists() and (not cache.exists() or cache.stat().st_mtime < f.stat().st_mtime or "atom_ke" not in np.load(cache).files):
            types, data = read_dump(f, 8)
            res = [block_result(types, data[a:a + BLOCK_FRAMES]) for a in range(0, data.shape[0] - BLOCK_FRAMES + 1, BLOCK_FRAMES)]
            np.savez(cache, **{key: np.array([r[key] for r in res]) for key in res[0]})
        z = np.load(cache)
        for b in range(len(z["power"])):
            yield {key: z[key][b] for key in z.files}


def main(run, out):
    run, out = Path(run), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    types, v = read_dump(run / "vel_eq.dump", 5)
    masses = np.array([MASS[t] for t in types])
    groups = {"sheet": types == 46, "PDMS": types != 46}
    groups.update({NAME[t]: types == t for t in (13, 6, 39, 44)})
    vdos, summary = {}, {"frames_eq": int(v.shape[0]), "atoms": int(len(types)), "dt_fs": DT_FS, "temperature_K": TEMP}
    nu = None
    for name, sel in groups.items():
        nu, p = spectra(v[:, sel], masses[sel])
        dnu = nu[1] - nu[0]
        p = smooth(p, dnu)
        g = p / (p.sum() * dnu) * 3 * sel.sum()          # integrates to 3N modes
        vdos[name] = g
        cq = float((g * weight(nu)).sum() * dnu) / sel.sum()   # in k_B per atom
        summary.setdefault("heat_capacity_kB_per_atom", {})[name] = cq
    r = 8.314462618
    summary["heat_capacity_J_mol_atoms_K"] = {k: v_ * r for k, v_ in summary["heat_capacity_kB_per_atom"].items()}
    atoms_per_repeat, molar_mass_repeat = 10, 74.155
    cq_pdms = summary["heat_capacity_kB_per_atom"]["PDMS"]
    summary["PDMS_cp_J_g_K_quantum"] = cq_pdms * r * atoms_per_repeat / molar_mass_repeat
    summary["PDMS_cp_J_g_K_classical"] = 3 * r * atoms_per_repeat / molar_mass_repeat
    summary["sheet_cv_J_mol_K_quantum"] = summary["heat_capacity_J_mol_atoms_K"]["sheet"]
    gs, gp = vdos["sheet"] / (3 * groups["sheet"].sum()), vdos["PDMS"] / (3 * groups["PDMS"].sum())
    dnu = nu[1] - nu[0]
    summary["vdos_overlap_fraction"] = float(np.minimum(gs, gp).sum() * dnu)
    with open(out / "vdos.csv", "w", newline="") as handle:
        w = csv.writer(handle)
        keys = list(vdos)
        w.writerow(["frequency_cm"] + [f"{k}_modes_per_cm" for k in keys])
        for i in range(0, len(nu), 2):
            if nu[i] > 3600:
                break
            w.writerow([round(float(nu[i]), 2)] + [f"{float(vdos[k][i]):.6g}" for k in keys])
    del v

    densities, powers, t_sheet, t_pdms, atom_ke, nu_f = [], [], [], [], [], None
    for res in flux_blocks(run):
        nu_f = res["nu"]
        densities.append(res["density"]); powers.append(res["power"]); t_sheet.append(res["t_sheet"]); t_pdms.append(res["t_pdms"])
        atom_ke.append(res["atom_ke"])
    dens, pw = np.array(densities), np.array(powers)
    nb, pm = len(pw), float(pw.mean())
    dnu_f = nu_f[1] - nu_f[0]
    cum = np.cumsum(dens, axis=1) * dnu_f                      # power carried below each frequency, per block
    frac = cum.mean(axis=0) / pm
    frac_sem = (cum - frac[None, :] * pw[:, None]).std(axis=0, ddof=1) / math.sqrt(nb) / pm   # ratio estimator
    dens_frac = dens.mean(axis=0) / pm
    dens_sem = dens.std(axis=0, ddof=1) / math.sqrt(nb) / pm
    wq = weight(nu_f)
    qw = (dens * wq).sum(axis=1) * dnu_f
    qf = float(qw.mean() / pm)
    qf_sem = float((qw - qf * pw).std(ddof=1) / math.sqrt(nb) / pm)
    def below(cut):
        return float(np.interp(cut, nu_f, frac)), float(np.interp(cut, nu_f, frac_sem))
    summary["spectral_flux"] = {
        "blocks": nb, "block_ps": BLOCK_FRAMES * DT_FS / 1000, "frequency_step_cm": float(dnu_f),
        "cutoffs_cm": {f"{c}": below(c) for c in (100, 208.5, 300, 500, 800, 1200, 1700)},
        "median_frequency_cm": float(np.interp(0.5, np.maximum.accumulate(frac), nu_f)),
        "quantum_factor_mean": qf, "quantum_factor_sem": qf_sem,
        "power_kcal_mol_fs_mean": pm, "power_kcal_mol_fs_sem": float(pw.std(ddof=1) / math.sqrt(nb)),
        "power_kcal_mol_fs_blocks": [float(x) for x in pw],
    }
    area = None
    for line in (run / "lammps.log").read_text(errors="ignore").splitlines():
        if line.strip().startswith("orthogonal box"):
            nums = [float(x) for x in line.replace("(", " ").replace(")", " ").replace("to", " ").split()[3:]]
            area = (nums[3] - nums[0]) * (nums[4] - nums[1])
    # LAMMPS tallies the cumulative energy each Langevin fix removed from its atoms, restarting at every run command,
    # so fit a slope inside each 5 ps run and average.
    try:
        thermo = np.loadtxt(run / "flux_thermo.dat")       # step, T_sheet, T_PDMS, f_hot, f_sink every 4 fs
        step, hot, sink, source = thermo[:, 0], thermo[:, 3], thermo[:, 4], "flux_thermo.dat: tally at the end of each 5 ps run"
    except ValueError:
        thermo = production_thermo(run / "lammps.log")
        step, hot, sink, source = thermo[:, 0], thermo[:, 4], thermo[:, 5], "lammps.log thermo output every 1 ps"
    # Each run's energy is the tally at its last step (it restarts from zero), so the mean power is the sum of those
    # end values over the total time. Fitting a slope inside each run is noisier and was used in an earlier version.
    seg_steps = 16 * BLOCK_FRAMES
    seg = np.ceil(step / seg_steps).astype(int)
    ends = {"hot": [], "sink": []}
    for k in np.unique(seg[seg > 0]):
        idx = np.flatnonzero(seg == k)
        if len(idx) > 10 and step[idx[-1]] == k * seg_steps:
            ends["hot"].append(hot[idx[-1]] / (seg_steps * 0.25))
            ends["sink"].append(sink[idx[-1]] / (seg_steps * 0.25))
    hot_slope, sink_slope = float(np.mean(ends["hot"])), float(np.mean(ends["sink"]))
    hot_sem = float(np.std(ends["hot"], ddof=1) / math.sqrt(len(ends["hot"])))
    sink_sem = float(np.std(ends["sink"], ddof=1) / math.sqrt(len(ends["sink"])))
    summary["power_check"] = {"cross_force_kcal_mol_fs": pm, "cross_force_sem": float(pw.std(ddof=1) / math.sqrt(nb)),
                              "hot_thermostat_kcal_mol_fs": hot_slope, "hot_thermostat_sem": hot_sem,
                              "sink_thermostat_kcal_mol_fs": sink_slope, "sink_thermostat_sem": sink_sem, "power_W": pm * KCAL_MOL_FS_TO_W,
                              "flux_per_face_MW_m2": pm * KCAL_MOL_FS_TO_W / (2 * area * 1e-20) / 1e6 if area else None,
                              "sheet_area_A2": area, "mean_sheet_T_K": float(np.mean(t_sheet)), "mean_PDMS_T_K": float(np.mean(t_pdms)),
                              "thermostat_slopes_from": source}
    pos_file = run / "final_pos.dump"
    if pos_file.exists() and area:
        summary["profile"] = temperature_profile(pos_file, np.array(atom_ke), pm, pw, area)
    sm_frac, sm_sem = smooth(dens_frac, dnu_f, 15.0), smooth(dens_sem, dnu_f, 15.0)
    with open(out / "spectral_flux.csv", "w", newline="") as handle:
        w = csv.writer(handle)
        w.writerow(["frequency_cm", "flux_fraction_per_cm", "flux_fraction_per_cm_smoothed", "sem_per_cm_smoothed",
                    "cumulative_fraction", "cumulative_sem", "quantum_weight_300K"])
        for k in range(len(nu_f)):
            if nu_f[k] > 3600:
                break
            w.writerow([round(float(nu_f[k]), 2), f"{dens_frac[k]:.6g}", f"{sm_frac[k]:.6g}", f"{sm_sem[k]:.4g}",
                        f"{frac[k]:.5f}", f"{frac_sem[k]:.5f}", f"{wq[k]:.5f}"])
    (out / "spectra.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
