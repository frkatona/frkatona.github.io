# Study 16 follow-up • Heating and release from one atomic state

Read [PROTOCOL.md](PROTOCOL.md) for the choices recorded before the full simulations. The guide links to the results from Studies 5 and 16. The comparison uses the baseline carbon–PDMS attraction.

## Reproduce the analysis

Run these commands in the extracted notebook's workshop directory with NumPy, SciPy and Matplotlib. The first three commands use the included data. They write the numerical analysis and figures in results/matched.

```text
python matched/verify.py
python matched/analyze.py
python matched/plot.py
```

To rerun the dynamics on Windows with the same resources, use a new folder outside the notebook for RUN_ROOT. This needs the 22 July 2025 Update 4 build of LAMMPS used here or a compatible build, with CLASS2, KSPACE, MANYBODY and TALLY support. Install the MPI runtime matching the executable. The exact restart format depends on the executable. Run in a copy of the notebook if you want to retain the archived results alongside a fresh simulation.

```text
python matched/run.py C:/path/to/lmp.exe RUN_ROOT --ranks 6 --jobs 3
python matched/extract.py RUN_ROOT
python matched/verify.py
python matched/analyze.py
python matched/plot.py
```

The runner reuses a completed calculation only when its inputs, stored settings and final restart hash agree. Keep the same binary when resuming. Each of the 24 branches has 320,000 steps and writes a marker after checking completion and the primary time grids. Three jobs use 18 MPI ranks with one thread each. Changing the decomposition, build or random seeds may change the trajectories. The extractor waits for all 24 before publishing a new archive. The plots and tables are reproducible from the archived measurements. The guide's prose describes the original campaign and should be reassessed if you run new dynamics.

## What is preserved

- starts.zip contains the original Study 16 restart, cross interaction file and carbon potential for each preparation. The next pair uses the preceding drive endpoint. The counter starts at zero on every branch. Internal split numbers 0–3 correspond to splits 1–4 in the tables.
- cold_SEED.dump contains the original cooled atom IDs from each Study 16 restart. The ID list was obtained with the LAMMPS command `write_dump coldpoly custom cold.dump id type z modify sort id` following `read_restart` in real units. previous.csv and phase_means.csv preserve the preceding audit's whole-phase comparison and 5 ps means.
- results/matched/runs.zip contains the original time series of current and phase temperatures (flux.dat), the energy ledger (energy.dat), log, endpoint coordinates, velocities and cross forces (forces.dump), run settings and compact measurements (series.npz) for every branch. It includes the 12 driven endpoints needed for the later pairs. The per-atom contact histories remain in the original local RUN_ROOT. The archive retains their frame-level temperature and population summaries. verify.py checks the endpoint forces directly, the matched physical states and the primary records. Full intermediate profile recomputation requires the contact dumps or fresh dynamics.
- In series.npz the flux columns are step, sheet and polymer temperature in K with the group translation removed, and signed interfacial power in kcal mol⁻¹ ps⁻¹. The ledger columns are step, sheet energy, polymer energy, total energy, hot input and sink removal in kcal mol⁻¹. Flux records cover the preceding 0.1 ps. The ledger and profile arrays include time zero.
- Profile columns are raw sheet temperature, raw near-polymer temperature, near count, whole raw polymer temperature, then seven pairs of count and sum of per-atom kinetic temperatures. Distances in Å from either sheet face use bins [0,4), [4,5), [5,6), [6,8), [8,10), [10,12) and 12 or more. The last five columns give temperature of the original sink atoms, their mean distance from the sheet, fraction in the opposite 3 Å half-slab, count within 5 Å and group size. The release uses these IDs as passive tracers only.

## Reading the numbers

- windows.csv contains the predefined 10, 20, 40 and 80 ps comparisons and the exploratory 1 ps diagnostic. Select split = all to pool within a cell, and cell = pooled for the three-cell descriptive total. Q (transferred_kcal_mol) and the time-integrated temperature difference D (phase_K_ps or local_K_ps) are **sums** over the n trajectories. Mean temperatures, drops and fluxes are **averages**. Each mole refers to a mole of simulated cells. A blank G means D was nonpositive. Signed Q values are retained. The one-face projected area is in Å². All G values are MW m⁻² K⁻¹.
- G_phase uses the whole-phase temperatures sampled every 2 fs. G_local uses the sheet and atoms within 5 Å from the instantaneous sheet plane without subtracting group translation every 0.1 ps, as in the Study 16 replications. G_raw_phase uses that same cadence and kinetic convention with the entire polymer. Comparing G_raw_phase and G_local isolates the spatial choice.
- branches.csv reports all 24 full branches. For each phase, shared interaction energy is divided equally. Q_from_sheet = sheet_input − delta_sheet. Q_from_polymer = delta_polymer + sink_removal. The two errors subtract those values from integrated cross-force work. Balance = delta_total − sheet_input + sink_removal. Energy totals are in kcal mol⁻¹. Short-time endpoint noise and force sampling affect these checks. Two phase estimates share a common energy balance.
- running.csv reports 1 ps increments in the cumulative window. traces.csv shows 0.1 ps time series with **mean** cumulative Q and D per branch. Each curve starts at the split. The running values share all earlier observations. They are a diagnostic, never independent samples.
- drive_drift.csv reports successive windows, halves and the full 320 ps after the original 270 ps of conditioning and measurement. Use drive_start_ps and drive_end_ps for this combined timeline. The start_ps and stop_ps columns describe each component interval. The sum over a cell is a finite-window description even when adjacent windows disagree. omit_one_cell.csv shows the influence of each preparation, without a population confidence interval. omit_one_split.csv repeats the 80 ps totals while dropping one of the four split times across all cells. We added both omission diagnostics to check sensitivity after specifying the main comparison.
- profiles.csv uses the total kinetic temperature divided by the total atom count in each band over all included snapshots. The main contact thermometer instead averages the snapshot means. Fits in fits.csv apply Study 5's zero-offset single exponential to each mean temperature trace, with its original cell capacities. The original releases are rebinned from 0.025 to 0.1 ps. Resolved uses the Study 5 duration rule. An empty G_fit means the fit failed that rule. Passing the rule alone does not validate a single-exponential model.

## Additional diagnostic choices

After launch, before the first cooling trajectory, we added the running 1 ps prefixes, an identical-cadence spatial check, and the position of the original sink atoms. Prefixes show how quickly the initially identical temperatures separate. Selecting individual frames on their later temperature would select on a variable the heat flow itself changes. The time-ordered sink check asks whether a fixed group of atoms still occupies the intended cold region. These diagnostics leave the predefined 80 ps comparison and model unchanged.
