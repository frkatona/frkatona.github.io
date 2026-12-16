"""Write the species file that rates.py reads: one ladder level's electronic energies plus DFT frequencies.

    python make_species.py LADDER.json FREQDIR LEVEL OUT.json

LEVEL is a key of ladder.json's total_Eh table (e.g. focal_point or pbe0_svp). The ring (H2SiO)3 is
D3h at the PBE0-D3(BJ)/def2-SVP minimum (planar, six equal Si-O bonds), so its rotational symmetry
number is 6; every other species is C1 or Cs and gets 1. Frequency files are FREQDIR/<name>.json, except
that reactant_<label> reads FREQDIR/<label>.json when no FREQDIR/reactant_<label>.json exists.
"""
import json
import sys
from pathlib import Path

SIGMA = {"ring": 6}


def main(ladder_path, freqdir, level, out):
    energies = json.loads(Path(ladder_path).read_text())["total_Eh"][level]
    freqdir = Path(freqdir).resolve()
    species = {}
    for name, energy in energies.items():
        freq = freqdir / f"{name}.json"
        if name == "reactant":
            freq = freqdir / "prereactive.json"
        elif not freq.exists() and name.startswith("reactant_"):
            freq = freqdir / f"{name.split('_', 1)[1]}.json"
        species[name] = {"freq": str(freq), "energy_Eh": energy, "sigma": SIGMA.get(name, 1)}
    Path(out).write_text(json.dumps(species, indent=1))
    print(f"{level}: {', '.join(species)}")


if __name__ == "__main__":
    main(*sys.argv[1:5])
