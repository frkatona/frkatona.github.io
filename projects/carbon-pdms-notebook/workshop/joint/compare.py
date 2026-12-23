"""Run from workshop. Pass RUN_ROOT to extract fresh data, omit it to verify and analyze the archive."""
import argparse, csv, io, json, sys, tempfile
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import numpy as np
from launch import MATCH, ARCH, BASE, DEST, inputs_for, sha, SEEDS, STEPS
sys.path.insert(0,str(MATCH))
from extract import process, frames, direct
from analyze import load, integrate, curve, table, conversion

KEYS=[(s,i) for s in SEEDS for i in range(4)]
WINDOWS=[(0,10),(0,20),(0,40),(40,80),(0,80)]

def name(s,i):return f'{s}_{i}_joint'

def active(log,ref):
    lines=log.splitlines()
    assert f"fix hot sheet langevin 350 350 500 {ref['hotseed']} tally yes" in lines
    assert f"fix sink coldpoly langevin 300 300 500 {ref['coldseed']} tally yes" in lines
    assert 'Total wall time:' in log

def extract(root):
    DEST.mkdir(exist_ok=True,parents=True)
    folders=[root/name(*key) for key in KEYS]
    if not all((f/'done.json').exists() for f in folders):
        raise ValueError('Incomplete campaign, analysis deferred.')
    manifest={}
    candidate=DEST/'runs.candidate.zip'
    with ZipFile(candidate,'w',ZIP_DEFLATED) as z:
        for (s,i),f in zip(KEYS,folders):
            rec,flux,ledger,profile=process(f)
            _,ref=inputs_for(s,i)
            assert rec['state_hash']==ref['state_hash']
            active((f/'lammps.log').read_text(errors='replace'),ref)
            assert np.all(np.ptp(ledger[:,4:],axis=0)>0)
            manifest[f.name]=rec
            for fn in ['flux.dat','energy.dat','lammps.log','forces.dump','done.json','end.restart']:
                z.write(f/fn,f.name+'/'+fn)
            buf=io.BytesIO()
            np.save(buf,profile,allow_pickle=False)
            z.writestr(f.name+'/profile.npy',buf.getvalue())
            print('Extracted',f.name,flush=True)
        z.writestr('manifest.json',json.dumps(manifest,indent=2))
    candidate.replace(DEST/'runs.zip')

def verify():
    records=load()
    with ZipFile(DEST/'runs.zip') as z,tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        manifest=json.loads(z.read('manifest.json'))
        assert len(manifest)==12
        for s,i in KEYS:
            k=name(s,i)
            rec=manifest[k]
            def raw(f):return z.read(k+'/'+f)
            inputs,ref=inputs_for(s,i)
            assert rec['sha256']=={n:sha(b) for n,b in inputs.items()}
            assert rec['cold_damping_fs']==500 and rec['hot_damping_fs']==500 and rec['branch']=='joint'
            assert all(rec[n]==ref[n] for n in ['cell','block','steps','ranks','hotseed','coldseed','state_hash','area_A2'])
            assert all(rec[n]==v for n,v in json.loads(raw('done.json')).items())
            assert sha(raw('end.restart'))==rec['end_sha256']
            active(raw('lammps.log').decode(errors='replace'),ref)
            (folder/'pairs.in').write_bytes(inputs['pairs.in'])
            (folder/'forces.dump').write_bytes(raw('forces.dump'))
            bounds=list(frames(folder/'forces.dump',11))
            assert [step for step,L,a in bounds]==[0,STEPS]
            assert sha(bounds[0][2][:,:8].tobytes())==ref['state_hash']
            for j,(_,L,a) in enumerate(bounds):
                err=direct(folder,a,L)
                assert err<.005 and abs(err-rec['force_errors'][j])<1.e-8
            f=np.loadtxt(io.BytesIO(raw('flux.dat')))
            e=np.loadtxt(io.BytesIO(raw('energy.dat')))
            p=np.load(io.BytesIO(raw('profile.npy')),allow_pickle=False)
            assert f.shape==(800,4) and e.shape==(801,6) and p.shape==(801,23)
            assert all(np.isfinite(x).all() for x in [f,e,p])
            assert np.array_equal(f[:,0],e[1:,0]) and np.array_equal(e[:,0],np.arange(801)*400)
            assert np.max(abs(e[:,1]+e[:,2]-e[:,3]))<1e-4 and np.all(np.ptp(e[:,4:],axis=0)>0)
            assert np.all(p[:,4:18:2].sum(1)==1521) and np.allclose(p[:,5:18:2].sum(1)/1521,p[:,3])
            assert np.allclose((p[:,5]+p[:,7])/p[:,2],p[:,1])
            base=records[s,i,'drive']
            assert np.array_equal(p[0],base['profile'][0])
            assert np.max(abs(e[0]-base['ledger'][0]))<1e-5
            records[s,i,'joint']=dict(meta=rec,flux=f,ledger=e,profile=p)
    print('Verified 12 physical starts, input changes, bath settings, energy grids and 24 new boundary force sums.')
    return records

def compare(records):
    groups=[(str(s),[k for k in KEYS if k[0]==s]) for s in SEEDS]+[('pooled',KEYS)]
    def get(keys,b):return [records[s,i,b] for s,i in keys]
    def aggregate(keys,start=0,stop=80):
        vals=[integrate(get(keys,b),stop,start) for b in ('drive','joint','release')]
        a,b,c=vals
        def div(x,y):return x/y if x is not None and y is not None and y>0 else None
        g1,g2=a['G_phase'],b['G_phase']
        row=dict(start_ps=start,stop_ps=stop,n=len(keys),delta_G=g2-g1 if None not in (g1,g2) else None,
                 G_ratio=div(g2,g1),heat_ratio=div(b['transferred_kcal_mol'],a['transferred_kcal_mol']),
                 gap_ratio=div(b['phase_K_ps'],a['phase_K_ps']),release_G=c['G_phase'],
                 joint_to_release=div(g2,c['G_phase']))
        for x,t in zip(vals[:2],['100','500']):
            for prop in ['G_phase','G_local','G_raw_phase','T_sheet_K','T_PDMS_K','T_near_K','cold_T_K','drop_K',
                         'drop_local_K','heat_flux_MW_m2','transferred_kcal_mol','phase_K_ps','local_K_ps',
                         'sheet_input','sink_removal','delta_sheet','delta_polymer','balance','err_sheet','err_polymer',
                         'cold_contact_max','cold_opposite_fraction']:
                row[prop+'_'+t]=x[prop]
        if row['G_ratio'] is not None:
            assert np.isclose(row['G_ratio'],row['heat_ratio']/row['gap_ratio'])
        return row
    windows=[dict(cell=label,**aggregate(keys,start,stop)) for label,keys in groups for start,stop in WINDOWS]
    pairs=[dict(cell=s,split=i+1,**aggregate([(s,i)])) for s,i in KEYS]
    omission=[dict(omitted=kind,index=j+1 if idx==1 else j,**aggregate([k for k in KEYS if k[idx]!=j]))
              for kind,idx,js in [('cell',0,SEEDS),('split',1,range(4))] for j in js]
    # Exploratory diagnostic. Apply the same exclusion to both members of a pair.
    clean=[(s,i) for s,i in KEYS if not any(np.any(records[s,i,b]['profile'][1:,21]>0)
                                          for b in ['drive','joint'])]
    if clean and len(clean)<len(KEYS):
        omission.append(dict(omitted='any_cold_contact',index='all affected pairs',**aggregate(clean)))
    traces=[]
    for b,t in [('drive',100),('joint',500),('release','off')]:
        items=get(KEYS,b)
        c=curve(items)
        for j in range(9,800,10):
            x=integrate(items,(j+1)//10)
            traces.append(dict(both_fs=t,stop_ps=(j+1)//10,G=x['G_phase'],G_local=x['G_local'],
                               mean_Q=c['Q'][j],mean_D=c['D'][j],drop_K=x['drop_K'],
                               flux_MW_m2=x['heat_flux_MW_m2'],last_ps_gap_K=c['drop_K'][j-9:j+1].mean()))
    checks=[]
    for s,i in KEYS:
        for b,t in [('drive',100),('joint',500)]:
            r=records[s,i,b]
            v=integrate([r])
            z=curve([r])
            d=r['meta']
            checks.append(dict(cell=s,split=i+1,both_fs=t,seconds=d['seconds'],state_sha256=d['state_hash'],
                        cold_contact_frames=np.count_nonzero(r['profile'][1:,21]),
                        max_relative_force_error=max(d['force_errors']),peak_abs_imbalance=max(abs(z['balance'])),
                        end_max_error_pct=100*max(abs(v['err_sheet']),abs(v['err_polymer']))/abs(v['transferred_kcal_mol']),
                        **v))
    # Verify unchanged earlier baselines with the independently published numbers.
    with (ARCH/'windows.csv').open() as f:
        old={(x['cell'],x['branch'],int(x['stop_ps'])):x for x in csv.DictReader(f) if x['split']=='all'}
    for x in windows:
        if x['start_ps']:continue
        for b,v in [('drive','G_phase_100'),('release','release_G')]:
            assert np.isclose(float(old[x['cell'],b,x['stop_ps']]['G_phase']),x[v])
    for file,rows in [('windows',windows),('pairs',pairs),('omissions',omission),('running',traces),('checks',checks)]:
        table(DEST/(file+'.csv'),rows)
    for x in windows:
        if x['cell']=='pooled' or (x['stop_ps']==80 and not x['start_ps']):
            print(x['cell'],x['start_ps'],x['stop_ps'],*[round(x[k],3) for k in
            ('G_phase_100','G_phase_500','G_ratio','drop_K_100','drop_K_500','heat_ratio','release_G')])

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path,nargs='?')
    args=cli.parse_args()
    if args.root:extract(args.root)
    compare(verify())
