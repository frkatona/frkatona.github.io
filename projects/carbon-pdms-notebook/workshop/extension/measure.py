"""Study 18 extension. Rebuild all tables from archived observations without running LAMMPS."""
from extend import *
from archive import frames,table
from analysis import analyze,direct
import io,tempfile,csv,numpy as np

def save(name,rows):
    with (dest/(name+'.csv')).open('w',newline='',encoding='utf8') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

def read_runs(stop=360):
    from resume import recover
    records={};checks=[]
    with tempfile.TemporaryDirectory() as tmp, ZipFile(dest/'continuations.zip') as arch, ZipFile(R/'distance/observations.zip') as prior:
        d=Path(tmp)
        starts=json.loads(arch.read('starts.json'))
        assert starts==sorted(set(starts)) and starts[0]==100 and starts[-1]<stop
        for name in names:
            m,k=name.split('_')
            def old(f):return prior.read(name+'/'+f)
            prev=old('end.restart')
            (d/'forces.dump').write_bytes(old('forces.dump'))
            _,L,previous=list(frames(d/'forces.dump',11))[-1]
            energy=np.loadtxt(io.BytesIO(old('energy.dat')))[-1]
            last=np.load(io.BytesIO(old('profile.npy')),allow_pickle=False)[-1,:12]
            poserr=verr=eerr=err=0.
            flux=[];ledger=[];thermo=[];snaptimes=set()
            for a,b in zip(starts,starts[1:]+[stop]):
                def get(f):return arch.read(name+'/'+str(a)+'/'+f)
                rec=json.loads(get('meta.json'))
                files,params=prepare(name) if a==100 else recover(name,prev,a)
                assert files['start.restart']==prev
                assert rec['start_ps']==a and rec['stop_ps']==b
                log=get('log.lammps').decode(errors='replace')
                assert 'ERROR' not in log and 'reset_timestep' not in log
                assert b!=360 or 'Total wall time:' in log
                assert 'group bath dynamic polymer var zone every 8' in log
                assert 'fix hot sheet langevin 350 350 100 '+str(params['hotseed'])+' tally yes' in log
                assert 'fix sink bath langevin 300 300 100 '+str(params['coldseed'])+' tally yes' in log
                assert rec['inputs']=={key:sha(v) for key,v in files.items()} and rec['params']==params
                prev=get('end.restart')
                assert rec['nproc']==3 and rec['end']==sha(prev)
                (d/'pairs.in').write_bytes(files['pairs.in'])
                (d/'forces.dump').write_bytes(get('forces.dump'))
                snaps=list(frames(d/'forces.dump',11))
                assert [t for t,_,x in snaps]==list(range(a*4000,b*4000+1,80000))
                first=snaps[0][2]
                assert np.array_equal(first[:,:2],previous[:,:2])
                delta=first[:,2:5]-previous[:,2:5]
                poserr=max(poserr,abs(delta-np.rint(delta/L)*L).max())
                verr=max(verr,abs(first[:,5:8]-previous[:,5:8]).max())
                assert poserr<1e-10 and verr<1e-12
                assert all(np.allclose(L,B,rtol=0,atol=1.e-10) for _,B,x in snaps)
                err=max(err,max(direct(d,x,B) for t,B,x in snaps))
                assert err<1.e-6
                snaptimes.update(t for t,B,x in snaps)
                previous=snaps[-1][2]
                f=np.loadtxt(io.BytesIO(get('flux.dat')))
                e=np.loadtxt(io.BytesIO(get('energy.dat')))
                p=np.load(io.BytesIO(get('thermometry.npy')),allow_pickle=False)
                np.testing.assert_allclose(p[0,:len(last)],last,atol=1e-7,rtol=1e-8)
                n=10*(b-a)
                assert f.shape==(n,5) and e.shape==(n+1,9) and p.shape==(n+1,16)
                assert np.array_equal(e[:,0],np.arange(a*4000,b*4000+1,400)) and np.array_equal(e[1:,0],f[:,0]) and np.array_equal(e[:,0],p[:,0])
                assert all(np.isfinite(x).all() for x in (f,e,p))
                assert min(f[:,4])>0 and np.max(abs(e[:,1]+e[:,2]-e[:,3]))<1.e-4
                assert max(abs(p[:,11]))==0 and p[:,7].min()>=params['low']-1.e-7 and p[:,9].max()<=params['high']+1.e-7
                for pop,j,i in [(288,1,12),(p[:,5],2,14)]:
                    np.testing.assert_allclose((pop*p[:,j]-p[:,i])/(pop-1),p[:,i+1])
                eerr=max(eerr,abs(energy[1:4]-e[0,1:4]).max())
                assert eerr<1e-5 and max(abs(e[0,4:6]))<1.e-9
                if a!=100:e[:,4:6]+=energy[4:6]
                energy=e[-1];last=p[-1]
                flux.append(f);ledger.append(e[int(a!=100):]);thermo.append(p[int(a!=100):])
            f,e,p=map(np.vstack,(flux,ledger,thermo))
            assert len(f)==(stop-100)*10 and len(p)==len(e)==len(f)+1
            checks.append(dict(seed=k,mode=m,seconds=rec.get('seconds',0),timed_from_ps=starts[-1],position_error_A=poserr,velocity_error_A_fs=verr,
                energy_error_kcal_mol=eerr,force_relative_error=err,force_frames=len(snaptimes),masks=len(p),
                overlap_atoms=int(p[:,11].sum()),min_sink_A=min(p[:,7]),start_sha256=sha(old('end.restart')),end_sha256=rec['end']))
            records[int(k),m]=(f,e,p,L)
    if stop==360:save('checks',checks)
    return records

def evaluate(records,group,m,start,stop):
    # Invoke the original estimator on time relative to the 100 ps restart.
    v=analyze(records,group,m,start-100,stop-100)
    v.update(start_ps=start,stop_ps=stop)
    numer=area=0.
    for s in group:
        f,e,p,L=records[s,m]
        A=L[0]*L[1]
        ps=p[10*(start-100)+1:10*(stop-100)+1]
        numer+=A*np.mean(ps[:,13]-ps[:,15]);area+=A
    gap=numer/area
    v['gap_com_K']=gap
    v['G_com']=1000*v['flux_GW_m2']/gap if gap>0 else ''
    v['com_change_pct']=100*(v['G_com']/v['G_local']-1) if v['G_local'] and v['G_com'] else ''
    return v

def assess(records,g,m,a,b):
    mid=(a+b)//2
    x,y,z=[evaluate(records,g,m,l,h) for l,h in [(a,mid),(mid,b),(a,b)]]
    half=100*abs(y['G_local']-x['G_local'])/abs(z['G_local']) if all(r['G_local'] for r in (x,y,z)) else ''
    drift=max(abs(y[k]-x[k]) for k in ['sheet_K','whole_K','local_K','sink_K'])
    flags=[]
    if any(r['heat_aJ']<=0 or r['gap_local']<=0 for r in (x,y,z)):flags.append('sign')
    if z['stored_pct']=='' or abs(z['stored_pct'])>10:flags.append('storage')
    if z['heat_aJ']==0 or max(abs(z[k]) for k in ['hot_error_pct','cold_error_pct'])>5:flags.append('energy')
    if half=='' or half>10:flags.append('halves')
    if drift>2:flags.append('temperature')
    return dict(z,early_G=x['G_local'],late_G=y['G_local'],half_change_pct=half,max_drift_K=drift,flags='+'.join(flags) or 'pass'),[x,y]

def main():
    records=read_runs()
    rows=[];halves=[];pairs=[];tracks=[]
    for g in [[k] for k in seeds]+[list(seeds)]:
        for a,b in [(200,280),(280,360),(200,360)]:
            pair=[]
            for m in ['near','far']:
                v,short=assess(records,g,m,a,b)
                rows.append(v);pair.append(v)
                if b-a==80:halves.extend(short)
            x,y=pair
            k=dict(seed=x['seed'],start_ps=a,stop_ps=b)
            for key in ['G_local','G_com','G_bath','G_phase','flux_GW_m2','gap_local','gap_bath']:
                k[key+'_pct']=100*(y[key]/x[key]-1) if x[key] and y[key]!='' else ''
            k['storage_difference_pp']=y['stored_pct']-x['stored_pct'] if x['stored_pct']!='' and y['stored_pct']!='' else ''
            pairs.append(k)
        for m in ['near','far']:
            for t in range(100,360,10):tracks.append(evaluate(records,g,m,t,t+10))
    for key,data in [('windows',rows),('halves',halves),('contrasts',pairs),('blocks',tracks)]:save(key,data)
    for v in rows:
        print(v['seed'],v['mode'],v['start_ps'],v['stop_ps'],*[round(v[k],2) if v[k]!='' else 'NA' for k in ('G_local','stored_pct','half_change_pct','max_drift_K','com_change_pct')],v['flags'])
if __name__=='__main__':main()
