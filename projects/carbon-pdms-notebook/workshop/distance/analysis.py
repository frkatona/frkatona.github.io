"""Rebuild all Study 18 tables using the archived positions, energy series and temperature bins."""
import tempfile
from archive import *
import importlib.util
# The independent pair calculation implements the same Study 16 cross potential.
sys.path.insert(0,str(here.parent/'matched'))
from extract import direct
J=4184./6.02214076e23
def save(name,data):
    with (out/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
def readall():
    records={};checks=[];dims=[]
    with ZipFile(out/'observations.zip') as z,tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        for s in seeds:
            packdir=root/f'pack_{s}'
            packdir.mkdir()
            for name in ('done.json','end.restart','plane.dat','log.lammps'):
                (packdir/name).write_bytes(z.read(packdir.name+'/'+name))
            meta=json.loads((packdir/'done.json').read_text())
            assert meta['inputs']=={k:sha(v) for k,v in inputs(s).items()}
            assert 'Total wall time:' in (packdir/'log.lammps').read_text()
            assert meta['end']==sha((packdir/'end.restart').read_bytes())
            a=np.loadtxt(packdir/'plane.dat')
            assert np.array_equal(a[:,0],np.arange(400,48001,400)) and np.max(abs(a[:,1]-a[:,2]-a[:,3]))<1.e-4
            for k in ('fixed','thin','thick'):
                for l,h in ((4,8),(8,12),(4,12)):
                    if k=='thick':
                        _,pressure,sheet,poly,pz,lx,ly,lz,T=a[10*l:10*h].mean(axis=0)
                    else:
                        sel='free' if k=='thin' else 'fixed'
                        v=next(r for r in table(R/'scale/plane.csv') if int(r['seed'])==s and r['mode']==sel and float(r['start_ps'])==l and float(r['stop_ps'])==h)
                        pressure,sheet,poly,pz,lz,T,bond=[float(v[i]) for i in ('pressure_atm','carbon_atm','polymer_atm','normal_atm','height_A','mean_T_K','effective_spacing_A')]
                        lx,ly=bond*12*np.sqrt(3),bond*18
                    dims.append(dict(seed=s,mode=k,start_ps=l,stop_ps=h,lx_A=lx,ly_A=ly,period_A=lz,face_A2=lx*ly,spacing_A=lx/(12*np.sqrt(3)),
                        lateral_atm=pressure,carbon_atm=sheet,PDMS_atm=poly,normal_atm=pz,mean_K=T))
            for m in modes:
                name=f'{m}_{s}/'
                def raw(fn):return z.read(name+fn)
                rec=json.loads(raw('done.json'));log=raw('log.lammps').decode(errors='replace')
                inp,params=job(s,m,root,400000)
                assert rec['params']==params and rec['inputs']=={k:sha(v) for k,v in inp.items()}
                assert rec['end']==sha(raw('end.restart')) and 'Total wall time:' in log and 'ERROR' not in log
                assert f"fix hot sheet la"+"ngevin 350 350 100 "+str(200000+s)+" tally yes" in log
                assert 'fix sink bath langevin 300 300 100 '+str(400000+s)+' tally yes' in log
                assert 'group bath dynamic polymer var zone every 8' in log
                (root/'pairs.in').write_bytes(inp['pairs.in'])
                (root/'forces.dump').write_bytes(raw('forces.dump'))
                snaps=list(frames(root/'forces.dump',11))
                assert [u[0] for u in snaps]==[0,400000]
                assert len(snaps[0][2])==(3330 if m in ('near','far') else 1809)
                L=snaps[0][1]
                assert np.allclose(L,[params[k] for k in ('LX','LY','LZ')],rtol=1.e-10)
                err=max(direct(root,x,length) for t,length,x in snaps)
                assert err<1.e-6
                f=np.loadtxt(io.BytesIO(raw('flux.dat')))
                e=np.loadtxt(io.BytesIO(raw('energy.dat')))
                p=np.load(io.BytesIO(raw('profile.npy')),allow_pickle=False)
                assert f.shape==(1000,5) and e.shape==(1001,9) and p.shape==(1001,268)
                assert np.array_equal(e[:,0],np.arange(0,400001,400)) and np.array_equal(e[1:,0],f[:,0]) and np.array_equal(e[:,0],p[:,0])
                assert all(np.isfinite(x).all() for x in (f,e,p))
                assert min(f[:,4])>0 and np.max(abs(e[:,1]+e[:,2]-e[:,3]))<1.e-4
                assert np.max(abs(p[:,11]))==0 and p[:,7].min()>=params['low']-1.e-7 and p[:,9].max()<=params['high']+1.e-7
                pop=p[:,12:140].reshape(-1,2,64).sum(axis=1)
                therm=p[:,140:].reshape(-1,2,64).sum(axis=1)
                assert np.all(pop.sum(axis=1)==len(snaps[0][2])-288)
                np.testing.assert_allclose(therm.sum(axis=1)/pop.sum(axis=1),p[:,4])
                np.testing.assert_allclose(therm[:,:10].sum(axis=1)/p[:,5],p[:,2])
                assert np.array_equal(pop[:,:10].sum(axis=1),p[:,5])
                signature=sha(snaps[0][2][:,:8].tobytes())
                if m=='far':
                    assert signature==checks[-1]['state_sha256']
                    assert rec['inputs']['start.restart']==checks[-1]['start_sha256']
                    np.testing.assert_allclose(e[0,1:4],records[s,'near'][1][0,1:4],atol=1e-6)
                checks.append(dict(seed=s,mode=m,seconds=rec['seconds'],ranks=rec['nproc'],start_sha256=rec['inputs']['start.restart'],state_sha256=signature,
                    force_relative_error=err,zone_low=params['low'],zone_high=params['high'],closest_A=p[:,7].min(),farthest_A=p[:,9].max(),overlaps=int(p[:,11].sum())))
                records[s,m]=(f,e,p,L)
    save('checks.csv',checks);save('conditioning.csv',dims)
    return records

def analyze(records,group,m,start,stop):
    a,b=10*start,10*stop
    ns=len(group);t=(stop-start)*1e-12
    q=hot=cold=carbon=poly=area=0.
    gaps=np.zeros(5)
    values=np.zeros(13)
    for s in group:
        f,e,p,L=records[s,m]
        f=f[a:b];p=p[a+1:b+1]
        A=2*L[0]*L[1]*1.e-20
        area+=A
        q+=f[:,3].sum()*.1*J
        _,ch,cp,_,h,c,*_=e[b]-e[a]
        hot+=h*J;cold+=c*J;carbon+=ch*J;poly+=cp*J
        # Phase uses 2 fs cadence, COM removed. All local and bath choices use the raw kinetic samples.
        gaps+=A*np.array([(p[:,1]-p[:,2]).mean(),(f[:,1]-f[:,2]).mean(),(p[:,1]-p[:,3]).mean(),
                            (p[:,1]-p[:,4]).mean(),(p[:,2]-p[:,3]).mean()])
        values+=np.array([f[:,1].mean(),f[:,2].mean(),p[:,1].mean(),p[:,2].mean(),p[:,3].mean(),
                          p[:,8].mean(),p[:,6].mean(),p[:,5].mean(),p[:,10].mean(),e[a+1:b+1,6].mean(),
                          e[a+1:b+1,7].mean(),L[2],p[:,5].mean()*1.e-18/A])
    vals=dict(zip(('sheet_K','whole_K','raw_sheet_K','local_K','sink_K','mean_sink_A','sink_atoms','local_atoms','sheet_rms_A','pxy_atm','pz_atm','period_A','contacts_nm2'),values/ns))
    for tag,delta in zip(('local','phase','bath','raw_phase','path'),gaps):
        vals['gap_'+tag]=delta/area
        vals['G_'+tag]=q/(delta*t*1.e6) if delta>0 else ''
    return dict(seed=group[0] if ns==1 else 'pooled',mode=m,start_ps=start,stop_ps=stop,n=ns,both_faces_nm2=area/ns*1e18,
        flux_GW_m2=q/(area*t*1e9),heat_aJ=q*1e18,hot_aJ=hot*1e18,sink_aJ=cold*1e18,carbon_aJ=carbon*1e18,polymer_aJ=poly*1e18,
        stored_pct=100*poly/q if q else '',hot_error_pct=100*(hot-carbon-q)/q if q else '',cold_error_pct=100*(cold+poly-q)/q if q else '',
        first_law_aJ=1.e18*(hot-cold-carbon-poly),**vals)
def main():
    records=readall()
    windows=[];summary=[];pairs=[];profile=[];tracks=[]
    for group in [[s] for s in seeds]+[list(seeds)]:
        agg={}
        for m in modes:
            init,early,late,allrun=[analyze(records,group,m,*t) for t in ((0,20),(20,60),(60,100),(20,100))]
            windows.extend([init,early,late,allrun])
            half=100*abs(late['G_local']-early['G_local'])/abs(allrun['G_local'])
            drift=max(abs(late[k]-early[k]) for k in ('sheet_K','whole_K','local_K','sink_K'))
            flags=[]
            if abs(allrun['stored_pct'])>10:flags.append('storage')
            if max(abs(allrun[k]) for k in ('hot_error_pct','cold_error_pct'))>5:flags.append('energy')
            if half>10:flags.append('halves')
            if drift>2:flags.append('temperature')
            agg[m]=dict(allrun,early_G=early['G_local'],late_G=late['G_local'],half_change_pct=half,max_drift_K=drift,flags='+'.join(flags) or 'pass')
            summary.append(agg[m])
            p=np.vstack([records[s,m][2][201:] for s in group])
            for side,idx in [('both',[0,1]),('plus',[0]),('minus',[1])]:
                pop=p[:,12:140].reshape(-1,2,64)[:,idx].sum(axis=(0,1))
                th=p[:,140:].reshape(-1,2,64)[:,idx].sum(axis=(0,1))
                for i,num in enumerate(pop):
                    if num:profile.append(dict(seed=allrun['seed'],mode=m,side=side,distance_A=.5*i+.25,atoms_per_frame=num/len(p),T_K=th[i]/num))
            for i in range(0,100,5):
                tracks.append(analyze(records,group,m,i,i+5))
        for left,right in [('fixed','thin'),('thin','near'),('near','far'),('thin','far')]:
            x,y=agg[left],agg[right]
            k=dict(seed=x['seed'],before=left,after=right)
            for tag in ('G_local','G_phase','G_bath','G_raw_phase','flux_GW_m2','gap_local','gap_phase','gap_bath','mean_sink_A','early_G','late_G'):
                k[tag+'_change']=y[tag]-x[tag]
                k[tag+'_pct']=100*(y[tag]/x[tag]-1)
            pairs.append(k)
    for fname,rows in [('windows',windows),('summary',summary),('contrasts',pairs),('profile',profile),('intervals',tracks)]:save(fname+'.csv',rows)
    for r in summary:print(r['seed'],r['mode'],*(round(r[k],2) for k in ('G_local','G_phase','G_bath','stored_pct','half_change_pct','max_drift_K')),r['flags'])
    print('Near to far (%)',[(r['seed'],round(r['G_local_pct'],2)) for r in pairs if r['before']=='near'])
if __name__=='__main__':main()
