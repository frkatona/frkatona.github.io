"""Check the normal-force outlier at def2-TZVP."""
from forces import *
if len(sys.argv)>1:
    with ZipFile(OUT/'slope.zip','w',ZIP_DEFLATED) as z:
        for p in Path(sys.argv[1]).glob('*/*'):
            if p.name in ['AB.geom','A.geom','B.geom','result.json','scf.out']:
                z.write(p,p.parent.name+'/'+p.name)
ref=next(x for x in read(OUT/'forces.csv') if x['ring']=='naphthalene' and x['center_A']=='2.4')
values=[]
with ZipFile(OUT/'slope.zip') as z,ZipFile(OUT/'psi4.zip') as b:
    for g in ['2.375','2.425']:
        for fname in ['AB.geom','A.geom','B.geom']:
            assert z.read(g+'/'+fname)==b.read('naphthalene_30_'+g+'_svp/'+fname)
        scf=z.read(g+'/scf.out').decode(errors='ignore')
        val=json.loads(z.read(g+'/result.json'))
        orig=json.loads(b.read('naphthalene_30_'+g+'_svp/result.json'))
        assert val['basis']=='tzvp' and abs(val['D3BJ_kJ_mol']-orig['D3BJ_kJ_mol'])<1.e-11  # roundoff in reduction of the same atom pairs
        a,x,y=[float(u) for u in re.findall(r'@DF-RKS Final Energy:\s*([-\d.]+)',scf)]
        e=(a-x-y)*2625.499639+val['D3BJ_kJ_mol']
        assert abs(e-val['interaction_kJ_mol'])<1.e-4
        values.append(e)
force=(values[0]-values[1])/.05
row=dict(ring=ref['ring'],gap=ref['center_A'],SVP=ref['ref'],TZVP=force,change=force-float(ref['ref']))
print(row)
save('slope.csv',[row])
