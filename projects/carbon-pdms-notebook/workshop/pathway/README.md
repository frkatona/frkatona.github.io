# Study 8 pathway scripts

Siloxane ring closure on model B, HO–SiH₂–(O–SiH₂)₂–O–SiH₃ (18 atoms): the hydroxyl oxygen attacks the third silicon while its hydrogen moves to the leaving oxygen, giving the ring (H₂SiO)₃ and H₃SiOH. Geometries, frequencies and the path use PBE0-D3(BJ)/def2-SVP with a (99, 590) DFT grid; settings and the shared atom order are in `pathway_common.py`. Results are in `../../results/pathway`.

## Requirements

- Psi4 1.11 (with optking 0.5 and `s-dftd3` for D3) and its Python, which runs every script here except `rates.py` and `make_species.py` (plain numpy).
- ASE 3.30 on `PYTHONPATH`.
- On Windows, numpy.linalg in the conda Psi4 environment crashes unless Psi4 is imported first; the scripts that need it do so.
- The DF-CCSD(T) step caps Psi4 memory at 1,900 MB, because the Windows `fnocc` build fails with "not enough memory" for larger requests.

## Scripts

| Script | Job |
| --- | --- |
| `build_models.py` | rough starting geometries in the shared atom order |
| `psi4_job.py` | one Psi4 job: `aseopt` (ASE BFGS minimum), `opt` (optking minimum), `ts` (RS-PRFO saddle), `freq`, `irc`, `energy` |
| `neb_psi4.py` | NEB with one Psi4 process per image; `--report-only` summarizes a stopped band |
| `make_band.py` | seeds a band from a chain of geometries at equal spacing |
| `run_model_b_part1.sh` | NEB → Hessian at the highest image → saddle → frequencies → IRC both ways → optimized IRC ends |
| `conformers.py` | random-torsion conformer search with `aseopt` |
| `ladder.py` | single points up to a CCSD(T)/CBS focal-point estimate |
| `make_species.py`, `rates.py` | thermochemistry (quasi-RRHO), Eyring rates with Wigner tunnelling, half-life temperatures |
| `assemble_results.py` | copies everything into `results/pathway` |
| `time_psi4.py` | cost of each level on models B and C |

## What was run, in order

Run from an empty folder such as `runs/B`, with `S` the path to this folder and `PY` the Psi4 Python.

```
PY $S/build_models.py start
PY $S/psi4_job.py opt start/ring_guess.xyz opt/ring                 # separated products, optking
PY $S/psi4_job.py opt start/silanol_guess.xyz opt/silanol
PY $S/psi4_job.py aseopt start/extended_partial.xyz opt/extended      # planar zigzag
PY $S/psi4_job.py aseopt start/extended_partial.xyz opt/fold --fmax 0.05 --restraints "[[7, 4, 3.0, 1.0], [7, 5, 2.9, 1.0]]"
PY $S/psi4_job.py aseopt opt/fold.xyz opt/reactant                    # both end at the same mirror-symmetric
                                                                      # stationary point (7 imaginary modes)
PY $S/psi4_job.py aseopt start/product_fragments.xyz opt/product
PY $S/neb_psi4.py opt/reactant.xyz opt/product.xyz neb_full --images 9 --threads 3 --grid 75,302
    # stopped after 63 calls: most images were chain folding; image 6 was a lower, H-bonded fold
PY $S/psi4_job.py aseopt start/band_full_06.xyz opt/prereactive      # folded pre-reactive minimum
REACT=opt/prereactive SEED="start/band_full_07.xyz start/band_full_08.xyz start/band_full_09.xyz" \
    PY=... S=... bash $S/run_model_b_part1.sh                         # seeded NEB on the reaction step
    # its climbing stage oscillated; stopped, then: PY $S/neb_psi4.py ... neb --report-only
REACT=opt/prereactive SKIP_NEB=1 PY=... S=... bash $S/run_model_b_part1.sh   # saddle, frequencies
PY $S/psi4_job.py irc ts/ts.xyz irc/forward  --hessian freq/ts.hess --direction forward  --points 30
PY $S/psi4_job.py irc ts/ts.xyz irc/backward --hessian freq/ts.hess --direction backward --points 30
PY $S/psi4_job.py aseopt irc/forward_last.xyz opt/irc_forward_end     # likewise backward
PY $S/conformers.py opt/prereactive.xyz conformers --count 12        # stopped after 7 starts
PY $S/psi4_job.py aseopt conformers/c01.xyz opt/open                  # most open chain, then freq
PY $S/psi4_job.py freq opt/<name>.xyz freq/<name>                     # every minimum and the saddle
PY $S/ladder.py geometries ladder                                     # reactant (= prereactive), reactant_open,
                                                                      # ts, product, ring, silanol
py make_species.py ladder/ladder.json freq focal_point species_focal_point.json
py rates.py species_focal_point.json rates
py make_species.py ladder/ladder.json freq pbe0_svp species_pbe0_svp.json
py rates.py species_pbe0_svp.json rates_pbe0_svp
PY $S/assemble_results.py . ../../outputs/carbon_pdms_notebook/results/pathway
py ../../outputs/carbon_pdms_notebook/results/pathway/plot_pathway.py
```

## Lessons from this run

- A planar zigzag start keeps its mirror plane under any symmetric optimizer, so the "minimum" it reaches can be a saddle. Check every minimum with frequencies, or break the symmetry first.
- An NEB from that structure spent most images on chain folding. Start from the pre-reactive complex instead.
- With nine images, the four-centred region was too sparsely sampled for the climbing image to settle. The highest image of the plain band was still a good start for RS-PRFO with an exact Hessian.
- optking 0.5's IRC needs the method and basis passed separately (`psi4_job.py` does this), and its product-side branch stopped with an algorithm error in the flat region; optimizing the last point finishes the descent.
- With `no_com`/`no_reorient`, the thermochemistry Psi4 prints uses moments of inertia about the coordinate origin. `rates.py` recomputes it about the centre of mass.
