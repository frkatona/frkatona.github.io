"""Assemble six independent input stacks from archived coordinates (three original + three donor)."""
from pathlib import Path
import os,sys,json,hashlib,subprocess,time
from zipfile import ZipFile
from concurrent.futures import ThreadPoolExecutor
import numpy as np
here=Path(__file__).resolve().parent
R=here.parents[1]/'results'
out=R/'distance'
seeds={94603:87413,39317:71293,50021:62417}
def sha(x):return hashlib.sha256(x).hexdigest()
def assemble(z,s):
    def cell(seed):return z.read(f'{seed}_1.0/cell.data').decode().splitlines()
    a,b=cell(s),cell(seeds[s])
    begin=a.index('Atoms')
    assert a[15:begin]==b[15:begin]
    def atoms(text):return [x.split() for x in text[begin+2:begin+2+1809]]
    x,y=atoms(a),atoms(b)
    assert x[1521:]==y[1521:]
    top=lambda row:float(row[-1])
    dz=max(map(top,x[:507]))+3.5-min(map(top,y[:1521]))
    lift=max(map(top,y[:1521]))+dz+3.5-min(map(top,x[507:1521]))
    head=a[:begin+1]+['']
    ix=next(i for i,h in enumerate(head) if 'zlo zhi' in h)
    head[ix]=f'0 {float(head[ix].split()[1])+lift:.12f} zlo zhi'
    for i,line in enumerate(head):
        if line.endswith(' atoms'):head[i]='3330 atoms'
        elif line.endswith((' bonds',' angles',' dihedrals',' impropers')):head[i]=str(int(line.split()[0])*2)+' '+line.split()[1]
    for block,offset,mol,shift in [(x[:507],0,0,0),(x[507:1521],0,0,lift),(y[:1521],1521,3,dz),(x[1521:],1521,3,0)]:
        for r in block:
            head.append(' '.join([str(int(r[0])+offset),str(int(r[1])+mol),*r[2:-1],f'{top(r)+shift:.10f}']))
    for section in ['Bonds','Angles','Dihedrals','Impropers']:
        head+=['',section,''];idx=0
        for data,off in [(a,0),(b,1521)]:
            for line in data[data.index(section)+2:]:
                if not line.strip():break
                c=line.split();idx+=1
                assert max(map(int,c[2:]))<=1521
                head.append(' '.join([str(idx),c[1],*[str(int(i)+off) for i in c[2:]]]))
        assert f'{idx} {section.lower()}' in head
    return ('\n'.join(head)+'\n').encode()
def launch(d,inputs,exe,nproc,infile,params):
    d.mkdir(exist_ok=True,parents=True)
    sig={k:sha(v) for k,v in inputs.items()}
    marker=d/'done.json'
    if marker.exists():
        prev=json.loads(marker.read_text())
        assert prev['inputs']==sig and prev['params']==params and prev['nproc']==nproc
        assert prev['end']==sha((d/'end.restart').read_bytes())
        return
    for k,v in inputs.items():(d/k).write_bytes(v)
    cmd=['mpiexec','-n',str(nproc),str(exe),'-in',infile,'-log','log.lammps']
    for k,v in params.items():cmd+=['-var',k,str(v)]
    print('Start',d.name,time.strftime('%X'),flush=True)
    t=time.monotonic()
    with (d/'screen.log').open('w') as f:
        p=subprocess.run(cmd,cwd=d,env=dict(os.environ,OMP_NUM_THREADS='1'),stdout=f,stderr=subprocess.STDOUT)
    log=(d/'screen.log').read_text(errors='replace')
    if p.returncode or 'Total wall time:' not in log:raise RuntimeError(d.name+log[-1000:])
    record=dict(inputs=sig,params=params,nproc=nproc,seconds=time.monotonic()-t,end=sha((d/'end.restart').read_bytes()))
    marker.write_text(json.dumps(record,indent=2))
    print('Finished',d.name,round(record['seconds'],2),flush=True)
def inputs(s):
    with ZipFile(R/'interface/raw_runs.zip') as z:
        return {'cell.data':assemble(z,s),'pairs.in':z.read(f'{s}_1.0/pairs.in'),'BNC.tersoff':(here.parent/'interface/BNC.tersoff').read_bytes(),'in.pack':(here/'in.pack').read_bytes()}
if __name__=='__main__':
    exe,root=map(lambda x:Path(x).resolve(),sys.argv[1:3])
    def run(s):launch(root/f'pack_{s}',inputs(s),exe,6,'in.pack',dict(seed=s,scale='1.0'))
    with ThreadPoolExecutor(3) as pool:list(pool.map(run,seeds))
