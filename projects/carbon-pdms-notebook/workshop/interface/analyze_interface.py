"""Analyze Study 5 release trajectories and their fixed-volume heat-capacity branches.

python analyze_interface.py RUNS OUT [--restarts] [--no-archive]

RUNS holds one folder per trajectory, named SEED_SCALE (e.g. 39317_1.0), each with cap270/ and
cap330/ subfolders. Works for any number of preparations and release lengths, and for both the
original 1.42 A cells (10-column thermo) and the corrected cells (12 columns, with pxx and pyy).

Outputs: curves.csv, fits.csv, profiles.csv, sheet_heights.csv, cells.csv, bootstrap.csv, summary.json and,
unless --no-archive, raw_runs.zip (binary restarts only with --restarts). Figures are drawn
separately by plot_interface.py in the results folder.
"""
import argparse
import csv
import itertools
import json
import re
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

import numpy as np
from scipy.optimize import minimize_scalar

R=.00198720426  # kcal mol^-1 K^-1
KCAL_TO_MEV=43.364104
DT_PS=.00025
SEEDS=[87413,39317]  # the two original preparations (used by analyze_extension.py)
AREA=29.51414576097367*25.56  # original 1.42 A face area, A^2 (used by analyze_extension.py)
N_BOOT=4000

def windows(length):
    """Fit windows (start, stop) in ps; for a 40 ps release these are the original four."""
    return [(.025,length),(1.,length),(.025,length/2),(2.,.875*length)]

def fit(t,y,a,b):
    idx=(t>=a-1e-8)&(t<=b+1e-8)
    x,y=t[idx]-a,y[idx]
    def eval_rate(k):
        basis=np.exp(-x*k)
        amp=max(0.,np.dot(y,basis)/np.dot(basis,basis))
        return np.mean((y-amp*basis)**2),amp
    k=min([0.,minimize_scalar(lambda k:eval_rate(k)[0],bounds=(0.,10.),method='bounded').x],key=lambda k:eval_rate(k)[0])
    mse,amp=eval_rate(k)
    tau=float(1/k) if k>0 else None
    return dict(tau=tau,rate=float(k),amplitude=float(amp),rms=float(np.sqrt(mse)),r2=float(1-mse/np.var(y)),
                resolved=bool(tau and .025<tau<=b-a))

def conductance_rate(cv,rate,area=AREA):
    """G in MW m^-2 K^-1 from phase capacities (kcal/mol/K per cell), decay rate (1/ps) and one-face area (A^2)."""
    return 4184/6.02214076e23*(cv[0]*cv[1]/sum(cv))*rate*1e12/(2*area*1e-20)/1e6

def conductance(cv,tau,area=AREA):
    return conductance_rate(cv,1/tau,area)

def table(path,rows):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)

def cell_geometry(path):
    text=path.read_text()
    box={k:float(hi)-float(lo) for lo,hi,k in re.findall(r'^\s*(\S+)\s+(\S+)\s+([xy])lo [xy]hi',text,re.M)}
    masses=np.array([0.]+[float(r.split()[1]) for r in text.split('Masses\n\n')[1].split('\n\n')[0].splitlines()])
    natoms=int(re.search(r'^(\d+) atoms',text,re.M)[1])
    return box['x']*box['y'],masses,natoms

def profile(path,area,masses):
    # Fold both faces into distance from the mean sheet plane; omit incomplete outermost bins.
    blocks=[]
    with path.open() as f:
        while f.readline():
            t=int(f.readline())*DT_PS
            assert f.readline().startswith('ITEM: NUMBER')
            n=int(f.readline())
            f.readline()
            bounds=np.array([f.readline().split() for _ in range(3)],float)
            assert f.readline().split()[-3:]==['type','z','c_kinetic']
            arr=np.array([f.readline().split() for _ in range(n)],float)
            kind=arr[:,0].astype(int)
            carbon=kind==46
            lz=bounds[2,1]-bounds[2,0]
            phase=2*np.pi*(arr[:,1]-bounds[2,0])/lz
            origin=np.angle(np.exp(1j*phase[carbon]).mean())
            sheet_z=np.angle(np.exp(1j*(phase[carbon]-origin)))*lz/(2*np.pi)
            distance=abs(np.angle(np.exp(1j*(phase[~carbon]-origin))))*lz/(2*np.pi)
            b=np.arange(int(lz/2)+1)
            mass=np.histogram(distance,b,weights=masses[kind[~carbon]])[0]
            count=np.histogram(distance,b)[0]
            ke=np.histogram(distance,b,weights=arr[~carbon,2])[0]
            density=mass/(2*area)*1.6605390666
            blocks.append((t,count,ke,density,np.count_nonzero(distance<5)/(2*area/100),np.std(sheet_z),np.ptp(sheet_z)))
    return blocks

def heat_capacity(folder):
    values=[np.loadtxt(folder/f'cap{target}'/'capacity.dat') for target in [270,330]]
    assert all(len(a)==60 for a in values)
    def slope(section):
        cold,hot=[a[section,1:].mean(axis=0) for a in values]
        return ((hot[2:]-cold[2:])/(hot[:2]-cold[:2])).tolist()
    return slope(slice(None)),[slope(slice(0,30)),slope(slice(30,60))]

def npt_block(log):
    """Thermo rows of the z-only NPT packing run, as a dict of column arrays."""
    seg=re.search(r'\nrun 60000\s.*?Loop time',log,re.S)[0]
    lines=seg.splitlines()
    head=next(i for i,ln in enumerate(lines) if ln.split()[:1]==['Step'])
    names=lines[head].split()
    rows=[list(map(float,ln.split())) for ln in lines[head+1:] if len(ln.split())==len(names) and ln.split()[0].isdigit()]
    cols=dict(zip(names,np.array(rows).T))
    if 'Pxx' not in cols:  # original 10-column thermo: recover the mean lateral component
        cols['Plat']=(3*cols['Press']-cols['Pzz'])/2
    else:
        cols['Plat']=(cols['Pxx']+cols['Pyy'])/2
    return cols

def band_temperature(frames,lo,hi):
    counts=np.sum([b[1] for b in frames],axis=0); kinetic=np.sum([b[2] for b in frames],axis=0)
    sel=slice(lo,hi)
    return float(2*kinetic[sel].sum()/(3*R*counts[sel].sum()))

def bootstrap(deltas,cvs,t,window,area,rng):
    """Resample preparations with replacement; refit the mean trace. Returns rate (1/ps), amplitude (K) and G draws."""
    n=len(deltas); rates=[]; amps=[]; gs=[]
    deltas=np.asarray(deltas); cvs=np.asarray(cvs)
    for idx in rng.integers(0,n,size=(N_BOOT,n)):
        f=fit(t,deltas[idx].mean(axis=0),*window)
        rates.append(f['rate']); amps.append(f['amplitude']); gs.append(conductance_rate(cvs[idx].mean(axis=0),f['rate'],area))
    return np.array(rates),np.array(amps),np.array(gs)

def interval(x):
    lo,hi=np.percentile(x,[2.5,97.5]); return [float(lo),float(hi)]

def main(src,out,archive=True,restarts=False):
    out.mkdir(exist_ok=True,parents=True)
    folders=sorted(p for p in src.iterdir() if p.is_dir() and re.fullmatch(r'\d+_[\d.]+',p.name))
    scales=sorted({float(p.name.split('_')[1]) for p in folders})
    seeds=sorted({int(p.name.split('_')[0]) for p in folders},key=lambda s:(s not in SEEDS,SEEDS.index(s) if s in SEEDS else s))
    assert len(folders)==len(scales)*len(seeds),'every preparation needs every attraction scale'
    rng=np.random.default_rng(20261210)
    fits=[]; profiles=[]; curves=[]; summary=dict(scales=[],ratios={}); heights_by_frame=[]; cells=[]
    deltas_by_scale={}; cvs_by_scale={}; draws=[]
    zf=ZipFile(out/'raw_runs.zip','w',ZIP_DEFLATED,compresslevel=6) if archive else None
    for scale in scales:
        deltas=[]; cvs=[]; samples=[]
        for seed in seeds:
            d=src/f'{seed}_{scale}'
            area,masses,natoms=cell_geometry(d/'cell.data')
            trace=np.loadtxt(d/'release.dat')
            assert np.allclose(trace[:,0],np.arange(1,len(trace)+1)*100)
            t=trace[:,0]*DT_PS
            length=round(t[-1])
            delta=trace[:,1]-trace[:,2]
            deltas.append(delta)
            blocks=profile(d/'profiles.dump',area,masses)
            assert len(blocks)==round(length)+1
            cv,split=heat_capacity(d)
            cvs.append(cv)
            assert min(cv)>0
            log=(d/'lammps.log').read_text()
            steps=len(trace)*100
            loops=re.findall(rf'Loop time of ([\d.e+-]+) on 1 procs for {steps} steps',log)
            assert len(loops)==1 and 'Total wall time:' in log
            npt=npt_block(log)
            late=slice(-10,None)
            for start,stop in windows(length):
                f=fit(t,delta,start,stop)
                fits.append(dict(scale=scale,seed=seed,start=start,stop=stop,**f))
            f=fit(t,delta,*windows(length)[0])
            heights_by_frame.extend(dict(cell=d.name,time_ps=b[0],rms_height_A=b[5],peak_to_peak_height_A=b[6]) for b in blocks)
            sample=dict(seed=seed,scale=scale,capacity_sheet=cv[0],capacity_PDMS=cv[1],
                        contacts_per_nm2=float(np.mean([b[4] for b in blocks])),
                        tau_ps=f['tau'],rate_per_ps=f['rate'],resolved=f['resolved'],G=conductance_rate(cv,f['rate'],area),
                        sheet_rms_height_A=float(np.mean([b[5] for b in blocks])),
                        late_pressure_atm=float(npt['Press'][late].mean()),
                        late_lateral_pressure_atm=float(npt['Plat'][late].mean()),
                        late_normal_pressure_atm=float(npt['Pzz'][late].mean()),
                        late_height_A=float(npt['Lz'][late].mean()),
                        first_delta_K=float(delta[:40].mean()),last_delta_K=float(delta[-200:].mean()),
                        T_near_minus_far_early_K=band_temperature(blocks[:6],3,6)-band_temperature(blocks[:6],9,13),
                        T_near_minus_far_late_K=band_temperature(blocks[-10:],3,6)-band_temperature(blocks[-10:],9,13),
                        energy_drift_meV_atom=float((trace[-1,3]-trace[0,3])*KCAL_TO_MEV/natoms),
                        energy_range_meV_atom=float(np.ptp(trace[:,3])*KCAL_TO_MEV/natoms),
                        release_seconds=float(loops[0]),
                        trajectory_wall_seconds=sum(int(n)*w for n,w in
                            zip(re.search(r'Total wall time: (\d+):(\d+):(\d+)',log).groups(),(3600,60,1))),
                        face_area_A2=area)
            samples.append(sample); cells.append(sample)
            for ts,tc,tp,e in trace: curves.append(dict(scale=scale,seed=seed,time_ps=ts*DT_PS,sheet_K=tc,PDMS_K=tp,total_kcal_mol=e))
            for key,frames in [('early',blocks[:6]),('late',blocks[-10:]),('all',blocks)]:
                counts=np.sum([b[1] for b in frames],axis=0)
                kinetic=np.sum([b[2] for b in frames],axis=0)
                dens=np.mean([b[3] for b in frames],axis=0)
                temp=np.divide(2*kinetic,3*R*counts,out=np.full(len(dens),np.nan),where=counts>0)
                for j,(rho,T) in enumerate(zip(dens,temp)):
                    profiles.append(dict(scale=scale,seed=seed,window=key,distance_A=j+.5,density_g_cm3=rho,
                                         temperature_K=T if np.isfinite(T) and counts[j]>=30 else '',atom_observations=int(counts[j])))
            if zf:
                names=['cell.data','pairs.in','lammps.log','profiles.dump','release.dat',
                       'cap270/capacity.dat','cap270/lammps.log','cap330/capacity.dat','cap330/lammps.log']
                if restarts: names+=['packed.restart','heated.restart','final.restart']
                for name in names: zf.write(d/name,f'{d.name}/{name}')
        mean=np.mean(deltas,axis=0)
        for start,stop in windows(length):
            fits.append(dict(scale=scale,seed='mean',start=start,stop=stop,**fit(t,mean,start,stop)))
        f=fit(t,mean,*windows(length)[0])
        cv=np.mean(cvs,axis=0)
        rates,amps,gs=bootstrap(deltas,cvs,t,windows(length)[0],area,rng)
        draws.extend(dict(scale=scale,draw=i,rate_per_ps=r,amplitude_K=a,G=g) for i,(r,a,g) in enumerate(zip(rates,amps,gs)))
        deltas_by_scale[scale]=np.asarray(deltas); cvs_by_scale[scale]=np.asarray(cvs)
        indiv=[s['G'] for s in samples]
        summary['scales'].append(dict(scale=scale,preparations=len(seeds),release_ps=length,mean_fit=f,
            G=conductance_rate(cv,f['rate'],area),G_95=interval(gs),
            tau_95_ps=[float(1/r) if r>0 else None for r in interval(rates)[::-1]],
            G_individual_median=float(np.median(indiv)),G_individual_range=[float(min(indiv)),float(max(indiv))],
            fit_window_tau_ps=[x['tau'] for x in fits if x['scale']==scale and x['seed']=='mean'],
            capacity_mean=cv.tolist(),contacts_per_nm2=float(np.mean([s['contacts_per_nm2'] for s in samples])),
            lateral_pressure_atm=[float(min(s['late_lateral_pressure_atm'] for s in samples)),float(max(s['late_lateral_pressure_atm'] for s in samples))],
            sheet_rms_height_A=float(np.mean([s['sheet_rms_height_A'] for s in samples])),
            samples=samples))
    if zf: zf.close()
    # Paired bootstrap of conductance ratios: preparations share chains and velocities across scales.
    win=windows(length)[0]
    for a,b in itertools.combinations(scales,2):
        ratio=[]
        for idx in rng.integers(0,len(seeds),size=(N_BOOT,len(seeds))):
            ga,gb=[conductance_rate(cvs_by_scale[s][idx].mean(axis=0),fit(t,deltas_by_scale[s][idx].mean(axis=0),*win)['rate'],area) for s in (a,b)]
            ratio.append(gb/ga if ga>0 else np.inf)
        point=[x['G'] for x in summary['scales'] if x['scale'] in (a,b)]
        summary['ratios'][f'{b}/{a}']=dict(point=point[1]/point[0] if point[0]>0 else None,ratio_95=interval(ratio),
                                           fraction_above_1=float(np.mean(np.array(ratio)>1)))
    table(out/'curves.csv',curves);table(out/'fits.csv',fits);table(out/'profiles.csv',profiles)
    table(out/'sheet_heights.csv',heights_by_frame);table(out/'cells.csv',cells);table(out/'bootstrap.csv',draws)
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    for s in summary['scales']:
        print(f"{s['scale']:.1f}x: tau {s['mean_fit']['tau']} ps, G {s['G']:.1f} [{s['G_95'][0]:.1f}, {s['G_95'][1]:.1f}] MW/m2K, "
              f"lateral P {s['lateral_pressure_atm']}, ripple {s['sheet_rms_height_A']:.2f} A")
    print(json.dumps(summary['ratios']))

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('runs',type=Path); cli.add_argument('out',type=Path)
    cli.add_argument('--restarts',action='store_true',help='include binary restart files in raw_runs.zip')
    cli.add_argument('--no-archive',action='store_true')
    a=cli.parse_args()
    main(a.runs,a.out,archive=not a.no_archive,restarts=a.restarts)
