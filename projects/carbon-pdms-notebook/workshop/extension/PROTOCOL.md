# Study 18 continuation · 19 December 2026

Continue all six thick trajectories from the archived 100 ps endpoint, using three MPI ranks each, unchanged dimensions, interactions, group selection, 350/300 K thermostat targets, 100 fs damping and 0.25 fs steps. Reinitialize both Langevin streams with unused seeds paired by parent. Preserve the timestep and never remap the box. Take 1,040,000 additional steps per trajectory in one continuous run. Retain checkpoints every 20 ps. The 1 ps launch test is excluded.

### Recovery amendment during conditioning

The original job stopped between 156 and 162 ps after the computer connection was lost. Retain the trajectory only through the last checkpoint common to every run, 140 ps. Use a fresh pair of random seeds for each family and leave the target windows, thresholds and sampling unchanged. Every branch therefore receives 60 ps of uninterrupted conditioning after this additional restart. Keep the original files outside the measurements. This supersedes the intention to run all 260 ps in a single job.

Treat 0 to 200 ps as conditioning for this extension. Preselect two adjacent measurement intervals of 200–280 and 280–360 ps. Keep both regardless of the results. Report 200–360 ps separately as a longer averaging sensitivity test. Reproduce the original 20–100 ps results for comparison. These windows share trajectories and do not supply extra independent replicates.

Keep Study 18's primary 5 Å raw thermometer and signed heat estimator. For each 80 ps interval, flag absolute polymer energy storage above 10% of heat input across the interface, absolute error above 5% on either side of the energy balance, absolute difference in local G between halves above 10% of full-interval G, or a change above 2 K in any of the four temperature means. Guard against nonpositive heat or temperature differences. Show individual pairs and the heat and area-integral pooled ratios. Require both windows to pass on the same trajectory before suggesting sustained stability and check the change between windows too. Do not infer a steady material property from pooling alone.

Repeat local G after subtracting instantaneous center-of-mass translation from the sheet and the contact population separately, accounting for the three removed velocity degrees of freedom per group. Keep the heat numerator unchanged. This test isolates thermometer sensitivity. Reconstruct interfacial forces independently at 20 ps intervals, check restart continuity, sink membership and temperature statistics. Compare heat flux, near-sheet and bath temperature differences, local and bath conductances and storage.

### Second recovery amendment

The next job stopped between 198.2 and 203.9 ps. We restored all six from their latest shared checkpoint at 180 ps, before the first analysis window. This leaves 20 ps under the final random streams before measurement. Neither the time windows nor the thresholds were changed. All measurements from the superseded branches after their checkpoints are excluded.
