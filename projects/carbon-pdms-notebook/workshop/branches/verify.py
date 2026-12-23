"""Check Study 20 with independent arithmetic on the archive and CSV files."""
from pathlib import Path
from zipfile import ZipFile
import io,csv,json,statistics,math
import numpy as np
out=Path(__file__).resolve().parents[2]/'results/branches'
def table(key):
    with (out/(key+'.csv')).open() as f:return list(csv.DictReader(f))
def check(row,k,x):
    if x is None:assert row[k]==''
    else:assert math.isclose(float(row[k]),x,abs_tol=1e-9,rel_tol=1e-10),(k,x,row[k])
def main():
    rows=table('windows')
    pools=table('pools')
    assert len(rows)==72 and len(pools)==24
    parents=sorted(set(r['parent'] for r in rows))
    assert len(parents)==3
    checks=table('checks')
    assert len(checks)==len(set(r['end_sha256'] for r in checks))==24
    assert len(set(r['start_sha256'] for r in checks))==6
    assert len(set(r[k] for k in ['hotseed','coldseed'] for r in checks))==48
    raw={}
    with ZipFile(out/'observations.zip') as z:
        for v in checks:
            name=v['mode']+'_'+v['parent']+'_r'+v['rep']+'/'
            par=json.loads(z.read(name+'done.json'))['params']
            area=2*par['LX']*par['LY']/100
            f=np.loadtxt(io.BytesIO(z.read(name+'flux.dat')))
            e=np.loadtxt(io.BytesIO(z.read(name+'energy.dat')))
            temp=np.load(io.BytesIO(z.read(name+'thermometry.npy')),allow_pickle=False)
            inc=np.diff(e[:,[1,2,4,5]],axis=0)
            raw[v['parent'],v['mode'],v['rep']]=np.column_stack([f[:,3]*.1,inc,
                area*(temp[1:,1]-temp[1:,2]),area*(temp[1:,1]-temp[1:,3]),np.full(len(f),area)])
    def members(row):
        return [v for (p,m,r),v in raw.items() if m==row['mode'] and row['parent'] in [p,'pooled'] and row['rep'] in [r,'all']]
    values={}
    for v in rows+pools:
        lo,hi=[(int(v[k])-1000)*10 for k in ['start_ps','stop_ps']]
        seq=members(v)
        assert len(seq)==int(v['n'])
        a=np.vstack([t[lo:hi] for t in seq])
        q,dc,dp,hot,cold,local,bath,area=map(math.fsum,a.T)
        heat=q*4184e18/6.02214076e23
        for k,x in [('heat_aJ',heat),('gap_local',local/area),('gap_bath',bath/area),
                    ('G_local',1e7*heat/local if local>0 else None),('G_bath',1e7*heat/bath if bath>0 else None),
                    ('flux_GW_m2',1e4*heat/area),('stored_pct',100*dp/q),
                    ('hot_error_pct',100*(hot-dc-q)/q),('cold_error_pct',100*(cold+dp-q)/q)]:
            check(v,k,x)
        values[v['parent'],v['mode'],v['rep'],v['start_ps'],v['stop_ps']]=v
    assert len(values)==96
    for v in rows+pools:
        if v['flags']=='':
            assert int(v['stop_ps'])-int(v['start_ps'])==40
            continue
        x,y=[values[v['parent'],v['mode'],v['rep'],a,b] for a,b in [('1000','1040'),('1040','1080')]]
        drift=max(abs(float(x[k])-float(y[k])) for k in ['sheet_K','whole_K','local_K','sink_K'])
        check(v,'max_drift_K',drift)
        if all(t['G_local'] and float(t['G_local']) for t in [x,y,v]):
            check(v,'half_change_pct',abs(float(x['G_local'])-float(y['G_local']))*100/abs(float(v['G_local'])))
        passed=(all(float(t['heat_aJ'])>0 and float(t['gap_local'])>0 for t in (x,y,v))
                and abs(float(v['stored_pct']))<=10 and abs(float(v['hot_error_pct']))<=5
                and abs(float(v['cold_error_pct']))<=5 and float(v['half_change_pct'])<=10 and drift<=2)
        assert passed==(v['flags']=='pass')
    comp=table('components')
    assert len(comp)==24
    for v in comp:
        groups=[[values[p,v['mode'],str(r),v['start_ps'],v['stop_ps']][v['metric']] for r in range(1,5)] for p in parents]
        if any('' in x for x in groups):
            assert v['state_variance']==''
            continue
        groups=[list(map(float,x)) for x in groups]
        means=[statistics.mean(x) for x in groups]
        ss=sum((x-m)**2 for g,m in zip(groups,means) for x in g)
        within=ss/9
        between=4*sum((m-statistics.mean(means))**2 for m in means)/2
        check(v,'W',within)
        check(v,'state_variance',(between-within)/4)
        check(v,'within_sd',math.sqrt(within))
        check(v,'state_sd',math.sqrt(max(0,(between-within)/4)))
    pairs=table('choices')+table('contrast')
    assert len(pairs)==60
    for v in pairs:
        n,f=[values[v['parent'],m,v.get(m+'_rep','all'),v.get('start_ps','1000'),v.get('stop_ps','1080')] for m in ['near','far']]
        for k in ['G_local','flux_GW_m2','gap_local','G_bath']:
            check(v,k+'_pct',100*(float(f[k])-float(n[k]))/float(n[k]) if f[k] and n[k] and float(n[k]) else None)
    # Additional leave-one-parent-out sensitivity analysis of local conductance.
    for omit in parents:
        estimates=[]
        for mode in ['near','far']:
            sample=np.vstack([v for (p,m,r),v in raw.items() if m==mode and p!=omit])
            estimates.append(1e7*4184e18/6.02214076e23*math.fsum(sample[:,0])/math.fsum(sample[:,5]))
        print('Omit',omit,'local G change (%)',round(100*(estimates[1]/estimates[0]-1),2))
    print('Verified 96 windows, 32 stability classifications, 24 variance decompositions and 60 contrasts.')
if __name__=='__main__':main()
