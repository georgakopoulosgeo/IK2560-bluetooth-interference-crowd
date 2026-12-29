
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

import params as p
from crowd import advance_platform, local_density, place_platform
from propagation import loss_matrix
from simulation import run_seed, simulate_slots


MAX_TIME_S = 120.0  # safety limit; report estimates evacuation at about 40--80 s


def run_scenario_b(
    repulsion_strength: float,
    *,
    seed: int | None = None,
    max_time_s: float = MAX_TIME_S,
) -> dict[str, np.ndarray | float | int | bool]:

    if not np.isfinite(repulsion_strength) or repulsion_strength < 0:
        raise ValueError("repulsion_strength must be a non-negative finite number")
    if not np.isfinite(max_time_s) or max_time_s <= 0:
        raise ValueError("max_time_s must be a positive finite number")

    if seed is None:
        # Keep Scenario B's random stream separate from Scenario A's seeds.
        seed = run_seed(len(p.DENSITIES), 0)
    rng = np.random.default_rng(seed)

    n_people = p.N_PEOPLE
    positions = place_platform(
        n_people,
        p.PLATFORM,
        rng,
        min_spacing=2.0 * p.BODY_RADIUS,
    )
    person_ids = np.arange(n_people)

    # The report gives a mean speed
    desired_speeds = rng.normal(p.WALK_SPEED_MEAN, p.WALK_SPEED_STD, n_people)
    while np.any(desired_speeds <= 0):
        slow = desired_speeds <= 0
        desired_speeds[slow] = rng.normal(
            p.WALK_SPEED_MEAN, p.WALK_SPEED_STD, int(np.count_nonzero(slow))
        )

    n_steps = int(np.ceil(max_time_s / p.DT))
    n_slots = int(round(p.DT / p.T_SLOT))
    ber_history = np.full((n_steps, n_people), np.nan)
    per_history = np.full((n_steps, n_people), np.nan)
    density_history = np.full((n_steps, n_people), np.nan)
    position_history = np.full((n_steps, n_people, 2), np.nan)
    active_history = np.zeros((n_steps, n_people), dtype=bool)
    times = np.arange(1, n_steps + 1, dtype=float) * p.DT

    active_ids = person_ids.copy()
    steps_done = 0
    for step in range(n_steps):
        positions, exited = advance_platform(
            positions,
            p.DT,
            platform=p.PLATFORM,
            exit_width=p.EXIT_WIDTH,
            repulsion_strength=repulsion_strength,
            desired_speed=desired_speeds,
            max_speed_factor=1.3,
            interaction_radius=1.0,
            rng=rng,
        )


        keep = ~exited
        positions = positions[keep]
        active_ids = active_ids[keep]
        desired_speeds = desired_speeds[keep]
        steps_done = step + 1

        if active_ids.size:
            PL = loss_matrix(positions)
            measured = np.ones(active_ids.size, dtype=bool)
            ber, per = simulate_slots(PL, n_slots, measured, rng)
            density = local_density(positions, p.LOCAL_DENSITY_RADIUS)

            ber_history[step, active_ids] = ber
            per_history[step, active_ids] = per
            density_history[step, active_ids] = density
            position_history[step, active_ids] = positions
            active_history[step, active_ids] = True

        if (step + 1) % max(1, round(1.0 / p.DT)) == 0:
            print(f"time {times[step]:5.1f} s  people still on platform: {active_ids.size}")

        if active_ids.size == 0:
            break

    completed = active_ids.size == 0
    if not completed:
        print(
            f"Stopped at {times[steps_done - 1]:.1f} s with "
            f"{active_ids.size} people still on the platform."
        )

    return {
        "times_s": times[:steps_done],
        "ber": ber_history[:steps_done],
        "per": per_history[:steps_done],
        "local_density": density_history[:steps_done],
        "positions": position_history[:steps_done],
        "active": active_history[:steps_done],
        "person_ids": person_ids,
        "seed": int(seed),
        "repulsion_strength": float(repulsion_strength),
        "completed": bool(completed),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--repulsion-strength",
        type=float,
        required=True,
        help="proximity repulsion coefficient in m/s (must be calibrated)",
    )
    parser.add_argument("--seed", type=int, default=None, help="random seed for reproducibility")
    parser.add_argument(
        "--max-time",
        type=float,
        default=MAX_TIME_S,
        help=f"safety limit in seconds (default: {MAX_TIME_S:g})",
    )
    args = parser.parse_args()

    result = run_scenario_b(
        args.repulsion_strength,
        seed=args.seed,
        max_time_s=args.max_time,
    )
    output = Path("results/scenario_b.npz")
    output.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(output, **result)
    print(f"Saved {output}")


if __name__ == "__main__":
    main()
