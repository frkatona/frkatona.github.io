# Cold-side control • 18 December 2026

## Choices before production

Study 16 gave whole-phase conductance estimates of 71.7 for two 100 fs baths, 53.9 after weakening the hot bath alone, and 18.1 MW m⁻² K⁻¹ on free release. Does a fivefold increase in cold damping also change the energy that actually crosses the interface? A slower sink can alter polymer heat storage. Simply reading the sink power could mistake that change for interfacial transport.

Use the same three preparations and the four existing driven checkpoints in each, matching all 12 starts with the original 100/100 fs branches. Change only the polymer Langevin damping from 100 to 500 fs. Keep its 300 K target, fixed atom IDs, carbon at 350 K with 100 fs damping, input interactions, 0.25 fs step, six MPI ranks, random seeds, 80 ps duration and sampling. Reuse the original checkpoints for every split so earlier cold-side changes cannot propagate into later pairs. Four starts from a preparation share a history. Treat the three cells as the independent units, with no claim of population significance.

Use integrated signed force work Q and integrated sheet minus whole-PDMS temperature difference D over 0–80 ps as in the matched experiment. Compute G = ΣQ/(2A ΣD) per cell and over all cells. The denominator uses two projected sheet faces. Retain signed totals and flag any D ≤ 0. Compare actual temperature gaps, heat flux, sheet input, sink withdrawal and stored energy separately. Check 0–10, 0–20, 0–40 and 40–80 ps, the local 5 Å thermometer, omission of one preparation or split time, and exclusion of pairs where the sink overlaps the 5 Å region. Check initial states, force sums, thermostat logs and both phase energy balances. Interpret changes cautiously if the sign shifts with the preparation, thermometer or window.

Compare to the existing hot-only test for context. Only three of the four damping combinations will have been measured. An interaction between the settings cannot be inferred without the fourth. This is a switching experiment, with no assumption that these small cells have reached a steady state.
