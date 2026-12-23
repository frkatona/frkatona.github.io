"""Compare equal energies and fixed 0.30 nm probe with each matched conductance."""
from spherical import fields,reference,rate,save,data,trapezoid,np,probe
def row(path):
    return next(x for x in data(path) if x['cell']=='pooled' and x['start_ps']=='0' and x['stop_ps']=='80')
if __name__=='__main__':
    hot=row('damping/windows.csv')
    cold=row('cold/windows.csv')
    assert abs(float(hot['G_phase_100'])-float(cold['G_phase_100']))<1e-6
    conditions={'release':float(hot['release_G']),'both100':float(hot['G_phase_100']),
                'hot500':float(hot['G_phase_500']),'cold500':float(cold['G_phase_500'])}
    output=[]
    for label,g in conditions.items():
        for N,ns in [(480,1800),(960,3600)]:
            t,answers=fields(g,ns,N)
            for box,y in enumerate(answers):
                j=np.argmin(abs(t-1e-8)) if box else y[2].argmax()
                ref=reference(g,t[j],probe,box)
                for adiabatic in [1000,1600]:
                    temp=300+(adiabatic-300)*y[2]
                    burden=trapezoid(rate(temp),t)
                    ambient=t[-1]*rate(np.array([300.]))[0]
                    output.append(dict(branch=label,G_MW_m2K=g,shells=N,source=['instant','10ns'][box],
                        isolated_equivalent_K=adiabatic,core_peak_K=300+(adiabatic-300)*max(y[0]),
                        surface_peak_K=300+(adiabatic-300)*max(y[1]),probe_peak_K=max(temp),
                        probability_in_10us=-np.expm1(-burden),ambient_probability=-np.expm1(-ambient),
                        probe_peak_ns=t[temp.argmax()]*1e9,laplace_t_ns=t[j]*1e9,
                        laplace_error_K=abs(ref-y[2,j])*(adiabatic-300)))
    save('pulse_sensitivity.csv',output)
    print('Largest temperature discrepancy at checked times (K)', max(x['laplace_error_K'] for x in output))
