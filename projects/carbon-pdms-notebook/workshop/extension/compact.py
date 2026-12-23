"""Check and compact the 0.1 ps atomic records, keeping thermal and collective energies."""
from extend import *
from archive import frames,check
from zipfile import ZIP_DEFLATED
import io,numpy as np
KB=.00198720426
MVV=1/.0004184  # real units, kinetic energy in kcal/mol from amu and angstrom/fs
def compress(d,params,limit=None):
    e=np.loadtxt(d/'energy.dat')
    rows=[]
    for i,(t,L,x) in enumerate(frames(d/'contact.dump',9)):
        assert t==e[0,0]+400*i==e[i,0] and len(x)==3330
        np.testing.assert_allclose(L,[params[v] for v in ['LX','LY','LZ']],rtol=1.e-11)
        a=x[:,1]==46
        z=(x[:,2]-e[i,-1]+L[2]/2)%L[2]-L[2]/2
        r=abs(z)
        assert a.sum()==288 and max(r[a])<4 and abs(z[a].mean())<1e-6
        sink=x[:,4]>0
        expected=(~a)&(r>=params['low'])&(r<=params['high'])
        assert np.array_equal(expected,sink),(d.name,t,'mask',r[expected!=sink])
        near=(~a)&(r<5)
        assert sink.any() and near.sum()>1 and not (near&sink).any()
        temp=x[:,3]/(1.5*KB)
        mass=x[:,5];v=x[:,6:9]
        assert max(abs(x[:,3]-.5*MVV*mass*(v*v).sum(axis=1)))<1.e-9
        def motion(mask):
            m=mass[mask];speed=v[mask]
            momentum=m@speed
            drift=MVV*(momentum@momentum)/(3*KB*m.sum())
            residual=(temp[mask].sum()-drift)/(mask.sum()-1)
            return [drift,residual]
        # 12 base columns from distance/archive.py, then the collective temperature
        # sums and the translation-corrected temperatures of sheet and contact region.
        rows.append([t,temp[a].mean(),temp[near].mean(),temp[sink].mean(),temp[~a].mean(),
            near.sum(),sink.sum(),min(r[sink]),r[sink].mean(),max(r[sink]),z[a].std(),sum(near&sink),
            *motion(a),*motion(near)])
        if limit and i+1>=limit:break
    result=np.array(rows)
    assert len(rows)==(limit or 2601)
    return result

def archive(root):
    temp=dest/'continuations.tmp'
    with ZipFile(temp,'w',ZIP_DEFLATED) as z:
        for name in names:
            d=root/name
            meta=check(d)
            files,p=prepare(name)
            assert meta['inputs']=={k:sha(v) for k,v in files.items()} and meta['params']==p
            for fname in ['done.json','end.restart','log.lammps','forces.dump','energy.dat','flux.dat']:
                z.write(d/fname,name+'/'+fname)
            buf=io.BytesIO()
            np.save(buf,compress(d,p),allow_pickle=False)
            z.writestr(name+'/thermometry.npy',buf.getvalue())
            print('Compacted',name,flush=True)
    temp.replace(dest/'continuations.zip')
if __name__=='__main__':archive(Path(sys.argv[1]))
