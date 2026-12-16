# Atomistic graphene–PDMS cooling

Use the LAMMPS 22 July 2025 Update 4 executable with CLASS2, KSPACE, MANYBODY and MOLECULE. The Python scripts require NumPy, SciPy and Matplotlib. The calculation uses one process per cell. Run from this directory.

## Reproduce the simulations

1. Download `input/density_HeatCapacity_IsothermalCompressibility/eq.data` from [Xiang et al.'s pinned PDMS benchmark](https://github.com/WuGroup-XJTLU/PDMS_benchmark/tree/0053fda8449797e7e2b0790426cfc52dcd023e3e). The cell builder verifies the Git blob hash before reading the structure. The data file includes the polymer force-field coefficients. The bundled BNC.tersoff file comes from the LAMMPS distribution.
2. Check the sheet lattice for this carbon potential. The 300 K block means in `lattice_300.dat` give the projected C–C bond at zero in-plane stress, 1.4387 Å for BNC.tersoff. This is the default of `build_cell.py`.

   ```
   lmp -in in.lattice -var T 300
   ```

3. Generate eight preparations and run all 24 release trajectories (8 preparations × 3 well depths, 80 ps release). On a 16-core desktop, 24 concurrent single-process jobs take about two hours. Start the heat-capacity runs in a second shell at the same time; each cell is queued as soon as its packed restart is written.

   ```
   python build_cell.py PATH_TO_EQ_DATA cells
   python run_interface.py PATH_TO_LMP cells runs --workers 24 --release-steps 320000
   python run_capacities.py PATH_TO_LMP runs --expect 24 --workers 8
   ```

4. Analyze and plot. The analysis writes tables, bootstrap draws and `raw_runs.zip` (add `--restarts` to include binary restarts). The plotting script reads the tables beside it.

   ```
   python analyze_interface.py runs ../../results/interface
   python ../../results/interface/plot_interface.py
   ```

Both drivers skip trajectories and capacity runs that already finished, so an interrupted batch can be restarted with the same command.

## The original 1.42 Å cells

The first version of this study (2026-12-09) tiled the sheet with a 1.42 Å bond. BNC.tersoff is stress-free near 1.439 Å, so those sheets were compressed by 1.3%, carried 7,400–9,200 atm of in-plane pressure and buckled. `python build_cell.py PATH_TO_EQ_DATA cells_142 --bond 1.42 --seeds 87413 39317` reproduces those two cells byte for byte. Their results, the 120 ps weak-attraction continuations (`in.extend`, `analyze_extension.py`) and a re-analysis with the current script are kept in `results/interface/original_1.42A/`.

## Model details

Each preparation draws three complete, electrically neutral PDMS chains from the published box. The builder unwraps each molecule, samples rotations, favors a small height and penalizes contacts with its own lateral periodic images. It stacks the chains between periodic images of a graphene monolayer. No chain is reused between preparations; `cells/geometry.json` lists the chains in each preparation together with the cell dimensions. The preparation seed also sets the initial velocities, so chain selection and velocities are paired across the three attraction strengths.

The polymer retains the published charges, class-II bonded terms and 9–6 nonbonded coefficients, with long-range electrostatics. The 288-atom sheet uses the optimized carbon parameters in BNC.tersoff and is tiled at that potential's 300 K zero-stress bond length. Carbon–polymer 12–6 pairs use UFF well depths and minimum-energy distances, with geometric means for both and a 10 Å cutoff. Only the cross well depth is multiplied by 0.8, 1.0 or 1.2. Di Pierro et al. used an arithmetic mean for distance. No crosslinks or chemical reactions are present.

The spatial analysis uses distance to the sheet’s mean plane, with periodic wrapping and both faces folded together. Contact counts include all PDMS atoms, including hydrogen, within 5 Å of that plane. Profiles use the 1 Å bins that fit entirely inside each half-cell. Local temperature uses atomic kinetic energy and three degrees of freedom per atom. Phase temperatures remove the center-of-mass velocity of each phase.

The heat-capacity estimate assigns each atom its share of interaction energy and differentiates the two phase energies between fixed-volume simulations at 270 and 330 K. Both capacities refer to the corresponding whole phase in the simulated cell. The single-exponential fit allows a free initial amplitude and a zero long-time limit. The normalized conductance uses the projected area of both graphene faces. Uncertainty intervals come from resampling whole preparations with replacement (4,000 draws) and refitting the mean trace; the ratio between neighboring well depths is resampled with the preparations paired.
