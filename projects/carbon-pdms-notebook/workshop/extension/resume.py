"""Restart from a common conditioning checkpoint without changing the original files."""
from extend import *
def recover(name,b,ps=140):
    files,p=prepare(name)
    seed=int(name.split('_')[1])
    files['start.restart']=b
    p.update(steps=(360-ps)*4000,hotseed=1000000+ps*10000+seed,coldseed=6000000+ps*10000+seed)
    return files,p
if __name__=='__main__':
    exe,source,root=[Path(x).resolve() for x in sys.argv[1:4]]
    ps=int(sys.argv[4])
    assert ps in range(120,360,20) and source!=root
    def run(name):
        d=source/name
        b=(d/f'checkpoint.{ps*4000}').read_bytes()
        files,p=recover(name,b,ps)
        for key in ('pairs.in','BNC.tersoff','in.extend'):
            assert files[key]==(d/key).read_bytes()
        assert len(b)==1188156
        if (root/name).exists() and not (root/name/'done.json').exists():raise FileExistsError(root/name)
        launch(root/name,files,exe,3,'in.extend',p)
    with ThreadPoolExecutor(6) as pool:list(pool.map(run,names))
