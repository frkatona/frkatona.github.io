"""Study 20. Rebuild the six result tables from compact observations."""
from run_branches import *
from archive import frames
from analysis import analyze,direct
import io,numpy as np,tempfile
from itertools import product
modes=('near','far')
reps=range(1,5)
intervals=((0,80),(0,40),(40,80))
metrics=('G_local','flux_GW_m2','gap_local','G_bath')
def save(key,rows):
    with (out/(key+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
def read():
    data={};checks=[];ends=set();streams=set()
    with ZipFile(out/'observations.zip') as z,ZipFile(R/'nanosecond/observations.zip') as prior,tempfile.TemporaryDirectory() as td:
        path=Path(td)
        prefix=json.loads(prior.read('starts.json'))[-1]
        for name in names:
            m,k=name.split('_');s=int(k)
            def old(f):return prior.read(f'{name}/{prefix}/{f}')
            (path/'forces.dump').write_bytes(old('forces.dump'))
            step,L,parent=list(frames(path/'forces.dump',11))[-1]
            assert step==4000000
            priorE=np.loadtxt(io.BytesIO(old('energy.dat')))[-1]
            priorT=np.load(io.BytesIO(old('thermometry.npy')),allow_pickle=False)[-1]
            for r in reps:
                def get(f):return z.read(label(name,r)+'/'+f)
                files,params=inputs(name,r)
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
                np.testing.assert_allclose(p[0],priorT,atol=1e-7,rtol=1e-8)
                eerr=max(abs(priorE[1:4]-e[0,1:4]))
                assert eerr<1e-5 and max(abs(e[0,4:6]))<1e-9
                checks.append(dict(parent=s,mode=m,rep=r,hotseed=params['hotseed'],coldseed=params['coldseed'],
                    seconds=rec['seconds'],position_error_A=poserr,velocity_error_A_fs=velerr,energy_error_kcal_mol=eerr,
                    force_relative_error=err,force_frames=len(snaps),masks=len(p),overlap=int(p[:,11].sum()),
                    start_sha256=rec['inputs']['start.restart'],end_sha256=rec['end']))
                data[(s,r),m]=(f,e,p,L)
    assert len(ends)==24 and len(streams)==48
    save('checks',checks)
    return data
def ratio(x,y):
    return 100*(y/x-1) if x and y!='' else ''
def estimate(data,group,m,a,b):
    v=analyze(data,group,m,a,b)
    v.pop('seed')
    v.update(start_ps=1000+a,stop_ps=1000+b)
    return v
def assess(x,y,z):
    valid=all(v['heat_aJ']>0 and v['gap_local']>0 for v in (x,y,z))
    change=abs(y['G_local']-x['G_local'])*100/abs(z['G_local']) if all(v['G_local'] for v in (x,y,z)) else ''
    drift=max(abs(y[k]-x[k]) for k in ['sheet_K','whole_K','local_K','sink_K'])
    flags=[]
    if not valid:flags.append('sign')
    if z['stored_pct']=='' or abs(z['stored_pct'])>10:flags.append('storage')
    if z['heat_aJ']==0 or max(abs(z[k]) for k in ['hot_error_pct','cold_error_pct'])>5:flags.append('energy')
    if change=='' or change>10:flags.append('halves')
    if drift>2:flags.append('temperature')
    z.update(half_change_pct=change,max_drift_K=drift,flags='+'.join(flags) or 'pass')
def component(x):
    if '' in np.asarray(x,dtype=object):
        return dict.fromkeys(['mean','W','B','state_variance','within_sd','state_sd','within_cv_pct','state_cv_pct'],'')
    x=np.asarray(x,float)
    W=np.var(x,axis=1,ddof=1).mean()
    B=np.var(x.mean(axis=1),ddof=1)
    V=B-W/4
    return dict(mean=x.mean(),W=W,B=B,state_variance=V,within_sd=W**.5,state_sd=max(V,0)**.5,
        within_cv_pct=100*W**.5/abs(x.mean()) if x.mean() else '',
        state_cv_pct=100*max(V,0)**.5/abs(x.mean()) if x.mean() else '')
def summarize(data):
    rows={};pools={};pairs=[];combos=[];var=[]
    for s in parents+['pooled']:
        group=list(product(parents if s=='pooled' else [s],reps))
        for m in modes:
            for r in (list(reps)+['all'] if s!='pooled' else ['all']):
                g=group if r=='all' else [(s,r)]
                selected=rows if r!='all' else pools
                for a,b in intervals:
                    v=estimate(data,g,m,a,b)
                    selected[s,m,r,a,b]=dict(parent=s,rep=r,**v,half_change_pct='',max_drift_K='',flags='')
                assess(selected[s,m,r,0,40],selected[s,m,r,40,80],selected[s,m,r,0,80])
        for a,b in intervals:
            u,v=[pools[s,m,'all',a,b] for m in modes]
            pairs.append(dict(parent=s,start_ps=1000+a,stop_ps=1000+b,**{k+'_pct':ratio(u[k],v[k]) for k in metrics}))
        if s!='pooled':
            for i,j in product(reps,repeat=2):
                u,v=rows[s,'near',i,0,80],rows[s,'far',j,0,80]
                combos.append(dict(parent=s,near_rep=i,far_rep=j,**{k+'_pct':ratio(u[k],v[k]) for k in metrics}))
    for a,b in intervals:
        for m in modes:
            for k in metrics:
                x=[[rows[s,m,r,a,b][k] for r in reps] for s in parents]
                var.append(dict(mode=m,start_ps=1000+a,stop_ps=1000+b,metric=k,**component(x)))
    for name,table in [('windows',list(rows.values())),('pools',list(pools.values())),('contrast',pairs),('choices',combos),('components',var)]:
        save(name,table)
    print('Individual passes',sum(v['flags']=='pass' for v in rows.values()))
    for v in pools.values():
        if v['n']==12:print(v['mode'],v['start_ps'],v['stop_ps'],*[round(v[k],3) for k in metrics])
    for v in var:
        if v['stop_ps']-v['start_ps']==80:print(v['mode'],v['metric'],*[round(v[k],3) if v[k]!='' else '-' for k in ['within_sd','state_variance','state_sd','within_cv_pct']])
if __name__=='__main__':summarize(read())
