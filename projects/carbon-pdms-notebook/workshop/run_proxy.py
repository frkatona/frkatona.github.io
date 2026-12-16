"""Run independent Study 4 releases, one single-thread LAMMPS process each.

python run_proxy.py PATH_TO_LMP DATA_FILE OUTPUT_DIRECTORY [--steps 400000] [--workers 32]
                    [--depths 0.0048 0.0060 0.0072] [--seeds ...]

Every (depth, seed) pair gets its own folder eps_DEPTH_seed_SEED holding a copy of DATA_FILE
as proxy.data, SiC.tersoff and in.cooling. Finished runs are skipped, so the command can be
repeated after an interruption.
"""
import argparse
import concurrent.futures
import itertools
import os
from pathlib import Path
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
DEPTHS = ("0.0048", "0.0060", "0.0072")
SEEDS = (87413, 39317, 71293, 50021, 62417, 18859, 94603, 27751,
         33911, 45677, 58831, 61223, 70009, 82463, 90917, 13567)


def finished(folder, steps):
    log, data = folder / "lammps.log", folder / "cooling_release.dat"
    if not (log.exists() and data.exists()) or "Total wall time" not in log.read_text(errors="ignore"):
        return False
    rows = [line for line in data.read_text().splitlines() if line and not line.startswith("#")]
    return len(rows) == steps // 100


def run(engine, data, output, depth, seed, steps):
    dst = output / f"eps_{depth}_seed_{seed}"
    if finished(dst, steps):
        return f"Already finished {dst.name}"
    dst.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(data, dst / "proxy.data")
    for name in ("SiC.tersoff", "in.cooling"):
        shutil.copyfile(HERE / name, dst / name)
    cmd = [engine, "-in", "in.cooling", "-var", "eps_cross", depth, "-var", "seed", str(seed),
           "-var", "steps", str(steps), "-var", "tag", "release", "-log", "lammps.log", "-screen", "screen.txt"]
    subprocess.run(cmd, cwd=dst, env=dict(os.environ, OMP_NUM_THREADS="1"), check=True)
    return f"Finished {dst.name}"


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("engine", type=Path)
    parser.add_argument("data", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--steps", type=int, default=400000)
    parser.add_argument("--workers", type=int, default=9)
    parser.add_argument("--depths", nargs="+", default=list(DEPTHS))
    parser.add_argument("--seeds", nargs="+", type=int, default=list(SEEDS))
    args = parser.parse_args()
    engine, data, output = (str(args.engine.resolve()), args.data.resolve(), args.output.resolve())
    output.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(data, output / "proxy.data")
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        jobs = [pool.submit(run, engine, data, output, d, s, args.steps)
                for s, d in itertools.product(args.seeds, args.depths)]
        for job in concurrent.futures.as_completed(jobs):
            print(job.result(), flush=True)


if __name__ == "__main__":
    main()
