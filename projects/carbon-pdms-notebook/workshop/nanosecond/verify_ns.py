"""Independently check the joins, pooling and diagnostic flags in Study 19."""
from pathlib import Path
from zipfile import ZipFile
import csv
import io
import json
import numpy as np

folder = Path(__file__).resolve().parents[2] / 'results' / 'nanosecond'

def rows(key):
    with (folder / (key+'.csv')).open(newline='') as f:
        return list(csv.DictReader(f))

def check(row, key, expected):
    observed = float(row[key])
    assert np.isclose(observed, expected, rtol=1e-10, atol=1e-10), (key, observed, expected)

def main():
    windows, blocks, halves = map(rows, ['windows', 'blocks', 'halves'])
    assert [len(r) for r in [windows,blocks,halves]] == [24,64,128]
    parents = sorted({r['seed'] for r in windows} - {'pooled'})
    assert len(parents) == 3
    raw = {}
    with ZipFile(folder / 'observations.zip') as z:
        starts = json.loads(z.read('starts.json'))
        for seed in parents:
            for mode in ('near','far'):
                for start,stop in zip(starts,starts[1:]+[1000]):
                    prefix = f'{mode}_{seed}/{start}/'
                    params = json.loads(z.read(prefix+'meta.json'))['params']
                    flux = np.loadtxt(io.BytesIO(z.read(prefix+'flux.dat')))
                    energy = np.loadtxt(io.BytesIO(z.read(prefix+'energy.dat')))
                    temp = np.load(io.BytesIO(z.read(prefix+'thermometry.npy')),allow_pickle=False)
                    # Work with increments inside each segment. No offset or duplicate
                    # boundary removal is necessary when differencing before joining.
                    ticks = np.arange(4000*start+400,4000*stop+1,400)
                    assert all(np.array_equal(ticks, a) for a in (flux[:,0],energy[1:,0],temp[1:,0]))
                    area = 2 * params['LX'] * params['LY'] / 100
                    heat = flux[:,3] * 0.1 * 4184e18 / 6.02214076e23
                    increments = np.diff(energy[:,[1,2,4,5]],axis=0) * 4184e18 / 6.02214076e23
                    local = area * (temp[1:,1]-temp[1:,2])
                    bath = area * (temp[1:,1]-temp[1:,3])
                    data = np.column_stack([heat, increments, local, bath, np.full_like(heat,area)])
                    raw.setdefault((seed,mode),[]).append(data)
    raw = {key:np.vstack(parts) for key,parts in raw.items()}
    def totals(r,lo,hi):
        group = parents if r['seed']=='pooled' else [r['seed']]
        segment = slice(10*(lo-360),10*(hi-360))
        return np.vstack([raw[s,r['mode']][segment] for s in group]).sum(axis=0)
    for r in windows+blocks+halves:
        q,dc,dp,hot,cold,local,bath,area = totals(r,int(r['start_ps']),int(r['stop_ps']))
        for k,x in [('heat_aJ',q),('carbon_aJ',dc),('polymer_aJ',dp),('hot_aJ',hot),('sink_aJ',cold),
                    ('flux_GW_m2',1e4*q/area),('G_local',1e7*q/local),('G_bath',1e7*q/bath),
                    ('stored_pct',100*dp/q),('hot_error_pct',100*(hot-dc-q)/q),
                    ('cold_error_pct',100*(cold+dp-q)/q)]:
            check(r,k,x)
        if 'flags' in r:
            passed = (abs(float(r['stored_pct']))<=10 and abs(float(r['hot_error_pct']))<=5
                      and abs(float(r['cold_error_pct']))<=5 and float(r['half_change_pct'])<=10
                      and float(r['max_drift_K'])<=2 and min(q,local,float(r['early_G']),float(r['late_G']))>0)
            assert passed == (r['flags']=='pass')
    for r in rows('comparison'):
        q,_,_,_,_,local,bath,area = totals(r,760,1000)
        check(r,'tail_G_local',1e7*q/local)
        check(r,'tail_G_bath',1e7*q/bath)
        check(r,'tail_flux_GW_m2',1e4*q/area)
    print('Checked 216 intervals, 88 stability classifications and 8 restart sensitivity estimates.')

if __name__ == '__main__':
    main()
