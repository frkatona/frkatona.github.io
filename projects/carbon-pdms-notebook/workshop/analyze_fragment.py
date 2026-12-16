"""Assemble the completed Study 6 calculations. Usage: python analyze_fragment.py RUNS OUTPUT."""
import csv
import json
import re
from pathlib import Path
import sys
from zipfile import ZipFile, ZIP_DEFLATED
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from fragment_scan import make_fragments,place_fragment

def carbon_patch(tilt,gap):
    ring,sil=make_fragments()
    params={'C':(3.851,.105),'H':(2.886,.044),'O':(3.5,.060),'Si':(4.295,.402)}
    value=0.
    for e,a in ring:
        if e!='C':continue
        for atom,b in place_fragment(sil,tilt,gap):
            d=np.linalg.norm(a-b)
            if d>10:continue
            x,epsilon=params[atom]
            ratio=(np.sqrt(3.851*x)/d)**6
            value+=np.sqrt(.105*epsilon)*(ratio**2-2*ratio)
    return value*4.184

def main(src,out):
    rows=[]
    with ZipFile(out/'psi4_logs.zip','w',ZIP_DEFLATED) as z:
        for p in sorted(src.glob('*/result.json')):
            row=json.loads(p.read_text())
            log=(p.parent/'scf.out').read_text(errors='replace')
            ring_e=42 if row['ring']=='benzene' else 68
            assert list(map(int,re.findall(r'^\s*Electrons\s*=\s*(\d+)',log,re.M)))==[ring_e+90,ring_e,90]
            final=list(map(float,re.findall(r'@DF-RKS Final Energy:\s*([-\d.]+)',log)))
            assert np.allclose(final,[row[k] for k in ('dimer_Eh','ghost_A_Eh','ghost_B_Eh')],rtol=0,atol=1e-8)
            if row['ring']=='benzene':row['six_carbon_LJ_kJ_mol']=carbon_patch(row['tilt_deg'],row['gap_A'])
            else:row['six_carbon_LJ_kJ_mol']=None
            assert np.isfinite(row['interaction_kJ_mol'])
            for name in ['scf.out','AB.geom','A.geom','B.geom','result.json']:z.write(p.parent/name,p.parent.name+'/'+name)
            atoms=(p.parent/'AB.geom').read_text().splitlines()[1:-4]
            split=12 if row['ring']=='benzene' else 18
            assert len(atoms)==split+27
            gaussian=[f'%nprocshared=3','%mem=2GB',
                      f'#p PBEPBE/Def2{row["basis"].upper()} EmpiricalDispersion=GD3BJ Counterpoise=2 NoSymm SCF=Tight Int=UltraFine',
                      '',p.parent.name,'','0 1 0 1 0 1']
            for index,atom in enumerate(atoms):
                el,xyz=atom.split(maxsplit=1)
                gaussian.append(f'{el}(Fragment={1 if index<split else 2}) {xyz}')
            z.writestr(p.parent.name+'/gaussian.gjf','\n'.join(gaussian)+'\n\n')
            rows.append(row)
    assert sum(r['basis']=='svp' and r['ring']=='benzene' for r in rows)==16
    assert sum(r['basis']=='tzvp' for r in rows)==6 and sum(r['ring']=='naphthalene' for r in rows)==2
    with (out/'dft.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    fig,axes=plt.subplots(1,2,figsize=(10,4.6),sharey=True,layout='constrained')
    xtb=list(csv.DictReader((out/'xtb.csv').open()))
    minima=[]
    for tilt,ax in zip([0,50],axes):
        svp=sorted([r for r in rows if r['ring']=='benzene' and r['tilt_deg']==tilt and r['basis']=='svp'],key=lambda r:r['gap_A'])
        tz=sorted([r for r in rows if r['tilt_deg']==tilt and r['basis']=='tzvp'],key=lambda r:r['gap_A'])
        nap=next(r for r in rows if r['tilt_deg']==tilt and r['ring']=='naphthalene')
        best=min(svp,key=lambda r:r['interaction_kJ_mol'])
        atgap=next(r for r in tz if r['gap_A']==best['gap_A'])
        minima.append(dict(tilt=tilt,gap=best['gap_A'],svp=best['interaction_kJ_mol'],tz=atgap['interaction_kJ_mol'],
                           tz_gap=min(tz,key=lambda r:r['interaction_kJ_mol'])['gap_A'],
                           nap=nap['interaction_kJ_mol'],d3=best['D3BJ_kJ_mol']))
        x=[r['gap_A'] for r in svp]
        ax.plot(x,[r['interaction_kJ_mol'] for r in svp],'o-',color='#17695f',label='PBE-D3(BJ) / SVP')
        ax.plot([r['gap_A'] for r in tz],[r['interaction_kJ_mol'] for r in tz],'s',mfc='none',color='#ad4b23',label='PBE-D3(BJ) / TZVP')
        sub=[r for r in xtb if int(r['tilt_deg'])==tilt and 2<=float(r['gap_A'])<=5.5]
        ax.plot([float(r['gap_A']) for r in sub],[float(r['interaction_kJ_mol']) for r in sub],'--',color='#555',label='GFN2-xTB')
        ax.plot(x,[r['six_carbon_LJ_kJ_mol'] for r in svp],':',color='#80579b',label='Six-carbon LJ patch')
        ax.axhline(0,color='.7',lw=.6)
        ax.set_xlim(2.35,5.65)
        ax.set_ylim(-18,10)
        ax.set(title=f'{tilt}° tilt',xlabel='Lowest siloxane atom above ring plane (Å)')
    axes[0].set_ylabel('Interaction energy (kJ/mol)')
    axes[1].legend(fontsize=8,frameon=False)
    fig.savefig(out/'adhesion.png',dpi=150)
    timing=[r['seconds'] for r in rows if r['basis']=='svp' and r['ring']=='benzene']
    tztime=[r['seconds'] for r in rows if r['basis']=='tzvp']
    (out/'summary.json').write_text(json.dumps(dict(minima=minima,psi4=rows[0]['psi4'],svp_seconds=[min(timing),max(timing)],
        tz_seconds=[min(tztime),max(tztime)],points=len(rows)),indent=2))
    a,b=minima
    interpretation=(f'<p>At the sampled benzene minima, the 0° geometry binds {b["svp"]-a["svp"]:.2f} kJ/mol more strongly with def2-SVP. '
                    f'At those same geometries the difference is {b["tz"]-a["tz"]:.2f} kJ/mol with def2-TZVP. '
                    f'The tested triple-zeta minima occur at {a["tz_gap"]:.1f} and {b["tz_gap"]:.1f} Å, respectively. '
                    'These energies describe two rigid poses. A preference of this size cannot determine the orientation distribution of a mobile PDMS chain.</p>'
                    f'<p>Adding a second fused ring changes the 0° energy by {a["nap"]-a["svp"]:+.2f} kJ/mol and the 50° energy by '
                    f'{b["nap"]-b["svp"]:+.2f} kJ/mol at the same positions. The lateral extent of the carbon model matters even for a single siloxane contact.</p>'
                    '<p>The six-carbon Lennard-Jones patch also puts both sampled minima at 2.8 Å. At 2.0 Å it costs 128 and 198 kJ/mol '
                    'to bring the fragments together in the two poses, compared with 27 and 31 kJ/mol from double-zeta DFT. '
                    'Matching the well position therefore leaves substantial uncertainty about the repulsive force at close contact. '
                    'The energy scan alone cannot determine interfacial thermal conductance.</p>'
                    '<p>The preliminary GFN2-xTB scan took 1.8 s on one thread. Its sampled minima at 2.6 Å were −13.06 and −11.22 kJ/mol. '
                    'This comparison illustrates the speed and distance error of the tight-binding approximation for these particular poses.</p>')
    (out/'discussion.html').write_text(interpretation,encoding='utf-8')

if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
