"""Check all 24 matched LAMMPS measurements and the historical phase baseline."""
from pathlib import Path
import csv,io,json,tempfile
from zipfile import ZipFile
import numpy as np
from run import sha, SEEDS, HERE
from extract import DEST, frames, direct, profile
from analyze import load, conversion, integrate, curve, old_data

def rows(file):
    with file.open() as stream:return list(csv.DictReader(stream))

def check():
    records=load()
    cond,_=old_data()
    maxerr=0
    with tempfile.TemporaryDirectory() as d, ZipFile(HERE/'starts.zip') as start, ZipFile(DEST/'runs.zip') as raw:
        folder=Path(d)
        for s in SEEDS:
            baseline=[r for r in rows(HERE/'previous.csv') if int(r['seed'])==s and r['from_ps']=='0' and r['to_ps']=='220'][0]
            temp=[float(r['sheet'])-float(r['polymer']) for r in rows(HERE/'phase_means.csv') if int(r['seed'])==s]
            power=[float(r['power_kcal_mol_ps']) for r in rows(DEST.parent/f'spectra/blocks_{s}.csv')]
            assert len(temp)==len(power)==44
            coeff=conversion(float(cond[s]['face_area_A2']))
            assert np.isclose(coeff*np.sum(power)/np.sum(temp),float(baseline['sustained_phase_G']))
            assert np.isclose(float(baseline['release_G']),float(cond[s]['G']))
            pairs=start.read(f'{s}/pairs.in')
            (folder/'pairs.in').write_bytes(pairs)
            cold=np.loadtxt(HERE/f'cold_{s}.dump',skiprows=9)[:,0].astype(int)-1
            for i in range(4):
                matched=[]
                for b in ['drive','release']:
                    r=records[s,i,b]
                    name=f'{s}_{i}_{b}'
                    rec=r['meta']
                    marker=json.loads(raw.read(name+'/done.json'))
                    assert all(v==rec[k] for k,v in marker.items())
                    assert sha(pairs)==rec['sha256']['pairs.in']
                    assert sha(start.read(f'{s}/BNC.tersoff'))==rec['sha256']['BNC.tersoff']
                    assert 'Total wall time:' in raw.read(name+'/lammps.log').decode(errors='replace')
                    f=folder/'forces.dump'
                    f.write_bytes(raw.read(name+'/forces.dump'))
                    boundary=list(frames(f,11))
                    assert len(boundary)==2
                    matched.append(boundary[0][2][:,:8])
                    assert sha(matched[-1].tobytes())==rec['state_hash']
                    for j,(step,L,atoms) in enumerate(boundary):
                        err=direct(folder,atoms,L)
                        assert err<.005 and abs(err-rec['force_errors'][j])<1.e-8
                        assert np.isclose(np.prod(L[:2]),rec['area_A2'])
                        assert step==j*320000
                        # Check the geometric population and sink IDs at each boundary.
                        selected=atoms[:,[0,1,4,5]].copy()
                        selected[:,3]=0
                        independent=np.array(profile(L,selected,cold))
                        stored=r['profile'][j*800]
                        assert np.allclose(stored[[2,6,8,10,12,14,16,19,20,21,22]],
                                           independent[[2,6,8,10,12,14,16,19,20,21,22]])
                        maxerr=max(maxerr,err)
                    x=integrate([r])
                    assert np.isclose(x['err_sheet']-x['err_polymer'],x['balance'],atol=1.e-4)
                    assert np.isclose(x['transferred_kcal_mol'],curve([r])['Q'][-1])
                    assert np.isclose(coeff*x['transferred_kcal_mol']/80,x['heat_flux_MW_m2'])
                assert np.array_equal(*matched)
    print(f'Verified 12 matched starts, 48 endpoint force records, 24 energy and current tables, and 3 earlier baselines. Max relative force error {maxerr:.3g}.')

if __name__=='__main__':check()
