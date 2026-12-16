# Study 16 • Hot thermostat damping

The [decision record](PROTOCOL.md) describes the design before launch. The experiment compares 12 existing 100 fs heated trajectories with 12 new branches at 500 fs. The existing 12 free releases provide context. All energies are classical LAMMPS quantities in real units.

## Verify and reproduce the analysis

From the extracted notebook's workshop directory, run the following with Python 3, NumPy, SciPy and Matplotlib. Keep the matched, interface and damping folders together. These commands use the saved observations and require no MD executable.

```text
python matched/verify.py
python damping/compare.py
python damping/figure.py
```

The first check covers the archived 100 fs branches and releases. The second compares the input files, thermostat settings in each log, random seeds, MPI rank count, restart hashes, coordinates, velocities, phase energies and direct forces at the boundaries. It also compares the recomputed reference estimates with the published numbers and reproduces the five CSV files under results/damping. The third rebuilds the figure.

## Run new dynamics

Use a working copy of the notebook and a fresh RUN_ROOT outside it. The compare command with a run folder replaces the new damping measurements in that copy. The reference branches remain unchanged. The report text describes the original run.

```text
python damping/launch.py C:/path/to/lmp.exe RUN_ROOT --jobs 3
python damping/compare.py RUN_ROOT
python damping/figure.py
```

The original setup used the Windows MPI build of LAMMPS 22 July 2025 Update 4, Microsoft MPI, three simultaneous jobs and six ranks per job with one thread per rank. Use compatible binary restart support and the same packages as the [matched study](../matched/README.md). The script checks all 12 starting inputs before production. Each start comes from matched/starts.zip or a preceding 100 fs endpoint in results/matched/runs.zip. Seeds and rank count come from the archived manifest. Reused seeds control initialization. New forces and atom migration can change the subsequent noise history.

An initial invocation incorrectly set the drive flag to zero. Both bath work columns stayed zero. That attempt was stopped within the first few picoseconds and excluded. Correct production used a separate folder, the drive flag fixed to one, and the original checkpoints. The production checks require both thermostats to have been active. No portion of the abandoned attempt enters the published archive.

## Interpret the output

- windows.csv aggregates each cell and all cells over 0–10, 0–20, 0–40, 40–80 and 0–80 ps. Start and stop distinguish the two intervals ending at 80 ps. The first four windows are diagnostics. The last is the primary comparison.
- pairs.csv lists individual 80 ps results. Split numbers 1–4 correspond to checkpoint indices 0–3, separated by 80 ps of the original 100 fs drive. Each new branch has its own origin and history. Connecting the 500 fs endpoints would introduce discontinuities.
- omissions.csv recalculates the 80 ps result after leaving out one independently prepared cell or one split index across all three cells. An additional exploratory check excludes both branches of any pair where a cooled polymer atom came within 5 Å of the sheet in either driven trajectory. We added this after observing an overlap in cell 39317. The main comparison includes every pair. These are sensitivity tests. Four related states per cell cannot yield twelve independent observations of packing variation.
- running.csv gives cumulative estimates at 1 ps intervals. The off rows reuse the original thermostat-free releases. mean_Q and mean_D are per-trajectory averages. last_ps_gap_K is the whole-phase gap during the last picosecond of each interval.
- checks.csv gives the two energy accounts, state hashes, force error and run duration. Energy entries use kcal per mole of simulation cells. The total residual is the change of the combined system energy minus hot input plus cold removal. The error columns compare the integrated current with input minus stored sheet energy, or stored polymer energy plus sink removal. The endpoint error percentage uses the larger absolute deviation divided by the magnitude of the integrated heat.
- runs.zip contains the 12 new logs, settings, end restarts, boundary coordinates, velocities and cross forces, primary 0.1 ps means and energy records, compressed frame-level population and temperature summaries and manifest. Full per-atom contact dumps remain in the original run directory. The [matched study](../matched/README.md) defines profile columns and units.

The suffixes 100 and 500 denote hot damping in fs. G is in MW m⁻² K⁻¹. G_phase uses sheet and whole-polymer temperatures after subtracting group translation every 2 fs. G_local and G_raw_phase use snapshot kinetic temperatures every 0.1 ps for the polymer within 5 Å or the whole polymer respectively. Q and D are signed sums across branches. Temperatures and heat flux are averages. The two sheet faces together have area 2A. G_ratio = G₅₀₀/G₁₀₀ = heat_ratio/gap_ratio when the temperature integrals are positive. delta_G is G₅₀₀ − G₁₀₀. Empty estimates mark nonpositive denominators. Multiplying the time-integrated temperature difference by conductance and 2A gives energy in consistent units.
