# Study 7 · Periodic graphite binding

Use the bundled carbon PAW potential from the [Quantum ESPRESSO pseudopotential archive](https://pseudopotentials.quantum-espresso.org/upf_files/C.pbe-n-kjpaw_psl.1.0.0.UPF). The driver checks its SHA-256 before launch. These calculations used [the QMatSuite Windows build of Quantum ESPRESSO 7.5](https://github.com/QMatSuite/quantum-espresso-windows-exe/releases/tag/qe-7.5-win-oneapi-msmpi). Its distribution archive matched the release SHA-256 e50ec7368a5b7a964eb5084e0a13464ba2628d4e147c16227e876002ea34fdf7.

From this directory, run:

```
python scan.py PATH_TO_PW graphite_runs
python analyze.py graphite_runs ../../results/periodic
```

Each folder contains a four-atom cell, the engine log and one accepted total energy. The input fixes the lateral lattice constant at 2.46 Å. The energy column in Ry is per cell. The relative energies subtract the lowest energy for that method and numerical setting, convert to meV and divide by four atoms. These differences measure the cost of changing the spacing within the sampled interval. An exfoliation energy would require a separate isolated-layer reference.
