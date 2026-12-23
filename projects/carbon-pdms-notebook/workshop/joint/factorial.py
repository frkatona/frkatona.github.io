"""Verify the four archived heated branches and independently compute additive interactions."""
import csv,io,json,hashlib
from pathlib import Path
from zipfile import ZipFile
import numpy as np
root=Path(__file__).resolve().parents[2]/'results'
dest=root/'joint'
jobs=[('matched','drive',100,100),('damping','weak',500,100),('cold','cold',100,500),('joint','joint',500,500)]
seeds=['94603','39317','50021']
keys=[(s,i) for s in seeds for i in range(4)]
archives={}
def rows(name):
    with name.open() as f:return list(csv.DictReader(f))
def save(fn,x):
    with (dest/fn).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(x[0]));w.writeheader();w.writerows(x)
def recheck():
    hashes={}
    for folder,tag,hot,cold in jobs:
        with ZipFile(root/folder/'runs.zip') as z:
            for s,i in keys:
                key=s+'_'+str(i)+'_'+tag+'/'
                def raw(fn):return z.read(key+fn)
                rec=json.loads(raw('done.json'))
                log=raw('lammps.log').decode(errors='replace').splitlines()
                assert f"fix hot sheet langevin 350 350 {hot} {rec['hotseed']} tally yes" in log
                assert f"fix sink coldpoly langevin 300 300 {cold} {rec['coldseed']} tally yes" in log
                force=raw('forces.dump').decode().splitlines()
                state=np.loadtxt(force[9:9+1809])
                size=[float(v.split()[1])-float(v.split()[0]) for v in force[5:8]]
                fp=(hashlib.sha256(state[:,:8].tobytes()).hexdigest(),rec['sha256']['start.restart'],
                    rec['hotseed'],rec['coldseed'],rec['ranks'],rec['steps'],*size)
                assert hashes.setdefault((s,i),fp)==fp
                f=np.loadtxt(io.BytesIO(raw('flux.dat')))
                e=np.loadtxt(io.BytesIO(raw('energy.dat')))
                p=np.load(io.BytesIO(raw('series.npz')))['profile'] if tag=='drive' else np.load(io.BytesIO(raw('profile.npy')))
                assert len(f)==800 and len(p)==len(e)==801 and np.all(np.ptp(e[:,4:],axis=0)>0)
                assert np.all(np.diff(e[:,0])==400) and np.array_equal(e[1:,0],f[:,0])
                archives[s,i,tag]=(f,e,p,2*size[0]*size[1]*1.e-20)
def analyze(group,lo,hi,label):
    out=dict(group=label,n=len(group),start_ps=lo,stop_ps=hi)
    a,b=int(lo*10),int(hi*10)
    for folder,tag,_,_ in jobs:
        Q=D=L=U=V=S=H=0.
        for cell,i in group:
            f,e,p,area=archives[cell,i,tag]
            step=np.diff(e[a:b+1,0])*.25e-15
            J=4184/6.02214076e23
            Q+=np.dot(f[a:b,3],step)*J*1e12
            D+=np.dot(f[a:b,1]-f[a:b,2],step)
            L+=np.dot(p[a+1:b+1,0]-p[a+1:b+1,1],step)
            _,u,v,_,h,sink=(e[b]-e[a])*J
            U+=u;V+=v;S+=sink;H+=h
        assert D>0 and L>0
        t=len(group)*(hi-lo)*1.e-12
        for k,v in [('G',Q/(area*D*1e6)),('local',Q/(area*L*1e6)),('flux_GW_m2',Q/(area*t*1e9)),
                    ('gap_K',D/t),('heat_aJ',Q*1.e18),('sink_aJ',S*1.e18),('polymer_aJ',V*1.e18),
                    ('from_hot_aJ',(H-U)*1.e18),('from_cold_aJ',(S+V)*1.e18)]:
            out[k+'_'+tag]=v
    for k in ('G','local','flux_GW_m2','gap_K'):
        A,B,C,D=[out[k+'_'+tag] for _,tag,*_ in jobs]
        out[k+'_additive']=B+C-A
        out[k+'_interaction']=(D-C)-(B-A)
        out[k+'_hot_change_at_cold500']=D-C
        out[k+'_cold_change_at_hot500']=D-B
        out[k+'_ratio_of_ratios']=(D/C)/(B/A)
    return out
def main():
    recheck()
    windows=[];pairs=[];omits=[]
    for label in seeds+['pooled']:
        part=keys if label=='pooled' else [k for k in keys if k[0]==label]
        for a,b in [(0,10),(0,20),(0,40),(40,80),(0,80)]:
            row=analyze(part,a,b,label)
            for folder,tag,*_ in jobs[1:]:
                ref=next(r for r in rows(root/folder/'windows.csv') if r['cell']==label and int(r['start_ps'])==a and int(r['stop_ps'])==b)
                for k,suff in [('drive','100'),(tag,'500')]:
                    assert abs(row['G_'+k]-float(ref['G_phase_'+suff]))<1.e-7
                    assert abs(row['local_'+k]-float(ref['G_local_'+suff]))<1.e-7
            windows.append(row)
    for s,i in keys:
        r=analyze([(s,i)],0,80,s)
        r['split']=i+1
        r['overlap_frames']=sum(int(np.count_nonzero(archives[s,i,k][2][1:,21])) for _,k,*_ in jobs)
        pairs.append(r)
    for j,names in enumerate((seeds,range(4))):
        for q in names:omits.append(analyze([k for k in keys if k[j]!=q],0,80,'omit '+(q if j==0 else 'split '+str(q+1))))
    keep=[k for k,r in zip(keys,pairs) if not r['overlap_frames']]
    if keep:omits.append(analyze(keep,0,80,'no near sink'))
    save('factorial.csv',windows);save('factorial_pairs.csv',pairs);save('factorial_omissions.csv',omits)
    for r in windows:
        if r['group']=='pooled' or (r['start_ps']==0 and r['stop_ps']==80):
            print(r['group'],r['start_ps'],r['stop_ps'],*(round(r[k],3) for k in ['G_drive','G_weak','G_cold','G_joint','G_interaction','local_interaction']))
if __name__=='__main__':main()
