"""Study 21. Compact switched runs after checking every kinetic energy and group membership."""
from run_cross import jobs,label,inputs,sha,out,ZipFile,Path,sys
from compact import compress,check,np,io,ZIP_DEFLATED
from concurrent.futures import ProcessPoolExecutor
def extract(job):
    key=label(*job)
    base=Path(sys.argv[1])/key
    files,p=inputs(*job)
    rec=check(base)
    assert rec['params']==p and rec['nproc']==3 and rec['inputs']=={k:sha(v) for k,v in files.items()}
    buf=io.BytesIO()
    with (base/'contact.dump').open('rb') as stream:
        assert sum(1 for l in stream if l.startswith(b'ITEM: TIMESTEP'))==801
    np.save(buf,compress(base,p,801),allow_pickle=False)
    entries={k:(base/k).read_bytes() for k in ('done.json','end.restart','log.lammps','flux.dat','energy.dat','forces.dump')}
    entries['thermometry.npy']=buf.getvalue()
    return key,entries
def archive():
    out.mkdir(exist_ok=True)
    tmp=out/'observations.tmp'
    with ZipFile(tmp,'w',ZIP_DEFLATED) as z,ProcessPoolExecutor(5) as proc:
        for key,entries in proc.map(extract,jobs):
            for k,v in entries.items():z.writestr(key+'/'+k,v)
            print('Checked',key,flush=True)
    with ZipFile(tmp) as z:assert len(z.namelist())==168 and z.testzip() is None
    tmp.replace(out/'observations.zip')
if __name__=='__main__':archive()
