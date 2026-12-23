"""Archive production inputs and compact temperature records. Inputs are on-disk runs."""
from drive import *
import re,io
from itertools import islice
def frames(path,col):
    with path.open() as stream:
        while stream.readline():
            t=int(next(stream))
            next(stream);n=int(next(stream));next(stream)
            bounds=np.loadtxt(list(islice(stream,3)))
            L=bounds[:,1]-bounds[:,0]
            next(stream)
            x=np.fromstring(' '.join(islice(stream,n)),sep=' ').reshape(n,col)
            assert np.array_equal(x[:,0],np.arange(1,n+1))
            yield t,L,x
def compress(d):
    """Summarize raw samples, including every sink membership and two-sided temperature sums."""
    rec=json.loads((d/'done.json').read_text())
    p=rec['params'];e=np.loadtxt(d/'energy.dat')
    data=[]
    for i,(t,L,x) in enumerate(frames(d/'contact.dump',5)):
        assert t==400*i==e[i,0] and np.allclose(L,[p['LX'],p['LY'],p['LZ']],rtol=1.e-10)
        a=x[:,1]==46
        assert a.sum()==288 and len(x) in (1809,3330)
        hz=L[2]
        z=(x[:,2]-e[i,-1]+hz/2)%hz-hz/2
        r=abs(z)
        assert max(r[a])<4 and abs(z[a].mean())<1.e-6
        sink=x[:,4]>0
        expected=(~a)&(r>=p['low'])&(r<=p['high'])
        assert np.array_equal(expected,sink),(t,'sink mismatch',r[sink!=expected])
        near=(~a)&(r<5)
        assert sink.any() and near.any() and not (sink&near).any()
        temp=x[:,3]/(1.5*.00198720426)
        # Counts, sums for each distance bin and face. Half-angstrom resolution.
        bins=np.floor(r[~a]*2).astype(int)+64*(z[~a]<0).astype(int)
        assert max(r[~a])<32
        counts=np.bincount(bins,minlength=128)
        thermal=np.bincount(bins,weights=temp[~a],minlength=128)
        data.append([t,temp[a].mean(),temp[near].mean(),temp[sink].mean(),temp[~a].mean(),near.sum(),sink.sum(),
            min(r[sink]),r[sink].mean(),max(r[sink]),z[a].std(),sum(near&sink),*counts,*thermal])
    a=np.array(data)
    assert len(a)==1+p['steps']//400
    return a
def check(d):
    rec=json.loads((d/'done.json').read_text())
    assert sha((d/'end.restart').read_bytes())==rec['end']
    for name,h in rec['inputs'].items():assert sha((d/name).read_bytes())==h
    log=(d/'log.lammps').read_text()
    assert 'Total wall time:' in log and 'ERROR' not in log
    return rec
def archive(thinroot,thickroot):
    tmp=out/'observations.tmp'
    with ZipFile(tmp,'w',ZIP_DEFLATED) as z:
        for s in seeds:
            d=thickroot/f'pack_{s}'
            rec=check(d)
            assert {k:sha(v) for k,v in inputs(s).items()}==rec['inputs']
            for name in ('done.json','log.lammps','plane.dat','end.restart'):
                z.write(d/name,d.name+'/'+name)
            for m in modes:
                root=thinroot if m in modes[:2] else thickroot
                d=root/f'{m}_{s}'
                rec=check(d)
                inp,p=job(s,m,root,400000)
                assert rec['params']==p and {k:sha(v) for k,v in inp.items()}==rec['inputs']
                for name in ('done.json','log.lammps','forces.dump','energy.dat','flux.dat','end.restart'):
                    z.write(d/name,d.name+'/'+name)
                buf=io.BytesIO()
                np.save(buf,compress(d),allow_pickle=False)
                z.writestr(d.name+'/profile.npy',buf.getvalue())
                print('Archived',d.name,flush=True)
    tmp.replace(out/'observations.zip')
if __name__=='__main__':archive(*map(Path,sys.argv[1:3]))
