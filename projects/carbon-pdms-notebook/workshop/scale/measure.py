"""Fit support cooling on one stationary film and predict a second without its thermal record.
Usage in workshop/scale
  python measure.py predict films.csv cooling.csv predictions.csv
  python measure.py score predictions.csv withheld.csv
  python measure.py check
Only for stationary, constant irradiance and the constant properties in film.py.
"""
from film import layer,modes,integral,profile,gaussian,width
from scipy.optimize import minimize_scalar
import csv,sys
from pathlib import Path
import numpy as np
from tempfile import TemporaryDirectory
def read(path):
    with Path(path).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def write(path,rows):
    with Path(path).open('x',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def require(v,reason):
    if not v:raise ValueError(reason)
def calc(r,h,t,n=16,order=76):
    t=np.array(t,dtype=float)
    d,glass,radius,power,end,T0,R,T=[float(r[k]) for k in ['film_um','silica_mm','radius_mm','peak_W_cm2','duration_s','ambient_C','R','T']]
    require(all(np.isfinite([d,glass,radius,power,end,T0,R,T,h])) and min(d,glass,radius,power,end,h)>0 and 0<=R<1 and 0<T<1-R,'Need physical dimensions and 0 < T < 1-R for a blank-corrected film')
    require(t.ndim==1 and (t>=0).all() and np.isfinite(t).all(),'Time in seconds from turn-on')
    lay=layer(n,h,film=d*1e-6,glass=glass*.001)
    p=profile(n,-np.log(T/(1-R)))
    temp=np.zeros((3,len(t)))
    freq,wt=gaussian(order)
    for q,w in zip(freq,wt):
        lam,M=modes(lay,q*width/(radius*.001),p)
        temp+=w*(M@(np.exp(-lam[:,None]*np.maximum(0,t-end))*integral(lam,np.minimum(end,t))))
    return T0+power*1.e4*(1-R-T)*temp
def loadobs(obs):
    require(len(obs)>=5 and len({x['sample'] for x in obs})==1,'Use at least five records from one film')
    t,s,b=np.array([[x['time_s'],x['surface_C'],x['back_C']] for x in obs],float).T
    require(np.all(np.diff(t)>0) and np.all(np.isfinite([t,s,b])),'Check increasing timestamps and all thermometer readings')
    return t,s,b
def predict(plan,training,out):
    a,b=read(plan),read(training)
    require(len(a)==2 and {r['role'] for r in a}=={'fit','test'} and len({r['sample'] for r in a})==2,'One calibration film and one independent test film')
    fit,test=sorted(a,key=lambda r:r['role'])
    t,_,back=loadobs(b)
    require(b[0]['sample']==fit['sample'] and t[0]>=float(fit['duration_s']),'Use only the training film backside during cooling')
    require(np.ptp(back)>.1,'No resolved cooling')
    def cost(logh):return np.mean((calc(fit,np.exp(logh),t)[2]-back)**2)
    res=minimize_scalar(cost,bounds=np.log([1.,5000.]),method='bounded',options={'xatol':.00005})
    h=np.exp(res.x)
    require(res.success and 1.01<h<4990,'Loss parameter hits search limit. Recheck boundary conditions')
    end=float(test['duration_s'])
    times=np.unique(np.r_[np.linspace(0,end,1201),np.linspace(end,end+float(test['cool_s']),601)])
    require(times[-1]>end,'Specify a positive cooling interval')
    top,base,back2=calc(test,h,times)
    write(out,[dict(sample=test['sample'],time_s=t0,surface_C=s,base_C=i,back_C=u,h_fit=h,training_back_rmse_C=res.fun**.5,
               switch_off_s=end,training_sample=fit['sample']) for t0,s,i,u in zip(times,top,base,back2)])
    print('Fitted h in W/m2/K and training cooling RMSE in C',h,res.fun**.5)
    return h
def score(pred,withheld):
    p,r=read(pred),read(withheld)
    t,s,b=loadobs(r)
    tt,ss,bb=loadobs(p)
    require(p[0]['sample']==r[0]['sample'] and p[0]['training_sample']!=r[0]['sample'] and tt[0]<=t[0] and tt[-1]>=t[-1] and t[0]<float(p[0]['switch_off_s'])<t[-1],'Use withheld measurements spanning the end of the exposure inside predicted times')
    result=[]
    for name,y,yhat in [('surface',s,ss),('back',b,bb)]:
        pred=np.interp(t,tt,yhat)
        err=pred-y
        result.append((name,float(np.sqrt(np.mean(err**2))),float(pred.max()-y.max()),float(np.mean(err))))
    print('Withheld RMSE, peak error at sampled times and bias in C',result)
    return result
def check():
    # Synthetic unit test only. Use a different grid for data generation.
    with TemporaryDirectory() as d:
        plan,training,out,held=[Path(d)/x for x in ['plan','fit','output','held']]
        a=dict(sample='synthetic1',role='fit',film_um=200,silica_mm=1,radius_mm=5,peak_W_cm2=3.5,duration_s=60,ambient_C=25,R=.05,T=.60,cool_s=30)
        b=dict(a,sample='synthetic2',role='test',film_um=100,T=.755)
        write(plan,[a,b])
        for r,t,f in [(a,np.linspace(60,81,22),training),(b,np.linspace(0,90,91),held)]:
            y=calc(r,250,t,24,96)
            write(f,[dict(sample=r['sample'],time_s=t0,surface_C=s,back_C=z) for t0,s,z in zip(t,y[0],y[2])])
        h=predict(plan,training,out)
        assert abs(h-250)<1
        assert max(row[1] for row in score(out,held))<.05
        try:score(out,training)
        except ValueError:pass
        else:raise RuntimeError('Training observations entered scoring')
if __name__=='__main__':{'predict':predict,'score':score,'check':check}[sys.argv[1]](*sys.argv[2:])
