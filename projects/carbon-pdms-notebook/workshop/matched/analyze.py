"""Matched thermal protocol analysis. No MD executable needed for the distributed data.
Run python matched/analyze.py from workshop. Use --cache RUN_ROOT for interim checks only.
"""
from pathlib import Path
import sys, io, argparse, csv, json
from zipfile import ZipFile
import numpy as np
from run import SEEDS, HERE, sha
from extract import DEST
sys.path.insert(0,str(HERE.parent/'interface'))
from analyze_interface import fit, conductance_rate, table

DT=0.1  # ps per record
BRANCHES=('drive','release')
WINDOWS=(10,20,40,80)
BANDS=('0_4','4_5','5_6','6_8','8_10','10_12','12_plus')
ALL='pooled'

def load(cache=None):
    """Collect the compact series. Check every copy of the primary measurements."""
    records={}
    def add(data,name,z=None):
        with np.load(data,allow_pickle=False) as dat:
            d=json.loads(str(dat['meta']))
            key=d['cell'],d['block'],d['branch']
            assert name=='%d_%d_%s'%key
            f,e,p=[dat[k] for k in ('flux','ledger','profile')]
            assert f.shape==(800,4) and e.shape==(801,6) and p.shape==(801,23)
            assert np.array_equal(f[:,0],e[1:,0]) and np.array_equal(e[:,0],np.arange(801)*400)
            assert all(np.isfinite(a).all() for a in [f,e,p])
            assert np.all(p[:,4:18:2].sum(1)==1521) and np.all(p[:,2]==p[:,4]+p[:,6])
            assert np.allclose((p[:,5]+p[:,7])/p[:,2],p[:,1])
            assert np.allclose(p[:,5:18:2].sum(1)/1521,p[:,3])
            assert np.max(abs(e[:,1]+e[:,2]-e[:,3]))<1.e-4
            assert max(d['force_errors'])<.005
            if z:
                for raw,a in [('flux.dat',f),('energy.dat',e)]:
                    assert np.array_equal(np.loadtxt(io.BytesIO(z.read(name+'/'+raw))),a)
                assert d==manifest[name]
                assert sha((HERE/'in.matched').read_bytes())==d['sha256']['in.matched']
                if d['branch']=='drive':
                    assert sha(z.read(name+'/end.restart'))==d['end_sha256']
                else:
                    assert np.max(abs(e[:,4:]))==0
            records[key]=dict(meta=d,flux=f,ledger=e,profile=p)
    if cache:
        for path in sorted((cache/'extracted').glob('*.npz')):add(path,path.stem)
    else:
        manifest=json.loads((DEST/'manifest.json').read_text())
        with ZipFile(DEST/'runs.zip') as z:
            for name in manifest:add(io.BytesIO(z.read(name+'/series.npz')),name,z)
        assert len(records)==24
    with ZipFile(HERE/'starts.zip') as z:
        for s in SEEDS:
            expected=sha(z.read(f'{s}/start.restart'))
            for i in range(4):
                if (s,i,'drive') not in records:
                    assert cache
                    break
                a=records[s,i,'drive']
                assert a['meta']['sha256']['start.restart']==expected
                expected=a['meta']['end_sha256']
                if (s,i,'release') in records:
                    b=records[s,i,'release']
                    assert a['meta']['state_hash']==b['meta']['state_hash']
                    assert a['meta']['sha256']['start.restart']==b['meta']['sha256']['start.restart']
                    assert np.array_equal(a['profile'][0],b['profile'][0])
                    assert np.max(abs(a['ledger'][0]-b['ledger'][0]))<1e-5
    return records

def conversion(A):
    # (kcal/mol/ps) to MW/m^2, split between the two faces of one sheet
    return 4184/6.02214076e23*1e12/(2*A*1.e-20)*1e-6

def ratio(q,den,factor):
    return float(factor*q/den) if den>0 else None

def integrate(items,stop=80,start=0):
    lo,hi=[int(round(x/DT)) for x in (start,stop)]
    f=np.concatenate([r['flux'][lo:hi] for r in items])
    p=np.concatenate([r['profile'][lo+1:hi+1] for r in items])
    A=items[0]['meta']['area_A2']
    assert all(abs(r['meta']['area_A2']-A)<1e-8 for r in items)
    delta=np.sum([r['ledger'][hi]-r['ledger'][lo] for r in items],axis=0)
    _,sheet,polymer,total,hot,cold=delta
    Q=f[:,3].sum()*DT
    D=(f[:,1]-f[:,2]).sum()*DT
    D5=(p[:,0]-p[:,1]).sum()*DT
    # Also compare the two spatial definitions at identical cadence and COM convention.
    Draw=(p[:,0]-p[:,3]).sum()*DT
    factor=conversion(A)
    return dict(start_ps=start,stop_ps=stop,n=len(items),face_A2=A,transferred_kcal_mol=Q,
                phase_K_ps=D,G_phase=ratio(Q,D,factor),local_K_ps=D5,G_local=ratio(Q,D5,factor),
                raw_phase_K_ps=Draw,G_raw_phase=ratio(Q,Draw,factor),
                drop_K=D/(DT*len(f)),drop_local_K=D5/(DT*len(f)),
                T_sheet_K=f[:,1].mean(),T_PDMS_K=f[:,2].mean(),T_near_K=p[:,1].mean(),
                cold_T_K=p[:,18].mean(),cold_dist_A=p[:,19].mean(),cold_opposite_fraction=p[:,20].mean(),
                cold_in_contact=p[:,21].mean(),cold_contact_max=int(p[:,21].max()),cold_group_size=p[:,22].mean(),
                heat_flux_MW_m2=factor*f[:,3].mean(),sheet_input=hot,sink_removal=cold,
                delta_sheet=sheet,delta_polymer=polymer,delta_total=total,
                Q_from_sheet=hot-sheet,Q_from_polymer=cold+polymer,
                balance=total-hot+cold,err_sheet=Q-hot+sheet,err_polymer=Q-cold-polymer)

def curve(items):
    f=np.mean([r['flux'] for r in items],axis=0)
    e=np.mean([r['ledger']-r['ledger'][0] for r in items],axis=0)[1:]
    p=np.mean([r['profile'][1:] for r in items],axis=0)
    return dict(t_ps=f[:,0]*.00025,T_sheet_K=f[:,1],T_PDMS_K=f[:,2],drop_K=f[:,1]-f[:,2],
                local_drop_K=p[:,0]-p[:,1],Q=np.cumsum(f[:,3])*DT,D=np.cumsum(f[:,1]-f[:,2])*DT,
                Q_from_sheet=e[:,4]-e[:,1],Q_from_polymer=e[:,5]+e[:,2],balance=e[:,3]-e[:,4]+e[:,5])

def profile(items,stop):
    p=np.concatenate([r['profile'][1:10*stop+1] for r in items])
    return dict(stop_ps=stop,n=len(items),sheet_K=p[:,0].mean(),PDMS_K=p[:,3].mean(),
                **{b+'_K':p[:,5+2*j].sum()/p[:,4+2*j].sum() for j,b in enumerate(BANDS)},
                **{b+'_atoms':p[:,4+2*j].mean() for j,b in enumerate(BANDS)})

def old_data():
    with (DEST.parent/'interface/cells.csv').open() as stream:
        cond={int(r['seed']):r for r in csv.DictReader(stream) if r['scale']=='1.0'}
    original={}
    with ZipFile(DEST.parent/'interface/raw_runs.zip') as z:
        for cell in SEEDS:
            with z.open(f'{cell}_1.0/release.dat') as stream:
                a=np.loadtxt(stream)
            # Old data are 25 fs means. Re-bin at 100 fs to match the new fit.
            original[cell]=(a[:,1]-a[:,2]).reshape(800,4).mean(1)
    return cond,original

def fit_release(t,y,cells,cond,stop):
    cap=np.mean([[float(cond[s][k]) for k in ('capacity_sheet','capacity_PDMS')] for s in cells],axis=0)
    a=float(cond[cells[0]]['face_area_A2'])
    r=fit(t,y,DT,stop)
    return dict(stop_ps=stop,**r,capacity_sheet=cap[0],capacity_PDMS=cap[1],
                G_fit=conductance_rate(cap,r['rate'],a) if r['resolved'] else None)

def inspect_run(r):
    d=r['meta']
    c=curve([r])
    x=integrate([r])
    print(d['cell'],d['block']+1,d['branch'],
          'Q, D, G, G5, E residual, Q error',*[round(x[k],3) if x[k]!=None else '--' for k in
         ['transferred_kcal_mol','phase_K_ps','G_phase','G_local','balance','err_sheet']])
    return dict(cell=d['cell'],split=d['block']+1,branch=d['branch'],wall_seconds=d['seconds'],
                start_force_error=d['force_errors'][0],end_force_error=d['force_errors'][1],
                max_abs_balance=np.max(abs(c['balance'])),max_abs_Q_error_sheet=np.max(abs(c['Q']-c['Q_from_sheet'])),
                max_abs_Q_error_polymer=np.max(abs(c['Q']-c['Q_from_polymer'])),
                **x)

def analyze(runs):
    cond,original=old_data()
    checks=[inspect_run(runs[s,i,b]) for s in SEEDS for i in range(4) for b in BRANCHES]
    windows,profiles,traces,models,drift,leaves=[],[],[],[],[],[]
    def group(cells,branch,splits=range(4)):
        return [runs[s,i,branch] for s in cells for i in splits]
    for label in [*SEEDS,ALL]:
        cells=list(SEEDS) if label==ALL else [label]
        for branch in BRANCHES:
            items=group(cells,branch)
            ident=dict(cell=label,branch=branch)
            for stop in (1,*WINDOWS):
                windows.append(dict(**ident,split='all',**integrate(items,stop)))
                profiles.append(dict(**ident,**profile(items,stop)))
                for i in range(4):
                    windows.append(dict(**ident,split=i+1,**integrate(group(cells,branch,[i]),stop)))
            c=curve(items)
            for j in range(800):
                traces.append(dict(**ident,**{k:v[j] for k,v in c.items()}))
            if branch=='release':
                for method,y in [('matched',c['drop_K']),('study5',np.mean([original[s] for s in cells],axis=0))]:
                    for stop in WINDOWS:
                        models.append(dict(cell=label,origin=method,**fit_release(c['t_ps'],y,cells,cond,stop)))
            else:
                for i,j in [(0,1),(1,2),(2,3),(3,4),(0,2),(2,4),(0,4)]:
                    drift.append(dict(cell=label,drive_start_ps=80*i,drive_end_ps=80*j,
                                      **integrate(group(cells,branch,range(i,j)))))
    for s in SEEDS:
        cells=[k for k in SEEDS if k!=s]
        for b in BRANCHES:
            for stop in (1,*WINDOWS):
                leaves.append(dict(omitted=s,branch=b,**integrate(group(cells,b),stop)))
    split_omissions=[]
    for i in range(4):
        for b in BRANCHES:
            others=[j for j in range(4) if i!=j]
            split_omissions.append(dict(omitted_split=i+1,branch=b,**integrate(group(SEEDS,b,others))))
    table(DEST/'omit_one_split.csv',split_omissions)
    for name,rows in [('branches',checks),('windows',windows),('profiles',profiles),('traces',traces),
                      ('fits',models),('drive_drift',drift),('omit_one_cell',leaves)]:
        table(DEST/(name+'.csv'),rows)
    # Look at progressively longer prefixes instead of selecting frames on the
    # observed temperature difference, which the heat flow itself changes.
    prefixes=[]
    for label in [*SEEDS,ALL]:
        cells=list(SEEDS) if label==ALL else [label]
        for b in BRANCHES:
            c=curve(group(cells,b))
            factor=conversion(float(cond[cells[0]]['face_area_A2']))
            for j in range(9,800,10):
                prefixes.append(dict(cell=label,branch=b,stop_ps=(j+1)//10,
                    Q_mean_kcal_mol=c['Q'][j],D_mean_K_ps=c['D'][j],mean_drop_K=c['D'][j]/c['t_ps'][j],
                    G_phase=ratio(c['Q'][j],c['D'][j],factor)))
    table(DEST/'running.csv',prefixes)
    for w in windows:
        if w['split']=='all' and (w['stop_ps']==80 or w['cell']==ALL):
            print(w['cell'],w['stop_ps'],w['branch'],w['G_phase'],w['G_local'])
    print('Reconstructed all 12 pairs from 3 independent preparations.')

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--cache',type=Path)
    args=cli.parse_args()
    runs=load(args.cache)
    if args.cache:
        for r in runs.values():inspect_run(r)
    else:analyze(runs)
