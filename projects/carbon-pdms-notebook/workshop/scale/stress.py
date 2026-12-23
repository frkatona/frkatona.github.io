"""Recompute pressure contributions from the two Study 5 boundary snapshots.
python stress.py LMP [local run folder] or python stress.py for archived analysis.
"""
from pathlib import Path
import csv,tempfile,sys,subprocess,os
from zipfile import ZipFile,ZIP_DEFLATED
from cure import save,OUT
def run():
    with (OUT.parent/'interface/cells.csv').open() as f:cells=list(csv.DictReader(f))
    source=Path(sys.argv[2]) if len(sys.argv)>2 else None
    engine=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else None
    here=Path(__file__).parent.resolve()
    arc=OUT/'stress.zip'
    candidate=OUT/'stress.candidate.zip'
    result=[]
    with ZipFile(OUT.parent/'interface/raw_runs.zip') as inputs, ZipFile(arc) if not source else ZipFile(candidate,'w',ZIP_DEFLATED) as z, tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        (d/'BNC.tersoff').write_bytes((here.parent/'interface/BNC.tersoff').read_bytes())
        for c in cells:
            key=c['seed']+'_'+c['scale']
            if source:
                assert inputs.read(key+'/release.dat')==(source/key/'release.dat').read_bytes()
                assert (d/'BNC.tersoff').read_bytes()==(source/key/'BNC.tersoff').read_bytes()
            (d/'pairs.in').write_bytes(inputs.read(key+'/pairs.in'))
            for state in ('packed','final'):
                path=key+'/'+state
                if engine:
                    data=(source/(path+'.restart')).read_bytes() if source else z.read(path+'.restart')
                    (d/(state+'.restart')).write_bytes(data)
                    r=subprocess.run([str(engine),'-var','scale',c['scale'],'-var','state',state,'-in',str(here/'in.stress')],cwd=d,env=dict(os.environ,OMP_NUM_THREADS='1'),stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
                    if r.returncode:raise ValueError(r.stdout[-600:])
                    if source:
                        z.writestr(path+'.restart',data)
                        z.writestr(path+'.log',r.stdout)
                def parse(raw):
                    lines=raw.decode(errors='replace').splitlines()
                    idx=next(i for i,l in enumerate(lines) if 'v_sxy' in l and 'Pxx' in l)
                    return list(map(float,lines[idx+1].split()))
                values=parse(r.stdout if source else z.read(path+'.log'))
                if engine and not source:assert max(abs(a-b) for a,b in zip(values,parse(r.stdout)))<1.e-4
                step,x,y,zz,s,p,sz,pz,L=values
                err=max(abs(x*.5+y*.5-s-p),abs(zz-sz-pz))
                assert err<1.,err
                result.append(dict(seed=c['seed'],scale=c['scale'],state=state,
                    lateral_atm=(x+y)/2,sheet_contribution_atm=s,PDMS_contribution_atm=p,
                    normal_atm=zz,sheet_normal_atm=sz,PDMS_normal_atm=pz,height_A=L,
                    closure_atm=err,late_pack_lateral_mean_atm=float(c['late_lateral_pressure_atm'])))
    if source:candidate.replace(arc)
    save('stress.csv',result)
    print(len(result),'states, largest discrepancy in atm',max(x['closure_atm'] for x in result))
if __name__=='__main__':run()
