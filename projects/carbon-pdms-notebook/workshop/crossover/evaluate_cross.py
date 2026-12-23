"""Study 21. Compare each new switch with its exact Study 20 control."""
from run_cross import *
sys.path.insert(0,str(home.parent/"branches"))
from measure import assess,estimate,ratio
from archive import frames
from analysis import analyze,direct
import io,numpy as np,tempfile
from itertools import product
modes=('near','far')
reps=range(1,5)
intervals=((0,80),(0,40),(40,80),(0,20),(20,40),(40,60),(60,80))
metrics=('flux_GW_m2','G_local','gap_local','G_bath','sink_flux_GW_m2')
def save(key,rows):
    with (out/(key+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
def read(switched):
    data={};checks=[];ends=set();streams=set()
    with ZipFile((out if switched else old.out)/'observations.zip') as z,ZipFile(R/'nanosecond/observations.zip') as prior,tempfile.TemporaryDirectory() as td:
        path=Path(td)
        prefix=json.loads(prior.read('starts.json'))[-1]
        for name in names:
            h,k=name.split('_');s=int(k);m=other(h) if switched else h
            def prior_file(f):return prior.read(f'{name}/{prefix}/{f}')
            (path/'forces.dump').write_bytes(prior_file('forces.dump'))
            step,L,parent=list(frames(path/'forces.dump',11))[-1]
            assert step==4000000
            priorE=np.loadtxt(io.BytesIO(prior_file('energy.dat')))[-1]
            priorT=np.load(io.BytesIO(prior_file('thermometry.npy')),allow_pickle=False)[-1]
            for r in reps:
                def get(f):return z.read(label(name,r)+'/'+f)
                files,params=(inputs if switched else old.inputs)(name,r)
                rec=json.loads(get('done.json'))
                assert rec['nproc']==3 and rec['params']==params
                assert rec['inputs']=={key:sha(v) for key,v in files.items()}
                assert rec['end']==sha(get('end.restart'))
                ends.add(rec['end'])
                streams.update([params['hotseed'],params['coldseed']])
                log=get('log.lammps').decode(errors='replace')
                for text in ['Total wall time:','group bath dynamic polymer var zone every 8',
                    'fix hot sheet langevin 350 350 100 '+str(params['hotseed'])+' tally yes',
                    'fix sink bath langevin 300 300 100 '+str(params['coldseed'])+' tally yes']:
                    assert text in log
                assert 'ERROR' not in log and 'reset_timestep' not in log
                (path/'pairs.in').write_bytes(files['pairs.in'])
                (path/'forces.dump').write_bytes(get('forces.dump'))
                snaps=list(frames(path/'forces.dump',11))
                assert [v[0] for v in snaps]==list(range(step,4320001,80000))
                first=snaps[0][2]
                assert np.array_equal(first[:,:2],parent[:,:2])
                delta=first[:,2:5]-parent[:,2:5]
                poserr=abs(delta-np.rint(delta/L)*L).max()
                velerr=abs(first[:,5:8]-parent[:,5:8]).max()
                assert poserr<1e-10 and velerr<1e-12
                assert all(np.allclose(L,B,rtol=0,atol=1e-10) for _,B,x in snaps)
                err=max(direct(path,x,B) for _,B,x in snaps)
                assert err<1e-6
                f=np.loadtxt(io.BytesIO(get('flux.dat')))
                e=np.loadtxt(io.BytesIO(get('energy.dat')))
                p=np.load(io.BytesIO(get('thermometry.npy')),allow_pickle=False)
                assert f.shape==(800,5) and e.shape==(801,9) and p.shape==(801,16)
                assert np.array_equal(e[:,0],np.arange(step,4320001,400))
                assert np.array_equal(e[1:,0],f[:,0]) and np.array_equal(e[:,0],p[:,0])
                assert all(np.isfinite(x).all() for x in (f,e,p))
                assert np.max(abs(e[:,1]+e[:,2]-e[:,3]))<1e-4
                assert np.min(f[:,4])>0 and max(abs(p[:,11]))==0
                assert p[:,7].min()>=params['low']-1e-7 and p[:,9].max()<=params['high']+1e-7
                # The switch changes which atoms define the sink at time zero.
                common=[0,1,2,4,5,10,11,12,13,14,15] if switched else list(range(16))
                np.testing.assert_allclose(p[0,common],priorT[common],atol=1e-7,rtol=1e-8)
                for tick,box,X in snaps:
                    idx=(tick-step)//400
                    dist=abs((X[:,4]-e[idx,8]+box[2]/2)%box[2]-box[2]/2)
                    sel=(X[:,1]!=46)&(dist>=params['low'])&(dist<=params['high'])
                    assert sel.sum()==p[idx,6] and ((X[:,1]!=46)&(dist<5)).sum()==p[idx,5]
                    np.testing.assert_allclose([dist[sel].min(),dist[sel].mean(),dist[sel].max()],p[idx,7:10],rtol=0,atol=1e-7)
                eerr=max(abs(priorE[1:4]-e[0,1:4]))
                assert eerr<1e-5 and max(abs(e[0,4:6]))<1e-9
                checks.append(dict(parent=s,history=h,mode=m,rep=r,low_A=params["low"],high_A=params["high"],initial_sink_atoms=p[0,6],initial_sink_K=p[0,3],initial_local_K=p[0,2],hotseed=params['hotseed'],coldseed=params['coldseed'],
                    seconds=rec['seconds'],position_error_A=poserr,velocity_error_A_fs=velerr,energy_error_kcal_mol=eerr,
                    force_relative_error=err,force_frames=len(snaps),masks=len(p),overlap=int(p[:,11].sum()),
                    start_sha256=rec['inputs']['start.restart'],end_sha256=rec['end']))
                data[(s,h,r),m]=(f,e,p,L)
    assert len(ends)==24 and len(streams)==48
    return data,checks

def contrast(x,y):
    v={}
    for k in metrics:
        v[k+'_change']=y[k]-x[k] if '' not in (y[k],x[k]) else ''
        v[k+'_pct']=ratio(x[k],y[k])
    return v

def summarize(data):
    individual=[];pooled=[];pairs=[];effects=[];omits=[]
    for p in parents+['pooled']:
        ps=parents if p=='pooled' else [p]
        for h in [*modes,'both']:
            hs=modes if h=='both' else [h]
            for r in ([*reps,'all'] if p!='pooled' and h!='both' else ['all']):
                group=list(product(ps,hs,reps if r=='all' else [r]))
                cell={}
                for m in modes:
                    for a,b in intervals:
                        v=estimate(data,group,m,a,b)
                        sink=v['sink_aJ']*1000/(v['both_faces_nm2']*v['n']*(b-a))
                        cell[m,a,b]=dict(parent=p,history=h,rep=r,**v,sink_flux_GW_m2=sink,
                            half_change_pct='',max_drift_K='',flags='',positive=v['heat_aJ']>0 and v['gap_local']>0)
                    for a,b in intervals[:3]:
                        mid=(a+b)//2
                        assess(cell[m,a,mid],cell[m,mid,b],cell[m,a,b])
                (pooled if r=='all' else individual).extend(cell.values())
                if r!='all':
                    for a,b in intervals:
                        pairs.append(dict(parent=p,history=h,rep=r,start_ps=a+1000,stop_ps=b+1000,
                            **contrast(cell['near',a,b],cell['far',a,b])))
    lookup={(v['parent'],v['history'],v['mode'],v['start_ps'],v['stop_ps']):v for v in pooled}
    for p in parents+['pooled']:
        for a,b in intervals:
            def val(h,m):return lookup[p,h,m,a+1000,b+1000]
            nn,nf,fn,ff=[val(h,m) for h,m in product(modes,modes)]
            for k in metrics:
                x,y=val('both','near')[k],val('both','far')[k]
                A,B,C,D=[v[k] for v in (nn,nf,fn,ff)]
                assert '' not in (A,B,C,D,x,y),('Undefined aggregate',p,a,b,k)
                effects.append(dict(parent=p,start_ps=1000+a,stop_ps=1000+b,metric=k,NN=A,NF=B,FN=C,FF=D,
                    near=x,far=y,current=y-x,current_pct=ratio(x,y),near_start=B-A,far_start=D-C,
                    near_start_pct=ratio(A,B),far_start_pct=ratio(C,D),history_near=C-A,history_far=D-B,
                    interaction=(D-C)-(B-A),old=D-A,old_pct=ratio(A,D)))
    for omit in parents:
        group=list(product([s for s in parents if s!=omit],modes,reps))
        n,f=[estimate(data,group,m,0,80) for m in modes]
        for v in (n,f):v['sink_flux_GW_m2']=v['sink_aJ']*1000/(v['both_faces_nm2']*v['n']*80)
        omits.append(dict(omitted=omit,**contrast(n,f)))
    # Every unchanged 80 and 40 ps arm should reproduce its published record.
    with (old.out/'windows.csv').open() as stream:
        ref={(v['parent'],v['mode'],v['rep'],v['start_ps'],v['stop_ps']):v for v in csv.DictReader(stream)}
    matched=0
    for v in individual:
        if v['history']==v['mode'] and v['stop_ps']-v['start_ps']>=40:
            row=ref[tuple(str(v[k]) for k in ['parent','mode','rep','start_ps','stop_ps'])]
            for k,u in row.items():
                # Study 20 left the half-window diagnostics blank on 40 ps rows.
                if not u and k in ('flags','half_change_pct','max_drift_K') and v['stop_ps']-v['start_ps']==40:continue
                if k in ('mode','flags') or not u:assert str(v[k])==u,(k,v[k],u)
                else:assert np.isclose(float(v[k]),float(u),atol=1e-10,rtol=1e-10)
            matched+=1
    assert matched==len(ref)==72
    for key,rows in [('windows',individual),('pools',pooled),('pairs',pairs),('effects',effects),('omit',omits)]:save(key,rows)
    for v in effects:
        if v['parent']=='pooled' and v['metric'] in ['flux_GW_m2','G_local']:
            print(v['start_ps'],v['stop_ps'],v['metric'],*[round(v[k],3) for k in ('NN','NF','FN','FF','current_pct','old_pct')])
    for a,b in intervals[:3]:
        rows=[v for v in individual if v['start_ps']==1000+a and v['stop_ps']==1000+b]
        print('Passes',a,b,sum(v['flags']=='pass' for v in rows),'of',len(rows))

def main():
    data,c=read(False)
    switched,t=read(True)
    assert not set(data).intersection(switched)
    data.update(switched)
    for x,y in zip(c,t):
        assert all(x[k]==y[k] for k in ['parent','history','rep','start_sha256','hotseed','coldseed'])
        assert x['mode']!=y['mode']
        assert x['high_A']<y['low_A'] or y['high_A']<x['low_A']
        ix=(x['parent'],x['history'],x['rep'])
        A,B=[data[ix,m] for m in modes]
        np.testing.assert_allclose(A[1][0,1:4],B[1][0,1:4],rtol=0,atol=1e-5)
        assert not np.array_equal(A[0][:,3],B[0][:,3])
    assert len(set(v['end_sha256'] for v in c+t))==48
    save('checks',c+t)
    summarize(data)
if __name__=='__main__':main()
