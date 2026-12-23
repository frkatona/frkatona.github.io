"""Archive the benchmark trajectories, or rebuild the density and chain tables."""
from cure import OUT,save
import numpy as np,sys,io,re
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
names=['1.02','0.98','OPLS']
if len(sys.argv)>1:
    root=Path(sys.argv[1])
    with ZipFile(OUT/'bulk.zip','w',ZIP_DEFLATED) as z:
        for name in names:
            for f in ('blocks.dat','gyration.dat','screen.log','log.lammps'):
                z.write(root/name/f,name+'/'+f)
rows=[];curves=[]
with ZipFile(OUT/'bulk.zip') as z:
    for name in names:
        text=z.read(name+'/screen.log').decode(errors='replace')
        assert 'Total wall time:' in text and '32448 atoms' in text and 'ERROR' not in text
        initial=float(re.search(r'^\s*0\s+\S+\s+\S+\s+(\S+)',text.split('TotEng')[1],re.M)[1])
        raw=np.loadtxt(io.BytesIO(z.read(name+'/blocks.dat')))
        assert np.array_equal(raw[:,0],np.arange(100,16001,100))
        q=np.loadtxt(io.BytesIO(z.read(name+'/gyration.dat'))).reshape(33,65,2)
        assert np.all(q[:,0,1]==64) and np.all(q[:,0,0]==np.arange(33)*500)
        g=q[:,1:,1]
        for t,d,p,T in raw:
            j=int(t//500)
            curves.append(dict(group=name,time_ps=t*.001,density=d,P_atm=p,T_K=T,mean_Rg_A=g[j].mean() if t%500==0 else None))
        for k in range(4):
            part=raw[k*40:(k+1)*40];r=g[1+k*8:9+k*8]
            rows.append(dict(group=name,start_ps=k*4,stop_ps=(k+1)*4,initial_density=initial,
                mean_g_cm3=part[:,1].mean(),mean_pressure_atm=part[:,2].mean(),mean_T_K=part[:,3].mean(),
                initial_Rg_A=g[0].mean(),mean_Rg_A=r.mean(),chain_Rg_std_A=r.mean(axis=0).std(ddof=1)))
save('bulk_windows.csv',rows)
save('bulk_series.csv',curves)
for row in rows:print(row['group'],row['stop_ps'],round(row['mean_g_cm3'],5),round(row['mean_Rg_A'],3),round(row['mean_pressure_atm'],1))
