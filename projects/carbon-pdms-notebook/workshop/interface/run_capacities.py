"""python run_capacities.py PATH_TO_LMP RUN_DIRECTORY [--expect N] [--workers N]; uses packed.restart per cell.

Can start alongside run_interface.py: each cell is queued once its packed.restart is complete.
"""
import argparse
import concurrent.futures
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

def run(engine,parent,target):
    folder=parent/f'cap{target}'
    if (folder/'lammps.log').is_file() and 'Total wall time' in (folder/'lammps.log').read_text():
        print('Skipping finished',folder.name,parent.name,flush=True); return
    folder.mkdir(exist_ok=True)
    for name in ['pairs.in','BNC.tersoff','packed.restart']:
        shutil.copyfile(parent/name,folder/name)
    shutil.copyfile(Path(__file__).with_name('in.capacity'),folder/'in.capacity')
    cmd=[engine,'-in','in.capacity','-var','scale',parent.name.split('_')[1],'-var','target',str(target),
         '-screen','screen.txt','-log','lammps.log']
    p=subprocess.run(cmd,cwd=folder,env=dict(os.environ,OMP_NUM_THREADS='1'))
    if p.returncode: raise RuntimeError(folder.as_posix()+' '+(folder/'screen.txt').read_text()[-500:])
    print('Finished',folder.name,parent.name,flush=True)

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('engine',type=lambda s:Path(s).resolve()); cli.add_argument('root',type=lambda s:Path(s).resolve())
    cli.add_argument('--expect',type=int,default=6,help='number of trajectory folders to wait for')
    cli.add_argument('--workers',type=int,default=6)
    a=cli.parse_args()
    engine,root=a.engine,a.root
    while len(list(root.glob('*_*')))<a.expect: time.sleep(4)
    cells=sorted(root.glob('*_*'))
    assert len(cells)==a.expect
    with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as pool:
        futures=[]
        while cells:
            for parent in cells[:]:
                if (parent/'screen.txt').exists() and 'ERROR' in (parent/'screen.txt').read_text():
                    raise RuntimeError('Parent trajectory failed: '+str(parent))
                log=parent/'lammps.log'
                if (parent/'packed.restart').is_file() and log.is_file() and 'fix hot sheet' in log.read_text():
                    futures.extend(pool.submit(run,engine,parent,t) for t in [270,330])
                    cells.remove(parent)
            if cells: time.sleep(4)
        for f in concurrent.futures.as_completed(futures): f.result()
