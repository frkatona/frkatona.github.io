"""A two-site contact model over a smooth graphitic plane. Standard library only."""
import argparse
import math
import random
import statistics
import time


KB_EV_K = 8.617333262e-5
HEIGHT_MIN, HEIGHT_MAX = 2.0, 12.0  # Angstroms, measured from the sheet.
HALF_LENGTH = 1.55  # half the distance between interaction sites in Angstroms
Z_MINIMUM = 3.7  # minimum of one site's 10-4 sheet potential, Angstroms
CONTACT_HEIGHT = 4.5  # both sites must be below this height, Angstroms
SITE_DEPTH_EV = 0.050  # illustrative energy per site


def sheet_energy(height, depth):
    ratio = Z_MINIMUM / height
    return depth * ((2 / 3) * ratio**10 - (5 / 3) * ratio**4)


def fragment_energy(height, cosine, depth):
    vertical_offset = HALF_LENGTH * cosine
    return (sheet_energy(height + vertical_offset, depth)
            + sheet_energy(height - vertical_offset, depth))


def in_contact(height, cosine):
    return height + HALF_LENGTH * abs(cosine) < CONTACT_HEIGHT


def grid_probability(depth, thermal_energy, nheight=640, nangle=240):
    """Midpoint quadrature in height and cos(theta), the orientational measure."""
    total = contact = 0.0
    for i in range(nheight):
        height = HEIGHT_MIN + (i + 0.5) * (HEIGHT_MAX - HEIGHT_MIN) / nheight
        for j in range(nangle):
            cosine = -1 + (j + 0.5) * 2 / nangle
            weight = math.exp(-fragment_energy(height, cosine, depth) / thermal_energy)
            total += weight
            if in_contact(height, cosine):
                contact += weight
    return contact / total


def chain(depth, thermal_energy, steps, seed, start_height):
    rng = random.Random(seed)
    height, cosine = start_height, 0.0
    energy = fragment_energy(height, cosine, depth)
    accepted = contact = 0
    burn = steps // 5
    for step in range(steps):
        new_height = height + rng.uniform(-1.0, 1.0)
        new_cosine = cosine + rng.uniform(-0.45, 0.45)
        if HEIGHT_MIN <= new_height <= HEIGHT_MAX and abs(new_cosine) <= 1:
            new_energy = fragment_energy(new_height, new_cosine, depth)
            change = new_energy - energy
            if change <= 0 or rng.random() < math.exp(-change / thermal_energy):
                height, cosine, energy = new_height, new_cosine, new_energy
                accepted += 1
        if step >= burn and in_contact(height, cosine):
            contact += 1
    return contact / (steps - burn), accepted / steps


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--steps", type=int, default=100_000, help="proposals per chain")
    parser.add_argument("--replicas", type=int, default=4)
    parser.add_argument("--temperature", type=float, default=300)
    args = parser.parse_args()
    if args.steps < 20 or args.replicas < 2 or not 10 <= args.temperature <= 3000:
        parser.error("Use at least 20 steps, two replicas, and a temperature of 10-3000 K.")
    thermal_energy = KB_EV_K * args.temperature
    start = time.perf_counter()
    print("depth_scale   P_contact_MC   SD_across_chains   P_contact_grid   accept")
    for case, scale in enumerate((0.8, 1.0, 1.2)):
        depth = SITE_DEPTH_EV * scale
        results = [chain(depth, thermal_energy, args.steps, 2027 + 1009 * i + 23 * case,
                         4.0 if i % 2 == 0 else 9.5) for i in range(args.replicas)]
        probabilities, acceptance = zip(*results)
        reference = grid_probability(depth, thermal_energy)
        print(f"{scale:11.1f}   {statistics.mean(probabilities):12.4f}"
              f"   {statistics.stdev(probabilities):16.4f}   {reference:14.4f}"
              f"   {statistics.mean(acceptance):6.3f}")
    print(f"{args.replicas * args.steps * 3:,} proposals plus three reference grids"
          f" in {time.perf_counter() - start:.2f} s.")


if __name__ == "__main__":
    main()
