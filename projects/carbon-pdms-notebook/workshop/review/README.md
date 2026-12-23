# Evidence audit · 18 December 2026

The original data and older calculations stay in their own study directories. This review adds independent arithmetic, numerical sensitivity tests, a literature assessment and an offline report. The cold control is the only new molecular dynamics campaign in this revision. Read its pre-run decisions in ../cold/PROTOCOL.md. The new diagnostics were chosen after seeing earlier results and are exploratory.

## Reproduce from the archive

Use a working copy, Python 3.13 with NumPy 2, SciPy, Matplotlib and mpmath. Work in the extracted workshop directory. No simulation executable, GPU, network or fresh trajectories are required. Running the scripts replaces tables and plots in the working copy. The static study text describes the archived runs.

```text
python matched/verify.py
python damping/compare.py
python cold/compare.py
python cold/figure.py
python review/compare.py
python review/checks.py
python review/paired.py
python review/sensitivity.py
python review/mixing.py
python review/reservoirs.py
python review/pulses.py
python review/report.py
```

Open review.html at the notebook root. References are regular external links. The tables, figure, study text, calculator and styles are embedded. The file paths under each study refer to the notebook’s results directory.

## What to check

- compare.py reads all 24 80 ps release traces from interface/raw_runs.zip. It fits a positive-amplitude exponential to each mean gap by nonlinear least squares over five durations, then repeats each fit leaving one preparation out. The result is release_windows.csv. The 10 ps fit is a stress test for short observation.
- checks.py reads the source tables listed in the report, checks the Psi4 energies with the archived dispersion terms, compares final periodic and stacking energies to 61 QE outputs, verifies the saddle reference and reconstructs selected headline numbers in checks.json. It checks saved output without repeating expensive electronic structure calculations.
- paired.py represents every ordered n=8 bootstrap resample by its vector of counts. Each row of paired.csv has an exact multinomial multiplicity. The exponential fit uses a rate grid from zero to 10 per ps, then refines the best projection on the positive decay basis. It recomputes phase capacities for each draw. bootstrap.json records weighted 2.5%, 50% and 97.5% quantiles. The interval describes this empirical distribution. It cannot capture unobserved force-field errors.
- sensitivity.py writes contact_definition.csv, capacity_choices.csv, contact_shells.csv, tilt_test.csv, rate_choices.csv, ramp_choices.csv, heat_capacity.csv, isolated_cw.csv and diagnostics.json. Contact changes use 1 Å histograms and both projected faces. The alternative heat-capacity convention holds fitted time and area fixed. Interval slopes have units of kJ mol⁻¹ Å⁻¹. They are differences along one coordinate. The two-minimum diagnostic assumes two equilibrating states of equal degeneracy and one saddle. Graphite enthalpy uses trapezoidal integration and linear interpolation in the resulting enthalpy table. Continuous heating uses a steady isolated sphere. Qabs = 1 is a normalization. This table uses the three pre-existing estimates.
- mixing.py reconstructs interfacial forces with the archived 10 Å cutoff on every original starting geometry and compares geometric with arithmetic mixing for distance alone. mixing.csv records the difference norm divided by the norm of the original full array of atomic cross forces. Energy uses the unshifted truncated 12–6 potential. No trajectory evolves under the alternative.
- reservoirs.py reconstructs signed heat and stored energy from raw interval means in SI units for each branch. energy_SI.csv sums windows in attojoules per simulated cell over the selected starts. boundary_neighbors.csv counts actual minimum-image neighbors on the sheet at the boundaries of each window. The denominator of the squared force fraction is the sum of squared norms of the net cross forces on all polymer atoms. It is a snapshot diagnostic, with no velocity information. Releases keep the original IDs only for tracking.
- pulses.py and spherical.py propagate each measured G through a linear heat equation for a 30 nm sphere. Compare an impulse with a 10 ns rectangle at identical input energy. pulse_sensitivity.csv reports the surface, core and fixed 0.30 nm polymer probe, an independent inverse-Laplace calculation at selected times and integrated surrogate hazards out to 10 µs. The infinite matrix reference checks the temperature field at selected times. It does not validate the kinetic model.
- report.py renders reviewed prose in studies.py and review.template.html with the measurements, links, plots and review.css. The archival interpretations are edited text. Reassess them if any input changes.
