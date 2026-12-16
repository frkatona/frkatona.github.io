"""Reproduce Study 1. Run next to contact_mc.py from the original starter."""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import platform
import statistics
import time

import numpy as np
import scipy
from scipy.special import roots_legendre
from scipy.stats import t as student_t

import contact_mc as model


TEMPERATURES = (300, 350)
SCALES = (0.8, 1.0, 1.2)


def quadrature(temperature, scale, order):
    # u=cos(theta) is uniform on [-1,1] before weighting. Even symmetry lets
    # us use [0,1]. Splitting h at the contact boundary avoids grid aliasing.
    nodes, weights = roots_legendre(order)
    u = (nodes + 1)[:, None]/2
    contact_limit = model.CONTACT_HEIGHT - model.HALF_LENGTH*u
    depth = model.SITE_DEPTH_EV * scale

    def interval(lo, hi):
        h = (hi+lo)/2 + (hi-lo)/2 * nodes[None, :]
        energy = model.fragment_energy(h, u, depth)
        boltzmann = np.exp(-energy / (model.KB_EV_K * temperature))
        return np.sum(weights[:, None]/2 * weights[None, :] * (hi-lo)/2 * boltzmann)

    bound = interval(model.HEIGHT_MIN, contact_limit)
    lifted = interval(contact_limit, model.HEIGHT_MAX)
    return float(bound/(bound + lifted))


def csv_file(path, records):
    with path.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def draw_plot(rows, target):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, (left, right) = plt.subplots(1, 2, figsize=(10, 4.1), layout="constrained")
    for temp, color, shift in ((300, "#176b63", -.009), (350, "#a74727", .009)):
        data = [r for r in rows if r["temperature_K"] == temp]
        x = np.array([r["depth_scale"] for r in data])
        p = np.array([r["mc_probability"] for r in data])*100
        ref = np.array([r["quadrature_probability"] for r in data])*100
        ci = np.array([r["ci95_halfwidth"] for r in data])*100
        left.plot(x, ref, color=color, ls="--", lw=1.25, zorder=2)
        left.errorbar(x, p, yerr=ci, marker="o", ls="none", capsize=4,
                      markersize=5, color=color, label=f"{temp} K")
        right.errorbar(x+shift, p-ref, yerr=ci, color=color, marker="o",
                       ls="none", capsize=4, markersize=5)
    for ax in (left, right):
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_axisbelow(True)
        ax.grid(axis="y",color="#d9e1dd",lw=.7)
        ax.set_xticks(SCALES, ["0.8×","1.0×","1.2×"])
        ax.set_xlabel("Surface well-depth multiplier")
        ax.set_xlim(.73,1.27)
    left.set_ylabel("Configurations in contact (%)")
    left.set_title("Equilibrium contact",loc="left",weight="bold")
    left.legend(frameon=False)
    right.axhline(0,color="#687879",lw=1)
    right.set_ylabel("Monte Carlo − quadrature (percentage points)")
    right.set_title("Numerical agreement",loc="left",weight="bold")
    fig.savefig(target, dpi=170, facecolor="white")
    plt.close(fig)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("../results/contact"))
    parser.add_argument("--steps", type=int, default=500_000)
    parser.add_argument("--replicas", type=int, default=8)
    args=parser.parse_args()
    if args.steps < 100 or args.replicas < 2:
        parser.error("Use at least 100 steps and 2 replicas.")
    args.output.mkdir(exist_ok=True, parents=True)
    expected = ("replicates.csv", "summary.csv", "contact_probability.png", "run.json")
    if any((args.output/name).exists() for name in expected):
        parser.error("Choose a fresh --output directory to preserve existing run files.")
    started=datetime.now(timezone.utc)
    clock=time.perf_counter()
    retained=args.steps-args.steps//5
    critical=float(student_t.ppf(.975,args.replicas-1))
    all_reps, summary = [], []
    for temp in TEMPERATURES:
        for case, scale in enumerate(SCALES):
            rows=[]
            for i in range(args.replicas):
                seed=17_000_011 + temp*10_000 + 100*case + i
                h0=4.0 if i%2==0 else 9.5
                p, accepted=model.chain(model.SITE_DEPTH_EV*scale, model.KB_EV_K*temp,
                                        args.steps, seed, h0)
                rows.append(dict(temperature_K=temp,depth_scale=scale,replica=i+1,
                                 seed=seed,start_height_A=h0,proposals=args.steps,
                                 burn_in=args.steps//5,retained=retained,
                                 contact_count=round(p*retained),contact_probability=p,
                                 accepted_count=round(accepted*args.steps),acceptance=accepted))
            all_reps.extend(rows)
            values=[r["contact_probability"] for r in rows]
            mean=statistics.mean(values)
            sd=statistics.stdev(values)
            hw=critical*sd/math.sqrt(args.replicas)
            ref=quadrature(temp, scale, 256)
            check=quadrature(temp, scale, 128)
            summary.append(dict(temperature_K=temp,depth_scale=scale,site_depth_eV=model.SITE_DEPTH_EV*scale,
                                n_replicas=args.replicas,mc_probability=mean,replica_sd=sd,
                                ci95_low=mean-hw,ci95_high=mean+hw,ci95_halfwidth=hw,
                                quadrature_probability=ref,mc_minus_reference_pp=100*(mean-ref),
                                quadrature_128_256_abs_diff=abs(ref-check),
                                acceptance_mean=statistics.mean(r["acceptance"] for r in rows)))
            print(f"{temp} K, {scale:.1f}x: MC {mean:.6f} +/- {hw:.6f}; grid {ref:.6f}",flush=True)
    elapsed=time.perf_counter()-clock
    csv_file(args.output/"replicates.csv",all_reps)
    csv_file(args.output/"summary.csv",summary)
    draw_plot(summary,args.output/"contact_probability.png")
    sha=lambda path:hashlib.sha256(Path(path).read_bytes()).hexdigest()
    meta=dict(study="Equilibrium contact at a model graphitic surface",started_utc=started.isoformat(),
              finished_utc=datetime.now(timezone.utc).isoformat(),
              sampling_and_reference_seconds=elapsed,execution="single Python process, CPU",
              platform=platform.system(),python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__,
              model_sha256=sha(model.__file__),runner_sha256=sha(__file__),
              temperatures_K=TEMPERATURES,well_depth_multipliers=SCALES,
              nominal_site_depth_eV=model.SITE_DEPTH_EV,z_minimum_A=model.Z_MINIMUM,
              center_height_bounds_A=[model.HEIGHT_MIN,model.HEIGHT_MAX],half_length_A=model.HALF_LENGTH,
              both_sites_below_A=model.CONTACT_HEIGHT,replicas_per_condition=args.replicas,
              proposals_per_replica=args.steps,burn_in_per_replica=args.steps//5,
              total_proposals=len(all_reps)*args.steps,total_retained=len(all_reps)*retained,
              seed_rule="17000011 + temperature_K*10000 + 100*zero_based_depth_index + zero_based_replica_index",
              confidence_interval="two-sided Student t, independent chain means, per condition",
              reference="Gauss-Legendre over u and h; split h at contact boundary; 128 and 256 nodes per dimension")
    (args.output/"run.json").write_text(json.dumps(meta,indent=2)+"\n",encoding="utf-8")
    print(f"Wrote {len(all_reps)} replicate records and {len(summary)} comparisons in {elapsed:.2f} s.")


if __name__=="__main__":
    main()
