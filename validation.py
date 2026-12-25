"""
Checks of the model (report, Section 4.4).

1. Collisions (Howitt). All links get the same loss, so every overlap on the
   same channel is a lost packet. The simulated PER must match
       1 - (1 - lambda (tau_P + tau_I) / 79) ** (N - 1)
2. Crowded vs uncrowded (Humaid). The same crowd with and without body loss.
   The drop in received power is compared with the "up to 16.5 dB" that
   Humaid and Moustafa measured.

Run with:  python validation.py
Results are saved in results/validation.npz.
"""

import numpy as np

import params as p
from crowd import central_mask, place_square
from propagation import loss_matrix
from simulation import run_seed, simulate_slots

# Check 1
N_LINKS = [2, 10, 25, 50, 100, 200]
N_RUNS = 5
PER_TOLERANCE = 0.05          # accepted relative error of the simulated PER (N >= 10)

# Check 2
HUMAID_DROP_DB = 16.5         # [dB] largest drop measured by Humaid and Moustafa
DISTANCE_BINS = np.array([0, 1, 2, 3, 5, 7, 10, 15, 20])   # [m]

# Settings for run_seed. Scenario A uses 0..7 and scenario B uses 8.
SEED_COLLISIONS = 100
SEED_CROWD = 200


def howitt_per(n_links):
    """Expected PER when every overlap on the same channel is a collision."""
    tau_i = p.TAU_P                                        # interferer sends the same packets
    q = p.PACKET_RATE * (p.TAU_P + tau_i) / p.N_CHANNELS   # chance that one interferer hits
    return 1 - (1 - q) ** (np.asarray(n_links) - 1)


def check_collisions():
    """Simulated PER of N links with equal loss. Returns an (N_LINKS, N_RUNS) array."""
    per = np.zeros((len(N_LINKS), N_RUNS))
    for a, n in enumerate(N_LINKS):
        # Everyone at the same loss: SIR is at most 0 dB, so any hit is a loss
        PL = np.full((n, n), p.PL0_DB)
        for r in range(N_RUNS):
            rng = np.random.default_rng(run_seed(SEED_COLLISIONS + a, r))
            _, link_per = simulate_slots(PL, p.N_SLOTS, np.ones(n, dtype=bool), rng)
            per[a, r] = np.nanmean(link_per)
    return per


def check_crowd():
    """
    Drop in received power caused by the bodies, for every density.

    Only links to people in the central quarter are used, as in scenario A.
    Returns (drop, drop_by_distance):
        drop             : (n_densities,) mean drop in dB over links up to the last bin
        drop_by_distance : (n_densities, n_bins) mean drop in dB, NaN if a bin is empty
    """
    n_d, n_b = len(p.DENSITIES), len(DISTANCE_BINS) - 1
    drop = np.full(n_d, np.nan)
    drop_by_distance = np.full((n_d, n_b), np.nan)

    for a, density in enumerate(p.DENSITIES):
        rng = np.random.default_rng(run_seed(SEED_CROWD + a, 0))
        positions, side = place_square(p.N_PEOPLE, density, p.MIN_SPACING, rng)
        measured = central_mask(positions, side)

        rssi_crowded = p.P_TX_DBM - loss_matrix(positions)
        rssi_uncrowded = p.P_TX_DBM - loss_matrix(positions, bodies=False)
        link_drop = (rssi_uncrowded - rssi_crowded)[measured]

        delta = positions[measured][:, None, :] - positions[None, :, :]
        distance = np.linalg.norm(delta, axis=2)
        other = distance > 0                               # leave out the own link

        drop[a] = np.mean(link_drop[other & (distance < DISTANCE_BINS[-1])])
        for b in range(n_b):
            in_bin = other & (distance >= DISTANCE_BINS[b]) & (distance < DISTANCE_BINS[b + 1])
            if np.any(in_bin):
                drop_by_distance[a, b] = np.mean(link_drop[in_bin])
    return drop, drop_by_distance


def main():
    print(f"1. Collisions: PER of N links with equal loss ({N_RUNS} runs of {p.SIM_TIME:g} s)")
    per = check_collisions()
    expected = howitt_per(N_LINKS)
    print("     N   simulated   Howitt   relative error")
    passed = True
    for n, sim, exp in zip(N_LINKS, per.mean(axis=1), expected):
        error = sim / exp - 1
        passed &= n < 10 or abs(error) < PER_TOLERANCE     # N = 2 has too few collisions
        print(f"  {n:4d}   {sim:9.4f}   {exp:6.4f}   {error:+.1%}")
    print("  PASSED" if passed else "  FAILED")

    print("\n2. Crowded vs uncrowded: mean drop in received power [dB]")
    drop, drop_by_distance = check_crowd()
    labels = [f"{lo}-{hi} m" for lo, hi in zip(DISTANCE_BINS[:-1], DISTANCE_BINS[1:])]
    print("  density " + "".join(f"{label:>9}" for label in labels) + f"{'all':>9}")
    for density, row, mean in zip(p.DENSITIES, drop_by_distance, drop):
        print(f"  {density:>7} " + "".join(f"{x:9.1f}" for x in row) + f"{mean:9.1f}")
    print(f"  Humaid and Moustafa measured up to {HUMAID_DROP_DB} dB; "
          f"the model allows at most {p.BODY_LOSS_MAX_DB:g} dB.")

    np.savez("results/validation.npz",
             n_links=np.array(N_LINKS), per=per, howitt=expected,
             densities=np.array(p.DENSITIES), distance_bins=DISTANCE_BINS,
             drop=drop, drop_by_distance=drop_by_distance, humaid_drop=HUMAID_DROP_DB)
    print("\nSaved results/validation.npz")


if __name__ == "__main__":
    main()
