# Study 18 · Cooling distance and PDMS thickness

## Reproduce the results without LAMMPS

In the extracted workshop directory use the Python installation for Study 16, including NumPy, SciPy and Matplotlib. Run the analysis on a copy if you want to retain the original files. The scripts locate inputs relative to their own location.

    python distance/analysis.py
    python distance/figures.py

PROTOCOL.md records the design choices. The archive results/distance/observations.zip includes the thick packing pressure blocks, packed restarts, logs, trajectory boundary dumps, end restarts, run metadata, signed currents, bath and phase energies, and compact thermometry data. The separate thin starts come from results/scale/planar.zip. The analysis checks the hashes of the starts, scripts and input data for LAMMPS, the identical starting state in each thick pair, the group and temperature grids, and the force and energy checks. Older Study 16 drives use a different sink and are excluded.

## Four conditions per preparation

- fixed uses the thin box with fixed lateral sizes, starting from the Study 5 pressure control.
- thin uses the corresponding relaxed thin box. Both thin conditions cool the 3 Å adjacent to the midpoint on each face.
- near uses the relaxed thick box with a pair of 3 Å bands at the same absolute plane distances as in thin. Polymer extends beyond these bands.
- far uses the identical thick start with a single 6 Å band around the midpoint, again covering 3 Å on each face.

Moving the sink changes the topology of the bands, the sampled polymer population and the length of the thermal path together. Equal width does not guarantee an equal number of thermostatted atoms. The assigned group tracks the sheet using the periodic distance to its center of mass every eight steps. We checked the exact selected atoms in each 0.1 ps frame. No conclusion about overlap between recorded frames is needed. All simulations use 100 fs damping for both baths. Langevin random seeds are paired within each family. Different memberships can give different random-force assignments. This is not a matched random kick on each atom.

## Recreate the runs

Use an MPI-enabled LAMMPS 22 July 2025 Update 4 build compatible with the restart files. It needs MOLECULE, CLASS2, MANYBODY, KSPACE and TALLY support. Use paths without spaces and a new work directory. LMP is the full executable path. To recreate the original run layout use two folders, SMALL and LARGE. The thin and thick launchers each take the MPI ranks per run and the number of concurrent jobs. They can be run sequentially.

    python distance/pack.py LMP LARGE
    python distance/drive.py LMP SMALL test
    python distance/drive.py LMP SMALL thin 2 6
    python distance/drive.py LMP LARGE thick 3 6
    python distance/archive.py SMALL LARGE
    python distance/analysis.py
    python distance/figures.py

The one-picosecond test is excluded. The scripts check completion records before reusing existing runs. Do not change production inputs in an old directory. The new cells are assembled directly from Study 5 archived data. Each added chain preserves its bonds, atom types, partial charges and class II terms. The coordinate file header is inherited from the original three-chain file. The new counts are 3,330 atoms, 3,036 bonds, 5,766 angles, 7,272 dihedrals and 2,448 impropers. The sheet consists of 288 type-46 atoms. The six chains contribute 507 atoms each. The original parent IDs and their disjoint donors from the Xiang benchmark are as follows.

| Family | Original chains | Donor preparation | Added chains |
|---|---|---|---|
| 94603 | 37, 22, 33 | 87413 | 18, 14, 36 |
| 39317 | 28, 35, 15 | 71293 | 47, 44, 45 |
| 50021 | 26, 43, 52 | 62417 | 23, 12, 1 |

Two preliminary single-stage compression runs stopped when atoms left the local electrostatic grid. We excluded the entire first set, including the one that finished. All three production cells use eight successive 1.5 ps compression segments at the same rate, rebuilding the PPPM grid and using a 3 Å neighbor skin during compression. The last length target is 53 Å. A 15 ps normal-pressure adjustment precedes 12 ps with coupled x and y pressure control and separate z control. Input files initially retain a descriptive title from the original cell. Atom counts and topology come from the assembled file. We freeze each box at the mean lengths of the last 8 ps by rescaling all coordinates once. We do not control pressure during the subsequent heat-transfer experiment.

LAMMPS issues warnings that pair tallies cannot capture general many-body or long-range contributions. Here all cross terms are pairwise LJ with a 10 Å cutoff. The sheet is uncharged. Tersoff acts only within that sheet, while the polymer terms are internal. The pair tally is used only for cross forces. The program independently reconstructs both sides of the LJ force on every atom from positions, types and coefficients in both endpoint dumps. It also checks integrated current against independent energy balances over each analysis window. The pressure columns come from the whole-box virial. Treat subvolume temperatures and the sampled current as model-dependent estimates.

## Reading the tables

- conditioning.csv lists the 4–8, 8–12 and 4–12 ps box means before heating. Lengths are in Å. The sheet pressure contribution and polymer contribution are each normalized by full box volume.
- summary.csv uses 20–100 ps. windows.csv also gives the discarded conditioning interval and the two halves. intervals.csv gives nonoverlapping 5 ps blocks for plotting. The pooled row sums energy and area-weighted temperature integrals before division. Only three preparations are independent.
- contrasts.csv reports after minus before and relative changes per preparation and in the pool. The primary comparison is near to far. Units of G are MW m⁻² K⁻¹. Heat flux uses both faces. Energy totals are in aJ. Rows with nonpositive integrated gaps have empty conductance fields.
- G_local uses the raw carbon and PDMS kinetic energies within the corresponding groups, with a 5 Å plane cutoff for PDMS. G_bath uses raw carbon and cooled PDMS temperatures. G_phase uses center-of-mass corrected whole phases at 2 fs cadence. G_raw_phase provides the whole-polymer result at matching 0.1 ps cadence without drift removal. G_path is a diagnostic using the near-polymer to cooled-polymer temperature difference. It can be unstable for a small or reversed difference.
- A positive storage fraction means net polymer heating. A negative value means the bath also extracted previously stored heat. The two error columns compare measured heat with hot input less sheet storage, and with cold removal plus polymer storage. The half change is the absolute difference in local G normalized by the full-window value. Flags in summary.csv follow the prior screening rule. Pooled cancellation is possible. Inspect individual runs.
- profile.csv reports temperature, count and face for half-ångström distance bins. The plots omit bins with fewer than ten atoms per frame on average. The two profiles use the same atom-based kinetic convention and can include collective drift. A raw frame and a measurement window have different statistical weights.
- checks.csv records boundaries, starts, force errors, sampled distances, ranks and time. Each compact profile.npy stores columns for timestep, sheet, local, sink and whole PDMS temperatures, local and sink counts, minimum, mean and maximum sink distance, sheet height standard deviation and overlap count. The next 128 columns store counts on the two faces and the final 128 store the corresponding temperature sums. The raw local contact.dump files remain in the local work folders. The archive keeps their compact representation.

## Literature and scope

See the Study 18 page for the primary references. The method is informed by Li et al., https://doi.org/10.1063/1.5132543, for sensitivity to reservoir choice, and Di Pierro et al., https://doi.org/10.3390/nano11051252, for thermal relaxation of PDMS composites. The three-chain and six-chain amorphous cells share chain identities but differ in initial packing and conditioning. Two thicknesses do not establish a size limit. This idealized periodic graphene and uncrosslinked melt cannot establish a conductance for an experimentally cured carbon-black composite.
