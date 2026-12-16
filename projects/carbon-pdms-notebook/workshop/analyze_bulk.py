"""Usage: python analyze_bulk.py lammps.log output_directory"""
import csv
import json
import re
import statistics
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def analyze(log, out):
    lines = log.read_text().splitlines()
    rows = {}
    timings = []
    reading = False
    for line in lines:
        if line.strip().startswith('Step') and 'Density' in line:
            reading = True
            continue
        if line.startswith('Loop time of'):
            match = re.match(r'Loop time of ([\d.eE+-]+) on (\d+) procs for (\d+) steps',line)
            timings.append((float(match[1]), int(match[2]), int(match[3])))
        if reading:
            fields = line.split()
            if len(fields)==7 and fields[0].isdigit():
                rows[int(fields[0])] = list(map(float,fields[1:]))
            else:
                reading = False
    assert [t[2] for t in timings] == [2000,10000]
    steps = sorted(rows)
    assert steps == list(range(0,12001,500))
    with (out/'thermo.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['step','temperature_K','pressure_atm','density_g_cm3','potential_kcal_mol','kinetic_kcal_mol','total_kcal_mol'])
        for step in steps:
            w.writerow([step,*rows[step]])
    production=[rows[n] for n in steps if n>2000]
    density=[r[2] for r in production]
    blocks=[statistics.mean(density[i:i+5]) for i in range(0,len(density),5)]
    sec, ranks, count = timings[-1]
    m=dict(density=statistics.mean(density),sd=statistics.stdev(density),temperature=statistics.mean(r[0] for r in production),
           density_from_mean_volume=statistics.harmonic_mean(density),
           blocks=blocks,production_seconds=sec,ranks=ranks,steps_s=count/sec,loop_seconds=sum(t[0] for t in timings))
    (out/'benchmark.json').write_text(json.dumps(m,indent=2)+'\n')
    fig,ax=plt.subplots(figsize=(8,3.6),layout='constrained')
    ax.axvspan(0,2,color='#dfdbce',alpha=.7,label='Warm-up')
    ax.plot([s/1000 for s in steps],[rows[s][2] for s in steps],'o-',color='#06636c',markersize=4,label='Sample every 0.5 ps')
    ax.hlines(m['density'],2,12,colors='#ae532b',linestyles='dashed',label='Production mean')
    ax.set(xlabel='Simulated time (ps)',ylabel='Density (g/cm³)',title='Bulk PDMS at 300 K and 1 atm')
    ax.legend(frameon=False,fontsize=8,ncol=3)
    fig.savefig(out/'density.png',dpi=160)
    print(json.dumps(m))


if __name__=='__main__':
    analyze(Path(sys.argv[1]),Path(sys.argv[2]))
