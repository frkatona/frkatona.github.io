"""Read the notebook in place and compute diagnostic alternatives. No external inputs."""
import sys,json
from pathlib import Path
from zipfile import ZipFile
import numpy as np
from compare import R,HERE,data,save
sys.path.insert(0,str(R.parent/'workshop'))
sys.path.insert(0,str(R.parent/'workshop/kinetics'))
from run_contact_study import quadrature,model
from pulse_kinetics import Rate,flory_lengths,tga,mass_remaining
def vec(rows,k):return np.array([float(r[k]) for r in rows])
def sub(rows,**kw):return [r for r in rows if all(r[k]==str(v) for k,v in kw.items())]

# Vary only the definition of contact or the available reference height.
contact=[]
for ceiling in [9,12,18]:
    for cutoff in [4.25,4.5,4.75]:
        model.HEIGHT_MAX=ceiling
        model.CONTACT_HEIGHT=cutoff
        p=quadrature(300,1,256)
        assert abs(p-quadrature(300,1,128))<1e-8
        contact.append(dict(ceiling_A=ceiling,both_sites_below_A=cutoff,probability=p))
save('contact_definition.csv',contact)
assert abs(contact[4]['probability']-float(sub(data('contact/summary.csv'),temperature_K=300,depth_scale='1.0')[0]['quadrature_probability']))<1e-10

# Hold fitted tau and projected area fixed. The external convention is a sensitivity
# exercise only, because the MD trajectory has its own classical heat capacities.
cells=data('interface/cells.csv')
windows=data('review/release_windows.csv')
with ZipFile(R/'interface/raw_runs.zip') as z:
    parts=z.read('39317_1.0/cell.data').decode().replace('\r','')
    masses={int(j):float(m) for j,m in (line.split()[:2] for line in parts.split('Masses\n\n')[1].split('\n\n')[0].splitlines())}
    types=np.array([int(line.split()[2]) for line in parts.split('Atoms\n\n')[1].split('\n\n')[0].splitlines()])
    assert len(types)==1809 and sum(types==46)==288
    carbon=sum(masses[i] for i in types if i==46)
    polymer=sum(masses[i] for i in types if i!=46)
capacities=[]
for scale in ['0.8','1.0','1.2']:
    rows=sub(cells,scale=scale)
    f=sub(windows,scale=scale,stop_ps=80,omitted='none')[0]
    for kind,c,p in [('classical',vec(rows,'capacity_sheet').mean(),vec(rows,'capacity_PDMS').mean()),
                     ('literature_convention',carbon*.71/4184,polymer*1.46/4184)]:
        G=c*p/(c+p)*4184/6.02214076e23/(2*float(rows[0]['face_area_A2'])*1.e-20*float(f['tau_ps'])*1e-12)/1e6
        if kind=='classical':assert np.isclose(G,float(f['G']))
        capacities.append(dict(scale=scale,kind=kind,carbon_g_per_mol=carbon,PDMS_g_per_mol=polymer,
            sheet_kcal_mol_K=c,PDMS_kcal_mol_K=p,tau_ps=f['tau_ps'],G_MW_m2_K=G))
save('capacity_choices.csv',capacities)
# Independent check of the threshold for counting contact in the atomic profiles.
# The all-window table uses time-averaged counts in 1 A bins. Determine nframes
# from the archived profile text instead of assuming 80 vs 81 dumps.
profiles=data('interface/profiles.csv')
shells=[]
with ZipFile(R/'interface/raw_runs.zip') as z:
    for r in cells:
        a=sub(profiles,seed=r['seed'],scale=r['scale'],window='all')
        n=z.read(r['seed']+'_'+r['scale']+'/profiles.dump').count(b'ITEM: TIMESTEP')
        for h in [4,5,6,7]:
            density=sum(float(x['atom_observations']) for x in a if float(x['distance_A'])<h)/n/(2.*float(r['face_area_A2'])/100)
            if h==5:assert abs(density-float(r['contacts_per_nm2']))<1e-5
            shells.append(dict(seed=r['seed'],scale=r['scale'],cutoff_A=h,density_nm2=density))
save('contact_shells.csv',shells)

# Discrete differences bound what a sparse scan can say about slopes. These are
# errors in interval-averaged derivatives along a gap coordinate, never atomic forces.
mace=data('validation/mlip.csv')
test=sub(mace,split='primary',tilt_deg=50)
train=sub(mace,split='primary',tilt_deg=0)
assert np.array_equal(vec(train,'gap_A'),vec(test,'gap_A'))
x=vec(test,'gap_A')
ref=vec(test,'DFT')
tr=vec(train,'DFT')
surrogates={'copy_0deg':tr,'pair_fit':vec(test,'two_parameter_fit'),
    'MACE_D3':vec(test,'prediction'),'retrospective_delta':vec(test,'prediction')-vec(train,'residual')}
scores=[]
for name,pred in surrogates.items():
    err=pred-ref
    slope=np.diff(err)/np.diff(x)
    scores.append(dict(predictor=name,n=len(x),energy_MAE_kJ_mol=np.mean(abs(err)),
        short_gap_error_kJ_mol=err[0],gradient_MAE_kJ_mol_A=np.mean(abs(slope)),
        first_interval_gradient_error_kJ_mol_A=slope[0],worst_gradient_kJ_mol_A=max(abs(slope))))
save('tilt_test.csv',scores)

# Study 8 single saddle. Under rapid exchange between two distinct minima, one
# state per minimum and one path, the denominator includes both partition weights.
rates=data('pathway/rates.csv')
T=vec(rates,'T_K')
different=np.abs(vec(rates,'dG_reactant_qrrho_kcal')-vec(rates,'dG_reactant_open_qrrho_kcal'))
fraction=1/(1+np.exp(-different/(.00198720426*T)))
save('rate_choices.csv',[dict(T_K=t,published=k,two_minima=k*f,fraction=f) for t,k,f in zip(T,vec(rates,'k_qrrho_s'),fraction)])
lengths,w=flory_lengths()
ramp=[]
for kind in ['published','two_minima']:
    k=Rate(HERE/'rate_choices.csv',kind)
    for beta in [2,5,10,20]:
        temp,lam=tga(k,beta)
        mass=mass_remaining(lam,lengths,w)
        peak=temp[np.argmax(-np.gradient(mass,temp))]
        if kind=='published':
            assert abs(peak-float(next(r['T_peak_K'] for r in data('kinetics/kissinger.csv') if float(r['beta_K_min'])==beta)))<.01
        ramp.append(dict(model=kind,beta_K_min=beta,peak_K=peak,five_pct_K=np.interp(.95,mass[::-1],temp[::-1])))
save('ramp_choices.csv',ramp)
# If D3 were the only loss channel and no other chemistry consumed the last
# 1–2 units, report the mass the ceiling rule removes beyond whole rings.
floor_mass_fraction=(w*(lengths%3)/lengths).sum()
# Normalize the isolated-particle example by absorption cross-section efficiency.
# CW: P=I*Qabs*pi*r^2. Steady solution for a sphere in an infinite matrix.
cw=[]
for I in (3.5,18.0):
    for g in [18.0827035792,53.9056,71.72273379]:
        r=30e-9
        skin=I*1e4*r/(4*.16)
        jump=I*1e4/(4*g*1e6)
        cw.append(dict(irradiance_W_cm2=I,radius_nm=30,G_MW_m2K=g,Qabs=1,
                       PDMS_surface_rise_K=skin,interface_jump_K=jump,carbon_rise_K=skin+jump,
                       Qabs_for_100K_isolated=100/(skin+jump)))
save('isolated_cw.csv',cw)
cp=data('phonons/janaf_graphite_cp.csv')
enthalpy=[]
for stop in [500,1000,1500]:
    a=[r for r in cp if 300<=float(r['T_K'])<=stop]
    k=vec(a,'T_K');c=vec(a,'Cp_J_mol_K')
    integ=np.trapezoid(c,k);fixed=c[0]*(stop-300)
    enthalpy.append(dict(T_K=stop,delta_H_trapezoid_J_mol=integ,using_Cp300_J_mol=fixed,ratio=integ/fixed,
            equivalent_K_at_fixed_energy=np.interp(fixed,np.r_[0,np.cumsum((c[1:]+c[:-1])/2*np.diff(k))],k)))
save('heat_capacity.csv',enthalpy)
print('Whole-ring-only terminal residual, mass fraction',floor_mass_fraction)
print('Lateral pressure range, atm',vec(cells,'late_lateral_pressure_atm').min(),vec(cells,'late_lateral_pressure_atm').max())
(HERE/'diagnostics.json').write_text(json.dumps(dict(terminal_mass_fraction=floor_mass_fraction,
    lateral_atm=[min(vec(cells,'late_lateral_pressure_atm')),max(vec(cells,'late_lateral_pressure_atm'))]),indent=2))
