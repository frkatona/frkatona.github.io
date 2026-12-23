"""Rebuild the four finite-difference checks from the archived new Psi4 and MACE observations."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import sys,hashlib,json,csv,re
import numpy as np
from cure import save,OUT
def read(path):
    with path.open() as f:return list(csv.DictReader(f))
params={'C':(3.851,.105),'H':(2.886,.044),'O':(3.5,.060),'Si':(4.295,.402)}
def terms(g,n,arithmetic=False):
    a=[x.split() for x in g.decode().splitlines()[1:] if len(x.split())==4]
    assert len(a)==n+27
    xyz=np.array([x[1:] for x in a],float)
    d,b=np.array([params[x[0]] for x in a]).T
    r=np.linalg.norm(xyz[:n,None]-xyz[None,n:],axis=-1)
    d0=(d[:n,None]+d[None,n:])/2 if arithmetic else np.sqrt(d[:n,None]*d[None,n:])
    e=np.sqrt(b[:n,None]*b[None,n:])*4.184
    y=(d0/r)**6
    return np.array([(e*y*y).sum(),(-2*e*y).sum()])
def collect(root):
    with ZipFile(OUT/'psi4.zip','w',ZIP_DEFLATED) as z:
        dirs=sorted(root.glob('*_*_*_*'));assert len(dirs)==10
        for d in dirs:
            for name in ('AB.geom','A.geom','B.geom','result.json','scf.out'):
                z.write(d/name,d.name+'/'+name)
def run():
    old=read(OUT.parent/'validation/predictions.csv')
    fit=[x for x in old if x['split']=='fit']
    X=np.array([[r['X12'],r['X6']] for r in fit],float)
    coef=np.linalg.lstsq(X,[float(r['DFT']) for r in fit],rcond=None)[0]
    assert len(fit)==6 and np.allclose(X@coef,[float(r['prediction']) for r in fit])
    M=read(OUT/'mace_predictions.csv')
    assert len(M)==8
    energy=[];rows=[];basis=[]
    with ZipFile(OUT/'psi4.zip') as z:
        for path in sorted(x for x in z.namelist() if x.endswith('result.json')):
            v=json.loads(z.read(path));name=path.split('/')[0]
            s=z.read(name+'/scf.out').decode(errors='ignore')
            y=[float(x) for x in re.findall(r'@DF-RKS Final Energy:\s*([-\d.]+)',s)]
            assert len(y)==3
            ref=(y[0]-y[1]-y[2])*2625.499639+v['D3BJ_kJ_mol']
            assert abs(ref-v['interaction_kJ_mol'])<1.e-4
            g=v['gap_A'];ring=v['ring'];inp=z.read(name+'/AB.geom')
            if v['tilt_deg']!=30:
                r=next(x for x in old if int(x['tilt_deg'])==v['tilt_deg'] and float(x['gap_A'])==g)
                basis.append(dict(tilt=v['tilt_deg'],gap_A=g,SVP=float(r['DFT']),TZVP=ref,change=ref-float(r['DFT']),LJ=float(r['prediction'])))
                continue
            n=12 if ring=='benzene' else 18
            m=next(x for x in M if x['ring']==ring and float(x['gap_A'])==g)
            assert hashlib.sha256(inp).hexdigest()==m['geometry_hash']
            assert abs(float(m['D3'])-v['D3BJ_kJ_mol'])<.002
            geom=terms(inp,n)
            energy.append(dict(ring=ring,gap_A=g,ref=ref,UFF=geom.sum(),arithmetic=terms(inp,n,True).sum(),
                                fit=geom@coef,MACE_D3=float(m['total']),analytic_MACE_D3=float(m['analytic_normal_force'])))
    assert len(energy)==8 and len(basis)==2
    models=['UFF','arithmetic','fit','MACE_D3']
    for ring in ('benzene','naphthalene'):
        for gap in (2.4,2.9):
            a,b=sorted([r for r in energy if r['ring']==ring and abs(r['gap_A']-gap)<.03],key=lambda r:r['gap_A'])
            assert np.isclose(b['gap_A']-a['gap_A'],.05)
            row=dict(ring=ring,center_A=gap)
            for k in ['ref']+models:row[k]=(a[k]-b[k])/.05
            row['MACE_analytic_average']=.5*(a['analytic_MACE_D3']+b['analytic_MACE_D3'])
            rows.append(row)
    score=[dict(model=k,MAE_normal_force=np.mean([abs(x[k]-x['ref']) for x in rows]),
          wrong_sign=sum(x[k]*x['ref']<0 for x in rows),
          MAE_energy=np.mean([abs(x[k]-x['ref']) for x in energy])) for k in models]
    save('forces.csv',rows);save('basis.csv',basis);save('force_scores.csv',score);save('new_energies.csv',energy)
    print(rows,score,basis)
if __name__=='__main__':
    if len(sys.argv)>1:collect(Path(sys.argv[1]))
    run()
