"""Run the three additional Study 16 cells with Microsoft MPI."""
from pathlib import Path
import concurrent.futures
import os
import subprocess
import sys
import zipfile
import shutil

HERE = Path(__file__).resolve().parent

def launch(seed):
    folder = root / f"{seed}_1.0"
    folder.mkdir(parents=True, exist_ok=True)
    if (folder / "flux_thermo.dat").exists():
        raise FileExistsError(f"Use a fresh run directory to protect {folder}")
    with zipfile.ZipFile(HERE / "starts.zip") as archive:
        for name in ("packed.restart", "pairs.in", "BNC.tersoff"):
            with archive.open(f"{seed}_1.0/{name}") as src, (folder / name).open("wb") as dst:
                shutil.copyfileobj(src, dst)
    shutil.copy(HERE / "in.spectra", folder)
    with (folder / "screen.txt").open("w") as log:
        subprocess.run(["mpiexec", "-n", "6", exe, "-log", "lammps.log", "-in", "in.spectra",
                        "-var", "seed", str(seed), "-var", "scale", "1.0"],
                       cwd=folder, env=dict(os.environ, OMP_NUM_THREADS="1"),
                       stdout=log, stderr=subprocess.STDOUT, check=True)
    print(seed, "finished", flush=True)

if __name__ == "__main__":
    exe = str(Path(sys.argv[1]).resolve())
    root = Path(sys.argv[2]).resolve()
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(launch, [94603,39317,50021]))
