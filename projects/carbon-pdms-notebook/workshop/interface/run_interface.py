"""python run_interface.py PATH_TO_LMP CELL_DIRECTORY RUN_DIRECTORY [--workers N] [--release-steps N]

Runs every preparation listed in CELL_DIRECTORY/geometry.json at each attraction scale.
One single-threaded LAMMPS process per trajectory. Finished trajectories are skipped.
"""
import argparse
import concurrent.futures
import itertools
import json
import os
from pathlib import Path
import shutil
import subprocess

HERE=Path(__file__).resolve().parent
def run(engine,cells,out,seed,scale,steps):
    folder=out/f'{seed}_{scale}'
    if (folder/'final.restart').is_file() and 'Total wall time' in (folder/'lammps.log').read_text():
        print('Skipping finished',folder.name,flush=True); return
    folder.mkdir(parents=True,exist_ok=True)
    for name in ('cell.data','pairs.in'):
        shutil.copyfile(cells/str(seed)/name,folder/name)
    for name in ('BNC.tersoff','in.interface'):
        shutil.copyfile(HERE/name,folder/name)
    cmd=[engine,'-var','seed',str(seed),'-var','scale',str(scale),'-var','release_steps',str(steps),
         '-in','in.interface','-screen','screen.txt','-log','lammps.log']
    proc=subprocess.run(cmd,cwd=folder,env=dict(os.environ,OMP_NUM_THREADS='1'))
    if proc.returncode:
        raise RuntimeError(folder.name+' '+(folder/'screen.txt').read_text()[-500:])
    print('Finished',folder.name,flush=True)
if __name__=='__main__':
    cli=argparse.ArgumentParser()
    for name in ('engine','cells','out'): cli.add_argument(name,type=lambda s:Path(s).resolve())
    cli.add_argument('--scales',type=float,nargs='+',default=[0.8,1.0,1.2])
    cli.add_argument('--workers',type=int,default=6)
    cli.add_argument('--release-steps',type=int,default=160000,help='0.25 fs steps; 320000 = 80 ps')
    a=cli.parse_args()
    geometry=a.cells/'geometry.json'
    seeds=[int(s) for s in json.loads(geometry.read_text())['chains']] if geometry.is_file() else [87413,39317]
    a.out.mkdir(parents=True,exist_ok=True)
    if geometry.is_file(): shutil.copyfile(geometry,a.out/'geometry.json')
    with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as pool:
        tasks=[pool.submit(run,a.engine,a.cells,a.out,s,d,a.release_steps) for d,s in itertools.product(a.scales,seeds)]
        for task in concurrent.futures.as_completed(tasks): task.result()
