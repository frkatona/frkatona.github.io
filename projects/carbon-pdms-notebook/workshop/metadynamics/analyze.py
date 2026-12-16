"""Study 9. Supply a raw run directory to archive new trajectories, or omit to analyze the notebook data."""
from pathlib import Path
import csv
import io
import json
import sys
from zipfile import ZipFile, ZIP_DEFLATED

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.special import roots_legendre
from scipy.stats import t

from run import HERE, SEEDS, EV_TO_KCAL, model, STEPS_PER_PS

OUT = HERE.parents[1]/"results/metadynamics"
KT = model.KB_EV_K * 300 * EV_TO_KCAL
RT = KT * 4.184
EDGES = np.linspace(2,12,101)
MID = (EDGES[:-1]+EDGES[1:])/2
LENGTH = 2*model.HALF_LENGTH
CAPS = (9,10,12)


def archive_runs(root):
    candidate = OUT/"runs.tmp"
    with ZipFile(candidate,"w",ZIP_DEFLATED) as z:
        for scale in (1,3):
            for seed in SEEDS:
                name = f"depth{scale}_seed{seed}"
                folder = root/name
                for file in ("run.json","in.meta","dimer.data","meta.conf","measure.conf","frozen.conf",
                             "biased.pmf","frozen.pmf","screen.txt","biased.colvars.fill.hills.traj"):
                    z.write(folder/file, name+"/"+file)
                assert not (folder/"frozen.colvars.fill.hills.traj").stat().st_size
                for stage, size in (("unbiased",5001),("biased",100001),("frozen",100001)):
                    data = np.loadtxt(folder/f"{stage}.colvars.traj")
                    assert len(data)==size and np.all(np.diff(data[:,0])==25)
                    assert np.isfinite(data).all() and np.max(abs(data[:,2]))<=LENGTH+1e-5
                    stream = io.BytesIO()
                    np.save(stream, data.astype(np.float32), allow_pickle=False)
                    z.writestr(f"{name}/{stage}.npy",stream.getvalue())
    candidate.replace(OUT/"runs.zip")


def exact(scale, order):
    """Integrate the Boltzmann weight with a uniform measure in cos(theta)."""
    nodes, weights = roots_legendre(order)
    u = (nodes[:,None]+1)/2

    def integrate(lo,hi):
        h = (lo+hi)/2 + (hi-lo)/2*nodes[None,:]
        e = model.fragment_energy(h,u,model.SITE_DEPTH_EV*scale)
        return np.sum((hi-lo)/4 * weights[:,None]*weights[None,:]*np.exp(-e*EV_TO_KCAL/KT))

    bound = integrate(2,model.CONTACT_HEIGHT-model.HALF_LENGTH*u)
    total = integrate(2,12)
    result = dict(contact=bound/total, center_contact=integrate(2,4.5)/total)
    for upper in CAPS:
        result[f"delta_{upper}"] = -RT*np.log(integrate(7,upper)/bound)
    bins = np.array([integrate(lo,hi) for lo,hi in zip(EDGES,EDGES[1:])])
    return result,bins/bins.sum()


def states(data):
    height, offset = data[:,1], abs(data[:,2])/2
    return height, height+offset<model.CONTACT_HEIGHT, height>=7


def trips(data):
    _, contact, lifted = states(data)
    labels=contact[contact|lifted]
    return int(np.count_nonzero(np.diff(labels))//2)


def estimate(data):
    h,bound,lifted = states(data)
    weights = np.exp((data[:,3]-data[:,3].max())/KT)
    weights[(h<2)|(h>12)]=0
    weights /= weights.sum()
    cosine = abs(data[:,2])/LENGTH
    result = dict(contact=weights[bound].sum(),center_contact=weights[h<4.5].sum(),
                  tilt_contact=np.average(cosine[bound],weights=weights[bound]),
                  tilt_lifted=np.average(cosine[lifted],weights=weights[lifted]))
    for upper in CAPS:
        result[f"delta_{upper}"]=-RT*np.log(weights[lifted & (h<=upper)].sum()/result["contact"])
    return result, np.histogram(h,bins=EDGES,weights=weights)[0]


def bias_snapshots(hills, grid, final):
    """Sum the actual hill weights, including the well-tempered attenuation."""
    bias = np.zeros_like(grid)
    for section in np.array_split(hills,5):
        for part in np.array_split(section,16):
            _,h,sigma,amplitude = part.T
            deviation = (grid[:,None]-h)/sigma
            bias += (amplitude*np.exp(-0.5*deviation**2)).sum(axis=1)
        free = -bias*8/7
        yield free-free.min()
    assert np.max(abs(free-free.min()-final)) < .003


def profile(probability):
    values = -RT*np.log(np.maximum(probability,1e-300))
    values -= np.mean(values[(MID>=8)&(MID<=11)])
    return values


def save(name, rows):
    with (OUT/name).open("w",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def example(control, adaptive, hills):
    fig,axes=plt.subplots(2,1,figsize=(9,4.8),sharex=True,layout="constrained")
    for trajectory,offset,color,title in [(control,-500,"#40575a","Ordinary MD"),
                                          (adaptive[:5001],0,"#ae4925","Building the bias")]:
        times=trajectory[:,0]/STEPS_PER_PS+offset
        axes[0].plot(times,trajectory[:,1],color=color,lw=.7,label=title)
        # Average the magnitude of the tilt over 2 ps to suppress fast rotations.
        tilt=abs(trajectory[1:,2])/LENGTH
        axes[1].plot(times[1:].reshape(-1,20).mean(axis=1),tilt.reshape(-1,20).mean(axis=1),color=color,lw=1)
    axes[0].axhspan(7,12,color="#138477",alpha=.09)
    axes[0].set(ylabel="Center height (Å)",ylim=(2.8,13))
    axes[0].legend(frameon=False,loc="upper left")
    axes[1].set(ylabel="Mean |cos θ|",ylim=(0,1),xlabel="Time from start of bias (ps)")
    for ax in axes:
        ax.axvline(0,color="#333333",ls=":",lw=1)
        ax.set_xlim(-500,500)
        ax.spines[["top","right"]].set_visible(False)
    fig.savefig(OUT/"excursions.png",dpi=150)
    np.savetxt(OUT/"example_hills.csv",hills,delimiter=",",header="step,center_A,sigma_A,weight_kcal_mol",comments="",fmt="%.10g")


def main():
    OUT.mkdir(exist_ok=True,parents=True)
    if len(sys.argv)>1:
        archive_runs(Path(sys.argv[1]))
    replicas, blocks, profiles, summary = [], [], [], []
    fig, axes = plt.subplots(2,2,figsize=(10,6.8),layout="constrained")
    with ZipFile(OUT/"runs.zip") as z:
        for column,scale in enumerate((1,3)):
            reference,exact_bins=exact(scale,128)
            check,_=exact(scale,256)
            assert max(abs(check[k]-reference[k]) for k in check)<1e-7
            histograms, snapshots, segments = [], [], []
            for seed in SEEDS:
                name = f"depth{scale}_seed{seed}/"
                info=json.loads(z.read(name+"run.json"))
                def trajectory(stage):
                    return np.load(io.BytesIO(z.read(name+stage+".npy"))).astype(float)
                control, adaptive, fixed = map(trajectory,("unbiased","biased","frozen"))
                assert info["duration_ps"]==10000
                grid,pmf=np.loadtxt(z.open(name+"biased.pmf")).T
                assert np.allclose(pmf,np.loadtxt(z.open(name+"frozen.pmf"))[:,1],atol=1e-8)
                hills=np.loadtxt(z.open(name+"biased.colvars.fill.hills.traj"))
                assert len(hills)==20000
                if scale==3 and seed==SEEDS[0]:
                    example(control,adaptive,hills)
                snapshots.append([np.interp(MID,grid,v)*4.184 for v in bias_snapshots(hills,grid,pmf)])
                # Omit the first 200 ps after the bias stops changing.
                final=fixed[2001:]
                stats,hist=estimate(final)
                histograms.append(hist)
                h,bound,_=states(control[501:])
                replicas.append(dict(**info,**stats,control_trips=trips(control[1:]),
                    biased_trips=trips(adaptive[1:5001]),frozen_trips=trips(final),
                    bound_height_sd=np.std(h[bound]) if bound.any() else "",
                    first_hill_kcal=hills[0,3],last_hill_kcal=hills[-1,3]))
                periods=[]
                for number,segment in enumerate(np.array_split(final,4),1):
                    values,_=estimate(segment)
                    blocks.append(dict(scale=scale,seed=seed,block=number,**values))
                    periods.append(values["delta_12"])
                segments.append(periods)
            group=replicas[-len(SEEDS):]
            row=dict(scale=scale)
            for key in ("contact","center_contact","delta_9","delta_10","delta_12","tilt_contact","tilt_lifted",
                        "control_trips","biased_trips","frozen_trips"):
                v=np.array([r[key] for r in group])
                row[key]=v.mean()
                row[key+"_hw95"]=t.ppf(.975,len(v)-1)*v.std(ddof=1)/np.sqrt(len(v))
                if key in reference:
                    row[key+"_exact"]=reference[key]
            summary.append(row)
            truth=profile(exact_bins)
            frozen=profile(np.mean(histograms,axis=0))
            history=np.mean(snapshots,axis=0)
            history-=history[:,(MID>=8)&(MID<=11)].mean(axis=1)[:,None]
            for i,h in enumerate(MID):
                profiles.append(dict(scale=scale,height_A=h,exact_kJ=truth[i],frozen_kJ=frozen[i] if frozen[i]<1000 else "",
                    **{f"adaptive_{2*(k+1)}ns_kJ":curve[i] for k,curve in enumerate(history)}))
            ax=axes[0,column]
            ax.plot(MID,truth,color="#14363b",lw=2,label="Direct integration")
            ax.plot(MID,history[-1],color="#b04b1c",ls="--",label="Final bias")
            ax.scatter(MID,frozen,s=9,color="#148b80",label="Fixed bias, reweighted")
            ax.set(xlim=(3,12),ylim=(truth.min()-1.5,4),title=f"{scale*50} meV per site",
                   xlabel="Center height (Å)",ylabel="Free energy (kJ/mol)")
            if column==0:
                ax.legend(frameon=False,fontsize=8)
            ax=axes[1,column]
            for trace in segments:
                ax.plot(range(1,5),trace,color="#8aa8a2",alpha=.65,lw=1)
            ax.axhline(reference["delta_12"],color="#b04b1c",ls="--",label="Direct integration")
            ax.plot(range(1,5),np.mean(segments,axis=0),"o-",color="#14363b",label="Eight-run mean")
            ax.set(xticks=range(1,5),xlabel="Fixed-bias block (2.45 ns each)",ylabel="Lifted − contact (kJ/mol)")
            if column==0:
                ax.legend(frameon=False,fontsize=8,ncol=2,loc="upper center",bbox_to_anchor=(.5,1.18))
            print(scale, row, flush=True)
    for ax in axes.flat:
        ax.spines[["top","right"]].set_visible(False)
    fig.savefig(OUT/"profiles.png",dpi=160)
    for file,rows in [("replicas.csv",replicas),("blocks.csv",blocks),("profiles.csv",profiles),("summary.csv",summary)]:
        save(file,rows)


if __name__=="__main__":
    main()
