"""python bulk.py LMP PATH_TO_BENCHMARK RUN_DIRECTORY"""
from pathlib import Path
import hashlib,os,subprocess,sys,time
exe,root,out=[Path(x).resolve() for x in sys.argv[1:]]
raw=(root/'input/density_HeatCapacity_IsothermalCompressibility/eq.data').read_bytes()
assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()=='b2fc3f04b813c06c3eb9e06c9d1eedf46c921fdd'
for scale in ['1.02','0.98']:
    d=out/scale
    d.mkdir(parents=True,exist_ok=True)
    if (d/'screen.log').exists() and 'Total wall time:' in (d/'screen.log').read_text():continue
    print('starting',scale,time.strftime('%H:%M:%S'),flush=True)
    with (d/'screen.log').open('w') as f:
        p=subprocess.run(['mpiexec','-n','5',str(exe),'-var','root',root.as_posix(),'-var','scale',scale,'-in',str(Path(__file__).with_name('in.recovery').resolve())],cwd=d,env=dict(os.environ,OMP_NUM_THREADS='1'),stdout=f,stderr=subprocess.STDOUT)
    if p.returncode:raise RuntimeError((d/'screen.log').read_text()[-850:])
    print('done',scale,time.strftime('%H:%M:%S'),flush=True)
