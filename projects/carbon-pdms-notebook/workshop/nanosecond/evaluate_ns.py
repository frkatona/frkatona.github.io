"""Study 19. Rebuild all tables from archived observations without running LAMMPS."""
from run_ns import *
from extend import seeds
from archive import frames,table
from analysis import analyze,direct
import io,tempfile,csv,numpy as np

def save(name,rows):
    with (out/(name+'.csv')).open('w',newline='',encoding='utf8') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

def read_runs(stop=1000):
    records={};checks=[]
    with tempfile.TemporaryDirectory() as tmp, ZipFile(out/'observations.zip') as arch, ZipFile(R/'extension/continuations.zip') as prior:
        d=Path(tmp)
        starts=json.loads(arch.read('starts.json'))
        assert starts==sorted(set(starts)) and starts[0]==360 and starts[-1]<stop
        for name in names:
            m,k=name.split('_')
            def old(f):return prior.read(name+'/180/'+f)
            prev=old('end.restart')
            (d/'forces.dump').write_bytes(old('forces.dump'))
            _,L,previous=list(frames(d/'forces.dump',11))[-1]
            energy=np.loadtxt(io.BytesIO(old('energy.dat')))[-1]
            last=np.load(io.BytesIO(old('thermometry.npy')),allow_pickle=False)[-1]
            poserr=verr=eerr=err=0.
            flux=[];ledger=[];thermo=[];snaptimes=set()
            for a,b in zip(starts,starts[1:]+[stop]):
                def get(f):return arch.read(name+'/'+str(a)+'/'+f)
                rec=json.loads(get('meta.json'))
                files,params=inputs(name,a,prev)
                assert files['start.restart']==prev
                assert rec['start_ps']==a and rec['stop_ps']==b
                log=get('log.lammps').decode(errors='replace')
                assert 'ERROR' not in log and 'reset_timestep' not in log
                assert b!=1000 or 'Total wall time:' in log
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
                if a!=360:e[:,4:6]+=energy[4:6]
                energy=e[-1];last=p[-1]
                flux.append(f);ledger.append(e[int(a!=360):]);thermo.append(p[int(a!=360):])
            f,e,p=map(np.vstack,(flux,ledger,thermo))
            assert len(f)==(stop-360)*10 and len(p)==len(e)==len(f)+1
            checks.append(dict(seed=k,mode=m,seconds=rec.get('seconds',0),timed_from_ps=starts[-1],position_error_A=poserr,velocity_error_A_fs=verr,
                energy_error_kcal_mol=eerr,force_relative_error=err,force_frames=len(snaptimes),masks=len(p),
                overlap_atoms=int(p[:,11].sum()),min_sink_A=min(p[:,7]),start_sha256=sha(old('end.restart')),end_sha256=rec['end']))
            records[int(k),m]=(f,e,p,L)
    if stop==1000:save('checks',checks)
    return records

def evaluate(records,group,m,start,stop):
    # Invoke the original estimator on time relative to the 360 ps restart.
    v=analyze(records,group,m,start-360,stop-360)
    v.update(start_ps=start,stop_ps=stop)
    numer=area=0.
    for s in group:
        f,e,p,L=records[s,m]
        A=L[0]*L[1]
        ps=p[10*(start-360)+1:10*(stop-360)+1]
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


def rel(y,x):
    return 100*(y/x-1) if x and y!='' else ''

def association(rows,k,y,diff):
    if any(v[k]=='' or v[y]=='' for v in rows):return ''
    u,w=np.array([[v[k],v[y]] for v in rows],float).T
    if diff:u,w=np.diff(u),np.diff(w)
    return float(np.corrcoef(u,w)[0,1]) if u.std() and w.std() else ''

def analyze_ns(records):
    reports=[];pairs=[];short=[];comparison=[];assoc=[];pieces=[];loo=[]
    spans=[(360,680),(680,1000),(360,1000)]
    for g in [[s] for s in seeds]+[list(seeds)]:
        tag=g[0] if len(g)==1 else 'pooled'
        for m in ['near','far']:
            def assess_set(intervals):
                result=[]
                for a,b in intervals:
                    v,halves=assess(records,g,m,a,b)
                    v.update(duration_ps=b-a,contact_change_pct=rel(halves[1]['contacts_nm2'],halves[0]['contacts_nm2']),
                        normal_change_atm=halves[1]['pz_atm']-halves[0]['pz_atm'])
                    result.append(v)
                    if b-a==80:pieces.extend(halves)
                return result
            main=assess_set(spans)
            small=assess_set([(t,t+80) for t in range(360,1000,80)])
            short.extend(small);reports.extend(main)
            x,y,z=main
            # Additional sensitivity check after the interruption. Omit the
            # entire 80 ps block containing the restart at 720 ps.
            tail=evaluate(records,g,m,760,1000)
            obj=dict(seed=tag,mode=m,pass_all=all(v['flags']=='pass' for v in main),passes320=sum(r['flags']=='pass' for r in main[:2]),passes80=sum(r['flags']=='pass' for r in small))
            obj.update({'tail_'+key:tail[key] for key in ('flux_GW_m2','gap_local','G_local','G_bath')})
            for code,field in [('storage','stored_pct'),('halves','half_change_pct'),('drift','max_drift_K')]:
                for length,group in [(80,small),(320,main[:2])]:
                    obj[code+str(length)]=float(np.median([abs(v[field]) for v in group])) if all(v[field]!='' for v in group) else ''
            obj.update(contact_shift_pct=rel(y['contacts_nm2'],x['contacts_nm2']),normal_shift_atm=y['pz_atm']-x['pz_atm'],G_shift_pct=rel(y['G_local'],x['G_local']),
                flux_shift_pct=rel(y['flux_GW_m2'],x['flux_GW_m2']),gap_shift_K=y['gap_local']-x['gap_local'])
            comparison.append(obj)
            if tag!='pooled':
                for k in ['contacts_nm2','pz_atm']:
                    for diff in [False,True]:
                        assoc.append(dict(seed=tag,mode=m,descriptor=k,series='differences' if diff else 'levels',n=8-int(diff),
                            **{'r_'+key:association(small,k,key,diff) for key in ['G_local','flux_GW_m2','gap_local','local_K','whole_K']}))
        for a,b in spans+[(i,i+80) for i in range(360,1000,80)]:
            group=short if b-a==80 else reports
            x,y=[v for v in group if v['seed']==tag and v['start_ps']==a and v['stop_ps']==b]
            assert (x['mode'],y['mode'])==('near','far')
            k=dict(seed=tag,start_ps=a,stop_ps=b,duration_ps=b-a)
            for key in ['G_local','G_bath','G_phase','G_com','flux_GW_m2','gap_local','gap_bath','contacts_nm2']:
                k[key+'_pct']=rel(y[key],x[key])
            k['normal_difference_atm']=y['pz_atm']-x['pz_atm']
            pairs.append(k)
    for omit in seeds:
        g=[s for s in seeds if s!=omit]
        for a,b in spans:
            x,y=[evaluate(records,g,m,a,b) for m in ('near','far')]
            loo.append(dict(omitted=omit,start_ps=a,stop_ps=b,G_local_pct=rel(y['G_local'],x['G_local']),flux_GW_m2_pct=rel(y['flux_GW_m2'],x['flux_GW_m2'])))
    for name,data in [('windows',reports),('blocks',short),('halves',pieces),('changes',pairs),('comparison',comparison),('associations',assoc),('omit',loo)]:save(name,data)
    for row in reports:
        print(row['seed'],row['mode'],row['start_ps'],row['stop_ps'],*[round(row[k],2) if row[k]!='' else 'NA' for k in ('G_local','flux_GW_m2','stored_pct','half_change_pct','max_drift_K','contacts_nm2','pz_atm')],row['flags'])
if __name__=='__main__':analyze_ns(read_runs())
