"""Study 11 diagnostics, run after the frozen holdout score in transfer.py.

Nothing here changes the scored model. Fits that use the 50 degree labels are
diagnoses of why the transfer failed, not candidate models: any model chosen
from them would need new validation geometries.
"""
import csv
import json
import math
from pathlib import Path
import numpy as np
from scipy import optimize, stats

HERE=Path(__file__).resolve().parent
OUT=HERE.parents[1]/'results/validation'
SRC=OUT.parent
GAPS=(2.4,2.8,3.2,3.7,4.4,5.5)


def read(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def fit(A,y):
    coeff=np.linalg.lstsq(A,y,rcond=None)[0]
    assert np.all(coeff>0)
    return coeff


def mae(err):
    return float(np.mean(np.abs(err)))


def params(coeff):
    return dict(depth_scale=float(coeff[1]**2/coeff[0]),distance_scale=float((coeff[0]/coeff[1])**(1/6)))


def main():
    rows={(int(r['tilt_deg']),float(r['gap_A'])):r for r in read(OUT/'predictions.csv')}
    def block(tilt):
        A=np.array([[float(rows[tilt,g]['X12']),float(rows[tilt,g]['X6'])] for g in GAPS])
        return A,np.array([float(rows[tilt,g]['DFT']) for g in GAPS])
    A0,y0=block(0)
    A50,y50=block(50)
    model=json.loads((OUT/'model.json').read_text())
    coeff=fit(A0,y0)
    assert np.allclose(coeff,model['coefficients'])
    test=A50@coeff-y50
    copy=y0-y50

    # Linearized standard errors of the two multipliers on the six training points.
    def resid(p,A,y):
        return p[0]*(p[1]**12*A[:,0]+p[1]**6*A[:,1])-y
    sol=optimize.least_squares(resid,[model['depth_scale'],model['distance_scale']],args=(A0,y0))
    cov=2*sol.cost/(len(y0)-2)*np.linalg.inv(sol.jac.T@sol.jac)
    se=np.sqrt(np.diag(cov))
    D,L=sol.x
    near=[D*((L*f)**12*A50[0,0]+(L*f)**6*A50[0,1]) for f in (.99,1.01)]

    # Leave one 0 degree gap out: what an in-orientation check would have reported.
    loo=[]
    for i in range(6):
        keep=[j for j in range(6) if j!=i]
        loo.append(float(A0[i]@fit(A0[keep],y0[keep])-y0[i]))

    own=fit(A50,y50)
    both=fit(np.vstack([A0,A50]),np.concatenate([y0,y50]))
    reverse=fit(A50,y50)
    wins=int(np.sum(np.abs(copy)<np.abs(test)))

    dft={(int(r['tilt_deg']),float(r['gap_A']),r['basis']):float(r['interaction_kJ_mol'])
         for r in read(SRC/'fragment/dft.csv') if r['ring']=='benzene'}
    basis=[dict(tilt_deg=a,gap_A=g,svp=dft[a,g,'svp'],tzvp=dft[a,g,'tzvp'],
                tzvp_minus_svp=dft[a,g,'tzvp']-dft[a,g,'svp'])
           for a in (0,50) for g in (2.6,2.8,3.2)]
    tilt_shift=[dict(gap_A=g,svp=dft[50,g,'svp']-dft[0,g,'svp'],tzvp=dft[50,g,'tzvp']-dft[0,g,'tzvp'])
                for g in (2.6,2.8,3.2)]

    # Small-sample check on the exact percentile bootstrap. A percentile interval for a
    # mean of n values has half-width near 1.96*sqrt((n-1)/n)*s/sqrt(n); Student t uses t(n-1)*s/sqrt(n).
    cool=json.loads((OUT/'cooling.json').read_text())
    seeds=cool['seeds']
    cells={(float(r['scale']),int(r['seed'])):r for r in read(SRC/'interface/cells.csv')}
    diff=np.array([float(cells[1.2,s]['contacts_per_nm2'])-float(cells[.8,s]['contacts_per_nm2']) for s in seeds])
    n=len(diff)
    t=stats.t.ppf(.975,n-1)
    half=t*diff.std(ddof=1)/math.sqrt(n)
    assert np.isclose(diff.mean(),cool['full']['contact_change'])
    omit=read(OUT/'omit_one.csv')
    assert [int(r['omitted_seed']) for r in omit]==seeds
    logr=np.log([float(r['ratio']) for r in omit])
    sej=math.sqrt((n-1)/n*np.sum((logr-logr.mean())**2))
    ratio=cool['full']['ratio']
    boot=cool['limits']['contact_change']
    small=dict(n_pairs=n,t_quantile=float(t),
               contact_change_t95=[float(diff.mean()-half),float(diff.mean()+half)],
               contact_change_bootstrap95=boot,
               width_ratio_bootstrap_to_t=float((boot[1]-boot[0])/(2*half)),
               percentile_coverage_normal_mean=float(2*stats.t.cdf(1.96*math.sqrt((n-1)/n),n-1)-1),
               pairs_with_more_contacts=int(np.sum(diff>0)),smallest_pair_change=float(diff.min()),
               ratio_log_jackknife_t95=[float(ratio*math.exp(-t*sej)),float(ratio*math.exp(t*sej))],
               ratio_bootstrap95=cool['limits']['ratio'])

    info=dict(
        note='Diagnostics after the frozen score. Fits to 50 degree labels are not candidate models.',
        train_standard_errors=dict(depth_scale=float(se[0]),distance_scale=float(se[1]),
                                   correlation=float(cov[0,1]/se[0]/se[1])),
        near_contact_50deg_2p4A=dict(prediction=float(A50[0]@coeff),distance_scale_minus_1pct=float(near[0]),
                                     distance_scale_plus_1pct=float(near[1]),DFT=float(y50[0])),
        leave_one_gap_out_0deg=dict(residuals=loo,mae=mae(loo),mae_inner_four=mae(loo[1:5]),
                                    positive=int(np.sum(np.array(loo)>0))),
        held_out_50deg=dict(residuals=test.tolist(),mae=mae(test),mae_inner_four=mae(test[1:5]),
                            positive=int(np.sum(test>0))),
        refit_on_50deg_only=dict(**params(own),mae_50deg=mae(A50@own-y50)),
        one_set_for_both_tilts=dict(**params(both),mae_0deg=mae(A0@both-y0),mae_50deg=mae(A50@both-y50)),
        reverse_fit_50_test_0=dict(mae=mae(A0@reverse-y0)),
        copy_closer=dict(count=wins,of=6,one_sided_sign_test_p=float(stats.binomtest(wins,6,.5,alternative='greater').pvalue)),
        basis_check=basis,tilt_shift_kJ_mol=tilt_shift,
        small_sample=small)
    (OUT/'diagnostics.json').write_text(json.dumps(info,indent=2))
    print(json.dumps(info,indent=2))

if __name__=='__main__':
    main()
