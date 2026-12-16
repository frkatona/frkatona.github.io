"""Study 11. Score a pretrained machine-learned potential, zero-shot, on the Study 6 geometries.

MACE-MP-0 (medium) was trained on PBE energies and forces of inorganic crystals in the
Materials Project. No Study 6 energy enters it, so both tilts are held out. The D3(BJ)
correction is computed from the geometry with the same PBE parameters Study 6 used, and
checked against Study 6's own dispersion values before any score is made.

    python validation/mlip.py [--model PATH_OR_NAME] [--device cpu|cuda]

The default model name "medium" downloads the 2023-12-03 MACE-MP-0 checkpoint (44 MB, MIT
licence) into ~/.cache/mace. Needs mace-torch, torch-dftd and ASE. For molecules this small the
CPU is faster than a GPU, and the two agree to 1e-11 kJ/mol.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from time import perf_counter
from zipfile import ZipFile
import numpy as np

HERE=Path(__file__).resolve().parent
OUT=HERE.parents[1]/'results/validation'
SRC=OUT.parent/'fragment'
GAPS=(2.4,2.8,3.2,3.7,4.4,5.5)
EXTRA=(2.0,2.6)
KJ=96.48533212  # kJ/mol per eV
SHA={'2023-12-03-mace-128-L1_epoch-199.model':'01bfe22100139f424713cf921144e5509cbe353d67aa9fa1be9c6e1e0ed35845'}


def geometry(archive,tilt,gap):
    from ase import Atoms
    lines=archive.read(f'benzene_{tilt}_{gap}_svp/AB.geom').decode().splitlines()
    atoms=[ln.split() for ln in lines[1:] if len(ln.split())==4]
    assert len(atoms)==39
    full=Atoms([a[0] for a in atoms],positions=[[float(v) for v in a[1:]] for a in atoms])
    assert full.get_chemical_formula()=='C12H24OSi2' and full[:12].get_chemical_formula()=='C6H6'
    return full,full[:12],full[12:]


def interaction(calc,parts):
    energies=[]
    for atoms in parts:
        atoms=atoms.copy()
        atoms.calc=calc
        energies.append(atoms.get_potential_energy())
    return (energies[0]-energies[1]-energies[2])*KJ


def score(pred,true):
    err=np.asarray(pred)-np.asarray(true)
    best,ref=int(np.argmin(pred)),int(np.argmin(true))
    return dict(mae=float(np.abs(err).mean()),bias=float(err.mean()),rmse=float(np.sqrt(np.mean(err**2))),
                max_abs=float(np.abs(err).max()),gap_A=GAPS[best],gap_error_A=GAPS[best]-GAPS[ref],
                min_energy=float(np.min(pred)),min_error=float(np.min(pred)-np.min(true)))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--model',default='medium')
    parser.add_argument('--device',default='cpu')
    args=parser.parse_args()
    import torch
    import mace
    from mace.calculators import mace_mp
    from mace.calculators.foundations_models import download_mace_mp_checkpoint
    from torch_dftd.torch_dftd3_calculator import TorchDFTD3Calculator
    device=args.device if args.device=='cpu' or torch.cuda.is_available() else 'cpu'
    path=Path(args.model if Path(args.model).is_file() else download_mace_mp_checkpoint(args.model))
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    assert SHA.get(path.name,digest)==digest, 'checkpoint does not match the published hash'
    mlip=mace_mp(model=str(path),device=device,default_dtype='float64')
    # Study 6: simple-dftd3, RationalDampingParam(method='pbe', atm=False), i.e. two-body D3(BJ).
    disp=TorchDFTD3Calculator(damping='bj',xc='pbe',abc=False,device=device,dtype=torch.float64)

    with (SRC/'dft.csv').open() as stream:
        dft={(int(r['tilt_deg']),float(r['gap_A']),r['basis']):r for r in csv.DictReader(stream) if r['ring']=='benzene'}
    with (OUT/'predictions.csv').open() as stream:
        lj={(int(r['tilt_deg']),float(r['gap_A'])):float(r['prediction']) for r in csv.DictReader(stream)}
    keys=[(a,g) for a in (0,50) for g in GAPS+EXTRA]
    with ZipFile(SRC/'psi4_logs.zip') as archive:
        parts={k:geometry(archive,*k) for k in keys}
    for k in keys:  # warm up kernels so timings measure evaluation only
        interaction(mlip,parts[k])
        break
    start=perf_counter()
    model={k:interaction(mlip,parts[k]) for k in keys}
    seconds=perf_counter()-start
    d3={k:interaction(disp,parts[k]) for k in keys}
    # Dispersion must match Study 6 before the comparison means anything.
    d3_diff=max(abs(d3[k]-float(dft[k+('svp',)]['D3BJ_kJ_mol'])) for k in keys)
    assert d3_diff<0.01,d3_diff

    # Labels are read only from here on.
    rows=[]
    for a,g in keys:
        r=dft[a,g,'svp']
        tz=dft.get((a,g,'tzvp'))
        rows.append(dict(split='extra' if g in EXTRA else 'primary',tilt_deg=a,gap_A=g,
                         DFT=float(r['interaction_kJ_mol']),MACE=model[a,g],D3BJ=d3[a,g],
                         prediction=model[a,g]+d3[a,g],residual=model[a,g]+d3[a,g]-float(r['interaction_kJ_mol']),
                         PBE_CP_svp=float(r['PBE_CP_kJ_mol']),MACE_minus_PBE_svp=model[a,g]-float(r['PBE_CP_kJ_mol']),
                         PBE_CP_tzvp=float(tz['PBE_CP_kJ_mol']) if tz else '',
                         MACE_minus_PBE_tzvp=model[a,g]-float(tz['PBE_CP_kJ_mol']) if tz else '',
                         two_parameter_fit=lj[a,g]))
    with (OUT/'mlip.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)
    get=lambda a,key:np.array([next(r[key] for r in rows if r['tilt_deg']==a and r['gap_A']==g) for g in GAPS])
    info=dict(model=path.name,sha256=digest,mace_torch=getattr(mace,'__version__',''),torch=torch.__version__,
              device=torch.cuda.get_device_name(0) if device=='cuda' else f'CPU, {torch.get_num_threads()} threads',
              dtype='float64',dispersion='D3(BJ), PBE parameters, two-body, torch-dftd',
              max_D3_difference_from_study6_kJ_mol=d3_diff,
              scores={f'{a}deg':dict(mace_d3=score(get(a,'prediction'),get(a,'DFT')),
                                    mace_only=score(get(a,'MACE'),get(a,'DFT')),
                                    two_parameter_fit=score(get(a,'two_parameter_fit'),get(a,'DFT')))
                      for a in (0,50)},
              pbe_part_mae_svp={f'{a}deg':float(np.mean(np.abs(get(a,'MACE_minus_PBE_svp')))) for a in (0,50)},
              mace_minus_pbe_tzvp_range=[float(min(r['MACE_minus_PBE_tzvp'] for r in rows if r['PBE_CP_tzvp']!='')),
                                         float(max(r['MACE_minus_PBE_tzvp'] for r in rows if r['PBE_CP_tzvp']!=''))],
              # Diagnostic examined after the scores: does the zero-shot error transfer between tilts?
              # Add the 0 degree error at each gap to the 50 degree prediction (residual copy, a minimal delta-learning step).
              error_difference_between_tilts=(get(50,'residual')-get(0,'residual')).tolist(),
              delta_from_0deg=score(get(50,'prediction')-get(0,'residual'),get(50,'DFT')),
              copy_0deg=score(get(0,'DFT'),get(50,'DFT')),
              geometries=len(keys),evaluations=3*len(keys),seconds=seconds,
              dft_seconds_per_geometry_svp=float(np.mean([float(dft[k+('svp',)]['seconds']) for k in keys])))
    (OUT/'mlip.json').write_text(json.dumps(info,indent=2))
    print(json.dumps(info,indent=2))

if __name__=='__main__':
    main()
