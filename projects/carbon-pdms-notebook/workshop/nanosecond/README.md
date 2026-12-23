# Study 19 · One nanosecond of driven carbon–PDMS heat flow

Study 19 continues all six Study 18 trajectories. The first 360 ps are already counted in each 1 ns duration. New dynamics amount to 640 ps × 6 = 3.84 ns. PROTOCOL.md records the hypotheses, literature basis, window choices and checks before analysis. The guide contains the results.

## Recreate the analysis

From the extracted workshop directory run the following commands on a working copy in the same Python environment as Study 18.

    python nanosecond/evaluate_ns.py
    python nanosecond/plots_ns.py
    python nanosecond/verify_ns.py

The independent check differences the energy counters separately within each segment before pooling. This avoids carrying offsets over the restart and verifies the main calculation by a second route.

The scripts use the previous study’s archived 360 ps segment, the original parameters from interface, the two-face heat estimator from distance, the cross-force calculation in matched and the new observations.zip inside results/nanosecond. They require Python, NumPy, SciPy and Matplotlib. No simulation executable is needed to rebuild the figures or tables. Keep the directory structure intact. The scripts write to results/nanosecond.

## Recreate the dynamics

Use a fresh, short path RUNS and an MPI-enabled LAMMPS executable LMP compatible with the archived binary restarts. Use the same software versions, packages and MPI layout described in distance/README.md. Allow about 15 GB of disk space for the six full velocity dumps, plus a few GB for checkpoints and archive processing. The launcher submits six concurrent jobs, each with three MPI ranks. It asks Windows to stay awake only during the computation. The series is deterministic only to the extent that software, floating point reductions and task layout are identical.

    python nanosecond/run_ns.py LMP RUNS
    python nanosecond/run_ns.py LMP RESUMED 720 RUNS
    python nanosecond/archive_ns.py 360=RUNS 720=RESUMED
    python nanosecond/evaluate_ns.py
    python nanosecond/plots_ns.py
    python nanosecond/verify_ns.py

The original jobs stopped during the second window. We resumed all six from the latest common checkpoint at 720 ps (step 2,880,000). The two launches above use separate empty directories. If you let the first command finish, the archive still ignores everything past 720 ps in RUNS. Allow about 25 GB for this route. For a new uninterrupted comparison omit the second launch and the 720=RESUMED argument. That generates a different realization. The original pre-run protocol carries the working heading Study 18 because this experiment began as a continuation of that study.

Each 360 ps restart is checked against the recorded hash. Input extension/in.extend retains the original timestep, box, interactions, 350/300 K set points, 100 fs damping and two-face geometry. It chooses the cooled group by distance every 2 fs. Each job contributes 2,560,000 steps of 0.25 fs, with 1,440,000 before the interruption and 1,120,000 after it. A Langevin restart starts a new random sequence. The seeds are 12,000,000 + 10,000 × start time in ps + parent ID for the hot bath and 25,000,000 + 10,000 × start time in ps + parent ID for the sink. Membership differences mean paired seeds need not produce identical forces on corresponding particles. See https://docs.lammps.org/fix_langevin.html.

Checkpoints are saved every 20 ps. In case of an interruption use a new directory, retain the last common complete checkpoint and specify its time in ps and its source directory as the extra arguments to run_ns.py. Supply consecutive time=directory arguments to archive_ns.py for a recovered job. In an interrupted first segment, the ledger and log are truncated to the checkpoint and the next segment starts with zeroed thermostat counters. The reader verifies the boundary, offsets only those counters and drops the duplicated frame. Document any restart inside a measurement interval.

## Archive

The portable archive contains the actual final restart files, input digests, launch settings, LAMMPS logs, work and phase energies, flux series, compact thermometry and all 20 ps force snapshots. The full atomic contact dumps stay locally in RUNS. The thermometry array is defined in extension/README.md. Its sixth column counts PDMS atoms less than 5 Å from the periodic mean sheet plane. We include all hydrogen atoms and divide by twice the projected area in nm². Contact density is an areal count. Polymers with different composition cannot be directly compared using this count.

The LAMMPS force/tally warnings in this hybrid model motivate direct reconstruction of every cross-phase Lennard-Jones pair force in the saved snapshots. We use the standard box pressure tensor via thermo keywords pzz, pxx and pyy, independently of force/tally. See https://docs.lammps.org/compute_pressure.html. Pzz is a whole-system diagnostic, not a local contact force. No applied pressure was varied during the fixed-volume drive.

## Results dictionary

- windows.csv contains 360–680, 680–1,000 and combined 360–1,000 ps results for each branch and the near and far pools. The last interval overlaps the first two. blocks.csv contains eight contiguous 80 ps estimates and halves.csv gives the 16 nested 40 ps estimates.
- changes.csv gives the signed percentage change when moving from near to far within each family. omit.csv recomputes each aggregate with one parent left out. This is a sensitivity check with only two pairs retained each time.
- comparison.csv gives within-trajectory median absolute storage, median absolute change between halves of each window normalized by full-window G, and median largest change in the four temperatures. It also lists differences between the primary windows. Fields ending in 80 and 320 refer to window length in ps.
- associations.csv reports descriptive Pearson correlations within a trajectory for eight levels and for seven successive changes. Contacts and pressure are compared separately with local G, flux, local temperature difference, local PDMS temperature and whole PDMS temperature. The same local atoms enter the contact count and thermometer. No test of statistical significance is intended.
- The tail_ columns of comparison.csv use 760–1,000 ps. This additional check excludes the 80 ps block spanning the interruption. Compare it with the complete second window to assess sensitivity to that block. It cannot reconstruct the uninterrupted trajectory.
- checks.csv records restart agreement, maximum relative error between independently computed and reported forces, frame and overlap counts, wall time, and SHA-256 hashes. Seconds refer only to the final launch starting at timed_from_ps. Counts of force frames and masks include each boundary once, even though both copies were checked.

All G values use MW m⁻² K⁻¹. Flux is in GW m⁻², energy in aJ, pressure in atm, temperatures in K and distances in Å. Heat is positive from sheet to PDMS. Negative storage means that PDMS released some of its prior energy. End-point energy fluctuations can dominate fractional storage if heat transfer is small. Empty ratios indicate undefined estimates. A difference between two 320 ps values is not an independent replicate. Only the three starting packings supply independent pairs.
