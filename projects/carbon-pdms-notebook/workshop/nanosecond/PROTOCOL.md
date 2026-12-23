# Study 18 · One-nanosecond convergence test · 19 December 2026

## Decisions before launch

The question is whether the effect of cooling distance survives longer averaging once the polymer has been driven for 360 ps. Over 200–360 ps, moving the sink reduced pooled heat flux by 38.5%, but the local conductance contrast reversed sign between windows. No individual 80 ps test passed all four checks. To avoid selecting a favorable interval, use all six saved states and all subsequent data.

### Literature and expectations

1. Di Pierro et al. [Nanomaterials 11, 1252 (2021)](https://doi.org/10.3390/nano11051252) used relaxation and 12 uncorrelated simulations for graphene/PDMS. This motivates independent preparations and two-face area normalization. Their multilayer result cannot calibrate our single-sheet driven model.
2. Li et al. [J. Chem. Phys. 151, 234105 (2019)](https://doi.org/10.1063/1.5132543) show that reservoir treatment matters in driven solids. With a similar sheet-to-bath temperature gap and a longer path through polymer, expect lower flux for distant cooling in both pooled windows. The approximate resistance per area is 1/G_contact + L/k_polymer. That heuristic assumes a steady, planar, diffusive path. Do not fit it to these nanometre cells. No sign is predicted for the 5 Å local conductance difference.
3. Grossfield et al. [Living J. Comput. Mol. Sci. 1, 5067 (2018)](https://doi.org/10.33011/livecoms.1.1.5067) discuss correlations and blocks. If fluctuations are stationary and short-lived, averaging four times longer should reduce spread, with a factor of two reduction in standard error only in the independent-block limit. Expect smaller typical absolute storage fractions and smaller relative changes between halves for 320 ps than 80 ps. No convergence time is assumed.
4. Yang et al. [Applied Energy 381, 125134 (2025)](https://doi.org/10.1016/j.apenergy.2024.125134) linked polypropylene density and heat transmission at graphene. That analogy motivates tracking PDMS packing. A possible association of greater local occupancy with greater local G is exploratory. A whole-cell pressure tensor does not measure contact stress.

The project contribution is the matched comparison across timescales with a moving spatial sink, local and bath thermometry, pressure, contact counts and independent heat accounting on the same three parent packings. This is a robustness test. No claim of field-wide priority.

### Design and checks

Continue 360–1000 ps with the same interactions, geometry, thermostat targets and damping, dynamic zones, MPI partition count, 0.25 fs step and fresh Langevin streams paired by parent. Verify all six source hashes and continuity under periodic boundaries. Retain checkpoints every 20 ps. Each 320 ps window includes 1,280,000 steps per branch. The whole 640 ps is a sensitivity analysis. Keep the eight 80 ps subwindows and 40 ps halves. Report both 360–680 and 680–1000 ps regardless of outcomes.

The primary estimate is signed heat divided by two-face area times the integral of the sheet minus local PDMS temperature. Pool by adding numerators and denominators. Give paired far versus near changes, flux, bath G and a translation-corrected temperature check. Flag nonpositive heat or gap. Require absolute polymer storage ≤10% of transferred heat, both energy discrepancies ≤5%, difference between half-window G estimates ≤10% of full-window G and temperature changes ≤2 K between halves for all four monitored temperatures. Require both 320 ps tests and the combined 640 ps test per trajectory to support sustained stability. Compare each trajectory’s median absolute storage and median relative half-window discrepancy across its eight short and two long intervals. These nested summaries are descriptive. Only three independent parent families exist.

Track PDMS atom count within 5 Å divided by both face areas and whole-box normal pressure Pzz. Compare changes between long windows. Within each trajectory inspect association with G across 80 ps subwindows and after first differencing. Inspect numerator and temperature gap separately. Correlated intervals cannot support independent-sample significance tests. Count, temperature and contact membership share atoms. A correlation cannot establish causality. Keep competing explanations such as packing and reservoir placement visible.
