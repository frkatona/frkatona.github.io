# Study 10 · Graphite stacking

Run from the extracted workshop directory with Python, NumPy, SciPy and Matplotlib. The existing results include the 40 endpoints, eight displacement tests, four LAMMPS checks and the Quantum ESPRESSO inputs and output logs.

## Reanalyze the included calculations

```powershell
python stacking/analyze.py
```

This verifies all electronic energies from the logs, cross-checks the fixed AB energies against Study 7, checks the AB–BA degeneracy, and rebuilds the figure and ranking tables.

Check `final_band_warning` in energies.csv before interpreting ranking.csv. The archived relaxed SP point on the 30 × 30 × 8 mesh met the total-energy criterion but had a final electronic eigenvalue warning. Its raw value is retained for audit and excluded from the guide's mesh comparison. The independent 24 and 36 meshes are available for this point.

## Recompute from scratch

Use LAMMPS with the INTERLAYER package and Quantum ESPRESSO pw.x. The original runs used the Windows 22 July 2025 Update 4 build of LAMMPS and Quantum ESPRESSO 7.5. Replace the executable paths with your own. These commands regenerate the Study 10 outputs.

```powershell
python stacking/search.py
python stacking/verify.py C:/path/to/lmp.exe kc_check
python stacking/rank.py C:/path/to/pw.exe qe_stacking
python stacking/analyze.py qe_stacking
```

Use a fresh calculation directory. The QE driver resumes completed matching inputs and runs up to six jobs with two OpenMP threads each. It uses the carbon pseudopotential in workshop/periodic and checks the SHA-256 before launch. Archived inputs contain the original machine's absolute potential path. The driver generates fresh paths on each machine.

## Reconstructing any geometry

The lattice vectors in Å are a₁ = (2.46, 0, 0), a₂ = (−1.23, 2.1304224933, 0), a₃ = (0, 0, 2d). Use fractional coordinates (0, 0, 0) and (1/3, 2/3, 0) in the lower sheet. The upper sheet adds (u, v, 1/2) to these sites, wrapping by lattice translations. In search.csv, u0, v0 and d0_A are starting coordinates and u, v and d_A are endpoints. The deck function in rank.py writes the representative structures. Subtracting the shift from a lattice translation exchanges AB and BA.

## Interpreting the numbers

- The classical model uses the flat-normal Kolmogorov–Crespi potential for adjacent layers with a shifted 30 Å cutoff. CC.KC contains the [LAMMPS parameter set](https://github.com/lammps/lammps/blob/develop/potentials/CC.KC). The [potential definition](https://docs.lammps.org/pair_kolmogorov_crespi_z.html) gives the analytic form. The independent LAMMPS cross-check evaluates a pair of sheets with open boundaries in z. Multiplying by two converts its energy per atom to the nearest-layer periodic stack convention. Intralayer terms are constant for rigid translation.
- The optimizer uses Cartesian shifts and separation in Å. The two lateral coordinates are periodic and d is bounded to 2.9–4.6 Å. Twenty starts per random seed use fractional shifts uniform on [0,1) and d uniform on [3.0,4.4] Å. Analytic gradients are checked against finite differences. Curvature eigenvalues are in meV per atom per Å² for collective layer displacements. The script checks signs using both 0.002 and 0.005 Å increments.
- Energy columns in search.csv, controls.csv, slide.csv and perturbations.csv use meV per atom. The four-atom periodic DFT cell includes the full repeating stack. Relative energies subtract the AB result at the same numerical settings and spacing protocol and divide by four. The reference geometry for the relaxed column has the KC-optimal AB spacing. No electronic forces were used to optimize d. The cold smearing width is 0.01 Ry throughout. D3(BJ) uses two-body terms.
- The slide is a constrained path. A collective energy per atom along it cannot be interpreted as a thermal activation energy for an entire particle. The modeled sheets remain flat, untwisted and chemically uniform.
