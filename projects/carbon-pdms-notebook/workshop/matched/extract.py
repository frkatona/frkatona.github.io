"""Extract matched raw runs to compact records and independent endpoint force checks."""
import argparse,csv,hashlib,json,re
from pathlib import Path
import numpy as np
from zipfile import ZipFile,ZIP_DEFLATED
from run import HERE,SEEDS,STEPS,sha

DEST=HERE.parents[1]/'results/matched'
KB=0.00198720426

def frames(path,ncol):
    with path.open() as f:
        while f.readline():
            step=int(next(f))
            next(f)
            n=int(next(f))
            next(f)
            length=np.array([np.diff(np.fromstring(next(f),sep=' '))[0] for j in range(3)])
            next(f)
            ar=np.fromstring(''.join(next(f) for j in range(n)),sep=' ').reshape(n,ncol)
            assert n==1809 and np.array_equal(ar[:,0],np.arange(1,n+1))
            yield step,length,ar

def direct(path,ar,L):
    """Rebuild only the LJ cross terms at 10 angstrom cutoff. All other terms are internal."""
    coeff={int(i):(float(e),float(s)) for i,e,s in
           re.findall(r'pair_coeff (\d+) 46 lj/cut \$\(v_scale\*([.\d]+)\) ([.\d]+)',(path/'pairs.in').read_text())}
    sheet=ar[:,1]==46
    d=ar[sheet,None,2:5]-ar[None,~sheet,2:5]
    d-=L*np.rint(d/L)
    d2=np.sum(d**2,axis=-1)
    eps,sig=np.array([coeff[int(i)] for i in ar[~sheet,1]]).T
    r6=(sig**2/d2)**3
    forces=(24*eps*(2*r6*r6-r6)/d2*(d2<100))[:,:,None]*d
    rebuilt=np.empty_like(ar[:,2:5])
    rebuilt[sheet]=forces.sum(axis=1)
    rebuilt[~sheet]=-forces.sum(axis=0)
    return float(np.linalg.norm(ar[:,-3:]-rebuilt)/np.linalg.norm(rebuilt))

def profile(length,ar,cold):
    carbon=ar[:,1]==46
    assert carbon.sum()==288
    z=ar[:,2]
    L=length[2]
    z0=np.angle(np.mean(np.exp(2j*np.pi*z[carbon]/L)))*L/(2*np.pi)
    r=abs((z-z0+.5*L)%L-.5*L)
    T=ar[:,3]/(1.5*KB)
    close=(~carbon)&(r<5)
    vals=[T[carbon].mean(),T[close].mean(),close.sum(),T[~carbon].mean()]
    for a,b in [(0,4),(4,5),(5,6),(6,8),(8,10),(10,12),(12,100)]:
        band=(~carbon)&(r>=a)&(r<b)
        vals.extend([band.sum(),T[band].sum()])
    # Group identity is fixed at the original Study 16 restart. During a release
    # these IDs trace motion only, because there is no active sink.
    vals.extend([T[cold].mean(),r[cold].mean(),(r[cold]>L/2-3).mean(),
                 close[cold].sum(),len(cold)])
    return vals

def process(path):
    rec=json.loads((path/'done.json').read_text())
    assert all(sha((path/n).read_bytes())==s for n,s in rec['sha256'].items())
    assert sha((path/'end.restart').read_bytes())==rec['end_sha256']
    flux=np.loadtxt(path/'flux.dat')
    led=np.loadtxt(path/'energy.dat')
    assert len(flux)==800 and np.array_equal(flux[:,0],led[1:,0])
    assert np.max(abs(led[:,1]+led[:,2]-led[:,3]))<1e-4
    if rec['branch']=='release':assert np.max(abs(led[:,4:]))==0
    force=list(frames(path/'forces.dump',11))
    assert [a[0] for a in force]==[0,STEPS]
    rec['area_A2']=np.prod(force[0][1][:2])
    rec['force_errors']=[direct(path,a,L) for step,L,a in force]
    assert max(rec['force_errors'])<.005,rec
    rec['state_hash']=sha(force[0][2][:,:8].tobytes())
    group=np.loadtxt(HERE/f"cold_{rec['cell']}.dump",skiprows=9)
    cold=group[:,0].astype(int)-1
    assert np.array_equal(force[0][2][cold,1],group[:,1])
    if rec['block']==0:
        L=force[0][1][2]
        assert np.max(abs((force[0][2][cold,4]-group[:,2]+L/2)%L-L/2))<1.e-4
    prof=[]
    for step,L,a in frames(path/'contact.dump',4):
        assert step==len(prof)*400
        prof.append(profile(L,a,cold))
    assert len(prof)==801
    rec['nprofile']=len(prof)
    return rec,flux,led,np.array(prof)

def main(root):
    DEST.mkdir(exist_ok=True,parents=True)
    cache=root/'extracted'
    cache.mkdir(exist_ok=True)
    state={}
    manifest={}
    previous={}
    for i in range(4):
        for cell in SEEDS:
            for branch in ['drive','release']:
                name=f'{cell}_{i}_{branch}'
                path=root/name
                if not (path/'done.json').is_file():continue
                key=sha((path/'done.json').read_bytes()+(HERE/'extract.py').read_bytes()+(HERE/f'cold_{cell}.dump').read_bytes())
                target=cache/(name+'.npz')
                if not target.exists() or str(np.load(target)['key'])!=key:
                    rec,flux,led,prof=process(path)
                    np.savez_compressed(target,key=key,meta=json.dumps(rec),flux=flux,ledger=led,profile=prof)
                with np.load(target) as ar:
                    d=json.loads(str(ar['meta']))
                if i==0:
                    with ZipFile(HERE/'starts.zip') as z:expected=sha(z.read(f'{cell}/start.restart'))
                else:expected=previous[cell,i-1]
                assert d['sha256']['start.restart']==expected
                if branch=='drive':
                    previous[cell,i]=d['end_sha256']
                    state[cell,i]=d['state_hash']
                else:assert state[cell,i]==d['state_hash']
                manifest[name]=d
                print(name,d['force_errors'],flush=True)
    if len(manifest)!=24:
        print(len(manifest),'of 24, holding publication until complete')
        return
    # Trim large per-atom histories to population and kinetic-energy sums. Preserve
    # direct instantaneous force checks, all inputs, raw energy tables and logs.
    with ZipFile(DEST/'runs.zip','w',ZIP_DEFLATED) as z:
        for name in manifest:
            for f in ('done.json','flux.dat','energy.dat','lammps.log','forces.dump'):
                z.write(root/name/f,name+'/'+f)
            if name.endswith('_drive'):z.write(root/name/'end.restart',name+'/end.restart')
            z.write(cache/(name+'.npz'),name+'/series.npz')
    (DEST/'manifest.json').write_text(json.dumps(manifest,indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('root',type=Path)
    main(parser.parse_args().root)
