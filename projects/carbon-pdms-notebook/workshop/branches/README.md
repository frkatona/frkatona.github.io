# Study 20 | Thermostat replicas

Start in the workshop folder of an extracted copy. The scripts use the archived Study 19 terminal states and the original Study 18 inputs. Keep the relative paths intact. PROTOCOL.md records the decisions made before collecting the 24 branches.

## Rebuild from observations

Use Python 3 with NumPy, SciPy and Matplotlib as in Study 19. No dynamics executable is needed to regenerate the results.

    python branches/measure.py
    python branches/verify.py
    python branches/plot.py

The first command checks all six parent snapshots and all 24 branch starts and independently reconstructs the cross-phase force at five times per branch. The second uses a separate calculation of heat, energy changes, pooled denominators, variance components and contrasts. It also prints the exploratory leave-one-parent-out comparison added after inspecting the results. Do not disable Python assertions. The last command builds the five PNGs. Output goes to results/branches.

## Repeat the simulations

Use an empty RUNS directory on a local disk with at least 10 GB free and a compatible LAMMPS binary LMP with Microsoft MPI as in Study 18. The script runs up to six branches concurrently, each on three ranks with one OpenMP thread per rank. On Windows the launcher requests that the computer stay awake for the run.

    python branches/run_branches.py LMP RUNS --check
    python branches/run_branches.py LMP RUNS
    python branches/archive_branches.py RUNS
    python branches/measure.py
    python branches/verify.py
    python branches/plot.py

The launcher uses parent names in the order specified by extension/extend.py. For job index i starting at 0 (all six cells of replica 1 followed by all six of replica 2, etc.), the seeds are 61000017 + 10007 i and 83000033 + 10009 i. Replica labels are local identifiers. Matching numbers at the two distances have no special pairing. Each trajectory uses the original extension/in.extend, 320,000 steps of 0.25 fs, and one uninterrupted 80 ps interval. After an interruption, preserve any incomplete directory separately and rerun the affected branch from its 1 ns state with the original seeds. Already completed branches are checked and skipped. Langevin restarts do not continue the old random sequences. Software, MPI layout and floating point reduction order can affect individual trajectories.

Archive generation verifies the raw atomic thermometry, membership masks and kinetic energies before saving the compact samples. The archive contains a final binary restart, launch record, LAMMPS log, thermostat and energy ledger, signed power, 16-column thermometry as in extension/README.md and 20 ps force frames for each branch. Initial restart bytes are in results/nanosecond/observations.zip. The full 0.1 ps dumps stay in RUNS.

## Data dictionary

- windows.csv gives individual trajectories, and pools.csv sums heat and area-weighted temperature integrals before division. Each includes 1,000–1,080 ps and the two 40 ps halves. The column n is the number of trajectories contributing. Pooled temperature columns are arithmetic means and gap columns use area weighting. The both_faces_nm2 column gives the mean two-face area. Energy quantities are summed. Flags are defined only on 80 ps rows. Stability thresholds and discussion are in PROTOCOL.md.
- components.csv uses each individual branch as one observation. W is the average sample variance within a starting state and B is the sample variance of the three four-run means, separately at each cooling distance. The signed state variance is B − W/4. Its square root is displayed only for positive estimates. A zero state_sd marks an unresolved component. The relative SDs use the absolute grand arithmetic mean as divisor. Variances carry squared units. Missing ratios lead to a blank decomposition. The method assumes independent, zero-mean branch deviations conditional on state. There are nine within-state and two between-state degrees of freedom per distance.
- contrast.csv reports 100 × (far/near − 1) after pooling by parent or over all three parents. choices.csv reports the same contrast for all 16 branch selections per parent over 80 ps. These comparisons overlap. They are not independent observations.
- checks.csv contains random seeds, hashes, timings, restart discrepancies, force checks and spatial mask counts. A time-zero force frame appears once per branch even when it duplicates a parent configuration.

G is in MW m⁻² K⁻¹. Flux is in GW m⁻², temperature differences in K, pressure in atm, time in ps except seconds, distance in Å, and energy in aJ. The 5 Å contact thermometer uses raw kinetic energy on both faces. The near and far sinks occupy different spatial bands. The fitted quantities apply to the modeled graphene sheet in uncrosslinked PDMS. Four branches from one molecular state do not create four independently packed cells.
