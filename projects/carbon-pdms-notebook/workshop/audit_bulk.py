"""Usage: python audit_bulk.py path/to/eq.data output_directory"""
import csv
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path
import statistics
import sys


def audit(source, out):
    raw = source.read_bytes()
    blob = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    if blob != 'b2fc3f04b813c06c3eb9e06c9d1eedf46c921fdd':
        raise ValueError("Expected the published equilibrated configuration.")
    length, masses, atoms, velocity = [], {}, {}, {}
    section = ''
    for line in raw.decode().splitlines()[1:]:
        fields = line.partition('#')[0].split()
        if not fields:
            continue
        if fields[0].isalpha():
            section = fields[0]
        elif fields[-1] in ('xhi', 'yhi', 'zhi'):
            length.append(float(fields[1]) - float(fields[0]))
        elif section == 'Masses':
            masses[int(fields[0])] = float(fields[1])
        elif section == 'Atoms':
            aid, chain, kind = map(int, fields[:3])
            xyz = [float(fields[4+i]) + int(fields[7+i])*length[i] for i in range(3)]
            atoms[aid] = chain, masses[kind], xyz
        elif section == 'Velocities':
            velocity[int(fields[0])] = list(map(float, fields[1:4]))
    assert atoms.keys() == velocity.keys() and len(atoms) == 32448
    groups = defaultdict(list)
    for chain, mass, xyz in atoms.values():
        groups[chain].append((mass, xyz))
    total = math.fsum(m for _, m, _ in atoms.values())
    vcm = [math.fsum(atoms[k][1]*v[i] for k,v in velocity.items())/total for i in range(3)]
    mv2 = math.fsum(atoms[k][1]*math.dist(v,vcm)**2 for k,v in velocity.items())
    radii = []
    out.mkdir(exist_ok=True, parents=True)
    with (out/'chains.csv').open('w',newline='') as f:
        w = csv.writer(f)
        w.writerow(['molecule_id','atoms','molar_mass_g_mol','radius_of_gyration_A'])
        for chain, group in sorted(groups.items()):
            mass = math.fsum(m for m,_ in group)
            center = [math.fsum(m*p[i] for m,p in group)/mass for i in range(3)]
            rg = math.sqrt(math.fsum(m*math.dist(p,center)**2 for m,p in group)/mass)
            radii.append(rg)
            w.writerow([chain,len(group),mass,rg])
    summary = dict(source_commit='0053fda8449797e7e2b0790426cfc52dcd023e3e',
                   git_blob=blob, atoms=len(atoms), chains=len(groups), box_lengths_A=length,
                   volume_A3=math.prod(length), density_g_cm3=total/(6.02214076e23*math.prod(length)*1e-24),
                   kinetic_temperature_K=mv2*1e7/(8.31446261815324*(3*len(atoms)-3)),
                   mean_chain_Rg_A=statistics.mean(radii), chain_Rg_SD_A=statistics.stdev(radii))
    (out/'snapshot.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))


if __name__ == '__main__':
    audit(Path(sys.argv[1]), Path(sys.argv[2]))
