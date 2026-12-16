"""Two independent searches for flat, untwisted graphite stackings."""
import csv
from functools import lru_cache
from pathlib import Path
import time

import numpy as np
from scipy.optimize import minimize, minimize_scalar

from rank import OUT, SHIFTS

CELL = np.array([[2.46,0.],[-1.23,2.46*np.sqrt(3)/2]])
BOND = np.array(SHIFTS["AB"]) @ CELL
# LAMMPS CC.KC, 2017-02-28. Distances in angstroms and energies in meV.
Z0, C0, C2, C4, C, DELTA, LAM, A = 3.34,15.71,12.29,4.933,3.030,0.578,3.629,10.238
SEEDS = [1729, 92371]


@lru_cache(None)
def lattice(cutoff):
    limit = int(np.ceil(cutoff / CELL[1,1]))+4
    indices = np.arange(-limit,limit+1)
    sites = np.stack(np.meshgrid(indices,indices),axis=-1).reshape(-1,2) @ CELL
    # Both basis atoms on each side. Divide by two atoms per layer. Each
    # sheet has one interface above it in a repeating two-layer stack.
    pairs = np.vstack([sites,sites+BOND,sites-BOND])
    weight = np.repeat([1.,0.5,0.5],len(sites))
    keep = np.linalg.norm(pairs,axis=1)<cutoff+3
    return pairs[keep],weight[keep]


def energy_gradient(x,cutoff=30):
    sites, weights = lattice(cutoff)
    shift = (x[:2] @ np.linalg.inv(CELL) + .5) % 1 - .5
    xy = sites + shift @ CELL
    d = x[2]
    rho2 = (xy**2).sum(axis=1)
    r = np.sqrt(rho2+d*d)
    weights = weights*(r<cutoff)
    q = rho2/DELTA**2
    polynomial = C0+C2*q+C4*q**2
    factor = np.exp(-q)
    repulsion = np.exp(-LAM*(r-Z0))
    overlap = repulsion*(C+2*factor*polynomial)
    attraction = A*(Z0/r)**6
    energy = weights @ (overlap-attraction+A*(Z0/cutoff)**6)
    radial = weights*(-LAM*overlap+6*attraction/r)/r
    lateral = 4*weights*repulsion*factor*(C2+2*C4*q-polynomial)/DELTA**2
    grad_xy = (radial+lateral) @ xy
    return energy,np.r_[grad_xy, d*radial.sum()]


def vertical(uv,cutoff=30):
    xy = np.array(uv) @ CELL
    fit = minimize_scalar(lambda d:energy_gradient(np.r_[xy,d],cutoff)[0],
                          bounds=(2.9,4.6),method="bounded",options={"xatol":1e-10})
    assert fit.success
    return np.r_[xy,fit.x]


def curvature(x,step=.002):
    columns = []
    for delta in np.eye(3)*step:
        columns.append((energy_gradient(x+delta)[1]-energy_gradient(x-delta)[1])/(2*step))
    hessian = np.array(columns).T
    return np.linalg.eigvalsh((hessian+hessian.T)/2)


def classify(x):
    uv = x[:2] @ np.linalg.inv(CELL)
    def distance(label):
        diff = uv-np.array(SHIFTS[label])
        return np.linalg.norm((diff-np.round(diff)) @ CELL)
    label = min(("AB","BA"),key=distance)
    return label,distance(label)


def save(name,rows):
    with (OUT/name).open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def relax(x):
    opt=minimize(energy_gradient,x,jac=True,method="L-BFGS-B",
                 bounds=[(None,None),(None,None),(2.9,4.6)],
                 options={"gtol":1e-7,"ftol":1e-14,"maxiter":300})
    if not opt.success or np.linalg.norm(opt.jac)>1e-4 or min(curvature(opt.x))<=0:
        raise RuntimeError(str(opt))
    return opt


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    start=time.perf_counter()
    controls=[]
    for label,uv in SHIFTS.items():
        x = vertical(uv)
        wider = vertical(uv,45)
        eig = curvature(x)
        assert np.array_equal(np.sign(eig),np.sign(curvature(x,.005)))
        controls.append(dict(label=label,u=uv[0],v=uv[1],d_A=x[2],energy=energy_gradient(x)[0],
                             fixed=energy_gradient(np.r_[x[:2],3.35])[0],
                             d45_A=wider[2],energy45=energy_gradient(wider,45)[0],
                             curvature1=eig[0],curvature2=eig[1],curvature3=eig[2],
                             negative_modes=int((eig<0).sum())))
    save("controls.csv",controls)
    perturbations=[]
    for label,uv in SHIFTS.items():
        x=vertical(uv)
        for displacement in (-.02,.02):
            trial=x.copy()
            trial[:2]+=displacement*BOND/np.linalg.norm(BOND)
            if label=="SP":
                trial[:2]=x[:2]+displacement*(CELL[0]-CELL[1])/np.linalg.norm(CELL[0]-CELL[1])
            result=relax(trial)
            endpoint,error=classify(result.x)
            perturbations.append(dict(label=label,displacement_A=displacement,
                                      energy_change=energy_gradient(trial)[0]-energy_gradient(x)[0],
                                      endpoint=endpoint,offset_error_A=error))
    save("perturbations.csv",perturbations)
    rows=[]
    for seed in SEEDS:
        rng=np.random.default_rng(seed)
        for index in range(20):
            uv=rng.random(2)
            d=rng.uniform(3.0,4.4)
            x=np.r_[uv @ CELL,d]
            value,gradient=energy_gradient(x)
            eps=1e-5
            finite=np.array([(energy_gradient(x+step)[0]-energy_gradient(x-step)[0])/(2*eps)
                             for step in eps*np.eye(3)])
            assert np.max(abs(finite-gradient))<1e-4
            opt=relax(x)
            label,error=classify(opt.x)
            eig=curvature(opt.x)
            u,v=(opt.x[:2] @ np.linalg.inv(CELL))%1
            residual=np.linalg.norm(opt.jac)
            rows.append(dict(seed=seed,start=index+1,u0=uv[0],v0=uv[1],d0_A=d,E0=value,
                             u=u,v=v,d_A=opt.x[2],energy=opt.fun,nearest=label,
                             offset_error_A=error,gradient_norm=residual,lowest_curvature=min(eig),
                             iterations=opt.nit))
    save("search.csv",rows)
    print("Search seconds", time.perf_counter()-start)
    for row in controls:
        print(row["label"],row["d_A"],row["energy"],row["negative_modes"])
    print("Maximum offset from AB or BA",max(row["offset_error_A"] for row in rows))


if __name__=="__main__":
    main()
