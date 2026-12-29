#Crowd geometry and movement helpers for the two project scenarios.

#Scenario A -> place_square and central_mask.
#Scenario B -> place_platform, advance_platform`` and
#local_density

from __future__ import annotations

from collections import defaultdict
from itertools import product

import numpy as np
import params as p


_NEIGHBOUR_OFFSETS = tuple(product((-1, 0, 1), repeat=2))


def _as_positions(positions: np.ndarray) -> np.ndarray:
    """Return positions as a finite (N, 2) float array."""
    points = np.asarray(positions, dtype=float)
    if points.ndim != 2 or points.shape[1] != 2:
        raise ValueError("positions must have shape (N, 2)")
    if not np.all(np.isfinite(points)):
        raise ValueError("positions must contain only finite coordinates")
    return points


def _candidate_pairs(points: np.ndarray, min_spacing: float):
    """Yield nearby index pairs using cells of width ``min_spacing``."""
    cells = np.floor(points / min_spacing).astype(int)
    buckets: dict[tuple[int, int], list[int]] = defaultdict(list)
    pairs: list[tuple[int, int]] = []

    for i, (cx, cy) in enumerate(cells):
        for dx, dy in _NEIGHBOUR_OFFSETS:
            for j in buckets.get((cx + dx, cy + dy), ()):
                pairs.append((j, i))
        buckets[(cx, cy)].append(i)

    return pairs


def _push_apart(
    points: np.ndarray,
    min_spacing: float,
    bounds: tuple[float, float, float, float],
    rng: np.random.Generator,
    *,
    max_sweeps: int = 5000,
    tolerance: float = 1e-7,
) -> np.ndarray:
    """Project overlapping pairs apart while keeping centres inside bounds."""
    x_min, x_max, y_min, y_max = bounds
    points = np.array(points, dtype=float, copy=True)
    points[:, 0] = np.clip(points[:, 0], x_min, x_max)
    points[:, 1] = np.clip(points[:, 1], y_min, y_max)

    for _ in range(max_sweeps):
        any_overlap = False
        for i, j in _candidate_pairs(points, min_spacing):
            delta = points[i] - points[j]
            distance = float(np.hypot(delta[0], delta[1]))
            overlap = min_spacing - distance
            if overlap <= tolerance:
                continue

            any_overlap = True
            if distance <= tolerance:
                direction = rng.normal(size=2)
                norm = float(np.linalg.norm(direction))
                direction = direction / norm if norm > tolerance else np.array([1.0, 0.0])
            else:
                direction = delta / distance

            # Equal-size people are moved equally in opposite directions.
            correction = 0.5 * overlap * direction
            points[i] += correction
            points[j] -= correction
            points[i, 0] = np.clip(points[i, 0], x_min, x_max)
            points[i, 1] = np.clip(points[i, 1], y_min, y_max)
            points[j, 0] = np.clip(points[j, 0], x_min, x_max)
            points[j, 1] = np.clip(points[j, 1], y_min, y_max)

        if not any_overlap:
            return points

    raise RuntimeError(
        f"Could not place people with {min_spacing:g} m minimum spacing "
        f"after {max_sweeps} relaxation sweeps"
    )


def place_square(
    n_people: int,
    density: float,
    min_spacing: float,
    rng: np.random.Generator,
) -> tuple[np.ndarray, float]:
    """Randomly place a static crowd in the report's square for Scenario A.

    The square side is sqrt(n_people / density). Overlapping people are pushed
    apart until their centres are at least ``min_spacing`` metres apart.
    Returns ``(positions, side)``; positions has shape (n_people, 2).
    """
    if n_people <= 0:
        raise ValueError("n_people must be positive")
    if not np.isfinite(density) or density <= 0:
        raise ValueError("density must be a positive finite number")
    if not np.isfinite(min_spacing) or min_spacing <= 0:
        raise ValueError("min_spacing must be a positive finite number")
    if not isinstance(rng, np.random.Generator):
        raise TypeError("rng must be a numpy.random.Generator")

    side = float(np.sqrt(n_people / density))
    positions = rng.uniform(0.0, side, size=(n_people, 2))
    positions = _push_apart(
        positions,
        min_spacing,
        (0.0, side, 0.0, side),
        rng,
    )
    return positions, side


def central_mask(positions: np.ndarray, side: float) -> np.ndarray:
    points = _as_positions(positions)
    if not np.isfinite(side) or side <= 0:
        raise ValueError("side must be a positive finite number")
    lower, upper = side / 4.0, 3.0 * side / 4.0
    return np.all((points >= lower) & (points <= upper), axis=1)


def place_platform(
    n_people: int,
    platform: tuple[float, float],
    rng: np.random.Generator,
    min_spacing: float = 0.4,
) -> np.ndarray:
    if n_people <= 0:
        raise ValueError("n_people must be positive")
    if len(platform) != 2:
        raise ValueError("platform must be (length, width)")
    length, width = map(float, platform)
    if not np.isfinite(length + width) or length <= 0 or width <= 0:
        raise ValueError("platform dimensions must be positive and finite")
    if min_spacing <= 0 or not np.isfinite(min_spacing):
        raise ValueError("min_spacing must be a positive finite number")
    if not isinstance(rng, np.random.Generator):
        raise TypeError("rng must be a numpy.random.Generator")

    positions = rng.uniform([0.0, 0.0], [length, width], size=(n_people, 2))
    return _push_apart(
        positions,
        min_spacing,
        (0.0, length, 0.0, width),
        rng,
    )


def local_density(
    positions: np.ndarray,
    radius: float = 2.0,
    *,
    include_self: bool = True,
) -> np.ndarray:

    points = _as_positions(positions)
    if not np.isfinite(radius) or radius <= 0:
        raise ValueError("radius must be a positive finite number")
    if points.shape[0] == 0:
        return np.empty(0, dtype=float)

    delta = points[:, None, :] - points[None, :, :]
    distances = np.linalg.norm(delta, axis=2)
    counts = np.count_nonzero(distances <= radius, axis=1)
    if not include_self:
        counts -= 1
    return counts / (np.pi * radius**2)


def advance_platform(
    positions: np.ndarray,
    dt: float,
    *,
    platform: tuple[float, float],
    exit_width: float,
    repulsion_strength: float,
    desired_speed: float | np.ndarray = 1.34,
    max_speed_factor: float = 1.3,
    interaction_radius: float = 1.0,
    rng: np.random.Generator | None = None,
) -> tuple[np.ndarray, np.ndarray]:

    points = _as_positions(positions)
    if len(platform) != 2:
        raise ValueError("platform must be (length, width)")
    length, width = map(float, platform)
    if not np.isfinite(length + width) or length <= 0 or width <= 0:
        raise ValueError("platform dimensions must be positive and finite")
    if not np.isfinite(dt) or dt <= 0:
        raise ValueError("dt must be a positive finite number")
    if not 0 < exit_width <= width:
        raise ValueError("exit_width must be in (0, platform width]")
    if not np.isfinite(repulsion_strength) or repulsion_strength < 0:
        raise ValueError("repulsion_strength must be a non-negative finite number")
    desired_speeds = np.asarray(desired_speed, dtype=float)
    if desired_speeds.ndim == 0:
        desired_speeds = np.full(points.shape[0], float(desired_speeds))
    if desired_speeds.shape != (points.shape[0],) or not np.all(np.isfinite(desired_speeds)) or np.any(desired_speeds <= 0):
        raise ValueError("desired_speed must be a positive finite scalar or one value per person")
    if not np.isfinite(max_speed_factor) or max_speed_factor < 1:
        raise ValueError("max_speed_factor must be at least 1")
    if not np.isfinite(interaction_radius) or interaction_radius <= 0:
        raise ValueError("interaction_radius must be a positive finite number")
    if rng is not None and not isinstance(rng, np.random.Generator):
        raise TypeError("rng must be a numpy.random.Generator or None")
    if rng is None:
        rng = np.random.default_rng(0)

    n_people = points.shape[0]
    if n_people == 0:
        return points.copy(), np.empty(0, dtype=bool)

    # Desired direction: toward the nearest point on the exit segment.
    exit_low = (width - exit_width) / 2.0
    exit_high = (width + exit_width) / 2.0
    target = np.column_stack((np.full(n_people, length), np.clip(points[:, 1], exit_low, exit_high)))
    to_exit = target - points
    distance_to_exit = np.linalg.norm(to_exit, axis=1)
    desired = np.divide(
        to_exit,
        distance_to_exit[:, None],
        out=np.zeros_like(to_exit),
        where=distance_to_exit[:, None] > 0,
    )

    # Repel from other people closer than the report's 1 m interaction radius.
    delta = points[:, None, :] - points[None, :, :]
    distances = np.linalg.norm(delta, axis=2)
    directions = np.divide(
        delta,
        distances[:, :, None],
        out=np.zeros_like(delta),
        where=distances[:, :, None] > 0,
    )
    weights = np.maximum(1.0 - distances / interaction_radius, 0.0)
    np.fill_diagonal(weights, 0.0)
    repulsion = np.sum(weights[:, :, None] * directions, axis=1)

    # Repel from the four walls, except the open section of the exit wall.
    wall_push = np.zeros_like(points)
    for distance, direction in (
        (points[:, 0], np.array([1.0, 0.0])),
        (points[:, 1], np.array([0.0, 1.0])),
        (width - points[:, 1], np.array([0.0, -1.0])),
    ):
        weight = np.maximum(1.0 - distance / interaction_radius, 0.0)
        wall_push += weight[:, None] * direction
    right_distance = length - points[:, 0]
    outside_opening = (points[:, 1] < exit_low) | (points[:, 1] > exit_high)
    right_weight = np.maximum(1.0 - right_distance / interaction_radius, 0.0)
    wall_push += (right_weight * outside_opening)[:, None] * np.array([-1.0, 0.0])

    velocity = desired_speeds[:, None] * desired + repulsion_strength * (repulsion + wall_push)
    speed = np.linalg.norm(velocity, axis=1)
    speed_cap = max_speed_factor * desired_speeds
    scale = np.minimum(1.0, np.divide(speed_cap, speed, out=np.ones_like(speed), where=speed > 0))
    velocity *= scale[:, None]

    new_positions = points + velocity * dt
    exited = (new_positions[:, 0] >= length) & (new_positions[:, 1] >= exit_low) & (new_positions[:, 1] <= exit_high)
    # Keep active body centres inside the platform, then enforce the 0.4 m
    # non-overlap distance after movement. This projection corrects any
    # overlap caused by finite time steps while leaving exited people out.
    active = ~exited
    if np.any(active):
        body_radius = p.BODY_RADIUS
        bounds = (
            body_radius,
            length,
            body_radius,
            width - body_radius,
        )
        active_positions = np.array(new_positions[active], copy=True)
        active_positions[:, 0] = np.clip(active_positions[:, 0], bounds[0], bounds[1])
        active_positions[:, 1] = np.clip(active_positions[:, 1], bounds[2], bounds[3])
        new_positions[active] = _push_apart(
            active_positions,
            min_spacing=2.0 * body_radius,
            bounds=bounds,
            rng=rng,
        )
        # A person projected onto the exit line inside the opening has crossed
        # the platform boundary and must be removed by the caller this step.
        exited |= (
            (new_positions[:, 0] >= length)
            & (new_positions[:, 1] >= exit_low)
            & (new_positions[:, 1] <= exit_high)
        )
    return new_positions, exited
