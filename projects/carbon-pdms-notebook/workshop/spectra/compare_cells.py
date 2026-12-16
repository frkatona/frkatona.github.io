"""Study 16. Extract matched 5 ps measurements and resample paired blocks.
python compare_cells.py RUN_ROOT       # extract complete runs, then summarize
python compare_cells.py                # regenerate from distributed block tables
"""
from pathlib import Path
import csv
import re
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from analyze_spectra import (MASS, AMU_A2_FS2_TO_KCAL_MOL, KB_KCAL, KCAL_MOL_FS_TO_W,
                             flux_blocks, weight)

SEEDS = (94603, 39317, 50021)
DEST = Path(__file__).resolve().parents[2] / "results/spectra"
CUTS = (4.5, 5.0, 5.5)


def write_rows(name, rows):
    with (DEST / name).open("w", newline="") as stream:
        table = csv.DictWriter(stream, fieldnames=list(rows[0]))
        table.writeheader()
        table.writerows(rows)


def contact_frames(path):
    """Use current membership of both 5 Å slabs. Remove the initial frame to avoid double counting."""
    with path.open() as stream:
        while stream.readline():
            step = int(stream.readline())
            stream.readline()
            count = int(stream.readline())
            stream.readline()
            lengths = [np.diff(np.fromstring(stream.readline(), sep=" "))[0] for _ in range(3)]
            stream.readline()
            values = np.fromstring("".join(stream.readline() for _ in range(count)), sep=" ").reshape(count,6)
            if step == 0:
                continue
            kind = values[:,1].astype(int)
            carbon = kind == 46
            z = values[:,2]
            height = lengths[2]
            phase = np.mean(np.exp(2j * np.pi * z[carbon] / height))
            center = np.angle(phase) * height / (2*np.pi)
            distance = abs((z-center+height/2) % height - height/2)
            mass = np.array([MASS[t] for t in kind])
            temp = mass * (values[:,3:]**2).sum(1) * AMU_A2_FS2_TO_KCAL_MOL / (3*KB_KCAL)
            near = [temp[(~carbon) & (distance < cutoff)].mean() for cutoff in CUTS]
            yield [step, lengths[0]*lengths[1], temp[carbon].mean(), *near]


def check_forces(folder):
    """Compare the final tally to direct cross-pair LJ forces at nominal scale."""
    pos=folder/"final_pos.dump"
    atoms=np.loadtxt(pos,skiprows=9)
    lengths=np.diff(np.loadtxt(pos,skiprows=5,max_rows=3),axis=1).ravel()
    with (folder/"flux_44.dump").open("rb") as stream:
        stream.seek(-300000,2)
        last=stream.read().split(b"ITEM: TIMESTEP")[-1].splitlines()
    assert int(last[1])==880000 and int(pos.read_text().splitlines()[1])==880000
    recorded=np.loadtxt(last[9:])
    assert np.array_equal(recorded[:,:2],atoms[:,:2])
    pattern=r"pair_coeff (\d+) 46 lj/cut \$\(v_scale\*([.\d]+)\) ([.\d]+)"
    coefficients={int(i):(float(e),float(s)) for i,e,s in
                  re.findall(pattern,(folder/"pairs.in").read_text())}
    sheet=atoms[:,1]==46
    displacement=atoms[sheet,None,2:]-atoms[None,~sheet,2:]
    displacement-=lengths*np.round(displacement/lengths)
    r2=(displacement**2).sum(axis=2)
    epsilon,sigma=np.array([coefficients[int(i)] for i in atoms[~sheet,1]]).T
    sixth=(sigma**2/r2)**3
    coeff=24*epsilon*(2*sixth**2-sixth)/r2
    pairs=np.where(r2<100,coeff,0)[:,:,None]*displacement
    forces=np.zeros_like(atoms[:,2:])
    forces[sheet]=pairs.sum(axis=1)
    forces[~sheet]=-pairs.sum(axis=0)
    error=np.linalg.norm(forces-recorded[:,-3:])/np.linalg.norm(forces)
    assert error<0.005, error
    return error


def extract(folder, seed):
    force_error=check_forces(folder)
    frames = np.array(list(contact_frames(folder / "contact.dump")))
    assert np.array_equal(frames[:,0], np.arange(400,880001,400))
    temps = frames.reshape(44,50,-1).mean(axis=1)
    thermostat = np.loadtxt(folder/"flux_thermo.dat")
    ends = thermostat[thermostat[:,0] % 20000 == 0]
    assert np.array_equal(ends[:,0],np.arange(0,880001,20000))
    rows = []
    for i, block in enumerate(flux_blocks(folder)):
        nu, density = block["nu"], block["density"]
        integral = np.cumsum(density) * nu[1]
        assert np.isclose(integral[-1], block["power"], atol=1e-10)
        row = dict(seed=seed,block=i+1,area_A2=temps[i,1],sheet_K=temps[i,2],
                   final_force_relative_error=force_error,
                   power_kcal_mol_ps=block["power"]*1000,
                   below500=np.interp(500,nu,integral)*1000,
                   weighted=(density*weight(nu)).sum()*nu[1]*1000,
                   hot_input=-ends[i+1,3]/5,cold_output=ends[i+1,4]/5)
        for j, cutoff in enumerate(CUTS):
            row[f"near_{cutoff}_K"]=temps[i,3+j]
        rows.append(row)
    assert len(rows)==44
    write_rows(f"blocks_{seed}.csv",rows)


def summarize(seed):
    with (DEST/f"blocks_{seed}.csv").open() as stream:
        data=list(csv.DictReader(stream))
    def column(key):
        return np.array([float(row[key]) for row in data])
    assert np.array_equal(column("block"),np.arange(1,45))
    power=column("power_kcal_mol_ps")
    flux=power*KCAL_MOL_FS_TO_W / (1000*2*column("area_A2")*1e-20*1e6)
    delta=column("sheet_K")-column("near_5.0_K")
    result=dict(seed=seed, mean_drop_K=delta.mean(), mean_flux_MW_m2=flux.mean(),
                final_force_relative_error=column("final_force_relative_error")[0],
                power=power.mean(), hot=column("hot_input").mean(), cold=column("cold_output").mean())
    rng=np.random.default_rng(seed)
    for size in (1,2,4):
        groups=np.arange(44).reshape(-1,size)
        idx=groups[rng.integers(len(groups),size=(4000,len(groups)))].reshape(4000,44)
        for key, numerator, denominator in (("G",flux,delta),("below500",column("below500"),power),
                                             ("quantum",column("weighted"),power)):
            result[key]=numerator.mean()/denominator.mean()
            draws=numerator[idx].mean(axis=1)/denominator[idx].mean(axis=1)
            lo, hi=np.percentile(draws,[2.5,97.5])
            result[f"{key}_lo_{size*5}ps"]=lo
            result[f"{key}_hi_{size*5}ps"]=hi
    for cutoff in CUTS:
        result[f"G_{cutoff}A"]=flux.mean()/(column("sheet_K")-column(f"near_{cutoff}_K")).mean()
    for label, part in [("first",slice(0,22)),("last",slice(22,44))]:
        result[f"G_{label}"]=flux[part].mean()/delta[part].mean()
    return result


def main():
    if len(sys.argv)>1:
        for seed in SEEDS:
            extract(Path(sys.argv[1])/f"{seed}_1.0",seed)
    with (DEST.parent/"interface/cells.csv").open() as stream:
        releases={int(r["seed"]):float(r["G"]) for r in csv.DictReader(stream) if float(r["scale"])==1}
    rows=[dict(summarize(seed),release_G=releases[seed]) for seed in SEEDS]
    write_rows("replications.csv",rows)
    fig,axes=plt.subplots(1,2,figsize=(10,4.1),layout="constrained")
    for ax,key,scale,label in zip(axes,["G","below500"],[1,100],
                              ["Conductance (MW m⁻² K⁻¹)","Heat current below 500 cm⁻¹ (%)"]):
        for i,row in enumerate(rows):
            ax.plot([i,i],[scale*row[f"{key}_lo_10ps"],scale*row[f"{key}_hi_10ps"]],color="#116b79",lw=2)
            ax.scatter(i,scale*row[key],color="#116b79",label="Sustained heating" if i==0 else None)
            if key=="G":
                ax.scatter(i+.09,row["release_G"],color="#b34322",marker="D",label="Transient fit" if i==0 else None)
        ax.set_xticks(range(3),labels=SEEDS)
        ax.set(xlabel="Study 5 preparation",ylabel=label,xlim=(-.5,2.5))
        ax.spines[["right","top"]].set_visible(False)
        ax.set_ylim(bottom=0)
    axes[0].legend(frameon=False,fontsize=8)
    fig.savefig(DEST/"replications.png",dpi=180)
    for row in rows:
        print(row["seed"],{k:round(row[k],3) for k in ["G","G_lo_10ps","G_hi_10ps","below500","quantum","hot","power","cold"]})


if __name__=="__main__":
    main()
