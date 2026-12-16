# Carbon-to-PDMS first runs

Start with the Monte Carlo calculation, then time the two LAMMPS inputs on your own machine. The first LAMMPS input demonstrates a cooling measurement. The second benchmarks a published, atomistic bulk-PDMS system. Use the quantum calculations to check the assumptions about adhesion and graphite structure that enter an interface model.

Run commands from the extracted folder. Windows has [native LAMMPS installers](https://docs.lammps.org/Install_windows.html). A Linux or WSL2 environment is convenient for running the entire stack. With Miniforge or another Conda-compatible installation under Linux, the relevant conda-forge packages are `ase`, `lammps`, `qe`, `psi4`, `dftd3-python`, `qcmanybody`, `numpy`, `scipy`, and `matplotlib`. Install in a fresh environment. The Monte Carlo example uses only standard Python 3.

## 1. Equilibrium contact in one second

```text
python contact_mc.py
```

A rigid two-site segment can change its height and orientation above a smooth plane. The site-to-plane potential has a 10–4 form with a minimum at 3.7 Å and an illustrative 0.050 eV well depth. The height of the segment center lies between 2 and 12 Å. Both sites must lie within 4.5 Å of the plane to count as contact. These thresholds, energy scales and the size of the sampling region define this example. There is no solvent in the box.

The script varies the well depth, runs four independent Metropolis chains per case, discards the first fifth, and compares the fraction in contact with numerical integration of the Boltzmann distribution over height and cos(tilt). At 300 K, the grid reference fractions are about 0.188, 0.252, and 0.323 for depth multipliers 0.8, 1.0, and 1.2. Repeat at 350 K with `--temperature 350` or increase `--steps` tenfold. A Metropolis step counts a sampling attempt. Only the MD trajectory below has a physical time axis.

## 2. A graphitic interface you can time immediately

The included `proxy.data` holds 384 carbon atoms in a flexible periodic honeycomb sheet and 336 beads arranged in 56 six-bead chains, contacting both sheet faces. Each bead carries the mass of a PDMS repeat unit. The bead-chain interactions are illustrative. Eliminating Si–O and methyl vibrations changes the vibrational spectrum and heat capacity. Use these runs to learn the method, check units, and compare the response to controlled changes of coupling within this model. Quantitative PDMS conductance requires the chemically resolved model below. Each face is 1061.71 Å².

Use a LAMMPS build with the MANYBODY and MOLECULE packages. Copy the bundled `SiC.tersoff` from the installation's potentials directory into this folder if LAMMPS does not find it on its potential search path. Only the carbon part is used. Files can be regenerated with `python build_proxy.py`.

The sheet is tiled with a 1.4589 Å C–C bond, the projected bond at which a bare sheet of this carbon potential carries no in-plane stress at 300 K. The textbook graphene bond of 1.42 Å compresses this sheet by 2.7%. Another carbon potential has its own stress-free bond: measure it with a short in-plane barostat run of the bare sheet, as `in.proxy-lattice` in the notebook's workshop folder does, and pass it as `python build_proxy.py --bond VALUE`. The builder shrinks the spacing of the bead layers with the sheet area, so the bead density does not change. The log reports `v_sheet_N_m`, the in-plane stress carried by the sheet in N/m. It should scatter around zero; a large negative value means a compressed sheet.

```text
lmp -in in.cooling -var tag baseline -log log.baseline
lmp -in in.cooling -var tag weak -var eps_cross 0.0048 -log log.weak
lmp -in in.cooling -var tag strong -var eps_cross 0.0072 -log log.strong
python fit_cooling.py cooling_baseline.dat --start-ps 0.5 --stop-ps 15 --plot baseline.png
```

The input equilibrates at 300 K, holds carbon at 350 K and the matrix at 300 K, then removes both thermostats for a 20 ps NVE release. Thermostats cease at release time zero. Two independent group temperatures exclude center-of-mass translation. The file `cooling_baseline.dat` contains step, carbon temperature, matrix temperature, and total energy in eV. Each row averages 0.05 ps. Inspect both temperature curves, the residuals, and the conserved energy. Adjust the fit interval if local relaxation or a noisy equilibrium tail distorts the fit. The 0.5–15 ps window is an example. A longer run helps only while the temperature difference remains resolvable. For lower noise at fixed trajectory length, average independent releases with comparable initial conditions.

Set a unique `tag` and `-log` for each run. For a 100 ps release use `-var steps 200000`. Change `-var seed 87431` for another velocity realization. Independently equilibrated starting configurations are preferable when estimating the effect of surface packing. The primary model uses metal units and a **0.5 fs** timestep.

## 3. A chemically resolved PDMS benchmark

The [Wu Group repository](https://github.com/WuGroup-XJTLU/PDMS_benchmark) provides published topology, charges and force-field files. Its equilibrated COMPASS box has 32,448 atoms. From this workshop folder run

```text
git clone --depth 1 https://github.com/WuGroup-XJTLU/PDMS_benchmark.git
lmp -in in.pdms-bench -log log.pdms
```

The driver expects the layout of commit `0053fda8449797e7e2b0790426cfc52dcd023e3e`. It reads the stored box, charges and velocities, the class-II force-field settings, and the long-range electrostatic solver. The build needs the CLASS2, MOLECULE and KSPACE packages. It runs 2,000 warm-up steps followed by 10,000 measured steps at **1 fs**, 300 K and 1 atm. The two performance lines correspond to these two blocks. The density column is in g/cm³. This is a timing and input check. To evaluate density, continue until block averages are stationary and compare with a reference at matching chain length, temperature and pressure.

Repeat on the same input with 4, 8, and 16 MPI ranks if available, using one OpenMP thread per rank for that comparison. For example, with an MPI-enabled build, `mpiexec -n 8 lmp -in in.pdms-bench -log log.pdms8`. Then try a GPU-enabled build with its supported accelerator options. Record the fastest whole-run rate. Benchmark the actual interface again once it is assembled. Adding graphene, many-body forces and a different timestep changes the rate.

LAMMPS prints ns/day or timesteps/s. For a target of S ps, a timestep dt in fs, and a measured rate r in steps/s, wall hours = 1000 × S / (3600 × dt × r). Equivalently, wall hours = 24 × (target ns) / (ns/day). These estimates exclude setup and apply to the benchmarked system and processor configuration.

## 4. Molecular quantum chemistry

```text
python fragment_scan.py
psi4 -n 8 fragments/t00_z32_svp.dat fragments/t00_z32_svp.out
```

The generator writes matching Psi4 and Gaussian decks for one hexamethyldisiloxane molecule above benzene. The 39-atom dimer is neutral. It uses two tilts and six separations, defined as the distance from the lowest atom of the siloxane to the ring plane. The seed geometries use idealized internal coordinates and remain rigid. For a refined scan, optimize the isolated fragments first. Benzene's finite size and edges matter. Comparing the minimum with a larger aromatic fragment tests this approximation.

The calculation uses density functional theory with PBE-D3(BJ), a def2-SVP basis and counterpoise correction. In Psi4, look for `CP interaction (kJ/mol)` in the output. The equivalent licensed Gaussian input ends in `.gjf`. The Gaussian output reports its complexation-energy summary. Calculate one complete counterpoise point to estimate the cost of the other eleven. Use `python fragment_scan.py --basis tzvp` and repeat the points near the minimum to check basis sensitivity. Differences between two implementations may depend on grids and approximations as well as convergence. [Psi4](https://psicode.org/) · [Psi4 counterpoise](https://psicode.org/psi4manual/master/nbody.html)

## 5. Periodic quantum chemistry with ASE and Quantum ESPRESSO

Download one **carbon PBE** UPF pseudopotential and look up its recommended wavefunction and density cutoffs. Substitute the actual filename and the two cutoff numbers (Ry) in the command. The example numbers below show the syntax. The selected UPF and cutoff-convergence test determine the values you should use.

```text
python graphite_scan.py --pseudo YOUR_CARBON_FILE.UPF --ecutwfc 60 --ecutrho 480
```

Place the downloaded UPF into `graphite/pseudo/`, enter `graphite`, and run one input.

```text
pw.x -in d3bj_3p30.in > d3bj_3p30.out
```

ASE writes 14 inputs for four-atom periodic AB graphite, seven layer spacings with PBE and the same seven with PBE-D3(BJ). It also writes the corresponding VASP POSCAR geometries. A POSCAR is a structure file. A licensed VASP installation and its pseudopotentials are required to run VASP itself. Read the final `! total energy` from each successful Quantum ESPRESSO output. Plot energy relative to the minimum **within each method**, divided by four if reporting energy per atom, versus layer spacing d = c/2. Repeat near the minimum with a denser k mesh and higher cutoffs. If the apparent minimum lands at a scan endpoint, extend the scan or report that the curve did not resolve an interior minimum. [Quantum ESPRESSO pseudopotentials](https://www.quantum-espresso.org/pseudopotentials/) · [QE input variables](https://www.quantum-espresso.org/Doc/INPUT_PW.html)

## 6. Move from the training model to an atomistic interface

1. Assemble a periodic cell with a commensurate graphene sheet and a few thousand atoms of methyl-capped, uncrosslinked PDMS. Pack intact short chains, preserving bonds, angles, dihedrals, charges and force-field atom types. Validate the polymer density independently first. ASE can generate the carbon sheet. Atom coordinates alone are insufficient to reconstruct the polymer force field.
2. For a literature comparison, use the cited study's COMPASS polymer, optimized graphene Tersoff potential and separate 12–6 carbon/polymer cross interactions. Its cross parameters came from UFF with Lorentz–Berthelot mixing and a 10 Å cutoff. Set the cross interactions explicitly when combining force fields. Replacing the published cross parameters with the default class-II mixing rule changes the model. Verify the sheet can exchange vibrational energy.
3. After packing, minimization and equilibration at 300 K, check bulk and near-surface density and the temperature profile. Prepare a 350/300 K contrast, remove thermostats and barostats, then collect the two phase temperatures and polymer temperatures in slabs normal to the surface. Use a short NVE run to verify energy conservation at the selected timestep. The published interface study used **0.25 fs**.
4. At a single sheet thickness, compare baseline cross well depths with 0.8× and 1.2× those depths. Keep cross size parameters and intra-phase interactions unchanged. Use at least three independently equilibrated releases per condition if time allows. Fit each release over a resolved interval and report the spread and fit-window sensitivity. Reduce the number of conditions if the benchmark comes in slowly.
5. In the finite two-reservoir approximation, G = Cc Cp / [(Cc + Cp) A_total tau]. Use the **total heat capacities** of the two modeled groups in J/K, tau in seconds, and the sum of contacted face areas in m². Obtain heat capacities consistent with the model and the fixed-volume release, e.g. from the slope of mean energy versus temperature in separately equilibrated reference systems. A large temperature gradient within the polymer or a strong dependence on fit interval limits the interpretation of a single G. In that case report the temperature profiles and the model-dependent relaxation times directly.

The [published graphene–PDMS cooling study](https://www.mdpi.com/2079-4991/11/5/1252) reported a multilayer conductance around 30 MW m⁻² K⁻¹. Its 500 ps acquisition supplies the temperature history from which the relaxation time was fitted. A mobile graphitic plane approximates one type of carbon-black surface. Aggregate size, curvature, surface chemistry, optical absorption and cure require additional modeling.

## One-week allocation

| Day | Main result to aim for |
| --- | --- |
| 1 | Run the Monte Carlo calculation and the cooling example. Time bulk PDMS on the 7950X and try the RTX 3080 if the selected force styles support it. Record timestep, system size, hardware settings and rate. |
| 2 | Check bulk density and NVE energy drift. Assemble the chemically resolved interface, equilibrate it and time its exact force field. |
| 3–4 | Run three independent baseline releases, then the weaker and stronger interfaces if throughput allows. While resources permit, make the molecular single-point timing run and the shorter adhesion scan. |
| 5 | Run the periodic graphite comparison. Check cutoff and k-point convergence near the minimum. Recheck two molecular geometries with the larger basis. |
| 6 | Select one advanced exercise below. Give priority to additional independent trajectories if the interfacial trend is smaller than the replicate spread. |
| 7 | Plot carbon and polymer temperatures versus time, relaxation time versus coupling with individual replicas, and a quantum energy curve with a convergence check. Summarize the result, uncertainty and missing carbon-black physics on one page. |

**Compute budget.** At a 0.25 fs timestep, 250 ps requires one million integration steps. If the chemically resolved interface measures 50, 200 or 500 steps/s, one such release takes 5.56, 1.39 or 0.56 hours. Nine releases take 50, 12.5 or 5 hours before equilibration and analysis. For molecular or periodic DFT, time one complete counterpoise geometry or one full SCF calculation and multiply by the remaining point count. A larger cell, basis or k-point mesh needs a fresh timing.

| Advanced exercise | One small test | Interpretation |
| --- | --- | --- |
| Well-tempered metadynamics | Use PLUMED with a small siloxane fragment over an atomistic sheet. Bias height above one face, bound the accessible height, monitor tilt, and compare reconstructed free-energy curves from successive blocks. Budget 2–12 h for an exploratory reduced-model run. | Estimate bound and lifted free-energy basins. Repeated transitions, hidden coordinates and block agreement govern convergence. |
| Reaction pathway search | Run a climbing-image NEB between two equivalent gas-phase chloride–methyl chloride ion–dipole complexes with exchanged chlorides. Use a charge of –1, a diffuse basis, 5–7 images, then refine the highest image and look for one imaginary frequency along C–Cl exchange. Budget 1–8 h for this six-atom exercise. | Learn endpoints, image convergence and transition-state verification. The same workflow can address a chain rearrangement once its two conformers and calculator are validated. |
| Crystal structure search | In a periodic two-layer graphite cell, start from 20 random lateral offsets and spacings and relax them with a registry-sensitive interlayer potential. Group symmetry-equivalent results and re-rank the lowest distinct structures with DFT. Budget minutes to 2 h with an empirical potential, plus DFT. | This is a constrained stacking search. A separate variable-cell search over small randomly initialized carbon structures would address full crystal structure prediction. |
| Statistics and machine learning | Plot the spread of independent cooling releases. Fit a simple interaction model to one orientation's quantum energy curve and predict the second orientation. Calculate the held-out error and identify where the model fails. | This tests transferability. A split by orientation is more demanding than randomly dividing adjacent separation points. |

[ASE nudged elastic band](https://docs.ase-lib.org/ase/neb.html) · [PLUMED metadynamics exercise](https://www.plumed.org/doc-v2.9/user-doc/html/master-_i_s_d_d-2.html)
