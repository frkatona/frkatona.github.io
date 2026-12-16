# Study 9 · Two-site desorption

Use Python 3 with NumPy, SciPy and Matplotlib. From the workshop directory, rebuild the tables and figures from the archived data with

```powershell
python metadynamics/analyze.py
```

For a fresh simulation use LAMMPS with COLVARS, MOLECULE and RIGID. The recorded run used the Windows 22 July 2025 Update 4 build. Choose an empty run folder for a new campaign. The driver resumes completed jobs by seed and duration. The second command replaces the derived Study 9 outputs and trajectory archive.

```powershell
python metadynamics/run.py C:/path/to/lmp.exe RUN_ROOT
python metadynamics/analyze.py RUN_ROOT
```

A short timing check uses `--pilot` and a separate folder. The analysis expects the full ensemble. Up to eight single-threaded processes run at once. Each seed is reused at both strengths to pair the two conditions, with four different initial positions and tilts at each strength. Initial velocities are zero. The Langevin thermostat supplies random forces with a damping time of 500 fs.

## Model and measurements

The smooth plane is at z = 0. Two equal masses of 37.0775 u interact with it through the Study 1 potential. SHAKE fixes their separation. Lateral positions are periodic. The center height h experiences a harmonic wall of 40 kcal mol⁻¹ Å⁻² outside 2–12 Å, divided equally between sites. Equilibrium counts are conditioned on the original height interval. The 500 ps control measures ordinary contact fluctuations. Excursion counts use successive alternating visits to two-site contact and h ≥ 7 Å, including any overshoot at the top wall. Two changes of state count as one round trip.

For the 10 ns adaptive stage, Colvars uses a 0.025 Å grid, 0.15 Å Gaussian standard deviation and 125-step deposition interval. The bias temperature is 2100 K at 300 K, giving γ = 8. The second 10 ns stage restarts from the saved bias and sets the next deposition beyond the end of the run. The analysis verifies zero new hills and identical PMFs, then checks the summed hill history against Colvars. Under this fixed potential the unbiased probability is proportional to the biased probability times exp(V/RT). The last 9.8 ns supply the reported counts. The four time blocks test drift. The confidence intervals use independent seeds at each strength.

## Archive

`../results/metadynamics/runs.zip` contains one folder per depth multiplier and seed. Each folder includes the LAMMPS deck, initial geometry, Colvars settings, output log, both PMFs, actual deposited hills and three trajectory arrays. Use `numpy.load` on an extracted NPY file. Rows are stored every 0.1 ps as single-precision step number, center height (Å), signed site height difference (Å), and bias energy (kcal/mol) when present. Divide the signed difference by 3.10 Å for the cosine relative to the surface normal. The full-precision hill file lists step, center, standard deviation and deposited energy. Its time origin is the start of metadynamics.

In the CSV files, contact is a fraction. The delta columns give −RT ln[P(7 ≤ h ≤ upper)/P(contact)] in kJ/mol for the upper height in the column name. Tilt columns are mean absolute cosines. The PMF table leaves unsampled fixed-bias bins blank. Each curve is shifted to zero mean over 8–11 Å.

[Colvars metadynamics manual](https://colvars.github.io/master/html-lammps/sec_colvarbias.html) · [LAMMPS integration](https://docs.lammps.org/fix_colvars.html)
