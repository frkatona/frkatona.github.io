"""Recompute the exploratory direction tests. No new fits."""
from forces import *
def run():
    if len(sys.argv)>1:
        with ZipFile(OUT/'axes.zip','w',ZIP_DEFLATED) as z:
            for p in Path(sys.argv[1]).glob('*/*'):
                if p.name in ['AB.geom','A.geom','B.geom','result.json','scf.out']:
                    z.write(p,p.parent.name+'/'+p.name)
    M=read(OUT/'mace_axes.csv')
    assert len(M)==8
    f=[r for r in read(OUT.parent/'validation/predictions.csv') if r['split']=='fit']
    X=np.array([[r['X12'],r['X6']] for r in f],float)
    coef=np.linalg.lstsq(X,[float(r['DFT']) for r in f],rcond=None)[0]
    out=[]; energies=[]
    with ZipFile(OUT/'axes.zip') as z:
        assert len(z.namelist())==40
        for ring,n in [('benzene',12),('naphthalene',18)]:
            for axis,step in [('x',.025),('turn',np.pi/360)]:
                values=[];pos=[]
                for sign in [-1,1]:
                    name=f'{ring}_{axis}_{sign}'
                    v=json.loads(z.read(name+'/result.json'))
                    assert (v['ring'],v['direction'],v['sign'])==(ring,axis,sign)
                    s=z.read(name+'/scf.out').decode(errors='ignore')
                    y=[float(x) for x in re.findall(r'@DF-RKS Final Energy:\s*([-\d.]+)',s)]
                    assert len(y)==3
                    ref=(y[0]-y[1]-y[2])*2625.499639+v['D3BJ_kJ_mol']
                    assert abs(ref-v['interaction_kJ_mol'])<1e-4
                    inp=z.read(name+'/AB.geom')
                    m=next(x for x in M if x['ring']==ring and x['axis']==axis and int(x['sign'])==sign)
                    assert hashlib.sha256(inp).hexdigest()==m['geometry_hash']
                    assert abs(float(m['D3'])-v['D3BJ_kJ_mol'])<.002
                    xyz=np.array([a.split()[1:] for a in inp.decode().splitlines()[1:] if len(a.split())==4],float)
                    pos.append(xyz[n:])
                    geom=terms(inp,n)
                    r=dict(ref=ref,UFF=geom.sum(),arithmetic=terms(inp,n,True).sum(),fit=geom@coef,MACE_D3=float(m['total']))
                    values.append(r)
                    energies.append(dict(ring=ring,axis=axis,sign=sign,**r))
                if axis=='x':np.testing.assert_allclose(pos[1]-pos[0],np.tile([.05,0.,0.],(27,1)),atol=2.e-8)
                else:
                    mean=pos[0].mean(axis=0)
                    np.testing.assert_allclose(pos[1].mean(axis=0),mean,atol=2e-8)
                    c,t=np.cos(2*step),np.sin(2*step)
                    np.testing.assert_allclose((pos[0]-mean)@np.array([[c,0,-t],[0,1,0],[t,0,c]])+mean,pos[1],atol=2e-8)
                out.append(dict(ring=ring,axis=axis,**{k:(values[0][k]-values[1][k])/(2*step) for k in values[0]}))
    save('off_axis.csv',out)
    save('off_axis_energies.csv',energies)
    print(out)
if __name__=='__main__':run()
