# Study 16 · the final pair of thermostat settings

Read PROTOCOL.md for the design written before production. In the workshop directory, run the following with the Python environment used by the matched study. No dynamics engine is needed to analyze the archived results.

    python joint/compare.py
    python joint/factorial.py

The first command checks and reconstructs the 500/500 fs and original comparisons. The second reads 48 driven branches from matched, damping, cold and joint. It independently integrates signed work, whole-phase and near-sheet temperature gaps, hot input, sink removal and polymer storage. Its estimated G is a ratio of integrals. Each system contributes both sheet faces. Four starts share one preparation. No uncertainty calculation assumes 12 independent preparations. The interaction is a difference of two changes. A zero interaction would mean that the absolute effect of changing hot damping is identical at both cold damping times.

factorial.csv contains the windows for each preparation and the pool. factorial_pairs.csv contains all 12 matched starts. factorial_omissions.csv drops each preparation, each split number and all starts with a near-sink observation in any driven branch. G is in MW m⁻² K⁻¹. Flux is in GW m⁻², energy in attojoules, temperature difference in K. Heat and stored energies are sums over starts. Always match the group, start and stop times before comparing.

For new trajectories use the same MPI-enabled Windows LAMMPS build as Study 16. To reproduce the archived inputs, keep the original restart bytes, force settings, random seeds and six ranks per job. The launcher verifies the two changed lines against the original input. Point RUN_DIR at a fresh directory. A repeat with the same directory reuses completed checkpoints after checking their metadata and final hashes. It starts any incomplete branch from the original paired checkpoint.

    python joint/launch.py LMP RUN_DIR --jobs 3
    python joint/compare.py RUN_DIR
    python joint/factorial.py

Three final branches were interrupted and rerun from their paired checkpoints. Only completed runs enter the archive. Do not concatenate discarded intervals. The original December 18 audit is a historical record of the earlier three settings. Its proposed fourth setting is resolved in the new section at the end of Study 16.
