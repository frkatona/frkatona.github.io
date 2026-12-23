# Study 16 · Weakening the polymer heat sink

The [protocol](PROTOCOL.md) records the question and choice of controls before production. The only thermostat change in the new trajectories is the cold damping time from 100 to 500 fs. All starts come from the 100/100 fs drive. Each 80 ps switch is a separate trajectory. Do not concatenate the new endpoints into a 320 ps trace. Treat the four starts in a cell as related.

## Verify the results

In the extracted notebook's workshop directory, with Python 3, NumPy, SciPy and Matplotlib, run

```text
python matched/verify.py
python cold/compare.py
python cold/figure.py
```

The first command checks the existing 100/100 fs drives and free releases. The second checks hashes, initial states, force sums, energy grids, temperature profiles, MPI ranks, seeds and bath settings, then rebuilds the five tables in results/cold. The figure uses these tables. For the companion test with only the hot bath weakened, see [damping](../damping/README.md).

## Generate new trajectories

Use a fresh working copy, a compatible LAMMPS executable and an empty run directory outside this notebook. The commands below replace the cold archive in the working copy. The discussion records the original calculations.

```text
python cold/launch.py C:/path/to/lmp.exe RUN_ROOT --jobs 3
python cold/compare.py RUN_ROOT
python cold/figure.py
```

Production used LAMMPS 22 July 2025 Update 4 for Windows with Microsoft MPI, three jobs at six ranks per job, and one thread per rank. See [the base protocol](../matched/README.md) for restart requirements. The first starting states come from matched/starts.zip. Later states use the corresponding original drive endpoint in results/matched/runs.zip. Random seeds match across settings. Divergent trajectories and processor assignment can change the subsequent random forces.

## Read the evidence

- windows.csv contains one row per cell and a pooled row for each interval. Use start_ps = 0 and stop_ps = 80 for the primary endpoint. Conductance is total signed heat divided by two projected faces and the sum of integrated temperature gaps. G_phase uses the whole polymer and G_local uses atoms within 5 Å. Subscripts 100 and 500 specify only cold damping.
- pairs.csv gives the 12 individual comparisons. omissions.csv drops one preparation or one split in turn. If any sink atom enters the near region in either heated branch, an extra row drops all affected pairs from both settings.
- running.csv gives cumulative results once per picosecond. “off” denotes the older free releases. Mean Q and D refer to a single trajectory averaged across starts.
- checks.csv gives per-run diagnostics. Energy entries use kcal per mole of simulated cells. Compare interfacial work with sheet input less sheet storage, and with PDMS storage plus sink withdrawal. The endpoint error uses the larger absolute discrepancy divided by the magnitude of transferred heat.
- runs.zip preserves logs, work and temperature records, phase energies, end restarts, boundary force dumps, settings and compact spatial profiles. Full per-atom snapshots at every intermediate time remain in the original local work directory. The packaged profiles retain the counts and kinetic-energy sums needed for the published checks.
