"""Build independent small graphene-PDMS cells from Xiang et al.'s equilibrated eq.data.

python build_cell.py EQ_DATA OUT [--bond 1.4387] [--seeds 87413 39317 ...]

The default C-C bond is the 300 K zero-stress value of the BNC.tersoff (Lindsay-Broido) sheet,
measured with in.lattice. The original 2026-12-09 cells used 1.42 A, which held that sheet
under 1.3% in-plane compression. No PDMS chain is reused between preparations.
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from collections import defaultdict
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

cli=argparse.ArgumentParser()
cli.add_argument('source',type=Path); cli.add_argument('out',type=Path)
cli.add_argument('--bond',type=float,default=1.4387,help='C-C bond length used to tile the sheet (A)')
cli.add_argument('--seeds',type=int,nargs='+',default=[87413,39317,71293,50021,62417,18859,94603,27751])
args=cli.parse_args()
source,out=args.source,args.out
raw=source.read_bytes()
assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()=='b2fc3f04b813c06c3eb9e06c9d1eedf46c921fdd'
sections=defaultdict(list)
section=''
for line in raw.decode().splitlines()[1:]:
    line=line.partition('#')[0].strip()
    if line and line[0].isalpha(): section=line
    elif line: sections[section].append(line)
box=[float(x.split()[1])-float(x.split()[0]) for x in sections[''] if x.endswith(('xhi','yhi','zhi'))]
molecules=defaultdict(list)
for line in sections['Atoms']:
    f=line.split()
    molecules[int(f[1])].append((int(f[0]),int(f[2]),float(f[3]),np.array(f[4:7],float)+np.array(f[7:10],int)*box))
topology={k:[list(map(int,x.split())) for x in sections[k]] for k in ['Bonds','Angles','Dihedrals','Impropers']}
bond=args.bond
taken=set()  # chains already assigned to an earlier preparation
ax,ay=np.sqrt(3)*bond,3*bond
lx,ly=12*ax,6*ay
sheet=[(i*ax+x,j*ay+y,0.) for i in range(12) for j in range(6) for x,y in [(0,0),(ax/2,bond/2),(ax/2,1.5*bond),(0,2*bond)]]
def build(seed):
    dest=out/str(seed)
    dest.mkdir(parents=True,exist_ok=True)
    rng=np.random.default_rng(seed)
    remap={}
    atoms=[]
    ztop=0.
    used=[]
    for chain in range(3):
        best=None
        for mol in rng.choice([k for k in sorted(molecules) if k not in used],14,replace=False):
            records=molecules[mol]
            coords=np.array([r[3] for r in records])
            coords-=coords.mean(axis=0)
            # Draw the rotations even for excluded chains so each seed's random stream is unchanged.
            for rot in Rotation.random(5,random_state=rng):
                if mol in taken: continue
                xyz=rot.apply(coords)
                tree=cKDTree(xyz)
                sep=min(tree.query(xyz+[dx,dy,0])[0].min() for dx,dy in [(lx,0),(0,ly),(lx,ly),(lx,-ly)])
                height=np.ptp(xyz[:,2])
                cost=height+120*max(0.,3.0-sep)
                if best is None or cost<best[0]: best=cost,mol,xyz
        assert best is not None,'all candidate chains were used by earlier preparations'
        _,mol,xyz=best
        used.append(mol); taken.add(mol)
        xyz+=np.array([lx/2,ly/2,ztop+3.5-xyz[:,2].min()])
        ztop=xyz[:,2].max()
        for (old,kind,q,_),pos in zip(molecules[mol],xyz):
            idx=len(atoms)+1
            atoms.append(f'{idx} {chain+1} {kind} {q} '+' '.join(f'{x:.9f}' for x in pos))
            remap[old]=idx
    for p in sheet:
        atoms.append(f'{len(atoms)+1} 4 46 0 '+' '.join(map(str,p)))
    local={}
    for k,terms in topology.items():
        local[k]=[f'{i} {t[1]} '+' '.join(str(remap[a]) for a in t[2:]) for i,t in
                  enumerate((t for t in terms if t[2] in remap),1)]
    header=['Graphene and three intact PDMS chains','',f'{len(atoms)} atoms',
            *[f'{len(v)} {k.lower()}' for k,v in local.items()],'46 atom types',
            *[s for s in sections[''] if ' types' in s and 'atom types' not in s],
            f'0 {lx} xlo xhi',f'0 {ly} ylo yhi',f'0 {ztop+3.5} zlo zhi']
    result={'Masses':sections['Masses']+['46 12.011']}
    for k,lines in sections.items():
        if 'Coeffs' in k and k!='Pair Coeffs': result[k]=lines
    result.update(Atoms=atoms,**local)
    for k,lines in result.items(): header+=['',k,'',*lines]
    (dest/'cell.data').write_text('\n'.join(header)+'\n')
    pairs=[f'pair_coeff {r.split()[0]} {r.split()[0]} lj/class2/coul/long '+' '.join(r.split()[1:]) for r in sections['Pair Coeffs']]
    pairs+=['pair_coeff * * tersoff BNC.tersoff '+'NULL '*45+'C']
    # UFF minimum distance and depth (angstrom, kcal/mol); geometric mixing.
    pars={'C':(3.851,.105),'H':(2.886,.044),'O':(3.5,.060),'Si':(4.295,.402)}
    for row in sections['Masses']:
        kind,m=row.split()[:2]
        element={12:'C',1:'H',16:'O',28:'Si'}.get(round(float(m)),'C')
        r,d=pars[element]
        pairs.append(f'pair_coeff {kind} 46 lj/cut $(v_scale*{np.sqrt(.105*d):.10f}) {np.sqrt(3.851*r)/2**(1/6):.10f}')
    (dest/'pairs.in').write_text('\n'.join(pairs)+'\n')
    print(seed,used,len(atoms),lx,ly,ztop+3.5)
    return [int(m) for m in used]
chains={seed:build(seed) for seed in args.seeds}
(out/'geometry.json').write_text(json.dumps(dict(bond_A=bond,lx_A=lx,ly_A=ly,face_area_A2=lx*ly,chains=chains),indent=2)+'\n')
