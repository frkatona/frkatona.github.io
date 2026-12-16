"""Summarize the two 120 ps weak-attraction continuations of the original 1.42 A cells after analyze_interface.py."""
import sys
from pathlib import Path
import json
import re
from zipfile import ZipFile,ZIP_DEFLATED
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from analyze_interface import fit,table,conductance,SEEDS

def main(root,out):
    summary=json.loads((out/'summary.json').read_text())
    if isinstance(summary,dict):  # current analyze_interface.py layout
        cells=[dict(seed=c['seed'],capacity=[c['capacity_sheet'],c['capacity_PDMS']]) for c in summary['scales'][0]['samples']]
    else:
        cells=summary[0]['samples']
    deltas=[]; reports=[]; records=[]; curves=[]; runinfo=[]
    with ZipFile(out/'weak_continuations.zip','w',ZIP_DEFLATED) as archive:
        for seed in SEEDS:
            folder=root/f'{seed}_0.8'
            for file in ['extended.dat','extended.log','extended.restart']: archive.write(folder/file,f'{folder.name}/{file}')
            pilot=np.loadtxt(folder/'release.dat')
            continuation=np.loadtxt(folder/'extended.dat')
            continuation=continuation[continuation[:,0]>pilot[-1,0]]
            allrows=np.vstack([pilot,continuation])
            assert np.array_equal(allrows[:,0],100*np.arange(1,4801))
            time=allrows[:,0]*.00025
            deltas.append(allrows[:,1]-allrows[:,2])
            for a in allrows: curves.append(dict(seed=seed,time_ps=a[0]*.00025,sheet_K=a[1],PDMS_K=a[2],total_kcal_mol=a[3]))
            log=(folder/'extended.log').read_text()
            s=float(re.search(r'Loop time of ([\d.e+-]+) on 6 procs for 320000 steps',log)[1])
            runinfo.append(dict(seed=seed,extension_seconds=s,energy_range_meV_atom=float(np.ptp(allrows[:,3])*43.364104/1809)))
    mean=np.mean(deltas,axis=0)
    for label,delta in zip([*SEEDS,'mean'],[*deltas,mean]):
        for start,end in [(.025,40.),(.025,120.),(1.,120.),(.025,80.),(5.,100.)]:
            f=fit(time,delta,start,end)
            records.append(dict(seed=label,start=start,end=end,**f))
            if start==.025 and end==120.:
                cv=(np.mean([c['capacity'] for c in cells],axis=0) if label=='mean'
                    else next(c['capacity'] for c in cells if c['seed']==label))
                reports.append(dict(seed=label,**f,G=conductance(cv,f['tau']) if f['resolved'] else None))
    fig,ax=plt.subplots(figsize=(8,3.6),layout='constrained')
    b=lambda a: a.reshape(-1,40).mean(axis=1)
    for delta in deltas: ax.plot(b(time),b(delta),color='0.75',lw=1)
    ax.plot(b(time),b(mean),color='#126574',label='Two-preparation mean')
    m=reports[-1]
    if m['tau']: ax.plot(time,m['amplitude']*np.exp(-(time-time[0])/m['tau']),'--',color='#b2552f',label='120 ps fit')
    ax.axvline(40,ls=':',color='0.35',label='Original endpoint')
    ax.axhline(0,lw=.7,color='0.45')
    ax.set(xlabel='Release time (ps)',ylabel='Sheet − PDMS (K)',title='Weak attraction, extended release')
    ax.legend(frameon=False,fontsize=8)
    fig.savefig(out/'weak_extension.png',dpi=150)
    table(out/'weak_curves.csv',curves);table(out/'weak_fits.csv',records)
    (out/'weak_summary.json').write_text(json.dumps(dict(fits=reports,runs=runinfo),indent=2)+'\n')
    print(reports,runinfo)

if __name__=='__main__': main(Path(sys.argv[1]),Path(sys.argv[2]))
