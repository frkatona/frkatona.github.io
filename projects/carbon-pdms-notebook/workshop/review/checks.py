"""Additional independent arithmetic checks on distributed outputs. Usage in README."""
from compare import HERE, R, data, save, fit
from zipfile import ZipFile
from pathlib import Path
import numpy as np,json,re
report={}
def vals(rows,key):return np.array([float(r[key]) for r in rows])
def info(name):return json.loads((R/name).read_text())
summary=data('contact/summary.csv')
report[1]=dict(max_deviation_pp=max(abs(vals(summary,'mc_minus_reference_pp'))),
    reference_in_interval=sum(float(r['ci95_low'])<=float(r['quadrature_probability'])<=float(r['ci95_high']) for r in summary))
geo=data('geometry/geometry_audit.csv')
assert all(int(r['coordination_min'])==int(r['coordination_max'])==3 and int(r['aligned_upper_sites'])==1 for r in geo)
report[2]=dict(export_count=len(geo),max_position_error=max(vals(geo,'position_error_A')))
bulk=[r for r in data('bulk/thermo.csv') if int(r['step'])>2000]
den=vals(bulk,'density_g_cm3')
report[3]=dict(mean=den.mean(),first_half=den[:10].mean(),last_half=den[10:].mean(),mean_P_atm=vals(bulk,'pressure_atm').mean())
report[4]={}
for lattice in ['','lattice_1.42A/']:
    raw=data('proxy/'+lattice+'curves.csv')
    t=vals(raw,'t_ps')
    for depth in ('0.0048','0.0060','0.0072'):
        y=np.mean([vals(raw,name) for name in raw[0] if name.startswith('dT_'+depth+'_')],axis=0)
        report[4][lattice+depth]=[fit(t[:4000],y[:4000]),fit(t,y)]
cs=data('interface/cells.csv')
sids=sorted({c['seed'] for c in cs})
dif=[next(float(c['contacts_per_nm2']) for c in cs if c['seed']==s and c['scale']=='1.2')-
     next(float(c['contacts_per_nm2']) for c in cs if c['seed']==s and c['scale']=='0.8') for s in sids]
report[5]=dict(positive_pairs=sum(x>0 for x in dif),mean=np.mean(dif),min_diff=min(dif),
    max_abs_drift_meV_per_atom=max(abs(vals(cs,'energy_drift_meV_atom'))),unresolved=sum(c['resolved']!='True' for c in cs))
dft=data('fragment/dft.csv')
with ZipFile(R/'fragment/psi4_logs.zip') as z:
    for r in dft:
        name='_'.join(r[k] for k in ['ring','tilt_deg','gap_A','basis'])
        text=z.read(name+'/scf.out').decode(errors='ignore')
        e=[float(x) for x in re.findall(r'@DF-RKS Final Energy:\s*([-\d.]+)',text)]
        assert len(e)==3
        assert abs((e[0]-e[1]-e[2])*2625.499639+float(r['D3BJ_kJ_mol'])-float(r['interaction_kJ_mol']))<.0001
report[6]=dict(SCF_energies=3*len(dft))
for basis in ['svp','tzvp']:
    es=vals([r for r in dft if r['ring']=='benzene' and r['basis']==basis and r['gap_A']=='2.8'],'interaction_kJ_mol')
    report[6][basis]=es[1]-es[0]
for i,folder in [(7,'periodic'),(10,'stacking')]:
    points=data(folder+'/energies.csv')
    warnings=[]
    with ZipFile(R/folder/'qe_runs.zip') as z:
        for r in points:
            if i==7:name=r['method']+'_'+format(float(r['d']),'.2f')+'_'+r['fine']
            else:name='_'.join(r[k] for k in ('case','label','mesh'))
            text=z.read(name+'/pw.out').decode(errors='ignore')
            e=re.findall(r'!\s+total energy\s+=\s+([-\d.]+) Ry',text)
            assert len(e)==1 and float(e[0])==float(r['energy_Ry']) and 'convergence has been achieved' in text
            if 'not converged' in text.split('iteration #')[-1]:warnings.append(name)
    report[i]=dict(points=len(points),final_warnings=warnings)
    if i==7:
        for method in ['pbe','d3bj']:
            for fine in ['True','False']:
                r=[a for a in points if a['method']==method and a['fine']==fine]
                j=vals(r,'energy_Ry').argmin()
                x=vals(r,'d')[j-1:j+2]
                e=vals(r,'energy_Ry')[j-1:j+2]
                a,b,_=np.polyfit(x,(e-e.min())*13605.693123/4,2)
                report[i][method+fine]=dict(sampled=x[1],fitted=-b/2/a,curvature=2*a)
search=data('stacking/search.csv')
report[10].update(AB=sum(r['nearest']=='AB' for r in search),BA=sum(r['nearest']=='BA' for r in search),smallest_curvature=min(vals(search,'lowest_curvature')))
q=info('pathway/frequencies.json')
ladder=info('pathway/ladder.json')['total_Eh']
assert abs(q['prereactive']['energy_Eh']-ladder['pbe0_svp']['reactant'])<1e-7
report[8]=dict(imaginaries={k:sum(t<0 for t in r['frequencies_cm']) for k,r in q.items()},
               barriers={k:627.509474*(r['ts']-r['reactant']) for k,r in ladder.items() if 'ts' in r})
report[9]={}
for r in data('metadynamics/summary.csv'):
    poses=[s for s in data('metadynamics/replicas.csv') if s['scale']==r['scale']]
    report[9][r['scale']]=dict(contact_pp=(vals(poses,'contact').mean()-float(r['contact_exact']))*100,
                                 cap_sensitivity=vals(poses,'delta_9').mean()-vals(poses,'delta_12').mean())
pr=[r for r in data('validation/predictions.csv') if r['split']=='test']
ml=data('validation/mlip.csv')
res=np.array([vals([r for r in ml if r['split']=='primary' and r['tilt_deg']==angle],'residual') for angle in ('0','50')])
delta=abs(res[1]-res[0])
cp=abs(vals(pr,'copy_residual'))
assert np.allclose(vals(pr,'gap_A'),vals([r for r in ml if r['split']=='primary' and r['tilt_deg']=='50'],'gap_A'))
report[11]=dict(lj=abs(vals(pr,'residual')).mean(),copy=cp.mean(),mace_d3=abs(res[1]).mean(),delta=delta.mean(),
  delta_wins=int((delta<cp).sum()),omit_one_gain=[np.delete(cp-delta,k).mean() for k in range(6)])
grid=data('continuum/checks.csv')
report[12]={}
for radius in ('5','30','200'):
    vals_r=vals([r for r in grid if float(r['radius_nm'])==float(radius)],'PDMS_peak')
    report[12][radius]=dict(peak_shift_per_100K=100*np.ptp(vals_r))
report[13]={}
for size in [24,36]:
    v=info('phonons/gmode_k'+str(size)+'.json')['g_mode_cm']
    report[13][size]=dict(freq=v,pct_below_1575=100*(1-v/1575))
j=info('absorption/absorption.json')['laser_eV']
report[14]={}
for func in ('b3lyp','lrc-wpbeh'):
    rows=[r for r in data('absorption/flakes.csv') if r['functional']==func and r['geometry']=='ideal']
    x=1/np.sqrt(vals(rows,'n_carbon'))
    y=vals(rows,'lowest_bright_eV')
    for name,ii in [('all',[0,1,2]),('small_pair',[0,1]),('large_pair',[1,2])]:
        b,a=np.polyfit(x[ii],y[ii],1)
        report[14][func+'_'+name]=dict(intercept=a,crossing=(b/(j-a))**2 if j>a else None)
tg=data('kinetics/kissinger.csv')
pk=vals(tg,'T_peak_K')
report[15]=dict(kissinger=-np.polyfit(1/pk,np.log(vals(tg,'beta_K_min')/60/pk**2),1)[0]*.00198720426)
report[16]=dict(min_below500=min(vals(data('spectra/replications.csv'),'below500')),max_below500=max(vals(data('spectra/replications.csv'),'below500')))
text=json.dumps(report,sort_keys=True,indent=2)
(HERE/'checks.json').write_text(text)
print(text)
