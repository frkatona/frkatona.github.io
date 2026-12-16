# Study 11 · Model transferability

From the extracted workshop folder, run the following with Python, NumPy, SciPy and Matplotlib. These scripts work offline on the archived Study 5 and 6 data. They replace the analysis outputs in results/validation and the six-gap reference plot in concepts. Run diagnose.py after the first two; it reads their outputs.

```powershell
python validation/transfer.py
python validation/cooling.py
python validation/diagnose.py
python validation/mlip.py
python validation/figures.py
```

## Can a two-parameter contact model predict the other tilt?

The script checks all 39 coordinates in each of 16 benzene/hexamethyldisiloxane geometries against AB.geom in Study 6’s psi4_logs.zip. It uses PBE-D3(BJ)/def2-SVP interaction energies in kJ/mol from dft.csv. Counterpoise applies to the PBE term. Naphthalene and larger-basis calculations are excluded.

The primary gaps are 2.4, 2.8, 3.2, 3.7, 4.4 and 5.5 Å. The split column in predictions.csv marks 0° as fit and 50° as test. The four extra rows use 2.0 Å (extrapolation) and 2.6 Å (interpolation in gap). No extra row enters the main scores. The source curves were available before Study 11. This is a retrospective holdout, with no refitting to the 50° labels.

The gap is the smallest vertical coordinate on the rotated siloxane, measured from the benzene plane. For each of 12 × 27 interfragment atom pairs, use its actual 3D distance r. Take geometric means of the element distances and depths defined in transfer.py to get x and ε. These are the [UFF](https://doi.org/10.1021/ja00051a040) values used in the Study 6 comparison. Convert kcal/mol to kJ/mol with 4.184. This model includes benzene hydrogens and all cross pairs with no cutoff, so it differs from the six-carbon patch in Study 6.

- X12 = Σ ε (x/r)¹²
- X6 = −2 Σ ε (x/r)⁶
- Predicted energy = D [L¹² X12 + L⁶ X6]

D scales every well depth, L scales every pair minimum distance, and the energy goes to zero at infinite separation. The ordinary least-squares solution for coefficients a and b in a X12 + b X6 gives L = (a/b)^(1/6) and D = b²/a. Positive coefficients are required. Both multipliers are dimensionless. There is no adjustable offset, charge term or cutoff. See model.json for values, timings and scores. Bias is the mean signed error, RMSE the square root of the mean squared error and MAE the mean absolute error. All errors subtract the DFT reference. Minima refer only to the sampled primary gaps.

Try sorting the test rows by absolute residual. At the closest test geometry, compare the two terms a X12 and b X6 at 0° and 50°. Their cancellation makes the net energy sensitive to small changes in the repulsive term. A new functional form chosen after this comparison would need fresh validation poses.

## What can eight cooling pairs resolve?

The second analysis reuses the corrected 80 ps Study 5 curves.csv and cells.csv. For a given preparation, the 0.8× and 1.2× runs share starting conditions. Each draw retains both entire releases. The fitted adsorption model is independent of these molecular dynamics runs.

For each resample, average the sheet-minus-PDMS temperature traces at each attraction strength. Use the original Study 5 routine to fit an exponential over 0.025–80 ps and convert the rate to conductance G using the mean phase heat capacities and both sheet faces. Calculate G(1.2×)/G(0.8×). Separately subtract the two mean counts of PDMS atoms within 5 Å of the sheet per nm².

The eight entries in counts in resamples.csv correspond to the ordered seed list in cooling.json. A row represents 8! / ∏ nᵢ! ordered draws, where nᵢ counts appearances of seed i. Weight by multiplicity when calculating probabilities. The 2.5th and 97.5th percentiles use the first value where cumulative weight reaches each threshold. Enumeration removes Monte Carlo noise in the bootstrap, while sampling uncertainty remains. See [Efron (1979)](https://doi.org/10.1214/aos/1176344552).

- G08 and G12 use MW m⁻² K⁻¹. The ratio has no units. Contact changes use atoms per nm².
- omit_one.csv refits each seven-pair subset. These eight overlapping estimates are sensitivity checks. They are not eight additional experiments.
- To reproduce the figures alone, run only the final command. The input files include all computed numbers.

## Diagnostics after the score

diagnose.py runs only after the frozen score and writes diagnostics.json. It never changes model.json or predictions.csv. Fits that use the 50° energies explain the failure and are not candidate models. Any model chosen from them would need new validation geometries.

- Linearized standard errors of the two multipliers, and how far a 1% change in the distance multiplier moves the 50° prediction at 2.4 Å.
- Leave one 0° gap out: the error an in-orientation check would report, with the signs of its residuals.
- Refit on the 50° points alone, and one fit to all twelve points. Together these separate a poor functional form from parameters that do not transfer.
- def2-SVP against def2-TZVP at 2.6–3.2 Å from Study 6, as a scale for the reference's own uncertainty.
- A sign test on the copy-versus-model count.
- Small-sample checks on the paired bootstrap: a Student t interval for the contact change from the eight paired differences, and a t interval on the log ratio from the eight leave-one-out estimates. With eight values a percentile interval is about a quarter narrower than the t interval.

## Does a pretrained machine-learned potential transfer?

mlip.py scores [MACE-MP-0](https://doi.org/10.1063/5.0297006) (medium, checkpoint 2023-12-03-mace-128-L1_epoch-199.model, 44 MB, MIT licence) on all 16 geometries with no refitting. It needs two extra packages:

```powershell
pip install mace-torch==0.3.17 torch-dftd==0.5.3
```

The first run downloads the checkpoint into ~/.cache/mace; pass `--model PATH` to use a local copy. The script refuses a checkpoint whose SHA-256 differs from 01bfe22100139f424713cf921144e5509cbe353d67aa9fa1be9c6e1e0ed35845. It runs on the CPU by default (`--device cuda` also works); for 39-atom dimers the CPU was faster, and the two agree to 1e−11 kJ/mol.

- The network was trained on about 1.6 million PBE calculations of inorganic crystals (the MPtrj set), so no Study 6 energy enters it and both tilts are held out.
- Interaction energy = E(dimer) − E(benzene) − E(siloxane) at the archived rigid geometries, in float64.
- D3(BJ) is added with PBE parameters, two-body, as in Study 6. The script stops unless it reproduces Study 6's D3BJ_kJ_mol to 0.01 kJ/mol (it agrees to 1e−5), so the remaining error belongs to the network.
- mlip.csv lists, per geometry, the network part, D3, their sum, the residual, the network part minus counterpoise PBE (def2-SVP, and def2-TZVP where computed) and the two-parameter fit.
- mlip.json holds the scores and one diagnostic chosen after seeing them: the 50° prediction minus the 0° error at the same gap (a minimal Δ-learning correction). Treat it as a lead to test on new geometries.
- figures.py draws mlip.png when mlip.csv exists.
