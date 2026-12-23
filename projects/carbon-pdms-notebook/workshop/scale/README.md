# Study 17 and supporting tests

Start in this folder with Python 3.13, NumPy 2 or later, SciPy and Matplotlib. For the main numerical tables run these in order. The paths are relative to each script. The bundled ZIPs hold observations and inputs for analysis without executing the MD or electronic structure engines. Work on a copy for reruns.

    python cure.py
    python film.py
    python threshold.py
    python depth.py
    python measure.py check
    python enthalpy.py
    python waveform.py check
    python recovery.py
    python stress.py
    python strain.py
    python plane.py
    python endpoints.py
    python forces.py
    python axes.py
    python slope.py
    python figures.py

All output tables are under results/scale. The separate joint analysis must be present to include its conductance. PROTOCOL.md, OFF_AXIS.md and BASIS.md distinguish the initial design from the follow-ups. The earlier review is preserved as the rationale for this work.

## First comparison to an independent film

Use measured data on a common mount. Start with the blanks films.csv, cooling.csv and withheld.csv. The code is limited to stationary on-axis heating by a constant Gaussian source, the film and silica properties of Study 17, linear heat loss, and a single shared effective backing coefficient. The moving case and thickness sweep in film.py are separate scenarios. Check that the laser intensity is peak irradiance. For a Gaussian with radius w at 1/e², peak irradiance is 2P/(πw²). Use consistent area units.

1. Put exactly two rows in films.csv. Use distinct sample names and roles fit and test. Enter film thickness in µm, silica thickness and 1/e² radius in mm, peak incident W/cm², duration in s, ambient °C, decimal reflection and transmission fractions, and seconds to simulate after turn-off. Record actual composition and beam profile separately. Choose the held-out sample before looking at its temperature trace.
2. Measure total R and T with diffuse light included. Assign only film absorption after correcting for substrate effects. The model assumes a transparent support, a single pass, and A = 1 − R − T. It uses −ln[T/(1−R)] as the optical depth. Strong scattering, opaque samples or substrate heating require independent depth information. Do not force those samples through this model.
3. Fill cooling.csv for the fit sample only. Include at least five increasing timestamps from turn-on at or after the end of irradiation. Record measured surface and rear silica temperatures in °C. Only the latter enters the least-squares objective. Determine uncertainty, sensor response and emissivity separately.
4. Run the prediction step. Archive the predictions and settings before scoring. The output uses exclusive creation to prevent accidental replacement. Search bounds on the rear cooling coefficient are 1 to 5000 W m⁻² K⁻¹. A boundary result means the fit needs review.
5. Use withheld.csv for the test film, including heating and cooling inside the predicted time span. Score at matched timestamps. Report surface and rear errors separately. Compare residuals with sensor uncertainty, spot placement, beam calibration and the uncertainty of A. One fit cannot establish that the model uniquely identifies heat loss.

    python measure.py predict films.csv cooling.csv predictions.csv
    python measure.py score predictions.csv withheld.csv

The check command generates synthetic records on a finer grid in a temporary directory. It tests parameter recovery, label separation and interpolation. It contains no physical observations. Collect with the thermal data a separate filled and unfilled comparison of Si–H conversion, residual DSC heat and mechanical gel time. Include a matched oven program and reserve a complete thermal program for testing. Avoid inferring volatile yield or final crosslink density from the two cure indicators.

## Numerical conventions

The beam model uses lateral Fourier modes and finite volumes in depth with half-layer resistances. Stationary measurements continue to 90 s, scan histories to 8 s. The pulse is on during 0–60 s or the 3 s scan. In film.csv the reference, weak and fixed cases vary amplitude at one profile. The skin case changes only deposition depth. Thin and thick change thickness at fixed absorption coefficient. threshold.py and depth.py couple absorption to the exponential profile. The temperature limit of 130 °C is a reporting cutoff. The ramp rates already exceed the neat-material calibration. R and C columns in cure outputs refer to normalized rheological and calorimetric variables. R in films.csv instead denotes optical reflectance.

Bardelli et al. (2021), https://doi.org/10.1002/app.51013, Tables 1 and 2 supply gel times and rate parameters. The rheological solution uses the limit of an immediate positive seed, since a solver initialized exactly at zero could stay there. We use 1 min at 25 °C followed by the nominal ramps with optional holds. The mechanical benchmark uses the crossing of storage and loss moduli. The fit and the seven programs come from the same study. Katona & Lear (2025), https://doi.org/10.1021/acs.jpcc.5c02971, report a 1% carbon-black system at 808 nm, 3.5 W/cm² for 60 s. Only the exposure scale comes from that experiment. The model thickness, optical profile, mount and Gaussian convention are assumptions.

## Pulse data

For one isolated 30 nm radius particle, enter time in ns starting at zero and nonnegative absorbed watts per particle in pulse.csv. This requires an absorption cross section or another calibration. Never use the full laser power as one particle's absorbed power. Input is linear between knots and zero after the last one. Reduce dense traces to a manageable number of knots while checking the integrated energy. The example G is a sensitivity setting.

    python waveform.py pulse.csv 71.7227 probe.csv

The impulse, 10 ns rectangle and Gaussian with 10 ns full width at half maximum use equal energy. The Gaussian is normalized over ±6 standard deviations. The center is 25.48 ns after time zero. The 1000 and 1600 K labels encode 700 and 1300 K of isolated temperature rise at constant capacity. The variable model integrates the Study 13 JANAF curve normalized at 300 K and inverts its piecewise linear heat-capacity integral. The sphere is isothermal, the matrix is constant-property and the outer boundary at 15 µm is insulated. Integrals of temperature rise at 0.30 nm into the matrix run to 10 µs. They are not chemical conversion integrals.

## Recreating engine observations

For LAMMPS use the same 22 July 2025 Update 4 build, MPI and packages as Study 5. Use paths without spaces for the benchmark. Download the native COMPASS and OPLS files and input/density_HeatCapacity_IsothermalCompressibility/eq.data from https://github.com/WuGroup-XJTLU/PDMS_benchmark/tree/0053fda8449797e7e2b0790426cfc52dcd023e3e . Keep its folder structure. The original data hashes are checked in the launchers. Replace capitalized paths with the full local paths. Use fresh working directories.

    python bulk.py LMP BENCHMARK BULK_DIR
    python opls.py LMP BENCHMARK BULK_DIR
    python recovery.py BULK_DIR
    python stress.py LMP
    python strain.py LMP
    python plane.py LMP PLANE_DIR
    python endpoints.py LMP

stress.py LMP re-evaluates the archived snapshots. The paired 12 ps branches use three MPI ranks. Pressure contributions include kinetic terms and per-atom virials divided by the full system volume. Snapshots use distances to a circular mean plane and periodic nearest-carbon distances. The COMPASS 16 ps branches use five ranks each, OPLS three. Lateral changes are per length. Each starting configuration contributes only one pair, regardless of the number of time bins.

For the reference fragments use Psi4 1.11 and dftd3 in the Study 6 environment. Each queue uses two processes with three threads each. For the predictions use the Study 11 environment and pinned MACE-MP-0 model, 2023-12-03-mace-128-L1_epoch-199.model. The commands distinguish regenerating observations from analyzing the distributed records.

    python queue_dft.py DFT_DIR
    python queue_axes.py AXES_DIR
    python queue_basis.py BASIS_DIR
    python mace_predict.py MODEL_PATH DFT_DIR
    python mace_predict.py MODEL_PATH AXES_DIR extra
    python forces.py DFT_DIR
    python axes.py AXES_DIR
    python slope.py BASIS_DIR

The main force screen uses eight SVP geometries, plus two older geometries repeated at TZVP for energy sensitivity. The secondary screen adds eight lateral and rotational geometries. The targeted TZVP comparison repeats the two naphthalene geometries with the greatest normal-force disagreement. Each point includes the complex and two ghost-monomer calculations. Raw MACE predictions are archived separately and geometry hashes are checked in the analysis. Neither the MACE weights nor third-party engine binaries are redistributed.
