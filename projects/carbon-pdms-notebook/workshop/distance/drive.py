"""Start matched spatial-cooling jobs from the time-averaged box sizes."""
from pack import *
from zipfile import ZIP_DEFLATED
import csv
modes=('fixed','thin','near','far')
def table(p):
    with p.open() as f:return list(csv.DictReader(f))
def thin(s,mode):
    return next(x for x in table(R/'scale/plane.csv') if int(x['seed'])==s and x['mode']==mode and float(x['stop_ps'])-float(x['start_ps'])==8)
def job(s,mode,root,nsteps):
    with ZipFile(R/'interface/raw_runs.zip') as z:
        inp={'pairs.in':z.read(f'{s}_1.0/pairs.in'),'BNC.tersoff':(here.parent/'interface/BNC.tersoff').read_bytes(),'in.transfer':(here/'in.transfer').read_bytes()}
    if mode in ('near','far'):
        path=root/f'pack_{s}'
        rec=json.loads((path/'done.json').read_text())
        data=(path/'end.restart').read_bytes()
        assert sha(data)==rec['end']
        a=np.loadtxt(path/'plane.dat')
        assert a.shape==(120,9)
        lx,ly,lz=a[40:,5:8].mean(axis=0)
        assert 45<lz<65,(s,lz)
    else:
        with ZipFile(R/'scale/planar.zip') as z:data=z.read(f"{s}_{int(mode=='thin')}/end.restart")
        t=thin(s,'fixed' if mode=='fixed' else 'free')
        d=float(t['effective_spacing_A'])
        lx,ly,lz=12*np.sqrt(3)*d,18*d,float(t['height_A'])
    hi=float(thin(s,'free')['height_A'])/2 if mode=='near' else lz/2
    inp['start.restart']=data
    return inp,dict(LX=float(lx),LY=float(ly),LZ=float(lz),low=hi-3.,high=hi+1.e-9,hotseed=200000+s,coldseed=400000+s,steps=nsteps)
def run(exe,root,key,nproc,nsteps=400000):
    s,mode=key
    inp,params=job(s,mode,root,nsteps)
    launch(root/(('test_' if nsteps!=400000 else '')+f'{mode}_{s}'),inp,exe,nproc,'in.transfer',params)
if __name__=='__main__':
    exe,root=map(lambda x:Path(x).resolve(),sys.argv[1:3])
    phase=sys.argv[3]
    if phase=='test':run(exe,root,(94603,'thin'),2,4000)
    else:
        assert phase in ('thin','thick')
        branches=modes[:2] if phase=='thin' else modes[2:]
        keys=[(s,m) for s in seeds for m in branches]
        with ThreadPoolExecutor(int(sys.argv[5])) as pool:list(pool.map(lambda k:run(exe,root,k,int(sys.argv[4])),keys))
