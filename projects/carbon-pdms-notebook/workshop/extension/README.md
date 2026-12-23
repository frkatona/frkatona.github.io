# Study 18 · Extending the six thick trajectories to 360 ps

## Reanalysis

From the extracted workshop directory, use the same environment as Study 18. Make a copy if you want to preserve the existing outputs.

    python extension/measure.py
    python extension/plot.py

The procedure reads results/distance/observations.zip, results/interface/raw_runs.zip and results/extension/continuations.zip. The first contains the 100 ps endpoints. The second supplies the original interaction parameters. The last contains both baths’ energy records, signed heat currents, every 20 ps force snapshot, final restart states, inputs metadata, compact thermometry and LAMMPS logs. Code in distance and matched supplies the existing estimator and independent pair-force calculation. The same Python, NumPy and Matplotlib versions as the original run give the most directly comparable outputs.

## Running the dynamics again

Use a fresh directory RUNS and the same MPI-enabled LAMMPS executable LMP as in distance/README.md. The script uses six concurrent jobs with three MPI ranks apiece. The one-picosecond test has its own directory and is excluded from analysis.

    python extension/extend.py LMP RUNS --test
    python extension/extend.py LMP RUNS
    python extension/resume.py LMP RUNS RECOVERED 140
    python extension/resume.py LMP RECOVERED FINAL 180
    python extension/segments.py 100=RUNS 140=RECOVERED 180=FINAL
    python extension/measure.py
    python extension/plot.py

Two interruptions during conditioning led to shared restarts at 140 and 180 ps. The archived logs of the first two segments are truncated at those checkpoints. Each 140 and 180 ps restart is also saved in results/extension/continuations.zip under the corresponding branch in 100/end.restart and 140/end.restart, respectively. For the protocol above, each of the first two production jobs only needs to reach its respective checkpoint and flush the corresponding outputs. Running the full commands is also valid. No data from the superseded branches after their checkpoints enter the analysis. For a fresh one-segment comparison use only extend.py followed by python extension/segments.py 100=RUNS in a separate copy.

The 100 ps endpoint of each preparation and cooling geometry is checked by SHA-256 against its archived record. We retain atom coordinates, velocities, interaction parameters, timestep, box, cooling bands and integration step. A spatial mask updated every 2 fs tracks the sheet. The Langevin random number state does not persist across restart. We use unused seeds 600000 + family ID and 800000 + family ID for hot and cold baths, respectively. At 140 ps we use 2400000 + family ID and 7400000 + family ID. At 180 ps we use 2800000 + family ID and 7800000 + family ID. A near and far pair share seeds. Group membership can change the assignment of random forces to specific atoms. These are statistical continuations, so exact replay of an uninterrupted random sequence is impossible. Each segment begins with zeroed bath ledgers. The analysis offsets these counters by their preceding terminal values within the extension, checks positions, velocities, temperatures and energies at all restart boundaries, and drops duplicate frames. Both primary measurement windows fall within the same uninterrupted segment.

Full contact dumps and periodic recovery checkpoints stay in the local RUNS directory. The smaller portable archive retains all final restarts, a 0.1 ps thermal series and 14 force snapshots per branch, including both endpoints. The original LAMMPS TALLY warnings for a hybrid force field persist. We compare only the carbon–polymer pair interactions to independent Lennard-Jones force sums under periodic boundary conditions and compare heat with two bath energy balances. Sheet many-body and intrapolymer terms are internal to their respective phases.

## Files and conventions

- PROTOCOL.md fixes the measurement intervals and checks. The two 80 ps windows are the primary tests. The 160 ps row is an overlapping sensitivity analysis.
- windows.csv gives individual and pooled estimates. Positive heat enters PDMS. Storage equals the change in PDMS energy divided by signed interfacial heat. It may be negative when previously stored heat leaves the polymer. Energy errors are relative to signed interfacial heat.
- halves.csv gives the four successive 40 ps pieces used to test each 80 ps interval. blocks.csv includes additional conditioning and both measurement windows in 10 ps blocks. Short intervals may have very small net heat or a reversed temperature difference. Empty conductances indicate a nonpositive temperature difference.
- contrasts.csv gives changes on moving the cooling zone from near to far within a family. Relative differences are percentages of the near value. Storage differences use percentage points.
- checks.csv records agreement at the restart after wrapping coordinates across periodic boundaries, maximum relative force discrepancies, sampled masks, compute time from the last restart and hashes. The 100 ps boundary is shared with the original run. No claim applies to unsampled frames.
- thermometry.npy contains step, raw sheet, local, sink and all-PDMS temperatures, local and sink populations, minimum, mean and maximum sink distances, sheet height spread, overlap count, then two pairs of values for sheet and local PDMS respectively. Each pair contains the collective kinetic energy expressed as a temperature sum and the corrected temperature. Distances are in Å and temperatures in K.

To check sensitivity to collective motion, we subtract each group’s instantaneous translational kinetic energy using its total mass and momentum. We divide twice the residual energy by (3N − 3) kB for the current membership. The uncorrected value uses 3N. This changes the denominator only. It does not correct the signed energy flux for advection. A small difference bounds this thermometer effect only. The local group includes all PDMS atoms within 5 Å of the periodic mean sheet plane. G is in MW m⁻² K⁻¹ and heat flux in GW m⁻² across two faces. The three parent preparations are the independent units.

## Sources

Study 18 includes the physical motivation and journal references. See also the LAMMPS documentation on [Langevin restart behavior](https://docs.lammps.org/fix_langevin.html), [group translation](https://docs.lammps.org/compute_temp_com.html) and [dynamic groups](https://docs.lammps.org/group.html).
