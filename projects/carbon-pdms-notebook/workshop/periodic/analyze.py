"""python analyze.py RUN_DIR RESULTS_DIR"""
import csv
import json
from pathlib import Path
import sys
from zipfile import ZipFile,ZIP_DEFLATED
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

src,out=map(Path,sys.argv[1:3])
out.mkdir(exist_ok=True,parents=True)
rows=[json.loads(p.read_text()) for p in sorted(src.glob('*/point.json'))]
summary={}
fig,axes=plt.subplots(1,2,figsize=(9,3.8),layout='constrained')
for method,ax in zip(['pbe','d3bj'],axes):
    details=[]
    for fine in [False,True]:
        data=sorted([r for r in rows if r['method']==method and r['fine']==fine],key=lambda r:r['d'])
        assert len(data)>=(2 if fine else 8)
        best=min(data,key=lambda r:r['energy_Ry'])
        for r in data:r['relative_meV_atom']=(r['energy_Ry']-best['energy_Ry'])*13605.693123/4
        details.append(dict(d=best['d'],interior=best not in [data[0],data[-1]],span=max(r['relative_meV_atom'] for r in data)))
        ax.plot([r['d'] for r in data],[r['relative_meV_atom'] for r in data],'s--' if fine else 'o-',label='Higher cutoff and mesh' if fine else 'Baseline')
    ax.axvline(3.35,ls=':',color='gray',label='3.35 Å reference')
    ax.set(title={'pbe':'PBE','d3bj':'PBE + D3(BJ)'}[method],xlabel='Layer spacing (Å)',ylabel='Relative energy (meV/atom)')
    ax.legend(fontsize=7,frameon=False)
    summary[method]=details
fig.savefig(out/'curves.png',dpi=155)
with (out/'energies.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
with ZipFile(out/'qe_runs.zip','w',ZIP_DEFLATED) as z:
    for folder in sorted(src.iterdir()):
        if (folder/'point.json').exists():
            for name in ['pw.in','pw.out','point.json']:z.write(folder/name,folder.name+'/'+name)
summary.update(count=len(rows),seconds=[min(r['seconds'] for r in rows),max(r['seconds'] for r in rows)])
(out/'summary.json').write_text(json.dumps(summary,indent=2))
print(summary)
