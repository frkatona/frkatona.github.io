# Study 21 | Reciprocal cooling switches

Read PROTOCOL.md for the decisions taken before the new runs. Study 20 controls had already been measured when the protocol was written. Only the switched arms are new. All labels below refer to the location of the sink in the polymer. The clock starts at the 1 ns endpoint of Study 19, not the end of Study 20.

## Rebuild the results

Use a working copy of the extracted notebook. From the workshop directory, run the following with Python 3, NumPy, SciPy and Matplotlib. Keep assertions enabled. No LAMMPS executable is needed for this step.

    python crossover/evaluate_cross.py
    python crossover/verify_cross.py
    python crossover/plot_cross.py

The evaluation reads the new and control observations, checks the starting snapshots against Study 19, confirms all 72 reported individual control windows from Study 20, and independently reconstructs carbon–polymer forces every 20 ps. It reuses the Study 18 force and signed heat routines and the Study 20 stability tests. The verification script computes heat, area and temperature integrals from raw records by a second route. The plotting script builds all five graphics.

## Repeat the dynamics

Use a short empty RUNS path with at least 10 GB free and the MPI-enabled LAMMPS executable LMP described in Study 18. This launches only the new arms. To repeat the controls, follow branches/README.md first. Preserve a copy of the original observations. Binary restarts and individual trajectories depend on the numerical environment.

    python crossover/run_cross.py LMP RUNS --check
    python crossover/run_cross.py LMP RUNS
    python crossover/archive_cross.py RUNS
    python crossover/evaluate_cross.py
    python crossover/verify_cross.py
    python crossover/plot_cross.py

The launcher submits up to six jobs at once, each with three MPI ranks and one thread per rank. It requests that Windows stay awake for the computation. Already completed directories are checked and skipped. If interrupted, set the partial job folder aside and rerun that branch from the original state. Do not resume it with a new stream mid-window. The hot and cold seeds are copied from the exact matching Study 20 control. See https://docs.lammps.org/fix_langevin.html for restart behavior.

A job named near_94603_r1 in the crossover archive means a near history for parent 94603 and replica 1, switched to far. Its partner in the branches archive keeps the near sink. The start bytes are archived under nanosecond. The new observations archive retains the per-run manifest, final restart, power, energy ledger, LAMMPS log, compact thermometry and five force frames. The full atomic thermometry stays in RUNS. The compact columns are defined in extension/README.md. The new archive is built only after verifying the original spatial masks and kinetic energies. All other input files and parameter values are unchanged within each pair.

## Reading the six CSV files

- checks.csv contains 48 launch records including current zone limits, initial temperatures and populations, seed assignments, digests, force comparisons, restart discrepancies and timings. Rows with history equal to mode are Study 20 controls.
- windows.csv contains every trajectory over the full 80 ps, the two 40 ps halves and four 20 ps blocks. Time is absolute in ps. The positive field checks the signs of transferred heat and local temperature drop. Signed flows are retained. The flags column is filled for 80 and 40 ps only, using the half-window tests in PROTOCOL.md. A 20 ps row has no stability classification.
- pools.csv contains the same intervals for each history and current sink, and for both histories balanced. Each appears by parent and pooled across parents. Heat and temperature integrals are summed before division. Individual temperature fields are simple means, while temperature gaps use area weights. The field n counts trajectories, not independent packings. Heat is summed over trajectories and both_faces_nm2 is their mean two-face area.
- pairs.csv gives the current far-minus-near comparison within one starting state and matched thermostat seed pair. A percent change divides by the current near value. No inference treats the 24 pairs as independent packings.
- effects.csv contains the four cell estimates. The first letter is the history and the second the current sink. NN and FF are controls. NF and FN are switches. The near_start and far_start columns are NF − NN and FF − FN. The interaction is the second contrast minus the first. The history_near and history_far columns are FN − NN and FF − NF. The old contrast FF − NN compares continuation arms with different histories. The primary current contrast pools both histories at each current location before taking far minus near. For equal exposure and linear quantities such as flux, this equals the mean of the two history-specific differences. For conductances, use the ratio of summed quantities.
- omit.csv repeats the 80 ps balanced contrasts after leaving out each parent in turn. The three overlapping subsets are sensitivity checks.

Fluxes are in GW m⁻², G in MW m⁻² K⁻¹, temperatures in K, lengths in Å, energy in aJ, pressure in atm, time in ps except seconds, and percentage columns in percent. flux_GW_m2 counts heat crossing from the sheet to PDMS. sink_flux_GW_m2 counts heat removed by the cold thermostat, normalized to the same two-face area. Their difference measures polymer storage up to the separately reported cold-side energy discrepancy. Positive storage indicates a net gain of polymer energy and negative storage indicates release. Small signed transfers can inflate fractional errors. Empty ratios have nonpositive temperature denominators or zero reference values.
