"""Independent recomputation of paired heat transfer and history contrasts."""
from pathlib import Path
import numpy as np
from zipfile import ZipFile
import io,csv,json,math
folder=Path(__file__).resolve().parents[2]/'results/crossover'
def rows(key):
    with (folder/(key+'.csv')).open() as f:return list(csv.DictReader(f))
def check(v,k,exact):
    if exact is None:assert v[k]=='', (k,v[k])
    else:assert math.isclose(float(v[k]),exact,rel_tol=2e-9,abs_tol=2e-8),(k,v[k],exact)
def main():
    runs=rows('checks')
    assert len(runs)==48 and len(set(v['start_sha256'] for v in runs))==6
    states={};samples={}
    for root in [folder.parent/'branches',folder]:
        with ZipFile(root/'observations.zip') as z:
            for v in runs:
                p,h,r,m=[v[k] for k in ('parent','history','rep','mode')]
                if (root==folder)!=(h!=m):continue
                key=f'{h}_{p}_r{r}/'
                params=json.loads(z.read(key+'done.json'))['params']
                f=np.loadtxt(io.BytesIO(z.read(key+'flux.dat')))
                e=np.loadtxt(io.BytesIO(z.read(key+'energy.dat')))
                t=np.load(io.BytesIO(z.read(key+'thermometry.npy')),allow_pickle=False)
                states.setdefault((p,h,r),[]).append((v['start_sha256'],params))
                # Independent unit path. Power in kcal/mol/ps to aJ per 0.1 ps.
                area=params['LX']*params['LY']*.02
                conv=4184e18/6.02214076e23
                q=f[:,3]*conv/10
                energy=np.diff(e[:,[1,2,4,5]],axis=0)*conv
                data=np.column_stack([q,energy,area*(t[1:,1]-t[1:,2]),area*(t[1:,1]-t[1:,3]),np.full(800,area)])
                samples[p,h,r,m]=data
    assert len(states)==24 and len(samples)==48
    for (digest,u),(other,v) in states.values():
        assert digest==other and {k for k in u if u[k]!=v[k]}=={'low','high'}
    metrics=['flux_GW_m2','G_local','gap_local','G_bath','sink_flux_GW_m2']
    def calc(p,h,r,m,start,stop,omit=None):
        segment=slice((int(start)-1000)*10,(int(stop)-1000)*10)
        items=[v[segment] for (s,j,i,b),v in samples.items() if s!=omit and p in ('pooled',s)
               and h in ('both',j) and r in ('all',i) and m==b]
        q,dc,dp,hot,cold,local,bath,area=map(math.fsum,np.vstack(items).T)
        return dict(n=len(items),heat_aJ=q,sink_aJ=cold,polymer_aJ=dp,carbon_aJ=dc,hot_aJ=hot,
            flux_GW_m2=q*1e4/area,sink_flux_GW_m2=cold*1e4/area,gap_local=local/area,gap_bath=bath/area,
            G_local=1e7*q/local if local>0 else None,G_bath=1e7*q/bath if bath>0 else None,
            stored_pct=100*dp/q,hot_error_pct=100*(hot-dc-q)/q,cold_error_pct=100*(cold+dp-q)/q)
    obs=rows('windows')+rows('pools')
    checked={};vals={}
    for v in obs:
        key=tuple(v[k] for k in ('parent','history','rep','mode','start_ps','stop_ps'))
        est=calc(*key)
        for k,x in est.items():check(v,k,x)
        assert (v['positive']=='True')==(est['heat_aJ']>0 and est['gap_local']>0)
        checked[key]=v;vals[key]=est
    assert len(checked)==len(obs)==504
    count=0
    for key,v in checked.items():
        a,b=map(int,key[-2:])
        if b-a==20:
            assert not v['flags']
            continue
        mid=str((a+b)//2)
        x=checked[(*key[:4],str(a),mid)]
        y=checked[(*key[:4],mid,str(b))]
        signs=all(t['positive']=='True' for t in [v,x,y])
        diff=max(abs(float(x[k])-float(y[k])) for k in ['sheet_K','whole_K','local_K','sink_K'])
        check(v,'max_drift_K',diff)
        delta=None
        if all(t['G_local'] and float(t['G_local']) for t in [v,x,y]):
            delta=100*abs((float(y['G_local'])-float(x['G_local']))/float(v['G_local']))
        check(v,'half_change_pct',delta)
        passed=signs and diff<=2 and delta<=10 and abs(float(v['stored_pct']))<=10 and max(abs(float(v[k])) for k in ['hot_error_pct','cold_error_pct'])<=5
        assert passed==(v['flags']=='pass')
        count+=1
    assert count==216
    def compare(row,a,b):
        for k in metrics:
            change=b[k]-a[k] if None not in (a[k],b[k]) else None
            check(row,k+'_change',change)
            check(row,k+'_pct',100*change/a[k] if a[k] and change is not None else None)
    pairs=rows('pairs')
    assert len(pairs)==168
    for v in pairs:
        compare(v,*[vals[v['parent'],v['history'],v['rep'],m,v['start_ps'],v['stop_ps']] for m in ('near','far')])
    for v in rows('omit'):
        compare(v,*[calc('pooled','both','all',m,1000,1080,v['omitted']) for m in ('near','far')])
    eff=rows('effects')
    assert len(eff)==140
    for v in eff:
        def y(h,m):return vals[v['parent'],h,'all',m,v['start_ps'],v['stop_ps']][v['metric']]
        A,B,C,D=[y(h,m) for h in ['near','far'] for m in ['near','far']]
        n=y('both','near');f=y('both','far')
        for k,val in dict(NN=A,NF=B,FN=C,FF=D,near=n,far=f,current=f-n,near_start=B-A,far_start=D-C,
            history_near=C-A,history_far=D-B,interaction=D-B-C+A,old=D-A,current_pct=100*(f-n)/n,
            near_start_pct=100*(B-A)/A,far_start_pct=100*(D-C)/C,old_pct=100*(D-A)/A).items():
            check(v,k,val)
        if v['metric'] in ['flux_GW_m2','sink_flux_GW_m2','gap_local']:
            check(v,'current',((B-A)+(D-C))/2)
            check(v,'old',(f-n)+(C-A+D-B)/2)
    print('Verified 24 pairs, 504 interval records, 216 stability classifications, 168 pair contrasts and 140 crossed effects.')
if __name__=='__main__':main()
