"""Rebuild G from saved raw tables and check direct sink–sheet neighbors at the boundaries."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import io,sys
from zipfile import ZipFile, Path as ZPath
import numpy as np
from scipy.spatial import cKDTree
from compare import R,save,data
W=R.parent/'workshop'/'matched'
sys.path.insert(0,str(W))
from extract import frames

def audit(folder,branch):
    records=[]; contacts=[]
    with ZipFile(R/folder/'runs.zip') as z:
        names=sorted(p.split('/')[0] for p in z.namelist() if p.endswith('_'+branch+'/flux.dat'))
        assert len(names)==12
        for name in names:
            cell,i,_=name.split('_')
            ids=np.loadtxt(W/('cold_'+cell+'.dump'),skiprows=9)[:,0].astype(int)-1
            for step,L,a in frames(ZPath(z,name+'/forces.dump'),11):
                sheet=a[:,1]==46
                assert not np.any(sheet[ids])
                tree=cKDTree(np.mod(a[sheet,2:5],L),boxsize=L)
                d=tree.query(np.mod(a[ids,2:5],L))[0]
                count=(d<10).sum()
                q=(a[ids,-3:]**2).sum()/(a[~sheet,-3:]**2).sum()
                contacts.append(dict(branch=branch,cell=cell,split=int(i)+1,step=step,active=int(branch!='release'),
                    n_ids=len(ids),min_distance_A=d.min(),within_5A=int((d<5).sum()),within_10A=count,
                    fraction_10A=count/len(ids),polymer_cross_force_squared_fraction=q))
            area=L[0]*L[1]*1.e-20
            flux=np.loadtxt(io.BytesIO(z.read(name+'/flux.dat')))
            ledger=np.loadtxt(io.BytesIO(z.read(name+'/energy.dat')))
            # Independently integrate the 0.1 ps bin means in SI.
            increment=np.diff(ledger[:,0])*.25e-15
            assert np.array_equal(flux[:,0],ledger[1:,0])
            J=4184/6.02214076e23
            Q=(flux[:,3]*J*1.e12)@increment
            D=(flux[:,1]-flux[:,2])@increment
            E=(ledger[-1]-ledger[0])*J
            records.append((cell,Q,D,E[4]-E[1],E[2]+E[5],E[5],E[2]))
    for cell in sorted({r[0] for r in records})+['pooled']:
        rows=[r[1:] for r in records if cell=='pooled' or cell==r[0]]
        Q,D,hot,cold,sink,stored=np.array(rows).sum(0)
        assert D>0
        G=Q/D/(2*area*1e6)
        earlier=next(r for r in data(folder+'/windows.csv') if r['cell']==cell and r['start_ps']=='0'
                   and r['stop_ps']=='80' and r.get('branch',branch)==branch and r.get('split','all')=='all')
        assert abs(G-float(earlier['G_phase' if folder=='matched' else 'G_phase_500']))<1.e-8
        checks.append(dict(cell=cell,branch=branch,heat_aJ=Q*1.e18,from_sheet_aJ=hot*1.e18,
                    from_polymer_aJ=cold*1.e18,sink_aJ=sink*1.e18,PDMS_storage_aJ=stored*1.e18,
                    integral_K_ps=D*1.e12,G_MW_m2K=G))
    starts=[r for r in contacts if not r['step']]
    ends=[r for r in contacts if r['step']]
    for state,group in [('start',starts),('end',ends)]:
        s=np.array([r['within_10A'] for r in group])
        q=np.array([r['polymer_cross_force_squared_fraction'] for r in group])
        print(branch,state,'frames with direct neighbors',int((s>0).sum()),'min/median/max count',s.min(),np.median(s),s.max(),'median/max squared share',np.median(q),max(q))
    return contacts
checks=[]
if __name__=='__main__':
    tests=[('matched','drive'),('matched','release'),('damping','weak')]
    if (R/'cold/windows.csv').exists():tests.append(('cold','cold'))
    contacts=[]
    for folder,branch in tests:contacts.extend(audit(folder,branch))
    save('boundary_neighbors.csv',contacts)
    save('energy_SI.csv',checks)
