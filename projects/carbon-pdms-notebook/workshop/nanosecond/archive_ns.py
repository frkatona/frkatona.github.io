"""Retain only the portion of each LAMMPS job used in the continuation."""
from run_ns import *
from compact import check,compress,np,io,ZIP_DEFLATED
from concurrent.futures import ProcessPoolExecutor
from itertools import islice
import tempfile

def segment(d,a,b):
    """Archive the closed interval [a,b]. Flux rows cover (a,b]."""
    name=d.name
    n=(b-a)*10
    assert b<=1000 and a%20==b%20==0 and a<b
    if a==360:files,p=inputs(name)
    else:files,p=inputs(name,a,(d/'start.restart').read_bytes())
    for key,v in files.items():assert (d/key).read_bytes()==v
    if b==1000:
        rec=check(d)
        assert rec['params']==p and rec['inputs']=={k:sha(v) for k,v in files.items()}
        final=(d/'end.restart').read_bytes()
    else:
        final=(d/f'checkpoint.{4000*b}').read_bytes()
        rec=dict(inputs={k:sha(v) for k,v in files.items()},end=sha(final),params=p,nproc=3,
                 note='Interrupted job. Only the prefix through the indicated checkpoint is used.')
    rec.update(start_ps=a,stop_ps=b)
    data={'meta.json':json.dumps(rec,indent=2).encode(),'end.restart':final}
    for key,count in [('flux.dat',n+2),('energy.dat',n+3),('forces.dump',(3330+9)*(1+(b-a)//20))]:
        with (d/key).open('rb') as stream:data[key]=b''.join(islice(stream,count))
    log=(d/'log.lammps').read_bytes().splitlines(keepends=True)
    if b<1000:
        i=next(i for i,line in enumerate(log) if line.split()[:1]==[str(4000*b).encode()])
        log=log[:i+1]
    data['log.lammps']=b''.join(log)
    buf=io.BytesIO();np.save(buf,compress(d,p,n+1),allow_pickle=False)
    data['thermometry.npy']=buf.getvalue()
    return data

def save_segment(args):
    name,root,a,b,tmp=args
    data=segment(root/name,a,b)
    temp=tmp/(name+'_'+str(a)+'.zip')
    with ZipFile(temp,'w',ZIP_DEFLATED) as z:
        for key,value in data.items():z.writestr(name+'/'+str(a)+'/'+key,value)
    print('Checked',name,a,b,flush=True)
    return temp

def publish(stages):
    starts=sorted(stages)
    assert starts[0]==360 and starts[-1]<1000
    temp=out/'observations.tmp'
    with tempfile.TemporaryDirectory() as tmp, ProcessPoolExecutor(6) as pool:
        jobs=[(name,stages[a],a,b,Path(tmp)) for name in names for a,b in zip(starts,starts[1:]+[1000])]
        with ZipFile(temp,'w',ZIP_DEFLATED) as z:
            z.writestr('starts.json',json.dumps(starts))
            for file in pool.map(save_segment,jobs):
                with ZipFile(file) as source:
                    for key in source.namelist():z.writestr(key,source.read(key))
    temp.replace(out/'observations.zip')

if __name__=='__main__':
    publish({int(k):Path(v) for k,v in (s.split('=',1) for s in sys.argv[1:])})
