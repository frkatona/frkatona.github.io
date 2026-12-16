"""Fit the temperature difference over a user-chosen interval in an NVE release."""
import argparse
from pathlib import Path

import numpy as np
from scipy.optimize import curve_fit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, help="four columns: step, T_carbon, T_matrix, E_total")
    parser.add_argument("--dt-fs", type=float, default=0.5)
    parser.add_argument("--start-ps", type=float, required=True)
    parser.add_argument("--stop-ps", type=float, required=True)
    parser.add_argument("--plot", type=Path, help="optional PNG path")
    args = parser.parse_args()
    if args.dt_fs <= 0 or args.stop_ps <= args.start_ps:
        parser.error("Supply a positive timestep and a nonempty fit interval.")
    table = np.loadtxt(args.file, comments="#", ndmin=2)
    if table.shape[1] != 4 or not np.all(np.isfinite(table)):
        parser.error("Expected four finite numeric columns.")
    step, carbon, matrix, energy = table.T
    if np.any(np.diff(step) <= 0):
        parser.error("Expected monotonically increasing steps from a single release.")
    t = step * args.dt_fs / 1000
    delta = carbon - matrix
    mask = (t >= args.start_ps) & (t <= args.stop_ps)
    if mask.sum() < 6:
        parser.error("Choose an interval containing at least six measurements.")
    t_fit = t[mask]
    elapsed = t_fit - t_fit[0]
    y = delta[mask]
    early = float(np.mean(y[:max(2, len(y)//10)]))
    if early <= 0:
        parser.error("No positive initial carbon-to-matrix temperature difference in this interval.")

    def decay(s, amplitude, tau):
        return amplitude * np.exp(-s / tau)

    params, _ = curve_fit(decay, elapsed, y, p0=(early, max(elapsed[-1]/4, 0.1)),
                          bounds=([0, 1e-7], [np.inf, np.inf]), maxfev=15000)
    model = decay(elapsed, *params)
    rmse = float(np.sqrt(np.mean((model - y)**2)))
    print(f"Window {t_fit[0]:.3g}-{t_fit[-1]:.3g} ps; tau {params[1]:.4g} ps; "
          f"amplitude {params[0]:.3g} K; residual RMS {rmse:.3g} K.")
    print(f"Full-release total energy range {np.ptp(energy):.5g} in input energy units.")
    if params[1] > elapsed[-1] or params[1] < np.median(np.diff(t_fit)):
        print("The fit window or sampling interval does not resolve this decay time.")
    if args.plot:
        import matplotlib.pyplot as plt
        fig, axes = plt.subplots(2, 1, sharex=True, figsize=(7, 6), constrained_layout=True)
        axes[0].plot(t, carbon, label="Carbon")
        axes[0].plot(t, matrix, label="Matrix")
        axes[0].set_ylabel("Phase temperature (K)")
        axes[0].legend()
        axes[1].plot(t, delta, color="0.6", label="Measured difference")
        axes[1].plot(t_fit, model, color="#145c78", lw=2, label="Fit in selected window")
        axes[1].set(xlabel="NVE release time (ps)", ylabel="Temperature difference (K)")
        axes[1].axhline(0, color="0.3", lw=0.6)
        axes[1].legend()
        fig.savefig(args.plot, dpi=180)
        plt.close(fig)


if __name__ == "__main__":
    main()
