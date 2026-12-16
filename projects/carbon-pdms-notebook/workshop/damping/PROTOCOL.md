# Study 16 • Changing the hot thermostat alone

14 December 2026 · Decisions recorded before running the 500 fs branches

## Why this comparison

From identical driven starts, the 80 ps whole-phase conductance averaged by totals was 71.7 during heating and 18.1 MW m⁻² K⁻¹ after switching both baths off. The release fit gave 17.4. The fitting method alone therefore looks unlikely to explain the gap. A Langevin bath perturbs atomic motion as well as supplying energy. We ask whether coupling the hot bath more weakly changes the apparent conductance. A 500 fs damping time makes the friction coefficient one fifth as large as at 100 fs. The random forcing also changes in amplitude. The thermostat still acts on every integration step.

## What stays fixed

Repeat the 12 heated 80 ps branches, changing only the hot damping from 100 to 500 fs. Preserve 350 K on the carbon bath, 300 K on the original cold polymer group, 100 fs cold damping, velocities, coordinates, interactions, 0.25 fs step, MPI layout, random seeds and measurement schedule. Each branch restarts from its corresponding 100 fs checkpoint. Never seed a new comparison with a 500 fs endpoint. This design avoids accumulated structural differences at the start of each pair. It estimates the effect of switching damping over 80 ps from a previously strongly driven history. It cannot establish a long-time steady state at 500 fs. Reusing seeds matches the random initialization, without requiring the trajectories to stay synchronized.

## What decides the interpretation

- The primary comparison is 500 fs versus 100 fs over 0–80 ps. For each preparation add the four signed transfers Q and the four whole-phase temperature integrals D before computing G = ΣQ / (2A ΣD). Report absolute differences, ratios, and a descriptive total across all cells. Flag D ≤ 0 and retain signed Q and D. Show each pair, without treating the four related starts as independent packings. There are three selected preparations.
- Report actual sheet and PDMS temperatures and heat flux separately. A weaker bath can lower the temperature gap and directly reduce power even if interfacial transport is unchanged. Compare the local 5 Å thermometer as a sensitivity check. Keep the previous releases as a fixed contextual reference.
- Check 0–10, 0–20, 0–40 and 40–80 ps, and omit one cell or one split index at a time. The second half tests whether the initial adjustment dominates. A change that reverses with a cell or a window deserves caution. If the actual gaps diverge, matching the gap in a separate control takes priority over attributing a microscopic mechanism to the bath.
- Verify input hashes, initial physical states, direct Lennard-Jones cross forces at both boundaries, and integrated current against both phase energy accounts, recording any total energy imbalance. Use the original Study 16 definitions and units. See [LAMMPS Langevin documentation](https://docs.lammps.org/fix_langevin.html) and [the preceding protocol](../matched/PROTOCOL.md).
