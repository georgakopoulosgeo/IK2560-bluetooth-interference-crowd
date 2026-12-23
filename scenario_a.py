"""
Static crowd at different densities (report, Scenario A, Listing 3).

For every density and every seed:
    1. place 1000 people in a square (crowd.py)
    2. build the loss matrix between all people (propagation.py)
    3. simulate 10 s of Bluetooth traffic (simulation.py)
    4. keep the BER of the people in the central quarter
Then save a few numbers per run to results/scenario_a.npz.
plots.py reads that file and draws BER against density.

Run with:  python scenario_a.py
"""

import time

import numpy as np

import params as p
from crowd import central_mask, place_square
from propagation import loss_matrix
from simulation import run_seed, simulate_slots


def run_one(density_index, run):
    """One Monte Carlo run: one density, one seed. Returns the measured BERs and PERs."""
    density = p.DENSITIES[density_index]
    seed = run_seed(density_index, run)
    rng = np.random.default_rng(seed)      # one generator for the whole run

    # 1. People (positions do not change in scenario A)
    positions, side = place_square(p.N_PEOPLE, density, p.MIN_SPACING, rng)

    # 2. Who we measure: only the central quarter, so everyone measured is
    #    surrounded by crowd (people at the edge would see less interference)
    measured = central_mask(positions, side)

    # 3. Loss between every pair of people (distance + bodies in between)
    PL = loss_matrix(positions)

    # 4. Bluetooth traffic for N_SLOTS slots
    ber, per = simulate_slots(PL, p.N_SLOTS, measured, rng)

    return ber[measured], per[measured], seed


def main():
    n_d, n_r = len(p.DENSITIES), p.N_SEEDS

    # Results: one number per (density, run)
    seeds = np.zeros((n_d, n_r), dtype=int)
    mean_ber = np.zeros((n_d, n_r))      # mean BER of the measured links
    p95_ber = np.zeros((n_d, n_r))       # 95th percentile of their BER
    share_ok = np.zeros((n_d, n_r))      # share of links with BER < BER_LIMIT
    mean_per = np.zeros((n_d, n_r))      # mean packet error rate
    n_measured = np.zeros((n_d, n_r), dtype=int)

    for d, density in enumerate(p.DENSITIES):
        for r in range(n_r):
            t0 = time.time()
            ber, per, seed = run_one(d, r)
            ber = ber[~np.isnan(ber)]            # drop links that sent no packet
            per = per[~np.isnan(per)]

            seeds[d, r] = seed
            mean_ber[d, r] = np.mean(ber)
            p95_ber[d, r] = np.percentile(ber, 95)
            share_ok[d, r] = np.mean(ber < p.BER_LIMIT)
            mean_per[d, r] = np.mean(per)
            n_measured[d, r] = ber.size
            print(f"density {density:>4} /m^2  run {r:2d}  seed {seed}  "
                  f"mean BER {mean_ber[d, r]:.2e}  ok {share_ok[d, r]:.0%}  "
                  f"({time.time() - t0:.1f} s)")

    np.savez("results/scenario_a.npz",
             densities=np.array(p.DENSITIES), seeds=seeds,
             mean_ber=mean_ber, p95_ber=p95_ber, share_ok=share_ok,
             mean_per=mean_per, n_measured=n_measured)
    print("Saved results/scenario_a.npz")


if __name__ == "__main__":
    main()
